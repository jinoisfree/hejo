"""Transitions for the original agent's two approvals in one room thread.

The caller authenticates the agent, owner reply, and preparation evidence.
Apply a transition to the current journal state before dispatching its effect;
use the existing request/stage idempotency contract for external calls.
"""

from dataclasses import dataclass, replace
from enum import Enum


class Destination(str, Enum):
    WORKSHOP = "workshop"
    MANAGEMENT = "management"
    DELEGATE = "delegate"


class RecipientKind(str, Enum):
    ROOM = "room"
    EMPLOYEE = "employee"


class CandidateStatus(str, Enum):
    ELIGIBLE = "eligible"
    NO_CANDIDATE = "no_candidate"
    UNAVAILABLE = "unavailable"
    FORBIDDEN = "forbidden"


class Failure(str, Enum):
    OUTCOME_UNKNOWN = "outcome_unknown"
    NO_EFFECT = "no_effect"


class Purpose(str, Enum):
    REFERRAL = "referral"
    START_ORIGINAL = "start_original"
    REVOKE = "revoke"


class Phase(str, Enum):
    AWAITING_REFERRAL_APPROVAL = "awaiting_referral_approval"
    REFERRING = "referring"
    VERIFYING_PREPARATION = "verifying_preparation"
    AWAITING_START_APPROVAL = "awaiting_start_approval"
    RUNNING_ORIGINAL = "running_original"
    REFERRAL_DECLINED = "referral_declined"
    START_DECLINED = "start_declined"
    AWAITING_OUTCOME = "awaiting_outcome"
    NEEDS_ALTERNATIVE = "needs_alternative"
    BLOCKED = "blocked"
    FINISHED = "finished"


class Effect(str, Enum):
    ASK_REFERRAL_APPROVAL = "ask_referral_approval"
    SUBMIT_REFERRALS = "submit_referrals"
    REVOKE_REFERRALS = "revoke_referrals"
    CHECK_DELEGATE_READINESS = "check_delegate_readiness"
    ASK_START_APPROVAL = "ask_start_approval"
    PREPARATION_CHANGED = "preparation_changed"
    RUN_ORIGINAL = "run_original"
    RUN_DELEGATED_STEP = "run_delegated_step"
    CHECK_EXISTING_RESULT = "check_existing_result"
    FIND_ALTERNATIVE = "find_alternative"
    REPORT_BLOCKED = "report_blocked"
    REPORT_RESULT = "report_result"


@dataclass(frozen=True)
class Request:
    id: str
    room_id: str
    thread_id: str
    employee_id: str


@dataclass(frozen=True)
class Recipient:
    kind: RecipientKind
    id: str


@dataclass(frozen=True)
class MaterialRef:
    id: str
    scope: str
    version: str


@dataclass(frozen=True)
class PreparedResult:
    step_id: str
    output: MaterialRef
    input_version: str


@dataclass(frozen=True)
class Progress:
    prepared: tuple[PreparedResult, ...]
    remaining: frozenset[str]
    blocked_reason: str

    def reusable(self, input_versions: dict[str, str]) -> tuple[PreparedResult, ...]:
        return tuple(result for result in self.prepared if input_versions.get(result.step_id) == result.input_version)


@dataclass(frozen=True)
class Referral:
    destination: Destination
    recipient: Recipient
    materials: frozenset[MaterialRef] = frozenset()


@dataclass(frozen=True)
class ReferralPlan:
    step_id: str
    capability: str
    referrals: frozenset[Referral]

    @property
    def destinations(self) -> frozenset[Destination]:
        return frozenset(referral.destination for referral in self.referrals)

    @property
    def delegate(self) -> Recipient | None:
        return next((referral.recipient for referral in self.referrals if referral.destination is Destination.DELEGATE), None)

    @property
    def workshop(self) -> Referral | None:
        return next((referral for referral in self.referrals if referral.destination is Destination.WORKSHOP), None)

    @property
    def has_valid_materials(self) -> bool:
        return all(
            isinstance(referral.materials, frozenset)
            and (referral.destination is not Destination.MANAGEMENT or bool(referral.materials))
            and all(_nonempty(material.id, material.scope, material.version) for material in referral.materials)
            for referral in self.referrals
        )


@dataclass(frozen=True)
class Selection:
    """Authority-derived eligibility for the exact recipient and materials."""
    status: CandidateStatus
    plan: ReferralPlan | None = None

    def allows(self, plan: ReferralPlan) -> bool:
        return self.status is CandidateStatus.ELIGIBLE and self.plan == plan


@dataclass(frozen=True)
class CompletedDelegation:
    request: Request
    step_id: str
    capability: str


@dataclass(frozen=True)
class AppliedPolicy:
    """Authority-derived confirmation of the exact change in its target room."""
    room_id: str
    referral: Referral


@dataclass(frozen=True)
class WorkshopDelivery:
    """Authority reads the approved publication and the target's effective assignment independently."""

    request: Request
    referral: Referral
    published: MaterialRef | None
    assigned: MaterialRef | None


@dataclass(frozen=True)
class Preparation:
    request: Request
    item_available: bool | None
    access_allowed: bool | None
    # Supplied by the authoritative reader. Covers the effective item and
    # permission revisions used to confirm the original work can start.
    revision: str | None = None
    service_connected: bool | None = None
    executor: Recipient | None = None
    executor_room_id: str | None = None
    applied_policy: AppliedPolicy | None = None
    workshop_delivery: WorkshopDelivery | None = None

    def verified_workshop_item(self, plan: ReferralPlan) -> MaterialRef | None:
        referral = plan.workshop
        delivery = self.workshop_delivery
        if (
            referral is not None and delivery is not None
            and delivery.request == self.request and delivery.referral == referral
            and delivery.published is not None and delivery.published == delivery.assigned
            and _nonempty(delivery.published.id, delivery.published.scope, delivery.published.version)
        ):
            return delivery.published
        return None

    def ready_for(self, request: Request, plan: ReferralPlan) -> bool:
        recipient = plan.delegate
        management = next((referral for referral in plan.referrals if referral.destination is Destination.MANAGEMENT), None)
        if recipient is not None and recipient.kind is RecipientKind.ROOM:
            executor_matches = (
                self.executor is not None
                and self.executor.kind is RecipientKind.EMPLOYEE
                and _nonempty(self.executor.id)
                and self.executor_room_id == recipient.id
            )
        else:
            executor_matches = self.executor == recipient
        return (
            self.request == request
            and self.item_available is True
            and self.access_allowed is True
            and plan.has_valid_materials
            and (plan.workshop is None or self.verified_workshop_item(plan) is not None)
            and (management is None or self.applied_policy == AppliedPolicy(request.room_id, management))
            and (self.service_connected is True or (recipient is None and self.service_connected is None))
            and executor_matches
            and isinstance(self.revision, str)
            and bool(self.revision.strip())
        )


@dataclass(frozen=True)
class ApprovalKey:
    request: Request
    purpose: Purpose
    round: int
    plan: ReferralPlan
    executor: Recipient | None = None


@dataclass(frozen=True)
class RequestState:
    request: Request
    plan: ReferralPlan
    progress: Progress
    phase: Phase = Phase.AWAITING_REFERRAL_APPROVAL
    completed: frozenset[Destination] = frozenset()
    approval_round: int = 1
    prepared_revision: str | None = None
    prepared_executor: Recipient | None = None
    operation: ApprovalKey | None = None
    blocked: CandidateStatus | None = None
    prepared_workshop_item: MaterialRef | None = None
    # A version 2 proposal to revoke an assignment instead of publishing one. Its
    # first approval has purpose REVOKE and its effect is REVOKE_REFERRALS.
    revoking: bool = False

    def matches_preparation(self, current: Preparation | None) -> bool:
        return (
            current is not None
            and current.ready_for(self.request, self.plan)
            and current.revision == self.prepared_revision
            and current.executor == self.prepared_executor
            and current.verified_workshop_item(self.plan) == self.prepared_workshop_item
        )

    @property
    def destinations(self) -> frozenset[Destination]:
        return self.plan.destinations

    @property
    def pending_referrals(self) -> frozenset[Referral]:
        return frozenset(referral for referral in self.plan.referrals if referral.destination not in self.completed)

    @property
    def pending_approval(self) -> ApprovalKey | None:
        if not self.plan.has_valid_materials:
            return None
        if self.phase is Phase.AWAITING_REFERRAL_APPROVAL:
            purpose = Purpose.REVOKE if self.revoking else Purpose.REFERRAL
        elif self.phase is Phase.AWAITING_START_APPROVAL:
            purpose = Purpose.START_ORIGINAL
        else:
            return None
        executor = self.prepared_executor if purpose is Purpose.START_ORIGINAL else None
        return ApprovalKey(self.request, purpose, self.approval_round, self.plan, executor)


@dataclass(frozen=True)
class Transition:
    state: RequestState
    effect: Effect | None = None
    suggest_tool: bool = False


def _nonempty(*values: str) -> bool:
    return all(isinstance(value, str) and value.strip() for value in values)


def _valid_plan(plan: ReferralPlan, progress: Progress) -> bool:
    return (
        _nonempty(plan.step_id, plan.capability, progress.blocked_reason)
        and plan.step_id in progress.remaining
        and not any(result.step_id == plan.step_id for result in progress.prepared)
        and isinstance(plan.referrals, frozenset)
        and bool(plan.referrals)
        and len(plan.destinations) == len(plan.referrals)
        and plan.has_valid_materials
        and all(
            isinstance(referral.destination, Destination)
            and isinstance(referral.recipient.kind, RecipientKind)
            and _nonempty(referral.recipient.id)
            for referral in plan.referrals
        )
    )


def propose(
    check: Preparation, selection: Selection, progress: Progress, *,
    history: tuple[CompletedDelegation, ...] = (), revoking: bool = False,
) -> Transition | None:
    """Propose help after authoritative checks establish a preparation gap."""
    request = check.request
    if not _nonempty(request.id, request.room_id, request.thread_id, request.employee_id):
        return None
    if type(check.item_available) is not bool or type(check.access_allowed) is not bool:
        return None
    destinations = frozenset(destination for missing, destination in (
        (not check.item_available, Destination.WORKSHOP),
        (not check.access_allowed, Destination.MANAGEMENT),
    ) if missing)
    if not destinations and check.service_connected is False and check.executor is None:
        destinations = frozenset({Destination.DELEGATE})
    plan = selection.plan
    if plan is None or not selection.allows(plan) or not _valid_plan(plan, progress) or plan.destinations != destinations:
        return None
    repeat = Destination.DELEGATE in destinations and any(
        earlier.request.id != request.id
        and earlier.request.room_id == request.room_id
        and earlier.step_id == plan.step_id
        and earlier.capability == plan.capability
        for earlier in history
    )
    return Transition(RequestState(request, plan, progress, revoking=revoking), Effect.ASK_REFERRAL_APPROVAL,
                      suggest_tool=repeat)


def referral_finished(state: RequestState, operation: ApprovalKey, referral: Referral) -> Transition:
    if (
        state.phase is not Phase.REFERRING
        or operation != state.operation
        or referral not in state.pending_referrals
    ):
        return Transition(state)
    completed = state.completed | {referral.destination}
    phase = Phase.VERIFYING_PREPARATION if completed == state.destinations else Phase.REFERRING
    return Transition(replace(state, completed=completed, phase=phase))


def proposal_finished(state: RequestState, operation: ApprovalKey) -> Transition:
    """A revocation ends with its one effect. A publication goes on to the start question like version 1."""
    if (
        state.phase not in (Phase.REFERRING, Phase.AWAITING_OUTCOME)
        or operation != state.operation
        or operation.purpose is not Purpose.REVOKE or not state.revoking
        or state.destinations != {Destination.WORKSHOP}
    ):
        return Transition(state)
    return Transition(replace(state, completed=state.destinations, phase=Phase.FINISHED), Effect.REPORT_RESULT)


def reconcile_referral(state: RequestState, operation: ApprovalKey, referral: Referral) -> Transition:
    """Resume one verified referral while other destinations still need receipts."""
    if (
        state.phase is not Phase.AWAITING_OUTCOME or operation != state.operation
        or operation.purpose is not Purpose.REFERRAL or referral not in state.pending_referrals
    ):
        return Transition(state)
    return referral_finished(replace(state, phase=Phase.REFERRING), operation, referral)


def choose_workshop(state: RequestState, selection: Selection) -> Transition:
    """Choose fabrication instead of an unapproved one-time delegation."""
    plan = selection.plan
    if (
        state.phase is not Phase.AWAITING_REFERRAL_APPROVAL or state.destinations != {Destination.DELEGATE}
        or plan is None or not selection.allows(plan) or not _valid_plan(plan, state.progress)
        or plan.destinations != {Destination.WORKSHOP}
        or (plan.step_id, plan.capability) != (state.plan.step_id, state.plan.capability)
    ):
        return Transition(state)
    return Transition(replace(state, plan=plan, approval_round=state.approval_round + 1), Effect.ASK_REFERRAL_APPROVAL)


def verify_preparation(state: RequestState, check: Preparation) -> Transition:
    if state.phase is not Phase.VERIFYING_PREPARATION or not check.ready_for(state.request, state.plan):
        return Transition(state)
    return Transition(replace(
        state,
        phase=Phase.AWAITING_START_APPROVAL,
        approval_round=state.approval_round + 1,
        prepared_revision=check.revision,
        prepared_executor=check.executor,
        prepared_workshop_item=check.verified_workshop_item(state.plan),
    ), Effect.ASK_START_APPROVAL)


def recheck_delegation_candidate(state: RequestState, selection: Selection | None) -> Transition | None:
    if selection is None or state.plan.delegate is None or state.phase not in (
        Phase.AWAITING_REFERRAL_APPROVAL, Phase.AWAITING_START_APPROVAL, Phase.VERIFYING_PREPARATION,
    ):
        return None
    if selection.status is CandidateStatus.FORBIDDEN:
        return offer_alternative(state, selection)
    if selection.status is CandidateStatus.NO_CANDIDATE:
        return Transition(replace(
            state, phase=Phase.NEEDS_ALTERNATIVE, operation=None, prepared_revision=None,
            prepared_executor=None, prepared_workshop_item=None,
        ), Effect.FIND_ALTERNATIVE)
    return None


def respond(
    state: RequestState, key: ApprovalKey, approved: bool, *, current: Preparation | None = None,
    selection: Selection | None = None,
) -> Transition:
    """Consume only the current key. The start reply needs a fresh readiness check."""
    pending = state.pending_approval
    if (
        pending is None or key != pending or key.purpose is not pending.purpose
        or type(key.round) is not int or type(approved) is not bool
    ):
        return Transition(state)
    if not approved:
        if pending.purpose in (Purpose.REFERRAL, Purpose.REVOKE):
            return Transition(replace(state, phase=Phase.REFERRAL_DECLINED))
        return Transition(replace(state, phase=Phase.START_DECLINED, prepared_revision=None, prepared_executor=None,
                                  prepared_workshop_item=None))
    rechecked = recheck_delegation_candidate(state, selection)
    if rechecked is not None:
        return rechecked
    if pending.purpose in (Purpose.REFERRAL, Purpose.REVOKE):
        if selection is None or not selection.allows(state.plan):
            return Transition(state)
        effect = Effect.CHECK_DELEGATE_READINESS if state.plan.delegate is not None else Effect.SUBMIT_REFERRALS
        if state.revoking:
            effect = Effect.REVOKE_REFERRALS
        return Transition(replace(state, phase=Phase.REFERRING, operation=pending), effect)
    if (
        selection is None or not selection.allows(state.plan)
        or not state.matches_preparation(current)
    ):
        return Transition(replace(
            state, phase=Phase.VERIFYING_PREPARATION, prepared_revision=None, prepared_executor=None,
            prepared_workshop_item=None,
        ), Effect.PREPARATION_CHANGED)
    effect = Effect.RUN_DELEGATED_STEP if state.plan.delegate is not None else Effect.RUN_ORIGINAL
    return Transition(replace(state, phase=Phase.RUNNING_ORIGINAL, operation=pending), effect)


def record_failure(state: RequestState, operation: ApprovalKey, failure: Failure) -> Transition:
    """Only a confirmed absence of an external effect opens a fallback."""
    if operation != state.operation or state.phase not in (
        Phase.REFERRING, Phase.RUNNING_ORIGINAL, Phase.AWAITING_OUTCOME,
    ):
        return Transition(state)
    if failure is Failure.NO_EFFECT:
        return Transition(replace(state, phase=Phase.NEEDS_ALTERNATIVE), Effect.FIND_ALTERNATIVE)
    if failure is Failure.OUTCOME_UNKNOWN and state.phase is not Phase.AWAITING_OUTCOME:
        return Transition(replace(state, phase=Phase.AWAITING_OUTCOME), Effect.CHECK_EXISTING_RESULT)
    return Transition(state)


def reconcile_referrals(
    state: RequestState, operation: ApprovalKey, confirmed: frozenset[Referral],
) -> Transition:
    """Accept reconciled success only when all unresolved referrals are confirmed."""
    if (
        state.phase is not Phase.AWAITING_OUTCOME
        or operation != state.operation or operation.purpose is not Purpose.REFERRAL
        or confirmed != state.pending_referrals
    ):
        return Transition(state)
    return Transition(replace(state, phase=Phase.VERIFYING_PREPARATION, completed=state.destinations))


def execution_finished(
    state: RequestState, operation: ApprovalKey, executor: Recipient | None,
) -> Transition:
    """Report only an authenticated result for the recorded start operation."""
    if (
        state.phase not in (Phase.RUNNING_ORIGINAL, Phase.AWAITING_OUTCOME)
        or operation != state.operation or operation.purpose is not Purpose.START_ORIGINAL
        or executor != operation.executor
    ):
        return Transition(state)
    return Transition(replace(state, phase=Phase.FINISHED), Effect.REPORT_RESULT)


def offer_alternative(state: RequestState, selection: Selection) -> Transition:
    if state.phase not in (
        Phase.AWAITING_REFERRAL_APPROVAL, Phase.VERIFYING_PREPARATION,
        Phase.AWAITING_START_APPROVAL, Phase.NEEDS_ALTERNATIVE,
    ):
        return Transition(state)
    if selection.status in (CandidateStatus.NO_CANDIDATE, CandidateStatus.FORBIDDEN):
        return Transition(replace(state, phase=Phase.BLOCKED, blocked=selection.status), Effect.REPORT_BLOCKED)
    plan = selection.plan
    if (
        plan is None or not selection.allows(plan) or not _valid_plan(plan, state.progress)
        or plan.step_id != state.plan.step_id or plan.capability != state.plan.capability
        or plan.destinations != state.destinations or plan == state.plan
    ):
        return Transition(state)
    completed = frozenset(
        referral.destination for referral in state.plan.referrals & plan.referrals
        if referral.destination in state.completed
    )
    return Transition(replace(
        state, plan=plan, phase=Phase.AWAITING_REFERRAL_APPROVAL, completed=completed,
        approval_round=state.approval_round + 1, prepared_revision=None, prepared_executor=None,
        prepared_workshop_item=None, operation=None,
    ), Effect.ASK_REFERRAL_APPROVAL)
