"""AT-HF-22: production plugin in a real, isolated multiplex gateway process."""
import argparse
import asyncio
import ipaddress
import json
import logging
import os
import re
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import threading


def isolate(sandbox):
    """Refuse operational secrets, writes outside the sandbox, and external sockets."""
    def inside(path):
        return Path(path).resolve().is_relative_to(sandbox)

    def audit(event, args):
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.fsdecode(args[0]))
            if not inside(path):
                if path.name.startswith(".env") or path.name.endswith(".env") or path.name == "auth.json" or "token" in path.name.lower() and path.suffix == ".json":
                    raise PermissionError("probe refuses non-fixture secret file")
                if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                    if path != Path(os.devnull):
                        raise PermissionError("probe refuses non-fixture write")
        elif event == "sqlite3.connect" and not inside(args[0]):
            raise PermissionError("probe refuses non-fixture database")
        elif event in {"socket.connect", "socket.bind"}:
            address = args[1]
            if isinstance(address, tuple) and not ipaddress.ip_address(address[0]).is_loopback:
                raise PermissionError("probe refuses external socket")
        elif event == "socket.getaddrinfo":
            if args[0] not in {"localhost", "127.0.0.1", "::1", None}:
                raise PermissionError("probe refuses external DNS")
    sys.addaudithook(audit)


def setup(root, mode="allowed", *, separate_modules=False):
    import yaml
    from hermes_cli.profiles import create_profile
    secondary = create_profile("beta", no_alias=True, no_skills=True)
    if separate_modules:
        source = Path(__file__).resolve().parents[1]
        release = root.parent / "release"
        shutil.copytree(source, release / "gate",
                        ignore=shutil.ignore_patterns("tests", "__pycache__", "*.pyc"))
        shutil.copytree(source.parent / "schemas", release / "schemas")
    for name, home in (("default", root), ("beta", secondary)):
        plugin = home / "plugins" / "hejo"
        if separate_modules:
            plugin.parent.mkdir(exist_ok=True)
            plugin.symlink_to(release / "gate", target_is_directory=True)
            peer = plugin.with_name("probe_peer")
            peer.mkdir()
            (peer / "plugin.yaml").write_text("name: probe_peer\nkind: platform\nversion: 1.0.0\n")
            (peer / "__init__.py").write_text("from gate.tests.gateway_delivery import register_peer as register\n")
        else:
            plugin.mkdir(parents=True, exist_ok=True)
            (plugin / "plugin.yaml").write_text("name: hejo\nkind: platform\nversion: 1.0.0\n")
            (plugin / "__init__.py").write_text("from gate import register as gate_register\nfrom gate.tests.gateway_delivery import register_peer\ndef register(ctx):\n    gate_register(ctx)\n    register_peer(ctx)\n")
        extra = ({"port": 0, "listen": ["127.0.0.1"]} if name == "default" else {"role": "forwarder"})
        if name == "default" or mode != "missing-allowlist":
            extra["allowed_users"] = ["someone-else" if mode == "excluded" else "owner"]
        platforms = {"probe_peer": {"enabled": True, "token": f"fixture-{name}"},
            "hejo": {"enabled": name == "default" or mode != "missing-forwarder",
                     "home_channel": {"platform": "hejo", "chat_id": name, "name": "Fixture"}, "extra": extra}}
        config = {"plugins": {"enabled": ["hejo", "probe_peer"] if separate_modules else ["hejo"]},
                  "gateway": {"multiplex_profiles": True, "platforms": platforms},
                  "agent": {"gateway_startup_warmup_timeout": 0},
                  "display": {"busy_input_mode": "queue"},
                  "cron": {"wrap_response": False}}
        (home / "config.yaml").write_text(yaml.safe_dump(config))
    return secondary


def register_peer(ctx):
    from gateway.config import Platform
    from gateway.platforms.base import BasePlatformAdapter, SendResult
    class Peer(BasePlatformAdapter):
        def __init__(self, config):
            super().__init__(config, Platform("probe_peer"))
            self.sent = []
        async def connect(self, *, is_reconnect=False):
            self._mark_connected()
            return True
        async def disconnect(self):
            self._mark_disconnected()
        async def send(self, chat_id, content, reply_to=None, metadata=None):
            self.sent.append(content)
            return SendResult(success=True, message_id="fixture-peer")
        async def get_chat_info(self, chat_id):
            return {"name": "Fixture", "type": "dm"}
    ctx.register_platform(name="probe_peer", label="Fixture peer", adapter_factory=Peer,
                          check_fn=lambda: True, is_connected=lambda config: config.enabled)


def observe_hejo_bindings():
    sockets = []

    def observe(event, args):
        if event != "socket.bind" or not isinstance(args[1], tuple):
            return
        frame = sys._getframe(1)
        while frame is not None:
            server = frame.f_globals.get("GateServer")
            if server and frame.f_code is server.start.__code__:
                sockets.append(args[0])
                return
            frame = frame.f_back

    sys.addaudithook(observe)
    return sockets


async def exercise(runner, secondary, sockets):
    from aiohttp import ClientSession
    from gateway.config import Platform
    from gateway.run import _profile_runtime_scope
    from tools.send_message_tool import send_message_tool
    from cron.scheduler_delivery import _resolve_delivery_targets, _deliver_result
    import psutil
    primary = runner.adapters[Platform("hejo")]
    own = runner._profile_adapters["beta"]
    peers = [runner.adapters[Platform("probe_peer")], own[Platform("probe_peer")]]
    listening_ports = {c.laddr.port for c in psutil.Process().net_connections(kind="tcp")
                       if c.status == psutil.CONN_LISTEN}
    listeners = [sock.getsockname()[1] for sock in sockets]
    assert listeners == [primary.server.port]
    assert primary.server.port in listening_ports
    assert own[Platform("hejo")].is_connected
    assert own[Platform("hejo")].server is None and own[Platform("hejo")].journal is None
    async with ClientSession(trust_env=False) as client:
        async def open_socket(**hello):
            ws = await client.ws_connect(f"http://127.0.0.1:{primary.server.port}/v1/ws")
            await ws.send_json({"v": 1, "type": "hello", "device_name": "Fixture", "app_version": "test", **hello})
            return ws, await ws.receive_json(timeout=5)
        ws, welcome = await open_socket(pair_code=primary.auth.pair_code())
        assert welcome["type"] == "welcome"
        assert (await ws.receive_json(timeout=5))["type"] == "sync_done"
        loop = asyncio.get_running_loop()
        async def deliver(text, scheduled):
            with _profile_runtime_scope(secondary, hydrate_secrets=False):
                if scheduled:
                    job = {"id": "fixture-job", "name": "Fixture", "deliver": "hejo"}
                    target = _resolve_delivery_targets(job)
                    assert target[0]["chat_id"] == "beta" and not target[0].get("thread_id")
                    error = await asyncio.to_thread(_deliver_result, job, text, own, loop)
                    assert error is None, error
                else:
                    result = json.loads(await asyncio.to_thread(send_message_tool, {"target": "hejo:beta", "message": text}))
                    assert result.get("success"), result
        await deliver("direct online", False)
        await deliver("scheduled online", True)
        online = [await ws.receive_json(timeout=5) for _ in range(2)]
        assert [r["text"] for r in online] == ["direct online", "scheduled online"]
        for row in online:
            assert row["employee"] == "beta" and row["type"] == "message"
        since = online[-1]["seq"]
        await ws.close()
        await deliver("scheduled offline", True)
        await deliver("direct offline", False)
        ws, welcome = await open_socket(token=welcome["token"], since=since)
        replay = [await ws.receive_json(timeout=5) for _ in range(2)]
        done = await ws.receive_json(timeout=5)
        assert done["type"] == "sync_done" and done["more"] is False
        assert [r["text"] for r in replay] == ["scheduled offline", "direct offline"]
        rows = online + replay
        assert all(r["employee"] == "beta" for r in rows)
        assert [r["seq"] for r in rows] == [1, 2, 3, 4]
        assert len({r["thread"] for r in rows}) == 4
        import uuid
        for row in rows:
            assert str(uuid.UUID(row["thread"])) == row["thread"]
        disk = [json.loads(line) for p in primary.journal.path.glob("*.jsonl") for line in p.read_text().splitlines()]
        assert [{k: r[k] for k in ("employee", "thread", "text")} for r in disk] == [
            {k: r[k] for k in ("employee", "thread", "text")} for r in rows]
        assert all(p.is_connected and not p.sent for p in peers)
        # AT99: the real official cron/tool delivery paths must bypass truncation.
        for text, scheduled in (("report " + "가"*5000, True), ("한"*30000, False)):
            await deliver(text, scheduled)
            pieces=[]
            while len("".join(piece["text"] for piece in pieces)) < len(text):
                pieces.append(await ws.receive_json(timeout=5))
            assert "".join(piece["text"] for piece in pieces)==text
            assert all(len(piece["text"].encode())<=65536 for piece in pieces)
            assert len({piece["thread"] for piece in pieces})==1
        assert [row["seq"] for row in primary.journal.page(0)]==list(range(1,primary.journal.head+1))
        assert all(p.is_connected and not p.sent for p in peers)
        result = await own[Platform("hejo")].send("beta", "Fixture unsolicited beta")
        assert result.success
        row = await ws.receive_json(timeout=5)
        assert row["type"] == "message" and row["employee"] == "beta" and row["text"] == "Fixture unsolicited beta"
        assert sum(frame.get("text") == row["text"] for frame in primary.journal.page(0)) == 1
        print("UNSOLICITED_BETA_RESULT " + json.dumps({"messages": 1}), flush=True)
        print("AT99_OFFICIAL_DELIVERY_PASS", flush=True)
        await ws.close()
    return {"acceptance": "AT-HF-22", "tcp_listeners": len(listeners), "delivered": 4,
            "new_threads": 4, "offline_replayed": 2, "employee": "beta", "other_platform_sends": 0}


class HeldTurn:
    def __init__(self):
        self.started = threading.Event()
        self.release = threading.Event()
        self.interrupted = threading.Event()


def use_model_fixture(run, calls, held):
    import types

    class FixtureAgent:
        def __init__(self, **kwargs):
            self.tools = []
            self.held = None

        def interrupt(self, message=None):
            if self.held is not None:
                self.held.interrupted.set()
                self.held.release.set()

        def run_conversation(self, message, conversation_history=None, task_id=None, **kwargs):
            from gateway.session_context import get_session_env
            from hermes_constants import get_hermes_home
            calls.append({"text": message, "home": str(get_hermes_home()),
                          "message_id": get_session_env("HERMES_SESSION_MESSAGE_ID"),
                          "scope": get_session_env("HERMES_SESSION_SCOPE_ID"),
                          "thread": get_session_env("HERMES_SESSION_THREAD_ID")})
            self.held = held.get(message)
            if self.held is not None:
                self.held.started.set()
                assert self.held.release.wait(20), "held fixture turn was never released"
                if self.held.interrupted.is_set():
                    return {"final_response": "", "messages": [], "api_calls": 1, "interrupted": True}
            return {"final_response": "Fixture employee reply", "messages": [], "api_calls": 1}

    fake = types.ModuleType("run_agent")
    fake.AIAgent = FixtureAgent
    sys.modules["run_agent"] = fake
    run._resolve_runtime_agent_kwargs = lambda: {"api_key": "fixture"}


async def exercise_authorization(primary, calls, mode, secondary):
    from aiohttp import ClientSession
    import uuid

    rejected = asyncio.Event()
    unserved = asyncio.Event()

    class Denials(logging.Handler):
        def emit(self, record):
            if record.getMessage().startswith("Unauthorized user"):
                rejected.set()
            if record.getMessage() == "hejo_profile_unserved":
                unserved.set()

    loggers = [logging.getLogger(name) for name in ("gateway.run", type(primary).__module__)]
    handler = Denials()
    for logger in loggers:
        logger.addHandler(handler)
    try:
        async with ClientSession(trust_env=False) as client:
            async def connect(**proof):
                socket = await client.ws_connect(f"http://127.0.0.1:{primary.server.port}/v1/ws")
                await socket.send_json({"v": 1, "type": "hello", "device_name": "Fixture",
                                        "app_version": "test", **proof})
                return socket, await socket.receive_json(timeout=5)

            if mode == "allowed":
                for proof in ({}, {"token": "invalid-fixture-pass"}):
                    socket, first = await connect(**proof)
                    try:
                        assert first["type"] != "welcome"
                        assert (await socket.receive(timeout=5)).type.name in {"CLOSE", "CLOSED"}
                    finally:
                        await socket.close()
                assert not calls

            socket, welcome = await connect(pair_code=primary.auth.pair_code())
            assert welcome["type"] == "welcome"
            assert (await socket.receive_json(timeout=5))["type"] == "sync_done"
            thread = str(uuid.uuid4())
            await socket.send_json({"v": 1, "type": "send", "id": str(uuid.uuid4()),
                                    "employee": "beta", "thread": thread,
                                    "client_msg_id": str(uuid.uuid4()), "text": "Fixture question"})
            frames = []
            if mode != "allowed":
                await asyncio.wait_for((unserved if mode == "missing-forwarder" else rejected).wait(), 5)
                while True:
                    try:
                        frame = await socket.receive_json(timeout=0.5)
                    except TimeoutError:
                        break
                    frames.append(frame)
            else:
                try:
                    async with asyncio.timeout(10):
                        while not any(frame.get("text") == "Fixture employee reply" for frame in frames):
                            frames.append(await socket.receive_json())
                except TimeoutError:
                    print("AUTHORIZATION_UNPROVEN " + json.dumps({
                        "case": "owner_allowed", "turns": len(calls), "replies": 0,
                        "frames": [frame["type"] for frame in frames],
                    }), flush=True)
                    raise
            replies = [frame for frame in frames if frame.get("text") == "Fixture employee reply"]
            if mode != "allowed":
                assert len(calls) == 0 and replies == []
                if mode == "missing-forwarder":
                    errors = [frame for frame in frames if frame["type"] == "error"]
                    assert len(errors) == 1 and errors[0]["code"] == "hejo_profile_unserved"
                    assert any(frame.get("text") == "Fixture question" and frame["type"] == "message"
                               for frame in frames)
            else:
                assert len(calls) == 1 and len(replies) == 1
                assert replies[0]["employee"] == "beta" and replies[0]["thread"] == thread
                owner_frame = next(frame for frame in frames if frame.get("text") == "Fixture question")
                assert calls[0]["message_id"] == owner_frame["msg_id"]
                assert calls[0]["scope"] == primary.project_scope() and calls[0]["thread"] == thread
                assert Path(calls[0]["home"]).resolve() == secondary.resolve()
            await socket.close()
    finally:
        for logger in loggers:
            logger.removeHandler(handler)
    evidence = {"turns": len(calls), "replies": len(replies),
                "frames": [frame["type"] for frame in frames]}
    if mode != "allowed":
        return {{"excluded": "owner_excluded",
                 "missing-allowlist": "forwarder_allowlist_missing",
                 "missing-forwarder": "forwarder_missing"}[mode]: evidence}
    return {"owner_allowed": evidence, "invalid_pass_rejected": {"turns": 0, "cases": 2}}


async def exercise_other_ingress(primary, calls, secondary):
    from aiohttp import ClientSession
    from gate.room_request_approvals import Request
    from uuid import uuid4

    async def frame_of(socket, predicate):
        async with asyncio.timeout(10):
            while True:
                frame = await socket.receive_json()
                if predicate(frame):
                    return frame

    async with ClientSession(trust_env=False) as client:
        socket = await client.ws_connect(f"http://127.0.0.1:{primary.server.port}/v1/ws")
        await socket.send_json({"v": 1, "type": "hello", "device_name": "Fixture", "app_version": "test",
                                "features": ["rooms"], "pair_code": primary.auth.pair_code()})
        assert (await socket.receive_json(timeout=5))["type"] == "welcome"
        await frame_of(socket, lambda row: row["type"] == "sync_done")
        await socket.send_json({"v": 1, "type": "room_save", "title": "Fixture room",
                                "members": ["default", "beta"], "lead": "beta"})
        room = (await frame_of(socket, lambda row: row["type"] == "room"))["room"]["id"]
        counts = {}

        async def send(profile, thread, text, **fields):
            await socket.send_json({"v": 1, "type": "send", "employee": profile, "thread": thread,
                                    "client_msg_id": str(uuid4()), "text": text, **fields})
            return await frame_of(socket, lambda row: row.get("text") == text)

        async def observe(case, before, profile, target_home, thread):
            response = await frame_of(socket, lambda row: row.get("thread") == thread
                                      and row.get("role") == "employee"
                                      and row.get("text", "").endswith("Fixture employee reply"))
            assert len(calls) == before + 1
            assert Path(calls[-1]["home"]).resolve() == target_home.resolve()
            assert calls[-1]["thread"] == thread and response["employee"] == profile
            counts[case] = {"turns": len(calls) - before, "reply_employee": response["employee"]}

        thread = str(uuid4())
        before = len(calls)
        await send("beta", thread, "Fixture room request", room=room)
        await observe("room", before, "beta", secondary, thread)

        thread, start = str(uuid4()), str(uuid4())
        before = len(calls)
        request = Request(str(uuid4()), room, thread, "beta")
        assert await primary.deliver_start(request, start, "Fixture approved start", {})
        await observe("start", before, "beta", secondary, thread)
        assert calls[-1]["message_id"] == start

        thread = str(uuid4())
        before = len(calls)
        owner_row = await send("default", thread, "Fixture default request")
        await observe("default", before, "default", primary.server.home, thread)
        source = {"profile": "default", "scope_id": primary.project_scope(), "chat_id": "default",
                  "thread_id": thread, "message_id": owner_row["msg_id"]}
        before = len(calls)
        refused = asyncio.Event()

        class ProjectRefusal(logging.Handler):
            def emit(self, record):
                if record.getMessage().startswith("Native admission refused: invalid_params (metadata)"):
                    refused.set()

        logger = logging.getLogger("gateway.session_envelope")
        handler = ProjectRefusal()
        logger.addHandler(handler)
        try:
            await primary.deliver_project(source, "beta", str(uuid4()))
            reply = asyncio.create_task(observe("project", before, "default", secondary, thread))
            denial = asyncio.create_task(refused.wait())
            try:
                done, _ = await asyncio.wait((reply, denial), return_when=asyncio.FIRST_COMPLETED)
                if reply in done:
                    await reply
                else:
                    assert len(calls) == before
                    counts["project"] = {"turns": 0, "replies": 0, "refused": "invalid_params (metadata)"}
            finally:
                reply.cancel()
                denial.cancel()
                await asyncio.gather(reply, denial, return_exceptions=True)
        finally:
            logger.removeHandler(handler)
        await socket.close()
    return counts


def observe_busy_entry():
    from importlib.util import find_spec
    from gateway.platforms.base import BasePlatformAdapter

    entered = asyncio.Queue()
    if find_spec("gateway.session_authority") is not None:
        from gateway.session_authority import SessionAuthority

        original = SessionAuthority.admit_native

        async def admit(authority, event):
            receipt = await original(authority, event)
            if event.text == "Fixture follow-up":
                entered.put_nowait((event.source._transport_adapter_ref(), event.source.thread_id, receipt.status))
            return receipt

        SessionAuthority.admit_native = admit
    else:
        original = BasePlatformAdapter._queue_text_debounce

        async def buffer(adapter, key, event):
            await original(adapter, key, event)
            if event.text == "Fixture follow-up":
                assert adapter._text_debounce_store()[key].event is event
                entered.put_nowait((adapter, event.source.thread_id, "debounced"))

        BasePlatformAdapter._queue_text_debounce = buffer
    return entered


async def exercise_busy_stop(runner, primary, forwarder, held, entered):
    from aiohttp import ClientSession
    from uuid import uuid4

    primary_thread, secondary_thread = str(uuid4()), str(uuid4())
    alpha, beta = held["Fixture held primary"], held["Fixture held secondary"]
    async with ClientSession(trust_env=False) as client:
        socket = await client.ws_connect(f"http://127.0.0.1:{primary.server.port}/v1/ws")
        await socket.send_json({"v": 1, "type": "hello", "device_name": "Fixture", "app_version": "test",
                                "pair_code": primary.auth.pair_code()})
        assert (await socket.receive_json(timeout=5))["type"] == "welcome"
        while (await socket.receive_json(timeout=5))["type"] != "sync_done":
            pass

        async def send(profile, thread, text):
            identifier = str(uuid4())
            await socket.send_json({"v": 1, "type": "send", "id": identifier, "employee": profile,
                                    "thread": thread, "client_msg_id": identifier, "text": text})

        async def frame_with(predicate):
            async with asyncio.timeout(8):
                while True:
                    frame = await socket.receive_json()
                    if predicate(frame):
                        return frame

        try:
            await send("default", primary_thread, "Fixture held primary")
            await send("beta", secondary_thread, "Fixture held secondary")
            assert await asyncio.to_thread(alpha.started.wait, 8)
            assert await asyncio.to_thread(beta.started.wait, 8)
            await frame_with(lambda row: row["type"] == "typing" and row.get("employee") == "beta"
                             and row.get("thread") == secondary_thread and row.get("on"))
            await send("beta", secondary_thread, "Fixture follow-up")
            adapter, seen_thread, admission = await asyncio.wait_for(entered.get(), 8)
            assert (adapter, seen_thread) == (forwarder, secondary_thread)
            assert admission in {"queued", "debounced"}, admission
            assert not beta.interrupted.is_set()
            # The model thread can signal start before Hermes promotes its pending worker slot.
            async with asyncio.timeout(8):
                while not any(key.endswith(":" + secondary_thread) and callable(getattr(agent, "interrupt", None))
                              for key, agent in runner._running_agents.items()):
                    await asyncio.sleep(0.01)
            await send("beta", secondary_thread, "/stop")
            assert await asyncio.to_thread(beta.interrupted.wait, 8)
            await frame_with(lambda row: row["type"] == "typing" and row.get("employee") == "beta"
                             and row.get("thread") == secondary_thread and row.get("on") is False)
            assert not alpha.interrupted.is_set() and not alpha.release.is_set()
            alpha.release.set()
            await frame_with(lambda row: row.get("employee") == "default"
                             and row.get("thread") == primary_thread and row.get("text") == "Fixture employee reply")
        finally:
            alpha.release.set()
            beta.release.set()
    return {"busy_stop": {"followup_admission": admission, "secondary_interrupted": True,
                          "primary_replied": True, "secondary_typing_cleared": True}}


async def exercise_plugin_rediscovery(runner, root, secondary, calls):
    """AT-HHF-36: force discovery in both homes while keeping the gateway adapters."""
    from uuid import uuid4

    from aiohttp import ClientSession
    from gateway.config import Platform
    from hermes_cli.plugins import discover_plugins
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override

    hejo = Platform("hejo")
    checks = (("default", root, runner.adapters), ("beta", secondary, runner._profile_adapters["beta"]))
    for profile, home, adapters in checks:
        adapter = adapters[hejo]
        adapter_module = type(adapter).__module__
        package = adapter_module.rsplit(".", 1)[0]
        previous = sys.modules[package]
        token = set_hermes_home_override(str(home))
        try:
            discover_plugins(force=True)
        finally:
            reset_hermes_home_override(token)
        assert package in sys.modules and sys.modules[package] is not previous, package
        live_adapters = runner.adapters if profile == "default" else runner._profile_adapters[profile]
        assert live_adapters[hejo] is adapter and adapter.is_connected
        print("PLUGIN_REDISCOVERY_RESULT " + json.dumps({"profile": profile, "module_reloaded": True,
                                                        "adapter_retained": True}), flush=True)

    primary = runner.adapters[hejo]
    forwarder = runner._profile_adapters["beta"][hejo]
    async with ClientSession(trust_env=False) as client:
        async with client.ws_connect(f"http://127.0.0.1:{primary.server.port}/v1/ws") as ws:
            await ws.send_json({"v": 1, "type": "hello", "device_name": "Fixture", "app_version": "test",
                                "pair_code": primary.auth.pair_code()})
            assert (await ws.receive_json(timeout=5))["type"] == "welcome"
            assert (await ws.receive_json(timeout=5))["type"] == "sync_done"

            text = "Fixture beta after rediscovery"
            sent = await forwarder.send("beta", text)
            outbound = 0
            if sent.success:
                row = await ws.receive_json(timeout=5)
                assert row["type"] == "message" and row["employee"] == "beta" and row["text"] == text
                outbound = sum(frame.get("text") == text for frame in primary.journal.page(0))

            observed = {}
            for profile, home, _ in checks:
                thread = str(uuid4())
                start = len(calls)
                identifier = str(uuid4())
                await ws.send_json({"v": 1, "type": "send", "id": identifier, "employee": profile,
                                    "thread": thread, "client_msg_id": str(uuid4()), "text": "Fixture after reload"})
                async with asyncio.timeout(10):
                    while True:
                        frame = await ws.receive_json()
                        if frame["type"] == "error":
                            assert frame["code"] == "hejo_profile_unserved"
                            break
                        if (frame.get("thread") == thread and frame.get("role") == "employee"
                                and frame.get("text") == "Fixture employee reply"):
                            assert frame["employee"] == profile
                            break
                turns = calls[start:]
                assert all(turn["thread"] == thread and Path(turn["home"]).resolve() == home.resolve()
                           for turn in turns)
                replies = [row for row in primary.journal.page(0)
                           if row.get("thread") == thread and row.get("role") == "employee"]
                observed[profile] = {"turns": len(turns), "replies": len(replies)}
    evidence = {"inbound": observed, "beta_outbound": outbound}
    print("RELOADED_DELIVERY_RESULT " + json.dumps(evidence), flush=True)
    assert sent.success and outbound == 1, sent.error
    assert observed == {profile: {"turns": 1, "replies": 1} for profile, _, _ in checks}


async def child(sandbox, mode, *, scenario=None, fixture_setup=None):
    isolate(sandbox)
    root = Path(os.environ["HERMES_HOME"])
    secondary = fixture_setup(root, mode) if fixture_setup else setup(root, mode, separate_modules=True)
    from gateway import run
    from gateway.config import Platform

    sockets = observe_hejo_bindings()
    calls = []
    held = {text: HeldTurn() for text in ("Fixture held primary", "Fixture held secondary")}
    entered = observe_busy_entry()
    use_model_fixture(run, calls, held)
    checks = []
    original = run.GatewayRunner._refuse_duplicate_claim

    def observe(self, claim, claimed, profile_name, platform, kind, **kwargs):
        refused = original(self, claim, claimed, profile_name, platform, kind, **kwargs)
        checks.append({"profile": profile_name, "platform": platform.value,
                       "kind": kind, "has_claim": claim is not None, "refused": refused})
        return refused

    # Observation only: the real duplicate check and the full start_gateway lifecycle run.
    run.GatewayRunner._refuse_duplicate_claim = observe
    routing_faults = []

    class ObserveRoutingFaults(logging.Handler):
        def emit(self, record):
            if record.getMessage() in {"hejo_profile_unserved", "hejo_primary_unavailable"}:
                routing_faults.append(record.getMessage())

    observer = ObserveRoutingFaults()
    logging.getLogger("hermes_plugins").addHandler(observer)
    ready = asyncio.Event()
    original_wait = run.GatewayRunner.wait_for_shutdown

    async def observe_ready(self):
        ready.set()
        await original_wait(self)

    run.GatewayRunner.wait_for_shutdown = observe_ready
    task = asyncio.create_task(run.start_gateway(verbosity=1))
    runner = None
    try:
        async with asyncio.timeout(90):
            while True:
                runner = run._gateway_runner_ref()
                if task.done():
                    raise RuntimeError(f"gateway ended before probe: {task.result()}")
                if ready.is_set() and runner and runner._running and runner._profile_adapters.get("beta"):
                    break
                await asyncio.sleep(0.05)
        if fixture_setup is None and mode == "allowed":
            primary = runner.adapters[Platform("hejo")]
            forwarder = runner._profile_adapters["beta"][Platform("hejo")]
            primary_module, forwarder_module = (type(adapter).__module__ for adapter in (primary, forwarder))
            assert primary_module == "hermes_plugins.hejo.adapter", primary_module
            assert re.fullmatch(r"hermes_plugins\.hejo__home_[0-9a-f]{12}\.adapter", forwarder_module), forwarder_module
            assert (root / "plugins/hejo").is_symlink() and (secondary / "plugins/hejo").is_symlink()
            assert (root / "plugins/hejo").resolve() == (secondary / "plugins/hejo").resolve()
            print("PLUGIN_MODULES_RESULT " + json.dumps({"distinct": True, "shared_release": True}), flush=True)
        if mode == "allowed":
            if scenario is None:
                results = await exercise(runner, secondary, sockets)
            else:
                results = await scenario(runner, secondary)
            results["duplicate_checks"] = checks
            assert checks and not any(c["refused"] for c in checks)
            print("ACCEPTANCE_RESULT " + json.dumps(results, ensure_ascii=False), flush=True)
        if scenario is not None:
            return
        authorization = await exercise_authorization(runner.adapters[Platform("hejo")], calls, mode, secondary)
        print("AUTHORIZATION_RESULT " + json.dumps(authorization), flush=True)
        if mode == "allowed":
            paths = await exercise_other_ingress(runner.adapters[Platform("hejo")], calls, secondary)
            print("INGRESS_PATHS_RESULT " + json.dumps(paths), flush=True)
            result = await exercise_busy_stop(runner, runner.adapters[Platform("hejo")],
                                              runner._profile_adapters["beta"][Platform("hejo")], held, entered)
            print("BUSY_STOP_RESULT " + json.dumps(result), flush=True)
            assert not routing_faults, routing_faults
            if fixture_setup is None:
                await exercise_plugin_rediscovery(runner, root, secondary, calls)
                assert not routing_faults, routing_faults
        elif fixture_setup is None and mode == "missing-forwarder":
            assert routing_faults == ["hejo_profile_unserved"], routing_faults
    except BaseException:
        import traceback
        traceback.print_exc()
        raise
    finally:
        logging.getLogger("hermes_plugins").removeHandler(observer)
        if runner:
            await runner.stop()
        verdict = await asyncio.wait_for(task, 40)
        assert verdict is True
        print("GATEWAY_EXIT clean", flush=True)


MODES = ("allowed", "excluded", "missing-forwarder", "missing-allowlist")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--case", choices=MODES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        asyncio.run(child(Path(os.environ["HEJO_GATE_TEST_SANDBOX"]).resolve(), args.case))
        return
    outcomes = [run_child(mode) for mode in ((args.case,) if args.case else MODES)]
    raise SystemExit(next((code for code in outcomes if code), 0))


def run_child(mode):
    # sys.path already contains the caller-provided Hermes source and optional local dependencies.
    with tempfile.TemporaryDirectory(prefix="hg.", dir=os.environ.get("HEJO_GATE_TEST_TMPDIR") or "/tmp") as directory:
        sandbox = Path(directory).resolve()
        home = sandbox / "home"
        root = sandbox / "airport"
        home.mkdir()
        root.mkdir(parents=True)
        env = {"PATH": os.defpath, "HOME": str(home), "HERMES_HOME": str(root),
               "TMPDIR": str(sandbox), "XDG_STATE_HOME": str(sandbox / "state"),
               "HERMES_GATEWAY_LOCK_DIR": str(sandbox / "locks"),
               "HEJO_GATE_TEST_SANDBOX": str(sandbox),
               "HERMES_DISABLE_LAZY_INSTALLS": "1",
               "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": os.pathsep.join(sys.path),
               "NO_COLOR": "1"}
        command = [sys.executable, "-m", "gate.tests.gateway_delivery", "--child", "--case", mode]
        return subprocess.run(command, cwd=sandbox, env=env, timeout=180).returncode


if __name__ == "__main__":
    main()
