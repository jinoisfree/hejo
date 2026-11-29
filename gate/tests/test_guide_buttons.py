"""Versioned and unversioned button projections share the same running gate."""
import uuid

import pytest

from gate.tests.support import airport, client, gate, registered, runner, wait_for_turns
from gate.tests.test_history_transport import context
from aiohttp import ClientSession


@pytest.mark.asyncio
@pytest.mark.parametrize("legacy_state", [None, "asked"])
async def test_explicit_version_suppresses_defaults_and_preserves_legacy_click(gate, client, runner, legacy_state):
    gate.config.extra["allowed_users"] = ["owner"]
    thread = str(uuid.uuid4())
    ws, welcome = await client.pair(since=0, features=["rooms", "history-v1"])
    text = "승인 부탁이라는 문구를 인용한 보고입니다."
    ordinary = await gate.send("alpha", text, metadata={"thread_id": thread, "hejo_button_policy_version": 1})
    assert ordinary.success
    assert (await client.read(ws))["buttons"] == []

    await gate.set_reply_state(ordinary.message_id, "closed")
    assert (await client.read(ws))["buttons"] == []

    legacy_text = "정리한 변경입니다." if legacy_state else text
    legacy = await gate.send("alpha", legacy_text, metadata={"thread_id": thread, "hejo_reply_state": legacy_state})
    assert legacy.success
    assert [b["id"] for b in (await client.read(ws))["buttons"]] == [
        "std:approve", "std:reject", "std:comment", "std:confirm"]

    session = welcome["history"]["session"]
    base = f"http://127.0.0.1:{gate.server.port}/v1/history/"
    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + welcome["token"]}) as http:
        async with http.post(base+"context", json=context(session)) as response:
            assert response.status == 200
            installed = await response.json()
        async with http.post(base+"query", json={
            "session": session, "context": installed["context"], "request": "fixture-buttons",
            "kind": "messages", "scope": "alpha", "target": {"room": "alpha", "thread": thread},
        }) as response:
            assert response.status == 200
            page = await response.json()
    rows = {row["msg_id"]: row for row in page["items"]}
    assert rows[ordinary.message_id]["buttons"] == []
    assert "answer" not in rows[ordinary.message_id] and "button_policy_version" not in rows[ordinary.message_id]
    assert page["root"]["waitingButtonIDs"] == [legacy.message_id]

    async def click(identifier, button="std:approve", **fields):
        await ws.send_json({"v": 1, "type": "click", "id": str(uuid.uuid4()),
                            "msg_id": identifier, "button_id": button, **fields})

    await click(ordinary.message_id, "std:comment", text="fixture")
    assert (await client.read(ws))["code"] == "button_expired"
    await click(legacy.message_id)
    answer = await client.read(ws)
    assert answer["role"] == "owner" and answer["text"] == "승인"
    assert answer["answer_to"] == legacy.message_id
    await wait_for_turns(runner, 1)
    assert [event.text for event in runner.events] == ["승인"]
    await ws.close()


@pytest.mark.asyncio
async def test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery(gate, client):
    text = "승인 부탁 문구를 담은 보고"
    old = await gate.send("alpha", text)
    assert old.success
    edited = await gate.edit_message("alpha", old.message_id, text, finalize=True,
                                     metadata={"hejo_button_policy_version": 1})
    assert edited.success
    await gate.set_reply_state(old.message_id, "closed")
    gate.journal._recover()

    ws, _ = await client.pair(since=0, features=["rooms"])
    replay = await client.until(ws, "sync_done")
    assert [f["type"] for f in replay] == ["message", "edit", "state", "sync_done"]
    assert len(replay[0]["buttons"]) == 4
    assert replay[1]["buttons"] == replay[2]["buttons"] == []
    assert gate.journal.history.resolve(old.message_id)["buttons"] == []
    await ws.close()
