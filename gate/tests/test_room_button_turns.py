"""A button answer in a room thread is a running turn like an owner message (U1-R1).

Level 2: the real gate, the version 2 workshop double of test_room_request_v2, and a fake clock. Nothing waits
in real time: the 600 second limit is crossed by moving the clock. Expected values are written out by hand.
"""

import asyncio
import uuid

from aiohttp import ClientSession
import pytest

from gate import room_request_flow
from gate.tests.test_room_request_flow import click, receive
from gate.tests.test_room_request_service import workshop_gate  # noqa: F401
from gate.tests.test_room_request_v2 import (  # noqa: F401
    Turns, approved_publication, entry_of, frozen, install_cli, lines, run_for, start, start_events, within,
)

QUESTION = "이 방식으로 진행할까요?"


async def ask(gate, room, thread):
    """The employee asks a plain question with one answer button in the room thread."""
    result = await gate.send("room:" + room, QUESTION, metadata={
        "hermes_profile": "alpha", "thread_id": thread, "hejo_reply_state": "asked",
        "hejo_buttons": [{"label": "예", "style": "default"}]})
    assert result.success
    return result.message_id


async def answer_turn_in_progress(owner, gate, turns, room, thread):
    """The owner answers by button; the employee's turn for that answer runs on, its end hook not yet run."""
    identifier = await ask(gate, room, thread)
    question = await receive(owner, lambda frame: frame.get("msg_id") == identifier and bool(frame.get("buttons")))
    turns.hold_next = True
    await click(owner, question, label="예")
    await within(2, lambda: len(turns.deferred) == 1)
    assert turns.events[-1].raw_message["_hermes_button"]["label"] == "예"      # it was the button answer's delivery


@pytest.mark.asyncio
async def test_a_start_approved_while_a_button_answer_turn_runs_is_held_then_comes_once(
    airport, workshop_gate, install_cli, frozen,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await answer_turn_in_progress(owner, workshop_gate, turns, room, thread)
        await click(owner, second)
        await within(2, lambda: workshop_gate.room_requests._held)
        await asyncio.sleep(0.4)
        # Held: the answer's turn is running, so no start delivery and no start mark yet.
        assert start_events(turns) == [] and "start_delivery" not in entry_of(workshop_gate, origin)
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "awaiting_outcome"
        # The end of that very turn releases exactly one start delivery.
        assert await turns.end_held() is True
        await within(2, lambda: len(start_events(turns)) == 1)
        await run_for(frozen, 60, step=10)
        await asyncio.sleep(0.4)
        assert len(start_events(turns)) == 1 and not workshop_gate.room_requests._held
        assert entry_of(workshop_gate, origin)["start_delivery"]["id"] == start_events(turns)[0].message_id


@pytest.mark.asyncio
async def test_a_button_answer_turn_that_never_ends_stops_holding_the_start_after_600_seconds(
    airport, workshop_gate, install_cli, frozen,
):
    assert room_request_flow.TURN_LIMIT == 600
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await answer_turn_in_progress(owner, workshop_gate, turns, room, thread)
        await click(owner, second)
        await within(2, lambda: workshop_gate.room_requests._held)
        await run_for(frozen, 540, step=20)                  # 540 fake seconds: still inside the limit
        assert start_events(turns) == []
        await run_for(frozen, 140, step=10)                  # 680: past it
        await within(3, lambda: len(start_events(turns)) == 1)
        await run_for(frozen, 120, step=20)
        assert len(start_events(turns)) == 1


@pytest.mark.asyncio
async def test_a_button_answer_does_not_start_a_request_discovery_but_an_owner_message_does(
    airport, workshop_gate, install_cli, frozen, monkeypatch,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    observed = []
    real = workshop_gate.room_requests.observe_delivery

    def watch(request):
        observed.append(request.id)
        return real(request)

    monkeypatch.setattr(workshop_gate.room_requests, "observe_delivery", watch)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        identifier = await ask(workshop_gate, room, thread)
        question = await receive(owner, lambda frame: frame.get("msg_id") == identifier and bool(frame.get("buttons")))
        await click(owner, question, label="예")
        await within(2, lambda: turns.events)
        answer = turns.events[-1]
        assert answer.raw_message["_hermes_button"]["label"] == "예"
        await asyncio.sleep(0.4)
        assert observed == [] and not workshop_gate.room_requests._discoveries
        assert lines(airport, "workshop2-calls") == []                       # the workshop was never asked
        # Control: a genuine owner message in the same thread does look for a request.
        await owner.send_json({"v": 1, "type": "send", "employee": "alpha", "room": room, "thread": thread,
                                         "text": "요약을 게시해 줘", "client_msg_id": str(uuid.uuid4())})
        await within(2, lambda: len(observed) == 1)
        assert observed[0] != answer.message_id
