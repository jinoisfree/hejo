"""AT-PD-04A native project staff preview against an isolated wire and thumbnail endpoint."""
import asyncio
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import uuid
import zlib

from aiohttp import web

from legacy_feature_fixture import reject_telegram
from project_room_creation_fixture import validator


def thumbnail():
    def chunk(kind, content):
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content))

    pixels = b"\x00" + b"\x42\x76\xcc" * 2
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(pixels * 2)) + chunk(b"IEND", b""))


async def main(binary, captures):
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / "schemas/hejo-wire-v1.json").read_text())
    input_frame, output_frame = validator(schema, "client"), validator(schema, "server")
    room, other, thread = [str(uuid.uuid4()) for _ in range(3)]
    token = "fixture-staff-token"
    waiting = [
        dict(id=identifier, name=f"시험 직원 {number}", aliases=[], avatar=None, color=color)
        for number, (identifier, color) in enumerate(zip(
            ("alpha", "worker-g", "worker-b", "worker-h", "worker-c", "worker-f", "worker-d", "worker-e"),
            ("#BE5A60", "#6E78B2", "#447968", "#B75C86", "#93623D", "#6D7396", "#447C93", "#9E641F"),
        ), 1)
    ]
    waiting[0]["avatar"] = "/v1/pictures/employee/alpha"
    chief = dict(id="default", name="시험 기본 프로필", aliases=[], avatar=None)
    rooms = [dict(id=identifier, title=name, description="", lead="alpha", members=["alpha", "default"],
                  picture=None, archived=False)
             for identifier, name in [(room, "시험 프로젝트 A"), (other, "시험 프로젝트 B")]]
    records = [dict(v=1, type="room", seq=i, room=data) for i, data in enumerate(rooms, 1)]
    records.append(dict(v=1, type="message", seq=3, msg_id=str(uuid.uuid4()), role="employee",
                        employee="alpha", room=room, thread=thread, text="선택한 스레드 본문",
                        files=[], buttons=[], reply_state=None, ts="2026-01-01T00:00:00Z"))
    clients, errors = set(), []
    counts = dict(sends=0, uploads=0, pictures=0)

    def roster(count):
        return [waiting[0], chief, *waiting[1:count]]

    async def emit(ws, frame):
        output_frame.validate(frame)
        await ws.send_json(frame)

    async def websocket(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        clients.add(ws)
        try:
            hello = await ws.receive_json()
            input_frame.validate(hello)
            await emit(ws, dict(v=1, type="welcome", device_id="fixture-device", token=token,
                                gate_version="fixture", employees=roster(1), head_seq=len(records), rooms=rooms))
            for row in records[hello["since"]:]:
                await emit(ws, row)
            await emit(ws, dict(v=1, type="sync_done", ref="fixture", through=len(records),
                                head_seq=len(records), more=False))
            async for item in ws:
                if item.type != web.WSMsgType.TEXT:
                    continue
                frame = json.loads(item.data)
                input_frame.validate(frame)
                if await reject_telegram(ws, frame) or frame["type"] in {"pong", "deadlines"}:
                    continue
                if frame["type"] == "send":
                    counts["sends"] += 1
                else:
                    errors.append(frame["type"])
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        except Exception as error:
            errors.append(repr(error))
        finally:
            clients.discard(ws)
        return ws

    async def checkpoint(request):
        step = request.match_info["step"]
        if step in {"1", "7", "8", "no-chief"}:
            employees = waiting if step == "no-chief" else roster(int(step))
            for ws in tuple(clients):
                await emit(ws, dict(v=1, type="roster", ref="fixture", employees=employees))
        return web.json_response(counts)

    async def upload(_):
        counts["uploads"] += 1
        return web.Response(status=400)

    async def picture(request):
        assert request.headers["Authorization"] == f"Bearer {token}"
        counts["pictures"] += 1
        return web.Response(body=thumbnail(), content_type="image/png")

    app = web.Application()
    app.router.add_get("/v1/ws", websocket)
    app.router.add_get("/fixture/{step}", checkpoint)
    app.router.add_post("/v1/files", upload)
    app.router.add_get("/v1/pictures/employee/alpha", picture)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        address = f"127.0.0.1:{runner.addresses[0][1]}"
        with tempfile.TemporaryDirectory(prefix="hejo-project-staff-") as temporary:
            home = Path(temporary)
            (home / "fixture.json").write_text(json.dumps(dict(room=room, other=other, thread=thread)))
            process = await asyncio.create_subprocess_exec(
                str(binary.resolve()), "--project-staff", str(home), address, str(captures.resolve()),
                env=dict(os.environ, HERMES_HOME=str(home / "hermes")))
            try:
                code = await asyncio.wait_for(process.wait(), 50)
            except BaseException:
                process.kill()
                await process.wait()
                raise
        assert code == 0 and not errors, (code, errors)
        assert counts["sends"] == 0 and counts["uploads"] == 0 and counts["pictures"] >= 1, counts
        print(f"PROJECT_STAFF_FIXTURE_PASS sends=0 uploads=0 portrait_reads={counts['pictures']}")
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2])))
