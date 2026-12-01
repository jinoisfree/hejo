"""Journal-backed request consumer."""

import asyncio
from contextlib import AsyncExitStack
from dataclasses import dataclass, fields, is_dataclass
from datetime import datetime, timezone
from enum import Enum
import json
import logging
import shutil
import time
import uuid

from .auth import AuthRejected
from . import room_request_approvals as decisions
from . import reply_rules
from . import room_request_proposal as proposals

META = "room_request_v1"
SERVICE_TIMEOUT = 5
RECOVERY_INTERVAL = 0.5
# While the CLI answers that a guidebook read is still pending, look again after a delay that grows
# geometrically from WAIT_FIRST up to WAIT_LAST seconds (0.5, 1.5, 4.5, 13.5, 30, 30, ...).
WAIT_FIRST = 0.5
WAIT_GROWTH = 3
WAIT_LAST = 30
_clock = time.monotonic
# A turn the gate delivered counts as running until room_turn_finished() ends it, or this many seconds pass.
TURN_LIMIT = 600
VERSIONS_KEPT = 512
# What the job writes next to the request state in a version 2 entry.
CARRIED = ("version", "proposal", "start_delivery", "start_approved_at")
log = logging.getLogger(__name__)


class Status(str, Enum):
    DONE = "done"
    NO_EFFECT = "no_effect"
    UNKNOWN = "unknown"


class EffectDeferred(OSError):
    """A provider could not check readiness for dispatch and sent no effect."""


@dataclass(frozen=True)
class UsageEvidence:
    """Observed use and expected-result check from the authoritative performer."""

    effect_key: str
    request: decisions.Request
    item: decisions.MaterialRef
    verified_result: bool


@dataclass(frozen=True)
class Receipt:
    status: Status
    executor: decisions.Recipient | None = None
    detail: str = ""
    usage: UsageEvidence | None = None

    def proves_use(self, key, request, item):
        evidence = self.usage
        return (
            item is not None and isinstance(evidence, UsageEvidence)
            and evidence.effect_key == key and evidence.request == request
            and evidence.item == item and evidence.verified_result is True
        )


def _encode(value):
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {field.name: _encode(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, frozenset):
        return sorted((_encode(item) for item in value), key=json.dumps)
    if isinstance(value, tuple):
        return [_encode(item) for item in value]
    return value


def _recipient(value):
    return decisions.Recipient(decisions.RecipientKind(value["kind"]), value["id"]) if value else None


def _referral(value):
    return decisions.Referral(decisions.Destination(value["destination"]), _recipient(value["recipient"]),
                              frozenset(decisions.MaterialRef(**ref) for ref in value["materials"]))


def _plan(value):
    return decisions.ReferralPlan(value["step_id"], value["capability"],
                                  frozenset(_referral(item) for item in value["referrals"]))


def _progress(value):
    return decisions.Progress(tuple(
        decisions.PreparedResult(item["step_id"], decisions.MaterialRef(**item["output"]), item["input_version"])
        for item in value["prepared"]
    ), frozenset(value["remaining"]), value["blocked_reason"])


def _state(raw):
    request = decisions.Request(**raw["request"])
    plan = _plan(raw["plan"])
    progress = _progress(raw["progress"])
    operation = raw["operation"]
    if operation is not None:
        operation = decisions.ApprovalKey(request, decisions.Purpose(operation["purpose"]),
                                          operation["round"], plan, _recipient(operation["executor"]))
    workshop_item = raw.get("prepared_workshop_item")
    return decisions.RequestState(
        request, plan, progress, phase=decisions.Phase(raw["phase"]),
        completed=frozenset(map(decisions.Destination, raw["completed"])),
        approval_round=raw["approval_round"], prepared_revision=raw["prepared_revision"],
        prepared_executor=_recipient(raw["prepared_executor"]), operation=operation,
        blocked=decisions.CandidateStatus(raw["blocked"]) if raw["blocked"] else None,
        prepared_workshop_item=decisions.MaterialRef(**workshop_item) if workshop_item is not None else None,
        revoking=raw.get("revoking", False),
    )


def _effect_key(operation, referral=None):
    scope = _encode(operation.executor or operation.plan.delegate)
    if referral is not None:
        scope = [referral.destination.value, _encode(referral.recipient)]
    return json.dumps([
        operation.request.id, operation.purpose.value, operation.round,
        operation.plan.step_id, scope,
    ], sort_keys=True, separators=(",", ":"))


REFERRING_JOBS = (decisions.Effect.SUBMIT_REFERRALS.value, decisions.Effect.REVOKE_REFERRALS.value)


async def _chunks(raw):
    yield raw


def _now():
    """ISO 8601 with its time zone: the moment the gate records a start approval."""
    return datetime.now(timezone.utc).isoformat()


def _next_referral(state):
    return min(state.pending_referrals, key=lambda referral: referral.destination.value, default=None)


def _prepared_steps(progress):
    return ", ".join(dict.fromkeys(result.step_id for result in progress.prepared))


class RoomRequestFlow:
    """Owns journal authority; the service owns live permissions and idempotent dispatch.

    Lookup returns None only for authoritative absence. A missing or
    ambiguous outcome must otherwise be reported as UNKNOWN.
    A workshop execution receives prepared_workshop_item. The service must
    conditionally execute on that exact approved publication and effective
    assignment, with the supplied revision and current access, at dispatch.
    Its DONE receipt must carry the same observed usage evidence at dispatch
    and lookup. The performer records the actual room, thread, staff member,
    item and version, and verifies the result against the expected outcome.
    """
    def __init__(self, adapter, service):
        self.adapter = adapter
        self.service = service
        self._drivers = {}
        self._discoveries = set()
        self._versions = {}
        self._negotiations = {}
        self._waits = {}
        self._rerun = set()
        self._starts = set()
        self._turns = {}
        self._held = {}
        self._wake = asyncio.Event()
        self._poller = None
        self._stopping = False

    def start(self):
        if self.service is not None:
            self._stopping = False
            self._poller = asyncio.create_task(self._poll())

    async def stop(self):
        self._stopping = True
        if self._poller:
            self._poller.cancel()
            await asyncio.gather(self._poller, return_exceptions=True)
            self._poller = None
        tasks = (tuple(self._drivers.values()) + tuple(self._discoveries) + tuple(self._negotiations.values())
                 + tuple(self._starts))
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def observe_delivery(self, request):
        discover = getattr(self.service, "discover", None)
        if self._stopping or not callable(discover):
            return
        task = asyncio.create_task(self._observe(discover, request))
        self._discoveries.add(task)
        task.add_done_callback(self._discoveries.discard)
        task.add_done_callback(self._log_failure)

    @staticmethod
    def _log_failure(task):
        if not task.cancelled() and task.exception() is not None:
            log.warning("room_request_failed type=%s", type(task.exception()).__name__)

    async def negotiated(self, request):
        """The version the CLI speaks for this request: 2, 1, or None when it could not be established.

        A service without negotiation is a version 1 service. A failed attempt is not remembered.
        """
        negotiate = getattr(self.service, "negotiate", None)
        if self.service is None or self._stopping:
            return None
        if not callable(negotiate):
            return 1
        if request.id in self._versions:
            return self._versions[request.id]
        task = self._negotiations.get(request.id)
        if task is None:
            task = asyncio.create_task(self._negotiate(negotiate, request))
            self._negotiations[request.id] = task
            task.add_done_callback(lambda _, key=request.id: self._negotiations.pop(key, None))
            task.add_done_callback(lambda done: done.cancelled() or done.exception())
        try:
            return await asyncio.shield(task)
        except (OSError, TimeoutError):
            return None

    async def _negotiate(self, negotiate, request):
        version = await self._call_service(negotiate, "version", request, None)
        self._versions[request.id] = version
        while len(self._versions) > VERSIONS_KEPT:
            del self._versions[next(iter(self._versions))]
        return version

    async def _observe(self, discover, request):
        if self._latest(request.id) or not self._live(request):
            return
        if await self.negotiated(request) != 1:
            # Version 2 requests start from an employee's proposal, never from discovery.
            return
        try:
            proposed = await self._call_service(discover, "discover", request, None, request)
        except (OSError, TimeoutError):
            return
        if proposed is not None:
            check, selection, progress = proposed
            if check.request == request:
                await self.offer(check, selection, progress)

    @property
    def journal(self):
        return self.adapter.journal

    def _latest(self, request_id):
        for row in reversed(self.journal.records):
            value = row.get("_meta", {}).get(META)
            if value and value["state"]["request"]["id"] == request_id:
                return value
        return None

    async def _call_service(self, call, method, request, entry, *args, **kwargs):
        if getattr(self.service, "requires_call_authority", False):
            plan = args[0].plan if method == "current" else None

            def authority(called_method, params):
                if called_method != method and (method, called_method) != ("dispatch", "version"):
                    raise EffectDeferred("workshop method did not match the journal call")
                return self._authorize_call(called_method, request, entry, params, plan)

            kwargs["authority"] = authority
        return await asyncio.wait_for(call(*args, **kwargs), SERVICE_TIMEOUT)

    def _authorize_call(self, method, request, entry, params, plan):
        latest = self._latest(request.id)
        if self._stopping or self.journal.faulted or latest is not entry or not self._live(request):
            raise EffectDeferred("workshop request no longer matches the journal")
        stored = _state(latest["state"]) if latest is not None else None
        if stored is not None and stored.request != request:
            raise EffectDeferred("workshop request attribution did not match the journal")
        origin = _encode(request)
        job = latest["job"] if latest is not None else None
        key = latest["effect_key"] if job else None
        referral = _next_referral(stored) if job in REFERRING_JOBS else None
        operation = stored.operation if job else None
        if job and (operation is None or key != _effect_key(operation, referral)):
            raise EffectDeferred("workshop effect key did not match the journal")
        second = latest is not None and latest.get("version") == 2
        approved_at = latest.get("start_approved_at") if second and job == decisions.Effect.RUN_ORIGINAL.value else None
        if second and job == decisions.Effect.RUN_ORIGINAL.value and not approved_at:
            raise EffectDeferred("workshop start approval time is not recorded")
        wire = _encode(referral)
        change = None
        if second and job in REFERRING_JOBS:
            if job == decisions.Effect.REVOKE_REFERRALS.value:
                wire = {**wire, "expected_generation": (latest.get("proposal") or {}).get("expected_generation")}
            else:
                try:
                    change = proposals.recorded_change(latest.get("proposal"), referral)
                except ValueError:
                    raise EffectDeferred("workshop recorded draft did not match the approved material") from None

        if method == "discover":
            if stored is not None or params != origin:
                raise EffectDeferred("workshop discovery did not match the origin")
        elif method == "version" and stored is None:
            if params != {}:
                raise EffectDeferred("workshop negotiation carries no parameters")
        elif method == "current":
            if (stored is not None and stored.plan != plan) or params != {"request": origin, "plan": _encode(plan)}:
                raise EffectDeferred("workshop preparation query did not match the journal")
        else:
            self._authorize_effect_call(method, params, stored, job, key, referral, wire, change, second, approved_at)
        proof = {
            "request": origin, "effect_key": key, "effect": job,
            "phase": stored.phase.value if stored is not None else None,
            "approval": _encode(operation), "referral": wire,
            "prepared_revision": stored.prepared_revision if stored is not None else None,
            "prepared_workshop_item": _encode(stored.prepared_workshop_item) if stored is not None else None,
        }
        if second:
            proof["change"] = change
            proof["start_approved_at"] = approved_at
        return proof

    @staticmethod
    def _authorize_effect_call(method, params, stored, job, key, referral, wire, change, second, approved_at):
        if job in REFERRING_JOBS:
            phase = decisions.Phase.REFERRING
            purpose = (decisions.Purpose.REVOKE if job == decisions.Effect.REVOKE_REFERRALS.value
                       else decisions.Purpose.REFERRAL)
            if referral is None or referral != stored.plan.workshop or (stored.revoking != (purpose is decisions.Purpose.REVOKE)):
                raise EffectDeferred("workshop referral did not match the approved plan")
        elif job == decisions.Effect.RUN_ORIGINAL.value:
            phase, purpose = decisions.Phase.RUNNING_ORIGINAL, decisions.Purpose.START_ORIGINAL
        else:
            raise EffectDeferred("workshop call has no approved journal job")
        if stored.operation.purpose is not purpose or stored.plan.workshop is None:
            raise EffectDeferred("workshop call did not match the recorded approval")
        if method == "lookup":
            wanted = {"effect_key": key, **({"start_approved_at": approved_at} if second else {})}
            if stored.phase not in (phase, decisions.Phase.AWAITING_OUTCOME) or params != wanted:
                raise EffectDeferred("workshop lookup did not match the pending effect")
            return
        if stored.phase is not phase:
            raise EffectDeferred("workshop job can only be looked up")
        if method == "version" and params == {}:
            return
        expected = {
            "effect_key": key, "effect": job, "approval": _encode(stored.operation),
            "referral": wire, "prepared_revision": stored.prepared_revision,
            "prepared_workshop_item": _encode(stored.prepared_workshop_item),
        }
        if second:
            expected["change"] = change
            expected["start_approved_at"] = approved_at
        if method != "dispatch" or params != expected:
            raise EffectDeferred("workshop dispatch did not match the pending effect")

    def _entries(self):
        latest = {}
        for row in reversed(self.journal.records):
            value = row.get("_meta", {}).get(META)
            if value:
                latest.setdefault(value["state"]["request"]["id"], value)
        return latest

    def _history(self, room_id):
        for value in self._entries().values():
            raw = value["state"]
            if raw["phase"] == decisions.Phase.FINISHED.value and raw["request"]["room_id"] == room_id:
                state = _state(raw)
                if state.plan.delegate is not None and self.journal.message(state.request.id) is not None:
                    yield decisions.CompletedDelegation(state.request, state.plan.step_id, state.plan.capability)

    def _live(self, request):
        room = self.journal.rooms.get(request.room_id)
        origin = self.journal.message(request.id)
        return (
            room is not None and not room.get("archived") and request.employee_id in room["members"]
            and any(employee["id"] == request.employee_id for employee in self.adapter.employees())
            and not self.journal.deleted(request.room_id, request.thread_id)
            and origin is not None and origin["role"] == "owner"
            and (origin.get("room"), origin["thread"]) == (request.room_id, request.thread_id)
            and request.employee_id in origin.get("_meta", {}).get("recipients", [])
        )

    async def _write(self, state, *, question=None, job=None, text=None, buttons=False, offer_workshop=False,
                     carried=None, attached=None):
        request = state.request
        values = {"state": _encode(state), "question": question, "job": job}
        # The negotiated version and the recorded proposal belong to the request, not to one step.
        earlier = self._latest(request.id) or {}
        values.update(carried if carried is not None else {name: earlier[name] for name in CARRIED if name in earlier})
        if job:
            referral = _next_referral(state) if job in REFERRING_JOBS else None
            values["effect_key"] = _effect_key(state.operation, referral)
        common = {"v": 1, "room": request.room_id}
        if text is None:
            declined = state.phase in (decisions.Phase.REFERRAL_DECLINED, decisions.Phase.START_DECLINED)
            frame = {**common, "type": "state", "msg_id": question, "reply_state": "closed" if declined else "answered"}
        else:
            msg_id = str(uuid.uuid4())
            closed = state.phase in (decisions.Phase.FINISHED, decisions.Phase.BLOCKED)
            frame = {
                **common, "type": "message", "msg_id": msg_id, "employee": request.employee_id,
                "thread": request.thread_id, "role": "employee", "text": text,
                "files": attached[0] if attached else [],
                "buttons": [], "reply_state": "closed" if closed else None,
                "ts": datetime.now(timezone.utc).isoformat(),
            }
            if buttons:
                values.update(question=msg_id, answers={})
                frame["reply_state"] = "asked"
                for label, approved, style in (("승인", True, "primary"), ("거절", False, "danger")):
                    button_id = str(uuid.uuid4())
                    frame["buttons"].append({"id": button_id, "label": label, "kind": "approval", "style": style})
                    values["answers"][button_id] = approved
                if offer_workshop:
                    button_id = str(uuid.uuid4())
                    frame["buttons"].append({"id": button_id, "label": "상시 도구 제작", "kind": "approval", "style": "default"})
                    values["answers"][button_id] = "choose_workshop"
        self.adapter._validate_frame(frame)
        internal = {META: values, **({"files": attached[1]} if attached else {})}
        if text is not None and frame["reply_state"] == "closed" and not frame["buttons"]:
            # A closed notice has no buttons. Say so, or the history projection adds the standard reply buttons.
            internal["button_policy_version"] = reply_rules.EXPLICIT_BUTTONS_VERSION
        saved = await self.journal.append(frame, internal)
        await self.adapter.server.broadcast(saved)
        self._wake.set()

    async def offer(self, check, selection, progress):
        return await self.offer_as(check, selection, progress) == "offered"

    async def offer_as(self, check, selection, progress, *, carried=None, revoking=False):
        """Offer the approval buttons. The answer is "offered", "denied" (the gate refused: nothing was written)
        or "unavailable" (the CLI could not answer)."""
        if self._stopping or self.service is None:
            return "unavailable"
        offered = decisions.propose(check, selection, progress, revoking=revoking)
        if offered is None:
            return "denied"
        state = offered.state
        if not self._supports(state.plan):
            return "denied"
        selected, _ = await self._current(state, version=(carried or {}).get("version", 1))
        if not selected.allows(state.plan):
            return "unavailable" if selected.status is decisions.CandidateStatus.UNAVAILABLE else "denied"
        staged = None
        if carried and proposals.needs_attachment(carried["proposal"]):
            # The owner reads the whole draft as an attachment. Staging takes the file lock, so it
            # happens before the locks below, which keep the file lock first.
            name, raw = proposals.attachment(carried["proposal"])
            try:
                staged = await self.adapter.files.stage(state.request.employee_id, name, _chunks(raw))
            except (OSError, ValueError):
                return "unavailable"
        promoted = False
        try:
            async with AsyncExitStack() as locks:
                if staged is not None:
                    await locks.enter_async_context(self.adapter.files.lock)
                await locks.enter_async_context(self.adapter._publish_lock)
                if self._stopping or not self._live(state.request) or self._latest(state.request.id):
                    return "denied"
                offered = decisions.propose(check, selection, progress,
                                            history=tuple(self._history(state.request.room_id)), revoking=revoking)
                attached = None
                if staged is not None:
                    files = self.adapter.files
                    descriptors, moved = files.promote(state.request.employee_id, [staged["file_id"]])
                    attached = descriptors, files.registration(state.request.employee_id, "employee", descriptors)
                    # What the owner can open is exactly what the buttons approve.
                    with open(attached[1][0]["path"], "rb") as source:
                        if proposals.digest(source.read()) != carried["proposal"]["digest"]:
                            files.rollback(moved)
                            return "denied"
                try:
                    await self._offer_prompt(state, suggest_tool=offered.suggest_tool, carried=carried or {},
                                             attached=attached)
                except BaseException:
                    if staged is not None:
                        files.rollback(moved)
                    raise
                promoted = True
                return "offered"
        finally:
            if staged is not None and not promoted:
                shutil.rmtree(self.adapter.files.pending(state.request.employee_id, staged["file_id"]), ignore_errors=True)

    def _supports(self, plan):
        if plan.destinations == {decisions.Destination.DELEGATE}:
            return getattr(self.service, "supports_delegation", True)
        return bool(plan.destinations) and plan.destinations <= self._referral_routes()

    def _referral_routes(self):
        routes = getattr(self.service, "referral_routes", ())
        return routes if isinstance(routes, (set, frozenset)) else frozenset()

    async def _offer_prompt(self, state, *, suggest_tool=False, carried=None, attached=None):
        labels = {
            decisions.Destination.DELEGATE: "대리 준비 확인",
            decisions.Destination.WORKSHOP: "공방 제작·연결",
            decisions.Destination.MANAGEMENT: "관리실 정책 변경",
        }
        reason = " ".join(state.progress.blocked_reason.split())
        lines = ["아래 의뢰를 보낼까요?", f"막힌 이유: {reason}"]
        if state.progress.prepared:
            lines.append(f"준비한 단계: {_prepared_steps(state.progress)}")
        lines.append(f"의뢰할 단계: {state.plan.step_id}")
        for referral in sorted(state.pending_referrals, key=lambda value: value.destination.value):
            materials = ", ".join(f"{ref.id} · {ref.scope} ({ref.version})" for ref in sorted(
                referral.materials, key=lambda ref: (ref.id, ref.scope, ref.version),
            )) or "없음"
            lines.append(f"{labels[referral.destination]} · {referral.recipient.id}\n전달 자료: {materials}")
        workshop = (
            suggest_tool and callable(getattr(self.service, "workshop_option", None))
            and decisions.Destination.WORKSHOP in self._referral_routes()
        )
        if workshop:
            lines.append("이전에 위임한 단계예요. 이번 한 번 위임하거나, 공방에 상시 도구 제작을 제안할 수 있어요.")
        if carried:
            lines = self._proposal_lines(state, carried["proposal"])
        await self._write(state, text="\n".join(lines), buttons=True, offer_workshop=workshop, carried=carried,
                          attached=attached)

    @staticmethod
    def _proposal_lines(state, record):
        title = "아래 지급을 회수할까요?" if state.revoking else "아래 제안을 공방에 게시하고 지급할까요?"
        who = "요청한 직원" if state.revoking else "제안한 직원"
        return [title, f"{who} · {state.request.employee_id}", *proposals.preview(record, state.plan)]

    async def _close_workshop_choice(self, question, request):
        message = self.journal.message(question)
        if (
            message is None or message.get("reply_state") != "asked"
            or (message.get("room"), message.get("thread")) != (request["room_id"], request["thread_id"])
            or message.get("_meta", {}).get(META, {}).get("state", {}).get("request") != request
        ):
            return
        frame = {"v": 1, "type": "state", "room": request["room_id"], "msg_id": question, "reply_state": "closed"}
        self.adapter._validate_frame(frame)
        saved = await self.journal.append(frame)
        await self.adapter.server.broadcast(saved)

    async def recover_workshop_choices(self):
        async with self.adapter._publish_lock:
            choices, unclosed = {}, {}
            for row in self.journal.records:
                if row["type"] == "state" and row.get("reply_state") != "asked":
                    unclosed.pop(row["msg_id"], None)
                entry = row.get("_meta", {}).get(META)
                if row["type"] != "message" or not entry or not entry.get("answers") or entry["question"] != row["msg_id"]:
                    continue
                state = entry["state"]
                request = state["request"]
                if (row.get("room"), row.get("thread")) != (request["room_id"], request["thread_id"]):
                    continue
                choice = choices.pop(request["id"], None)
                if "choose_workshop" in entry["answers"].values():
                    choices[request["id"]] = entry
                elif (
                    choice is not None and choice["state"]["request"] == request
                    and state["phase"] == decisions.Phase.AWAITING_REFERRAL_APPROVAL.value
                    and state["approval_round"] == choice["state"]["approval_round"] + 1
                    and {item["destination"] for item in state["plan"]["referrals"]} == {decisions.Destination.WORKSHOP.value}
                ):
                    # The persisted replacement is authoritative even if its predecessor was never closed.
                    unclosed[choice["question"]] = request
            for question, request in unclosed.items():
                await self._close_workshop_choice(question, request)

    async def _current(self, state, entry=None, *, version=None):
        version = version or (entry.get("version", 1) if entry else 1)
        try:
            return await self._call_service(self.service.current, "current", state.request, entry, state,
                                            **({"version": version} if version != 1 else {}))
        except (OSError, TimeoutError):
            return decisions.Selection(decisions.CandidateStatus.UNAVAILABLE), None

    async def _authenticated(self, conn, request):
        if conn not in self.adapter.server.connections:
            return False
        if conn.hub_token is not None:
            try:
                if await self.adapter.hub.verify(conn.hub_token, fresh=True) != conn.device_id:
                    return False
            except AuthRejected:
                return False
        elif self.adapter.auth.devices().get(conn.device_id, {}).get("revoked", True):
            return False
        return self.adapter._is_sender_authorized(
            "owner", "dm", "room:" + request.room_id, thread_id=request.thread_id,
        ) is True

    async def click(self, frame, conn, source):
        request_id = source["state"]["request"]["id"]
        entry = self._latest(request_id)
        if self._stopping or self.service is None or entry is None or frame["msg_id"] != entry["question"]:
            return
        state = _state(entry["state"])
        if not self._supports(state.plan):
            return
        key = state.pending_approval
        approved = source.get("answers", {}).get(frame["button_id"])
        if key is None or approved is None or not self._live(state.request) or not await self._authenticated(conn, state.request):
            return
        if approved == "choose_workshop":
            option = getattr(self.service, "workshop_option", None)
            if not callable(option):
                return
            try:
                selection = await asyncio.wait_for(option(state), SERVICE_TIMEOUT)
            except (OSError, TimeoutError):
                return
            if selection is None:
                return
            result = decisions.choose_workshop(state, selection)
        else:
            selection, check = await self._current(state, entry) if approved else (None, None)
            result = decisions.respond(state, key, approved, current=check, selection=selection)
        async with self.adapter._publish_lock:
            message = self.journal.message(frame["msg_id"])
            if (
                not self._unchanged(state, entry) or not self._supports(result.state.plan) or not message
                or not any(button["id"] == frame["button_id"] for button in message.get("buttons", []))
                or conn not in self.adapter.server.connections
                or (conn.hub_token is None and self.adapter.auth.devices().get(conn.device_id, {}).get("revoked", True))
                or self.adapter._is_sender_authorized(
                    "owner", "dm", "room:" + state.request.room_id, thread_id=state.request.thread_id,
                ) is not True
            ):
                return
            if result.state == state:
                return
            if result.effect is decisions.Effect.ASK_REFERRAL_APPROVAL:
                await self._offer_prompt(result.state)
                await self._close_workshop_choice(entry["question"], entry["state"]["request"])
                return
            job = result.effect.value if result.effect in (
                decisions.Effect.CHECK_DELEGATE_READINESS, decisions.Effect.RUN_DELEGATED_STEP,
                decisions.Effect.SUBMIT_REFERRALS, decisions.Effect.REVOKE_REFERRALS, decisions.Effect.RUN_ORIGINAL,
            ) else None
            carried = None
            if entry.get("version") == 2 and result.effect is decisions.Effect.RUN_ORIGINAL:
                # The start approval is recorded once, with the click. Everything after keeps this value.
                carried = {**{name: entry[name] for name in CARRIED if name in entry}, "start_approved_at": _now()}
            await self._write(result.state, question=entry["question"], job=job, carried=carried)
            if result.effect is decisions.Effect.PREPARATION_CHANGED:
                await self._write(result.state, text="준비 상태가 바뀌어 실행을 보류했어요.")
            elif result.effect is decisions.Effect.REPORT_BLOCKED:
                await self._report_forbidden(result.state)
        if job and not self._stopping:
            self._schedule(request_id)

    def _pending(self):
        pending = []
        for request_id, entry in self._entries().items():
            if not entry["job"] and entry["state"]["phase"] not in (
                decisions.Phase.VERIFYING_PREPARATION.value, decisions.Phase.NEEDS_ALTERNATIVE.value,
            ):
                continue
            state = _state(entry["state"])
            if state.plan.has_valid_materials and self._live(state.request):
                pending.append(request_id)
        return pending

    def _schedule(self, request_id):
        existing = self._drivers.get(request_id)
        if existing is not None:
            return existing
        task = asyncio.create_task(self._drive(request_id))
        self._drivers[request_id] = task
        task.add_done_callback(lambda _: self._drive_ended(request_id))
        task.add_done_callback(self._log_failure)
        return task

    def _drive_ended(self, request_id):
        self._drivers.pop(request_id, None)
        if request_id in self._rerun:
            self._rerun.discard(request_id)
            if not self._stopping:
                self._schedule(request_id)

    def turn_started(self, key, message_id):
        """The gate delivered a turn for key = (employee, room, thread); it runs until it is finished."""
        for other in list(self._turns):      # turns that never ended expire everywhere, not only under this key
            self._busy(other)
        self._turns.setdefault(key, {})[message_id] = _clock()

    def _busy(self, key):
        turns = self._turns.get(key, {})
        for message_id, since in list(turns.items()):
            if _clock() - since >= TURN_LIMIT:
                del turns[message_id]
        if not turns:
            self._turns.pop(key, None)
        return bool(turns)

    def turn_ended(self, key, message_id):
        turns = self._turns.get(key)
        if not turns or message_id not in turns:
            return False
        del turns[message_id]
        if not turns:
            self._turns.pop(key)
        for request_id, held_key in list(self._held.items()):
            if held_key == key:
                self._launch_start(request_id)
        return True

    def turn_finished(self, scope):
        """The turn of the caller's own delivery is over. Anything else, or no delivery, is ignored."""
        if scope is None:
            return False
        employee, room, thread, message = scope
        return self.turn_ended((employee, room, thread), message)

    def _launch_start(self, request_id):
        if self._stopping:
            return
        task = asyncio.create_task(self._start_reader(request_id))
        self._starts.add(task)
        task.add_done_callback(self._starts.discard)
        task.add_done_callback(self._log_failure)

    def wake(self, request_id, scope):
        """Look again now at a request waiting for a guidebook read, when the caller's delivery belongs to it.

        scope is the current delivery (employee, room, thread, message). It belongs to the request when it names
        the request's employee, room and thread and is the owner message or the start delivery of that request.
        """
        entry = self._latest(request_id)
        if (
            scope is None or entry is None or entry.get("version") != 2
            or entry["job"] != decisions.Effect.RUN_ORIGINAL.value
        ):
            return False
        state = _state(entry["state"])
        request = state.request
        employee, room, thread, message = scope
        start = (entry.get("start_delivery") or {}).get("id")
        if (
            (employee, room, thread) != (request.employee_id, request.room_id, request.thread_id)
            or message not in (request_id, start) or state.phase is not decisions.Phase.AWAITING_OUTCOME
            or self._stopping or not self._live(request)
        ):
            return False
        self._waits.pop(request_id, None)
        if request_id in self._drivers:
            self._rerun.add(request_id)      # the running look may predate the change: look once more
        else:
            self._schedule(request_id)
        return True
    async def recover(self):
        if self.service is not None:
            await asyncio.gather(*(self._schedule(request_id) for request_id in self._pending()), return_exceptions=True)

    async def _poll(self):
        while True:
            self._wake.clear()
            pending = self._pending()
            if not pending:
                await self._wake.wait()
                continue
            for request_id in pending:
                if self._due(request_id):
                    self._schedule(request_id)
            await asyncio.sleep(RECOVERY_INTERVAL)

    def _due(self, request_id):
        """False while the request is waiting for a guidebook read and its next look is not yet due."""
        wait = self._waits.get(request_id)
        return wait is None or _clock() >= wait[1]

    def _note_wait(self, request_id, waiting):
        if not waiting:
            self._waits.pop(request_id, None)
            return
        delay = min(self._waits[request_id][0] * WAIT_GROWTH, WAIT_LAST) if request_id in self._waits else WAIT_FIRST
        self._waits[request_id] = (delay, _clock() + delay)

    def _unchanged(self, state, entry):
        return not self._stopping and self._live(state.request) and self._latest(state.request.id) == entry

    async def _record_start_approval(self, request_id):
        """A version 2 start that was approved before the time was recorded gets it once, now, and keeps it."""
        async with self.adapter._publish_lock:
            entry = self._latest(request_id)
            if (
                entry is None or self._stopping or entry.get("version") != 2
                or entry["job"] != decisions.Effect.RUN_ORIGINAL.value or entry.get("start_approved_at")
            ):
                return
            state = _state(entry["state"])
            if self._live(state.request):
                carried = {**{name: entry[name] for name in CARRIED if name in entry}, "start_approved_at": _now()}
                await self._write(state, question=entry["question"], job=entry["job"], carried=carried)

    async def _drive(self, request_id):
        entry = self._latest(request_id)
        if entry and entry.get("version") == 2 and entry["job"] == decisions.Effect.RUN_ORIGINAL.value:
            if not entry.get("start_approved_at"):
                await self._record_start_approval(request_id)
                entry = self._latest(request_id)
        if not entry:
            return
        state = _state(entry["state"])
        if not state.plan.has_valid_materials or not self._live(state.request) or not self._supports(state.plan):
            return
        if not entry["job"]:
            await self._continue_waiting(state, entry)
            return
        operation = state.operation
        key = entry["effect_key"]
        effect = decisions.Effect(entry["job"])
        referral = _next_referral(state) if entry["job"] in REFERRING_JOBS else None
        second = entry.get("version") == 2
        speak = {"version": 2, "start_approved_at": (entry.get("start_approved_at")
                 if effect is decisions.Effect.RUN_ORIGINAL else None)} if second else {}
        forbidden = False
        failed = False
        try:
            receipt = await self._call_service(self.service.lookup, "lookup", state.request, entry, key, **speak)
            if receipt is None and state.phase is not decisions.Phase.AWAITING_OUTCOME:
                selection, check = await self._current(state, entry)
                if selection.status is decisions.CandidateStatus.UNAVAILABLE:
                    return
                async with self.adapter._publish_lock:
                    if not self._unchanged(state, entry) or not self._supports(state.plan):
                        return
                if not selection.allows(state.plan) or (
                    effect in (decisions.Effect.RUN_DELEGATED_STEP, decisions.Effect.RUN_ORIGINAL)
                    and (not state.matches_preparation(check) or state.prepared_executor != operation.executor)
                ):
                    forbidden = selection.status is decisions.CandidateStatus.FORBIDDEN
                    receipt = Receipt(Status.NO_EFFECT)
                else:
                    options = {"prepared_revision": state.prepared_revision}
                    if referral is not None:
                        options["referral"] = referral
                    if second:
                        options.update(speak)
                        if effect is decisions.Effect.REVOKE_REFERRALS:
                            options["expected_generation"] = entry["proposal"]["expected_generation"]
                        elif effect is decisions.Effect.SUBMIT_REFERRALS:
                            options["change"] = self._recorded_change(entry, referral)
                    if effect is decisions.Effect.RUN_ORIGINAL and state.prepared_workshop_item is not None:
                        options["prepared_workshop_item"] = state.prepared_workshop_item
                    receipt = await self._call_service(
                        self.service.dispatch, "dispatch", state.request, entry, key, effect, operation, **options,
                    )
        except EffectDeferred:
            return
        except (OSError, TimeoutError):
            receipt = Receipt(Status.UNKNOWN)
            failed = True
        if receipt is None:
            return
        # The CLI itself says the approved guidebook has not been read yet. That is waiting, not a failed lookup.
        item = state.prepared_workshop_item
        waiting = (
            second and not failed and effect is decisions.Effect.RUN_ORIGINAL and receipt.status is Status.UNKNOWN
            and item is not None and item.scope == "guidebook"
        )
        self._note_wait(request_id, waiting)
        unread = (
            second and not forbidden and effect is decisions.Effect.RUN_ORIGINAL and receipt.status is Status.NO_EFFECT
            and item is not None and item.scope == "guidebook"
        )
        if second and receipt.status is Status.DONE and effect is decisions.Effect.REVOKE_REFERRALS:
            # A revocation has no original work to start: one report ends it.
            result = decisions.proposal_finished(state, operation)
            async with self.adapter._publish_lock:
                if self._unchanged(state, entry) and result.effect is decisions.Effect.REPORT_RESULT:
                    await self._write(result.state, text=f"지급을 회수했어요.\n{receipt.detail[:1000]}".rstrip())
            return
        prepared = None
        if receipt.status is Status.DONE and (effect is decisions.Effect.CHECK_DELEGATE_READINESS or referral is not None):
            referral = referral or next(iter(state.plan.referrals))
            if state.phase is decisions.Phase.AWAITING_OUTCOME:
                result = decisions.reconcile_referral(state, operation, referral)
            else:
                result = decisions.referral_finished(state, operation, referral)
            ready = (await self._current(result.state, entry)
                     if result.state.phase is decisions.Phase.VERIFYING_PREPARATION else None)
            prepared = (result.state, ready)
        async with self.adapter._publish_lock:
            if self._unchanged(state, entry):
                await self._settle(state, entry["question"], key, effect, receipt, prepared, forbidden=forbidden,
                                   waiting=waiting, unread=unread)
        if waiting and not self._stopping:
            # The employee has not read the approved guidebook because no turn exists yet to read it.
            self._launch_start(request_id)

    async def _start_reader(self, request_id):
        """Give the employee one turn to read the approved guidebook, once, from the owner's start approval.

        The mark is journaled before the delivery, so a restart or a repeated look never delivers twice.
        """
        async with self.adapter._publish_lock:
            entry = self._latest(request_id)
            if (
                self._stopping or entry is None or entry.get("version") != 2 or entry.get("start_delivery")
                or entry["job"] != decisions.Effect.RUN_ORIGINAL.value
            ):
                return
            state = _state(entry["state"])
            item = state.prepared_workshop_item
            if (
                state.phase is not decisions.Phase.AWAITING_OUTCOME or not self._live(state.request)
                or item is None or item.scope != "guidebook"
            ):
                self._held.pop(request_id, None)
                return
            key = (state.request.employee_id, state.request.room_id, state.request.thread_id)
            if self._busy(key):
                # A turn of this thread is running and would absorb the start. Wait for it to end.
                self._held[request_id] = key
                return
            self._held.pop(request_id, None)
            mark = {"id": str(uuid.uuid4()), "approval_question": entry["question"], "round": state.operation.round}
            carried = {name: entry[name] for name in CARRIED if name in entry}
            # The turn counts from here, before the write yields: no other delivery can see this thread as idle
            # between the check above and the mark. A write that fails takes the turn back.
            self.turn_started(key, mark["id"])
            try:
                await self._write(state, question=entry["question"], job=entry["job"], carried={**carried, "start_delivery": mark})
            except BaseException:
                self.turn_ended(key, mark["id"])
                raise
        origin = self.journal.message(request_id) or {}
        note = (
            "[hejo 시작 승인 알림] 사장님이 이 스레드에서 가이드북 "
            f"'{item.id}'의 사용을 승인했어요. 사장님이 새로 쓴 글이 아니라 승인 기록을 근거로 문이 보내는 알림이에요.\n"
            "승인한 가이드북을 읽기 도구로 읽고, 아래 원래 요청을 이어서 마쳐 주세요.\n"
            f"원래 요청: {str(origin.get('text', ''))[:1000]}"
        )
        try:
            sent = await self.adapter.deliver_start(state.request, mark["id"], note, {
                "request": request_id, "approval_question": mark["approval_question"], "round": mark["round"]})
        except BaseException:
            self.turn_ended(key, mark["id"])
            raise
        if not sent:
            self.turn_ended(key, mark["id"])

    @staticmethod
    def _recorded_change(entry, referral):
        try:
            return proposals.recorded_change(entry.get("proposal"), referral)
        except ValueError:
            raise EffectDeferred("workshop recorded draft did not match the approved material") from None

    async def _continue_waiting(self, state, entry):
        if state.phase is decisions.Phase.VERIFYING_PREPARATION:
            ready = await self._current(state, entry)
            async with self.adapter._publish_lock:
                if self._unchanged(state, entry):
                    selection, _ = ready
                    rechecked = decisions.recheck_delegation_candidate(state, selection)
                    if rechecked is None:
                        await self._ask_to_start(state, ready)
                    elif rechecked.effect is decisions.Effect.REPORT_BLOCKED:
                        await self._report_forbidden(rechecked.state)
                    else:
                        await self._write(rechecked.state, text="기존 수임자를 사용할 수 없어 다른 수임자를 확인 중이에요.")
        elif state.phase is decisions.Phase.NEEDS_ALTERNATIVE:
            alternate = getattr(self.service, "alternative", None)
            if callable(alternate):
                try:
                    selection = await asyncio.wait_for(alternate(state), SERVICE_TIMEOUT)
                except (OSError, TimeoutError):
                    return
            elif state.operation is None or state.plan.delegate is not None:
                # This phase is reached before dispatch or after a confirmed NO_EFFECT.
                selection = decisions.Selection(decisions.CandidateStatus.NO_CANDIDATE)
            else:
                return
            if selection is None:
                return
            result = decisions.offer_alternative(state, selection)
            async with self.adapter._publish_lock:
                if not self._unchanged(state, entry):
                    return
                if result.effect is decisions.Effect.ASK_REFERRAL_APPROVAL:
                    await self._offer_prompt(result.state)
                elif result.effect is decisions.Effect.REPORT_BLOCKED:
                    if result.state.blocked is decisions.CandidateStatus.FORBIDDEN:
                        text = "현재 정책에서 이 의뢰나 실행을 허용하지 않아요."
                    else:
                        text = "다른 수임자를 찾지 못했어요."
                        if result.state.progress.prepared:
                            text += f"\n보존한 준비 단계: {_prepared_steps(result.state.progress)}"
                    await self._write(result.state, text=text)

    async def _settle(self, state, question, key, effect, receipt, prepared, *, forbidden, waiting=False,
                      unread=False):
        operation = state.operation
        if prepared is not None:
            ready_state, ready = prepared
            if ready_state.pending_referrals:
                await self._write(ready_state, question=question, job=effect.value)
            elif ready is not None and not await self._ask_to_start(ready_state, ready):
                await self._write(ready_state, question=question)
        elif receipt.status is Status.DONE and effect in (decisions.Effect.RUN_DELEGATED_STEP, decisions.Effect.RUN_ORIGINAL):
            if state.plan.workshop is not None and not receipt.proves_use(key, state.request, state.prepared_workshop_item):
                await self._hold(state, question, effect)
                return
            result = decisions.execution_finished(state, operation, receipt.executor)
            if result.effect is decisions.Effect.REPORT_RESULT:
                label = "위임한 단계" if effect is decisions.Effect.RUN_DELEGATED_STEP else "원래 업무"
                await self._write(result.state, text=f"{label}가 완료됐어요.\n{receipt.detail[:1000]}")
            else:
                await self._hold(state, question, effect)
        elif receipt.status is Status.NO_EFFECT:
            result = decisions.record_failure(state, operation, decisions.Failure.NO_EFFECT)
            if unread:
                # The approved guidebook was never read: say so once in the original thread and end the request.
                ended = decisions.offer_alternative(result.state, decisions.Selection(decisions.CandidateStatus.NO_CANDIDATE))
                await self._write(ended.state, text="승인한 가이드북을 읽지 못해 원래 업무를 시작하지 못했어요. 필요하면 다시 요청해 주세요.")
            elif forbidden:
                blocked = decisions.offer_alternative(result.state, decisions.Selection(decisions.CandidateStatus.FORBIDDEN))
                await self._report_forbidden(blocked.state)
            else:
                await self._write(result.state, text="작업을 실행하지 않았어요. 수임자나 준비 상태를 다시 확인해 주세요.")
        else:
            await self._hold(state, question, effect, waiting=waiting)

    async def _report_forbidden(self, state):
        text = ("현재 정책에서 대리 수행을 허용하지 않아요." if state.plan.delegate is not None
                else "현재 정책에서 이 의뢰나 실행을 허용하지 않아요.")
        await self._write(state, text=text)

    async def _hold(self, state, question, effect, *, waiting=False):
        result = decisions.record_failure(state, state.operation, decisions.Failure.OUTCOME_UNKNOWN)
        if result.effect is not None:
            text = ("승인한 가이드북을 직원이 읽는 중이에요. 읽기가 끝나면 알려 드릴게요." if waiting
                    else "기존 실행 결과를 확인 중이에요. 새 작업은 보류했어요.")
            await self._write(result.state, question=question, job=effect.value, text=text)

    async def _ask_to_start(self, state, ready):
        selection, check = ready
        if not selection.allows(state.plan) or check is None:
            return False
        ready = decisions.verify_preparation(state, check)
        if ready.effect is not decisions.Effect.ASK_START_APPROVAL:
            return False
        completed = ready.state.completed & ready.state.destinations
        lines = []
        if decisions.Destination.WORKSHOP in completed:
            lines.append("공방에서 준비한 항목이 대상 직원에게 지급됐어요.")
        if decisions.Destination.MANAGEMENT in completed:
            lines.append("관리실의 정책 변경이 이 방에 반영됐어요.")
        executor = ready.state.prepared_executor
        if lines:
            lines.append("원래 업무를 시작할까요?")
        elif executor is not None:
            lines.extend([
                f"승인된 수임자 · {executor.id}",
                f"위임한 단계 · {ready.state.plan.step_id}",
                "맡긴 단계만 실행할까요?",
            ])
        else:
            lines.append("원래 업무의 준비를 확인했어요. 실행할까요?")
        await self._write(ready.state, text="\n".join(lines), buttons=True)
        return True
