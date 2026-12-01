"""Real door, journal, profiles and files with an isolated provisioner double."""
import asyncio
import json
import sqlite3
from threading import Event
from uuid import UUID, uuid4

from aiohttp import ClientSession
import pytest

from gate.tests.agent_management_fixture import Provisioner, install_roster_double
from gate.tests.support import airport, registered, gate, client, runner, wait_for_turns
from gate.tests.test_agent_management import request


FEATURES = ["rooms", "room_membership", "agent_management", "agent_cleanup"]


@pytest.fixture
def provisioner(gate, airport, monkeypatch):
    service = Provisioner(airport)
    install_roster_double(monkeypatch, service.roster)
    gate.server.agent_management.service = service
    gate.config.extra["agent_deletion_writes"] = True
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    return service


def personal_data(airport, profile):
    root = airport / "profiles" / profile
    with sqlite3.connect(root / "state.db") as database:
        database.execute("create table if not exists fixture_memory (value text)")
        database.execute("insert into fixture_memory values ('personal fixture')")
    (root / "memory.txt").write_text("personal fixture")
    return root


@pytest.mark.asyncio
async def test_protected_and_unsupported_deletions_write_nothing(gate, client, runner, provisioner):
    ws, welcome = await client.pair(features=FEATURES)
    before = provisioner.read()
    head = gate.journal.head
    for mode in ("preserve", "permanent"):
        blocked = (await request(client, ws, "delete", profile="default", revision="1", mode=mode))[-1]
        assert blocked["status"] == "protected_profile"
    gate.server.agent_management.service = None
    assert (await request(client, ws, "delete", profile="alpha", revision="1", mode="permanent"))[-1]["status"] == "unsupported"
    assert provisioner.read() == before
    assert gate.journal.head == head
    assert not gate.server.agent_deletion.directory.exists()
    assert not gate.server.agent_management.audit.path.exists()
    await client.send(ws, employee="alpha")
    await wait_for_turns(runner, 1)
    assert runner.events[-1].source.profile == "alpha"


@pytest.mark.asyncio
async def test_permanent_deletion_rejects_unsafe_pending_path(gate, client, airport, provisioner, tmp_path):
    root = personal_data(airport, "alpha")
    ws, _ = await client.pair(features=FEATURES)
    outside = tmp_path / "unrelated"
    outside.mkdir()
    marker = outside / "fixture.txt"
    marker.write_bytes(b"fixture")
    pending = gate.files.root / ".pending"
    pending.mkdir()
    (pending / "alpha").symlink_to(outside, target_is_directory=True)
    result = (await request(client, ws, "delete", profile="alpha", revision="1", mode="permanent"))[-1]
    assert result["status"] == "failed"
    assert marker.read_bytes() == b"fixture" and root.exists()
    assert "alpha" in provisioner.read()["agents"]
    assert not gate.server.agent_deletion.directory.exists()


@pytest.mark.asyncio
async def test_preserved_deletion_resumes_after_quiescence(gate, client, airport, provisioner, monkeypatch):
    root = personal_data(airport, "alpha")
    before = (root / "state.db").read_bytes()
    ws, welcome = await client.pair(features=FEATURES)
    source = await gate.send("alpha", "kept fixture")
    await client.until(ws, "message")
    room = {"id": str(uuid4()), "title": "Fixture group", "description": "", "members": ["alpha", "beta"],
            "lead": "alpha", "archived": False, "picture": None}
    await gate.journal.append({"v": 1, "type": "room", "room": room})
    solo = {**room, "id": str(uuid4()), "members": ["alpha"]}
    await gate.journal.append({"v": 1, "type": "room", "room": solo})
    stopping, release = Event(), Event()

    def unconfirmed_stop(**_intent):
        stopping.set()
        assert release.wait(3)
        return "pending"

    monkeypatch.setattr(provisioner, "quiesce", unconfirmed_stop)
    ref = str(uuid4())
    payload = {"profile": "alpha", "revision": "1", "mode": "preserve"}
    deletion = asyncio.create_task(request(client, ws, "delete", request_id=ref, **payload))
    try:
        assert await asyncio.to_thread(stopping.wait, 3)
        assert not (await asyncio.wait_for(gate.send("alpha", "late fixture"), 1)).success
    finally:
        release.set()
    assert (await deletion)[-1]["status"] == "pending"
    assert gate.journal.rooms[room["id"]]["members"] == ["alpha", "beta"]
    assert (await request(client, ws, "delete", request_id=ref, **{**payload, "mode": "permanent"}))[-1]["status"] == "request_conflict"
    await ws.close()
    await gate.disconnect()
    assert await gate.connect()
    gate.server.agent_management.service = Provisioner(airport)
    async with asyncio.timeout(4):
        while gate.server.agent_deletion.receipts[ref]["phase"] != "done":
            await asyncio.sleep(0.02)
    ws, opened = await client.open(token=welcome["token"], features=FEATURES)
    assert "alpha" not in {entry["id"] for entry in opened["employees"]}
    assert (await request(client, ws, "delete", request_id=ref, **payload))[-1]["status"] == "removed"
    assert gate.journal.rooms[room["id"]]["lead"] == "beta"
    archived = gate.journal.rooms[solo["id"]]
    assert archived["archived"] and archived["members"] == [] and archived["lead"] is None
    assert next(item for item in opened["rooms"] if item["id"] == solo["id"]) == {
        **archived, "revision": gate.journal.room_revisions[solo["id"]],
    }
    assert (root / "gateway.parked").exists() and (root / "state.db").read_bytes() == before
    assert (root / "memory.txt").read_text() == "personal fixture"
    assert gate.journal.message(source.message_id)["text"] == "kept fixture"
    head = gate.journal.head
    assert (await request(client, ws, "delete", request_id=ref, **payload))[-1]["status"] == "removed"
    assert gate.journal.head == head and gate.server.agent_deletion.generation == 0
    same_name = (await request(client, ws, "create", name="alpha", brain=None))[-1]
    assert same_name["status"] == "saved" and same_name["profile"] != "alpha"
    assert gate.journal.message(source.message_id)["employee"] == "alpha"
    assert not (airport / "profiles" / same_name["profile"] / "memory.txt").exists()
    await ws.close()
    await gate.disconnect()
    assert await gate.connect()
    replay, reopened = await client.open(token=welcome["token"], features=FEATURES, since=0)
    frames = await client.until(replay, "sync_done")
    assert gate.journal.head == reopened["head_seq"] == frames[-1]["through"] == head
    assert [frame["room"] for frame in frames
            if frame["type"] == "room" and frame["room"]["id"] == solo["id"]] == [solo, archived]


@pytest.mark.asyncio
async def test_permanent_deletion_recovers_second_month_and_preserves_shared_files(gate, client, airport, provisioner, monkeypatch):
    from gate import journal as journal_module

    alpha = personal_data(airport, "alpha")
    beta = personal_data(airport, "beta")
    beta_hash_source = (beta / "state.db").read_bytes()
    ws, welcome = await client.pair(features=FEATURES)
    other, offline = await client.pair(features=FEATURES)
    room_id, thread = str(uuid4()), str(uuid4())
    room = {"id": room_id, "title": "Fixture", "description": "", "members": ["alpha", "beta"],
            "lead": "alpha", "archived": False, "picture": None}
    await gate.journal.append({"v": 1, "type": "room", "room": room})
    asset = airport / "fixture.txt"
    asset.write_bytes(b"fixture")
    dm = await gate.send_document("alpha", str(asset), caption="private fixture")
    extra = await gate.send_document("alpha", str(asset), caption="private share")
    shared_reference = gate.journal.message(extra.message_id)
    shared = await gate.send("room:" + room_id, "shared fixture", metadata={
        "hermes_profile": "alpha", "thread_id": thread, "_hejo_files": shared_reference["files"],
        "_hejo_file_registration": shared_reference["_meta"]["files"]})
    deleted_file = gate.journal.message(dm.message_id)["files"][0]["file_id"]
    retained_file = shared_reference["files"][0]["file_id"]
    await gate.edit_message("alpha", dm.message_id, "private edit", finalize=True)
    await gate.journal.append({"v": 1, "type": "state", "msg_id": dm.message_id, "reply_state": "asked"})
    another = await gate.send("beta", "different profile")
    records = list(gate.journal.records)
    original_shared = gate.journal.message(shared.message_id)
    original_beta = gate.journal.message(another.message_id)

    # Arrange the already recorded fixture rows across two months without changing their seq.
    current, = list(gate.journal.path.glob("????-??.jsonl"))
    current.unlink()
    for month, subset in (("2026-01", records[:4]), ("2026-02", records[4:])):
        (gate.journal.path / (month + ".jsonl")).write_text("".join(json.dumps(row) + "\n" for row in subset))
    gate.journal._recover()
    # A transport may have queued old records before this test sent the management command.
    ref = str(uuid4())
    payload = {"profile": "alpha", "revision": "1", "mode": "permanent"}
    provisioner.purge_ready = False
    assert (await request(client, ws, "delete", request_id=ref, **payload))[-1]["status"] == "pending"
    assert gate.journal.message(dm.message_id) is not None and alpha.exists()
    provisioner.purge_ready = True

    write = journal_module.atomic_write
    completed = []
    def interrupted(path, data):
        if path.name == "2026-02.jsonl":
            raise OSError("fixture interrupted")
        write(path, data)
        if path.name == "2026-01.jsonl":
            completed.append(path.name)

    with monkeypatch.context() as failure:
        failure.setattr(journal_module, "atomic_write", interrupted)
        assert (await request(client, ws, "delete", request_id=ref, **payload))[-1]["status"] == "pending"
    assert completed == ["2026-01.jsonl"] and gate.server.agent_deletion.history_locked
    assert "private fixture" not in (gate.journal.path / "2026-01.jsonl").read_text()
    assert not alpha.exists() and (beta / "state.db").read_bytes() == beta_hash_source

    await ws.close()
    await other.close()
    await gate.disconnect()
    assert await gate.connect()
    gate.server.agent_management.service = Provisioner(airport)
    assert gate.server.agent_deletion.generation == 1
    assert not gate.server.agent_deletion.history_locked
    assert gate.journal.message(dm.message_id) is None and gate.journal.message(extra.message_id) is None
    assert gate.journal.message(shared.message_id) == original_shared
    assert gate.journal.message(another.message_id) == original_beta
    assert not (gate.files.root / deleted_file).exists()
    for month in gate.journal.path.glob("????-??.jsonl"):
        assert "private " not in month.read_text()
    async with ClientSession(trust_env=False) as http:
        url = f"http://127.0.0.1:{gate.server.port}/v1/files/alpha/{retained_file}"
        async with http.get(url, headers={"Authorization": "Bearer " + offline["token"]}) as response:
            assert response.status == 200 and await response.read() == b"fixture"

    head = gate.journal.head
    assert [row["seq"] for row in gate.journal.page(0)] == list(range(1, head + 1))
    legacy, rejected = await client.open(token=offline["token"], features=["rooms", "room_membership"], since=head)
    assert rejected["code"] == "update_required"
    await legacy.close()
    new, reopened = await client.open(token=offline["token"], features=FEATURES, since=head)
    assert reopened["cleanup_generation"] == 1 and reopened["purged_profiles"] == ["alpha"]
    replay = await client.until(new, "sync_done")
    assert replay[0]["seq"] == 1 and replay[-1]["through"] == head
    retry, _ = await client.open(token=welcome["token"], features=FEATURES, cleanup_generation=1)
    assert (await request(client, retry, "delete", request_id=ref, **payload))[-1]["status"] == "removed"
    assert gate.journal.head == head
    assert (await gate.journal.append({"v": 1, "type": "delete", "msg_id": "fixture-next"}))["seq"] == head + 1


@pytest.mark.asyncio
async def test_linked_hub_blocks_offline_updates_until_device_ack(gate, client, airport, provisioner, tmp_path):
    from gate.hub import HubLink
    from hub.server import Hub

    hub = Hub(tmp_path / "fixture-hub")
    await hub.start(["127.0.0.1"], 0)
    try:
        first = hub.store.signup("fixture-owner", "fixture password", "fixture one")["token"]
        second = hub.store.login("fixture-owner", "fixture password", "fixture two")["token"]
        separate = hub.store.signup("fixture-other", "fixture password", "fixture elsewhere")["token"]
        key = hub.store.link("fixture-owner", "fixture password")
        config = airport / "hejo" / "hub.json"
        config.write_text(json.dumps({"url": f"http://127.0.0.1:{hub.port}", "gate_key": key}))
        gate.hub = HubLink(airport)
        ws, _ = await client.open(token=first, features=FEATURES)
        _, offline = await client.open(token=second, features=FEATURES)
        direct = await gate.send("alpha", "fixture private")
        await client.until(ws, "message")
        retained = await gate.send("beta", "fixture retained schedule")
        await client.until(ws, "message")
        personal_data(airport, "alpha")
        entry = lambda value: {"v": value, "at": 1, "dev": "fixture"}
        old = {"read:alpha": entry("1"), "read:beta": entry("2"),
               "confirm:" + direct.message_id: entry("1"),
               "defer:" + direct.message_id: entry("1"),
               "remind:" + direct.message_id: entry("100"),
               "defer:" + retained.message_id: entry("1"),
               "remind:" + retained.message_id: entry("200"),
               "layout:home": entry('{"members":["alpha","beta"],"recipient":"alpha","muted":true}')}
        api = f"http://127.0.0.1:{hub.port}/v1/me/state"
        async with ClientSession(trust_env=False) as http:
            async def patch(token, items, generation=None):
                headers = {"Authorization": "Bearer " + token, "X-Hejo-State-Defer": "1"}
                if generation is not None:
                    headers["X-Hejo-Cleanup"] = str(generation)
                async with http.patch(api, headers=headers, json={"items": items}) as response:
                    return response.status, await response.json()
            assert (await patch(first, old))[0] == 200
            assert (await patch(separate, old))[0] == 200
            _, other_member = hub.store.device(separate)
            with hub.state.locked(other_member) as path:
                other_bytes = path.read_bytes()
            assert (await request(client, ws, "delete", profile="alpha", revision="1", mode="permanent"))[-1]["status"] == "removed"
            assert (await patch(second, old))[0] == 409
            assert (await patch(second, old, 1))[0] == 409
            replay, resumed = await client.open(token=second, features=FEATURES, since=offline["head_seq"])
            assert resumed["cleanup_generation"] == 1
            await client.until(replay, "sync_done")
            await replay.send_json({"v": 1, "type": "cleanup_ack", "generation": 1})
            # The following command on the same socket cannot pass the acknowledgement.
            await replay.send_json({"v": 1, "type": "roster", "id": "fixture-check"})
            await client.until(replay, "roster")
            more = {**old, "read:beta": entry("3")}
            status, updated = await patch(second, more, 1)
            assert status == 200
            assert set(updated["items"]) == {
                "read:beta", "layout:home", "defer:" + retained.message_id, "remind:" + retained.message_id,
            }
            assert updated["items"]["read:beta"]["v"] == "3"
            assert json.loads(updated["items"]["layout:home"]["v"]) == {"members": ["beta"], "muted": True}
            with hub.state.locked(other_member) as path:
                assert path.read_bytes() == other_bytes
    finally:
        await hub.stop()


@pytest.mark.parametrize("phase", ["stopping", "rooms", "purging", "history"])
@pytest.mark.asyncio
async def test_approved_deletion_recovers_without_requesting_device(phase, gate, client, airport, provisioner, monkeypatch):
    from gate.agent_deletion import AgentDeletion

    root = personal_data(airport, "alpha")
    other = personal_data(airport, "beta")
    kept = (other / "state.db").read_bytes()
    source = await gate.send("alpha", "fixture private")
    room = dict(id=str(uuid4()), title="Fixture shared", description="", members=["alpha", "beta"],
                lead="alpha", archived=False, picture=None)
    await gate.journal.append({"v": 1, "type": "room", "room": room})
    ws, owner = await client.pair(features=FEATURES)
    unrelated, survivor = await client.pair(features=FEATURES)
    payload = {"profile": "alpha", "revision": "1", "mode": "permanent"}
    ref = str(uuid4())
    with monkeypatch.context() as failure:
        if phase == "stopping":
            provisioner.stop_ready = False
        elif phase == "rooms":
            async def unavailable(_frame):
                raise OSError("fixture room write interrupted")
            failure.setattr(gate.journal, "append", unavailable)
        elif phase == "purging":
            provisioner.purge_ready = False
        else:
            def unavailable(_self, _ref, _receipt):
                raise OSError("fixture history interrupted")
            failure.setattr(AgentDeletion, "finish_history", unavailable)
        assert (await request(client, ws, "delete", request_id=ref, **payload))[-1]["status"] == "pending"
        assert gate.server.agent_deletion.receipts[ref]["phase"] == phase
        if phase != "history":
            assert (await request(client, unrelated, "delete", request_id=ref, **payload))[-1]["status"] == "request_conflict"
        gate.auth.revoke(owner["device_id"])
        await ws.close()
        await unrelated.close()
        await gate.disconnect()

    # Disabling new writes does not cancel an already authorized receipt.
    gate.config.extra["agent_deletion_writes"] = False
    assert await gate.connect()
    worker = gate.server.agent_deletion
    if phase != "history":
        assert worker.receipts[ref]["phase"] == phase
        assert gate.server.agent_management.service is None
        # Give the recovery task a turn with the owner service still unavailable.
        await asyncio.sleep(0)
        fresh, _ = await client.open(token=survivor["token"], features=FEATURES)
        assert (await request(client, fresh, "delete", request_id=ref,
                              **{**payload, "profile": "beta"}))[-1]["status"] == "request_conflict"
        assert (await request(client, fresh, "delete", profile="beta", revision="1", mode="permanent"))[-1]["status"] == "unsupported"
        await fresh.close()
        gate.server.agent_management.service = Provisioner(airport)
    async with asyncio.timeout(6):
        while worker.receipts[ref]["phase"] != "done":
            await asyncio.sleep(0.02)
    assert worker.generation == 1
    assert not root.exists() and gate.journal.message(source.message_id) is None
    assert gate.journal.rooms[room["id"]]["lead"] == "beta"
    assert (other / "state.db").read_bytes() == kept

    head = gate.journal.head
    await gate.disconnect()
    assert await gate.connect()
    assert gate.journal.head == head and gate.server.agent_deletion.generation == 1
    gate.config.extra["agent_deletion_writes"] = True
    gate.server.agent_management.service = Provisioner(airport)
    denied, rejection = await client.open(token=owner["token"], features=FEATURES, cleanup_generation=1)
    assert rejection["type"] == "auth_rejected"
    await denied.close()
    fresh, _ = await client.open(token=survivor["token"], features=FEATURES, cleanup_generation=1)
    assert (await request(client, fresh, "delete", profile="beta", revision="1", mode="permanent"))[-1]["status"] == "removed"
    assert gate.server.agent_deletion.generation == 2 and not other.exists()


@pytest.mark.asyncio
async def test_large_deletions_page_hub_and_offline_replay(gate, client, airport, provisioner, tmp_path, monkeypatch):
    from gate.hub import HubLink
    from gate.server import LIMITS
    from hub.server import Hub

    size = 14_000
    profiles = ["alpha", "beta"]
    ids = [str(UUID(int=n)) for n in range(1, size * len(profiles) + 1)]
    assert len(json.dumps(ids[:size]).encode()) > 480 * 1024
    assert len(json.dumps(ids).encode()) > LIMITS["frame_bytes"]
    thread = str(uuid4())
    fixture = gate.journal.path / "2026-01.jsonl"
    fixture.write_text("".join(json.dumps(dict(v=1, type="message", seq=n, msg_id=identifier,
                                              employee=profiles[(n - 1) // size], thread=thread, role="owner",
                                              text="fixture private", ts="2026-01-01T00:00:00Z")) + "\n"
                               for n, identifier in enumerate(ids, 1)))
    gate.journal._recover()
    room = dict(id=str(uuid4()), title="Fixture shared", description="", members=profiles,
                lead="alpha", archived=False, picture=None)
    await gate.journal.append({"v": 1, "type": "room", "room": room})
    asset = airport / "fixture.txt"
    asset.write_bytes(b"shared fixture file")
    sent = await gate.send_document("room:" + room["id"], str(asset), caption="shared fixture",
                                    metadata={"hermes_profile": "alpha", "thread_id": thread})
    shared = gate.journal.message(sent.message_id)
    file_id = shared["files"][0]["file_id"]
    newer = [*FEATURES, "agent_cleanup_pages"]

    hub = Hub(tmp_path / "large-hub")
    await hub.start(["127.0.0.1"], 0)
    try:
        first = hub.store.signup("fixture-owner", "fixture password", "fixture writer")["token"]
        offline = hub.store.login("fixture-owner", "fixture password", "fixture offline")["token"]
        offline_id, member = hub.store.device(offline)
        key = hub.store.link("fixture-owner", "fixture password")
        config = airport / "hejo" / "hub.json"
        config.write_text(json.dumps({"url": f"http://127.0.0.1:{hub.port}", "gate_key": key}))
        gate.hub = HubLink(airport)
        hub_url = f"http://127.0.0.1:{hub.port}/v1/me/state"
        entry = {"v": "1", "at": 1, "dev": "fixture"}
        updates = {"confirm:" + item: entry for item in [ids[0], ids[size - 1], ids[size], ids[-1], sent.message_id]}
        original = gate.hub.cleanup
        pause_pages = True

        async def interrupted(**fields):
            if pause_pages and fields["action"] == "purge_page" and fields["page"] == 1:
                return False
            return await original(**fields)

        monkeypatch.setattr(gate.hub, "cleanup", interrupted)
        async with ClientSession(trust_env=False) as http:
            async def patch(generation=None):
                headers = {"Authorization": "Bearer " + offline}
                if generation is not None:
                    headers["X-Hejo-Cleanup"] = str(generation)
                async with http.patch(hub_url, headers=headers, json={"items": updates}) as response:
                    return response.status, await response.json()

            assert (await patch())[0] == 200
            writer, _ = await client.open(token=first, features=newer)
            ref = str(uuid4())
            payload = dict(profile="alpha", revision="1", mode="permanent")
            assert (await request(client, writer, "delete", request_id=ref, **payload))[-1]["status"] == "pending"
            with hub.state.locked(member) as path:
                assert hub.state.read(path)["pending_cleanup"]["next"] == 1
            assert not await gate.hub.ack_cleanup(1, offline_id)
            assert (await patch(1))[0] == 409
            pause_pages = False
            assert (await request(client, writer, "delete", request_id=ref, **payload))[-1]["status"] == "removed"
            writer, welcome = await client.open(token=first, features=newer, cleanup_generation=1)
            assert welcome["cleanup_generation"] == 1 and "cleanup_paged" not in welcome
            assert "purged_messages" not in welcome
            assert (await request(client, writer, "delete", profile="beta", revision="1", mode="permanent"))[-1]["status"] == "removed"
            assert gate.journal.message(sent.message_id) == shared

            legacy, rejected = await client.open(token=offline, features=FEATURES, since=gate.journal.head)
            assert rejected["code"] == "update_required"
            await legacy.close()
            current, unchanged = await client.open(token=first, features=FEATURES, cleanup_generation=2)
            assert unchanged["cleanup_generation"] == 2 and "purged_messages" not in unchanged
            await current.close()
            stale, header = await client.open(token=offline, features=newer, since=gate.journal.head)
            assert header["cleanup_generation"] == 2 and header["cleanup_paged"] and "purged_messages" not in header
            assert (await client.read(stale))["page"] == 0
            await stale.close()
            assert (await patch(2))[0] == 409

            stale, header = await client.open(token=offline, features=newer, since=gate.journal.head)
            observed_profiles, observed_ids = set(), []
            pagenum = 0
            while True:
                page = await client.read(stale)
                assert page["type"] == "cleanup_page" and page["page"] == pagenum and page["generation"] == 2
                assert len(json.dumps(page).encode()) < LIMITS["frame_bytes"]
                observed_profiles.update(page["purged_profiles"])
                observed_ids.extend(page["purged_messages"])
                pagenum += 1
                if page["last"]:
                    break
            assert observed_profiles == set(profiles) and sorted(observed_ids) == ids
            assert (await patch(2))[0] == 409

            seq = 0
            early_ack = True
            while True:
                frame = await stale.receive_json(timeout=5)
                if frame["type"] == "sync_done":
                    assert frame["through"] == seq
                    if not frame["more"]:
                        break
                    if early_ack:
                        await stale.send_json({"v": 1, "type": "cleanup_ack", "generation": 2})
                        await stale.send_json({"v": 1, "type": "roster", "id": "fixture-early"})
                        await client.until(stale, "roster")
                        assert (await patch(2))[0] == 409
                        early_ack = False
                    await stale.send_json({"v": 1, "type": "sync", "id": str(uuid4()), "since": seq})
                else:
                    seq += 1
                    assert frame["seq"] == seq
                    assert "fixture private" not in json.dumps(frame)
            assert seq == gate.journal.head
            await stale.send_json({"v": 1, "type": "cleanup_ack", "generation": 2})
            await stale.send_json({"v": 1, "type": "roster", "id": "fixture-sync"})
            await client.until(stale, "roster")
            status, state = await patch(2)
            assert status == 200 and set(state["items"]) == {"confirm:" + sent.message_id}
            async with http.get(f"http://127.0.0.1:{gate.server.port}/v1/files/alpha/{file_id}",
                                headers={"Authorization": "Bearer " + offline}) as response:
                assert response.status == 200 and await response.read() == b"shared fixture file"
    finally:
        await hub.stop()
