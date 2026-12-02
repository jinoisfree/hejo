"""AC-W1-c: the room request flow writes through the adapter's own record path.

Level 2: the real gate, the version 2 workshop double of test_room_request_v2, a fake clock. Nothing waits in real
time. Expected values are written out by hand; a Discord double stands in for the mirror.

The flow keeps `adapter._publish_lock` across "check, then write", so it cannot call `_record` (which takes that lock)
itself. It calls `record_held`, which is the same write body. These tests pin what that buys:
- while the history is locked (an agent is being retired) the flow writes nothing and leaves no half state;
- a question written by the flow reaches the Discord mirror like any other employee message;
- a Discord click on that question is still never an approval.
"""

import uuid

from aiohttp import ClientSession
import pytest

from gate.journal import HejoJournalError
from gate.room_request_flow import _state
from gate.tests.test_room_request_flow import click, receive
from gate.tests.test_room_request_service import workshop_gate  # noqa: F401
from gate.tests.test_room_request_v2 import (  # noqa: F401
    Turns, approved_publication, entry_of, frozen, install_cli, offered, referral_payload, GUIDE,
    snapshot, start, within,
)
from gate.tests.test_room_request_v2 import start_events
from gate.tests.test_room_button_turns import answer_turn_in_progress


class Mirror:
    """What the gate needs of the Discord object, recording what it is told about."""

    def __init__(self):
        self.rows = []
        self.clicks = []

    def recorded(self, row):
        self.rows.append(row)

    async def close(self):
        pass

    def send_typing(self, key):
        pass

    def wake(self, key):
        pass

    def request_sync(self):
        pass


def lock_history(gate):
    """An agent retirement in its history phase: every write of the journal lane is refused."""
    gate.server.agent_deletion.receipts["fixture-retirement"] = {"profile": "gamma", "phase": "history"}
    assert gate.server.agent_deletion.history_locked


@pytest.mark.asyncio
async def test_a_locked_history_stops_the_start_mark_the_delivery_and_the_turn_marker(
    airport, workshop_gate, install_cli, frozen,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    flow = workshop_gate.room_requests
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await answer_turn_in_progress(owner, workshop_gate, turns, room, thread)
        await click(owner, second)
        await within(2, lambda: flow._held)
        entry = entry_of(workshop_gate, origin)
        assert entry["state"]["phase"] == "awaiting_outcome" and "start_delivery" not in entry
        before = snapshot(workshop_gate)
        lock_history(workshop_gate)
        # The running turn ends: the held start would now be marked and delivered.
        assert await turns.end_held() is True
        await within(2, lambda: not flow._starts)
        # Nothing was written, nothing was delivered, and no turn marker is left behind for the thread.
        assert snapshot(workshop_gate) == before
        assert start_events(turns) == []
        assert "start_delivery" not in entry_of(workshop_gate, origin)
        assert flow._turns == {} and not flow._held


@pytest.mark.asyncio
async def test_a_locked_history_refuses_both_write_sites_of_the_flow(airport, workshop_gate, install_cli, frozen):
    install_cli(2, "compatible")
    turns = Turns(workshop_gate)
    flow = workshop_gate.room_requests
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        entry = entry_of(workshop_gate, origin)
        before = snapshot(workshop_gate)
        lock_history(workshop_gate)
        async with workshop_gate._publish_lock:
            # The two places the flow writes: a message or state of the request, and the closing of a workshop choice.
            with pytest.raises(HejoJournalError):
                await flow._write(_state(entry["state"]), text="보류했어요.")
            with pytest.raises(HejoJournalError):
                await flow._write(_state(entry["state"]), question=question["msg_id"], job=None)
            with pytest.raises(HejoJournalError):
                await flow._close_workshop_choice(question["msg_id"], entry["state"]["request"])
        assert snapshot(workshop_gate) == before and entry_of(workshop_gate, origin) == entry


@pytest.mark.asyncio
async def test_a_question_written_by_the_flow_reaches_the_discord_mirror_like_any_employee_message(
    airport, workshop_gate, install_cli, frozen,
):
    install_cli(2, "compatible")
    turns = Turns(workshop_gate)
    mirror = Mirror()
    workshop_gate.discord = mirror
    try:
        async with ClientSession(trust_env=False) as session:
            owner, room, thread = await start(session, workshop_gate)
            control = await workshop_gate.send("room:" + room, "다른 직원 글", metadata={
                "hermes_profile": "alpha", "thread_id": thread})
            assert control.success
            origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
            mirrored = {row["msg_id"]: row for row in mirror.rows if row["type"] == "message"}
            assert control.message_id in mirrored and question["msg_id"] in mirrored
            plain, asked = mirrored[control.message_id], mirrored[question["msg_id"]]
            # The same kind of row in the same room thread; the question carries the flow's own metadata and buttons.
            assert (plain["role"], plain["room"], plain["thread"]) == (asked["role"], asked["room"], asked["thread"]) == ("employee", room, thread)
            assert [button["label"] for button in asked["buttons"]] == ["승인", "거절"]
            # The approval closes the question and asks the next one: the state row and the second message are mirrored too.
            before = len(mirror.rows)
            await click(owner, question)
            second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != question["msg_id"])
            await within(2, lambda: any(row.get("msg_id") == second["msg_id"] for row in mirror.rows))
            kinds = [(row["type"], row.get("msg_id")) for row in mirror.rows[before:]]
            assert ("state", question["msg_id"]) in kinds and ("message", second["msg_id"]) in kinds
    finally:
        workshop_gate.discord = None


@pytest.mark.asyncio
async def test_a_discord_click_on_a_flow_question_is_never_an_approval(airport, workshop_gate, install_cli, frozen):
    install_cli(2, "compatible")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        before = snapshot(workshop_gate)
        conn = next(iter(workshop_gate.server.connections))
        button = next(item for item in question["buttons"] if item["label"] == "승인")
        # The Discord path passes a source; a client key marks the app's keyed-opinion path. Either is refused.
        for extra in ({"source": "discord"}, {"source": None, "client_msg_id": str(uuid.uuid4())}):
            frame = {"v": 1, "type": "click", "id": str(uuid.uuid4()), "msg_id": question["msg_id"], "button_id": button["id"]}
            if "client_msg_id" in extra:
                frame["client_msg_id"] = extra["client_msg_id"]
            conn.features.add("question_opinion")
            await workshop_gate.click(frame, conn, source=extra["source"])
            error = await receive(owner, lambda item: item["type"] == "error")
            assert error["code"] == "button_expired"
        assert snapshot(workshop_gate) == before
        assert entry_of(workshop_gate, origin)["question"] == question["msg_id"]
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "awaiting_referral_approval"
