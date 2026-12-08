"""AT-PD-03C against a temporary hub and real gate, with a fake turn sink."""
import asyncio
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


async def reply_probe(address, token, identifiers):
    async with aiohttp.ClientSession() as session:
        for features in (["rooms"], ["rooms", "project_reply_to"]):
            async with session.ws_connect(f"http://{address}/v1/ws") as ws:
                await ws.send_json(dict(v=1, type="hello", token=token, device_name="fixture wire probe",
                                        app_version="fixture", features=features))
                welcome = await ws.receive_json(timeout=5)
                assert ("project_reply_to" in welcome) == ("project_reply_to" in features)
                while (await ws.receive_json(timeout=5))["type"] != "sync_done":
                    pass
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
                   ("room", "other", "approve", "reject", "opinion", "close", "mail", "check", "dm", "prior")}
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
            expect = [("beta", ids["approve"], ids["draft_a"], "승인"),
                      ("beta", ids["reject"], ids["reject_draft"], "거절"),
                      ("alpha", ids["opinion"], ids["opinion_draft"], "검토 의견"),
                      ("alpha", ids["close"], None, "종결 뒤 일반 답글")]
            actual = [row for row in gate.journal.records if row["seq"] > initial]
            assert [(row["employee"], row["thread"], row.get("answer_to"), row["text"]) for row in actual] == expect
            assert all(row["room"] == ids["room"] for row in actual)
            deliveries = [(employee, "room:" + ids["room"], thread, target) for employee, thread, target, _ in expect]
            deliveries[-1] = ("beta", "room:" + ids["room"], ids["close"], None)
            assert hub.deliveries == deliveries
            assert hub.clicks == [(ids["mail_draft"], "확인", "beta")], hub.clicks
            items = hub.state.get(member)["items"]
            assert items["confirm:" + ids["close_draft"]]["v"] == items["confirm:" + ids["prior_draft"]]["v"] == "1"
            assert "confirm:" + ids["open_draft"] not in items and "confirm:" + ids["mail_draft"] not in items
            print("PROJECT_ACTION_FIXTURE_PASS routed=4 explicit_callback=1 legacy_and_wrong_scope_rejected=5")
        finally:
            await gate.cancel_background_tasks()
            await gate.disconnect()
            await hub.stop()
            from gateway.status import flush_runtime_status_async
            assert await flush_runtime_status_async()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2])))
