"""AT-PD-01A: real hub and gate on loopback with an isolated journal and roster."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

import aiohttp
from aiohttp import web

from project_room_creation_fixture import validator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from hub.server import Hub
from hub.state import PROJECT_CUTOVER, PROJECT_ROOM_PREFIX


class FixtureHub(Hub):
    def __init__(self, home):
        super().__init__(home)
        self.reads_offline = True
        self.registrations_offline = True
        self.rejected_reads = 0
        self.rejected_registrations = 0
        self.gate = None
        self.ids = {}

    def app(self):
        app = super().app()
        app.router.add_post("/fixture/{step}", self.checkpoint)
        return app

    async def member_state(self, request):
        self.store.device(self.bearer(request))
        if request.method == "GET" and self.reads_offline:
            self.rejected_reads += 1
            return web.json_response({"error": "fixture_offline"}, status=503)
        return await super().member_state(request)

    async def body(self, request):
        data = await super().body(request)
        if request.path == "/v1/me/state" and request.method == "PATCH":
            if self.registrations_offline and any(key.startswith(PROJECT_ROOM_PREFIX) for key in data["items"]):
                self.rejected_registrations += 1
                raise web.HTTPServiceUnavailable()
        return data

    async def row(self, kind, **fields):
        record = await self.gate.journal.append(dict(v=1, type=kind, **fields))
        await self.gate.server.broadcast(record)
        return record

    async def message(self, ident, room, thread, text, role="owner"):
        return await self.row("message", msg_id=ident, employee="alpha", room=self.ids[room],
                              thread=self.ids[thread], role=role, text=text, files=[], buttons=[],
                              reply_state=None, ts="2026-01-01T00:00:00Z")

    async def checkpoint(self, request):
        match request.match_info["step"]:
            case "release-initial":
                assert self.rejected_reads > 0
                self.reads_offline = False
            case "after-cutover":
                await self.row("edit", msg_id="prior-root", room=self.ids["keep"], text="이전 편집 검색어", final=True)
                await self.message("prior-reply", "keep", "prior", "과거 답글 검색어", "employee")
                await self.message("visible-root", "keep", "fresh", "새 프로젝트 검색어")
                await self.message("other-root", "excluded", "other", "미지정 프로젝트 검색어")
                room = self.gate.journal.rooms[self.ids["keep"]]
                await self.row("room", room={**room, "title": "이름 바꾼 프로젝트"})
            case "registration-offline":
                return web.json_response({"rejected": self.rejected_registrations})
            case "release-registrations":
                assert self.rejected_registrations > 0
                self.registrations_offline = False
            case _:
                raise web.HTTPNotFound()
        return web.json_response({"ok": True})


async def old_wire_probe(address, token, ids):
    schema = json.loads(subprocess.check_output(
        ["git", "-C", str(ROOT), "show",
         "056cf0cf9bab17fefa6a59c6219099ebba78552a:schemas/hejo-wire-v1.json"]
    ))
    check = validator(schema, "server")
    async with aiohttp.ClientSession() as session, session.ws_connect(f"http://{address}/v1/ws") as ws:
        await ws.send_json(dict(v=1, type="hello", token=token, device_name="old wire probe",
                                app_version="fixture", since=0, features=["rooms"]))
        welcome = await ws.receive_json(timeout=5)
        check.validate(welcome)
        assert welcome["type"] == "welcome" and "room_create_id" not in welcome
        assert {ids["keep"], ids["excluded"]} <= {room["id"] for room in welcome["rooms"]}
        records = []
        while True:
            row = await ws.receive_json(timeout=5)
            check.validate(row)
            if row["type"] == "sync_done":
                assert not row["more"]
                break
            records.append(row)
        messages = {row["msg_id"]: row for row in records if row["type"] == "message"}
        assert {"prior-root", "prior-reply", "excluded-prior", "visible-root", "other-root"} <= messages.keys()
        assert all(row["type"] not in {"room_deleted", "delete"} for row in records)
        assert all(not row["room"].get("archived") for row in records if row["type"] == "room")
        return records


def seed_old_cutover(hub, token, value):
    # Represent a pre-upgrade document on disk without accepting an invalid PATCH.
    member = hub.store.device(token)[1]
    with hub.state.locked(member) as path:
        document = {"rev": 1, "items": {PROJECT_CUTOVER: dict(v=value, at=1, dev="fixture")}}
        hub.state.write(path, json.dumps(document).encode())


def invalid_v1(room):
    return [
        "broken fixture setting",
        json.dumps([1, room, 0]),
        json.dumps(dict(version=True, room=room, seq=0)),
        json.dumps(dict(version=1.0, room=room, seq=0)),
        json.dumps(dict(version=1, room=room, seq=True)),
        json.dumps(dict(version=1, room=room, seq=0.0)),
        json.dumps(dict(version=1, room=room, seq=-1)),
        json.dumps(dict(version=1, room=room, seq=2 ** 63)),
        json.dumps(dict(version=1, room=room.replace("-", ""), seq=0)),
        json.dumps(dict(version=1, room=room)),
        f'{{"version":1,"room":"{room}","seq":0,}}',
        f'{{"version":1,"room":"{room}","seq":0,"seq":3}}',
        '{"version":2,}',
        '{"version":2,"version":1}',
        '{"version":2.0,"other_data":{}}',
    ]


async def main(binary, output, baseline=None, mode="initial"):
    assert mode in {"initial", "repair", "future"}
    with tempfile.TemporaryDirectory(prefix="hejo-cutover-") as temporary:
        root = Path(temporary)
        hermes = root / "hermes"
        os.environ.update(HERMES_HOME=str(hermes), HEJO_ALLOWED_USERS="owner")
        from gate import register
        from gate.adapter import HejoAdapter
        from gateway.config import PlatformConfig
        from hermes_cli.plugins import PluginContext, PluginManager
        from hermes_cli.plugins_manifest import PluginManifest

        register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
        hub = FixtureHub(root / "hub")
        await hub.start(["127.0.0.1"], 0)
        hub_address = f"127.0.0.1:{hub.port}"
        name, foreign = "fixture-project", "fixture-foreign"
        password = "fixture password"
        first = hub.store.signup(name, password, "fixture first")["token"]
        second = hub.store.login(name, password, "fixture second")["token"]
        other = hub.store.signup(foreign, password, "fixture foreign")["token"]
        future = json.dumps(dict(version=2, other_data={"future": ["retained } , ]", {"x": 1}]}))
        seed_old_cutover(hub, other, "broken fixture setting")
        if mode == "repair":
            seed_old_cutover(hub, first, "broken fixture setting")
        elif mode == "future":
            seed_old_cutover(hub, first, future)
        gate_key = hub.store.link(name, password)
        gate_config = hermes / "hejo" / "hub.json"
        gate_config.parent.mkdir(parents=True)
        gate_config.write_text(json.dumps(dict(url=f"http://{hub_address}", gate_key=gate_key)))
        gate_config.chmod(0o600)
        gate = hub.gate = HejoAdapter(PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0}))
        gate.employees = lambda: [dict(id=identifier, name=f"가짜 직원 {label}", aliases=[], avatar=None)
                                  for identifier, label in [("alpha", "A"), ("beta", "B")]]
        sends = []

        async def record_send(event):
            sends.append(event)

        gate.set_message_handler(record_send)
        assert await gate.connect()
        try:
            gate_address = f"127.0.0.1:{gate.server.port}"
            for key in ("keep", "excluded", "prior", "excluded_prior", "fresh", "other"):
                hub.ids[key] = str(uuid.uuid4())
            for key in ("keep", "excluded"):
                await hub.row("room", room=dict(id=hub.ids[key], title="동명 프로젝트", members=["alpha", "beta"],
                                                lead="alpha", picture=None, description="", archived=False))
            await hub.message("prior-root", "keep", "prior", "이전 프로젝트 기록")
            await hub.message("excluded-prior", "excluded", "excluded_prior", "미지정 이전 기록")
            boundary = gate.journal.head
            settings = root / "fixture.json"
            settings.write_text(json.dumps(dict(**hub.ids, first=first, second=second, foreign=other,
                                                name=name, foreign_name=foreign, boundary=boundary, mode=mode,
                                                invalid=invalid_v1(hub.ids["keep"]), future=future)))
            settings.chmod(0o600)
            process = await asyncio.create_subprocess_exec(
                str(binary.resolve()), "--project-cutover", str(root), hub_address, gate_address, str(output.resolve())
            )
            try:
                code = await asyncio.wait_for(process.wait(), 70)
            except BaseException:
                process.kill()
                await process.wait()
                raise
            assert code == 0, code
            if mode == "future":
                document = hub.state.get(hub.store.device(first)[1])
                assert document["items"][PROJECT_CUTOVER] == dict(v=future, at=1, dev="fixture")
                assert len(gate.journal.records) == boundary and not sends
                print("PROJECT_CUTOVER_FUTURE_PASS existing_value_preserved")
                return
            legacy_records = await old_wire_probe(gate_address, first, hub.ids)
            if baseline:
                legacy = await asyncio.create_subprocess_exec(str(baseline.resolve()), str(root), gate_address,
                                                              str(output.resolve() / "legacy-original-rooms.png"))
                try:
                    assert await asyncio.wait_for(legacy.wait(), 15) == 0
                except asyncio.TimeoutError:
                    legacy.kill()
                    await legacy.wait()
                    raise
            rooms = {row["room"]["id"]: row["room"]["title"] for row in legacy_records if row["type"] == "room"}
            member_id = hub.store.device(first)[1]
            items = hub.state.get(member_id)["items"]
            assert json.loads(items[PROJECT_CUTOVER]["v"]) == dict(version=1, room=hub.ids["keep"], seq=boundary)
            registered = {key.removeprefix(PROJECT_ROOM_PREFIX) for key in items if key.startswith(PROJECT_ROOM_PREFIX)}
            assert len(registered) == 2 and {rooms[key] for key in registered} == {"동시 추가 A", "동시 추가 B"}
            assert len(gate.journal.rooms) == 4 and len(legacy_records) == 11 and not sends
            print(f"PROJECT_CUTOVER_FIXTURE_PASS mode={mode} boundary={boundary} registrations={len(registered)} "
                  f"rejected_patches={hub.rejected_registrations} legacy_records={len(legacy_records)} "
                  "archive_delete=0 sends=0")
        finally:
            await gate.cancel_background_tasks()
            await gate.disconnect()
            await hub.stop()
            from gateway.status import flush_runtime_status_async
            assert await flush_runtime_status_async()


if __name__ == "__main__":
    paths = list(map(Path, sys.argv[1:4]))
    asyncio.run(main(*paths, mode=sys.argv[4] if len(sys.argv) > 4 else "initial"))
