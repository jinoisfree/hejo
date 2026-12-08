"""Exercise native AppKit navigation with delayed, schema-checked loopback reports."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

from aiohttp import web

from legacy_feature_fixture import reject_telegram
from project_room_creation_fixture import validator


SCENARIOS = ("existing", "new", "manual", "replay", "legacy", "other-device", "duplicate", "new-request", "hidden", "deleted", "legacy-send")
FEATURE = "project_report_follow"


def identifier():
    return str(uuid.uuid4())


async def run(binary, output, scenario, schemas):
    client, server, parent_client, parent_server = schemas
    ids = {name + field: identifier() for name in ("source", "target", "other") for field in ("Room", "Thread")}
    ids.update(scenario="existing" if scenario == "legacy-send" else scenario, report=identifier(), barrier=identifier())
    if scenario == "legacy-send":
        ids["followup"] = "legacy"
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        ids["capture"] = str(output / (scenario + ".png"))
    people = [dict(id=employee, name=name, aliases=[], avatar=None)
              for employee, name in (("alpha", "시험 직원 A"), ("beta", "시험 직원 B"), ("default", "시험 실장"))]
    rooms = [dict(id=ids[name + "Room"], title=title, description="", lead="beta", members=["alpha", "beta"],
                  picture=None, archived=False)
             for name, title in (("source", "출발 방"), ("target", "보고 방"), ("other", "다른 방"))]
    records, receipts, sent, errors = [], [], [], []
    sockets = {}
    report = None
    token = "fixture-report-follow"

    def message(thread, text, *, employee="beta", msg_id=None, **fields):
        row = dict(v=1, type="message", seq=len(records) + 1, msg_id=msg_id or identifier(),
                   employee=employee, thread=thread, role="employee", text=text, files=[], buttons=[],
                   reply_state=None, ts="2026-01-01T00:00:00Z")
        row.update(fields)
        records.append(row)
        return row

    for room in rooms:
        records.append(dict(v=1, type="room", seq=len(records) + 1, room=room))
    for name in ("source", "target", "other"):
        thread = identifier() if scenario == "new" and name == "target" else ids[name + "Thread"]
        message(thread, "기존 방 기록", room=ids[name + "Room"])

    fields = {"employees": people, "project_direct_profiles": ["beta"]}

    async def emit(ws, frame):
        server.validate(frame)
        if scenario in {"legacy", "legacy-send"}:
            parent_server.validate(frame)
        if not ws.closed:
            await ws.send_json(frame)

    async def publish(frame, source=None):
        for ws, negotiated in tuple(sockets.items()):
            await emit(ws, dict(frame, project_report_for=source) if source and negotiated else frame)

    async def websocket(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        try:
            hello = await ws.receive_json()
            client.validate(hello)
            assert FEATURE in hello["features"] and "project_followup_for" in hello["features"]
            identity = hello["device_name"]
            assert identity in {"origin", "observer"}
            negotiated = scenario != "legacy"
            welcome = dict(v=1, type="welcome", device_id=identity, gate_version="fixture",
                           rooms=rooms, head_seq=len(records), **fields)
            if "pair_code" in hello:
                welcome["token"] = token
            else:
                assert hello.get("token") == token
            if negotiated:
                welcome[FEATURE] = True
            await emit(ws, welcome)
            for frame in records[hello["since"]:]:
                await emit(ws, frame)
            await emit(ws, dict(v=1, type="sync_done", ref="hello", through=len(records),
                                head_seq=len(records), more=False))
            sockets[ws] = negotiated
            async for packet in ws:
                if packet.type != web.WSMsgType.TEXT:
                    continue
                frame = json.loads(packet.data)
                client.validate(frame)
                if await reject_telegram(ws, frame) or frame["type"] in {"deadlines", "pong"}:
                    continue
                if frame["type"] == "roster":
                    await emit(ws, dict(v=1, type="roster", ref=frame["id"], **fields))
                    continue
                if scenario == "legacy-send" and frame.get("room") == ids["targetRoom"]:
                    parent_client.validate(frame)
                    assert frame["thread"] == ids["targetThread"] and "project_followup_for" not in frame
                    sent.append(frame)
                    await publish(message(frame["thread"], frame["text"], room=frame["room"],
                                          role="owner", client_msg_id=frame["client_msg_id"]))
                    continue
                assert frame["type"] == "send" and frame["project_direct_dm"] and identity == "origin", frame
                assert frame["employee"] == "beta" and not frame["files"] and "room" not in frame
                sent.append(frame)
                original = message(frame["thread"], frame["text"], role="owner", client_msg_id=frame["client_msg_id"])
                receipts.append(original)
                await publish(original)
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        except Exception as exc:
            errors.append(repr(exc))
        finally:
            sockets.pop(ws, None)
        return ws

    async def step(request):
        nonlocal report
        name = request.match_info["step"]
        if name == "ordinary":
            await publish(message(receipts[0]["thread"], "일반 직원 답변"))
        elif name in {"report", "offline"}:
            assert report is None and receipts
            if scenario == "deleted":
                deleted = dict(v=1, type="room_deleted", seq=len(records) + 1, id=ids["targetRoom"])
                records.append(deleted)
                await publish(deleted)
                await publish(message(receipts[0]["thread"], "삭제 뒤 확인", msg_id=ids["barrier"]))
                return web.Response(text="ok")
            report = message(ids["targetThread"], "목적지에 저장한 결과", room=ids["targetRoom"], msg_id=ids["report"])
            if name == "report":
                await publish(report, receipts[0]["msg_id"])
        elif name == "duplicate":
            await publish(report, receipts[0]["msg_id"])
            await publish(message(receipts[0]["thread"], "중복 뒤 확인", msg_id=ids["barrier"]))
        else:
            return web.Response(status=404)
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/v1/ws", websocket)
    app.router.add_get("/fixture/{step}", step)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        address = f"127.0.0.1:{runner.addresses[0][1]}"
        with tempfile.TemporaryDirectory(prefix="hejo-follow-fixture-") as directory:
            home = Path(directory)
            (home / "fixture.json").write_text(json.dumps(ids))
            process = await asyncio.create_subprocess_exec(
                str(binary), "--project-report-follow", str(home), address,
                env=dict(os.environ, HERMES_HOME=str(home / "hermes")))
            try:
                code = await asyncio.wait_for(process.wait(), 40)
            except BaseException:
                if process.returncode is None:
                    process.kill()
                await process.wait()
                raise
        assert code == 0 and not errors, (scenario, code, errors)
        assert len(sent) == {"new-request": 2, "legacy-send": 3}.get(scenario, 1)
        assert (report is None) == (scenario == "deleted")
        print(f"PROJECT_REPORT_FOLLOW_FIXTURE_PASS {scenario} requests={len(sent)} reports={int(report is not None)} uploads=0",
              flush=True)
    finally:
        await runner.cleanup()


async def main(binary, output, scenarios):
    root = Path(__file__).resolve().parents[2]
    path = "schemas/hejo-wire-v1.json"
    current = json.loads((root / path).read_text())
    parent = json.loads(subprocess.check_output(
        ["git", "-C", str(root), "show", f"2c1584fc07fa7ce0c65c5d45ce89d2c7849dd961:{path}"]
    ))
    schemas = (validator(current, "client"), validator(current, "server"),
               validator(parent, "client"), validator(parent, "server"))
    for scenario in scenarios:
        await run(binary, output, scenario, schemas)


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3:] or SCENARIOS))
