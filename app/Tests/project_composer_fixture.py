"""AT-PD-03A: native composer against an isolated WebSocket and upload endpoint."""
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


async def main(binary, captures, legacy=False, entry=False):
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / "schemas/hejo-wire-v1.json").read_text())
    input_frame = validator(schema, "client")
    output_frame = validator(schema, "server")
    room, other, thread_a, thread_b = [str(uuid.uuid4()) for _ in range(4)]
    token = "fixture-composer-token"
    roster = [
        dict(id="alpha", name="비서실장", aliases=["default"], avatar=None),
        dict(id="beta", name="시험 직원 B", aliases=[], avatar=None),
        dict(id="default", name="기본 역할 표시 이름", aliases=[], avatar=None),
    ]
    rooms = [dict(id=identifier, title=name, description="", lead="beta", members=["alpha", "beta"],
                  picture=None, archived=False)
             for identifier, name in [(room, "시험 프로젝트 A"), (other, "시험 프로젝트 B")]]
    records = [dict(v=1, type="room", seq=i, room=data) for i, data in enumerate(rooms, 1)]
    sent, uploads, errors = [], {}, []
    clients = set()
    rejection = asyncio.Event()

    def message(employee, thread, text, room_id=None, request_id=None):
        data = dict(v=1, type="message", seq=len(records) + 1, msg_id=str(uuid.uuid4()),
                    employee=employee, thread=thread, text=text, role="owner",
                    files=[], buttons=[], reply_state=None, ts="2026-01-01T00:00:00Z")
        if room_id:
            data["room"] = room_id
        if request_id:
            data["client_msg_id"] = request_id
        records.append(data)
        return data

    message("beta", thread_a, "첫 스레드", room)
    message("alpha", thread_b, "둘째 스레드", room)

    async def websocket(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        clients.add(ws)

        async def emit(frame):
            output_frame.validate(frame)
            await ws.send_json(frame)

        try:
            hello = await ws.receive_json()
            input_frame.validate(hello)
            assert "project_chief_request" in hello["features"]
            await emit(dict(v=1, type="welcome", device_id="fixture-device", token=token,
                            gate_version="fixture", employees=roster, head_seq=len(records), rooms=rooms,
                            **({} if legacy else {"project_chief_request": True})))
            for row in records[hello["since"]:]:
                await emit(row)
            await emit(dict(v=1, type="sync_done", ref="fixture", through=len(records),
                            head_seq=len(records), more=False))
            async for item in ws:
                if item.type != web.WSMsgType.TEXT:
                    continue
                frame = json.loads(item.data)
                input_frame.validate(frame)
                if await reject_telegram(ws, frame) or frame["type"] in {"pong", "deadlines"}:
                    continue
                assert frame["type"] == "send", frame["type"]
                sent.append(frame)
                if frame["text"] == "실장 실패 시험" and len(sent) == 3:
                    await rejection.wait()
                    await emit(dict(v=1, type="error", code="journal_write_failed", ref=frame["client_msg_id"]))
                    continue
                row = message(frame["employee"], frame["thread"], frame["text"],
                              frame.get("room"), frame["client_msg_id"])
                row["files"] = [uploads[identifier][1] for identifier in frame["files"]]
                await emit(row)
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        except Exception as exc:
            errors.append(repr(exc))
        finally:
            clients.discard(ws)
        return ws

    async def upload(request):
        assert request.headers.get("Authorization") == f"Bearer {token}"
        part = await (await request.multipart()).next()
        data = await part.read()
        attachment = dict(file_id=str(uuid.uuid4()), name=part.filename,
                          mime=part.headers.get("Content-Type", "application/octet-stream"), size=len(data))
        uploads[attachment["file_id"]] = (request.query["employee"], attachment, data)
        return web.json_response(attachment)

    async def checkpoint(request):
        step = request.match_info["step"]
        if step == "reject":
            rejection.set()
        if step == "no-chief":
            for ws in tuple(clients):
                frame = dict(v=1, type="roster", ref="fixture", employees=roster[:2])
                output_frame.validate(frame)
                await ws.send_json(frame)
        return web.json_response(dict(sends=len(sent), uploads=len(uploads)))

    app = web.Application()
    app.router.add_get("/v1/ws", websocket)
    app.router.add_post("/v1/files", upload)
    app.router.add_get("/fixture/{step}", checkpoint)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        address = f"127.0.0.1:{runner.addresses[0][1]}"
        with tempfile.TemporaryDirectory(prefix="hejo-project-composer-") as directory:
            home = Path(directory)
            (home / "fixture.json").write_text(json.dumps(dict(room=room, other=other, a=thread_a, b=thread_b,
                                                              entry="1" if entry else "0", legacy="1" if legacy else "0")))
            process = await asyncio.create_subprocess_exec(
                str(binary.resolve()), "--project-composer", str(home), address, str(captures.resolve()),
                env=dict(os.environ, HERMES_HOME=str(home / "hermes")))
            try:
                code = await asyncio.wait_for(process.wait(), 45)
            except BaseException:
                process.kill()
                await process.wait()
                raise
        assert code == 0 and not errors, (code, errors)
        if entry:
            assert len(sent) == (0 if legacy else 1) and not uploads
            if sent:
                assert sent[0]["employee"] == "default" and sent[0]["project_chief_request"] and "room" not in sent[0]
            print("ENTRY_WIRE_PASS", "legacy", legacy, "sends", len(sent), "uploads", len(uploads))
            return
        if legacy:
            assert not sent and not uploads
            return
        assert len(sent) == 5 and len(uploads) == 4
        chief, reply, rejected, retried, new_post = sent
        assert [item["text"] for item in sent] == [
            "@비서실장 요청 원문", "첫 답글 초안", "실장 실패 시험", "실장 실패 시험", "방의 새 글"]
        assert all("room" not in item and item["employee"] == "default" and item["project_chief_request"]
                   for item in (chief, rejected, retried))
        assert len({item["thread"] for item in (chief, rejected, retried)}) == 3
        assert reply["room"] == room and reply["thread"] == thread_a and reply["employee"] == "beta"
        assert new_post["room"] == room and new_post["thread"] not in {thread_a, thread_b}
        assert new_post["employee"] == "beta" and new_post["files"] == []
        for frame, name, content in [(chief, "chief.txt", b"chief"), (reply, "reply.txt", b"reply"),
                                     (rejected, "retry.txt", b"retry"), (retried, "retry.txt", b"retry")]:
            assert len(frame["files"]) == 1
            employee, attachment, data = uploads[frame["files"][0]]
            assert employee == frame["employee"] and attachment["name"] == name and data == content
        destinations = [f'{frame["employee"]}/{frame.get("room", "DM")}/{frame["thread"]}' for frame in sent]
        print("PROJECT_COMPOSER_FIXTURE_PASS sends=5 uploads=4", *destinations, sep="\n")
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2]), "--legacy" in sys.argv[3:], "--entry" in sys.argv[3:]))
