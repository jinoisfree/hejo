"""Authenticated shelf and performer integration with one isolated source per item."""

from dataclasses import asdict
import json
import sys
from uuid import uuid4

from aiohttp import ClientSession
import pytest

from gate.room_request_approvals import MaterialRef, Request
from gate.tests.test_room_request_flow import connect_owner, receive, start_gate
from gate.tests.test_room_request_workshop_usage import (
    perform_guidebook_steps, read_guidebook_asset, run_tool_asset,
)


ITEMS = (
    {"kind": "tool", "id": "sample-tool", "title": "시험 계산 도구"},
    {"kind": "guidebook", "id": "sample-guidebook", "title": "시험 명단 지침"},
)
TOOL_ID, GUIDE_ID = (item["id"] for item in ITEMS)


class SharedOriginals:
    """Test authority for stable references, a shared source, and scope-specific access."""

    def __init__(self, directory, items=ITEMS):
        self.directory = directory
        self.items = items
        self.assets = {}
        self.references = {}
        self.revoked_rooms = set()
        self.uses = []

    def publish(self, edition, *, multiplier, ordering):
        self.publish_tool(TOOL_ID, edition, multiplier)
        self.publish_guidebook(GUIDE_ID, edition, ordering)

    def publish_tool(self, item_id, edition, multiplier):
        tool = MaterialRef(item_id, "격리 공용 원본", edition)
        path = self.directory / (item_id + ".py")
        path.write_text(
            "import json, sys\n"
            "job = json.load(sys.stdin)\n"
            f"item = {asdict(tool)!r}\n"
            f"result = sum(job['values']) * {multiplier}\n"
            "print(json.dumps(dict(effect_key=job['effect_key'], request=job['request'], item=item, result=result)))\n",
            encoding="utf-8",
        )
        self.assets[item_id] = path

    def publish_guidebook(self, item_id, edition, ordering):
        path = self.directory / (item_id + ".md")
        path.write_text(
            f"# {item_id}\n\n격리 공용 원본\n판 {edition}\n\n1. trim\n2. deduplicate\n3. {ordering}\n",
            encoding="utf-8",
        )
        self.assets[item_id] = path

    async def shelf(self, room, employee, thread):
        scope = (room, employee, thread)
        if room in self.revoked_rooms:
            return []
        references = self.references.get(scope, ())
        return [item for item in self.items if item["id"] in references]

    async def perform(self, request, stable_id):
        scope = (request.room_id, request.employee_id, request.thread_id)
        item = next((item for item in await self.shelf(*scope) if item["id"] == stable_id), None)
        if item is None:
            return {"status": "denied"}
        path = self.assets[stable_id]
        if item["kind"] == "tool":
            observed = await run_tool_asset(path, request.id, request, [7, 9])
        else:
            reference, steps = read_guidebook_asset(path)
            observed = {
                "item": asdict(reference), "request": asdict(request), "steps": steps,
                "result": perform_guidebook_steps(steps, [" gamma ", "beta ", "alpha", "gamma"]),
            }
        self.uses.append(observed)
        return {"result": observed["result"]}


def connect_originals(gate, originals):
    gate.room_catalog = originals.shelf
    known = {item["id"] for item in originals.items}

    async def perform_turn(event):
        item_id = event.raw_message["text"]
        if item_id not in known:
            return
        source = event.source
        request = Request(source.message_id, source.chat_id.removeprefix("room:"), source.thread_id, source.profile)
        result = await originals.perform(request, item_id)
        sent = await gate.send(source.chat_id, json.dumps(result), reply_to=request.id,
                               metadata={"hermes_profile": source.profile, "thread_id": source.thread_id})
        assert sent.success

    gate.set_message_handler(perform_turn)


async def post(owner, scope, text):
    room, employee, thread = scope
    client_id = str(uuid4())
    await owner.send_json({"v": 1, "type": "send", "employee": employee, "room": room, "thread": thread,
                           "targeted": True, "text": text, "client_msg_id": client_id})
    return await receive(owner, lambda row: row.get("client_msg_id") == client_id)


async def create_room(owner, title):
    await owner.send_json({"v": 1, "type": "room_save", "title": title,
                           "members": ["alpha", "beta"], "lead": "alpha"})
    return (await receive(owner, lambda frame: frame["type"] == "room"))["room"]["id"]


async def read_shelf(session, gate, scope):
    room, employee, thread = scope
    url = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room}/threads/{thread}/shelf/{employee}"
    async with session.get(url) as response:
        assert response.status == 200 and response.headers["Cache-Control"] == "no-store"
        payload = await response.json()
        assert set(payload) == {"items"}
        assert all(item.pop("pinned") is False for item in payload["items"])   # nothing is pinned in these rooms
        return payload["items"]


async def use_shelf(owner, originals, scope, items, edition, expected):
    room, employee, thread = scope
    for item, response in zip(items, expected, strict=True):
        start = len(originals.uses)
        origin = await post(owner, scope, item["id"])
        reply = await receive(owner, lambda row: row.get("role") == "employee")
        assert (reply["room"], reply["employee"], reply["thread"]) == scope
        assert json.loads(reply["text"]) == response
        if edition is None:
            assert len(originals.uses) == start
        else:
            observed, = originals.uses[start:]
            assert observed["item"] == asdict(MaterialRef(item["id"], "격리 공용 원본", edition))
            assert observed["request"] == asdict(Request(origin["msg_id"], room, thread, employee))
            assert observed["result"] == response["result"]


@pytest.mark.asyncio
async def test_two_room_shelves_follow_shared_originals_without_cross_room_revocation(registered, monkeypatch, tmp_path):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    originals = SharedOriginals(tmp_path)
    originals.publish("sample-1", multiplier=1, ordering="sort")
    gate = await start_gate(None, manual=False)
    connect_originals(gate, originals)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            session.headers["Authorization"] = "Bearer " + welcome["token"]

            async def create_scope(title):
                scope = (await create_room(owner, title), "alpha", str(uuid4()))
                await post(owner, scope, "선반을 확인해요.")
                originals.references[scope] = frozenset({TOOL_ID, GUIDE_ID})
                return scope

            first = await create_scope("첫째 작업실")
            second = await create_scope("둘째 작업실")
            assert first[0] != second[0]
            saved_references = originals.references.copy()
            before_shelf = gate.journal.head
            first_items = await read_shelf(session, gate, first)
            second_items = await read_shelf(session, gate, second)
            assert first_items == second_items == list(ITEMS)
            assert gate.journal.head == before_shelf and not originals.uses
            old = [{"result": 16}, {"result": ["alpha", "beta", "gamma"]}]
            for scope, items in ((first, first_items), (second, second_items)):
                await use_shelf(owner, originals, scope, items, "sample-1", old)
            print("AT_RW_05A_07B edition=sample-1 rooms=2 tool=16 guidebook=ascending uses=4")

            recorded = originals.uses.copy()
            head = gate.journal.head
            originals.publish("sample-2", multiplier=2, ordering="reverse-sort")
            assert await read_shelf(session, gate, first) == first_items
            assert await read_shelf(session, gate, second) == second_items
            assert gate.journal.head == head and originals.uses == recorded
            assert originals.references == saved_references
            revised = [{"result": 32}, {"result": ["gamma", "beta", "alpha"]}]
            for scope, items in ((first, first_items), (second, second_items)):
                await use_shelf(owner, originals, scope, items, "sample-2", revised)
            assert originals.uses[:4] == recorded
            print("AT_RW_05A_07B edition=sample-2 rooms=2 tool=32 guidebook=descending uses=4 shelf-writes=0")

            head = gate.journal.head
            originals.revoked_rooms.add(first[0])
            assert await read_shelf(session, gate, first) == []
            assert await read_shelf(session, gate, second) == second_items
            assert gate.journal.head == head and len(originals.uses) == 8
            await use_shelf(owner, originals, first, first_items, None, [{"status": "denied"}] * 2)
            await use_shelf(owner, originals, second, second_items, "sample-2", revised)
            assert originals.references == saved_references and len(originals.uses) == 10
            print("AT_RW_05A_07B revoked-room uses=0 other-room uses=2 stable-ids=2 shelf-writes=0")
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["tool", "guidebook"])
async def test_same_room_individual_grants_revoke_only_one_employee_item(registered, monkeypatch, tmp_path, kind):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    items = [
        {"kind": kind, "id": "sample-first", "title": "첫째 시험 항목"},
        {"kind": kind, "id": "sample-second", "title": "둘째 시험 항목"},
    ]
    excluded, retained = (item["id"] for item in items)
    originals = SharedOriginals(tmp_path, items)
    edition = "sample-1"
    if kind == "tool":
        originals.publish_tool(excluded, edition, 1)
        originals.publish_tool(retained, edition, 2)
        expected = [{"result": 16}, {"result": 32}]
    else:
        originals.publish_guidebook(excluded, edition, "sort")
        originals.publish_guidebook(retained, edition, "reverse-sort")
        expected = [{"result": ["alpha", "beta", "gamma"]}, {"result": ["gamma", "beta", "alpha"]}]

    asset_accesses = []
    execute, read = run_tool_asset, read_guidebook_asset

    async def observe_execute(path, key, request, values):
        asset_accesses.append(path.stem)
        return await execute(path, key, request, values)

    def observe_read(path):
        asset_accesses.append(path.stem)
        return read(path)

    module = sys.modules[__name__]
    monkeypatch.setattr(module, "run_tool_asset", observe_execute)
    monkeypatch.setattr(module, "read_guidebook_asset", observe_read)

    gate = await start_gate(None, manual=False)
    connect_originals(gate, originals)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            session.headers["Authorization"] = "Bearer " + welcome["token"]
            room = await create_room(owner, "개별 지급 시험실")
            thread = str(uuid4())
            first, second = (room, "alpha", thread), (room, "beta", thread)
            await post(owner, first, "개별 지급을 확인해요.")

            head = gate.journal.head
            assert await read_shelf(session, gate, first) == []
            assert await read_shelf(session, gate, second) == []
            originals.references[first] = frozenset({excluded, retained})
            originals.references[second] = frozenset({excluded, retained})
            first_cached = await read_shelf(session, gate, first)
            second_cached = await read_shelf(session, gate, second)
            assert first_cached == second_cached == items
            assert gate.journal.head == head and asset_accesses == []
            await use_shelf(owner, originals, first, first_cached, edition, expected)
            await use_shelf(owner, originals, second, second_cached, edition, expected)
            assert len(originals.uses) == 4
            assert asset_accesses == [excluded, retained, excluded, retained]

            head = gate.journal.head
            originals.references[first] -= {excluded}
            assert await read_shelf(session, gate, first) == [items[1]]
            assert await read_shelf(session, gate, second) == second_cached
            assert gate.journal.head == head and len(asset_accesses) == 4
            await use_shelf(owner, originals, first, first_cached[:1], None, [{"status": "denied"}])
            assert len(asset_accesses) == 4, "cached ID must not reach tool execution or guidebook reading"
            await use_shelf(owner, originals, first, first_cached[1:], edition, expected[1:])
            await use_shelf(owner, originals, second, second_cached, edition, expected)
            assert len(originals.uses) == 7
            assert asset_accesses[4:] == [retained, excluded, retained]
            assert [(use["request"]["employee_id"], use["item"]["id"]) for use in originals.uses[4:]] == [
                ("alpha", retained), ("beta", excluded), ("beta", retained),
            ]
            print(f"AT_RW_09K_P kind={kind} before=4 revoked-cached-id=0 "
                  "same-employee-other-item=1 other-employee-same-item=1 other-employee-other-item=1")
        finally:
            await gate.disconnect()
