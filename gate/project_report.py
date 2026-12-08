"""Hermes tools bound to the active project worker turn."""
import asyncio
import json
from functools import partial
from threading import local

from .project_assist import ASSIST_TOOL, UNAVAILABLE, helper_turn
from .project_turn import REPORT_TOOL, current_project_turn, strip_project_tool

# Hermes restores the authorized worker's context before dispatching the handler.
# The synchronous guard and handler share the worker, even across that context change.
_authorization = local()


def guard_report_tool(*, tool_name, args, next_call, session_id, turn_id, **_):
    if tool_name not in (REPORT_TOOL, ASSIST_TOOL):
        return next_call(args)
    turn = current_project_turn()
    if (turn is None or turn.model_turn != (session_id, turn_id)
            or not (turn.consult if tool_name == ASSIST_TOOL else turn.offered)):
        return json.dumps({"error": UNAVAILABLE if tool_name == ASSIST_TOOL else "project_direct_unavailable"})
    previous = getattr(_authorization, "turn", None)
    _authorization.turn = (turn, tool_name)
    try:
        return next_call(args)
    finally:
        _authorization.turn = previous


def submit_report_tool(args, *, tool_name=REPORT_TOOL, **_):
    unavailable = UNAVAILABLE if tool_name == ASSIST_TOOL else "project_direct_unavailable"
    turn = current_project_turn()
    authorized = getattr(_authorization, "turn", None)
    if turn is None or not authorized or authorized[0] is not turn or authorized[1] != tool_name:
        return json.dumps({"error": unavailable})
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is turn.loop or not turn.loop.is_running():
        return json.dumps({"error": unavailable})

    # The gateway owns the journal and resolves policy in its context, outside the staff profile.
    callback = turn.consult if tool_name == ASSIST_TOOL else turn.submit
    if callback is None:
        return json.dumps({"error": unavailable})
    report = callback(turn, args)
    try:
        result = turn.gateway_context.copy().run(asyncio.run_coroutine_threadsafe, report, turn.loop)
    except RuntimeError:
        report.close()
        return json.dumps({"error": unavailable})
    try:
        return json.dumps(result.result(timeout=75 if tool_name == ASSIST_TOOL else 15), ensure_ascii=False)
    except TimeoutError:
        result.cancel()
        return json.dumps({"error": "project_assist_unconfirmed" if tool_name == ASSIST_TOOL else "project_report_unconfirmed"})


def add_assist_choice(*, request, platform, session_id, turn_id, api_mode, **_):
    helper = helper_turn.get() if platform == "hejo" else None
    if helper and helper.on_delivery:
        from gateway.session_context import get_session_env
        if (get_session_env("HERMES_SESSION_PROFILE") == helper.employee
                and get_session_env("HERMES_SESSION_CHAT_ID") == helper.employee
                and get_session_env("HERMES_SESSION_THREAD_ID") == helper.event_id
                and get_session_env("HERMES_SESSION_MESSAGE_ID") == helper.event_id):
            helper.on_delivery()
            helper.on_delivery = None
    turn = current_project_turn() if platform == "hejo" else None
    if not turn or not turn.consult or turn.model_turn not in (None, (session_id, turn_id)):
        return strip_project_tool(request, ASSIST_TOOL)
    return None


def register_report_tool(ctx):
    ctx.register_tool(name=REPORT_TOOL, toolset=REPORT_TOOL, schema={
        "name": REPORT_TOOL,
        "description": "Post the result of the current Hejo direct request to one of its offered project destinations.",
        "parameters": {
            "type": "object",
            "properties": {
                "room_id": {"type": "string", "description": "An offered project room UUID."},
                "thread_id": {"type": ["string", "null"],
                              "description": "An offered thread UUID, or null to start a thread in the room."},
                "text": {"type": "string", "description": "The report text."},
            },
            "required": ["room_id", "thread_id", "text"],
            "additionalProperties": False,
        },
    }, handler=submit_report_tool)
    ctx.register_tool(name=ASSIST_TOOL, toolset=ASSIST_TOOL, schema={
        "name": ASSIST_TOOL,
        "description": "Ask one eligible peer for a text result on the current assigned project.",
        "parameters": {
            "type": "object",
            "properties": {"employee": {"type": "string"}, "instruction": {"type": "string"}},
            "required": ["employee", "instruction"], "additionalProperties": False,
        },
    }, handler=partial(submit_report_tool, tool_name=ASSIST_TOOL))
    ctx.register_middleware("llm_request", add_assist_choice)
    ctx.register_middleware("tool_execution", guard_report_tool)
