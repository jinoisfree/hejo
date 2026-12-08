"""AC-PD-03D·03E·03F·03G gate side (B 화면). Temporary homes, invented names and fake services only.

03D: the read-only brain document reaches only negotiated connections; writes are not on this door.
03E: every `$ref` of the wire schema resolves (the shelf document and all its parts are present).
03F: room_save refuses one member, a repeated member and a lead outside the members, leaving the room
     record unchanged; the saved room role is put first in the next employee turn's channel context.
03G: the gate lists no room permission, delegation or room shelf (pins) route.
"""
import copy
import json
import uuid

import pytest
from jsonschema import Draft202012Validator

from gate.server import SCHEMA
from gate.tests.support import airport, registered, gate, client, runner, wait_for_turns

MODEL = {"provider": "fake-provider", "model": "fake-model-1", "effort": "high"}


def refs(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref":
                yield value
            else:
                yield from refs(value)
    elif isinstance(node, list):
        for value in node:
            yield from refs(value)


def test_03e_every_schema_reference_resolves():
    found = set(refs(SCHEMA))
    assert "#/$defs/shelf_document" in found and "#/$defs/agent_management_document" in found
    for ref in found:
        assert ref.startswith("#/"), ref
        node = SCHEMA
        for part in ref[2:].split("/"):
            node = node[part]
        assert isinstance(node, dict), ref
    for name in ("shelf_cell", "shelf_tool", "shelf_toolset", "shelf_guidebook", "shelf_employee",
                 "shelf_described", "shelf_id", "agent_brain"):
        assert name in SCHEMA["$defs"], name
    # The room shelf, pins and permission definitions of the public line are not part of this wire.
    for name in SCHEMA["$defs"]:
        assert not name.startswith(("room_shelf", "room_pin", "room_permission", "room_policy", "room_delegation")), name
    Draft202012Validator.check_schema(SCHEMA)


class FakeBrains:
    """Stands in for the provisioner's snapshot (대역). Nothing is written."""
    def __init__(self, document):
        self.document = document
        self.calls = 0

    def snapshot(self):
        self.calls += 1
        return copy.deepcopy(self.document)


async def inspect(client, ws, ref=None):
    ref = ref or str(uuid.uuid4())
    await ws.send_json({"v": 1, "type": "agent_manage", "id": ref, "action": "inspect"})
    frames = await client.until(ws, "agent_manage_result")
    assert frames[-1]["ref"] == ref
    return frames[-1]


@pytest.mark.asyncio
async def test_03d_brain_read_is_negotiated_read_only_and_filtered(gate, client):
    ws, welcome = await client.pair(features=["rooms", "agent_management"])
    assert welcome["agent_management"] is True
    # No provisioner on this airport: the app shows "미확인".
    assert gate.server.agent_management.service is None
    missing = str(uuid.uuid4())
    assert (await inspect(client, ws, missing)) == {"v": 1, "type": "agent_manage_result", "ref": missing,
                                                    "status": "unsupported"}

    served = [employee["id"] for employee in gate.employees()]
    assert served
    document = {"can_create": False, "models": [MODEL], "agents": [
        {"id": served[0], "revision": "1", "brain": MODEL},
        {"id": "not-served", "revision": "1", "brain": MODEL},
    ] + [{"id": other, "revision": "1", "brain": None} for other in served[1:]]}
    fake = FakeBrains(document)
    gate.server.agent_management.service = fake
    ready = await inspect(client, ws)
    assert ready["status"] == "ready"
    ids = [entry["id"] for entry in ready["document"]["agents"]]
    assert "not-served" not in ids and ids[0] == served[0]
    assert ready["document"]["agents"][0]["brain"] == MODEL

    fake.document = {"agents": "broken"}
    assert (await inspect(client, ws))["status"] == "failed"

    # Writes are not part of this door: the wire refuses them before any service is called.
    calls = fake.calls
    write = str(uuid.uuid4())
    await ws.send_json({"v": 1, "type": "agent_manage", "id": write, "action": "create", "name": "x", "brain": None})
    frame = await client.read(ws)
    assert frame["type"] == "error" and frame["code"] == "invalid_frame" and frame["ref"] == write
    assert fake.calls == calls

    # An app that did not ask for the feature keeps the old answer.
    old, old_welcome = await client.open(token=welcome["token"], features=["rooms"])
    assert "agent_management" not in old_welcome
    stale = str(uuid.uuid4())
    await old.send_json({"v": 1, "type": "agent_manage", "id": stale, "action": "inspect"})
    assert (await client.read(old)) == {"v": 1, "type": "error", "code": "unexpected_frame", "ref": stale}
    assert fake.calls == calls
    assert gate.journal.head == 0


def room_state(gate, room):
    record = gate.journal.rooms[room]
    return gate.journal.head, record["members"], record["lead"], record["description"], record["title"]


async def make_room(client, ws, members, lead):
    await ws.send_json({"v": 1, "type": "room_save", "title": "시험 프로젝트", "description": "",
                        "members": members, "lead": lead})
    frame = await client.read(ws)
    assert frame["type"] == "room"
    return frame["room"]["id"]


@pytest.mark.asyncio
async def test_03f_invalid_project_settings_are_refused_and_change_nothing(gate, client):
    served = [employee["id"] for employee in gate.employees()]
    assert len(served) >= 3, served
    first, second, outside = served[:3]
    ws, _ = await client.pair(features=["rooms"])
    room = await make_room(client, ws, [first, second], second)
    before = room_state(gate, room)
    attempts = {
        "one_member": dict(members=[first], lead=first),
        "duplicate_member": dict(members=[first, first], lead=first),
        "lead_outside": dict(members=[first, second], lead=outside),
    }
    observed = {}
    for name, fields in attempts.items():
        await ws.send_json({"v": 1, "type": "room_save", "id": room, "title": "시험 프로젝트",
                            "description": "바뀌면 안 되는 지침", **fields})
        frame = await client.read(ws)
        assert frame["type"] == "error" and frame["ref"] == room, (name, frame)
        observed[name] = frame["code"]
        assert room_state(gate, room) == before, name
    # Each attempt is refused on its own; the wire schema or the room rule names the reason.
    assert set(observed) == set(attempts) and set(observed.values()) <= {"invalid_room", "invalid_frame"}
    assert observed["lead_outside"] == "invalid_room"
    print("PD03F_GATE_REJECTIONS", json.dumps(observed, sort_keys=True))


@pytest.mark.asyncio
async def test_03f_room_role_leads_the_next_turn_context_and_disappears_when_empty(gate, client, runner, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    served = [employee["id"] for employee in gate.employees()]
    first, second = served[:2]
    ws, _ = await client.pair(features=["rooms"])
    room = await make_room(client, ws, [first, second], second)
    await ws.send_json({"v": 1, "type": "room_save", "id": room, "title": "시험 프로젝트",
                        "description": "가짜 지침: 결과는 표로 정리", "members": [first, second], "lead": first})
    saved = await client.read(ws)
    assert saved["type"] == "room" and saved["room"]["description"] == "가짜 지침: 결과는 표로 정리"
    assert room_state(gate, room)[1:4] == ([first, second], first, "가짜 지침: 결과는 표로 정리")

    thread = str(uuid.uuid4())
    await client.send(ws, thread=thread, room=room, employee=first, text="첫 요청")
    await wait_for_turns(runner, 1)
    event = runner.events[-1]
    assert event.channel_context == "[방 역할]\n가짜 지침: 결과는 표로 정리"
    assert event.text.endswith("첫 요청")

    await ws.send_json({"v": 1, "type": "room_save", "id": room, "title": "시험 프로젝트",
                        "description": "   ", "members": [first, second], "lead": first})
    assert (await client.until(ws, "room"))[-1]["room"]["description"] == "   "
    await client.send(ws, thread=thread, room=room, employee=first, text="둘째 요청")
    await wait_for_turns(runner, 2)
    assert runner.events[-1].channel_context is None
    assert "[방 역할]" not in runner.events[-1].text


@pytest.mark.asyncio
async def test_03f_room_role_keeps_the_restored_dm_context_rule(gate, client, runner, monkeypatch):
    """Direct chats have no room role; their restored thread context is unchanged."""
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    ws, _ = await client.pair(features=["rooms"])
    await client.send(ws, text="DM 요청")
    await wait_for_turns(runner, 1)
    assert runner.events[-1].channel_context is None or not runner.events[-1].channel_context.startswith("[방 역할]")


def test_03g_gate_routes_have_no_room_permission_delegation_or_shelf_pins():
    import inspect as source_inspect
    from gate import server
    text = source_inspect.getsource(server.GateServer.start)
    for forbidden in ("permission", "delegation", "/shelf", "pins", "catalog"):
        assert forbidden not in text, forbidden
