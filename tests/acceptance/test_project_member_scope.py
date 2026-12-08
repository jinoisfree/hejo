"""Project requests keep the member that the hub authenticated at admission."""
import asyncio
import json

import pytest

from gate.hub import HubLink
from gate.tests.support import wait_for_turns
from hub.server import Hub
from hub.state import PROJECT_CUTOVER
from test_hub import call, http, hub
from test_project_destination import PROJECT_LAYOUT, cutover, identifier, link, member, patch_layout

pytestmark = pytest.mark.asyncio

VERIFY = "/v1/gate/verify"
SCOPE_HEADER = "X-Hejo-Member-Scope"
DIRECT_FEATURES = ["rooms", "room_create_id", "project_direct_dm"]


def connect_hub(gate, airport, hub, key):
    config = airport / "hejo" / "hub.json"
    config.write_text(json.dumps({"url": f"http://127.0.0.1:{hub.port}", "gate_key": key}))
    config.chmod(0o600)
    gate.hub = HubLink(airport)


def allow_direct(airport):
    policy = airport / "owner" / "policy.yaml"
    policy.parent.mkdir(exist_ok=True)
    policy.write_text("routing:\n  project_direct_profiles: [beta]\n")


def direct_frame():
    ref = identifier()
    return {"v": 1, "type": "send", "id": ref, "client_msg_id": ref, "employee": "beta",
            "thread": identifier(), "text": "fixture direct request", "files": [], "project_direct_dm": True}


def recorded_scope(gate, message):
    record = next(row for row in gate.journal.records
                  if row["type"] == "message" and row["msg_id"] == message["msg_id"])
    assert record["_meta"]["project_direct_dm"] is True
    return record["_meta"].get("project_member_scope")


def assert_public(frame):
    serial = json.dumps(frame)
    assert "member_scope" not in serial and "_meta" not in frame


async def send_direct(client, ws, frame):
    await ws.send_json(frame)
    rows = await client.until(ws, "message")
    assert all(row["type"] != "error" for row in rows)
    result = rows[-1]
    assert result["client_msg_id"] == frame["client_msg_id"]
    assert_public(result)
    return result


def observed(gate, runner):
    return gate.journal.head, len(runner.events), len(runner.denied)


async def expect_candidates(gate, runner, message, expected=None):
    before = observed(gate, runner)
    if expected is None:
        with pytest.raises(ValueError, match="^project_direct_unavailable$"):
            await gate._project_destination_candidates(message["msg_id"])
    else:
        assert await gate._project_destination_candidates(message["msg_id"]) == expected
    assert observed(gate, runner) == before


async def scoped_http(http, hub, path, key, body):
    headers = {"Authorization": "Gate " + key, SCOPE_HEADER: "1"}
    async with http.post(f"http://127.0.0.1:{hub.port}{path}", headers=headers, json=body) as response:
        return response.status, await response.json()


async def test_member_scope_requires_negotiation_and_a_device_of_the_linked_member(hub, http):
    first, first_key = await member(http, hub, "fixture-scope-first")
    second, second_key = await member(http, hub, "fixture-scope-second")
    first_device, first_scope = hub.store.device(first)
    second_device, second_scope = hub.store.device(second)
    assert first_scope != second_scope
    room = identifier()
    initial = cutover(room, 0)
    rev = await patch_layout(http, hub, first, {PROJECT_CUTOVER: json.dumps(initial)})
    layout = {"rev": rev, "cutover": initial, "rooms": [room]}

    assert await call(http, hub, "POST", VERIFY, {"token": first}, gate=first_key) == (200, {"device_id": first_device})
    assert await call(http, hub, "POST", PROJECT_LAYOUT, {}, gate=first_key) == (200, layout)
    assert await scoped_http(http, hub, VERIFY, first_key, {"token": first}) == (
        200, {"device_id": first_device, "member_scope": first_scope})
    assert await scoped_http(http, hub, VERIFY, second_key, {"token": second}) == (
        200, {"device_id": second_device, "member_scope": second_scope})
    assert await scoped_http(http, hub, VERIFY, first_key, {"token": second}) == (401, {"error": "unknown"})
    assert await scoped_http(http, hub, PROJECT_LAYOUT, first_key, {}) == (200, {**layout, "member_scope": first_scope})

    replacement = await link(http, hub, "fixture-scope-first")
    assert await scoped_http(http, hub, VERIFY, first_key, {"token": first}) == (401, {"error": "unknown_gate"})
    assert await scoped_http(http, hub, VERIFY, replacement, {"token": first}) == (
        200, {"device_id": first_device, "member_scope": first_scope})
    assert await scoped_http(http, hub, PROJECT_LAYOUT, replacement, {}) == (200, {**layout, "member_scope": first_scope})


async def test_direct_scope_survives_restart_and_key_rotation_but_not_member_relink(
        gate, client, runner, airport, hub, http, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    allow_direct(airport)
    first, first_key = await member(http, hub, "fixture-scope-origin")
    second, second_key = await member(http, hub, "fixture-scope-other")
    first_scope = hub.store.device(first)[1]
    second_scope = hub.store.device(second)[1]
    connect_hub(gate, airport, hub, first_key)

    ws, welcome = await client.open(token=first, features=DIRECT_FEATURES)
    assert welcome["type"] == "welcome"
    assert_public(welcome)
    room = identifier()
    await ws.send_json({"v": 1, "type": "room_save", "create_id": room, "title": "fixture shared room ID",
                        "members": ["alpha", "beta"], "lead": "alpha"})
    assert (await client.read(ws))["room"]["id"] == room
    # Both members' independent layouts deliberately permit the same room UUID.
    initial = {PROJECT_CUTOVER: json.dumps(cutover(room, 0))}
    first_rev = await patch_layout(http, hub, first, initial)
    second_rev = await patch_layout(http, hub, second, initial)
    frame = direct_frame()
    request = await send_direct(client, ws, frame)
    await wait_for_turns(runner, 1)
    assert_public(runner.events[0].raw_message)
    assert recorded_scope(gate, request) == first_scope
    await expect_candidates(gate, runner, request, {"rev": first_rev, "rooms": {room: []}})

    before = observed(gate, runner)
    forged_scope = {**direct_frame(), "member_scope": second_scope}
    await ws.send_json(forged_scope)
    assert (await client.until(ws, "error"))[-1] == {
        "v": 1, "type": "error", "ref": forged_scope["id"], "code": "invalid_frame",
    }
    assert observed(gate, runner) == before
    await ws.close()

    replacement = await link(http, hub, "fixture-scope-origin")
    connect_hub(gate, airport, hub, replacement)
    await gate.disconnect()
    assert await gate.connect()
    ws, welcome = await client.open(token=first, features=DIRECT_FEATURES, since=0)
    assert_public(welcome)
    replay = await client.until(ws, "sync_done")
    assert request in replay
    for row in replay:
        assert_public(row)
    assert recorded_scope(gate, request) == first_scope
    await expect_candidates(gate, runner, request, {"rev": first_rev, "rooms": {room: []}})
    before = observed(gate, runner)
    assert await send_direct(client, ws, frame) == request
    assert observed(gate, runner) == before
    await ws.close()

    connect_hub(gate, airport, hub, second_key)
    await gate.disconnect()
    assert await gate.connect()
    ws, denied = await client.open(token=first, features=DIRECT_FEATURES)
    assert denied == {"v": 1, "type": "auth_rejected", "reason": "unknown"}
    await ws.close()
    ws, welcome = await client.open(token=second, features=DIRECT_FEATURES)
    assert welcome["type"] == "welcome"
    assert_public(welcome)
    await expect_candidates(gate, runner, request)

    # The previous public deduplication receipt remains the same and cannot rebind the request.
    before = observed(gate, runner)
    assert await send_direct(client, ws, frame) == request
    assert observed(gate, runner) == before
    assert recorded_scope(gate, request) == first_scope
    await expect_candidates(gate, runner, request)
    second_request = await send_direct(client, ws, direct_frame())
    await wait_for_turns(runner, 2)
    assert recorded_scope(gate, second_request) == second_scope
    await expect_candidates(gate, runner, second_request, {"rev": second_rev, "rooms": {room: []}})
    assert len(runner.events) == 2
    assert not any(row.get("role") == "employee" for row in gate.journal.records)
    await ws.close()


class UnscopedHub(Hub):
    """Exercise the pre-scope responses using the actual hub's authentication and state."""
    @staticmethod
    def unscoped(request):
        return request.clone(headers={key: value for key, value in request.headers.items()
                                      if key.lower() != SCOPE_HEADER.lower()})

    async def verify(self, request):
        return await super().verify(self.unscoped(request))

    async def project_layout(self, request):
        return await super().project_layout(self.unscoped(request))


async def test_legacy_and_paired_requests_remain_unscoped_after_live_revalidation_and_upgrade(
        gate, client, runner, airport, hub, http, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    allow_direct(airport)
    token, key = await member(http, hub, "fixture-scope-upgrade")
    scope = hub.store.device(token)[1]
    rev = await patch_layout(http, hub, token, {PROJECT_CUTOVER: json.dumps(cutover(identifier(), 0))})
    connect_hub(gate, airport, hub, key)
    ws, welcome = await client.open(token=token, features=DIRECT_FEATURES)
    assert_public(welcome)
    scoped = await send_direct(client, ws, direct_frame())
    await wait_for_turns(runner, 1)
    assert recorded_scope(gate, scoped) == scope
    await expect_candidates(gate, runner, scoped, {"rev": rev, "rooms": {}})
    await ws.close()

    legacy = UnscopedHub(hub.home)
    await legacy.start(["127.0.0.1"], 0)
    try:
        connect_hub(gate, airport, legacy, key)
        assert "member_scope" not in await gate.hub.project_layout(include_member_scope=True)
        await expect_candidates(gate, runner, scoped)
        old, welcome = await client.open(token=token, features=DIRECT_FEATURES)
        assert_public(welcome)
        old_frame = direct_frame()
        old_request = await send_direct(client, old, old_frame)
        paired, welcome = await client.pair(features=DIRECT_FEATURES)
        pair_token = welcome["token"]
        assert_public(welcome)
        paired_request = await send_direct(client, paired, direct_frame())
        await wait_for_turns(runner, 3)
        assert recorded_scope(gate, old_request) is None
        assert recorded_scope(gate, paired_request) is None

        # Allow the actual maintenance loop to verify the old connection using the newer hub.
        # Its connection proof remains fixed until it reconnects.
        connect_hub(gate, airport, hub, key)
        checked = asyncio.Event()
        verify = gate.hub.verify

        async def observe_verify(token, **options):
            result = await verify(token, **options)
            if options.get("allow_cached"):
                checked.set()
            return result

        with monkeypatch.context() as patch:
            patch.setattr(gate.hub, "verify", observe_verify)
            await asyncio.wait_for(checked.wait(), 35)
        ping = (await client.until(old, "ping"))[-1]
        assert ping["type"] == "ping"
        await old.send_json({"v": 1, "type": "pong"})
        after_revalidation = await send_direct(client, old, direct_frame())
        await wait_for_turns(runner, 4)
        assert recorded_scope(gate, after_revalidation) is None
        for request in (old_request, paired_request, after_revalidation):
            await expect_candidates(gate, runner, request)
        await old.close()
        await paired.close()

        await gate.disconnect()
        assert await gate.connect()
        current, welcome = await client.open(token=token, features=DIRECT_FEATURES, since=0)
        replay = await client.until(current, "sync_done")
        for row in [welcome, *replay]:
            assert_public(row)
        assert old_request in replay and paired_request in replay
        for request in (old_request, paired_request, after_revalidation):
            assert recorded_scope(gate, request) is None
            await expect_candidates(gate, runner, request)
        await expect_candidates(gate, runner, scoped, {"rev": rev, "rooms": {}})
        before = observed(gate, runner)
        assert await send_direct(client, current, old_frame) == old_request
        assert observed(gate, runner) == before and recorded_scope(gate, old_request) is None
        modern = await send_direct(client, current, direct_frame())
        await current.close()

        paired, welcome = await client.open(token=pair_token, features=DIRECT_FEATURES)
        assert welcome["type"] == "welcome"
        assert_public(welcome)
        reopened_pair_request = await send_direct(client, paired, direct_frame())
        await wait_for_turns(runner, 6)
        assert recorded_scope(gate, modern) == scope
        assert recorded_scope(gate, reopened_pair_request) is None
        await expect_candidates(gate, runner, modern, {"rev": rev, "rooms": {}})
        await expect_candidates(gate, runner, reopened_pair_request)
        assert len(runner.events) == 6
        assert not any(row.get("role") == "employee" for row in gate.journal.records)
        await paired.close()
    finally:
        await legacy.stop()
