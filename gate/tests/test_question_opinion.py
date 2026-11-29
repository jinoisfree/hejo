"""HEJO-QUESTION-OPINION AC2–4 through the running gate's WebSocket."""

import asyncio
import uuid

import pytest

from gate.tests.support import wait_for_turns


pytestmark = pytest.mark.asyncio

QUESTION = "같은 검토 요청입니다. 의견을 적어 주세요."
OPINION = "첫 항목의 근거를 보완해 주세요.\n두 번째 문장은 그대로 둡니다."


@pytest.fixture(autouse=True)
def allow_owner(airport, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")


async def post_question(gate, thread, *, explicit=True):
    metadata = {"thread_id": thread, "hejo_reply_state": "asked"}
    if explicit:
        metadata["hejo_buttons"] = [{"label": ":pencil: 의견", "style": "default"}]
    result = await gate.send("alpha", QUESTION, metadata=metadata)
    assert result.success
    return result.message_id


def opinion_request(question, button, *, text=OPINION, key=None):
    request = {
        "v": 1,
        "type": "click",
        "id": str(uuid.uuid4()),
        "msg_id": question,
        "button_id": button,
        "text": text,
    }
    if key is not None:
        request["client_msg_id"] = key
    return request


async def answer_to(client, ws, request):
    await ws.send_json(request)
    async with asyncio.timeout(5):
        while True:
            frame = await client.read(ws)
            if frame["type"] in {"click_ack", "error"}:
                return frame


async def open_opinions(client, *, token=None):
    hello = {"features": ["question_opinion"]}
    if token is None:
        ws, welcome = await client.pair(**hello)
    else:
        ws, welcome = await client.open(token=token, **hello)
    supported = welcome.get("question_opinion")
    assert supported is True
    return ws, welcome.get("token", token)


def owner_messages(frames):
    return [row for row in frames if row["type"] == "message" and row["role"] == "owner"]


@pytest.mark.parametrize("explicit", [False, True], ids=["default", "explicit"])
async def test_opinion_keeps_exact_parent_and_employee_context(gate, client, runner, explicit):
    """AC2: one opinion follows A's ID through delivery and a fresh replay."""
    thread = str(uuid.uuid4())
    first = await post_question(gate, thread, explicit=explicit)
    second = await post_question(gate, thread, explicit=explicit)
    ws, welcome = await client.pair(since=0, features=["question_opinion"])
    supported = welcome.get("question_opinion")
    assert supported is True
    initial = await client.until(ws, "sync_done")
    question = next(row for row in initial if row.get("msg_id") == first)
    button = question["buttons"][0]["id"] if explicit else "std:comment"
    third = await post_question(gate, thread, explicit=explicit)
    assert (await client.read(ws))["msg_id"] == third

    ack = await answer_to(client, ws, opinion_request(first, button, key=str(uuid.uuid4())))
    assert ack["type"] == "click_ack", ack
    assert ack["msg_id"] == first
    await wait_for_turns(runner, 1)
    (event,) = runner.events
    raw = event.raw_message["_hermes_button"]
    assert (raw["message_id"], raw["message_text"]) == (first, QUESTION)
    assert event.source.thread_id == thread
    assert first in event.text and second not in event.text and third not in event.text
    assert event.text.index(QUESTION) < event.text.index(OPINION)
    await ws.close()

    gate.journal.close()
    gate.journal.open()
    ws, _ = await client.pair(since=0)
    replay = await client.until(ws, "sync_done")
    (saved,) = owner_messages(replay)
    assert (saved["msg_id"], saved["answer_to"], saved["text"]) == (ack["answer_id"], first, OPINION)
    assert [gate.journal.message(identifier)["reply_state"] for identifier in (second, third)] == ["asked", "asked"]
    await ws.close()


async def test_lost_opinion_ack_reuses_answer_and_rejects_changed_input(gate, client, runner):
    """AC3: a reconnect retry has one durable answer and one employee delivery."""
    thread = str(uuid.uuid4())
    first = await post_question(gate, thread, explicit=False)
    second = await post_question(gate, thread, explicit=False)
    key = str(uuid.uuid4())
    request = opinion_request(first, "std:comment", key=key)
    ws, token = await open_opinions(client)
    assert token
    await ws.send_json(request)
    # The employee received the turn, but the client has consumed no result.
    await wait_for_turns(runner, 1)
    (event,) = runner.events
    await ws.close()

    ws, _ = await open_opinions(client, token=token)
    retry = opinion_request(first, "std:comment", key=key)
    ack = await answer_to(client, ws, retry)
    assert ack["type"] == "click_ack", ack
    assert (ack["msg_id"], ack["answer_id"]) == (first, event.message_id)
    for changed in (
        opinion_request(first, "std:comment", key=key, text="다른 본문"),
        opinion_request(second, "std:comment", key=key),
    ):
        error = await answer_to(client, ws, changed)
        assert (error["type"], error["ref"], error["code"]) == (
            "error", changed["id"], "client_msg_id_conflict",
        )

    fresh_request = opinion_request(first, "std:comment", key=str(uuid.uuid4()))
    rejected = await answer_to(client, ws, fresh_request)
    assert (rejected["type"], rejected["ref"], rejected["code"]) == (
        "error", fresh_request["id"], "button_expired",
    )
    (saved,) = owner_messages(gate.journal.records)
    assert (saved["msg_id"], saved["answer_to"], saved["text"]) == (event.message_id, first, OPINION)
    assert saved["undo_until"] == ack["undo_until"]
    assert len(runner.events) == 1
    await ws.close()


async def test_opinion_key_is_atomic_across_questions(gate, client, runner):
    """AC3: different questions cannot both consume a key on separate sockets."""
    thread = str(uuid.uuid4())
    key = str(uuid.uuid4())
    questions = [await post_question(gate, thread, explicit=False) for _ in range(2)]
    first_socket, _ = await open_opinions(client)
    second_socket, _ = await open_opinions(client)
    sockets = (first_socket, second_socket)
    requests = [opinion_request(question, "std:comment", key=key) for question in questions]
    results = await asyncio.gather(*(answer_to(client, ws, request) for ws, request in zip(sockets, requests)))

    assert sorted(result["type"] for result in results) == ["click_ack", "error"], results
    winner = next(index for index, result in enumerate(results) if result["type"] == "click_ack")
    ack, error = results[winner], results[1 - winner]
    await wait_for_turns(runner, 1)
    assert (error["ref"], error["code"]) == (requests[1 - winner]["id"], "client_msg_id_conflict")
    (saved,) = owner_messages(gate.journal.records)
    assert (saved["msg_id"], saved["answer_to"]) == (ack["answer_id"], questions[winner])
    (event,) = runner.events
    assert event.message_id == saved["msg_id"]
    for ws in sockets:
        await ws.close()


async def test_opinion_rejects_expired_target_and_foreign_button(gate, client, runner, monkeypatch):
    """AC3: closed, removed and unrelated targets cannot record or deliver opinions."""
    thread = str(uuid.uuid4())
    first = await post_question(gate, thread)
    second = await post_question(gate, thread)
    first_button = gate.journal.message(first)["buttons"][0]["id"]
    second_button = gate.journal.message(second)["buttons"][0]["id"]
    await gate.set_reply_state(first, "closed")
    removed = await post_question(gate, thread)
    removed_button = gate.journal.message(removed)["buttons"][0]["id"]
    monkeypatch.setattr(gate, "_owner_profile", "alpha", raising=False)
    assert await gate.delete_message("alpha", removed)

    ws, _ = await open_opinions(client)
    for target, button in ((first, first_button), (second, first_button),
                           (removed, removed_button), (str(uuid.uuid4()), second_button)):
        request = opinion_request(target, button, key=str(uuid.uuid4()))
        error = await answer_to(client, ws, request)
        assert (error["type"], error["ref"], error["code"]) == ("error", request["id"], "button_expired")
    await ws.close()

    ws, welcome = await client.pair()
    advertised_opinion = "question_opinion" in welcome
    assert not advertised_opinion
    unnegotiated = opinion_request(second, second_button, key=str(uuid.uuid4()))
    error = await answer_to(client, ws, unnegotiated)
    assert (error["type"], error["ref"], error["code"]) == ("error", unnegotiated["id"], "invalid_frame")
    assert owner_messages(gate.journal.records) == []
    assert runner.events == []
    await ws.close()


async def test_distinct_questions_keep_distinct_answers_and_can_retract(gate, client, runner):
    """AC2/4: separate questions accept separate answers and undo stays scoped."""
    thread = str(uuid.uuid4())
    first = await post_question(gate, thread, explicit=False)
    second = await post_question(gate, thread, explicit=False)
    ws, _ = await open_opinions(client)
    answers = []
    for question, text in ((first, OPINION), (second, "둘째 질문에 대한 의견")):
        request = opinion_request(question, "std:comment", text=text, key=str(uuid.uuid4()))
        ack = await answer_to(client, ws, request)
        assert ack["type"] == "click_ack", ack
        assert ack["id"] == request["id"]
        answers.append(ack["answer_id"])
    await wait_for_turns(runner, 2)
    rows = owner_messages(gate.journal.records)
    assert [(row["msg_id"], row["answer_to"]) for row in rows] == list(zip(answers, (first, second)))
    await ws.send_json({"v": 1, "type": "retract", "answer_id": answers[0]})
    assert (await client.until(ws, "retract_ack"))[-1]["answer_id"] == answers[0]
    await wait_for_turns(runner, 3)
    assert gate.journal.message(answers[0]) is None
    assert gate.journal.message(answers[1])["answer_to"] == second
    assert runner.events[-1].raw_message["_hermes_retract"]["message_id"] == first
    await ws.close()


async def test_negotiated_opinion_respects_room_and_checklist_boundaries(gate, client, runner):
    """AC3: feature negotiation grants neither room visibility nor checklist execution."""
    rooms, _ = await client.pair(features=["rooms"])
    await rooms.send_json({"v": 1, "type": "room_save", "title": "시험 방", "members": ["alpha", "beta"], "lead": "alpha"})
    room = (await client.until(rooms, "room"))[-1]["room"]["id"]
    message = await gate.send("room:" + room, QUESTION, metadata={"hermes_profile": "alpha", "hejo_reply_state": "asked"})
    assert message.success
    await rooms.close()
    checked = await gate.send("alpha", QUESTION, metadata={
        "hejo_reply_state": "asked", "hejo_checklist": {"items": ["항목"], "selected": [], "can_skip": True},
    })
    assert checked.success
    ws, _ = await open_opinions(client)
    for message_id in (message.message_id, checked.message_id):
        request = opinion_request(message_id, "std:comment", key=str(uuid.uuid4()))
        error = await answer_to(client, ws, request)
        assert (error["type"], error["ref"], error["code"]) == ("error", request["id"], "button_expired")
    assert owner_messages(gate.journal.records) == []
    assert runner.events == []
    await ws.close()


@pytest.mark.parametrize("after_handoff", [False, True], ids=["delivery-failed", "confirmation-lost"])
async def test_unconfirmed_opinion_retries_without_claiming_delivery(gate, client, runner, monkeypatch, after_handoff):
    """AC3: an existing reply remains recoverable until delivery is confirmed."""
    from gate.journal import HejoJournalError

    question = await post_question(gate, str(uuid.uuid4()), explicit=False)
    key = str(uuid.uuid4())
    ws, token = await open_opinions(client)
    append = gate.journal.append

    async def fail_delivery(*args, **kwargs):
        return False

    async def fail_confirmation(frame, internal=None):
        if frame["type"] == "state" and (internal or {}).get("delivered"):
            raise HejoJournalError("test_confirmation_failure")
        return await append(frame, internal)

    with monkeypatch.context() as fault:
        if after_handoff:
            fault.setattr(gate.journal, "append", fail_confirmation)
        else:
            fault.setattr(gate, "_reply_event", fail_delivery)
        request = opinion_request(question, "std:comment", key=key)
        error = await answer_to(client, ws, request)
        assert (error["type"], error["ref"], error["code"]) == (
            "error", request["id"], "journal_write_failed" if after_handoff else "delivery_failed",
        )
    (recorded,) = owner_messages(gate.journal.records)
    answer_id = recorded["msg_id"]
    assert gate.journal.history.resolve(question)["answer"]["delivery"] == "unknown"
    await ws.close()
    gate.journal.close()
    gate.journal.open()

    ws, _ = await open_opinions(client, token=token)
    retry = opinion_request(question, "std:comment", key=key)
    error = await answer_to(client, ws, retry)
    assert (error["type"], error.get("ref"), error.get("code")) == ("error", retry["id"], "delivery_unconfirmed")
    assert [row["msg_id"] for row in owner_messages(gate.journal.records)] == [answer_id]
    assert len(runner.events) == int(after_handoff)
    assert gate.journal.history.resolve(question)["answer"]["delivery"] == "unknown"

    if not after_handoff:
        confirmed = await answer_to(client, ws, {"v": 1, "type": "redeliver", "answer_id": answer_id})
        assert (confirmed["type"], confirmed["answer_id"]) == ("click_ack", answer_id)
        await wait_for_turns(runner, 1)
        assert [event.message_id for event in runner.events] == [answer_id]
        sent = await answer_to(client, ws, opinion_request(question, "std:comment", key=key))
        assert (sent["type"], sent["answer_id"]) == ("click_ack", answer_id)
        assert len(runner.events) == 1
        assert [row["msg_id"] for row in owner_messages(gate.journal.records)] == [answer_id]
    await ws.close()
