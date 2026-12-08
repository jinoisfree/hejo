"""One peer consultation inside an authenticated project assignment."""
import asyncio
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
import uuid

from gateway.platforms.event import MessageEvent, ProcessingOutcome

from .hub import ProjectLayoutUnavailable
from .journal import HejoJournalError
from .project_assignment import assignment_target
from . import roster
from .server import LIMITS

ASSIST_TOOL = "hejo_project_assist"
ASSIST_EVENT = "hejo_project_assist_event"
UNAVAILABLE = "project_assist_unavailable"
helper_turn = ContextVar("hejo_helper_turn", default=None)


@dataclass
class HelperReply:
    event_id: str
    employee: str
    result: asyncio.Future | None
    text: str = ""
    on_delivery: object = None
    returned: bool = False


def start_helper(adapter, event):
    helper_turn.set(None)
    key = event.metadata.get(ASSIST_EVENT)
    if not key:
        return False
    reply = adapter.helper_replies.get(key)
    source = event.source
    # A late child still has a private reply destination after its caller stops waiting.
    helper_turn.set(HelperReply(key, event.source.profile, None))
    if (reply and not event.internal and source.user_id == "owner"
            and key == event.message_id == source.message_id == source.thread_id
            and reply.employee == source.profile == source.chat_id):
        helper_turn.set(reply)
    return True


def finish_helper(event, outcome):
    reply = helper_turn.get()
    if reply and reply.event_id == event.message_id:
        if reply.result is not None and not reply.result.done():
            reply.result.set_result(reply.text if outcome == ProcessingOutcome.SUCCESS else "")
        helper_turn.set(None)


def eligible_peers(primary, owner):
    return set(roster.project_direct_profiles(p["id"] for p in primary.employees())) - {owner, "default"}


async def consult(primary, turn, args, *, source):
    if not turn.matches(source) or not turn.assignment_id or turn.reported:
        return {"error": UNAVAILABLE}
    if not isinstance(args, dict) or set(args) != {"employee", "instruction"}:
        return {"error": "invalid_project_assist"}
    employee, instruction = args["employee"], args["instruction"]
    if (not isinstance(employee, str) or employee not in turn.peers or not isinstance(instruction, str)
            or not instruction.strip()):
        return {"error": "invalid_project_assist"}
    try:
        if len(instruction.encode("utf-8")) > LIMITS["text_bytes"]:
            return {"error": "too_large"}
    except UnicodeEncodeError:
        return {"error": "invalid_project_assist"}
    try:
        journal, hub, request, _, _ = await primary._project_destination_layout(turn.request_id, source, turn.assignment_id)
        async with primary._publish_lock:
            if (not turn.active or turn.reported or hub is not primary.hub
                    or primary._project_report_employee(journal, request, turn.assignment_id) != turn.employee):
                return {"error": UNAVAILABLE}
            prior = next((r for r in journal.records if r.get("_meta", {}).get("project_assist_for") == turn.request_id), None)
            permitted = employee in eligible_peers(primary, turn.employee)
            if prior:
                meta = prior["_meta"]
                if meta["helper"] != employee or meta["instruction"] != instruction:
                    return {"error": "project_assist_conflict"}
                event_id = prior["msg_id"]
                if not permitted or meta["unavailable"]:
                    return {"error": UNAVAILABLE, "assist_id": event_id}
                reply = turn.helper_reply
                target = None
            else:
                event_id = str(uuid.uuid4())
                target = assignment_target(primary, employee) if permitted else None
                child = target.build_source(chat_id=employee, chat_type="dm", user_id="owner",
                                            thread_id=event_id, message_id=event_id) if target else None
                if child and child.profile != employee:
                    target = None
                await primary._record_locked({
                    "type": "message", "msg_id": event_id, "employee": turn.employee, "thread": turn.thread,
                    "role": "employee", "text": (f"{employee} 직원에게 협조를 요청했어요." if target else
                                                f"{employee} 직원에게 협조를 요청할 수 없어요."),
                    "files": [], "buttons": [], "reply_state": None, "ts": datetime.now(timezone.utc).isoformat(),
                }, {"project_assist_for": turn.request_id, "project_assignment_id": turn.assignment_id,
                    "project_member_scope": request["_meta"]["project_member_scope"], "helper": employee,
                    "instruction": instruction, "unavailable": target is None})
                if not target:
                    return {"error": UNAVAILABLE, "assist_id": event_id}
                reply = HelperReply(event_id, employee, asyncio.get_running_loop().create_future())
                loop = asyncio.get_running_loop()
                reply.on_delivery = lambda: loop.call_soon_threadsafe(
                    primary.server.project_delivery, turn.request_id, turn.assignment_id, "assisting", event_id)
                turn.helper_reply = reply
                target.helper_replies[event_id] = reply
        unconfirmed = {"assist_id": event_id, "status": "unconfirmed"}
        if target:
            try:
                if assignment_target(primary, employee) is not target or employee not in eligible_peers(primary, turn.employee):
                    return {"error": UNAVAILABLE, "assist_id": event_id}
                event = MessageEvent(text=instruction, source=child, user_id="owner", message_id=event_id,
                                     allow_gateway_control=False, metadata={ASSIST_EVENT: event_id})
                try:
                    await target.handle_message(event)
                except Exception:
                    # The reservation was committed before handing off to Hermes.
                    return unconfirmed
                try:
                    await asyncio.wait_for(asyncio.shield(reply.result), 60)
                except TimeoutError:
                    return unconfirmed
            finally:
                target.helper_replies.pop(event_id, None)
        if reply and reply.event_id == event_id and reply.result.done() and reply.result.result():
            # Authorization can change while the peer is running.
            current_journal, current_hub, current_request, _, _ = await primary._project_destination_layout(
                turn.request_id, source, turn.assignment_id)
            if (not turn.active or turn.reported or current_journal is not journal or current_hub is not primary.hub
                    or primary._project_report_employee(journal, current_request, turn.assignment_id) != turn.employee
                    or employee not in eligible_peers(primary, turn.employee)):
                return {"error": UNAVAILABLE, "assist_id": event_id}
            if not reply.returned:
                reply.returned = True
                primary.server.project_delivery(turn.request_id, turn.assignment_id, "assisted", event_id)
            return {"assist_id": event_id, "result": reply.result.result()}
        return unconfirmed
    except ProjectLayoutUnavailable:
        return {"error": "project_layout_unavailable"}
    except ValueError:
        return {"error": UNAVAILABLE}
    except HejoJournalError:
        return {"error": "journal_write_failed"}
