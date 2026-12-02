"""AT-CP-01–09: journal folding and owner proof after button delivery."""

import uuid

import pytest

from gate.adapter import _project_delivery
from gate.journal import Journal


@pytest.fixture
def journal(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    value = Journal(tmp_path)
    value.open()
    try:
        yield value
    finally:
        value.close()


def owner_row(msg_id="fixture-reply", **fields):
    return {
        "v": 1, "type": "message", "msg_id": msg_id, "employee": "alpha",
        "thread": "fixture-thread", "role": "owner", "text": "승인", "files": [],
        "buttons": [], "reply_state": None, "ts": "2026-01-01T00:00:00Z", **fields,
    }


async def record_delivery(journal):
    reply = owner_row()
    state = {"v": 1, "type": "state", "msg_id": reply["msg_id"]}
    await journal.append(reply, {"recipients": ["alpha"], "undo": {"button_id": "x"}})
    await journal.append(state, {"delivered": "t"})
    return reply, state


@pytest.mark.asyncio
async def test_at_cp_01_delivery_retains_owner_metadata(journal):
    reply, _ = await record_delivery(journal)
    assert journal.message(reply["msg_id"])["_meta"] == {
        "recipients": ["alpha"], "undo": {"button_id": "x"}, "delivered": "t",
    }


@pytest.mark.asyncio
async def test_at_cp_02_room_request_value_is_replaced(journal):
    reply = owner_row()
    await journal.append(reply, {"room_request_v1": {"state": 1}, "recipients": ["alpha"]})
    await journal.append({"v": 1, "type": "state", "msg_id": reply["msg_id"]},
                         {"room_request_v1": {"state": 2}})
    metadata = journal.message(reply["msg_id"])["_meta"]
    assert metadata["room_request_v1"] == {"state": 2}
    assert metadata["recipients"] == ["alpha"]


@pytest.mark.asyncio
async def test_at_cp_03_resolver_map_is_replaced(journal):
    reply = owner_row(role="employee")
    await journal.append(reply, {"buttons": {"b1": {"label": "First"}, "b2": {"label": "Second"}}})
    await journal.append({"v": 1, "type": "edit", "msg_id": reply["msg_id"],
                          "buttons": [{"id": "b3", "label": "New", "style": "default"}]},
                         {"buttons": {"b3": {"label": "New"}}})
    assert set(journal.message(reply["msg_id"])["_meta"]["buttons"]) == {"b3"}


@pytest.mark.asyncio
async def test_at_cp_04_empty_visible_buttons_retire_resolvers(journal):
    reply = owner_row(role="employee")
    await journal.append(reply, {"buttons": {"b1": {"label": "First"}}, "files": []})
    await journal.append({"v": 1, "type": "edit", "msg_id": reply["msg_id"], "buttons": []})
    metadata = journal.message(reply["msg_id"])["_meta"]
    assert "buttons" not in metadata
    assert "files" in metadata


@pytest.mark.asyncio
@pytest.mark.parametrize("scope", ["message", "thread", "room"])
async def test_at_cp_05_deleted_message_is_hidden(journal, scope):
    reply = owner_row(room="fixture-room")
    await journal.append(reply)
    deletion = {"v": 1, "type": "delete", "msg_id": reply["msg_id"]}
    if scope == "thread":
        deletion.update(scope="thread", room=reply["room"], thread=reply["thread"])
    elif scope == "room":
        deletion = {"v": 1, "type": "room_delete", "room": reply["room"]}
    await journal.append(deletion)
    assert journal.message(reply["msg_id"]) is None


@pytest.mark.asyncio
async def test_at_cp_06_public_frames_and_disk_rows_are_stable(journal):
    reply, state = await record_delivery(journal)
    expected = [dict(reply, seq=1), dict(state, seq=2)]
    path, = journal.path.glob("????-??.jsonl")
    before = path.read_bytes()
    assert journal.message(reply["msg_id"]) is not None
    assert journal.page(0) == expected
    assert [journal.replay(row) for row in journal.records] == expected
    assert [journal.public(row) for row in journal.records] == expected
    assert path.read_bytes() == before
    assert len(before.splitlines()) == 2


async def click_approval(gate, client, monkeypatch, *, in_room):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    ws, _ = await client.pair(features=["rooms"])
    chat = "alpha"
    room = None
    if in_room:
        await ws.send_json({"v": 1, "type": "room_save", "title": "시험 방",
                            "members": ["alpha", "beta"], "lead": "alpha"})
        room = (await client.until(ws, "room"))[-1]["room"]["id"]
        chat = f"room:{room}"
    thread = str(uuid.uuid4())
    prompt = await gate.send(chat, "항목을 승인할까요?", metadata={
        "hermes_profile": "alpha", "thread_id": thread, "hejo_reply_state": "asked",
        "hejo_buttons": [{"label": "승인", "style": "default"}],
    })
    question = (await client.until(ws, "message"))[-1]
    assert question["msg_id"] == prompt.message_id
    await ws.send_json({"v": 1, "type": "click", "id": str(uuid.uuid4()),
                        "msg_id": prompt.message_id, "button_id": question["buttons"][0]["id"]})
    ack = (await client.until(ws, "click_ack"))[-1]
    answer_id = ack["answer_id"]
    rows = [row for row in gate.journal.records if row.get("msg_id") == answer_id]
    assert [row["type"] for row in rows] == ["message", "state"]
    assert rows[1]["_meta"]["delivered"]
    assert _project_delivery.get() is None
    return ws, room, chat, thread, prompt.message_id, answer_id


@pytest.mark.asyncio
async def test_at_cp_07_room_button_reply_proves_owner(gate, client, runner, monkeypatch):
    _, _, chat, thread, prompt_id, answer_id = await click_approval(
        gate, client, monkeypatch, in_room=True,
    )
    proof = await gate.owner_message("alpha", chat, thread, answer_id)
    assert isinstance(proof, dict)
    assert (proof["msg_id"], proof["text"], proof["answer_to"]) == (answer_id, "승인", prompt_id)
    assert gate.journal.message(answer_id)["_meta"]["recipients"] == ["alpha"]


@pytest.mark.asyncio
async def test_at_cp_08_room_proof_rejects_wrong_scope(gate, client, runner, monkeypatch):
    ws, room, chat, thread, prompt_id, answer_id = await click_approval(
        gate, client, monkeypatch, in_room=True,
    )
    assert await gate.owner_message("beta", chat, thread, answer_id) is None
    assert await gate.owner_message("alpha", chat, str(uuid.uuid4()), answer_id) is None
    assert await gate.owner_message("alpha", f"room:{uuid.uuid4()}", thread, answer_id) is None
    assert await gate.owner_message("alpha", chat, thread, prompt_id) is None
    await ws.send_json({"v": 1, "type": "room_delete", "id": room})
    await client.until(ws, "room_deleted")
    assert await gate.owner_message("alpha", chat, thread, answer_id) is None


@pytest.mark.asyncio
async def test_at_cp_08b_carried_proof_requires_member_and_matching_message(
    airport, gate, client, runner, monkeypatch,
):
    from hermes_cli.profiles import create_profile

    create_profile("gamma", no_alias=True, no_skills=True)
    _, room, chat, thread, _, answer_id = await click_approval(gate, client, monkeypatch, in_room=True)
    other_id = str(uuid.uuid4())
    await gate.journal.append(owner_row(other_id, room=room, thread=thread), {"recipients": ["alpha"]})

    delivery = {"target": "beta", "chat": chat, "thread": thread, "message": answer_id}
    token = _project_delivery.set(delivery)
    try:
        assert isinstance(await gate.owner_message("beta", chat, thread, answer_id), dict)
        assert await gate.owner_message("beta", chat, thread, other_id) is None
    finally:
        _project_delivery.reset(token)

    token = _project_delivery.set(dict(delivery, target="gamma"))
    try:
        assert await gate.owner_message("gamma", chat, thread, answer_id) is None
    finally:
        _project_delivery.reset(token)


@pytest.mark.asyncio
async def test_at_cp_09_direct_button_reply_proves_owner(gate, client, runner, monkeypatch):
    _, _, chat, thread, _, answer_id = await click_approval(gate, client, monkeypatch, in_room=False)
    assert isinstance(await gate.owner_message("alpha", chat, thread, answer_id), dict)
