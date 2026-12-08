"""Bind one authenticated chief turn to a journaled project assignment."""
import asyncio
from contextvars import ContextVar, copy_context
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import logging
from threading import local
from weakref import WeakValueDictionary
import uuid

from gateway.platforms.event import MessageEvent

from . import roster
from .hub import valid_member_scope
from .journal import HejoJournalError
from .project_turn import add_to_user_input, matches_project_session, strip_project_tool
from .server import LIMITS

CHIEF_FEATURE = "project_chief_request"
CHIEF_EVENT = "hejo_project_chief_request"
ASSIGNMENT_EVENT = "hejo_project_assignment"
ASSIGN_TOOL = "hejo_project_assign"
UNAVAILABLE = "project_assignment_unavailable"
UNCONFIRMED = "project_assignment_unconfirmed"

_turn = ContextVar("hejo_assignment_turn", default=None)
_authorization = local()
_intakes = WeakValueDictionary()
log = logging.getLogger(__name__)


def intake_connected(profile, adapter):
    _intakes[profile] = adapter


def intake_disconnected(profile, adapter):
    if _intakes.get(profile) is adapter:
        _intakes.pop(profile, None)


def assignment_target(primary, employee):
    target = _intakes.get(employee)
    if (target is not None and target.is_connected and primary.gateway_runner is not None
            and primary.gateway_runner is target.gateway_runner):
        return target
    return None


@dataclass
class AssignmentTurn:
    adapter: object
    journal: object
    hub: object
    request_id: str
    thread: str
    member_scope: str
    offered: frozenset
    loop: object
    gateway_context: object
    employee: str = "default"
    model_turn: tuple | None = None
    active: bool = True

    @property
    def event_id(self):
        return self.request_id

    def original(self):
        if (not self.active or not self.adapter.is_connected or self.journal is not self.adapter.journal
                or self.hub is not self.adapter.hub):
            return None
        row = self.journal.message(self.request_id)
        if row and row.get("_meta", {}).get("project_member_scope") == self.member_scope:
            return row
        return None


def _eligible(adapter):
    return roster.project_direct_profiles(person["id"] for person in adapter.employees())


def start_assignment_turn(adapter, event):
    _turn.set(None)
    request_id = event.metadata.get(CHIEF_EVENT)
    if (not adapter.project_assignment_enabled or adapter.forwarder or event.internal
            or not request_id or request_id != event.message_id):
        return
    source = event.source
    row = adapter.journal.message(request_id)
    meta = row.get("_meta", {}) if row else {}
    scope = meta.get("project_member_scope")
    if (not row or row["role"] != "owner" or row["employee"] != "default" or "room" in row
            or meta.get(CHIEF_FEATURE) is not True or not valid_member_scope(scope)
            or source.user_id != "owner" or source.profile != "default" or source.chat_id != "default"
            or source.thread_id != row["thread"]):
        return
    _turn.set(AssignmentTurn(adapter, adapter.journal, adapter.hub, request_id, source.thread_id,
                             scope, frozenset(_eligible(adapter)), asyncio.get_running_loop(), copy_context()))


def finish_assignment_turn(event):
    turn = _turn.get()
    if turn and turn.request_id == event.message_id:
        turn.active = False
        _turn.set(None)


def _current_turn():
    turn = _turn.get()
    return turn if matches_project_session(turn) else None


def add_assignment_choice(*, request, platform, session_id, turn_id, api_mode, **_):
    turn = _current_turn() if platform == "hejo" else None
    identity = (session_id, turn_id)
    if turn is None or not turn.offered or turn.model_turn not in (None, identity):
        return strip_project_tool(request, ASSIGN_TOOL)
    text = ("\n\n[HEJO 프로젝트 배정]\n"
            "이 요청은 허용 직원 한 명에게 hejo_project_assign으로 배정하세요. "
            "직원 ID와 전달할 지시 본문을 지정하세요. 도구가 직접 보이지 않으면 Hermes의 "
            "tool_describe와 tool_call을 사용하세요. 배정 기록은 실행 완료를 뜻하지 않습니다.\n"
            + json.dumps(sorted(turn.offered), ensure_ascii=False))
    result = add_to_user_input(request, api_mode, text)
    if result is not None:
        turn.model_turn = identity
    return result


def guard_assignment_tool(*, tool_name, args, next_call, session_id, turn_id, **_):
    if tool_name != ASSIGN_TOOL:
        return next_call(args)
    turn = _current_turn()
    if turn is None or turn.model_turn != (session_id, turn_id) or not turn.offered:
        return json.dumps({"error": UNAVAILABLE})
    previous = getattr(_authorization, "turn", None)
    _authorization.turn = turn
    try:
        return next_call(args)
    finally:
        _authorization.turn = previous


def _reservation(message, employee, replayed):
    return {"status": "reserved", "execution": "unconfirmed", "assignment_id": message["msg_id"],
            "employee": employee, "replayed": replayed}


def _decision_message(turn, message_id, text):
    return {
        "type": "message", "msg_id": message_id, "employee": "default", "thread": turn.thread,
        "role": "employee", "text": text, "files": [], "buttons": [], "reply_state": None,
        "ts": datetime.now(timezone.utc).isoformat(),
    }


async def assign(turn, args):
    if not isinstance(args, dict) or set(args) != {"employee", "instruction"}:
        return {"error": "invalid_project_assignment"}
    employee, instruction = args["employee"], args["instruction"]
    if (not isinstance(employee, str) or employee not in turn.offered
            or not isinstance(instruction, str) or not instruction.strip()):
        return {"error": "invalid_project_assignment"}
    try:
        if len(instruction.encode("utf-8")) > LIMITS["text_bytes"]:
            return {"error": "too_large"}
    except UnicodeEncodeError:
        return {"error": "invalid_project_assignment"}

    primary = turn.adapter
    try:
        async with primary._publish_lock:
            if not turn.original():
                return {"error": UNAVAILABLE}
            for prior in turn.journal.records:
                meta = prior.get("_meta", {})
                failed = meta.get("project_assignment_failed_for") == turn.request_id
                if not failed and meta.get("project_assignment_for") != turn.request_id:
                    continue
                if meta["project_assignee"] != employee:
                    return {"error": "project_assignment_conflict"}
                if failed:
                    return {"error": "project_assignee_unavailable"}
                return _reservation(prior, employee, replayed=True)
            if employee not in _eligible(primary):
                return {"error": "project_assignee_unavailable"}
            target = assignment_target(primary, employee)
            if target is None:
                await primary._record_locked(
                    _decision_message(turn, str(uuid.uuid4()), f"{employee} 직원이 연결되어 있지 않아 배정하지 못했어요."),
                    {"project_assignment_failed_for": turn.request_id, "project_assignee": employee})
                return {"error": "project_assignee_unavailable"}
            assignment_id = str(uuid.uuid4())
            source = target.build_source(chat_id=employee, chat_type="dm", user_id="owner",
                                         thread_id=assignment_id, message_id=assignment_id)
            if source.profile != employee:
                return {"error": "project_assignee_unavailable"}
            event = MessageEvent(text=instruction, source=source, user_id="owner", message_id=assignment_id,
                                 allow_gateway_control=False,
                                 metadata={CHIEF_EVENT: turn.request_id, ASSIGNMENT_EVENT: assignment_id})
            saved = await primary._record_locked(
                _decision_message(turn, assignment_id, f"{employee} 직원에게 배정을 기록했어요."),
                {"project_assignment_for": turn.request_id, "project_assignee": employee,
                 "project_assignment_instruction": instruction},
                project_assignment=(turn.request_id, employee, turn.member_scope))
    except HejoJournalError:
        return {"error": "journal_write_failed"}
    except ValueError:
        return {"error": UNAVAILABLE}
    if primary.telegram:
        primary.telegram.recorded(saved)
    if turn.original() and assignment_target(primary, employee) is target and employee in _eligible(primary):
        try:
            # The selected adapter enforces its ordinary user authorization. There is no execution receipt.
            await target.handle_message(event)
        except Exception:
            log.warning("project_assignment_intake_unconfirmed")
    return _reservation(saved, employee, replayed=False)


def submit_assignment_tool(args, **_):
    turn = getattr(_authorization, "turn", None)
    if turn is None or turn is not _current_turn():
        return json.dumps({"error": UNAVAILABLE})
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is turn.loop or not turn.loop.is_running():
        return json.dumps({"error": UNAVAILABLE})
    operation = assign(turn, args)
    try:
        result = turn.gateway_context.copy().run(asyncio.run_coroutine_threadsafe, operation, turn.loop)
    except RuntimeError:
        operation.close()
        return json.dumps({"error": UNAVAILABLE})
    try:
        return json.dumps(result.result(timeout=15))
    except TimeoutError:
        result.cancel()
        return json.dumps({"error": UNCONFIRMED})


def register_assignment_tool(ctx):
    registered = ctx.register_tool(name=ASSIGN_TOOL, toolset=ASSIGN_TOOL, schema={
        "name": ASSIGN_TOOL,
        "description": "Reserve one verified employee for the current Hejo chief project request.",
        "parameters": {
            "type": "object",
            "properties": {"employee": {"type": "string", "description": "An offered Hejo employee ID."},
                           "instruction": {"type": "string", "description": "The work to pass to that employee."}},
            "required": ["employee", "instruction"],
            "additionalProperties": False,
        },
    }, handler=submit_assignment_tool)
    if registered is None:
        return False
    ctx.register_middleware("llm_request", add_assignment_choice)
    ctx.register_middleware("tool_execution", guard_assignment_tool)
    return True
