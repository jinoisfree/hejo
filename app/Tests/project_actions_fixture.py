"""AT-PD-03C against a temporary hub and real gate, with a fake turn sink."""
import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid

import aiohttp
from aiohttp import web

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from hub.server import Hub
from hub.state import PROJECT_CUTOVER


class ActionHub(Hub):
    def __init__(self, home):
        super().__init__(home)
        self.deliveries = []
        self.clicks = []

    def app(self):
        app = super().app()
        app.router.add_get("/fixture/counts", self.counts)
        return app

    async def counts(self, _):
        return web.json_response(dict(deliveries=len(self.deliveries), clicks=len(self.clicks)))


@asynccontextmanager
async def action_connection(session, address, token, features=("rooms", "project_reply_to")):
    async with session.ws_connect(f"http://{address}/v1/ws") as ws:
        await ws.send_json(dict(v=1, type="hello", token=token, device_name="fixture wire probe",
                                app_version="fixture", features=features))
        welcome = await ws.receive_json(timeout=5)
        assert welcome["type"] == "welcome"
        assert ("project_reply_to" in welcome) == ("project_reply_to" in features)
        while (await ws.receive_json(timeout=5))["type"] != "sync_done":
            pass
        yield ws


async def reply_probe(address, token, identifiers):
    async with aiohttp.ClientSession() as session:
        for features in (("rooms",), ("rooms", "project_reply_to")):
            async with action_connection(session, address, token, features) as ws:
                valid = dict(v=1, type="send", employee="beta", room=identifiers["room"],
                             thread=identifiers["approve"], text="위임되지 않은 답글",
                             answer_to=identifiers["draft_a"])
                invalid = ([valid] if len(features) == 1 else [
                    {**valid, "employee": "alpha"},
                    {**valid, "thread": identifiers["close"]},
                    {**valid, "room": identifiers["other"]},
                    {**valid, "thread": identifiers["mail"], "answer_to": identifiers["mail_draft"]},
                ])
                for frame in invalid:
                    ref = str(uuid.uuid4())
                    await ws.send_json(dict(frame, id=ref, client_msg_id=ref))
                    error = await ws.receive_json(timeout=5)
                    assert error["type"] == "error" and error["ref"] == ref
                    assert error["code"] == ("invalid_frame" if len(features) == 1 else "button_expired")


async def decision_probe(gate, hub, address, first, second, ids):
    def decision(key, text):
        return dict(v=1, type="send", id=str(uuid.uuid4()), client_msg_id=str(uuid.uuid4()), employee="beta",
                    room=ids["room"], thread=ids[key], text=text, answer_to=ids[key + "_draft"])

    async def action_frame(ws):
        async with asyncio.timeout(5):
            while True:
                frame = await ws.receive_json()
                if frame["type"] != "typing":
                    return frame

    async def expired(ws, request):
        error = await action_frame(ws)
        assert (error["type"], error.get("code"), error.get("ref")) == ("error", "button_expired", request["id"]), error

    before = gate.journal.head
    delivered = len(hub.deliveries)
    approval, rejection = decision("race", "승인"), decision("race", "거절")
    lost = decision("retry", "의견")
    dropped = []
    async with aiohttp.ClientSession() as session:
        previous = set(gate.server.connections)
        async with action_connection(session, address, second) as observer:
            observer_conn, = gate.server.connections - previous
            previous = set(gate.server.connections)
            async with action_connection(session, address, first) as sender:
                conn, = gate.server.connections - previous
                assert conn.device_id != observer_conn.device_id
                await asyncio.gather(sender.send_json(approval), observer.send_json(rejection))
                first_seen, second_seen = await asyncio.gather(
                    action_frame(sender), action_frame(observer))
                assert first_seen == second_seen and first_seen["type"] == "message"
                winner = first_seen["client_msg_id"]
                assert winner in (approval["client_msg_id"], rejection["client_msg_id"])
                if winner == approval["client_msg_id"]:
                    await expired(observer, rejection)
                else:
                    await expired(sender, approval)
                assert gate.journal.head == before + 1
                print("PROJECT_ACTION_RACE_PASS devices=2 committed=1 button_expired=1", flush=True)

                original_enqueue = conn.enqueue

                def drop_reply(row):
                    if row.get("client_msg_id") != lost["client_msg_id"]:
                        return original_enqueue(row)
                    dropped.append(row)
                    result = asyncio.get_running_loop().create_future()
                    result.set_result(False)
                    return result

                conn.enqueue = drop_reply
                try:
                    await sender.send_json(lost)
                    saved = await action_frame(observer)
                    assert dropped == [saved] and saved["client_msg_id"] == lost["client_msg_id"], (dropped, saved)
                    assert saved["answer_to"] == lost["answer_to"] and gate.journal.head == before + 2
                finally:
                    conn.enqueue = original_enqueue

            async with action_connection(session, address, first) as reconnected:
                await reconnected.send_json(dict(lost, id=str(uuid.uuid4())))
                replay = await action_frame(reconnected)
                assert replay == saved, (replay, saved)
                stale = decision("retry", "거절")
                await observer.send_json(stale)
                await expired(observer, stale)

    assert gate.journal.head == before + 2
    assert [gate.journal.public(row) for row in gate.journal.records if row["seq"] > before] == [first_seen, saved]
    assert hub.deliveries[delivered:] == [
        ("beta", "room:" + ids["room"], ids[key], ids[key + "_draft"]) for key in ("race", "retry")
    ]
    print("PROJECT_ACTION_RETRY_PASS response_dropped=1 same_id_replayed=1 extra_rows=0 extra_turns=0", flush=True)


async def main(binary, output):
    with tempfile.TemporaryDirectory(prefix="ha-", dir="/tmp") as directory:
        root = Path(directory)
        hermes = root / "hermes"
        os.environ.update(HERMES_HOME=str(hermes), HEJO_ALLOWED_USERS="owner")
        from gate import register
        from gate.adapter import HejoAdapter
        from gateway.config import PlatformConfig
        from hermes_cli.plugins import PluginContext, PluginManager
        from hermes_cli.plugins_manifest import PluginManifest

        register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
        hub = ActionHub(root / "hub")
        await hub.start(["127.0.0.1"], 0)
        name, password = "fixture-actions", "fixture password"
        first = hub.store.signup(name, password, "first fixture")["token"]
        second = hub.store.login(name, password, "second fixture")["token"]
        gate_config = hermes / "hejo" / "hub.json"
        gate_config.parent.mkdir(parents=True)
        gate_config.write_text(json.dumps(dict(url=f"http://127.0.0.1:{hub.port}",
                                               gate_key=hub.store.link(name, password))))
        gate_config.chmod(0o600)
        gate = HejoAdapter(PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0}))
        gate.employees = lambda: [dict(id=identifier, name=f"시험 직원 {label}", aliases=[], avatar=None)
                                  for identifier, label in [("alpha", "A"), ("beta", "B")]]

        async def record(event):
            hub.deliveries.append((event.source.profile, event.source.chat_id,
                                   event.source.thread_id, event.raw_message.get("answer_to")))

        async def workflow(click):
            hub.clicks.append((click["msg_id"], click["label"], click["employee"]))
            return True

        gate.set_message_handler(record)
        gate.register_click_handler("reply", workflow)
        assert await gate.connect()
        try:
            ids = {key: str(uuid.uuid4()) for key in
                   ("room", "other", "approve", "reject", "opinion", "close", "mail", "check", "dm", "prior",
                    "race", "retry")}
            for room in (ids["room"], ids["other"]):
                await gate.journal.append(dict(v=1, type="room", room=dict(
                    id=room, title="행동 시험 방", members=["alpha", "beta"], lead="alpha", archived=False)))

            async def draft(key, text, employee="beta", **extras):
                chat = "alpha" if key == "dm" else "room:" + ids["room"]
                result = await gate.send(chat, text, metadata=dict(thread_id=ids[key], hermes_profile=employee,
                                                                  hejo_reply_state="asked", **extras))
                assert result.success, result
                return result.message_id

            long = "**할 일**\n승인해 주세요.\n\n**본문과 녹색 표시**\n" + "\n".join(
                f"🟢 검토할 시험 문장 {i}의 세부 내용입니다." for i in range(1, 12)
            ) + "\n초안 전문 마지막"
            ids["draft_a"] = await draft("approve", long)
            ids["draft_b"] = await draft("approve", "같은 스레드의 다음 초안", "alpha")
            ids["reject_draft"] = await draft("reject", "거절할 초안")
            ids["opinion_draft"] = await draft("opinion", "의견을 받을 초안", "alpha")
            ids["close_draft"] = await draft("close", "종결할 초안")
            ids["open_draft"] = await draft("close", "같은 스레드의 열린 초안", "alpha")
            ids["prior_draft"] = await draft("prior", "구판에서 확인한 초안")
            mail = "업무 메일 검토\n메모 = 개인(Obsidian 메모), 메모+노션 = 공용(노션+Obsidian 메모), 확인 = 만들지 않음"
            ids["mail_draft"] = await draft("mail", mail, hejo_buttons=[
                dict(label=label, style="default") for label in ("메모", "메모+노션", "확인")
            ])
            ids["check_draft"] = await draft("check", "업무 체크리스트",
                                             hejo_checklist=dict(items=["항목 A"], selected=[], can_skip=False))
            ids["dm_draft"] = await draft("dm", "비프로젝트 기본 확인", "alpha")
            ids["race_draft"] = await draft("race", "두 기기 동시 검토 초안")
            ids["retry_draft"] = await draft("retry", "응답 유실 재시도 초안")
            v1 = json.dumps(dict(version=1, room=ids["room"], seq=0))
            member = hub.store.device(first)[1]
            hub.state.patch(member, {PROJECT_CUTOVER: dict(v=v1, at=1, dev="fixture"),
                                     "confirm:" + ids["prior_draft"]: dict(v="1", at=1, dev="fixture")})
            fixture_file = root / "fixture.json"
            fixture_file.write_text(json.dumps(dict(ids, name=name, first=first, second=second)))
            fixture_file.chmod(0o600)
            address = f"127.0.0.1:{gate.server.port}"
            await reply_probe(address, first, ids)
            initial = gate.journal.head
            process = await asyncio.create_subprocess_exec(
                str(binary.resolve()), "--project-actions", str(root), f"127.0.0.1:{hub.port}", address,
                str(output.resolve()))
            try:
                code = await asyncio.wait_for(process.wait(), 55)
            except BaseException:
                process.kill()
                await process.wait()
                raise
            assert code == 0, code
            expect = [
                ("beta", ids["room"], ids["approve"], ids["draft_a"], "승인"),
                ("beta", ids["room"], ids["reject"], ids["reject_draft"], "거절"),
                ("alpha", ids["room"], ids["opinion"], ids["opinion_draft"], "검토 의견"),
                ("alpha", ids["room"], ids["close"], None, "종결 뒤 일반 답글"),
                ("alpha", ids["room"], ids["close"], ids["open_draft"], "승인"),
                ("alpha", ids["room"], ids["mail"], None, "업무 메일 일반 답글"),
                ("alpha", None, ids["dm"], None, "기존 DM 답글"),
            ]
            actual = [row for row in gate.journal.records if row["seq"] > initial]
            assert [(row["employee"], row.get("room"), row["thread"], row.get("answer_to"), row["text"])
                    for row in actual] == expect, actual
            deliveries = [(employee, "room:" + room if room else employee, thread, target)
                          for employee, room, thread, target, _ in expect]
            for index in (3, 5):
                deliveries[index] = ("beta", *deliveries[index][1:])
            assert hub.deliveries == deliveries, hub.deliveries
            assert hub.clicks == [(ids["mail_draft"], "확인", "beta")], hub.clicks
            items = hub.state.get(member)["items"]
            assert items["confirm:" + ids["close_draft"]]["v"] == items["confirm:" + ids["prior_draft"]]["v"] == "1"
            assert "confirm:" + ids["open_draft"] not in items and "confirm:" + ids["mail_draft"] not in items
            await decision_probe(gate, hub, address, first, second, ids)
            print("PROJECT_ACTION_FIXTURE_PASS app_turns=7 wire_turns=2 explicit_callback=1 legacy_and_wrong_scope_rejected=5")
        finally:
            await gate.cancel_background_tasks()
            await gate.disconnect()
            await hub.stop()
            from gateway.status import flush_runtime_status_async
            assert await flush_runtime_status_async()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2])))
