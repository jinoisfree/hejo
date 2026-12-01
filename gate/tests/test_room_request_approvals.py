from dataclasses import replace
import unittest

from gate.room_request_approvals import (
    AppliedPolicy,
    CandidateStatus,
    CompletedDelegation,
    Destination,
    Failure,
    MaterialRef,
    PreparedResult,
    Progress,
    Recipient,
    RecipientKind,
    Referral,
    ReferralPlan,
    Selection,
    Effect,
    Phase,
    Preparation,
    Purpose,
    Request,
    Transition,
    WorkshopDelivery,
    execution_finished,
    offer_alternative,
    propose,
    reconcile_referrals,
    record_failure,
    referral_finished,
    respond,
    verify_preparation,
)


REQUEST = Request("sample-request", "sample-room", "sample-thread", "sample-agent")
MISSING = Preparation(REQUEST, item_available=False, access_allowed=True)
READY = Preparation(REQUEST, item_available=True, access_allowed=True, revision="sample-preparation-1", service_connected=True)


STAGE = "sample-post"
CAPABILITY = "sample-service"
PROGRESS = Progress((), frozenset({STAGE}), "연결 또는 항목 준비 필요")
WORKSHOP = Referral(Destination.WORKSHOP, Recipient(RecipientKind.ROOM, "sample-workshop"))
TOOL = MaterialRef("sample-tool", "공방 등록 항목", "sample-tool-2")
WORKSHOP_READY = replace(READY, workshop_delivery=WorkshopDelivery(REQUEST, WORKSHOP, TOOL, TOOL))
POLICY = MaterialRef("sample-policy", "권한 변경 범위", "sample-policy-3")
MANAGEMENT = Referral(Destination.MANAGEMENT, Recipient(RecipientKind.ROOM, "sample-management"), frozenset({POLICY}))
POLICY_READY = replace(READY, applied_policy=AppliedPolicy(REQUEST.room_id, MANAGEMENT))


def selected(*referrals):
    return Selection(CandidateStatus.ELIGIBLE, ReferralPlan(STAGE, CAPABILITY, frozenset(referrals)))


def offer_existing_paths(check):
    # Earlier tests supply known recipients to the now-required first approval.
    referrals = []
    if check.item_available is False:
        referrals.append(WORKSHOP)
    if check.access_allowed is False:
        referrals.append(MANAGEMENT)
    return propose(check, selected(*referrals), PROGRESS)


def answer_existing_path(state, key, approved, *, current=None):
    selection = Selection(CandidateStatus.ELIGIBLE, state.plan)
    return respond(state, key, approved, current=current, selection=selection)


def finish_existing_path(state, request, destination):
    operation = state.operation or state.pending_approval
    referral = {Destination.WORKSHOP: WORKSHOP, Destination.MANAGEMENT: MANAGEMENT}[destination]
    return referral_finished(state, replace(operation, request=request), referral)


class RoomRequestApprovalsTests(unittest.TestCase):
    def waiting_to_start(self):
        offered = offer_existing_paths(MISSING)
        ref = answer_existing_path(offered.state, offered.state.pending_approval, True)
        verified = finish_existing_path(ref.state, REQUEST, Destination.WORKSHOP)
        return verify_preparation(verified.state, WORKSHOP_READY)

    def test_workshop_and_management_each_need_two_distinct_approvals(self):
        for check, destination in (
            (MISSING, Destination.WORKSHOP),
            (replace(MISSING, item_available=True, access_allowed=False), Destination.MANAGEMENT),
        ):
            with self.subTest(destination=destination):
                offered = offer_existing_paths(check)
                first = offered.state.pending_approval
                self.assertIs(first.purpose, Purpose.REFERRAL)
                self.assertEqual(offered.state.destinations, {destination})
                self.assertEqual(finish_existing_path(offered.state, REQUEST, destination), Transition(offered.state))
                self.assertEqual(verify_preparation(offered.state, READY), Transition(offered.state))
                self.assertIs(offered.effect, Effect.ASK_REFERRAL_APPROVAL)

                referred = answer_existing_path(offered.state, first, True)
                self.assertIs(referred.effect, Effect.SUBMIT_REFERRALS)
                self.assertEqual(answer_existing_path(referred.state, first, True), Transition(referred.state))
                self.assertEqual(verify_preparation(referred.state, READY), Transition(referred.state))

                checking = finish_existing_path(referred.state, REQUEST, destination)
                self.assertIs(checking.state.phase, Phase.VERIFYING_PREPARATION)
                self.assertIsNone(checking.effect)
                ready = POLICY_READY if destination is Destination.MANAGEMENT else WORKSHOP_READY
                start = verify_preparation(checking.state, ready)
                second = start.state.pending_approval
                self.assertIs(start.effect, Effect.ASK_START_APPROVAL)
                self.assertEqual(second.request, first.request)
                self.assertIs(second.purpose, Purpose.START_ORIGINAL)
                self.assertEqual(answer_existing_path(start.state, first, True, current=ready), Transition(start.state))
                self.assertEqual(verify_preparation(start.state, ready), Transition(start.state))

                running = answer_existing_path(start.state, second, True, current=ready)
                self.assertIs(running.effect, Effect.RUN_ORIGINAL)
                self.assertIs(running.state.phase, Phase.RUNNING_ORIGINAL)
                self.assertEqual(answer_existing_path(running.state, second, True, current=ready), Transition(running.state))

    def test_no_referral_for_unknown_lookup_or_unnecessary_help(self):
        for check in (
            READY, replace(MISSING, item_available=None), replace(MISSING, access_allowed=None),
            replace(MISSING, request=replace(REQUEST, id="")),
        ):
            with self.subTest(check=check):
                self.assertIsNone(offer_existing_paths(check))

    def test_management_proposal_requires_change_id_scope_and_version(self):
        check = replace(MISSING, item_available=True, access_allowed=False)
        for materials in (
            frozenset(),
            *(frozenset({replace(POLICY, **{field: " "})}) for field in ("id", "scope", "version")),
        ):
            with self.subTest(materials=materials):
                proposal = selected(replace(MANAGEMENT, materials=materials))
                self.assertIsNone(propose(check, proposal, PROGRESS))
        self.assertIsNotNone(propose(check, selected(MANAGEMENT), PROGRESS))
        self.assertIsNotNone(propose(MISSING, selected(WORKSHOP), PROGRESS))
        delegate = selected(replace(DELEGATE, materials=frozenset()))
        self.assertIsNotNone(propose(replace(READY, service_connected=False), delegate, PROGRESS))

    def test_both_destinations_must_finish_and_duplicates_do_not_advance(self):
        offered = offer_existing_paths(replace(MISSING, access_allowed=False))
        referred = answer_existing_path(offered.state, offered.state.pending_approval, True)
        self.assertEqual(referred.state.destinations, {Destination.WORKSHOP, Destination.MANAGEMENT})
        partial = finish_existing_path(referred.state, REQUEST, Destination.MANAGEMENT)
        self.assertIs(partial.state.phase, Phase.REFERRING)
        self.assertEqual(finish_existing_path(partial.state, REQUEST, Destination.MANAGEMENT), Transition(partial.state))
        self.assertEqual(verify_preparation(partial.state, READY), Transition(partial.state))
        foreign = replace(REQUEST, id="other-request")
        self.assertEqual(finish_existing_path(partial.state, foreign, Destination.WORKSHOP), Transition(partial.state))
        done = finish_existing_path(partial.state, REQUEST, Destination.WORKSHOP)
        self.assertIs(done.state.phase, Phase.VERIFYING_PREPARATION)
        both_ready = replace(WORKSHOP_READY, applied_policy=POLICY_READY.applied_policy)
        for evidence in (
            POLICY_READY,
            replace(both_ready, request=foreign),
            replace(both_ready, revision=None),
            replace(both_ready, access_allowed=False),
        ):
            with self.subTest(evidence=evidence):
                self.assertEqual(verify_preparation(done.state, evidence), Transition(done.state))
        self.assertIs(verify_preparation(done.state, both_ready).effect, Effect.ASK_START_APPROVAL)

    def test_management_policy_must_match_at_start_prompt_and_approval(self):
        offered = offer_existing_paths(replace(MISSING, item_available=True, access_allowed=False))
        referred = answer_existing_path(offered.state, offered.state.pending_approval, True)
        checking = finish_existing_path(referred.state, REQUEST, Destination.MANAGEMENT).state
        start = verify_preparation(checking, POLICY_READY)
        prior = replace(MANAGEMENT, materials=frozenset({replace(POLICY, version="sample-policy-2")}))
        for evidence in (
            READY,
            replace(READY, applied_policy=AppliedPolicy("other-room", MANAGEMENT)),
            replace(READY, applied_policy=AppliedPolicy(REQUEST.room_id, prior)),
        ):
            with self.subTest(evidence=evidence):
                self.assertEqual(verify_preparation(checking, evidence), Transition(checking))
                stopped = answer_existing_path(start.state, start.state.pending_approval, True, current=evidence)
                self.assertIs(stopped.effect, Effect.PREPARATION_CHANGED)
                self.assertIs(stopped.state.phase, Phase.VERIFYING_PREPARATION)

    def test_workshop_delivery_must_identify_a_matching_item_and_target(self):
        offered = offer_existing_paths(MISSING)
        referred = answer_existing_path(offered.state, offered.state.pending_approval, True)
        checking = finish_existing_path(referred.state, REQUEST, Destination.WORKSHOP).state
        delivery = WORKSHOP_READY.workshop_delivery
        for invalid in (
            None,
            replace(delivery, published=None),
            replace(delivery, assigned=None),
            replace(delivery, assigned=replace(TOOL, id="other-item")),
            replace(delivery, assigned=replace(TOOL, scope="다른 항목 범위")),
            replace(delivery, request=replace(REQUEST, employee_id="other-agent")),
            replace(delivery, referral=replace(WORKSHOP, recipient=Recipient(RecipientKind.ROOM, "other-workshop"))),
        ):
            with self.subTest(invalid=invalid):
                check = replace(WORKSHOP_READY, workshop_delivery=invalid)
                self.assertEqual(verify_preparation(checking, check), Transition(checking))
        start = verify_preparation(checking, WORKSHOP_READY).state
        legacy = replace(start, prepared_workshop_item=None)
        stopped = answer_existing_path(legacy, legacy.pending_approval, True, current=WORKSHOP_READY)
        self.assertIs(stopped.effect, Effect.PREPARATION_CHANGED)
        self.assertIs(stopped.state.phase, Phase.VERIFYING_PREPARATION)

    def test_approval_cannot_cross_request_thread_agent_or_purpose(self):
        offered = offer_existing_paths(MISSING)
        first = offered.state.pending_approval
        for key in (
            replace(first, request=replace(REQUEST, id="other-request")),
            replace(first, request=replace(REQUEST, room_id="other-room")),
            replace(first, request=replace(REQUEST, thread_id="other-thread")),
            replace(first, request=replace(REQUEST, employee_id="other-agent")),
            replace(first, purpose=Purpose.START_ORIGINAL),
            replace(first, round=first.round + 1),
            replace(first, round=True),
        ):
            with self.subTest(key=key):
                self.assertEqual(answer_existing_path(offered.state, key, True), Transition(offered.state))

    def test_declines_never_release_either_effect(self):
        offered = offer_existing_paths(MISSING)
        first = offered.state.pending_approval
        declined = answer_existing_path(offered.state, first, False)
        self.assertIs(declined.state.phase, Phase.REFERRAL_DECLINED)
        self.assertIsNone(declined.effect)
        self.assertEqual(answer_existing_path(declined.state, first, True), Transition(declined.state))

        start = self.waiting_to_start()
        second = start.state.pending_approval
        declined = answer_existing_path(start.state, second, False, current=READY)
        self.assertIs(declined.state.phase, Phase.START_DECLINED)
        self.assertIsNone(declined.effect)
        self.assertEqual(answer_existing_path(declined.state, second, True, current=READY), Transition(declined.state))
        self.assertEqual(verify_preparation(declined.state, READY), Transition(declined.state))

    def test_revocation_or_changed_item_before_start_invalidates_old_approval(self):
        for current in (None, replace(WORKSHOP_READY, access_allowed=False),
                        replace(WORKSHOP_READY, revision="sample-preparation-2")):
            with self.subTest(current=current):
                start = self.waiting_to_start()
                old = start.state.pending_approval
                stopped = answer_existing_path(start.state, old, True, current=current)
                self.assertIs(stopped.effect, Effect.PREPARATION_CHANGED)
                self.assertIs(stopped.state.phase, Phase.VERIFYING_PREPARATION)
                self.assertIsNone(stopped.state.pending_approval)
                # Even restored readiness does not make the old answer valid.
                reverified = verify_preparation(stopped.state, WORKSHOP_READY)
                fresh = reverified.state.pending_approval
                self.assertNotEqual(fresh, old)
                self.assertEqual(answer_existing_path(reverified.state, old, True, current=WORKSHOP_READY), Transition(reverified.state))
                self.assertIs(answer_existing_path(reverified.state, fresh, True, current=WORKSHOP_READY).effect, Effect.RUN_ORIGINAL)


TABLE = MaterialRef("sample-summary", "표와 요약", "sample-version-2")
RAW = MaterialRef("sample-transactions", "원 거래표", "sample-version-1")
DELEGATE = Referral(Destination.DELEGATE, Recipient(RecipientKind.EMPLOYEE, "sample-publisher-a"), frozenset({TABLE}))
OTHER = replace(DELEGATE, recipient=Recipient(RecipientKind.EMPLOYEE, "sample-publisher-b"))
UNCONNECTED = replace(READY, service_connected=False)
PREPARED = PreparedResult("sample-calculate", TABLE, "sample-input-1")
POST_PROGRESS = Progress((PREPARED,), frozenset({STAGE}), "게시 서비스 연결 없음")


class DelegatedStepTests(unittest.TestCase):
    def offer(self, referral=DELEGATE, *, history=()):
        return propose(UNCONNECTED, selected(referral), POST_PROGRESS, history=history)

    def prepare(self, referral=DELEGATE, *, executor=None, executor_room_id=None):
        offered = self.offer(referral)
        dispatched = answer_existing_path(offered.state, offered.state.pending_approval, True)
        checking = referral_finished(dispatched.state, dispatched.state.operation, referral)
        evidence = replace(READY, executor=executor or referral.recipient, executor_room_id=executor_room_id)
        start = verify_preparation(checking.state, evidence)
        return start, evidence

    def test_at11c_delegate_checks_readiness_before_separate_execution(self):
        offered = self.offer()
        first = offered.state.pending_approval
        self.assertIs(offered.effect, Effect.ASK_REFERRAL_APPROVAL)
        self.assertEqual(first.plan.referrals, {DELEGATE})
        self.assertEqual(referral_finished(offered.state, first, DELEGATE), Transition(offered.state))
        dispatched = respond(offered.state, first, True, selection=selected(DELEGATE))
        self.assertIs(dispatched.effect, Effect.CHECK_DELEGATE_READINESS)
        self.assertEqual(dispatched.state.pending_referrals, {DELEGATE})
        self.assertEqual(respond(dispatched.state, first, True, selection=selected(DELEGATE)), Transition(dispatched.state))
        self.assertEqual(referral_finished(dispatched.state, first, OTHER), Transition(dispatched.state))
        checking = referral_finished(dispatched.state, first, DELEGATE)
        self.assertIsNone(checking.effect)
        for check in (
            UNCONNECTED,
            replace(READY, executor=OTHER.recipient),
            replace(UNCONNECTED, executor=DELEGATE.recipient),
            replace(READY, executor=DELEGATE.recipient, service_connected=None),
        ):
            self.assertEqual(verify_preparation(checking.state, check), Transition(checking.state))
        evidence = replace(READY, executor=DELEGATE.recipient)
        waiting = verify_preparation(checking.state, evidence)
        self.assertIs(waiting.effect, Effect.ASK_START_APPROVAL)
        second = waiting.state.pending_approval
        self.assertEqual((second.request, second.executor), (REQUEST, DELEGATE.recipient))
        self.assertIs(second.purpose, Purpose.START_ORIGINAL)
        self.assertEqual(respond(waiting.state, first, True, current=evidence, selection=selected(DELEGATE)), Transition(waiting.state))
        invoked = respond(waiting.state, second, True, current=evidence, selection=selected(DELEGATE))
        self.assertIs(invoked.effect, Effect.RUN_DELEGATED_STEP)
        self.assertEqual(respond(invoked.state, second, True, current=evidence, selection=selected(DELEGATE)), Transition(invoked.state))
        self.assertEqual(execution_finished(invoked.state, second, OTHER.recipient), Transition(invoked.state))
        result = execution_finished(invoked.state, second, DELEGATE.recipient)
        self.assertIs(result.effect, Effect.REPORT_RESULT)
        self.assertEqual(result.state.request, REQUEST)
        self.assertEqual(execution_finished(result.state, second, DELEGATE.recipient), Transition(result.state))

    def test_room_recipient_still_needs_the_same_actual_executor_at_start(self):
        room = replace(DELEGATE, recipient=Recipient(RecipientKind.ROOM, "sample-publishing-room"))
        start, evidence = self.prepare(room, executor=DELEGATE.recipient, executor_room_id=room.recipient.id)
        second = start.state.pending_approval
        self.assertEqual(second.executor, DELEGATE.recipient)
        for check in (
            replace(evidence, executor_room_id="other-room"),
            replace(evidence, executor=OTHER.recipient),
        ):
            result = respond(start.state, second, True, current=check, selection=selected(room))
            self.assertIs(result.effect, Effect.PREPARATION_CHANGED)
        self.assertIs(respond(
            start.state, second, True, current=evidence, selection=selected(room),
        ).effect, Effect.RUN_DELEGATED_STEP)

    def test_at12a_only_the_blocked_step_and_approved_material_version_are_sent(self):
        offered = self.offer()
        first = offered.state.pending_approval
        self.assertEqual(first.plan.step_id, STAGE)
        self.assertEqual(offered.state.progress.reusable({PREPARED.step_id: PREPARED.input_version}), (PREPARED,))
        self.assertEqual(offered.state.progress.reusable({PREPARED.step_id: "changed-input"}), ())
        variants = (
            selected(OTHER),
            selected(replace(DELEGATE, destination=Destination.WORKSHOP)),
            selected(replace(DELEGATE, materials=frozenset({replace(TABLE, version="changed-version")}))),
            selected(replace(DELEGATE, materials=frozenset({replace(TABLE, scope="전체 자료")}))),
            selected(replace(DELEGATE, materials=frozenset({TABLE, RAW}))),
            replace(selected(DELEGATE), plan=replace(first.plan, step_id=PREPARED.step_id)),
        )
        for variant in variants:
            with self.subTest(variant=variant):
                self.assertEqual(respond(offered.state, first, True, selection=variant), Transition(offered.state))
        self.assertEqual(respond(offered.state, first, True), Transition(offered.state))
        sent = respond(offered.state, first, True, selection=selected(DELEGATE))
        self.assertIs(sent.effect, Effect.CHECK_DELEGATE_READINESS)
        self.assertEqual(sent.state.pending_referrals, {DELEGATE})
        self.assertEqual(next(iter(sent.state.pending_referrals)).materials, {TABLE})
        self.assertEqual(sent.state.progress.prepared, (PREPARED,))
        self.assertIsNone(propose(replace(UNCONNECTED, access_allowed=False), selected(DELEGATE), POST_PROGRESS))
        for status in (CandidateStatus.FORBIDDEN, CandidateStatus.NO_CANDIDATE, CandidateStatus.UNAVAILABLE):
            self.assertIsNone(propose(UNCONNECTED, Selection(status), POST_PROGRESS))

    def test_at12b_only_separate_completed_requests_suggest_a_tool(self):
        completed = CompletedDelegation(replace(REQUEST, id="earlier-request"), STAGE, CAPABILITY)
        excluded = (
            replace(completed, request=REQUEST),
            replace(completed, request=replace(completed.request, room_id="other-room")),
            replace(completed, step_id="other-step"),
            replace(completed, capability="other-capability"),
        )
        self.assertFalse(self.offer(history=excluded).suggest_tool)
        offered = self.offer(history=(*excluded, completed))
        self.assertTrue(offered.suggest_tool)
        self.assertIs(offered.effect, Effect.ASK_REFERRAL_APPROVAL)
        self.assertEqual(offered.state.destinations, {Destination.DELEGATE})

    def test_at12c_unknown_outcome_blocks_fallback_and_new_recipient_needs_new_approval(self):
        start, evidence = self.prepare()
        second = start.state.pending_approval
        invoked = answer_existing_path(start.state, second, True, current=evidence)
        self.assertEqual(record_failure(invoked.state, replace(second, round=0), Failure.NO_EFFECT), Transition(invoked.state))
        unknown = record_failure(invoked.state, second, Failure.OUTCOME_UNKNOWN)
        self.assertIs(unknown.effect, Effect.CHECK_EXISTING_RESULT)
        self.assertEqual(offer_alternative(unknown.state, selected(OTHER)), Transition(unknown.state))
        self.assertEqual(record_failure(unknown.state, second, Failure.OUTCOME_UNKNOWN), Transition(unknown.state))
        self.assertEqual(unknown.state.progress.prepared, (PREPARED,))
        found_result = execution_finished(unknown.state, second, DELEGATE.recipient)
        self.assertIs(found_result.effect, Effect.REPORT_RESULT)
        self.assertEqual(found_result.state.request.thread_id, REQUEST.thread_id)

        failed = record_failure(unknown.state, second, Failure.NO_EFFECT)
        self.assertIs(failed.effect, Effect.FIND_ALTERNATIVE)
        first_for_other = offer_alternative(failed.state, selected(OTHER))
        self.assertIs(first_for_other.effect, Effect.ASK_REFERRAL_APPROVAL)
        self.assertEqual(first_for_other.state.progress, POST_PROGRESS)
        self.assertEqual(first_for_other.state.request, REQUEST)
        self.assertEqual(respond(first_for_other.state, second, True, selection=selected(OTHER)), Transition(first_for_other.state))
        first = first_for_other.state.pending_approval
        self.assertIs(first.purpose, Purpose.REFERRAL)
        self.assertEqual(first.plan.referrals, {OTHER})
        self.assertIs(
            respond(first_for_other.state, first, True, selection=selected(OTHER)).effect,
            Effect.CHECK_DELEGATE_READINESS,
        )

    def test_referral_failure_can_report_no_candidate_or_reconcile_existing_work(self):
        offered = self.offer()
        sent = answer_existing_path(offered.state, offered.state.pending_approval, True)
        operation = sent.state.operation
        unknown = record_failure(sent.state, operation, Failure.OUTCOME_UNKNOWN)
        self.assertEqual(reconcile_referrals(unknown.state, operation, frozenset({OTHER})), Transition(unknown.state))
        self.assertIs(
            reconcile_referrals(unknown.state, operation, frozenset({DELEGATE})).state.phase,
            Phase.VERIFYING_PREPARATION,
        )
        failed = record_failure(sent.state, operation, Failure.NO_EFFECT)
        self.assertEqual(offer_alternative(failed.state, Selection(CandidateStatus.UNAVAILABLE)), Transition(failed.state))
        for status in (CandidateStatus.NO_CANDIDATE, CandidateStatus.FORBIDDEN):
            alternative = offer_alternative(failed.state, Selection(status))
            self.assertIs(alternative.effect, Effect.REPORT_BLOCKED)
            self.assertIs(alternative.state.blocked, status)
            self.assertEqual(alternative.state.request, REQUEST)
            self.assertEqual(alternative.state.progress.prepared, (PREPARED,))

    def test_changed_first_approval_cannot_reuse_the_old_recipient_key(self):
        offered = self.offer()
        changed = offer_alternative(offered.state, selected(OTHER))
        old, new = offered.state.pending_approval, changed.state.pending_approval
        self.assertIs(changed.effect, Effect.ASK_REFERRAL_APPROVAL)
        self.assertGreater(new.round, old.round)
        self.assertEqual(respond(changed.state, old, True, selection=selected(OTHER)), Transition(changed.state))
        self.assertEqual(respond(changed.state, new, True, selection=selected(DELEGATE)), Transition(changed.state))
