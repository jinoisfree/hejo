"""AppKit project form through isolated WebSocket frames, including a gate without the capability."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

from aiohttp import web
from jsonschema import Draft202012Validator

from legacy_feature_fixture import reject_telegram


def validator(schema, kind):
    return Draft202012Validator({**schema, "oneOf": [{"$ref": f"#/$defs/{kind}Frame"}]})


async def main(binary):
    root = Path(__file__).resolve().parents[2]
    schema_path = "schemas/hejo-wire-v1.json"
    current = json.loads((root / schema_path).read_text())
    previous = json.loads(subprocess.check_output(
        ["git", "-C", str(root), "show", f"1d57961dea0730d87e6848a3f94aa44140fe4cb6:{schema_path}"]
    ))
    validate_input = validator(current, "client")
    validate_output = validator(current, "server")
    legacy_input = validator(previous, "client")
    legacy_output = validator(previous, "server")
    requests, journal, errors = [], [], []
    connections = 0
    old_verified = False
    roster = [
        {"id": "alpha", "name": "가짜 직원 A", "aliases": [], "avatar": None},
        {"id": "beta", "name": "가짜 직원 B", "aliases": [], "avatar": None},
    ]

    def record(title, identifier=None):
        room = dict(id=identifier or str(uuid.uuid4()), title=title, members=["alpha", "beta"],
                    lead="alpha", picture=None, description="", archived=False)
        frame = dict(v=1, type="room", seq=len(journal) + 1, room=room)
        journal.append(frame)
        return frame

    async def handler(request):
        nonlocal connections, old_verified
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        connections += 1
        old = connections == 2

        async def emit(frame):
            (legacy_output if old else validate_output).validate(frame)
            await ws.send_json(frame)

        async def command():
            async for item in ws:
                if item.type != web.WSMsgType.TEXT:
                    continue
                frame = json.loads(item.data)
                (legacy_input if old else validate_input).validate(frame)
                if await reject_telegram(ws, frame) or frame["type"] in ("pong", "deadlines"):
                    continue
                return frame
            return None

        async def observed(step):
            assert await command() == dict(v=1, type="roster", id=step)

        try:
            hello = await ws.receive_json()
            (legacy_input if old else validate_input).validate(hello)
            assert "room_create_id" in hello["features"]
            welcome = dict(v=1, type="welcome", device_id="fixture-device", token="fixture-token",
                           gate_version="fixture", employees=roster, head_seq=len(journal),
                           rooms=[row["room"] for row in journal])
            if not old:
                welcome["room_create_id"] = True
            await emit(welcome)
            for row in journal[hello["since"]:]:
                await emit(row)
            await emit(dict(v=1, type="sync_done", ref="hello", through=len(journal),
                            more=False, head_seq=len(journal)))

            if old:
                await observed("legacy-no-create")
                old_verified = True
                await emit(dict(v=1, type="roster", ref="legacy-no-create",
                                employees=[dict(roster[0], name="구판 확인"), roster[1]]))
                assert await command() is None
                return ws

            while (frame := await command()) is not None:
                assert frame["type"] == "room_save" and "id" not in frame
                assert frame["members"] == ["alpha", "beta"] and frame["lead"] == "alpha"
                identifier = frame["create_id"]
                assert str(uuid.UUID(identifier)) == identifier and identifier not in requests
                requests.append(identifier)

                if len(requests) == 1:
                    await emit(dict(v=1, type="error", ref=str(uuid.uuid4()), code="room_not_found"))
                    await emit(dict(v=1, type="error", ref=None, code="invalid_frame"))
                    await emit(record(frame["title"]))
                    await observed("rejection-wait")
                    await emit(dict(v=1, type="error", ref=identifier, code="unknown_employee"))
                elif len(requests) == 2:
                    await emit(dict(v=1, type="error", ref=None, code="invalid_frame"))
                    await emit(record(frame["title"]))
                    await observed("success-wait")
                    await emit(record(frame["title"], identifier))
                elif len(requests) == 3:
                    await emit(record("다른 장치의 방"))
                    await observed("cancelled")
                    await emit(record(frame["title"], identifier))
                elif len(requests) == 4:
                    record(frame["title"], identifier)
                    await ws.close()
                    break
                else:
                    await emit(record(frame["title"], identifier))
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        except Exception as exc:
            errors.append(repr(exc))
        return ws

    app = web.Application()
    app.router.add_get("/v1/ws", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = runner.addresses[0][1]
        with tempfile.TemporaryDirectory(prefix="hejo-project-room-fixture-") as temporary:
            environment = {**os.environ, "HERMES_HOME": str(Path(temporary) / "hermes")}
            process = await asyncio.create_subprocess_exec(
                str(binary.resolve()), "--project-room-create", str(Path(temporary) / "app"),
                f"127.0.0.1:{port}", env=environment
            )
            try:
                code = await asyncio.wait_for(process.wait(), 30)
            except BaseException:
                process.kill()
                await process.wait()
                raise
        assert code == 0 and not errors, (code, errors)
        assert connections == 3 and old_verified and len(requests) == 5 and len(journal) == 7
        assert [row["room"]["id"] for row in journal if row["room"]["id"] in requests] == [
            requests[index] for index in (1, 2, 3, 4)
        ]
        print("PROJECT_ROOM_FIXTURE_PASS requests=5 committed_own=4 other_device=3 old_connection_creates=0")
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
