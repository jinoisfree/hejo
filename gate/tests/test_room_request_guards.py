"""Guards around the room request flow: local edits, expired turns, failed deliveries, the start race (U4).

Level 2: the real gate over its sockets, the version 2 workshop double of test_room_request_v2 and a fake clock.
Nothing waits in real time; the 600 second limit is crossed by moving the clock.
"""

import asyncio
import copy
import uuid

from aiohttp import ClientSession, UnixConnector
import pytest

from gate import room_request_flow
from gate.room_request_flow import META
from gate.tests.test_room_request_flow import click, connect_owner, offer, receive, start_gate
from gate.tests.test_room_request_routes import RoutesService
from gate.tests.test_room_request_service import workshop_gate  # noqa: F401
from gate.tests.test_room_request_v2 import (  # noqa: F401
    Clock, Turns, approved_publication, frozen, install_cli, start, start_events, within,
)


# --- F-2 a local edit never turns a room request prompt into an ordinary question ----------------------------------

@pytest.mark.asyncio
@pytest.mark.parametrize("body", [
    {"text": "바꾼 질문"},
    {"buttons": [{"label": "예", "style": "default"}]},
    {"button_policy_version": 1},
    {"reply_state": "closed"},
    {"text": "바꾼 질문", "buttons": [{"label": "예", "style": "default"}], "button_policy_version": 1},
])
async def test_a_local_patch_of_a_room_request_prompt_is_refused_and_changes_nothing(registered, monkeypatch, body):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    gate = await start_gate(RoutesService(()), manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            _, _, _ = await offer(owner)
            question = await receive(owner, lambda frame: bool(frame.get("buttons")))
            before = copy.deepcopy(gate.journal.records)
            head = gate.journal.head
            async with ClientSession(connector=UnixConnector(path=str(gate.server.local.path)), trust_env=False) as http:
                url = f"http://localhost/local/v1/messages/{question['msg_id']}"
                async with http.patch(url, json={"employee": "alpha", **body}) as response:
                    assert response.status == 400
                    assert (await response.json())["error"] == "message_not_found"
            assert gate.journal.head == head and gate.journal.records == before
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_a_click_on_an_edited_room_request_prompt_is_never_an_owner_answer(registered, monkeypatch):
    """Even when an edit got in some other way and replaced the merged metadata, the flow's own first row decides."""
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    gate = await start_gate(RoutesService(()), manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, _, _ = await offer(owner)
            question = await receive(owner, lambda frame: bool(frame.get("buttons")))
            edited = await gate.edit_message("room:" + room, question["msg_id"], "바꾼 질문", finalize=True,
                                             metadata={"hejo_buttons": [{"label": "예", "style": "default"}]})
            assert edited.success
            merged = gate.journal.message(question["msg_id"])
            assert META not in merged["_meta"]                      # the merged view no longer shows the room request
            frame = await receive(owner, lambda row: row.get("type") == "edit" and bool(row.get("buttons")))
            head = gate.journal.head
            button = frame["buttons"][0]
            await owner.send_json({"v": 1, "type": "click", "id": str(uuid.uuid4()),
                                   "msg_id": question["msg_id"], "button_id": button["id"]})
            await owner.send_json({"v": 1, "type": "roster", "id": str(uuid.uuid4())})
            seen = []
            while True:
                row = await owner.receive_json()
                if row["type"] != "typing":
                    seen.append(row["type"])
                if row["type"] == "roster":
                    break
            assert seen == ["roster"]
            assert gate.journal.head == head and not any(row.get("answer_to") for row in gate.journal.records)
        finally:
            await gate.disconnect()


# --- F-3 turns that never end ----------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_expired_turns_are_dropped_from_every_thread_at_the_next_start(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    gate = await start_gate(RoutesService(()), manual=False)
    clock = Clock()
    monkeypatch.setattr(room_request_flow, "_clock", clock)
    try:
        flow = gate.room_requests
        for index in range(1000):
            flow.turn_started(("alpha", "room-%d" % index, "thread-%d" % index), "message-%d" % index)
        assert len(flow._turns) == 1000
        clock.now += room_request_flow.TURN_LIMIT - 1
        flow.turn_started(("alpha", "other", "thread"), "fresh")        # nothing has expired yet
        assert len(flow._turns) == 1001
        clock.now += 2                                                   # the 1000 are now past the limit, the fresh one is not
        flow.turn_started(("alpha", "other", "thread-2"), "newest")
        assert set(flow._turns) == {("alpha", "other", "thread"), ("alpha", "other", "thread-2")}
    finally:
        await gate.disconnect()


@pytest.mark.asyncio
async def test_a_delivery_that_fails_does_not_hold_the_thread_for_the_safety_limit(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    gate = await start_gate(RoutesService(()), manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, _ = await connect_owner(session, gate)
            room, thread, _ = await offer(owner)
            await receive(owner, lambda frame: bool(frame.get("buttons")))

            async def failing(event):
                raise RuntimeError("the agent could not take this message")

            monkeypatch.setattr(gate._recipient_adapter("alpha"), "handle_message", failing)
            await owner.send_json({"v": 1, "type": "send", "employee": "alpha", "room": room, "thread": thread,
                                   "text": "또 하나", "client_msg_id": str(uuid.uuid4())})
            failed = await receive(owner, lambda frame: frame.get("role") == "owner" and frame.get("text") == "또 하나")
            await asyncio.sleep(0.2)
            running = gate.room_requests._turns[("alpha", room, thread)]
            # The first request had no end hook in this setup and still runs; the failed delivery did not stay behind.
            assert failed["msg_id"] not in running and len(running) == 1
        finally:
            await gate.disconnect()


# --- F-4 the start turn counts before its mark is written ------------------------------------------------------------

@pytest.mark.asyncio
async def test_the_start_turn_is_counted_before_its_mark_is_written(
    airport, workshop_gate, install_cli, frozen, monkeypatch,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    flow = workshop_gate.room_requests
    original_write = flow._write
    entered, release = asyncio.Event(), asyncio.Event()
    observed = {}

    async def spy(state, **kwargs):
        if "start_delivery" in (kwargs.get("carried") or {}):
            key = (state.request.employee_id, state.request.room_id, state.request.thread_id)
            observed["counted"] = set(flow._turns.get(key, {}))
            observed["mark"] = kwargs["carried"]["start_delivery"]["id"]
            entered.set()
            await release.wait()
        return await original_write(state, **kwargs)

    monkeypatch.setattr(flow, "_write", spy)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await click(owner, second)
        await asyncio.wait_for(entered.wait(), 2)
        # While the write waits, the start already counts as the thread's running turn.
        assert observed["counted"] == {observed["mark"]}
        release.set()
        await within(2, lambda: len(start_events(turns)) == 1)
        await asyncio.sleep(0.3)
        assert len(start_events(turns)) == 1
        # The start's own end hook ended it; nothing is left over.
        assert not flow._turns and not flow._held


@pytest.mark.asyncio
async def test_a_failed_write_of_the_start_mark_takes_its_turn_back(
    airport, workshop_gate, install_cli, frozen, monkeypatch,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    flow = workshop_gate.room_requests
    original_write = flow._write
    fail = {"on": True}

    async def spy(state, **kwargs):
        if fail["on"] and "start_delivery" in (kwargs.get("carried") or {}):
            raise OSError("the journal write failed")
        return await original_write(state, **kwargs)

    monkeypatch.setattr(flow, "_write", spy)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await click(owner, second)
        await within(2, lambda: not flow._starts)
        await asyncio.sleep(0.2)
        key = ("alpha", room, thread)
        assert not flow._busy(key) and not flow._turns                    # the turn did not stay behind
        assert start_events(turns) == []                                  # and no start went out
        fail["on"] = False
