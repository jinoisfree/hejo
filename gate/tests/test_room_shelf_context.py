"""AC-W4-c: a room message carries the pinned shelf references the receiving employee can see.

Level 2: the real gate, owner messages over the real socket, the production catalog process and a child that
answers per employee. The "agent" is the message handler: it records the context it was handed.
"""
import json
from uuid import uuid4

import pytest

from gate.tests.test_room_shelf_pins import Shelf, shelf  # noqa: F401
from gate.tests.test_room_catalog_v1 import GUIDE, TOOL, catalog_calls, catalog_child, gate  # noqa: F401
from gate.tests.test_room_shelf_pins import SECRET
from gate.tests.test_room_request_flow import receive, until

pytestmark = pytest.mark.asyncio


class Handler:
    def __init__(self, gate):
        self.events = []
        gate.set_authorization_check(
            lambda user, kind, chat, *, thread_id: user == "owner" and kind == "dm" and chat.startswith("room:") and bool(thread_id))
        gate.set_message_handler(self.handle)

    async def handle(self, event):
        self.events.append(event)

    def contexts(self, profile):
        return [event.channel_context for event in self.events if event.source.profile == profile]


async def say(shelf, handler, target, text="안녕"):
    delivered = len(handler.events)
    await shelf.ws.send_json({"v": 1, "type": "send", "employee": "alpha", "room": shelf.room, "thread": shelf.thread,
                              "text": f"@{target} {text}", "client_msg_id": str(uuid4())})
    await until(lambda: len(handler.events) == delivered + 1)
    return handler.events[-1].channel_context


async def test_a_pinned_reference_reaches_only_the_employee_who_can_see_it(shelf, catalog_calls, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    handler = Handler(shelf.gate)
    assert await say(shelf, handler, "alpha") is None                         # nothing pinned: no shelf, no lookup
    assert catalog_calls == []
    for key in ({"kind": "tool", "id": "only-alpha"}, {"kind": "guidebook", "id": "sample-guide"}):
        assert (await shelf.call("PUT", "alpha", key))[0] == 204
    catalog_calls.clear()
    to_alpha = await say(shelf, handler, "alpha")
    to_beta = await say(shelf, handler, "beta")
    assert to_alpha == "[방 선반]\n- 가이드북: 시험 가이드북\n- 도구: 알파 전용 도구"       # the order of the owner view
    assert to_beta == "[방 선반]\n- 가이드북: 시험 가이드북"                   # A's only tool is not on B's shelf
    assert "only-alpha" not in to_beta and "알파 전용" not in to_beta
    assert [call["request"]["profile"] for call in catalog_calls] == ["alpha", "beta"]
    assert all(call["request"]["room"] == shelf.room for call in catalog_calls)


async def test_the_shelf_follows_the_role_and_a_revoked_item_is_gone_from_the_next_message(shelf, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    handler = Handler(shelf.gate)
    room = shelf.gate.journal.rooms[shelf.room]
    shelf.gate.journal.rooms[shelf.room] = {**room, "description": "손님 응대 방"}
    assert (await shelf.call("PUT", "alpha", {"kind": "tool", "id": "sample-tool"}))[0] == 204
    assert await say(shelf, handler, "alpha") == "[방 역할]\n손님 응대 방\n\n[방 선반]\n- 도구: 시험 도구"
    shelf.reply("alpha", [GUIDE])                                               # the tool is revoked for alpha
    assert await say(shelf, handler, "alpha") == "[방 역할]\n손님 응대 방"
    assert shelf.pins() == (("tool", "sample-tool"),)                           # the reference itself stays until unpinned


async def test_a_failing_or_missing_catalog_only_leaves_the_shelf_out(shelf, airport, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    handler = Handler(shelf.gate)
    assert (await shelf.call("PUT", "alpha", {"kind": "tool", "id": "sample-tool"}))[0] == 204
    (airport / "mode").write_text("failure")
    assert await say(shelf, handler, "alpha") is None                           # delivered without the shelf
    (airport / "mode").write_text("reply")
    executable = airport / "bin" / "hermes-room-catalog"
    executable.chmod(0o600)
    assert await say(shelf, handler, "alpha") is None                           # CLI gone: no process, still delivered
    executable.chmod(0o700)
    assert (await say(shelf, handler, "alpha")).startswith("[방 선반]")
