"""Hermes tool for a single room report from the active direct-request turn."""
import asyncio
import json
from threading import local

from .project_turn import REPORT_TOOL, current_project_turn

# Hermes restores the authorized worker's context before dispatching the handler.
# The synchronous guard and handler share the worker, even across that context change.
_authorization = local()


def guard_report_tool(*, tool_name, args, next_call, session_id, turn_id, **_):
    if tool_name != REPORT_TOOL:
        return next_call(args)
    turn = current_project_turn()
    if turn is None or turn.model_turn != (session_id, turn_id) or not turn.offered:
        return json.dumps({"error": "project_direct_unavailable"})
    previous = getattr(_authorization, "turn", None)
    _authorization.turn = turn
    try:
        return next_call(args)
    finally:
        _authorization.turn = previous


def submit_report_tool(args, **_):
    turn = getattr(_authorization, "turn", None)
    if turn is None or turn is not current_project_turn() or turn.submit is None:
        return json.dumps({"error": "project_direct_unavailable"})
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is turn.loop or not turn.loop.is_running():
        return json.dumps({"error": "project_direct_unavailable"})

    # The gateway owns the journal and resolves policy in its context, outside the staff profile.
    report = turn.submit(turn, args)
    try:
        result = turn.gateway_context.copy().run(asyncio.run_coroutine_threadsafe, report, turn.loop)
    except RuntimeError:
        report.close()
        return json.dumps({"error": "project_direct_unavailable"})
    try:
        return json.dumps(result.result(timeout=15), ensure_ascii=False)
    except TimeoutError:
        result.cancel()
        return json.dumps({"error": "project_report_unconfirmed"})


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
    ctx.register_middleware("tool_execution", guard_report_tool)
