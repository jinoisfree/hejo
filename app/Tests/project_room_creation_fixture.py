"""AppKit project form through isolated WebSocket frames, including an older gate's rejection."""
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
        ["git", "-C", str(root), "show", f"3162b39188085be74a47d68ed906c9a50dc65ff6:{schema_path}"]
    ))
    validate_input = validator(current, "client")
    validate_output = validator(current, "server")
    legacy_input = validator(previous, "client")
    requests, journal, errors = [], [], []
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
        ws = web.WebSocketResponse()
        await ws.prepare(request)

        async def emit(frame):
            validate_output.validate(frame)
            await ws.send_json(frame)

        try:
            hello = await ws.receive_json()
            validate_input.validate(hello)
            await emit(dict(v=1, type="welcome", device_id="fixture-device", token="fixture-token",
                            gate_version="fixture", employees=roster, head_seq=len(journal),
                            rooms=[row["room"] for row in journal]))
            for row in journal[hello["since"]:]:
                await emit(row)
            await emit(dict(v=1, type="sync_done", ref="hello", through=len(journal),
                            more=False, head_seq=len(journal)))
            async for item in ws:
                if item.type != web.WSMsgType.TEXT:
                    continue
                frame = json.loads(item.data)
                validate_input.validate(frame)
                if await reject_telegram(ws, frame) or frame["type"] == "pong":
                    continue
                if frame["type"] == "deadlines":
                    continue
                assert frame["type"] == "room_save" and "id" not in frame
                assert frame["members"] == ["alpha", "beta"] and frame["lead"] == "alpha"
                identifier = frame["create_id"]
                assert str(uuid.UUID(identifier)) == identifier and identifier not in requests
                requests.append(identifier)

                if len(requests) == 1:
                    await emit(record(frame["title"]))
                    await emit(dict(v=1, type="error", ref=str(uuid.uuid4()), code="room_not_found"))
                    await asyncio.sleep(0.65)
                    await emit(dict(v=1, type="error", ref=identifier, code="unknown_employee"))
                elif len(requests) == 3:
                    assert not legacy_input.is_valid(frame)
                    assert legacy_input.is_valid({key: value for key, value in frame.items() if key != "create_id"})
                    await emit(dict(v=1, type="error", ref=None, code="invalid_frame"))
                elif len(requests) == 4:
                    await emit(record("다른 장치의 방"))
                    await asyncio.sleep(0.65)
                    await emit(record(frame["title"], identifier))
                elif len(requests) == 5:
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
        assert len(requests) == 6 and len(journal) == 6
        assert [row["room"]["id"] for row in journal if row["room"]["id"] in requests] == [
            requests[index] for index in (1, 3, 4, 5)
        ]
        print("PROJECT_ROOM_FIXTURE_PASS requests=6 committed_own=4 other_device=2")
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
