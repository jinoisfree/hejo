"""AC-W4-b: pin and unpin one shelf reference of a room (PUT/DELETE .../shelf/{employee}/pins).

Level 2: the real gate and HTTP, the production catalog process, a catalog child that speaks the 05A channel and
answers per employee (reply-<profile> files), a second paired device, and a journal reopened from disk.
Expected values are written out by hand.
"""
import asyncio
import json
from uuid import uuid4

from aiohttp import ClientSession
import pytest
import pytest_asyncio

from gate.tests.test_rooms import command, create
from gate.tests.test_room_catalog_v1 import (  # noqa: F401
    GUIDE, ITEMS, TOOL, catalog_calls, catalog_child, gate,
)
from gate.tests.test_room_request_flow import until

pytestmark = pytest.mark.asyncio

SECRET = {"kind": "tool", "id": "only-alpha", "name": "알파 전용 도구"}


class Shelf:
    """One room, one thread, two employees, and the HTTP calls an app would make."""

    def __init__(self, gate, client, ws, welcome, room, thread, session, airport):
        self.gate, self.client, self.ws, self.welcome = gate, client, ws, welcome
        self.room, self.thread, self.session, self.airport = room, thread, session, airport
        self.base = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room}/threads/{thread}/shelf"

    def reply(self, profile, items):
        (self.airport / f"reply-{profile}").write_bytes(json.dumps({"version": 1, "items": items}, ensure_ascii=False).encode())

    async def call(self, method, employee="alpha", body=None, *, token=None, raw=None, content_type="application/json"):
        headers = {"Authorization": "Bearer " + (token or self.welcome["token"])}
        suffix = "" if method == "GET" else "/pins"
        kwargs = {}
        if raw is not None:
            kwargs["data"], headers["Content-Type"] = raw, content_type
        elif body is not None:
            kwargs["data"], headers["Content-Type"] = json.dumps(body), content_type
        async with self.session.request(method, f"{self.base}/{employee}{suffix}", headers=headers, **kwargs) as response:
            return response.status, await response.text(), dict(response.headers)

    async def items(self, employee="alpha"):
        status, body, _ = await self.call("GET", employee)
        assert status == 200
        return json.loads(body)["items"]

    def pins(self):
        return self.gate.journal.room_shelf_pins.get(self.room, ())


@pytest_asyncio.fixture
async def shelf(gate, client, airport, catalog_child):
    ws, welcome = await client.pair(features=["rooms"])
    room = await create(client, ws)
    thread = str(uuid4())
    assert (await gate.send("room:" + room, "시험 질문", metadata={"hermes_profile": "alpha", "thread_id": thread})).success
    await client.read(ws)
    async with ClientSession(trust_env=False) as session:
        value = Shelf(gate, client, ws, welcome, room, thread, session, airport)
        catalog_child({"version": 1, "items": [TOOL, GUIDE, SECRET]})
        value.reply("beta", [TOOL, GUIDE])
        yield value


async def test_get_marks_each_item_pinned_by_its_kind_and_id_only(shelf):
    items = await shelf.items()
    assert items == ITEMS + [{"kind": "tool", "id": "only-alpha", "title": "알파 전용 도구", "pinned": False}]
    assert (await shelf.call("PUT", body={"kind": "tool", "id": "sample-tool"}))[0] == 204
    for employee, expected in (("alpha", [True, False, False]), ("beta", [True, False])):
        assert [row["pinned"] for row in await shelf.items(employee)] == expected   # the pin is the room's, not the employee's


async def test_put_records_one_room_row_without_a_new_record_kind_and_repeats_are_free(shelf):
    head, revision = shelf.gate.journal.head, shelf.gate.journal.room_revisions[shelf.room]
    status, body, headers = await shelf.call("PUT", body={"kind": "tool", "id": "sample-tool"})
    assert (status, body) == (204, "") and headers["Cache-Control"] == "no-store"
    row = shelf.gate.journal.records[-1]
    assert shelf.gate.journal.head == head + 1 and row["type"] == "room" and row["seq"] == head + 1
    assert "shelf_pins" not in row["room"]                                  # the room frame clients see is unchanged
    assert shelf.pins() == (("tool", "sample-tool"),)
    for _ in range(3):                                                      # same state: no write at all
        assert (await shelf.call("PUT", body={"kind": "tool", "id": "sample-tool"}))[0] == 204
    assert shelf.gate.journal.head == head + 1
    assert (await shelf.call("DELETE", body={"kind": "tool", "id": "sample-tool"}))[0] == 204
    assert shelf.pins() == () and shelf.gate.journal.head == head + 2
    head = shelf.gate.journal.head
    for _ in range(2):
        assert (await shelf.call("DELETE", body={"kind": "tool", "id": "sample-tool"}))[0] == 204
    assert shelf.gate.journal.head == head
    assert shelf.gate.journal.room_revisions[shelf.room] > revision


async def test_only_what_the_owner_sees_for_that_employee_can_be_pinned(shelf, catalog_calls):
    head = shelf.gate.journal.head
    # beta's shelf does not list alpha's tool, a name nobody lists, or the same id under the other kind.
    for employee, body in (("beta", SECRET), ("alpha", {"kind": "tool", "id": "nobody"}),
                           ("alpha", {"kind": "guidebook", "id": "sample-tool"})):
        status, text, _ = await shelf.call("PUT", employee, {"kind": body["kind"], "id": body["id"]})
        assert status == 403 and body["id"] not in text
    assert shelf.gate.journal.head == head and shelf.pins() == ()
    assert (await shelf.call("PUT", "alpha", {"kind": "tool", "id": "only-alpha"}))[0] == 204
    assert shelf.pins() == (("tool", "only-alpha"),)


async def test_bad_input_scope_and_authentication_never_write(shelf):
    head = shelf.gate.journal.head
    good = {"kind": "tool", "id": "sample-tool"}
    for bad in ({}, {"kind": "tool"}, {"id": "sample-tool"}, {"kind": "other", "id": "x"}, {"kind": "tool", "id": ""},
                {"kind": "tool", "id": 7}, {**good, "extra": 1}, {"kind": "tool", "id": " padded"},
                {"kind": "tool", "id": "x" * 201}, [good], "text"):
        assert (await shelf.call("PUT", body=bad))[0] == 400, bad
        assert (await shelf.call("DELETE", body=bad))[0] == 400, bad
    assert (await shelf.call("PUT", raw=b"{broken"))[0] == 400
    assert (await shelf.call("PUT", raw=b"x" * 2000))[0] == 400
    assert (await shelf.call("PUT", raw=json.dumps(good), content_type="text/plain"))[0] == 400
    assert (await shelf.call("PUT", body=good, token="not-a-token"))[0] == 401
    outside = await shelf.client.pair(features=["rooms"])                     # a second owner device is allowed...
    assert (await shelf.call("PUT", body=good, token=outside[1]["token"]))[0] == 204
    assert (await shelf.call("DELETE", body=good))[0] == 204                  # ...and its pin is the room's pin
    # outside the room scope: unknown employee, other thread
    base = shelf.base
    shelf.base = base.replace(shelf.thread, str(uuid4()))
    assert (await shelf.call("PUT", body=good))[0] == 403
    assert (await shelf.call("DELETE", body=good))[0] == 403
    shelf.base = base
    assert (await shelf.call("PUT", "nobody", good))[0] == 403
    assert shelf.gate.journal.head == head + 2                                # only the two writes above


async def test_a_provider_that_is_missing_or_failing_gives_501_or_503_and_no_write(shelf, airport, catalog_calls):
    head = shelf.gate.journal.head
    good = {"kind": "tool", "id": "sample-tool"}
    (airport / "mode").write_text("failure")
    assert (await shelf.call("PUT", body=good))[0] == 503
    (airport / "bin" / "hermes-room-catalog").chmod(0o600)
    assert (await shelf.call("PUT", body=good))[0] == 501
    assert shelf.gate.journal.head == head and shelf.pins() == ()


async def test_unpin_works_after_the_item_was_revoked_and_reveals_nothing(shelf, airport):
    good = {"kind": "tool", "id": "sample-tool"}
    assert (await shelf.call("PUT", body=good))[0] == 204
    shelf.reply("alpha", [GUIDE])                                             # the tool is no longer on alpha's shelf
    assert [row["id"] for row in await shelf.items()] == ["sample-guide"]
    assert shelf.pins() == (("tool", "sample-tool"),)                         # the reference is kept...
    assert (await shelf.call("DELETE", body=good))[0] == 204                  # ...and the exact key can be removed
    assert shelf.pins() == ()
    assert (await shelf.call("PUT", body=good))[0] == 403                     # a revoked item cannot be pinned again


async def test_concurrent_requests_are_serialized_in_journal_order(shelf):
    head = shelf.gate.journal.head
    keys = [{"kind": "tool", "id": "sample-tool"}, {"kind": "guidebook", "id": "sample-guide"}, {"kind": "tool", "id": "only-alpha"}]
    results = await asyncio.gather(*(shelf.call("PUT", body=key) for key in keys + keys))
    assert [status for status, *_ in results] == [204] * 6
    assert set(shelf.pins()) == {("tool", "sample-tool"), ("guidebook", "sample-guide"), ("tool", "only-alpha")}
    assert len(shelf.pins()) == 3 and shelf.gate.journal.head == head + 3     # each key written once
    seqs = [row["seq"] for row in shelf.gate.journal.records[-3:]]
    assert seqs == sorted(seqs) == [head + 1, head + 2, head + 3]


async def test_pins_survive_other_device_room_edits_policy_saves_a_restart_and_vanish_with_the_room(shelf):
    assert (await shelf.call("PUT", body={"kind": "guidebook", "id": "sample-guide"}))[0] == 204
    other, _ = await shelf.client.open(token=shelf.welcome["token"], features=["rooms"])
    for frame in (command("room_save", id=shelf.room, title="새 이름", description="새 역할", members=["alpha", "beta"], lead="beta"),
                  command("room_save", id=shelf.room, title="새 이름", members=["alpha", "beta"], lead="beta"),
                  command("room_archive", id=shelf.room, archived=True),
                  command("room_archive", id=shelf.room, archived=False)):
        await other.send_json(frame)
        row = await shelf.client.read(other)
        assert row["type"] == "room"
        assert shelf.pins() == (("guidebook", "sample-guide"),), frame["type"]
    journal = shelf.gate.journal
    # a restart rebuilds the same pins from the journal alone
    from gate.journal import Journal
    journal.close()
    reread = Journal(shelf.gate.server.home)
    reread.open()
    try:
        assert reread.room_shelf_pins == {shelf.room: (("guidebook", "sample-guide"),)}
    finally:
        reread.close()
    journal.open()
    await other.send_json(command("room_delete", id=shelf.room))
    await until(lambda: shelf.room in journal.deleted_rooms)
    assert shelf.room not in journal.room_shelf_pins
