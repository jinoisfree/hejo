"""The primary plugin entry point must preserve the receiving profile's turn."""
import asyncio
from uuid import uuid4

import pytest

from gate import registrations
from gate.adapter import ProfileUnserved
from gateway.platforms.base import BasePlatformAdapter
from gateway.platforms.event import MessageEvent


@pytest.fixture
def ingress(gate, monkeypatch):
    hooks, admissions = [], []
    base_handle = BasePlatformAdapter.handle_message

    async def wrapped(event):
        hooks.append(event)
        return await primary_handle(event)

    async def admit(adapter, event):
        admissions.append((adapter, event))
        return await base_handle(adapter, event)

    monkeypatch.setattr(BasePlatformAdapter, "handle_message", admit)
    primary_handle = gate.handle_message
    monkeypatch.setattr(gate, "handle_message", wrapped)
    return hooks, admissions


def owner_event(gate, profile):
    msg_id = str(uuid4())
    adapter, source = gate._owner_source(
        profile, chat_id=profile, chat_type="dm", user_id="owner",
        thread_id=str(uuid4()), message_id=msg_id,
    )
    return adapter, MessageEvent(text="fixture message", source=source, user_id="owner", message_id=msg_id)


@pytest.mark.asyncio
@pytest.mark.parametrize("profile", ["alpha", "default"])
async def test_owner_turn_uses_primary_hook_and_recipient_session(gate, ingress, profile, monkeypatch):
    recipient, event = owner_event(gate, profile)
    recipient_calls = []
    if recipient is not gate:
        recipient_handle = recipient.handle_message

        async def record_recipient(message):
            recipient_calls.append(message)
            return await recipient_handle(message)

        monkeypatch.setattr(recipient, "handle_message", record_recipient)
    key = recipient._event_session_key(event)
    started = asyncio.Event()
    release = asyncio.Event()
    handled = []

    async def turn(message):
        handled.append(message)
        started.set()
        await release.wait()

    recipient.set_message_handler(turn)
    try:
        await gate._dispatch_owner_event(recipient, event)
        await asyncio.wait_for(started.wait(), timeout=3)
        hooks, admissions = ingress
        assert hooks == [event]
        assert admissions == [(recipient, event)]
        assert recipient_calls == ([event] if recipient is not gate else [])
        assert handled == [event]
        assert event.source.profile == profile
        assert key == recipient._source_session_key(event.source)
        assert key in recipient._active_sessions
        if recipient is not gate:
            assert key not in gate._active_sessions
    finally:
        release.set()
        task = recipient._session_tasks.get(key)
        if task is not None:
            await asyncio.wait_for(task, timeout=3)


@pytest.mark.asyncio
@pytest.mark.parametrize("unavailable", ["unregistered", "disconnected"])
async def test_unavailable_recipient_stops_before_primary_hook(gate, ingress, unavailable):
    recipient, event = owner_event(gate, "alpha")
    if unavailable == "unregistered":
        registrations.unbind("alpha", recipient)
    else:
        recipient._mark_disconnected()

    with pytest.raises(ProfileUnserved, match="hejo_profile_unserved"):
        await gate._dispatch_owner_event(recipient, event)
    assert ingress == ([], [])
    assert not recipient._active_sessions and not gate._active_sessions


@pytest.mark.asyncio
async def test_busy_recipient_stops_before_primary_hook(gate, ingress):
    recipient, event = owner_event(gate, "alpha")
    key = recipient._event_session_key(event)
    recipient._active_sessions[key] = asyncio.Event()
    try:
        with pytest.raises(ValueError, match="recipient_busy"):
            await gate._dispatch_owner_event(recipient, event, require_idle=True)
        assert ingress == ([], [])
        assert not gate._active_sessions
    finally:
        del recipient._active_sessions[key]


@pytest.mark.asyncio
async def test_overlapping_dispatches_do_not_share_recipients(gate, ingress, monkeypatch):
    # Force both calls to pause at the primary hook before either is admitted.
    wrapped = gate.handle_message
    entered = []
    both_entered = asyncio.Event()

    async def interleave(event):
        entered.append(event)
        if len(entered) == 2:
            both_entered.set()
        await both_entered.wait()
        await wrapped(event)

    monkeypatch.setattr(gate, "handle_message", interleave)
    first = owner_event(gate, "alpha")
    second = owner_event(gate, "beta")
    await asyncio.wait_for(asyncio.gather(*(gate._dispatch_owner_event(*item) for item in (first, second))), timeout=3)
    tasks = [task for recipient, _ in (first, second) for task in recipient._session_tasks.values()]
    if tasks:
        await asyncio.wait_for(asyncio.gather(*tasks), timeout=3)
    hooks, admissions = ingress
    assert len(hooks) == len(admissions) == 2
    assert all(hooks.count(event) == 1 and admissions.count((recipient, event)) == 1
               for recipient, event in (first, second))
