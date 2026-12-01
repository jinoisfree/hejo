"""Agent management uses the authenticated gate and only the provisioner changes definitions."""
from uuid import uuid4
from types import SimpleNamespace

from aiohttp import ClientSession
import pytest

from gate.tests.agent_management_fixture import MODEL, Provisioner, install_roster_double
from gate.tests.support import airport, registered, gate, client, runner, wait_for_turns

FEATURES = ["rooms", "room_membership", "agent_management"]


async def request(client, ws, action, *, request_id=None, **fields):
    ref = request_id or str(uuid4())
    await ws.send_json({"v": 1, "type": "agent_manage", "id": ref, "action": action, **fields})
    frames = await client.until(ws, "agent_manage_result")
    assert frames[-1]["ref"] == ref
    return frames


@pytest.mark.asyncio
async def test_agent_and_question_features_share_history_welcome(gate, client):
    gate.server.room_membership_writes = True
    ws, welcome = await client.pair(
        since=0,
        features=FEATURES + ["question_opinion", "agent_cleanup", "agent_cleanup_pages", "history-v1"],
    )
    assert welcome["question_opinion"] is True
    assert set(welcome["features"]) == {"room_membership", "agent_management", "room_description_preserve"}
    assert welcome["history"]["through"] == welcome["head_seq"]
    assert (await request(client, ws, "inspect"))[-1]["status"] == "unsupported"
    await ws.close()

    legacy, welcome = await client.pair(features=["rooms"])
    assert "question_opinion" not in welcome and "features" not in welcome
    await legacy.close()


@pytest.mark.asyncio
async def test_public_agent_management_reports_missing_service(gate, client):
    # Neither a fake provisioner nor a second roster is present.
    assert gate.server.agent_management.service is None
    ws, welcome = await client.pair(features=FEATURES)
    assert "agent_management" in welcome["features"]
    assert welcome["employees"]
    assert (await request(client, ws, "inspect"))[-1]["status"] == "unsupported"
    reply = (await request(client, ws, "create", name="Fixture", brain=None))[-1]
    assert reply["status"] == "unsupported" and "profile" not in reply
    assert gate.journal.head == 0
    assert not gate.server.agent_management.audit.path.exists()


@pytest.mark.asyncio
async def test_agent_management_uses_authoritative_service_and_survives_retry(gate, client, runner, airport, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    fake = Provisioner(airport)
    install_roster_double(monkeypatch, lambda: fake.roster())
    gate.config.extra["room_membership_writes"] = True
    gate.server.room_membership_writes = True
    gate.server.agent_management.service = fake
    ws, welcome = await client.pair(features=FEATURES)
    token = welcome["token"]
    old, _ = await client.pair()
    assert (await request(client, old, "create", name="Fixture", brain=None))[-1]["status"] == "unsupported"
    opened = (await request(client, ws, "inspect"))[-1]["document"]
    assert opened["models"] == [MODEL] and opened["can_create"]
    assert next(entry for entry in opened["agents"] if entry["id"] == "alpha")["brain"] is None
    initial = fake.read()
    invalid = {**MODEL, "effort": "unsupported"}
    assert (await request(client, ws, "create", name="Fixture", brain=invalid))[-1]["status"] == "invalid_brain"
    assert fake.read() == initial


    edit = {"profile": "alpha", "revision": "1", "name": "Renamed", "brain": MODEL}
    frames = await request(client, ws, "edit", **edit)
    assert frames[-1]["status"] == "saved" and frames[-1]["profile"] == "alpha"
    assert any(item["id"] == "alpha" and item["name"] == "Renamed"
               for frame in frames if frame["type"] == "roster" for item in frame["employees"])
    assert (await request(client, ws, "edit", **edit))[-1]["status"] == "conflict"
    assert fake.read()["agents"]["alpha"]["brain"] == MODEL
    assert (await request(client, ws, "edit", **{**edit, "revision": "2", "brain": None}))[-1]["status"] == "saved"
    assert fake.read()["agents"]["alpha"]["brain"] is None

    request_id = str(uuid4())
    fake.interrupt_next = True
    assert (await request(client, ws, "create", request_id=request_id, name="Fixture", brain=MODEL))[-1]["status"] == "failed"
    await ws.close()
    await old.close()
    await gate.disconnect()
    assert await gate.connect()
    fake = Provisioner(airport)
    gate.server.agent_management.service = fake
    ws, _ = await client.open(token=token, features=FEATURES)
    frames = await request(client, ws, "create", request_id=request_id, name="Fixture", brain=MODEL)
    profile = frames[-1]["profile"]
    assert frames[-1]["status"] == "saved"
    assert any(item["id"] == profile for item in frames[0]["employees"])
    assert (await request(client, ws, "create", request_id=request_id, name="Fixture", brain=MODEL))[-1]["profile"] == profile
    assert (await request(client, ws, "create", request_id=request_id, name="Different", brain=MODEL))[-1]["status"] == "request_conflict"
    assert len(fake.read()["agents"]) == 3
    assert (await request(client, ws, "edit", profile=profile, revision="1", name="Fixture", brain=None))[-1]["status"] == "saved"
    assert fake.read()["agents"][profile]["brain"] is None

    await ws.send_json({"v": 1, "type": "room_save", "title": "Fixture", "members": [profile], "lead": profile})
    room = (await client.until(ws, "room"))[-1]["room"]["id"]
    await client.send(ws, room=room, employee=profile)
    await client.until(ws, "message")
    await wait_for_turns(runner, 1)
    assert runner.events[-1].source.profile == profile

    audit = gate.server.agent_management.audit.rows()
    assert any(item["action"] == "create" and item["outcome"] == "saved" and item["profile"] == profile for item in audit)
    assert all("brain" not in item and "name" not in item for item in audit)


@pytest.mark.asyncio
async def test_created_profile_is_pending_until_runtime_serves_it(gate, client, airport, monkeypatch):
    fake = Provisioner(airport)
    install_roster_double(monkeypatch, fake.roster)
    gate.server.agent_management.service = fake
    live = ["alpha", "beta", "default"]
    monkeypatch.setattr(gate, "gateway_runner", SimpleNamespace(config=None, served_profile_names=lambda: list(live)))
    ws, _ = await client.pair(features=FEATURES)
    request_id = str(uuid4())
    frames = await request(client, ws, "create", request_id=request_id, name="Fixture", brain=None)
    assert [frame["type"] for frame in frames] == ["agent_manage_result"]
    assert frames[-1]["status"] == "pending" and "profile" not in frames[-1]
    profile = fake.read()["receipts"][request_id]["reply"]["profile"]
    await ws.send_json({"v": 1, "type": "roster", "id": "fixture-check"})
    assert profile not in {item["id"] for item in (await client.read(ws))["employees"]}
    live.append(profile)
    assert (await request(client, ws, "create", request_id=request_id, name="Fixture", brain=None))[-1]["status"] == "saved"


@pytest.mark.asyncio
async def test_agent_commands_require_auth_before_mutation(gate, client, airport):
    fake = Provisioner(airport)
    gate.server.agent_management.service = fake
    initial = fake.read()
    url = f"http://127.0.0.1:{gate.server.port}/v1/ws"
    async with ClientSession(trust_env=False) as session:
        ws = await session.ws_connect(url)
        await ws.send_json({"v": 1, "type": "agent_manage", "id": str(uuid4()), "action": "create",
                            "name": "Fixture", "brain": None})
        assert (await ws.receive_json())["code"] == "hello_required"
    ws, welcome = await client.pair(features=FEATURES)
    gate.auth.revoke(welcome["device_id"])
    frames = await request(client, ws, "create", name="Fixture", brain=None)
    assert frames[-1]["status"] == "unauthorized"
    assert fake.read() == initial
