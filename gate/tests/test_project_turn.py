"""The live provider copy receives only the choices for the bound Hejo turn."""
import json
from uuid import UUID

import pytest

from gate.project_report import guard_report_tool
from gate.project_turn import (
    CHOICE_BUDGET, CHOICE_HEADER, REPORT_TOOL, ProjectTurn, add_project_choices, project_turn,
    thread_title, turn_choices,
)


@pytest.mark.parametrize(("mode", "key", "content", "expected"), [
    ("chat_completions", "messages", "question", "question\nchoices"),
    ("anthropic_messages", "messages", [{"type": "text", "text": "question"}],
     [{"type": "text", "text": "question"}, {"type": "text", "text": "\nchoices"}]),
    ("codex_responses", "input", [{"type": "input_text", "text": "question"}],
     [{"type": "input_text", "text": "question"}, {"type": "input_text", "text": "\nchoices"}]),
    ("bedrock_converse", "messages", [{"text": "question"}],
     [{"text": "question"}, {"text": "\nchoices"}]),
])
def test_choices_are_applied_to_only_the_current_provider_copy(mode, key, content, expected):
    from gateway.session_context import clear_session_vars, set_session_vars

    token = project_turn.set(ProjectTurn("source", "beta", "thread", "\nchoices"))
    context = set_session_vars(platform="hejo", profile="beta", chat_id="beta",
                               thread_id="thread", message_id="source")
    try:
        message = {"role": "user", "content": content}
        request = {key: [message]}
        call = dict(request=request, platform="hejo", session_id="session", turn_id="turn", api_mode=mode)
        result = add_project_choices(**call)
        assert result == {"request": {key: [{"role": "user", "content": expected}]}}
        assert request == {key: [{"role": "user", "content": content}]}
        assert add_project_choices(**call) == result  # Retry of this turn's provider request.
        assert add_project_choices(**{**call, "turn_id": "other-turn"}) is None
        assert add_project_choices(**{**call, "platform": "cli"}) is None

        different = set_session_vars(platform="hejo", profile="beta", chat_id="beta",
                                     thread_id="thread", message_id="another-source")
        try:
            assert add_project_choices(**call) is None
        finally:
            clear_session_vars(different)
    finally:
        clear_session_vars(context)
        project_turn.reset(token)


def test_thread_title_matches_screen_length_and_uses_attachment_fallback():
    assert thread_title("첫 줄\n둘째 줄", []) == "첫 줄 둘째 줄"
    assert thread_title("가" * 50, []) == "가" * 48
    assert thread_title("", [{"name": "fixture.txt"}]) == "fixture.txt"
    assert thread_title("", []) == "대화"


def test_choices_keep_normalized_exact_title_before_recent_activity_under_byte_budget():
    room_id = str(UUID(int=1001))
    threads = [
        {"id": str(UUID(int=index)), "title": f'새 소식 "\\{index}" ' + "가" * 36, "seq": index}
        for index in range(1, 1001)
    ]
    threads[0]["title"] = "Roadmap"
    threads[-1]["seq"] = threads[-2]["seq"]  # Stable ID order at the same activity.
    rooms = [{"id": room_id, "title": "계획", "seq": 1000, "threads": threads}]

    choices, offered = turn_choices("ready", rooms, "  ＲＯＡＤＭＡＰ   결과  ")
    payload = json.loads(choices.removeprefix(CHOICE_HEADER))
    assert len(choices.encode("utf-8")) <= CHOICE_BUDGET
    assert payload["total_rooms"] == 1 and payload["total_threads"] == 1000 and payload["omitted"]
    displayed = payload["rooms"][0]["threads"]
    assert [entry["id"] for entry in displayed[:3]] == [threads[index]["id"] for index in (0, 998, 999)]
    originals = {entry["id"]: entry["title"] for entry in threads}
    assert all(entry["title"] == originals[entry["id"]] for entry in displayed)
    assert offered == {room_id: {entry["id"] for entry in displayed}}
    assert turn_choices("ready", [{**rooms[0], "threads": list(reversed(threads))}],
                        "roadmap 결과") == (choices, offered)


def test_room_title_match_outranks_newer_partial_word_match():
    rooms = [
        {"id": "hundred", "title": "plan", "seq": 100, "threads": []},
        {"id": "first", "title": "planet", "seq": 1, "threads": []},
    ]
    choices, _ = turn_choices("ready", rooms, "ＰＬＡＮＥＴ")
    assert [room["id"] for room in json.loads(choices.removeprefix(CHOICE_HEADER))["rooms"]] == ["first", "hundred"]


def test_report_tool_only_executes_for_bound_model_turn():
    from gateway.session_context import clear_session_vars, set_session_vars

    request = {"messages": [{"role": "user", "content": "question"}],
               "tools": [{"type": "function", "function": {"name": REPORT_TOOL}}], "tool_choice": "auto"}
    call = dict(request=request, platform="hejo", session_id="session", turn_id="turn",
                api_mode="chat_completions")
    tool = dict(tool_name=REPORT_TOOL, args={"fixture": True}, session_id="session",
                turn_id="turn", next_call=lambda args: args)
    denied = {"error": "project_direct_unavailable"}
    assert add_project_choices(**call) == {"request": {"messages": request["messages"]}}
    assert json.loads(guard_report_tool(**tool)) == denied
    turn = ProjectTurn("request", "beta", "thread", "\nchoices", offered={"room": set()})
    token = project_turn.set(turn)
    context = set_session_vars(platform="hejo", profile="beta", chat_id="beta",
                               thread_id="thread", message_id="request")
    try:
        assert json.loads(guard_report_tool(**tool)) == denied  # No inference for this turn yet.
        assert add_project_choices(**call)["request"]["tools"] == request["tools"]
        assert guard_report_tool(**tool) == tool["args"]
        assert json.loads(guard_report_tool(**{**tool, "turn_id": "other"})) == denied
        turn.active = False
        assert json.loads(guard_report_tool(**tool)) == denied
    finally:
        clear_session_vars(context)
        project_turn.reset(token)


def test_peer_tool_is_bound_to_the_assigned_event_and_provider_turn():
    from gateway.session_context import clear_session_vars, set_session_vars
    from gate.project_assist import ASSIST_TOOL, UNAVAILABLE
    from gate.project_report import add_assist_choice

    tool_request = {"messages": [], "tools": [{"type": "function", "function": {"name": ASSIST_TOOL}}]}
    provider = dict(request=tool_request, platform="hejo", session_id="session", turn_id="turn",
                    api_mode="chat_completions")
    call = dict(tool_name=ASSIST_TOOL, session_id="session", turn_id="turn", args={"employee": "alpha"},
                next_call=lambda args: args)
    turn = ProjectTurn("original", "beta", "assignment", "", assignment_id="assignment")
    token = project_turn.set(turn)
    session = set_session_vars(platform="hejo", profile="beta", chat_id="beta",
                               thread_id="assignment", message_id="assignment")
    try:
        assert add_assist_choice(**provider) == {"request": {"messages": []}}
        assert json.loads(guard_report_tool(**call)) == {"error": UNAVAILABLE}
        turn.consult = lambda *_: None
        turn.model_turn = ("session", "turn")
        assert add_assist_choice(**provider) is None
        assert guard_report_tool(**call) == call["args"]
        assert json.loads(guard_report_tool(**{**call, "turn_id": "other"})) == {"error": UNAVAILABLE}
        peer = set_session_vars(platform="hejo", profile="alpha", chat_id="alpha",
                                thread_id="consultation", message_id="consultation")
        try:
            assert json.loads(guard_report_tool(**call)) == {"error": UNAVAILABLE}
            assert add_assist_choice(**provider) == {"request": {"messages": []}}
        finally:
            clear_session_vars(peer)
    finally:
        clear_session_vars(session)
        project_turn.reset(token)
