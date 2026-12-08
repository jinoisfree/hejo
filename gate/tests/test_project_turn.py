"""The live provider copy receives only the choices for the bound Hejo turn."""
import pytest

from gate.project_turn import ProjectTurn, add_project_choices, project_turn, thread_title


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
