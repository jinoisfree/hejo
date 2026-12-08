"""Native project direct composer against a loopback app protocol peer."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid

from aiohttp import web

from legacy_feature_fixture import reject_telegram
from project_room_creation_fixture import validator


async def main(binary):
    schema = json.loads((Path(__file__).resolve().parents[2] / "schemas/hejo-wire-v1.json").read_text())
    input_frame, output_frame = validator(schema, "client"), validator(schema, "server")
    room, thread = str(uuid.uuid4()), str(uuid.uuid4())
    token = "fixture-direct-token"
    roster = [dict(id=employee, name=name, aliases=[], avatar=None)
              for employee, name in (("alpha", "시험 직원 A"), ("beta", "시험 직원 B"), ("default", "시험 실장"))]
    group = dict(id=room, title="시험 방", description="", lead="alpha", members=["alpha", "beta"],
                 picture=None, archived=False)
    records = [dict(v=1, type="room", seq=1, room=group),
               dict(v=1, type="message", seq=2, msg_id=str(uuid.uuid4()), employee="alpha",
                    room=room, thread=thread, role="employee", text="시험 방 답글", files=[], buttons=[],
                    reply_state=None, ts="2026-01-01T00:00:00Z")]
    allowed, uploads, sent, errors = ["beta"], {}, [], []
    connected = set()
    legacy, present, alpha_present, race = False, True, True, False
    release = asyncio.Event()

    def fields():
        employees = [person for person in roster
                     if (present or person["id"] != "beta") and (alpha_present or person["id"] != "alpha")]
        value = {"employees": employees}
        if not legacy:
            value["project_direct_profiles"] = allowed if present else []
        return value

    async def emit(ws, row):
        output_frame.validate(row)
        await ws.send_json(row)

    async def websocket(request):
        nonlocal race
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        connected.add(ws)
        try:
            hello = await ws.receive_json()
            input_frame.validate(hello)
            assert "project_direct_dm" in hello["features"]
            await emit(ws, dict(v=1, type="welcome", device_id="fixture-device", token=token,
                                gate_version="fixture", head_seq=len(records), rooms=[group], **fields()))
            for row in records[hello["since"]:]:
                await emit(ws, row)
            await emit(ws, dict(v=1, type="sync_done", ref="fixture", through=len(records),
                                head_seq=len(records), more=False))
            async for packet in ws:
                if packet.type != web.WSMsgType.TEXT:
                    continue
                frame = json.loads(packet.data)
                input_frame.validate(frame)
                if await reject_telegram(ws, frame) or frame["type"] in {"deadlines", "pong"}:
                    continue
                if frame["type"] == "roster":
                    await emit(ws, dict(v=1, type="roster", ref=frame["id"], **fields()))
                    continue
                assert frame["type"] == "send", frame
                sent.append(frame)
                assert frame["employee"] == "beta" and "room" not in frame and frame["project_direct_dm"] is True
                assert frame["id"] == frame["client_msg_id"] and str(uuid.UUID(frame["thread"])) == frame["thread"]
                if race:
                    race = False
                    await release.wait()
                    await emit(ws, dict(v=1, type="error", code="project_direct_unavailable", ref=frame["id"]))
                    continue
                assert not legacy and present and allowed == ["beta"]
                result = dict(v=1, type="message", seq=len(records) + 1, msg_id=str(uuid.uuid4()),
                              employee="beta", thread=frame["thread"], role="owner", text=frame["text"],
                              client_msg_id=frame["client_msg_id"], files=[uploads[key] for key in frame["files"]],
                              buttons=[], reply_state=None, ts="2026-01-01T00:00:00Z")
                records.append(result)
                await emit(ws, result)
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        except Exception as error:
            errors.append(repr(error))
        finally:
            connected.discard(ws)
        return ws

    async def upload(request):
        assert request.headers["Authorization"] == f"Bearer {token}" and request.query["employee"] == "beta"
        part = await (await request.multipart()).next()
        data = await part.read()
        info = dict(file_id=str(uuid.uuid4()), name=part.filename, mime="text/plain", size=len(data))
        uploads[info["file_id"]] = info
        return web.json_response(info)

    async def checkpoint(request):
        nonlocal allowed, present, alpha_present, legacy, race
        change = request.match_info["step"]
        if change == "withdraw":
            allowed = []
        if change == "race":
            race = True
        if change == "release":
            release.set()
        if change in {"allow", "remove", "restore"}:
            allowed = ["beta"]
            present = change != "remove"
            for ws in tuple(connected):
                await emit(ws, dict(v=1, type="roster", ref="fixture", **fields()))
        if change in {"remove-excluded", "restore-excluded"}:
            alpha_present = change == "restore-excluded"
            for ws in tuple(connected):
                await emit(ws, dict(v=1, type="roster", ref="fixture", **fields()))
        if change == "legacy":
            legacy = True
        return web.json_response(dict(sends=len(sent), uploads=len(uploads), accepted=len(records) - 2))

    app = web.Application()
    app.router.add_get("/v1/ws", websocket)
    app.router.add_post("/v1/files", upload)
    app.router.add_get("/fixture/{step}", checkpoint)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        address = f"127.0.0.1:{runner.addresses[0][1]}"
        with tempfile.TemporaryDirectory(prefix="hejo-direct-fixture-") as directory:
            home = Path(directory)
            (home / "fixture.json").write_text(json.dumps(dict(room=room, thread=thread)))
            process = await asyncio.create_subprocess_exec(
                str(binary.resolve()), "--project-direct", str(home), address,
                env=dict(os.environ, HERMES_HOME=str(home / "hermes")))
            try:
                code = await asyncio.wait_for(process.wait(), 55)
            except BaseException:
                process.kill()
                await process.wait()
                raise
        assert code == 0 and not errors, (code, errors)
        assert len(uploads) == 2 and len(sent) == 2 and len(records) == 3
        assert [frame["text"] for frame in sent] == ["직접 요청 본문", "늦게 거절된 직접 초안"]
        assert len({frame["thread"] for frame in sent}) == 2
        print("PROJECT_DIRECT_FIXTURE_PASS accepted=1 rejected=1 fallback=0 uploads=2")
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
