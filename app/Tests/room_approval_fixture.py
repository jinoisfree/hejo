"""Exercise AppKit's approval controls against a real gate and isolated service."""
import asyncio
from dataclasses import replace
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


REFERRAL_SCENARIOS = ("approve", "decline-referral", "decline-start", "management", "combined")
DELEGATION_SCENARIOS = ("alternative", "no-candidate", "forbidden", "unknown")
ROOM_DELEGATION_SCENARIOS = ("room-reassigned", "room-start-forbidden", "room-start-unavailable")
REPEAT_SCENARIOS = ("repeat-workshop", "repeat-once")


def delegation_service(scenario):
    from gate import room_request_approvals as decisions
    from gate.tests.test_room_request_flow import AutomaticService

    class DelegationService(AutomaticService):
        def __init__(self):
            super().__init__()
            self.fail_first = scenario in ("alternative", "no-candidate")
            self.hide_on_loss = scenario == "unknown"
            self.alternative_checks = 0
            self.unknown_lookups = []

        async def alternative(self, state):
            self.alternative_checks += 1
            if scenario == "no-candidate":
                return decisions.Selection(decisions.CandidateStatus.NO_CANDIDATE)
            return await super().alternative(state)

        async def lookup(self, key):
            if scenario == "forbidden":
                # The first approval passed; policy is revoked before dispatch.
                self.changed = True
            if self.hide_receipt:
                self.unknown_lookups.append(key)
            return await super().lookup(key)

    return DelegationService()


def management_service():
    from gate.tests.test_room_request_routes import MANAGEMENT, POLICY_REF, RoutesService

    class ManagementService(RoutesService):
        def __init__(self):
            super().__init__((MANAGEMENT,))
            self.other_room = None
            self.sample = "other-room"
            self.reads = set()

        async def current(self, state):
            selection, check = await super().current(state)
            if check is not None and check.applied_policy is not None:
                if self.sample == "other-room":
                    assert self.other_room is not None
                    check = replace(check, applied_policy=replace(check.applied_policy, room_id=self.other_room))
                elif self.sample == "stale-policy":
                    earlier = replace(MANAGEMENT, materials=frozenset({replace(POLICY_REF, version="sample-policy-2")}))
                    check = replace(check, applied_policy=replace(check.applied_policy, referral=earlier))
                self.reads.add(self.sample)
            return selection, check

    return ManagementService()


def combined_service():
    from gate.tests.test_room_request_routes import MANAGEMENT, WORKSHOP, RoutesService

    class CombinedService(RoutesService):
        def __init__(self):
            super().__init__((WORKSHOP, MANAGEMENT))
            self.sample = "workshop-only"
            self.reads = {}

        async def current(self, state):
            selection, check = await super().current(state)
            if check is not None and check.workshop_delivery is not None and check.applied_policy is not None:
                if self.sample == "workshop-only":
                    check = replace(check, applied_policy=None)
                elif self.sample == "management-only":
                    check = replace(check, workshop_delivery=None)
                self.reads[self.sample] = (check.workshop_delivery, check.applied_policy)
            return selection, check

    return CombinedService()


def room_delegation_service():
    from gate import room_request_approvals as decisions
    from gate.room_request_flow import Receipt, Status
    from gate.tests.test_room_request_flow import EXECUTE, PARTIAL_PROGRESS, PLAN, PREPARE, SUMMARY, Service

    class RoomDelegationService(Service):
        unavailable = False
        alternative_checks = 0

        async def discover(self, request):
            target, = [room for room in self.gate.journal.rooms.values() if room["id"] != request.room_id]
            self.target = decisions.Recipient(decisions.RecipientKind.ROOM, target["id"])
            self.plan = replace(PLAN, referrals=frozenset({
                decisions.Referral(decisions.Destination.DELEGATE, self.target, frozenset({SUMMARY})),
            }))
            self.selection = decisions.Selection(decisions.CandidateStatus.ELIGIBLE, self.plan)
            return decisions.Preparation(request, True, True, service_connected=False), self.selection, PARTIAL_PROGRESS

        @property
        def assignee(self):
            room = self.gate.journal.rooms[self.target.id]
            return decisions.Recipient(decisions.RecipientKind.EMPLOYEE, room["lead"])

        async def current(self, state):
            assert state.plan == self.plan
            if self.unavailable:
                raise OSError("isolated authority lookup failure")
            if self.selection.status is decisions.CandidateStatus.FORBIDDEN:
                return self.selection, None
            # Keep the preparation revision fixed to exercise the employee comparison itself.
            return self.selection, decisions.Preparation(
                state.request, True, True, "sample-room-ready", service_connected=True,
                executor=self.assignee, executor_room_id=self.target.id,
            )

        async def dispatch(self, key, effect, operation, *, prepared_revision):
            assert key not in self.receipts
            assert self.gate.room_requests._latest(operation.request.id)["effect_key"] == key
            assert operation.plan == self.plan
            assert (prepared_revision, operation.executor) == (
                (None, None) if effect is PREPARE else ("sample-room-ready", self.assignee)
            )
            assert effect in (PREPARE, EXECUTE)
            self.calls.append((effect, operation))
            self.receipts[key] = Receipt(Status.DONE, operation.executor, "격리 방 위임 완료")
            return self.receipts[key]

        async def alternative(self, state):
            self.alternative_checks += 1
            return decisions.Selection(decisions.CandidateStatus.NO_CANDIDATE)

    return RoomDelegationService()


async def run_scenario(binary, scenario, fixture):
    fixture.mkdir()
    os.environ["HERMES_HOME"] = str(fixture / "server")
    from gate import register
    from gate import room_request_approvals as decisions
    from gate.tests.test_room_request_flow import (
        ALTERNATE, ALTERNATE_PLAN, ALTERNATE_SUMMARY, EXECUTE, PARTIAL_PROGRESS, PLAN, PREPARE, RECIPIENT, SUMMARY, until,
    )
    from gate.tests.test_room_request_routes import MANAGEMENT, RUN, SUBMIT, WORKSHOP, RoutesService, start_gate
    from hermes_cli.profiles import create_profile
    from hermes_cli.plugins import PluginContext, PluginManager
    from hermes_cli.plugins_manifest import PluginManifest
    from gateway.status import flush_runtime_status_async

    employees = ("alpha", "beta", "gamma") if scenario in ROOM_DELEGATION_SCENARIOS else ("alpha", "beta")
    for employee in employees:
        create_profile(employee, no_alias=True, no_skills=True)
    register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
    referral = MANAGEMENT if scenario == "management" else WORKSHOP
    combined = scenario == "combined"
    if combined:
        service = combined_service()
    elif scenario in REFERRAL_SCENARIOS:
        service = management_service() if scenario == "management" else RoutesService((referral,))
        service.wait_on = referral
    elif scenario in REPEAT_SCENARIOS:
        service = RoutesService(())
        if scenario == "repeat-once":
            service.referral_routes = frozenset()
    elif scenario in ROOM_DELEGATION_SCENARIOS:
        service = room_delegation_service()
    else:
        service = delegation_service(scenario)
    if scenario == "approve":
        prepared, = service.progress.prepared
        private_output = replace(prepared.output, id="sample-private-output")
        service.progress = replace(service.progress, prepared=(replace(prepared, output=private_output),),
                                   blocked_reason="이 방에서 사용할 도구가 없어요.")
    elif scenario == "management":
        service.progress = replace(service.progress, prepared=(), blocked_reason="이 방에 필요한 실행 권한이 없어요.")
    elif scenario == "alternative":
        service.progress = PARTIAL_PROGRESS
    if scenario in ("approve", "management"):
        service.progress = replace(service.progress, remaining=service.progress.remaining | {"sample-review"})

    gate = await start_gate(service, manual=False)
    clicked, submitted = [], []
    click, dispatch = gate.click, service.dispatch

    async def record_click(frame, connection):
        clicked.append((frame["msg_id"], frame["button_id"]))
        await click(frame, connection)
        # The app keeps one click per question in flight and drops a second one fired at once. The same frame is
        # replayed here as a duplicate delivery, so the gate is still shown to ignore a repeated approval.
        clicked.append((frame["msg_id"], frame["button_id"]))
        await click(dict(frame), connection)

    async def record_dispatch(key, effect, operation, **options):
        if effect is SUBMIT:
            submitted.append((operation, options))
        return await dispatch(key, effect, operation, **options)

    gate.click = record_click
    service.dispatch = record_dispatch
    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            str(binary), "--room-approval-network", str(fixture),
            f"127.0.0.1:{gate.server.port}", gate.auth.pair_code(), scenario,
        )

        async def milestone(name):
            async with asyncio.timeout(12):
                while not (fixture / name).exists():
                    if process.returncode is not None:
                        rows = [(row["type"], row.get("role"), row.get("text")) for row in gate.journal.records]
                        raise AssertionError(f"{scenario}: AppKit exited before {name}; journal={rows}")
                    await asyncio.sleep(0.01)

        def acknowledge(name):
            (fixture / (name + "-checked")).touch()

        await milestone("before-first")
        request = next(row for row in gate.journal.records if row.get("role") == "owner")
        origin = (request["room"], request["thread"])

        def latest():
            return gate.room_requests._latest(request["msg_id"])

        def phase():
            return latest()["state"]["phase"]

        def questions():
            rows = [row for row in gate.journal.records if row.get("role") == "employee" and row.get("buttons")]
            assert all((row["room"], row["thread"]) == origin for row in rows)
            return rows

        def messages(text):
            rows = [row for row in gate.journal.records if text in row.get("text", "")]
            assert all((row["room"], row["thread"]) == origin for row in rows)
            return rows

        def observe(name, submissions, runs, reports):
            returned = messages("원래 업무가 완료됐어요.")
            expected = [(SUBMIT, MANAGEMENT), (SUBMIT, WORKSHOP)] if combined else [(SUBMIT, referral)]
            actual = (sum(service.calls.count(call) for call in expected), service.calls.count((RUN, None)), len(returned))
            assert actual == (submissions, runs, reports), (scenario, name, actual)
            assert len(service.calls) == submissions + runs
            print(f"REQ11 {scenario} {name} referrals={submissions} runs={runs} reports={reports} clicks={len(clicked)}", flush=True)

        def check_clicks(question, offset, label):
            button = next(item for item in question["buttons"] if item["label"] == label)
            assert clicked[offset:] == [(question["msg_id"], button["id"])] * 2

        async def verify_delegation(first):
            assert service.calls == []
            saved_progress = latest()["state"]["progress"]
            acknowledge("before-first")
            await milestone("after-first")
            await until(lambda: len(clicked) == 2 and (phase() != "awaiting_referral_approval" or len(questions()) == 2))
            assert first == questions()[0]
            check_clicks(first, 0, "승인")
            if scenario in ("no-candidate", "forbidden"):
                await until(lambda: phase() == "blocked")
                reason = "no_candidate" if scenario == "no-candidate" else "forbidden"
                text = ("다른 수임자를 찾지 못했어요." if scenario == "no-candidate"
                        else "현재 정책에서 대리 수행을 허용하지 않아요.")
                assert latest()["state"]["blocked"] == reason
                assert service.calls == ([(PREPARE, RECIPIENT)] if scenario == "no-candidate" else [])
                assert len(questions()) == len(messages(text)) == 1
                assert not messages("위임한 단계가 완료됐어요.")
                print(f"REQ12 {scenario} blocked={reason} attempts={len(service.calls)} runs=0 reports=0", flush=True)
                acknowledge("after-first")
                return
            acknowledge("after-first")
            recipient = RECIPIENT
            if scenario == "alternative":
                await milestone("before-alternative")
                assert phase() == "awaiting_referral_approval"
                _, replacement = questions()
                assert replacement["msg_id"] != first["msg_id"]
                referral, = latest()["state"]["plan"]["referrals"]
                assert referral["recipient"]["id"] == ALTERNATE.id
                assert referral["materials"] == [{
                    "id": ALTERNATE_SUMMARY.id, "scope": ALTERNATE_SUMMARY.scope, "version": ALTERNATE_SUMMARY.version,
                }]
                assert service.calls == [(PREPARE, RECIPIENT)]
                assert [(effect, operation.plan) for effect, operation in service.dispatched] == [(PREPARE, PLAN)]
                assert latest()["state"]["progress"] == saved_progress
                print("REQ12 alternative before-reapproval alternate-effects=0 runs=0", flush=True)
                acknowledge("before-alternative")
                await milestone("after-alternative")
                await until(lambda: phase() == "awaiting_start_approval" and len(clicked) == 4)
                check_clicks(replacement, 2, "승인")
                acknowledge("after-alternative")
                recipient = ALTERNATE

            await milestone("before-second")
            assert phase() == "awaiting_start_approval"
            prepared = [(PREPARE, RECIPIENT)]
            if scenario == "alternative":
                prepared.append((PREPARE, ALTERNATE))
            assert service.calls == prepared
            start = questions()[-1]
            click_offset = len(clicked)
            acknowledge("before-second")
            await milestone("after-second")
            await until(lambda: len(clicked) == click_offset + 2)
            check_clicks(start, click_offset, "승인")
            executed = [*prepared, (EXECUTE, recipient)]
            if scenario == "unknown":
                await until(lambda: phase() == "awaiting_outcome")
                acknowledge("after-second")
                await milestone("while-unknown")
                await until(lambda: len(service.unknown_lookups) >= 2)
                key = latest()["effect_key"]
                assert key in service.receipts and set(service.unknown_lookups) == {key}
                assert service.calls == executed and service.alternative_checks == 0
                assert len(questions()) == 2 and len(messages("기존 실행 결과를 확인 중이에요.")) == 1
                assert not messages("위임한 단계가 완료됐어요.")
                print(f"REQ12 unknown same-key-lookups={len(service.unknown_lookups)} new-runs=0 alternatives=0", flush=True)
                service.hide_receipt = False
                acknowledge("while-unknown")
            await until(lambda: phase() == "finished")
            assert service.calls == executed and len(messages("위임한 단계가 완료됐어요.")) == 1
            if scenario == "alternative":
                assert latest()["state"]["progress"] == saved_progress
                assert [(effect, operation.plan) for effect, operation in service.dispatched] == [
                    (PREPARE, PLAN), (PREPARE, ALTERNATE_PLAN), (EXECUTE, ALTERNATE_PLAN),
                ]
                assert all(row["files"] == [] and "sample-private" not in row["text"]
                           and "원 거래표" not in row["text"] and "sample-review" not in row["text"] for row in questions())
                print("REQ11C AppKit alternative scope=summary-only preserved-preparation=1", flush=True)
            if scenario != "unknown":
                acknowledge("after-second")
            print(f"REQ12 {scenario} runs=1 reports=1", flush=True)

        async def verify_room_start_change(first):
            assert service.calls == []
            saved_progress = latest()["state"]["progress"]
            assert service.target.id != origin[0] and service.assignee.id == "beta"
            acknowledge("before-first")
            await milestone("after-first")
            await until(lambda: phase() == "awaiting_start_approval" and len(clicked) == 2)
            check_clicks(first, 0, "승인")
            _, previous = questions()
            assert latest()["state"]["prepared_executor"]["id"] == "beta"
            prepare, = service.calls
            assert prepare[0] is PREPARE and prepare[1].plan.delegate == service.target
            acknowledge("after-first")

            await milestone("before-stale-start")
            assignee = "gamma" if scenario == "room-reassigned" else "beta"
            assert service.assignee.id == assignee and service.calls == [prepare]
            assert latest()["question"] == previous["msg_id"]
            if scenario == "room-start-forbidden":
                service.selection = decisions.Selection(decisions.CandidateStatus.FORBIDDEN)
            elif scenario == "room-start-unavailable":
                service.unavailable = True
            acknowledge("before-stale-start")
            await milestone("after-stale-start")
            held = "준비 상태가 바뀌어 실행을 보류했어요."
            denial = "현재 정책에서 대리 수행을 허용하지 않아요."
            await until(lambda: len(clicked) == 4 and (messages(held) or messages(denial)))
            check_clicks(previous, 2, "승인")
            assert gate.journal.message(previous["msg_id"])["reply_state"] == "answered"
            assert service.calls == [prepare] and service.alternative_checks == 0
            assert not messages("위임한 단계가 완료됐어요.")
            if scenario == "room-start-forbidden":
                assert len(questions()) == 2
                print(f"REQ12 {scenario} phase={phase()} held={len(messages(held))} denial={len(messages(denial))} "
                      "previous=answered runs=0 alternative-checks=0", flush=True)
                assert phase() == "blocked" and latest()["state"]["blocked"] == "forbidden"
                assert len(messages(denial)) == 1 and not messages(held)
                assert messages(denial)[0]["reply_state"] == "closed"
                assert request["msg_id"] not in gate.room_requests._pending()
                acknowledge("after-stale-start")
                return
            if scenario == "room-start-unavailable":
                assert phase() == "verifying_preparation" and len(questions()) == 2 and not messages(denial)
                assert len(messages(held)) == 1 and request["msg_id"] in gate.room_requests._pending()
                print(f"REQ12 {scenario} phase={phase()} previous=answered runs=0 alternative-checks=0", flush=True)
                service.unavailable = False
            await until(lambda: len(questions()) == 3)
            _, _, fresh = questions()
            assert phase() == "awaiting_start_approval" and latest()["question"] == fresh["msg_id"]
            assert latest()["state"]["prepared_executor"]["id"] == assignee
            assert service.calls == [prepare] and not messages("위임한 단계가 완료됐어요.")
            assert len(messages(held)) == 1
            print(f"REQ11C {scenario} stale-clicks=2 stale-runs=0 replacement-questions=1", flush=True)
            acknowledge("after-stale-start")

            await milestone("before-second")
            assert gate.journal.message(previous["msg_id"])["reply_state"] != "asked"
            assert service.calls == [prepare] and latest()["state"]["progress"] == saved_progress
            assert all(row["files"] == [] and "sample-private" not in row["text"]
                       and "sample-review" not in row["text"] for row in questions())
            acknowledge("before-second")
            await milestone("after-second")
            await until(lambda: phase() == "finished" and len(clicked) == 6)
            check_clicks(fresh, 4, "승인")
            _, (effect, execution) = service.calls
            approved_referral, = execution.plan.referrals
            assert (effect, execution.executor, execution.plan.step_id) == (EXECUTE, service.assignee, "sample-publish")
            assert approved_referral.recipient == service.target and approved_referral.materials == {SUMMARY}
            assert len(messages("위임한 단계가 완료됐어요.")) == 1
            assert latest()["state"]["progress"] == saved_progress and service.alternative_checks == 0
            print(f"REQ11C {scenario} executor={assignee} step=sample-publish runs=1 reports=1", flush=True)
            acknowledge("after-second")

        async def verify_repeat():
            await milestone("before-repeat-choice")
            history, = gate.room_requests._history(origin[0])
            assert history.request.id == request["msg_id"]
            prior = [(PREPARE, RECIPIENT), (EXECUTE, RECIPIENT)]
            assert service.calls == prior
            repeated, = [row for row in gate.journal.records
                         if row.get("role") == "owner" and row["msg_id"] != request["msg_id"]]
            assert repeated["room"] == origin[0] and repeated["thread"] != origin[1]

            def prompts():
                return [row for row in gate.journal.records
                        if row.get("role") == "employee" and row.get("buttons")
                        and row["thread"] == repeated["thread"] and row.get("room") == origin[0]]

            offer, = prompts()
            supported = scenario == "repeat-workshop"
            assert [button["label"] for button in offer["buttons"]] == (
                ["승인", "거절", "상시 도구 제작"] if supported else ["승인", "거절"]
            )
            print(f"REQ12B {scenario} distinct-requests=2 completed-history=1 pre-choice-effects=0", flush=True)
            offset = len(clicked)
            acknowledge("before-repeat-choice")
            if supported:
                await milestone("before-workshop-approval")
                await until(lambda: len(clicked) == offset + 2)
                check_clicks(offer, offset, "상시 도구 제작")
                _, fabrication = prompts()
                entry = gate.room_requests._latest(repeated["msg_id"])
                referral, = entry["state"]["plan"]["referrals"]
                assert gate.journal.message(offer["msg_id"])["reply_state"] == "closed"
                assert entry["question"] == fabrication["msg_id"] and entry["job"] is None
                assert referral["recipient"]["id"] == WORKSHOP.recipient.id
                assert referral["materials"] == [{"id": SUMMARY.id, "scope": SUMMARY.scope, "version": SUMMARY.version}]
                assert service.calls == prior
                print("REQ12B repeat-workshop choice-clicks=2 pre-approval-workshop=0", flush=True)
                acknowledge("before-workshop-approval")

            await milestone("after-repeat-approval")
            await until(lambda: len(clicked) == offset + (4 if supported else 2))
            if supported:
                check_clicks(fabrication, offset + 2, "승인")
                assert len(prompts()) == 3 and service.calls == [*prior, (SUBMIT, WORKSHOP)]
            else:
                check_clicks(offer, offset, "승인")
                assert len(prompts()) == 2 and service.calls == [*prior, (PREPARE, RECIPIENT)]
            entry = gate.room_requests._latest(repeated["msg_id"])
            assert entry["state"]["phase"] == "awaiting_start_approval"
            print(f"REQ12B {scenario} workshop-submissions={int(supported)} original-runs=0", flush=True)
            acknowledge("after-repeat-approval")

        first, = questions()
        assert phase() == "awaiting_referral_approval" and clicked == []
        if scenario in (*DELEGATION_SCENARIOS, *ROOM_DELEGATION_SCENARIOS, *REPEAT_SCENARIOS):
            if scenario in ROOM_DELEGATION_SCENARIOS:
                await verify_room_start_change(first)
            else:
                await verify_delegation(first)
            if scenario in REPEAT_SCENARIOS:
                await verify_repeat()
            assert await asyncio.wait_for(process.wait(), 12) == 0
            return
        observe("before-first", 0, 0, 0)
        assert submitted == []
        acknowledge("before-first")

        await milestone("after-first")
        if scenario == "decline-referral":
            await until(lambda: phase() == "referral_declined" and len(clicked) == 2)
            check_clicks(first, 0, "거절")
            observe("after-referral-decline", 0, 0, 0)
            assert len(questions()) == 1
            acknowledge("after-first")
        else:
            waiting_phase = "verifying_preparation" if combined else "awaiting_outcome"
            await until(lambda: phase() == waiting_phase and len(clicked) == 2)
            check_clicks(first, 0, "승인")
            submissions = 2 if combined else 1
            observe("after-first", submissions, 0, 0)
            assert len(questions()) == 1
            if scenario in ("approve", "management") or combined:
                expected = {MANAGEMENT, WORKSHOP} if combined else {referral}
                assert len(submitted) == len(expected) and {options["referral"] for _, options in submitted} == expected
                for operation, options in submitted:
                    assert operation.request.id == request["msg_id"]
                    assert (operation.request.room_id, operation.request.thread_id) == origin
                    assert operation.plan == service.proposal and operation.plan.step_id == "sample-publish"
                    assert options.keys() == {"prepared_revision", "referral"} and options["prepared_revision"] is None
                print(f"REQ12A {scenario} submitted-step=sample-publish approved-materials-only=1", flush=True)
            if scenario == "management":
                service.other_room, = [room_id for room_id in gate.journal.rooms if room_id != origin[0]]
            if not combined:
                service.release()
            acknowledge("after-first")

            if scenario == "management" or combined:
                incomplete = ("workshop-only", "management-only") if combined else ("other-room", "stale-policy")
                for sample in incomplete:
                    await milestone("check-" + sample)
                    service.sample = sample
                    await until(lambda: sample in service.reads and not gate.room_requests._drivers)
                    if combined:
                        delivery, applied = service.reads[sample]
                        if sample == "workshop-only":
                            assert delivery.published == delivery.assigned == service.published_item and applied is None
                        else:
                            assert delivery is None and applied == decisions.AppliedPolicy(origin[0], MANAGEMENT)
                    (fixture / (sample + "-seq")).write_text(str(gate.journal.head))
                    acknowledge("check-" + sample)
                    await milestone("held-" + sample)
                    assert phase() == "verifying_preparation" and len(questions()) == 1
                    observe(sample + "-held", submissions, 0, 0)
                    if combined:
                        print(f"REQ11 combined {sample} start-questions=0", flush=True)
                    acknowledge("held-" + sample)
                service.sample = "correct"

            await milestone("before-second")
            assert phase() == "awaiting_start_approval"
            if scenario == "management":
                assert "correct" in service.reads
            if combined:
                delivery, applied = service.reads["correct"]
                assert delivery.published == delivery.assigned == service.published_item
                assert applied == decisions.AppliedPolicy(origin[0], MANAGEMENT)
            first_again, second = questions()
            assert first_again == first and len(clicked) == 2
            observe("before-second", submissions, 0, 0)
            if combined:
                print("REQ11 combined both-confirmed start-questions=1", flush=True)
            acknowledge("before-second")

            await milestone("after-second")
            approved = scenario != "decline-start"
            final_phase = "finished" if approved else "start_declined"
            await until(lambda: phase() == final_phase and len(clicked) == 4)
            check_clicks(second, 2, "승인" if approved else "거절")
            if approved:
                observe("after-second", submissions, 1, 1)
            else:
                observe("after-start-decline", submissions, 0, 0)
            assert len(questions()) == 2
            acknowledge("after-second")
        assert await asyncio.wait_for(process.wait(), 12) == 0
    finally:
        if process is not None and process.returncode is None:
            process.kill()
            await process.wait()
        await gate.disconnect()
        assert await flush_runtime_status_async()


async def main(binary, scenarios):
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    os.environ["HEJO_ALLOWED_USERS"] = "owner"
    with TemporaryDirectory(prefix="hejo-room-approval.", dir="/tmp") as directory:
        all_scenarios = (*REFERRAL_SCENARIOS, *DELEGATION_SCENARIOS, *ROOM_DELEGATION_SCENARIOS, *REPEAT_SCENARIOS)
        for scenario in scenarios or all_scenarios:
            assert scenario in all_scenarios
            await run_scenario(binary, scenario, Path(directory) / scenario)
    print("ROOM_APPROVAL_GATE_APPKIT_FIXTURE_PASS")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]).resolve(), sys.argv[2:]))
