"""Actual gate and journal with isolated workshop and management receipts."""

import asyncio
from dataclasses import replace
import hashlib
import json
import uuid

from aiohttp import ClientSession
import pytest

from gate import room_request_approvals as decisions
from gate.room_policy import ROOM_POLICY_META
from gate.room_request_flow import Receipt, Status, UsageEvidence
from gate.tests.test_room_request_flow import (
    AutomaticService, EXECUTE, PLAN, PREPARE, PROGRESS, RECIPIENT, SUMMARY,
    click, connect_owner, offer, receive, send_request, start_gate, until,
)

SUBMIT = decisions.Effect.SUBMIT_REFERRALS
RUN = decisions.Effect.RUN_ORIGINAL
POLICY_REF = decisions.MaterialRef("sample-policy", "필요한 최소 차이", "sample-policy-3")
WORKSHOP = decisions.Referral(
    decisions.Destination.WORKSHOP, decisions.Recipient(decisions.RecipientKind.ROOM, "sample-workshop"),
    frozenset({SUMMARY}),
)
MANAGEMENT = decisions.Referral(
    decisions.Destination.MANAGEMENT, decisions.Recipient(decisions.RecipientKind.ROOM, "sample-management"),
    frozenset({POLICY_REF}),
)
PUBLISHED = decisions.MaterialRef("sample-tool", "공방 등록 항목", "sample-tool-2")


class RoutesService(AutomaticService):
    referral_routes = frozenset({decisions.Destination.WORKSHOP, decisions.Destination.MANAGEMENT})
    published_item = PUBLISHED

    def __init__(self, referrals):
        super().__init__()
        self.proposal = replace(PLAN, referrals=frozenset(referrals)) if referrals else PLAN
        self.progress = PROGRESS
        self.workshop = replace(PLAN, referrals=frozenset({WORKSHOP}))
        self.completed = set()
        self.wait_on = None
        self.waiting = None
        self.revoke_on_lookup = False
        self.auto_deliver_workshop = True
        self.publications = {}
        self.assignments = {}

    def workshop_delivery(self, request, referral):
        if referral is None:
            return None
        published = self.publications.get((request.id, referral))
        assigned = None
        if published is not None:
            assigned = self.assignments.get((request.room_id, request.employee_id, published.id))
        return decisions.WorkshopDelivery(request, referral, published, assigned)

    def finish_referral(self, request, referral):
        self.completed.add((request.id, referral))
        if referral.destination is decisions.Destination.WORKSHOP and self.auto_deliver_workshop:
            item = self.published_item
            self.publications[request.id, referral] = item
            self.assignments[request.room_id, request.employee_id, item.id] = item

    async def discover(self, request):
        self.discovered.append(request.id)
        destinations = self.proposal.destinations
        check = decisions.Preparation(
            request, decisions.Destination.WORKSHOP not in destinations,
            decisions.Destination.MANAGEMENT not in destinations, service_connected=False,
        )
        return check, decisions.Selection(decisions.CandidateStatus.ELIGIBLE, self.proposal), self.progress

    async def workshop_option(self, state):
        return decisions.Selection(decisions.CandidateStatus.ELIGIBLE, self.workshop)

    async def current(self, state):
        if self.changed or state.plan not in (PLAN, self.proposal, self.workshop):
            return decisions.Selection(decisions.CandidateStatus.FORBIDDEN), None
        if state.plan.delegate is not None:
            return await super().current(state)
        workshop = state.plan.workshop
        item_ready = workshop is None or (state.request.id, workshop) in self.completed
        management = next((ref for ref in state.plan.referrals if ref.destination is decisions.Destination.MANAGEMENT), None)
        access_ready = management is None or (state.request.id, management) in self.completed
        applied = decisions.AppliedPolicy(state.request.room_id, management) if management is not None and access_ready else None
        return decisions.Selection(decisions.CandidateStatus.ELIGIBLE, state.plan), decisions.Preparation(
            state.request, item_ready, access_ready, "sample-original-ready", service_connected=True, applied_policy=applied,
            workshop_delivery=self.workshop_delivery(state.request, workshop),
        )

    async def lookup(self, key):
        if self.revoke_on_lookup:
            self.changed = True
        return await super().lookup(key)

    async def dispatch(self, key, effect, operation, *, prepared_revision, referral=None, prepared_workshop_item=None):
        if effect in (PREPARE, EXECUTE):
            return await super().dispatch(key, effect, operation, prepared_revision=prepared_revision)
        assert key not in self.receipts
        assert self.gate.room_requests._latest(operation.request.id)["effect_key"] == key
        receipt = Receipt(Status.DONE, detail="격리 원 업무 완료")
        if effect is SUBMIT:
            self.calls.append((effect, referral))
            assert prepared_revision is None and referral in operation.plan.referrals
            if referral == self.wait_on:
                self.waiting = (key, operation.request, referral)
                self.receipts[key] = Receipt(Status.UNKNOWN)
                return self.receipts[key]
            self.finish_referral(operation.request, referral)
        else:
            assert effect is RUN and prepared_revision == "sample-original-ready" and referral is None
            assert all((operation.request.id, expected) in self.completed for expected in operation.plan.referrals)
            delivery = self.workshop_delivery(operation.request, operation.plan.workshop)
            if delivery is not None and (
                prepared_workshop_item is None or delivery.published != prepared_workshop_item
                or delivery.assigned != prepared_workshop_item
            ):
                self.receipts[key] = Receipt(Status.NO_EFFECT)
                return self.receipts[key]
            self.calls.append((effect, referral))
            if delivery is not None:
                receipt = await self.run_workshop(key, operation.request, delivery.assigned)
        self.receipts[key] = receipt
        return receipt

    async def run_workshop(self, key, request, item):
        return Receipt(Status.DONE, detail="격리 원 업무 완료", usage=UsageEvidence(key, request, item, True))

    def release(self):
        key, request, referral = self.waiting
        self.finish_referral(request, referral)
        self.receipts[key] = Receipt(Status.DONE)


async def barrier(socket):
    await socket.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
    await receive(socket, lambda frame: frame["type"] == "roster")


@pytest.mark.asyncio
async def test_workshop_done_without_usage_does_not_report_success(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")

    class MissingUsageService(RoutesService):
        async def run_workshop(self, key, request, item):
            return Receipt(Status.DONE, detail="증거 없는 완료 문구")

    service = MissingUsageService((WORKSHOP,))
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            _, _, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, first)
            second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
            await click(owner, second)
            await until(lambda: service.calls == [(SUBMIT, WORKSHOP), (RUN, None)] and not gate.room_requests._drivers)
            assert gate.room_requests._latest(request)["state"]["phase"] == "awaiting_outcome"
            assert not any("원래 업무가 완료" in row.get("text", "") for row in gate.journal.records)
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_workshop_approved_publication_must_match_target_assignment(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = RoutesService((WORKSHOP,))
    service.auto_deliver_workshop = False
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            service.publications[request, WORKSHOP] = PUBLISHED
            service.assignments[room, "alpha", PUBLISHED.id] = replace(PUBLISHED, version="sample-tool-1")
            await click(owner, first)
            await until(lambda: service.calls == [(SUBMIT, WORKSHOP)] and not gate.room_requests._drivers)
            assert gate.room_requests._latest(request)["state"]["phase"] == "verifying_preparation"
            assert [row["msg_id"] for row in gate.journal.records if row.get("buttons")] == [first["msg_id"]]
            print("WORKSHOP mismatch second-approvals=0 executions=0")

            service.assignments[room, "beta", PUBLISHED.id] = PUBLISHED
            await gate.room_requests.recover()
            assert gate.room_requests._latest(request)["state"]["phase"] == "verifying_preparation"
            assert [row["msg_id"] for row in gate.journal.records if row.get("buttons")] == [first["msg_id"]]
            assert service.calls == [(SUBMIT, WORKSHOP)]

            service.assignments[room, "alpha", PUBLISHED.id] = PUBLISHED
            second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
            assert (second["room"], second["thread"]) == (room, thread)
            assert service.calls == [(SUBMIT, WORKSHOP)]
            entry = gate.room_requests._latest(request)
            assert entry["state"]["prepared_workshop_item"]["version"] == PUBLISHED.version
            await gate.disconnect()
            gate = await start_gate(service, manual=False)
            assert gate.room_requests._latest(request) == entry
            owner, _ = await connect_owner(session, gate, token=welcome["token"])
            await owner.send_json({"v": 1, "type": "sync", "id": "sample-workshop-sync", "since": first["seq"]})
            replayed = await receive(owner, lambda frame: frame.get("msg_id") == second["msg_id"])
            await click(owner, replayed)
            await click(owner, replayed)
            report = await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
            await barrier(owner)
            assert (report["room"], report["thread"]) == (room, thread)
            assert [row["msg_id"] for row in gate.journal.records if row.get("buttons")] == [first["msg_id"], second["msg_id"]]
            assert service.calls == [(SUBMIT, WORKSHOP), (RUN, None)]
            assert sum("원래 업무가 완료" in row.get("text", "") for row in gate.journal.records) == 1
            print("WORKSHOP match second-approvals=1 executions=1 original-reports=1")
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["revoked", "replaced"])
@pytest.mark.parametrize("boundary", ["approval", "lookup", "dispatch"])
async def test_workshop_old_approval_cannot_run_after_delivery_changes(registered, monkeypatch, change, boundary):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")

    class ChangedDelivery(RoutesService):
        request = None
        dispatches = 0

        def change_delivery(self):
            grant = (self.request.room_id, self.request.employee_id, PUBLISHED.id)
            if change == "revoked":
                self.assignments.pop(grant, None)
            else:
                replacement = replace(PUBLISHED, version="sample-tool-3")
                self.publications[self.request.id, WORKSHOP] = replacement
                self.assignments[grant] = replacement

        async def lookup(self, key):
            if boundary == "lookup" and self.request is not None:
                entry = self.gate.room_requests._latest(self.request.id)
                if entry["job"] == RUN.value and entry["effect_key"] == key:
                    self.change_delivery()
            return await super().lookup(key)

        async def dispatch(self, key, effect, operation, **options):
            if effect is RUN:
                self.dispatches += 1
                assert options["prepared_workshop_item"] == PUBLISHED
                if boundary == "dispatch":
                    self.change_delivery()
            return await super().dispatch(key, effect, operation, **options)

    service = ChangedDelivery((WORKSHOP,))
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, first)
            second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
            service.request = decisions.Request(request, room, thread, "alpha")
            if boundary == "approval":
                service.change_delivery()
            await click(owner, second)
            await click(owner, second)
            if boundary == "approval":
                await receive(owner, lambda frame: "실행을 보류" in frame.get("text", ""))
            else:
                await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "needs_alternative")
            await barrier(owner)
            assert service.dispatches == int(boundary == "dispatch")
            assert service.calls == [(SUBMIT, WORKSHOP)]
            assert not any("원래 업무가 완료" in row.get("text", "") for row in gate.journal.records)
            print(f"WORKSHOP {change} boundary={boundary} executions=0 original-reports=0")
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_new_management_request_without_change_ref_has_no_approval(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = RoutesService((replace(MANAGEMENT, materials=frozenset()),))
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            _, _, request = await offer(owner)
            await until(lambda: service.discovered == [request] and not gate.room_requests._discoveries)
            assert gate.room_requests._latest(request) is None
            assert not any(row.get("buttons") for row in gate.journal.records)
            assert service.calls == []
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("phase", [
    decisions.Phase.AWAITING_REFERRAL_APPROVAL, decisions.Phase.REFERRING,
    decisions.Phase.VERIFYING_PREPARATION, decisions.Phase.AWAITING_START_APPROVAL, decisions.Phase.RUNNING_ORIGINAL,
])
async def test_unidentified_legacy_management_approval_replays_without_effects(registered, monkeypatch, phase):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    legacy = replace(MANAGEMENT, materials=frozenset())
    service = RoutesService((legacy,))
    gate = await start_gate(None, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            room, thread, request_id = await offer(owner)
            request = decisions.Request(request_id, room, thread, "alpha")
            plan = service.proposal
            state = decisions.RequestState(request, plan, PROGRESS)
            # Persist the messages and jobs an earlier door could accept.
            await gate.room_requests._write(state, text="이전 정책 요청을 승인할까요?", buttons=True)
            question = gate.journal.records[-1]
            referral = decisions.ApprovalKey(request, decisions.Purpose.REFERRAL, 1, plan)
            if phase is decisions.Phase.REFERRING:
                await gate.room_requests._write(replace(state, phase=phase, operation=referral),
                                               question=question["msg_id"], job=SUBMIT.value)
            if phase in (decisions.Phase.VERIFYING_PREPARATION, decisions.Phase.AWAITING_START_APPROVAL,
                         decisions.Phase.RUNNING_ORIGINAL):
                service.completed.add((request_id, legacy))
                state = replace(state, phase=decisions.Phase.VERIFYING_PREPARATION, operation=referral,
                                completed=plan.destinations)
                await gate.room_requests._write(state, question=question["msg_id"])
            if phase in (decisions.Phase.AWAITING_START_APPROVAL, decisions.Phase.RUNNING_ORIGINAL):
                state = replace(state, phase=decisions.Phase.AWAITING_START_APPROVAL, approval_round=2,
                                prepared_revision="sample-original-ready")
                await gate.room_requests._write(state, text="이전 준비 기록으로 업무를 시작할까요?", buttons=True)
                question = gate.journal.records[-1]
            if phase is decisions.Phase.RUNNING_ORIGINAL:
                start = decisions.ApprovalKey(request, decisions.Purpose.START_ORIGINAL, 2, plan)
                await gate.room_requests._write(replace(state, phase=phase, operation=start),
                                               question=question["msg_id"], job=RUN.value)
            before = gate.journal.records[:]
            await gate.disconnect()
            gate = await start_gate(service, manual=False)
            owner, _ = await connect_owner(session, gate, token=welcome["token"])
            await owner.send_json({"v": 1, "type": "sync", "id": "sample-legacy-sync", "since": 0})
            replayed = await receive(owner, lambda frame: frame.get("msg_id") == question["msg_id"])
            # The public replay adds presentation fields (role, accent, icon ...) to every button; the stored ones are unchanged.
            shown = [{key: button[key] for key in question["buttons"][0]} for button in replayed["buttons"]]
            assert (replayed["room"], replayed["thread"], shown) == (room, thread, question["buttons"])
            await barrier(owner)
            await click(owner, replayed)
            await click(owner, replayed)
            await barrier(owner)
            restored = gate.room_requests._latest(request_id)["state"]["phase"]
            print(f"LEGACY_POLICY {phase.value} replayed=1 state={restored} "
                  f"new-records={len(gate.journal.records) - len(before)} effects={len(service.calls)}")
            assert restored == phase.value
            assert gate.journal.records == before and service.calls == []
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("boundary", ["preparation", "approval", "dispatch"])
async def test_restarted_management_request_requires_same_change_at_each_boundary(registered, monkeypatch, boundary):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    different = replace(MANAGEMENT, materials=frozenset({replace(POLICY_REF, id="sample-other-change")}))

    class ChangeService(RoutesService):
        different_applied = False

        async def lookup(self, key):
            if boundary == "dispatch" and any(
                entry.get("effect_key") == key and entry["job"] == RUN.value for entry in self.gate.room_requests._entries().values()
            ):
                self.different_applied = True
            return await super().lookup(key)

        async def current(self, state):
            selection, check = await super().current(state)
            if self.different_applied and check is not None and check.applied_policy is not None:
                check = replace(check, applied_policy=replace(check.applied_policy, referral=different))
            return selection, check

    service = ChangeService((MANAGEMENT,))
    service.wait_on = MANAGEMENT
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert service.calls == []
            await click(owner, first)
            await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "awaiting_outcome")
            assert service.calls == [(SUBMIT, MANAGEMENT)]
            await gate.disconnect()
            service.release()
            service.different_applied = boundary == "preparation"
            gate = await start_gate(service, manual=False)
            owner, _ = await connect_owner(session, gate, token=welcome["token"])
            if boundary == "preparation":
                assert gate.room_requests._latest(request)["state"]["phase"] == "verifying_preparation"
                assert [row["msg_id"] for row in gate.journal.records if row.get("buttons")] == [first["msg_id"]]
                assert service.calls == [(SUBMIT, MANAGEMENT)]
                service.different_applied = False
            await owner.send_json({"v": 1, "type": "sync", "id": "sample-start-sync", "since": first["seq"]})
            second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
            assert (second["room"], second["thread"]) == (room, thread)
            assert service.calls == [(SUBMIT, MANAGEMENT)]
            service.different_applied = boundary == "approval"
            await click(owner, second)
            await click(owner, second)
            if boundary == "preparation":
                report = await receive(owner, lambda frame: frame.get("text", "").startswith("원래 업무가 완료"))
                assert (report["room"], report["thread"]) == (room, thread)
                assert service.calls == [(SUBMIT, MANAGEMENT), (RUN, None)]
                assert sum(row.get("text", "").startswith("원래 업무가 완료") for row in gate.journal.records) == 1
            else:
                held = "verifying_preparation" if boundary == "approval" else "needs_alternative"
                await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == held)
                assert service.calls == [(SUBMIT, MANAGEMENT)]
                assert not any(row.get("text", "").startswith("원래 업무가 완료") for row in gate.journal.records)
            print(f"POLICY_CHANGE {boundary} submissions={service.calls.count((SUBMIT, MANAGEMENT))} "
                  f"runs={service.calls.count((RUN, None))}")
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("referrals, preparation_lines", [
    ((WORKSHOP,), ["공방에서 준비한 항목이 대상 직원에게 지급됐어요."]),
    ((MANAGEMENT,), ["관리실의 정책 변경이 이 방에 반영됐어요."]),
    ((WORKSHOP, MANAGEMENT), [
        "공방에서 준비한 항목이 대상 직원에게 지급됐어요.",
        "관리실의 정책 변경이 이 방에 반영됐어요.",
    ]),
])
async def test_at11_referrals_prepare_original_with_distinct_receipts(registered, monkeypatch, referrals, preparation_lines):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")

    class EvidenceService(RoutesService):
        evidence_pending = True

        async def current(self, state):
            selection, check = await super().current(state)
            if self.evidence_pending and check is not None:
                if state.plan.workshop is not None:
                    check = replace(check, workshop_delivery=None)
                else:
                    check = replace(check, applied_policy=None)
            return selection, check

    service = EvidenceService(referrals)
    if len(referrals) == 2:
        service.wait_on = WORKSHOP
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            token = welcome["token"]
            duplicate, _ = await connect_owner(session, gate, token=token)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))

            def questions():
                return [row["msg_id"] for row in gate.journal.records
                        if row.get("room") == room and row.get("thread") == thread and row.get("buttons")]

            assert service.calls == []
            for referral in referrals:
                assert referral.recipient.id in first["text"]
                assert all(ref.version in first["text"] for ref in referral.materials)
            await asyncio.gather(click(owner, first), click(duplicate, first))
            if len(referrals) == 2:
                await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "awaiting_outcome")
                before = gate.room_requests._latest(request)
                assert before["state"]["completed"] == ["management"]
                assert service.calls == [(SUBMIT, MANAGEMENT), (SUBMIT, WORKSHOP)]
                assert questions() == [first["msg_id"]]
                await gate.disconnect()
                gate = await start_gate(service, manual=False)
                assert gate.room_requests._latest(request) == before
                owner, _ = await connect_owner(session, gate, token=token)
                duplicate, _ = await connect_owner(session, gate, token=token)
                service.release()
            await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "verifying_preparation")
            assert sorted(service.calls, key=lambda entry: entry[1].destination.value) == [
                (SUBMIT, referral) for referral in sorted(referrals, key=lambda value: value.destination.value)
            ]
            await gate.room_requests.recover()
            assert questions() == [first["msg_id"]]

            service.evidence_pending = False
            second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
            assert (second["room"], second["thread"]) == (room, thread)
            assert second["text"].splitlines() == [*preparation_lines, "원래 업무를 시작할까요?"]
            assert second["files"] == [] and [button["label"] for button in second["buttons"]] == ["승인", "거절"]
            await gate.room_requests.recover()
            assert questions() == [first["msg_id"], second["msg_id"]] and len(service.calls) == len(referrals)
            await asyncio.gather(click(owner, second), click(duplicate, second))
            report = await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
            assert (report["room"], report["thread"]) == (room, thread)
            await barrier(duplicate)
            assert service.calls.count((RUN, None)) == 1
            assert sum("원래 업무가 완료" in row.get("text", "") for row in gate.journal.page(0)) == 1
            assert questions() == [first["msg_id"], second["msg_id"]]
            routes = ",".join(sorted(referral.destination.value for referral in referrals))
            print(f"REQ11_START routes={routes} incomplete=0 ready=1 before_start=0 runs=1 reports=1")
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_at11_management_preparation_uses_policy_saved_in_target_room(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    approved_role = "게시 전에 결과를 검토한다"
    other_role = "게시 전에 형식만 검토한다"

    def material(policy):
        payload = json.dumps(policy, ensure_ascii=False, sort_keys=True).encode()
        return decisions.MaterialRef("sample-policy", "업무 지침 편집", hashlib.sha256(payload).hexdigest())

    approved = material({"instructions": approved_role, "scopes": {"tool": "all"}})

    class JournalService(RoutesService):
        target_at_referral = None

        async def discover(self, request):
            if request.room_id == target:
                return await super().discover(request)

        def observe_policy(self, request):
            journal = self.gate.journal
            revision = journal.room_revisions[request.room_id]
            if self.target_at_referral is None or revision <= self.target_at_referral:
                return revision, None
            record = next(row for row in journal.records if row["seq"] == revision)
            assert record["type"] == "room" and record["room"]["id"] == request.room_id
            stored = record.get("_meta", {}).get(ROOM_POLICY_META)
            if stored is None:
                return revision, None
            assert record["room"]["description"] == stored["instructions"]
            observed = material({key: stored[key] for key in ("instructions", "scopes")})
            return revision, decisions.AppliedPolicy(
                record["room"]["id"], replace(management, materials=frozenset({observed})),
            )

        async def current(self, state):
            revision, applied = self.observe_policy(state.request)
            return decisions.Selection(decisions.CandidateStatus.ELIGIBLE, self.proposal), decisions.Preparation(
                state.request, True, applied is not None, str(revision), service_connected=True, applied_policy=applied,
            )

        async def dispatch(self, key, effect, operation, *, prepared_revision, referral=None):
            if effect is SUBMIT:
                self.target_at_referral = self.gate.journal.room_revisions[operation.request.room_id]
                return await super().dispatch(key, effect, operation, prepared_revision=prepared_revision, referral=referral)
            assert effect is RUN and referral is None and key not in self.receipts
            assert operation.request == decisions.Request(request_id, target, thread, "alpha")
            revision, applied = self.observe_policy(operation.request)
            assert prepared_revision == str(revision) and applied == decisions.AppliedPolicy(target, management)
            self.calls.append((effect, None))
            self.receipts[key] = Receipt(Status.DONE, detail="격리 원 업무 완료")
            return self.receipts[key]

    service = JournalService(())
    gate = await start_gate(service, manual=False)
    management_results = asyncio.Queue()
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            duplicate, _ = await connect_owner(session, gate, token=welcome["token"])

            async def create_room(title):
                await owner.send_json({"v": 1, "type": "room_save", "title": title,
                                       "members": ["alpha", "beta"], "lead": "alpha"})
                room = await receive(owner, lambda frame: frame["type"] == "room" and frame["room"]["title"] == title)
                return room["room"]["id"]

            target = await create_room("작업 방")
            manager = await create_room("관리실")
            management = decisions.Referral(decisions.Destination.MANAGEMENT,
                decisions.Recipient(decisions.RecipientKind.ROOM, manager), frozenset({approved}))
            service.proposal = replace(PLAN, referrals=frozenset({management}))

            async def save_policy(room, prompt):
                base = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room}"
                auth = {"Authorization": "Bearer " + welcome["token"]}
                async with session.post(base + "/permission-preview", headers=auth,
                                        json={"prompt": prompt, "prepare": True}) as response:
                    assert response.status == 200
                    preview = await response.json()
                    assert preview["status"] == "preview"
                async with session.put(base + "/permission-policy", headers=auth,
                                       json={"prompt": prompt, "approval": preview["approval"], "reauth": True}) as response:
                    assert response.status == 200

            await save_policy(target, "업무 지침: 기존 업무 지침\n도구 전체 수정 허용")
            await save_policy(manager, f"위임 등록: ID {target} / 업무 지침 편집 / 직접 적용")

            async def handle(event):
                if event.source.chat_id != f"room:{manager}":
                    return
                prompt = event.raw_message["text"]
                preview = await gate.delegated_room_policy(target, prompt)
                await management_results.put(preview)
                if "approval" in preview:
                    await management_results.put(await gate.delegated_room_policy(target, prompt, approval=preview["approval"]))

            gate.set_message_handler(handle)

            async def apply_from_manager(role):
                prompt = f"업무 지침: {role}\n도구 전체 수정 허용"
                await owner.send_json({"v": 1, "type": "send", "room": manager, "employee": "alpha",
                                       "thread": str(uuid.uuid4()), "client_msg_id": str(uuid.uuid4()), "text": prompt})
                preview = await asyncio.wait_for(management_results.get(), 3)
                assert preview["outcome"] == "direct" and preview["target"]["id"] == target
                assert [effect["after"] for effect in preview["effects"]] == [role]
                applied = await asyncio.wait_for(management_results.get(), 3)
                assert applied["outcome"] == "direct" and applied["state"]["prompt"] == prompt
                assert gate.journal.room_revisions[target] == applied["state"]["revision"]
                assert gate.journal.rooms[target]["description"] == role
                assert gate.journal.room_policies[target].encode() == {
                    "v": 1, "prompt": prompt, "instructions": role, "scopes": {"tool": "all"},
                }

            thread = str(uuid.uuid4())
            request_id = (await send_request(owner, target, thread))["msg_id"]
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert (first["room"], first["thread"]) == (target, thread)
            assert manager in first["text"] and approved.scope in first["text"] and approved.version in first["text"]

            def questions():
                return [row["msg_id"] for row in gate.journal.records if row.get("buttons")
                        and (row.get("room"), row.get("thread")) == (target, thread)]

            await asyncio.gather(click(owner, first), click(duplicate, first))
            await until(lambda: gate.room_requests._latest(request_id)["state"]["phase"] == "verifying_preparation")
            assert service.calls == [(SUBMIT, management)] and questions() == [first["msg_id"]]

            await apply_from_manager(other_role)
            _, wrong_policy = service.observe_policy(decisions.Request(request_id, target, thread, "alpha"))
            assert wrong_policy.referral.materials != {approved}
            await gate.room_requests.recover()
            assert questions() == [first["msg_id"]] and service.calls == [(SUBMIT, management)]

            await apply_from_manager(approved_role)
            await gate.room_requests.recover()
            second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
            assert (second["room"], second["thread"]) == (target, thread)
            assert second["text"].splitlines() == ["관리실의 정책 변경이 이 방에 반영됐어요.", "원래 업무를 시작할까요?"]
            assert questions() == [first["msg_id"], second["msg_id"]] and service.calls == [(SUBMIT, management)]

            await asyncio.gather(click(owner, second), click(duplicate, second))
            report = await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
            assert (report["room"], report["thread"]) == (target, thread)
            head = gate.journal.head
            await asyncio.gather(click(owner, first), click(duplicate, second))
            await asyncio.gather(barrier(owner), barrier(duplicate))
            await gate.room_requests.recover()
            assert gate.journal.head == head
            assert service.calls == [(SUBMIT, management), (RUN, None)]
            assert [row["msg_id"] for row in gate.journal.records if "원래 업무가 완료" in row.get("text", "")] == [report["msg_id"]]
            assert questions() == [first["msg_id"], second["msg_id"]]
            print("REQ11_MANAGEMENT_JOURNAL wrong_version=0 ready=1 before_start=0 runs=1 reports=1 duplicate_writes=0")
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_at11_management_receipts_and_approvals_are_bound_to_the_origin_request(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")

    class InterleavedService(RoutesService):
        def __init__(self):
            super().__init__((MANAGEMENT,))
            self.dispatched = {}

        async def dispatch(self, key, effect, operation, *, prepared_revision, referral=None):
            request = operation.request
            assert (request.id, effect) not in self.dispatched and key not in self.receipts
            entry = self.gate.room_requests._latest(request.id)
            assert entry["effect_key"] == key and entry["job"] == effect.value
            if effect is SUBMIT:
                assert referral == MANAGEMENT and prepared_revision is None
            else:
                assert effect is RUN and referral is None and prepared_revision == "sample-original-ready"
                assert (request.id, MANAGEMENT) in self.completed
            self.dispatched[request.id, effect] = (key, request, referral)
            self.receipts[key] = Receipt(Status.UNKNOWN)
            return self.receipts[key]

        def complete(self, request_id, effect, detail=""):
            key, request, referral = self.dispatched[request_id, effect]
            if effect is SUBMIT:
                self.finish_referral(request, referral)
            self.receipts[key] = Receipt(Status.DONE, detail=detail)

    service = InterleavedService()
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread_a, request_a = await offer(owner)

            async def question(thread, text):
                return await receive(owner, lambda frame: frame.get("room") == room
                                     and frame.get("thread") == thread and frame.get("buttons")
                                     and text in frame["text"])

            def phase(request):
                return gate.room_requests._latest(request)["state"]["phase"]

            def questions(thread):
                return [row["msg_id"] for row in gate.journal.records if row.get("buttons")
                        and (row.get("room"), row.get("thread")) == (room, thread)]

            def reports():
                return [(row.get("room"), row["thread"], row["text"].splitlines()[-1])
                        for row in gate.journal.records if "원래 업무가 완료" in row.get("text", "")]

            first_a = await question(thread_a, "아래 의뢰")
            thread_b = str(uuid.uuid4())
            request_b = (await send_request(owner, room, thread_b))["msg_id"]
            first_b = await question(thread_b, "아래 의뢰")
            assert all(POLICY_REF.version in first["text"] for first in (first_a, first_b))

            await click(owner, first_a)
            await click(owner, first_b)
            await until(lambda: all(phase(request) == "awaiting_outcome" for request in (request_a, request_b)))
            assert set(service.dispatched) == {(request_a, SUBMIT), (request_b, SUBMIT)}
            assert reports() == []

            service.complete(request_b, SUBMIT)
            await gate.room_requests.recover()
            second_b = await question(thread_b, "원래 업무를 시작할까요?")
            assert phase(request_a) == "awaiting_outcome" and questions(thread_a) == [first_a["msg_id"]]
            assert (request_a, RUN) not in service.dispatched and (request_b, RUN) not in service.dispatched

            service.complete(request_a, SUBMIT)
            await gate.room_requests.recover()
            second_a = await question(thread_a, "원래 업무를 시작할까요?")
            head = gate.journal.head
            mismatched = {**second_a, "buttons": second_b["buttons"]}
            await click(owner, mismatched)
            await barrier(owner)
            assert gate.journal.head == head
            assert all(phase(request) == "awaiting_start_approval" for request in (request_a, request_b))

            await click(owner, second_a)
            await until(lambda: phase(request_a) == "awaiting_outcome")
            assert phase(request_b) == "awaiting_start_approval" and (request_b, RUN) not in service.dispatched
            await click(owner, second_b)
            await until(lambda: phase(request_b) == "awaiting_outcome")

            keys = set()
            for request_id, thread in ((request_a, thread_a), (request_b, thread_b)):
                for effect in (SUBMIT, RUN):
                    key, request, referral = service.dispatched[request_id, effect]
                    assert request == decisions.Request(request_id, room, thread, "alpha")
                    assert referral == (MANAGEMENT if effect is SUBMIT else None)
                    assert key not in keys
                    keys.add(key)

            service.complete(request_b, RUN, detail="격리 결과 B")
            await gate.room_requests.recover()
            assert reports() == [(room, thread_b, "격리 결과 B")]
            assert phase(request_a) == "awaiting_outcome"
            service.complete(request_a, RUN, detail="격리 결과 A")
            await gate.room_requests.recover()
            assert reports() == [(room, thread_b, "격리 결과 B"), (room, thread_a, "격리 결과 A")]

            head = gate.journal.head
            for old in (first_b, second_a, second_b, first_a):
                await click(owner, old)
            await barrier(owner)
            await gate.room_requests.recover()
            assert gate.journal.head == head and len(service.dispatched) == len(keys) == 4
            assert questions(thread_a) == [first_a["msg_id"], second_a["msg_id"]]
            assert questions(thread_b) == [first_b["msg_id"], second_b["msg_id"]]
            print("REQ11_MANAGEMENT_REQUEST_ISOLATION requests=2 receipts=2 approval_crossovers=0 execution_keys=2 reports=2 duplicate_writes=0")
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("stop_at", ["first", "second", "dispatch", "revoke_before_start", "revoke_after_start"])
async def test_at11_management_cancel_or_revoke_blocks_next_effect(registered, monkeypatch, stop_at):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = RoutesService((MANAGEMENT,))
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            _, _, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            service.revoke_on_lookup = stop_at == "dispatch"
            await click(owner, first, "거절" if stop_at == "first" else "승인")
            if stop_at == "first":
                await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "referral_declined")
            elif stop_at == "dispatch":
                await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "blocked")
            else:
                second = await receive(owner, lambda frame: bool(frame.get("buttons")))
                if stop_at == "revoke_before_start":
                    service.changed = True
                    await click(owner, second)
                    await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "verifying_preparation")
                elif stop_at == "revoke_after_start":
                    service.revoke_on_lookup = True
                    await click(owner, second)
                    await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "blocked")
                else:
                    await click(owner, second, "거절")
                    await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "start_declined")
            expected = [] if stop_at in ("first", "dispatch") else [(SUBMIT, MANAGEMENT)]
            assert service.calls == expected
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("routes", [frozenset(), frozenset({decisions.Destination.WORKSHOP}), None])
async def test_unadvertised_routes_close_combined_offer(registered, monkeypatch, routes):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = RoutesService((WORKSHOP, MANAGEMENT))
    service.referral_routes = routes
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            _, _, request = await offer(owner)
            await until(lambda: service.discovered == [request] and not gate.room_requests._discoveries)
            assert gate.room_requests._latest(request) is None
            assert service.calls == []
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_at12b_workshop_choice_requires_fresh_first_approval(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = RoutesService(())
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            duplicate, _ = await connect_owner(session, gate, token=welcome["token"])
            room, thread, _ = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, first)
            start = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, start)
            await receive(owner, lambda frame: "위임한 단계가 완료" in frame.get("text", ""))
            await send_request(owner, room, thread)
            choice = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await asyncio.gather(click(owner, choice, "상시 도구 제작"), click(duplicate, choice, "상시 도구 제작"))
            fabrication = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert fabrication["thread"] == thread and "공방 제작·연결" in fabrication["text"]
            assert SUMMARY.version in fabrication["text"]
            await click(owner, choice)
            await barrier(owner)
            assert service.calls == [(PREPARE, RECIPIENT), (EXECUTE, RECIPIENT)]
            await click(owner, fabrication)
            start_original = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert service.calls[-1:] == [(SUBMIT, WORKSHOP)]
            assert all(effect is not RUN for effect, _ in service.calls)
            await click(owner, start_original)
            report = await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
            assert report["thread"] == thread
            assert service.calls == [(PREPARE, RECIPIENT), (EXECUTE, RECIPIENT), (SUBMIT, WORKSHOP), (RUN, None)]
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_a_stale_click_on_a_room_request_prompt_is_ignored_in_silence(registered, monkeypatch):
    """The room request flow owns every message it wrote. A click on one of its answered prompts is not an
    owner answer for the generic button path: nothing is recorded and the owner's connection gets no error."""
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    service = RoutesService(())
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, first)
            await receive(owner, lambda frame: bool(frame.get("buttons")))
            await barrier(owner)
            head = gate.journal.head
            await click(owner, first)
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            seen = []
            while True:
                frame = await owner.receive_json()
                seen.append(frame["type"])
                if frame["type"] == "roster":
                    break
            assert "error" not in seen and seen == ["roster"]
            assert gate.journal.head == head
            assert not any(row.get("answer_to") for row in gate.journal.records)
        finally:
            await gate.disconnect()
