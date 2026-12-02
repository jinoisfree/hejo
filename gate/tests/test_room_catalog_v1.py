"""Exercise the production room catalog codec through the registered factory and HTTP."""
import asyncio
import json
from pathlib import Path
import shlex
import sys
from uuid import uuid4

from aiohttp import ClientSession
import pytest
import pytest_asyncio

from gate import command as subprocess_capture, room_catalog  # one child-process module (C-6)
from gate.tests.room_catalog_fixture import process_exited
from gate.tests.test_rooms import command, create
from gate.tests.test_room_request_flow import until


pytestmark = pytest.mark.asyncio

TOOL = {"kind": "tool", "id": "sample-tool", "name": "시험 도구"}
GUIDE = {"kind": "guidebook", "id": "sample-guide", "name": "시험 가이드북"}
ITEMS = [
    {"kind": "tool", "id": "sample-tool", "title": "시험 도구", "pinned": False},
    {"kind": "guidebook", "id": "sample-guide", "title": "시험 가이드북", "pinned": False},
]


@pytest_asyncio.fixture
async def gate(registered):
    from gateway.config import PlatformConfig
    from gateway.platform_registry import platform_registry

    factory = platform_registry.get("hejo").adapter_factory
    adapter = factory(PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0}))
    from gate.tests.support import use_fixture_ingress
    use_fixture_ingress(adapter)
    assert await adapter.connect()
    try:
        yield adapter
    finally:
        await adapter.disconnect()


@pytest_asyncio.fixture
async def shelf(gate, client):
    ws, welcome = await client.pair(features=["rooms"])
    room = await create(client, ws)
    thread = str(uuid4())
    assert (await gate.send(
        "room:" + room, "시험 질문", metadata={"hermes_profile": "alpha", "thread_id": thread},
    )).success
    await client.read(ws)
    base = f"http://127.0.0.1:{gate.server.port}/v1/rooms"
    url = f"{base}/{room}/threads/{thread}/shelf/alpha"
    async with ClientSession(trust_env=False) as session:
        async def lookup(*, target=url, authenticated=True):
            headers = {"Authorization": "Bearer " + welcome["token"]} if authenticated else {}
            async with session.get(target, headers=headers) as response:
                return response.status, await response.text()

        yield lookup, ws, welcome["device_id"], room, thread, url


@pytest.fixture
def catalog_calls(monkeypatch):
    calls = []
    capture = room_catalog.capture

    async def observe(argv, **options):
        call = {"argv": argv, "request": json.loads(options["input_bytes"].decode("utf-8"))}
        calls.append(call)
        try:
            call["result"] = await capture(argv, **options)
            return call["result"]
        except (TimeoutError, asyncio.CancelledError) as exc:
            call["stop"] = type(exc)
            raise

    monkeypatch.setattr(room_catalog, "capture", observe)
    return calls


@pytest.fixture
def catalog_child(gate, airport):
    """Run a controllable child without replacing the codec, capture, or HTTP handler."""
    executable = Path(gate.room_catalog.executable)
    assert executable == airport / "bin" / "hermes-room-catalog"
    executable.parent.mkdir(exist_ok=True)
    script = airport / "catalog_fixture.py"
    script.write_text('''
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

root = Path(os.environ["HERMES_HOME"])
assert os.environ["HERMES_DISABLE_LAZY_INSTALLS"] == "1"
assert os.environ["PYTHONDONTWRITEBYTECODE"] == "1"
assert len(sys.argv) == 1
sys.path.insert(0, %r)
from room_catalog_authority import authenticate
raw = sys.stdin.buffer.read()
request = json.loads(raw)
mode = (root / "mode").read_text()
fault = mode.split(":", 1)[1] if mode.startswith("authority:") else None
expect = "room_catalog" if fault == "turn-view" else "room_catalog_owner"
proof = authenticate(raw, expect=expect, fault=fault if fault in ("silent", "wrong-bytes") else None)
if proof:
    with (root / "proofs").open("a") as trace:
        trace.write(json.dumps(proof) + chr(10))
if fault:
    mode = "reply"
if mode == "deadline":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    helper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    (root / "ready").write_text(f"{os.getpid()} {helper.pid}")
    signal.pause()
elif mode == "hold":
    (root / "ready").touch()
    while not (root / "release").exists():
        time.sleep(.01)
elif mode == "failure":
    raise SystemExit(1)
elif mode == "negotiate":
    assert request["version"] == 2
else:
    assert type(request["version"]) is int and request["version"] == 1
per_profile = root / ("reply-" + str(request.get("profile")))
sys.stdout.buffer.write((per_profile if per_profile.exists() else root / "reply").read_bytes())
''' % str(Path(__file__).resolve().parent), encoding="utf-8")
    executable.write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, str(script)]) + "\n",
                          encoding="utf-8")
    executable.chmod(0o700)

    def reply(document, mode="reply"):
        output = document if isinstance(document, bytes) else json.dumps(document, ensure_ascii=False).encode("utf-8")
        (airport / "reply").write_bytes(output)
        (airport / "mode").write_text(mode)

    return reply


async def test_factory_runs_v1_codec_and_projects_only_valid_items(gate, shelf, catalog_child, catalog_calls):
    lookup, _, _, room, thread, _ = shelf
    assert type(gate.room_catalog) is room_catalog.RoomCatalogProcess
    assert gate.room_catalog.encode_request is room_catalog.encode_request
    assert gate.room_catalog.decode_response is room_catalog.decode_response
    head = gate.journal.head

    catalog_child({"version": 1, "items": [{**TOOL, "internal": "excluded"}, GUIDE]})
    status, body = await lookup()
    assert status == 200 and json.loads(body) == {"items": ITEMS}
    assert catalog_calls[0]["argv"] == (gate.room_catalog.executable,)
    assert catalog_calls[0]["request"] == {"version": 1, "room": room, "profile": "alpha", "thread": thread}
    assert catalog_calls[0]["result"][0] == 0

    catalog_child({"version": 1, "items": [GUIDE]})
    status, body = await lookup()
    assert status == 200 and json.loads(body) == {"items": ITEMS[1:]}
    assert len(catalog_calls) == 2 and gate.journal.head == head
    print("AT-05A-01/02 default codec calls=2 child_exit=0 HTTP=200/200 items=2/1")


async def test_v1_wire_and_process_failures_never_publish_items(gate, shelf, catalog_child, catalog_calls, monkeypatch):
    lookup, *_ = shelf
    expected = [
        (501, {"version": 2, "items": [TOOL]}),
        (503, b'{"version":1, "items":'),
        (503, b'\xff'),
        (503, []),
        (503, {"items": [TOOL]}),
        (503, {"version": True, "items": [TOOL]}),
        (503, {"version": 1.0, "items": [TOOL]}),
        (503, {"version": 1}),
        (503, {"version": 1, "items": {}}),
        (503, {"version": 1, "error": "unknown"}),
        (503, {"version": 1, "error": "unsupported_version", "items": [TOOL]}),
        (503, {"version": 1, "error": "unsupported_version", "extra": True}),
    ]
    malformed_items = [None, {}, {"kind": "other", "id": "tool", "name": "시험"},
                       {**TOOL, "id": ""}, {**TOOL, "id": 7}, {**TOOL, "name": ""},
                       {**TOOL, "name": None}, {"kind": "tool", "id": "tool"}]
    expected.extend((503, {"version": 1, "items": [GUIDE, item]}) for item in malformed_items)
    for status, document in expected:
        catalog_child(document)
        assert await lookup() == (status, "501: Not Implemented" if status == 501 else "503: Service Unavailable")
        assert catalog_calls[-1]["result"][0] == 0

    catalog_child({"version": 1, "error": "unsupported_version"}, mode="negotiate")
    with monkeypatch.context() as scoped:
        scoped.setattr(gate.room_catalog, "encode_request", lambda *args: b'{"version":2}')
        assert await lookup() == (501, "501: Not Implemented")
        assert catalog_calls[-1]["result"][0] == 0
    catalog_child({}, mode="failure")
    assert await lookup() == (503, "503: Service Unavailable")
    assert catalog_calls[-1]["result"] == (1, b"")
    catalog_child(b"x" * (512 * 1024 + 1))
    assert await lookup() == (503, "503: Service Unavailable")
    assert "result" not in catalog_calls[-1]
    Path(gate.room_catalog.executable).unlink()
    calls_before = len(catalog_calls)
    assert await lookup() == (501, "501: Not Implemented")
    assert len(catalog_calls) == calls_before        # a missing CLI is never started (AC-W1-d for the catalog)
    print(f"AT-05A-02/03 invalid_responses={len(expected) - 1} HTTP=503 unsupported=501 nonzero=503 output_limit=503 missing=501")


@pytest.mark.parametrize("revocation", ["auth", "scope"])
async def test_shelf_checks_authority_on_both_sides_of_the_child(gate, client, shelf, airport, catalog_child,
                                                           catalog_calls, revocation):
    lookup, ws, device, room, thread, url = shelf
    catalog_child({"version": 1, "items": [TOOL]}, mode="hold")
    assert (await lookup(authenticated=False))[0] == 401
    other_room = await create(client, ws)
    for invalid in (url.replace(room, str(uuid4())), url.replace(room, other_room),
                    url.replace(thread, str(uuid4())), url.removesuffix("alpha") + "default"):
        assert (await lookup(target=invalid))[0] == 403
    assert not catalog_calls and not (airport / "ready").exists()

    pending = asyncio.create_task(lookup())
    try:
        await until((airport / "ready").exists)
        if revocation == "auth":
            gate.auth.revoke(device)
        else:
            await ws.send_json(command("room_archive", id=room, archived=True))
            assert (await client.read(ws))["room"]["archived"]
        (airport / "release").touch()
        status, body = await pending
        assert status == (401 if revocation == "auth" else 403)
        assert TOOL["id"] not in body and TOOL["name"] not in body
        assert len(catalog_calls) == 1 and catalog_calls[0]["result"][0] == 0
        print(f"AT-05A-04 revocation={revocation} initial_children=0 pending_children=1 HTTP={status} items=0")
    finally:
        (airport / "release").touch()
        await asyncio.gather(pending, return_exceptions=True)


@pytest.mark.parametrize(("child_limit", "stop"), [(1, TimeoutError), (10, asyncio.CancelledError)],
                         ids=["capture-timeout", "http-timeout"])
async def test_shelf_deadlines_reap_child_and_helper(gate, shelf, airport, catalog_child, catalog_calls,
                                                    monkeypatch, child_limit, stop):
    lookup, *_ = shelf
    catalog_child({}, mode="deadline")
    gate.room_catalog.timeout = child_limit
    closed_pipes = set()

    class ObservedOutput(subprocess_capture._Output):
        def pipe_connection_lost(self, fd, exc):
            closed_pipes.add(fd)
            super().pipe_connection_lost(fd, exc)

    monkeypatch.setattr(subprocess_capture, "_Output", ObservedOutput)
    assert await lookup() == (503, "503: Service Unavailable")
    assert len(catalog_calls) == 1 and catalog_calls[0]["stop"] is stop
    pids = [int(pid) for pid in (airport / "ready").read_text().split()]
    assert len(pids) == 2 and {0, 1} <= closed_pipes
    await until(lambda: all(process_exited(pid) for pid in pids))
    print(f"AT-05A-03 {stop.__name__} HTTP=503 items=0 stdin_stdout_closed=1 surviving_processes=0")
