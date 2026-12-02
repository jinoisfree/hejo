import asyncio
from dataclasses import replace
import uuid

from aiohttp import ClientSession
from jsonschema import Draft202012Validator
import pytest

from gate import room_request_approvals as decisions
from gate.room_request_flow import META, Receipt, Status


PREPARE = decisions.Effect.CHECK_DELEGATE_READINESS
EXECUTE = decisions.Effect.RUN_DELEGATED_STEP
RECIPIENT = decisions.Recipient(decisions.RecipientKind.EMPLOYEE, "sample-publisher")
SUMMARY = decisions.MaterialRef("sample-summary", "표·요약", "sample-version-2")
PLAN = decisions.ReferralPlan("sample-publish", "sample-service", frozenset({
    decisions.Referral(decisions.Destination.DELEGATE, RECIPIENT, frozenset({SUMMARY})),
}))
SELECTION = decisions.Selection(decisions.CandidateStatus.ELIGIBLE, PLAN)
PROGRESS = decisions.Progress((
    decisions.PreparedResult("sample-calculate", SUMMARY, "sample-input-1"),
), frozenset({PLAN.step_id}), "게시 연결 없음")


class Service:
    def __init__(self):
        self.calls = []
        self.receipts = {}
        self.drop_response = None
        self.hide_receipt = False
        self.changed = False
        self.gate = None

    async def current(self, state):
        if self.changed:
            return decisions.Selection(decisions.CandidateStatus.FORBIDDEN), None
        return SELECTION, decisions.Preparation(
            state.request, True, True, "sample-ready", service_connected=True, executor=RECIPIENT,
        )

    async def lookup(self, key):
        return Receipt(Status.UNKNOWN) if self.hide_receipt else self.receipts.get(key)

    async def dispatch(self, key, effect, operation, *, prepared_revision):
        entry = self.gate.room_requests._latest(operation.request.id)
        assert entry["job"] == effect.value
        assert entry["effect_key"] == key
        assert entry["state"]["operation"]["round"] == operation.round
        assert operation.plan == PLAN
        assert operation.plan.referrals == {decisions.Referral(
            decisions.Destination.DELEGATE, RECIPIENT, frozenset({SUMMARY}),
        )}
        assert operation.executor == (RECIPIENT if effect is EXECUTE else None)
        assert prepared_revision == ("sample-ready" if effect is EXECUTE else None)
        assert key not in self.receipts, "service called twice for one persisted step"
        self.calls.append(effect)
        receipt = Receipt(Status.DONE, RECIPIENT if effect is EXECUTE else None, "격리 서비스 완료")
        self.receipts[key] = receipt
        if effect is self.drop_response:
            raise OSError("isolated response lost after committing receipt")
        return receipt


async def until(predicate):
    async with asyncio.timeout(3):
        while not predicate():
            await asyncio.sleep(0.01)


async def receive(ws, predicate):
    async with asyncio.timeout(3):
        while True:
            frame = await ws.receive_json()
            assert "_meta" not in frame
            if predicate(frame):
                return frame


async def connect_owner(session, gate, *, token=None, rooms=True):
    ws = await session.ws_connect(f"http://127.0.0.1:{gate.server.port}/v1/ws")
    credential = {"token": token} if token else {"pair_code": gate.auth.pair_code()}
    await ws.send_json({"v": 1, "type": "hello", "device_name": "Fixture", "app_version": "test",
                        "features": ["rooms"] if rooms else [], **credential})
    welcome = await receive(ws, lambda frame: frame["type"] == "welcome")
    await receive(ws, lambda frame: frame["type"] == "sync_done")
    return ws, welcome


async def start_gate(service, *, manual=True, port=0):
    from gateway.config import PlatformConfig
    from gate.adapter import HejoAdapter

    gate = HejoAdapter(
        PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": port}),
        room_request_service=service,
    )
    if service is not None:
        service.gate = gate
    gate.set_authorization_check(
        lambda user, chat_type, chat, *, thread_id: user == "owner" and chat_type == "dm"
        and chat.startswith("room:") and bool(thread_id),
    )

    async def handle(event):
        if not manual:
            return
        src = event.source
        request = decisions.Request(src.message_id, src.chat_id[5:], src.thread_id, src.profile)
        check = decisions.Preparation(request, True, True, service_connected=False)
        assert not await gate.offer_room_request(replace(check, request=replace(request, id="forged-id")), SELECTION, PROGRESS)
        assert await gate.offer_room_request(check, SELECTION, PROGRESS) is (service is not None)

    from gate.tests.support import use_fixture_ingress
    use_fixture_ingress(gate)
    gate.set_message_handler(handle)
    assert await gate.connect()
    if gate._room_request_recovery:
        await gate._room_request_recovery
    return gate


async def offer(ws):
    await ws.send_json({"v": 1, "type": "room_save", "title": "작업 방", "members": ["alpha", "beta"], "lead": "alpha"})
    room = (await receive(ws, lambda frame: frame["type"] == "room"))["room"]["id"]
    thread = str(uuid.uuid4())
    origin = await send_request(ws, room, thread)
    return room, thread, origin["msg_id"]


async def send_request(ws, room, thread, *, client_msg_id=None):
    await ws.send_json({"v": 1, "type": "send", "employee": "alpha", "room": room, "thread": thread,
                        "text": "요약을 게시해 줘", "client_msg_id": client_msg_id or str(uuid.uuid4())})
    return await receive(ws, lambda frame: frame.get("role") == "owner")


async def click(ws, question, label="승인"):
    button = next(item for item in question["buttons"] if item["label"] == label)
    await ws.send_json({"v": 1, "type": "click", "id": str(uuid.uuid4()), "msg_id": question["msg_id"], "button_id": button["id"]})


@pytest.mark.asyncio
@pytest.mark.parametrize("lost", [PREPARE, EXECUTE])
async def test_room_approval_restarts_with_one_execution_and_report(registered, monkeypatch, lost):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = Service()
    service.drop_response = lost
    gate = await start_gate(service)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            token = welcome["token"]
            duplicate, _ = await connect_owner(session, gate, token=token)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert first["thread"] == thread and "sample-version-2" in first["text"] and not service.calls
            await asyncio.gather(click(owner, first), click(duplicate, first))

            if lost is PREPARE:
                await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "awaiting_outcome")
                assert service.calls == [PREPARE]
                await gate.disconnect()
                gate = await start_gate(service)
                owner, _ = await connect_owner(session, gate, token=token)
                duplicate, _ = await connect_owner(session, gate, token=token)
                question_id = gate.room_requests._latest(request)["question"]
                second = gate.journal.message(question_id)
            else:
                second = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert second["thread"] == thread and second["msg_id"] != first["msg_id"]
            assert second["text"].splitlines() == [
                "승인된 수임자 · sample-publisher", "위임한 단계 · sample-publish", "맡긴 단계만 실행할까요?",
            ]
            assert service.calls == [PREPARE]
            await click(owner, first)
            await asyncio.gather(click(owner, second), click(duplicate, second))

            if lost is EXECUTE:
                await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "awaiting_outcome")
                service.hide_receipt = True
                await gate.disconnect()
                gate = await start_gate(service)
                assert gate.room_requests._latest(request)["state"]["phase"] == "awaiting_outcome"
                assert service.calls == [PREPARE, EXECUTE]
                service.hide_receipt = False
                await gate.disconnect()
                gate = await start_gate(service)
            await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "finished")
            await gate.room_requests.recover()
            reports = [row for row in gate.journal.page(0) if row.get("text", "").startswith("위임한 단계가 완료")]
            assert len(reports) == 1 and (reports[0]["room"], reports[0]["thread"]) == (room, thread)
            assert service.calls == [PREPARE, EXECUTE]
            assert all("_meta" not in row for row in gate.journal.page(0))
            assert any(META in row.get("_meta", {}) for row in gate.journal.records)
            from gate.server import SCHEMA
            validate = Draft202012Validator({**SCHEMA, "oneOf": [{"$ref": "#/$defs/serverFrame"}]})
            for frame in gate.journal.page(0):
                validate.validate(frame)
            legacy, _ = await connect_owner(session, gate, token=token, rooms=False)
            await legacy.send_json({"v": 1, "type": "sync", "id": "sample-replay", "since": 0})
            projected = await receive(legacy, lambda frame: frame["type"] == "delete")
            assert "text" not in projected
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_room_approval_revoked_device_and_changed_selection_do_not_dispatch(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = Service()
    gate = await start_gate(service)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            _, _, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            current = service.current

            async def changed_selection(state):
                return decisions.Selection(decisions.CandidateStatus.ELIGIBLE, ALTERNATE_PLAN), None

            monkeypatch.setattr(service, "current", changed_selection)
            await click(owner, first)
            # The roster response on this socket follows the attempted click.
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            await receive(owner, lambda frame: frame["type"] == "roster")
            monkeypatch.setattr(service, "current", current)
            gate.auth.revoke(welcome["device_id"])
            await click(owner, first)
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            await receive(owner, lambda frame: frame["type"] == "roster")
            assert gate.room_requests._latest(request)["state"]["phase"] == "awaiting_referral_approval"
            assert service.calls == []
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("supported", [False, True])
async def test_without_discovery_no_request_journal_is_written(registered, monkeypatch, supported):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    gate = await start_gate(Service() if supported else None, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            await offer(owner)
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            await receive(owner, lambda frame: frame["type"] == "roster")
            assert [row["type"] for row in gate.journal.records] == ["room", "message"]
            assert all(META not in row.get("_meta", {}) for row in gate.journal.records)
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("forbidden", [True, False], ids=["forbidden", "unavailable"])
async def test_employee_start_approval_rechecks_policy(registered, monkeypatch, forbidden):
    class StartPolicyService(Service):
        unavailable = False
        alternative_checks = 0

        async def current(self, state):
            if self.unavailable:
                raise OSError("isolated authority lookup failure")
            return await super().current(state)

        async def alternative(self, state):
            self.alternative_checks += 1
            return decisions.Selection(decisions.CandidateStatus.NO_CANDIDATE)

    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = StartPolicyService()
    gate = await start_gate(service)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, first)
            second = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert f"승인된 수임자 · {RECIPIENT.id}" in second["text"]
            service.changed, service.unavailable = forbidden, not forbidden
            await click(owner, second)
            await click(owner, second)
            retired = await receive(owner, lambda frame: frame["type"] == "state" and frame["msg_id"] == second["msg_id"])
            policy_notice = "현재 정책에서 대리 수행을 허용하지 않아요."
            hold_notice = "준비 상태가 바뀌어 실행을 보류했어요."
            notice = await receive(owner, lambda frame: frame.get("text") in (policy_notice, hold_notice))
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            await receive(owner, lambda frame: frame["type"] == "roster")
            assert retired["reply_state"] == "answered" and (notice["room"], notice["thread"]) == (room, thread)
            state = gate.room_requests._latest(request)["state"]
            assert service.calls == [PREPARE] and service.alternative_checks == 0
            notices = [row["text"] for row in gate.journal.records if row.get("text") in (policy_notice, hold_notice)]
            if forbidden:
                assert notices == [policy_notice] and notice["reply_state"] == "closed"
                assert (state["phase"], state["blocked"]) == ("blocked", "forbidden")
                assert request not in gate.room_requests._pending()
                print("REQ12 employee-forbidden notices=1 runs=0 alternative-checks=0", flush=True)
            else:
                assert notices == [hold_notice] and state["phase"] == "verifying_preparation"
                service.unavailable = False
                fresh = await receive(owner, lambda frame: bool(frame.get("buttons")))
                assert (fresh["room"], fresh["thread"]) == (room, thread) and fresh["msg_id"] != second["msg_id"]
                assert fresh["text"] == second["text"] and service.calls == [PREPARE]
                await click(owner, fresh)
                await click(owner, fresh)
                result = await receive(owner, lambda frame: frame.get("text", "").startswith("위임한 단계가 완료됐어요."))
                await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
                await receive(owner, lambda frame: frame["type"] == "roster")
                assert (result["room"], result["thread"]) == (room, thread)
                assert service.calls == [PREPARE, EXECUTE] and service.alternative_checks == 0
                assert sum(row.get("text", "").startswith("위임한 단계가 완료됐어요.") for row in gate.journal.records) == 1
                print("REQ12 employee-unavailable fresh-approvals=1 runs-before=0 runs-after=1 reports=1", flush=True)
        finally:
            await gate.disconnect()


ALTERNATE = decisions.Recipient(decisions.RecipientKind.EMPLOYEE, "sample-alternate")
ALTERNATE_SUMMARY = replace(SUMMARY, scope="요약만")
ALTERNATE_PLAN = replace(PLAN, referrals=frozenset({
    decisions.Referral(decisions.Destination.DELEGATE, ALTERNATE, frozenset({ALTERNATE_SUMMARY})),
}))
PARTIAL_PROGRESS = replace(
    PROGRESS,
    prepared=(decisions.PreparedResult("sample-calculate",
                                       decisions.MaterialRef("sample-private-output", "원 거래표", "sample-private-version"),
                                       "sample-input-1"),),
    remaining=PROGRESS.remaining | {"sample-review"},
)


class AutomaticService(Service):
    def __init__(self):
        super().__init__()
        self.fail_first = False
        self.wait_for_dispatch = asyncio.Event()
        self.release_dispatch = None
        self.hide_on_loss = False
        self.discovered = []
        self.dispatched = []
        self.progress = PROGRESS

    async def discover(self, request):
        self.discovered.append(request.id)
        return decisions.Preparation(request, True, True, service_connected=False), SELECTION, self.progress

    async def current(self, state):
        if self.changed or state.plan not in (PLAN, ALTERNATE_PLAN):
            return decisions.Selection(decisions.CandidateStatus.FORBIDDEN), None
        return decisions.Selection(decisions.CandidateStatus.ELIGIBLE, state.plan), decisions.Preparation(
            state.request, True, True, "sample-ready", service_connected=True, executor=state.plan.delegate,
        )

    async def alternative(self, state):
        return decisions.Selection(decisions.CandidateStatus.ELIGIBLE, ALTERNATE_PLAN)

    async def dispatch(self, key, effect, operation, *, prepared_revision):
        self.calls.append((effect, operation.plan.delegate))
        self.dispatched.append((effect, operation))
        if effect is EXECUTE:
            assert prepared_revision == "sample-ready" and operation.executor == operation.plan.delegate
            self.wait_for_dispatch.set()
            if self.release_dispatch is not None:
                await self.release_dispatch.wait()
        assert key not in self.receipts
        assert self.gate.room_requests._latest(operation.request.id)["effect_key"] == key
        if self.fail_first and effect is PREPARE and operation.plan == PLAN:
            receipt = Receipt(Status.NO_EFFECT)
        else:
            receipt = Receipt(Status.DONE, operation.executor, "격리 완료")
        self.receipts[key] = receipt
        if self.hide_on_loss and effect is EXECUTE:
            self.hide_receipt = True
            raise OSError("isolated lost response")
        return receipt


class DelegationAuthorityService(AutomaticService):
    plan = PLAN
    executor = RECIPIENT
    selection_status = decisions.CandidateStatus.ELIGIBLE
    alternative_checks = 0

    async def discover(self, request):
        check = decisions.Preparation(request, True, True, service_connected=False)
        return check, decisions.Selection(decisions.CandidateStatus.ELIGIBLE, self.plan), self.progress

    async def current(self, state):
        assert state.plan == self.plan
        if self.selection_status is not decisions.CandidateStatus.ELIGIBLE:
            return decisions.Selection(self.selection_status), None
        recipient = self.plan.delegate
        executor_room = recipient.id if recipient.kind is decisions.RecipientKind.ROOM else None
        check = decisions.Preparation(state.request, True, True, "sample-ready", service_connected=True,
                                      executor=self.executor, executor_room_id=executor_room)
        return decisions.Selection(self.selection_status, self.plan), check

    async def alternative(self, state):
        self.alternative_checks += 1
        return await super().alternative(state)

    async def offer(self, owner, recipient_kind):
        if recipient_kind is decisions.RecipientKind.ROOM:
            await owner.send_json({"v": 1, "type": "room_save", "title": "위임 수신 방",
                                   "members": ["alpha", "beta"], "lead": "beta"})
            target = (await receive(owner, lambda frame: frame["type"] == "room"))["room"]["id"]
            recipient = decisions.Recipient(recipient_kind, target)
            referral, = PLAN.referrals
            self.plan = replace(PLAN, referrals=frozenset({replace(referral, recipient=recipient)}))
            self.executor = decisions.Recipient(decisions.RecipientKind.EMPLOYEE, "beta")
        return await offer(owner)


@pytest.mark.asyncio
@pytest.mark.parametrize("recipient_kind", [decisions.RecipientKind.EMPLOYEE, decisions.RecipientKind.ROOM])
@pytest.mark.parametrize("has_alternate", [True, False, None], ids=["alternate", "no-candidate", "no-search"])
@pytest.mark.parametrize("boundary", ["referral", "start", "retry"])
async def test_delegation_handles_missing_candidate(registered, monkeypatch, recipient_kind, has_alternate, boundary):
    class MissingCandidateService(DelegationAuthorityService):
        reads = []

        async def current(self, state):
            self.reads.append((state.phase, self.selection_status))
            return await super().current(state)

        async def alternative(self, state):
            selection = await super().alternative(state)
            if has_alternate:
                return selection
            return decisions.Selection(decisions.CandidateStatus.NO_CANDIDATE)

    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = MissingCandidateService()
    if has_alternate is None:
        monkeypatch.setattr(service, "alternative", None)
    service.progress = PARTIAL_PROGRESS
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, request = await service.offer(owner, recipient_kind)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert service.plan.delegate.id in first["text"]
            saved = gate.room_requests._latest(request)["state"]
            stale = first
            calls_before = []
            if boundary != "referral":
                await click(owner, first)
                stale = await receive(owner, lambda frame: "승인된 수임자" in frame.get("text", ""))
                calls_before = [(PREPARE, service.plan.delegate)]
            questions_before = [row["msg_id"] for row in gate.journal.records if row.get("buttons")]
            assert service.calls == calls_before
            service.selection_status = decisions.CandidateStatus.NO_CANDIDATE
            if boundary == "retry":
                service.selection_status = decisions.CandidateStatus.UNAVAILABLE
            await click(owner, stale)
            await click(owner, stale)
            retired = await receive(owner, lambda frame: frame["type"] == "state" and frame["msg_id"] == stale["msg_id"])
            assert retired["reply_state"] == "answered" and retired["room"] == room
            if boundary == "retry":
                await receive(owner, lambda frame: frame.get("text") == "준비 상태가 바뀌어 실행을 보류했어요.")
                assert gate.room_requests._latest(request)["state"]["phase"] == "verifying_preparation"
                assert (decisions.Phase.AWAITING_START_APPROVAL, decisions.CandidateStatus.UNAVAILABLE) in service.reads
                service.selection_status = decisions.CandidateStatus.NO_CANDIDATE
            notice = "다른 수임자를 찾지 못했어요.\n보존한 준비 단계: sample-calculate"
            result = await receive(owner, lambda frame: bool(frame.get("buttons")) or frame.get("text") == notice)
            assert (result["room"], result["thread"]) == (room, thread) and result["msg_id"] not in questions_before
            assert "원 거래표" not in result["text"] and result["files"] == []
            state = gate.room_requests._latest(request)["state"]
            assert state["progress"] == saved["progress"] and request not in gate.room_requests._pending()
            checked_phase = {
                "referral": decisions.Phase.AWAITING_REFERRAL_APPROVAL,
                "start": decisions.Phase.AWAITING_START_APPROVAL,
                "retry": decisions.Phase.VERIFYING_PREPARATION,
            }[boundary]
            assert (checked_phase, decisions.CandidateStatus.NO_CANDIDATE) in service.reads

            head = gate.journal.head
            await gate.room_requests.recover()
            await click(owner, stale)
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            await receive(owner, lambda frame: frame["type"] == "roster")
            assert gate.journal.head == head and service.calls == calls_before
            assert service.alternative_checks == int(has_alternate is not None)
            if has_alternate:
                assert state["phase"] == "awaiting_referral_approval"
                assert state["approval_round"] == saved["approval_round"] + len(questions_before)
                assert f"대리 준비 확인 · {ALTERNATE.id}" in result["text"]
                assert "전달 자료: sample-summary · 요약만 (sample-version-2)" in result["text"]
                assert "표·요약" not in result["text"]
                assert [row["msg_id"] for row in gate.journal.records if row.get("buttons")] == [*questions_before, result["msg_id"]]
                service.plan, service.executor = ALTERNATE_PLAN, ALTERNATE
                service.selection_status = decisions.CandidateStatus.ELIGIBLE
                await click(owner, result)
                await click(owner, result)
                start = await receive(owner, lambda frame: "승인된 수임자" in frame.get("text", ""))
                await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
                await receive(owner, lambda frame: frame["type"] == "roster")
                assert (start["room"], start["thread"]) == (room, thread)
                assert service.calls == [*calls_before, (PREPARE, ALTERNATE)] and service.alternative_checks == 1
                print(f"REQ12 {boundary} {recipient_kind.value} alternate prompts=1 before-new-referral=0 before-new-start=0", flush=True)
                if boundary != "referral":
                    await gate.room_requests.recover()
                    assert service.calls == [*calls_before, (PREPARE, ALTERNATE)]
                    await click(owner, start)
                    await click(owner, start)
                    report = await receive(owner, lambda frame: frame.get("text", "").startswith("위임한 단계가 완료됐어요."))
                    head = gate.journal.head
                    await gate.room_requests.recover()
                    await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
                    await receive(owner, lambda frame: frame["type"] == "roster")
                    assert (report["room"], report["thread"]) == (room, thread) and gate.journal.head == head
                    assert service.calls == [*calls_before, (PREPARE, ALTERNATE), (EXECUTE, ALTERNATE)]
                    assert sum(row.get("text", "").startswith("위임한 단계가 완료됐어요.") for row in gate.journal.records) == 1
                    print(f"REQ12 {boundary} {recipient_kind.value} alternate runs=1 reports=1", flush=True)
            else:
                assert (state["phase"], state["blocked"], result["reply_state"]) == ("blocked", "no_candidate", "closed")
                assert result["buttons"] == [] and sum(row.get("text") == notice for row in gate.journal.records) == 1
                print(f"REQ12 {boundary} {recipient_kind.value} no-candidate notices=1 preserved-preparation=1 "
                      f"referrals=0 runs=0 alternative-checks={service.alternative_checks}", flush=True)
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("recipient_kind", [decisions.RecipientKind.EMPLOYEE, decisions.RecipientKind.ROOM])
@pytest.mark.parametrize("transient", [False, True], ids=["no-search", "retry-search"])
async def test_delegation_no_effect_finishes_without_an_alternative(registered, monkeypatch, recipient_kind, transient):
    class NoEffectService(DelegationAuthorityService):
        search_available = False

        async def dispatch(self, key, effect, operation, *, prepared_revision):
            if effect is not EXECUTE:
                return await super().dispatch(key, effect, operation, prepared_revision=prepared_revision)
            assert operation.executor == self.executor and operation.plan == self.plan
            assert prepared_revision == "sample-ready" and key not in self.receipts
            assert self.gate.room_requests._latest(operation.request.id)["effect_key"] == key
            self.calls.append((effect, operation.plan.delegate))
            self.receipts[key] = Receipt(Status.NO_EFFECT)
            return self.receipts[key]

        async def alternative(self, state):
            self.alternative_checks += 1
            if not self.search_available:
                raise OSError("isolated temporary alternative lookup failure")
            return decisions.Selection(decisions.CandidateStatus.NO_CANDIDATE)

    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = NoEffectService()
    service.progress = PARTIAL_PROGRESS
    if not transient:
        monkeypatch.setattr(service, "alternative", None)
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, request = await service.offer(owner, recipient_kind)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            preserved = gate.room_requests._latest(request)["state"]["progress"]
            await click(owner, first)
            start = await receive(owner, lambda frame: "승인된 수임자" in frame.get("text", ""))
            await click(owner, start)
            await click(owner, start)
            failed = await receive(owner, lambda frame: frame.get("text", "").startswith("작업을 실행하지 않았어요."))
            assert (failed["room"], failed["thread"]) == (room, thread)
            calls = [(PREPARE, service.plan.delegate), (EXECUTE, service.plan.delegate)]
            assert service.calls == calls
            assert sum(receipt.status is Status.NO_EFFECT for receipt in service.receipts.values()) == 1
            notice = "다른 수임자를 찾지 못했어요.\n보존한 준비 단계: sample-calculate"
            if transient:
                await until(lambda: service.alternative_checks > 0)
                assert gate.room_requests._latest(request)["state"]["phase"] == "needs_alternative"
                assert request in gate.room_requests._pending()
                assert not any(row.get("text") == notice for row in gate.journal.records)
                assert service.calls == calls
                service.search_available = True

            result = await receive(owner, lambda frame: frame.get("text") == notice)
            assert (result["room"], result["thread"], result["reply_state"]) == (room, thread, "closed")
            assert result["buttons"] == [] and result["files"] == []
            state = gate.room_requests._latest(request)["state"]
            assert (state["phase"], state["blocked"]) == ("blocked", "no_candidate")
            assert state["progress"] == preserved and request not in gate.room_requests._pending()
            assert gate.journal.message(start["msg_id"])["reply_state"] == "answered"

            head, checks = gate.journal.head, service.alternative_checks
            assert checks >= 2 if transient else checks == 0
            await click(owner, first)
            await click(owner, start)
            await gate.room_requests.recover()
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            await receive(owner, lambda frame: frame["type"] == "roster")
            assert gate.journal.head == head and service.alternative_checks == checks and service.calls == calls
            assert sum(row.get("text") == notice for row in gate.journal.records) == 1
            assert not any(row.get("text", "").startswith("위임한 단계가 완료됐어요.") for row in gate.journal.records)
            print(f"REQ12 no-effect {recipient_kind.value} search-retry={int(transient)} terminal=1 pending=0 "
                  "dispatches=1 additional-executions=0 reports=0", flush=True)
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("recipient_kind", [decisions.RecipientKind.EMPLOYEE, decisions.RecipientKind.ROOM])
@pytest.mark.parametrize("status", [decisions.CandidateStatus.FORBIDDEN, decisions.CandidateStatus.UNAVAILABLE])
async def test_delegation_first_approval_rechecks_policy(registered, monkeypatch, recipient_kind, status):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = DelegationAuthorityService()
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, request = await service.offer(owner, recipient_kind)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert service.plan.delegate.id in first["text"]
            head = gate.journal.head

            async def barrier():
                await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
                await receive(owner, lambda frame: frame["type"] == "roster")

            service.selection_status = status
            await click(owner, first)
            await click(owner, first)
            policy_notice = "현재 정책에서 대리 수행을 허용하지 않아요."
            if status is decisions.CandidateStatus.FORBIDDEN:
                retired = await receive(owner, lambda frame: frame["type"] == "state" and frame["msg_id"] == first["msg_id"])
                denial = await receive(owner, lambda frame: frame.get("text") == policy_notice)
                assert retired["reply_state"] == "answered" and retired["room"] == room
                assert (denial["room"], denial["thread"], denial["reply_state"]) == (room, thread, "closed")
                await barrier()
                state = gate.room_requests._latest(request)["state"]
                assert (state["phase"], state["blocked"]) == ("blocked", "forbidden")
                assert gate.journal.message(first["msg_id"])["reply_state"] == "answered"
                assert sum(row.get("text") == policy_notice for row in gate.journal.records) == 1
                assert service.calls == [] and service.alternative_checks == 0
                print(f"REQ12 first {recipient_kind.value} forbidden notices=1 referrals=0 runs=0 alternative-checks=0", flush=True)
            else:
                await barrier()
                state = gate.room_requests._latest(request)["state"]
                assert (state["phase"], state["blocked"]) == ("awaiting_referral_approval", None)
                assert gate.journal.message(first["msg_id"])["reply_state"] == "asked"
                assert gate.journal.head == head
                service.selection_status = decisions.CandidateStatus.ELIGIBLE
                await gate.room_requests.recover()
                await barrier()
                assert gate.journal.head == head and service.calls == [] and service.alternative_checks == 0
                await click(owner, first)
                second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
                assert (second["room"], second["thread"]) == (room, thread)
                assert service.calls == [(PREPARE, service.plan.delegate)] and service.alternative_checks == 0
                print(f"REQ12 first {recipient_kind.value} unavailable referrals-before-reapproval=0 after-reapproval=1 runs=0", flush=True)
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("recipient_kind", [decisions.RecipientKind.EMPLOYEE, decisions.RecipientKind.ROOM])
async def test_delegation_policy_denial_on_preparation_retry(registered, monkeypatch, recipient_kind):
    class RetryPolicyService(DelegationAuthorityService):
        changing = False

        def __init__(self):
            super().__init__()
            self.reads = []
            self.finish_retry = asyncio.Event()

        async def current(self, state):
            if self.changing:
                self.reads.append(state.phase)
                if state.phase is decisions.Phase.AWAITING_START_APPROVAL:
                    return decisions.Selection(decisions.CandidateStatus.UNAVAILABLE), None
                assert state.phase is decisions.Phase.VERIFYING_PREPARATION
                await self.finish_retry.wait()
                return decisions.Selection(decisions.CandidateStatus.FORBIDDEN), None
            return await super().current(state)

    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = RetryPolicyService()
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, request = await service.offer(owner, recipient_kind)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, first)
            second = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert f"승인된 수임자 · {service.executor.id}" in second["text"]
            service.changing = True
            await click(owner, second)
            retired = await receive(owner, lambda frame: frame["type"] == "state" and frame["msg_id"] == second["msg_id"])
            held = await receive(owner, lambda frame: frame.get("text") == "준비 상태가 바뀌어 실행을 보류했어요.")
            assert retired["reply_state"] == "answered" and (held["room"], held["thread"]) == (room, thread)
            assert request in gate.room_requests._pending()
            await until(lambda: len(service.reads) == 2)
            assert service.reads == [decisions.Phase.AWAITING_START_APPROVAL, decisions.Phase.VERIFYING_PREPARATION]
            print(f"REQ12 {recipient_kind.value}-retry unavailable-then-forbidden pending=1", flush=True)

            service.finish_retry.set()
            policy_notice = "현재 정책에서 대리 수행을 허용하지 않아요."
            denial = await receive(owner, lambda frame: frame.get("text") == policy_notice)
            assert (denial["room"], denial["thread"], denial["reply_state"]) == (room, thread, "closed")
            state = gate.room_requests._latest(request)["state"]
            assert (state["phase"], state["blocked"]) == ("blocked", "forbidden")
            assert request not in gate.room_requests._pending()
            head = gate.journal.head
            await gate.room_requests.recover()
            await click(owner, second)
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            await receive(owner, lambda frame: frame["type"] == "roster")
            assert gate.journal.head == head and len(service.reads) == 2
            assert sum(row.get("text") == policy_notice for row in gate.journal.records) == 1
            assert service.calls == [(PREPARE, service.plan.delegate)] and service.alternative_checks == 0
            print(f"REQ12 {recipient_kind.value}-retry notices=1 runs=0 alternative-checks=0 pending=0 duplicate=0", flush=True)
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_normal_delivery_looks_up_alternative_and_repeated_work(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = AutomaticService()
    service.fail_first = True
    service.progress = PARTIAL_PROGRESS
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert service.discovered == [request] and service.calls == []
            assert "상시 도구" not in first["text"]
            assert "준비한 단계: sample-calculate" in first["text"] and "전달 자료: sample-summary · 표·요약" in first["text"]
            saved_progress = gate.room_requests._latest(request)["state"]["progress"]
            await click(owner, first)
            alternate = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert (alternate["room"], alternate["thread"]) == (room, thread)
            assert "대리 준비 확인 · sample-alternate" in alternate["text"]
            assert "전달 자료: sample-summary · 요약만 (sample-version-2)" in alternate["text"]
            assert "표·요약" not in alternate["text"] and RECIPIENT.id not in alternate["text"]
            assert service.calls == [(PREPARE, RECIPIENT)]
            assert gate.room_requests._latest(request)["state"]["progress"] == saved_progress
            await click(owner, first)
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            await receive(owner, lambda frame: frame["type"] == "roster")
            assert service.calls == [(PREPARE, RECIPIENT)]
            await click(owner, alternate)
            start = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert service.calls == [(PREPARE, RECIPIENT), (PREPARE, ALTERNATE)]
            assert (start["room"], start["thread"]) == (room, thread)
            assert start["text"].splitlines() == [
                "승인된 수임자 · sample-alternate", "위임한 단계 · sample-publish", "맡긴 단계만 실행할까요?",
            ]
            assert all(question["files"] == [] and "sample-private" not in question["text"]
                       and "원 거래표" not in question["text"] and "sample-review" not in question["text"]
                       for question in (first, alternate, start))
            await click(owner, start)
            await click(owner, start)
            report = await receive(owner, lambda frame: "위임한 단계가 완료" in frame.get("text", ""))
            assert (report["room"], report["thread"]) == (room, thread)
            assert gate.room_requests._latest(request)["state"]["progress"] == saved_progress
            assert [(effect, operation.plan) for effect, operation in service.dispatched] == [
                (PREPARE, PLAN), (PREPARE, ALTERNATE_PLAN), (EXECUTE, ALTERNATE_PLAN),
            ]
            assert sum("위임한 단계가 완료" in row.get("text", "") for row in gate.journal.records) == 1
            print("REQ11C_PARTIAL alternate_before_approval=0 start_before_click=0 execution=1 original_report=1")
            client_id = str(uuid.uuid4())
            distinct = await send_request(owner, room, thread, client_msg_id=client_id)
            suggested = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert "상시 도구 제작" not in suggested["text"]
            assert [button["label"] for button in suggested["buttons"]] == ["승인", "거절"]
            assert service.discovered == [request, distinct["msg_id"]]
            await send_request(owner, room, thread, client_msg_id=client_id)
            assert service.discovered == [request, distinct["msg_id"]]
            assert service.calls == [(PREPARE, RECIPIENT), (PREPARE, ALTERNATE), (EXECUTE, ALTERNATE)]
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_service_wait_does_not_block_other_room_and_unknown_result_is_polled(registered, monkeypatch):
    class LostReceiptService(AutomaticService):
        tracked = None
        unknown_lookups = []
        unknown_authority_checks = 0
        alternative_checks = 0

        async def current(self, state):
            if state.request.id == self.tracked and self.hide_receipt:
                self.unknown_authority_checks += 1
                return decisions.Selection(decisions.CandidateStatus.NO_CANDIDATE), None
            return await super().current(state)

        async def lookup(self, key):
            if self.hide_receipt:
                self.unknown_lookups.append(key)
            return await super().lookup(key)

        async def alternative(self, state):
            self.alternative_checks += 1
            return await super().alternative(state)

    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = LostReceiptService()
    service.hide_on_loss = True
    service.release_dispatch = asyncio.Event()
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            _, thread, request = await offer(owner)
            service.tracked = request
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, first)
            start = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, start)
            await asyncio.wait_for(service.wait_for_dispatch.wait(), 2)
            # Use the same connection while execution is stopped on the service.
            async with asyncio.timeout(1):
                other, _, _ = await offer(owner)
            assert other != start["room"] and not service.release_dispatch.is_set()
            service.release_dispatch.set()
            held = await receive(owner, lambda frame: "새 작업은 보류" in frame.get("text", ""))
            assert held["thread"] == thread
            entry = gate.room_requests._latest(request)
            assert entry["state"]["phase"] == "awaiting_outcome"
            await click(owner, start)
            await gate.room_requests.recover()
            await until(lambda: len(service.unknown_lookups) >= 2)
            assert set(service.unknown_lookups) == {entry["effect_key"]}
            assert service.unknown_authority_checks == service.alternative_checks == 0
            assert service.calls == [(PREPARE, RECIPIENT), (EXECUTE, RECIPIENT)]
            service.hide_receipt = False
            report = await receive(owner, lambda frame: "위임한 단계가 완료" in frame.get("text", ""))
            assert report["thread"] == thread
            assert service.calls == [(PREPARE, RECIPIENT), (EXECUTE, RECIPIENT)]
            print("REQ12 unknown retained-key=1 new-authority-checks=0 alternatives=0 executions=1", flush=True)
        finally:
            await gate.disconnect()
