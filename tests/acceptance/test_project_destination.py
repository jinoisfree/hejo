"""Project destinations from a member layout and its gate's recorded request."""
import asyncio
from contextvars import copy_context
import json
import subprocess
import uuid
from types import SimpleNamespace

from aiohttp import web
from jsonschema import Draft202012Validator
import pytest

from gate.hub import HubLink, ProjectLayoutUnavailable
from gate.project_assignment import AssignmentTurn, assign
from gate.project_turn import ProjectTurn
from gate.tests.support import wait_for_turns
from hub.state import PROJECT_CUTOVER, PROJECT_ROOM_PREFIX
from test_hub import call, http, hub

pytestmark = pytest.mark.asyncio

PROJECT_LAYOUT = "/v1/gate/project-layout"


def identifier():
    return str(uuid.uuid4())


def cutover(room, seq):
    return {"version": 1, "room": room, "seq": seq}


async def link(http, hub, account):
    status, body = await call(http, hub, "POST", "/v1/link", {
        "account": account, "password": "fixture password",
    })
    assert status == 200
    return body["gate_key"]


async def member(http, hub, account):
    status, body = await call(http, hub, "POST", "/v1/signup", {
        "account": account, "password": "fixture password", "device_name": "fixture device",
    })
    assert status == 200
    return body["token"], await link(http, hub, account)


async def patch_layout(http, hub, token, values, at=10):
    items = {key: {"v": value, "at": at, "dev": "fixture"} for key, value in values.items()}
    status, document = await call(http, hub, "PATCH", "/v1/me/state", {"items": items}, token=token)
    assert status == 200
    return document["rev"]


async def test_chief_request_requires_negotiated_member_and_keeps_ordinary_dm_separate(
    gate, client, runner, airport, hub, http, monkeypatch,
):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    gate.project_assignment_enabled = True  # This test exercises ingress independently of Hermes tool loading.
    token, gate_key = await member(http, hub, "fixture-chief")
    (airport / "hejo" / "hub.json").write_text(
        json.dumps({"url": f"http://127.0.0.1:{hub.port}", "gate_key": gate_key}))
    gate.hub = HubLink(airport)
    features = ["rooms", "project_chief_request"]
    scoped, welcome = await client.open(token=token, features=features)
    local, local_welcome = await client.pair(features=features)
    assert welcome["project_chief_request"] is True and "project_chief_request" not in local_welcome

    def frame(**fields):
        ref = identifier()
        return {"v": 1, "type": "send", "id": ref, "client_msg_id": ref, "thread": identifier(),
                "employee": "default", "text": "fixture chief request", "files": [], **fields}

    async def response(ws, request):
        await ws.send_json(request)
        while True:
            row = await client.read(ws)
            if request["id"] in (row.get("client_msg_id"), row.get("ref")):
                return row

    try:
        request = frame(project_chief_request=True)
        assert (await response(local, request))["code"] == "invalid_frame"
        for selector in ({"employee": "beta"}, {"room": identifier()}, {"targeted": True},
                         {"project_direct_dm": True}, {"project_chief_request": False}):
            assert (await response(scoped, {**request, **selector}))["code"] == "invalid_frame"
        assert gate.journal.head == 0 and runner.events == []
        owner = await response(scoped, request)
        assert owner["role"] == "owner" and "project_chief_request" not in owner and "_meta" not in owner
        replay = await response(scoped, request)
        assert replay == owner and gate.journal.head == 1
        assert (await response(scoped, {**request, "text": "fixture changed"}))["code"] == "project_chief_unavailable"
        ordinary = await response(scoped, frame())
        await wait_for_turns(runner, 2)
        assert [event.metadata for event in runner.events] == [{"hejo_project_chief_request": owner["msg_id"]}, {}]
        chief, plain = gate.journal.records
        assert chief["_meta"]["project_chief_request"] is True and chief["_meta"]["project_member_scope"]
        assert "project_member_scope" not in plain["_meta"] and plain["msg_id"] == ordinary["msg_id"]
    finally:
        await asyncio.gather(scoped.close(), local.close())


async def test_offline_assignment_retries_preserve_one_failure_in_the_chief_thread(gate, airport):
    policy = airport / "owner" / "policy.yaml"
    policy.parent.mkdir(exist_ok=True)
    policy.write_text("routing:\n  project_direct_profiles: [alpha, beta]\n")
    request_id, thread, scope = identifier(), identifier(), identifier()
    await gate._record({
        "type": "message", "msg_id": request_id, "employee": "default", "thread": thread,
        "role": "owner", "text": "fixture request", "files": [], "buttons": [], "reply_state": None,
        "ts": "2026-01-01T00:00:00Z",
    }, {"project_chief_request": True, "project_member_scope": scope})
    turn = AssignmentTurn(gate, gate.journal, gate.hub, request_id, thread, scope,
                          frozenset({"alpha", "beta"}), asyncio.get_running_loop(), copy_context())
    args = {"employee": "beta", "instruction": "fixture task"}
    results = await asyncio.gather(assign(turn, args), assign(turn, args))
    assert results == [{"error": "project_assignee_unavailable"}] * 2
    assert await assign(turn, {**args, "employee": "alpha"}) == {"error": "project_assignment_conflict"}
    owner, failure = gate.journal.records
    assert failure["_meta"] == {"project_assignment_failed_for": owner["msg_id"], "project_assignee": "beta"}
    assert failure["employee"] == owner["employee"] and failure["thread"] == owner["thread"]
    assert failure["role"] == "employee" and "room" not in failure
    assert "_meta" not in gate.journal.page(0)[-1]


async def test_project_followup_uses_reporter_and_replays_only_the_matching_scoped_send(
    gate, client, runner, airport, hub, http, monkeypatch,
):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    policy = airport / "owner" / "policy.yaml"
    policy.parent.mkdir(exist_ok=True)
    policy.write_text("routing:\n  project_direct_profiles: [beta]\n")
    token, gate_key = await member(http, hub, "fixture-followup")
    (airport / "hejo" / "hub.json").write_text(
        json.dumps({"url": f"http://127.0.0.1:{hub.port}", "gate_key": gate_key}))
    gate.hub = HubLink(airport)
    room, thread = identifier(), identifier()
    await gate._record({"type": "room", "room": {
        "id": room, "title": "fixture room", "members": ["alpha", "beta"], "lead": "alpha",
        "description": "", "picture": None, "archived": False,
    }})
    await gate._record({"type": "message", "msg_id": identifier(), "employee": "alpha", "room": room, "thread": thread,
                        "role": "employee", "text": "fixture root", "files": [], "buttons": [], "reply_state": None,
                        "ts": "2026-01-01T00:00:00Z"})
    await patch_layout(http, hub, token, {PROJECT_CUTOVER: json.dumps(cutover(room, 0))})
    features = ["rooms", "project_direct_dm", "project_report_follow"]
    follow = [*features, "project_followup_for"]
    socket, welcome = await client.open(token=token, features=follow)
    assert welcome["project_followup_for"] is True
    old, old_welcome = await client.open(token=token, features=features)
    assert "project_followup_for" not in old_welcome

    def send(text, **fields):
        ref = identifier()
        return {"v": 1, "type": "send", "id": ref, "client_msg_id": ref, "text": text, "files": [], **fields}

    async def response(ws, request, kind):
        await ws.send_json(request)
        while True:
            row = await client.read(ws)
            if request["id"] in (row.get("client_msg_id"), row.get("ref")):
                assert row["type"] == kind
                return row

    async def denied(ws, request, code="project_followup_unavailable"):
        head, turns = gate.journal.head, len(runner.events)
        assert (await response(ws, request, "error"))["code"] == code
        assert gate.journal.head == head and len(runner.events) == turns

    try:
        original = await response(socket, send("fixture direct", employee="beta", thread=identifier(),
                                               project_direct_dm=True), "message")
        await wait_for_turns(runner, 1)
        source = runner.events[0].source
        turn = ProjectTurn(original["msg_id"], "beta", source.thread_id, "", offered={room: {thread}})
        report = await gate._submit_project_report(
            turn, {"room_id": room, "thread_id": thread, "text": "fixture report"}, source=source)
        assert report["status"] == "reported"
        fields = {"room": room, "thread": thread, "employee": "alpha", "project_followup_for": report["msg_id"]}
        await denied(old, send("old capability", **fields), "invalid_frame")
        await denied(socket, send("wrong thread", **{**fields, "thread": identifier()}))
        await denied(socket, send("bad mixed decision", answer_to=report["msg_id"], **fields), "invalid_frame")

        first = send("fixture followup first", **fields)
        first_record = await response(socket, first, "message")
        assert first_record["employee"] == "beta" and "project_followup_for" not in first_record
        second = send("fixture followup second", **fields)
        head = gate.journal.head
        await socket.send_json(second)  # Drop the socket without reading the receipt.
        await wait_for_turns(runner, 3)
        assert gate.journal.head == head + 1
        await socket.close()
        socket, _ = await client.open(token=token, features=follow, since=head)
        replay, _ = await client.until(socket, "sync_done")
        assert replay["client_msg_id"] == second["client_msg_id"]
        policy.write_text("routing:\n  project_direct_profiles: []\n")
        assert await response(socket, second, "message") == replay
        assert gate.journal.head == head + 1 and len(runner.events) == 3
        await denied(socket, {**second, "text": "changed retry"})
        await denied(socket, send("revoked", **fields))
        while (await client.read(old)).get("client_msg_id") != second["client_msg_id"]:
            pass  # Drain the original broadcast before attempting an unscoped replay.
        await denied(old, {k: v for k, v in second.items() if k != "project_followup_for"})
        policy.write_text("routing:\n  project_direct_profiles: [beta]\n")
        existing = gate.journal.rooms[room]
        await gate._record({"type": "room", "room": {**existing, "members": ["alpha", "default"]}})
        await denied(socket, send("reporter removed", **fields))
        await gate._record({"type": "room", "room": existing})
        await patch_layout(http, hub, token, {"hide:" + room: "1"}, at=11)
        await denied(socket, send("room hidden", **fields))
        await patch_layout(http, hub, token, {"hide:" + room: None}, at=12)
        await gate._record({"type": "delete", "msg_id": report["msg_id"]})
        await denied(socket, send("deleted", **fields))
        legacy = await response(old, send("ordinary room reply", employee="alpha", room=room, thread=thread), "message")
        assert legacy["employee"] == "alpha"
        await wait_for_turns(runner, 4)
        assert [event.source.profile for event in runner.events] == ["beta", "beta", "beta", "alpha"]
    finally:
        await asyncio.gather(socket.close(), old.close())


@pytest.mark.parametrize("assigned", [False, True], ids=["direct", "assigned"])
async def test_report_rechecks_offer_layout_and_first_result(gate, client, runner, airport, hub, http, monkeypatch, assigned):
    gate.project_assignment_enabled = True
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    policy = airport / "owner" / "policy.yaml"
    policy.parent.mkdir(exist_ok=True)
    policy.write_text("routing:\n  project_direct_profiles: [beta]\n")
    token, gate_key = await member(http, hub, "fixture-report")
    (airport / "hejo" / "hub.json").write_text(
        json.dumps({"url": f"http://127.0.0.1:{hub.port}", "gate_key": gate_key}))
    gate.hub = HubLink(airport)
    first, second, thread = (identifier() for _ in range(3))
    for room in (first, second):
        await gate._record({"type": "room", "room": {
            "id": room, "title": "fixture room", "members": ["alpha", "beta"], "lead": "beta",
            "description": "", "picture": None, "archived": False,
        }})
    await patch_layout(http, hub, token, {
        PROJECT_CUTOVER: json.dumps(cutover(first, 0)), PROJECT_ROOM_PREFIX + second: "1",
    })
    features = ["rooms", "room_create_id", "project_direct_dm"]
    follow_features = [*features, "project_report_follow", "project_chief_request", "project_followup_for",
                       "project_assignment_follow"]
    parent = json.loads(subprocess.check_output([
        "git", "show", "ca10e0fd88d65e6c510c5a4d29fce6f8d40e7be1:schemas/hejo-wire-v1.json",
    ]))
    parent_server = Draft202012Validator({**parent, "$ref": "#/$defs/serverFrame"})
    parent_client = Draft202012Validator({**parent, "$ref": "#/$defs/clientFrame"})
    parent_client.validate({"v": 1, "type": "hello", "token": token, "device_name": "fixture",
                            "app_version": "fixture", "features": features})

    ws, welcome = await client.open(token=token, features=follow_features)
    assert welcome["project_report_follow"] is True and welcome["project_assignment_follow"] is True
    status, second_device = await call(http, hub, "POST", "/v1/login",
                                      {"account": "fixture-report", "password": "fixture password",
                                       "device_name": "second fixture device"})
    assert status == 200
    other_device, other_welcome = await client.open(token=second_device["token"], features=follow_features)
    assert other_welcome["device_id"] != welcome["device_id"] and other_welcome["project_report_follow"] is True
    old, old_welcome = await client.open(token=token, features=features)
    previous, previous_welcome = await client.open(token=token, features=follow_features[:-1])
    assert "project_assignment_follow" not in previous_welcome
    local, local_welcome = await client.pair(features=follow_features)
    for legacy_welcome in (old_welcome, local_welcome):
        parent_server.validate(legacy_welcome)
        assert "project_report_follow" not in legacy_welcome
    foreign_token, foreign_key = await member(http, hub, "fixture-foreign-report")
    fixture_hub = gate.hub
    try:
        gate.hub = HubLink(airport)
        gate.hub.key = foreign_key
        foreign, foreign_welcome = await client.open(token=foreign_token, features=follow_features)
        assert foreign_welcome["project_report_follow"] is True
    finally:
        gate.hub = fixture_hub

    async def until_report(socket, msg_id):
        while True:
            frame = await client.read(socket)
            if frame.get("msg_id") == msg_id:
                return frame

    try:
        ref = identifier()
        await ws.send_json({"v": 1, "type": "send", "id": ref, "client_msg_id": ref,
                           "employee": "default" if assigned else "beta", "thread": thread, "text": "fixture request",
                           "files": [], **({"project_chief_request": True} if assigned else {"project_direct_dm": True})})
        original = (await client.until(ws, "message"))[-1]
        await wait_for_turns(runner, 1)
        source = runner.events[-1].source
        assignment = None
        if assigned:
            assignment = identifier()
            owner_id = original["msg_id"]
            scope = gate.journal.message(owner_id)["_meta"]["project_member_scope"]
            async with gate._publish_lock:
                saved = await gate._record_locked({
                    "type": "message", "msg_id": assignment, "employee": "default", "thread": thread,
                    "role": "employee", "text": "fixture decision", "files": [], "buttons": [],
                    "reply_state": None, "ts": "2026-01-01T00:00:00Z",
                }, {"project_assignment_for": owner_id, "project_assignee": "beta"},
                    project_assignment=(owner_id, "beta", scope))
            for scoped in (ws, other_device):
                assert await until_report(scoped, assignment) == dict(saved, project_assignment_for=owner_id,
                                                                      project_assignee="beta")
            for unscoped in (previous, old, local, foreign):
                assert await until_report(unscoped, assignment) == saved
            assert gate.journal.page(saved["seq"] - 1) == [saved]
            source = SimpleNamespace(profile="beta", chat_id="beta", thread_id=assignment,
                                     user_id="owner", message_id=assignment)
            for changed in ({"profile": "alpha"}, {"thread_id": thread}, {"message_id": owner_id}):
                wrong = SimpleNamespace(**{**vars(source), **changed})
                with pytest.raises(ValueError, match="project_direct_unavailable"):
                    await gate._project_destination_candidates(owner_id, source=wrong, assignment_id=assignment)
        turn = ProjectTurn(original["msg_id"], "beta", source.thread_id, "", offered={first: set()}, assignment_id=assignment)

        async def select(room, text="fixture report text"):
            return await gate._submit_project_report(
                turn, {"room_id": room, "thread_id": None, "text": text}, source=source)

        head = gate.journal.head
        assert await select(second) == {"error": "invalid_project_destination"}  # Valid, but not offered.
        assert gate.journal.head == head
        turn.offered[second] = set()

        async def unavailable(**_):
            raise ProjectLayoutUnavailable()

        with monkeypatch.context() as patch:
            patch.setattr(gate.hub, "project_layout", unavailable)
            assert await select(first) == {"error": "project_layout_unavailable"}
            assert gate.journal.head == head
        results = await asyncio.gather(select(first), select(first, "fixture second body"))
        committed = next(result for result in results if result["status"] == "reported")
        assert next(result for result in results if result["status"] == "already_reported") == {
            **committed, "status": "already_reported",
        }
        assert gate.journal.head == head + 1 and len(runner.events) == 1
        report, = gate.journal.records[head:]
        assert report["msg_id"] == committed["msg_id"]
        hint = {"project_report_for": original["msg_id"]}
        if assigned:
            hint["project_assignment_id"] = assignment
        assert report["_meta"] == hint
        public, = gate.journal.page(head)
        assert "_meta" not in public and "project_report_for" not in public
        for scoped in (ws, other_device):
            assert await until_report(scoped, report["msg_id"]) == {**public, **hint}
        assert await until_report(previous, report["msg_id"]) == (public if assigned else {**public, **hint})
        for unscoped in (old, local, foreign):
            frame = await until_report(unscoped, report["msg_id"])
            parent_server.validate(frame)
            assert frame == public
        await ws.close()
        ws, replay_welcome = await client.open(token=token, features=follow_features, since=head)
        assert replay_welcome["project_report_follow"] is True
        assert await client.until(ws, "sync_done") == [
            public, {"v": 1, "type": "sync_done", "ref": "hello", "through": head + 1,
                     "head_seq": head + 1, "more": False},
        ]
        await patch_layout(http, hub, token, {"hide:" + first: "1"}, at=11)
        assert await select(first) == {"error": "invalid_project_destination"}
        assert await select(second) == {"error": "project_report_unavailable"}
        assert gate.journal.head == head + 1 and len(runner.events) == 1
    finally:
        await asyncio.gather(*(socket.close() for socket in (ws, other_device, previous, old, local, foreign)))


async def test_project_layout_projects_one_members_snapshot_and_rejects_foreign_selectors(hub, http, monkeypatch):
    first, first_key = await member(http, hub, "fixture-first")
    second, second_key = await member(http, hub, "fixture-second")
    initial, extra, other, hidden = (identifier() for _ in range(4))
    first_cutover = cutover(initial, 41)
    second_cutover = cutover(other, 7)
    unavailable = (409, {"error": "project_layout_unavailable"})

    async def layout(key):
        return await call(http, hub, "POST", PROJECT_LAYOUT, {}, gate=key)

    assert await layout(first_key) == unavailable
    assert (await layout(None))[0] == 401
    assert (await call(http, hub, "POST", PROJECT_LAYOUT, {}, token=first))[0] == 401
    with monkeypatch.context() as patch:
        patch.setattr("hub.server.loopback", lambda address: False)
        assert (await layout(first_key))[0] == 403
    for params in ({"member": "fixture-second"}, {"employee": "alpha"}, []):
        assert (await call(http, hub, "POST", PROJECT_LAYOUT, params, gate=first_key))[0] == 400
    assert (await call(http, hub, "POST", PROJECT_LAYOUT + "?member=fixture-second", {},
                       gate=first_key))[0] == 400

    first_rev = await patch_layout(http, hub, first, {
        PROJECT_CUTOVER: json.dumps(first_cutover),
        PROJECT_ROOM_PREFIX + initial: "1",
        PROJECT_ROOM_PREFIX + extra: "1",
        PROJECT_ROOM_PREFIX + extra.upper(): "1",
        PROJECT_ROOM_PREFIX + hidden: "1",
        PROJECT_ROOM_PREFIX + "invalid-room": "1",
        "hide:" + hidden: "1",
        "layout:other-fixture": "unrelated setting",
    })
    second_rev = await patch_layout(http, hub, second, {PROJECT_CUTOVER: json.dumps(second_cutover)})
    before = await call(http, hub, "GET", "/v1/me/state", token=first)
    first_snapshot = {"rev": first_rev, "cutover": first_cutover, "rooms": sorted([initial, extra])}
    assert await layout(first_key) == (200, first_snapshot)
    assert await layout(second_key) == (200, {"rev": second_rev, "cutover": second_cutover, "rooms": [other]})
    assert await call(http, hub, "GET", "/v1/me/state", token=first) == before

    new_rev, during = await asyncio.gather(
        patch_layout(http, hub, first, {
            "hide:" + initial: "1", "hide:" + extra: "1", "hide:" + extra.upper(): "1",
        }, at=11),
        layout(first_key),
    )
    hidden_snapshot = {"rev": new_rev, "cutover": first_cutover, "rooms": []}
    assert during in [(200, first_snapshot), (200, hidden_snapshot)]
    assert await layout(first_key) == (200, hidden_snapshot)

    replacement = await link(http, hub, "fixture-first")
    assert await layout(first_key) == (401, {"error": "unknown_gate"})
    assert await layout(replacement) == (200, hidden_snapshot)
    assert await layout(second_key) == (200, {"rev": second_rev, "cutover": second_cutover, "rooms": [other]})


@pytest.mark.parametrize("value", ["broken", '{"version":2,"fixture_future":true}'])
async def test_project_layout_rejects_invalid_or_future_stored_cutover(hub, http, value):
    token, key = await member(http, hub, "fixture-legacy")
    # Only from a pre-upgrade file, since the current PATCH would reject these inputs.
    with hub.state.locked(hub.store.device(token)[1]) as path:
        document = {"rev": 7, "items": {PROJECT_CUTOVER: {"v": value, "at": 1, "dev": "fixture"}}}
        hub.state.write(path, json.dumps(document).encode())
    assert await call(http, hub, "POST", PROJECT_LAYOUT, {}, gate=key) == (
        409, {"error": "project_layout_unavailable"})
    assert await call(http, hub, "GET", "/v1/me/state", token=token) == (200, document)


async def test_project_destination_rechecks_live_room_thread_and_employee(gate, client, runner, airport, hub, http, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    policy = airport / "owner" / "policy.yaml"
    policy.parent.mkdir(exist_ok=True)
    policy.write_text("routing:\n  project_direct_profiles: [beta]\n")
    token, gate_key = await member(http, hub, "fixture-destination")
    other_token, _ = await member(http, hub, "fixture-other")
    config = airport / "hejo" / "hub.json"
    config.write_text(json.dumps({"url": f"http://127.0.0.1:{hub.port}", "gate_key": gate_key}))
    gate.hub = HubLink(airport)

    # The simulated roster changes only serving profile presence. Authentication,
    # delivery admission, journal persistence, and all layout reads stay real.
    roster = gate.employees()
    monkeypatch.setattr(gate, "employees", lambda: roster + [
        {"id": "gamma", "name": "fixture staff", "aliases": [], "avatar": None},
    ])
    ws, welcome = await client.open(token=token, features=["rooms", "room_create_id", "project_direct_dm"])
    assert welcome["type"] == "welcome"
    rooms = {name: identifier() for name in ("keep", "vacant", "twin", "hidden", "archived", "deleted", "nonmember")}
    seed_turns = 0

    async def command(kind, event, **fields):
        await ws.send_json({"v": 1, "type": kind, **fields})
        rows = await client.until(ws, event)
        assert all(row["type"] != "error" for row in rows)
        return rows[-1]

    async def save_room(name, members, existing=False):
        id_field = "id" if existing else "create_id"
        frame = await command("room_save", "room", title="fixture same title", members=members,
                              lead=members[0], **{id_field: rooms[name]})
        assert frame["room"]["id"] == rooms[name]

    async def send_owner(thread, **fields):
        nonlocal seed_turns
        ref = identifier()
        frame = await command("send", "message", id=ref, client_msg_id=ref, thread=thread,
                              text="fixture owner request", files=[], **fields)
        assert frame["client_msg_id"] == ref and frame["role"] == "owner"
        seed_turns += 1
        return frame

    def observed():
        return gate.journal.head, len(runner.events), len(runner.denied)

    async def expect_candidates(expected):
        before = observed()
        assert await gate._project_destination_candidates(direct["msg_id"]) == expected
        assert observed() == before

    async def expect_rejected(request_id, error=ValueError, code="project_direct_unavailable"):
        before = observed()
        with pytest.raises(error, match=f"^{code}$"):
            await gate._project_destination_candidates(request_id)
        assert observed() == before

    try:
        for name in rooms:
            await save_room(name, ["alpha", "gamma"] if name == "nonmember" else ["alpha", "beta"])
        old, equal, fresh, erased = (identifier() for _ in range(4))
        first = await send_owner(old, room=rooms["keep"], employee="alpha")
        boundary = (await send_owner(equal, room=rooms["keep"], employee="alpha"))["seq"]
        late = await send_owner(old, room=rooms["keep"], employee="alpha")
        eligible = await send_owner(fresh, room=rooms["keep"], employee="alpha")
        erased_post = await send_owner(erased, room=rooms["keep"], employee="alpha")
        assert first["seq"] < boundary < late["seq"] < eligible["seq"]
        for name in ("twin", "hidden", "archived", "deleted", "nonmember"):
            await send_owner(fresh, room=rooms[name], employee="alpha")
        await gate._record({"type": "delete", "msg_id": erased_post["msg_id"]})
        await gate._record({"type": "delete", "msg_id": first["msg_id"]})
        await command("room_archive", "room", id=rooms["archived"], archived=True)
        await command("room_delete", "room_deleted", id=rooms["deleted"])

        rev = await patch_layout(http, hub, token, {
            PROJECT_CUTOVER: json.dumps(cutover(rooms["keep"], boundary)),
            **{PROJECT_ROOM_PREFIX + room: "1" for name, room in rooms.items() if name != "twin"},
            "hide:" + rooms["hidden"]: "1",
        })
        await patch_layout(http, hub, other_token, {PROJECT_CUTOVER: json.dumps(cutover(rooms["twin"], 0))})
        direct = await send_owner(identifier(), employee="beta", project_direct_dm=True)
        ordinary = await send_owner(identifier(), employee="beta")
        await wait_for_turns(runner, seed_turns)
        assert len(runner.events) == seed_turns and runner.events[-2].source.profile == "beta"

        two_rooms = {rooms["keep"]: [fresh], rooms["vacant"]: []}
        await expect_candidates({"rev": rev, "rooms": two_rooms})
        for invalid in (ordinary["msg_id"], direct["client_msg_id"], identifier(), eligible["msg_id"]):
            await expect_rejected(invalid)

        await command("thread_delete", "delete", id=identifier(), room=rooms["keep"], thread=fresh)
        await expect_candidates({"rev": rev, "rooms": {room: [] for room in two_rooms}})

        await save_room("keep", ["alpha", "gamma"], existing=True)
        rev = await patch_layout(http, hub, token, {"hide:" + rooms["vacant"]: "1"}, at=11)
        await expect_candidates({"rev": rev, "rooms": {}})
        # A visible-room array can legitimately be empty at the hub as well.
        rev = await patch_layout(http, hub, token, {
            "hide:" + room: "1" for name, room in rooms.items() if name != "twin"
        }, at=12)
        await expect_candidates({"rev": rev, "rooms": {}})

        policy.write_text("routing:\n  project_direct_profiles: []\n")
        await expect_rejected(direct["msg_id"])
        policy.write_text("routing:\n  project_direct_profiles: [beta]\n")
        with monkeypatch.context() as patch:
            patch.setattr(gate, "employees", lambda: [person for person in roster if person["id"] != "beta"])
            await expect_rejected(direct["msg_id"])
        await expect_candidates({"rev": rev, "rooms": {}})

        # Participation can change while the gate waits for the hub.
        get_layout = gate.hub.project_layout

        async def read_then_revoke(**options):
            response = await get_layout(**options)
            policy.write_text("routing:\n  project_direct_profiles: []\n")
            return response

        with monkeypatch.context() as patch:
            patch.setattr(gate.hub, "project_layout", read_then_revoke)
            await expect_rejected(direct["msg_id"])
        policy.write_text("routing:\n  project_direct_profiles: [beta]\n")

        # Exercise the same HTTP client against a peer with an absent route and
        # then successful responses with unsupported, malformed layout bodies.
        peer = web.Application()
        responses = asyncio.Queue()
        alternate = "/fixture-project-layout"

        async def invalid_layout(request):
            assert await request.json() == {}
            return web.json_response(responses.get_nowait())

        peer.router.add_post(alternate + PROJECT_LAYOUT, invalid_layout)
        app_runner = web.AppRunner(peer)
        await app_runner.setup()
        try:
            site = web.TCPSite(app_runner, "127.0.0.1", 0)
            await site.start()
            address = f"http://127.0.0.1:{app_runner.addresses[0][1]}"
            with monkeypatch.context() as patch:
                patch.setattr(gate.hub, "url", address)
                await expect_rejected(direct["msg_id"], ProjectLayoutUnavailable, "project_layout_unavailable")
                patch.setattr(gate.hub, "url", address + alternate)
                valid = {"rev": rev, "cutover": cutover(rooms["keep"], boundary), "rooms": []}
                for malformed in (
                    {"rev": rev, "cutover": valid["cutover"]},
                    {**valid, "rev": True},
                    {**valid, "cutover": cutover(rooms["keep"], True)},
                    {**valid, "cutover": {"version": 2, "room": rooms["keep"], "seq": boundary}},
                    {**valid, "rooms": ["not-a-uuid"]},
                    {**valid, "member_scope": "not-a-uuid"},
                    {**valid, "rooms": [rooms["keep"], rooms["keep"]]},
                ):
                    responses.put_nowait(malformed)
                    await expect_rejected(direct["msg_id"], ProjectLayoutUnavailable, "project_layout_unavailable")
                assert responses.empty()
                await site.stop()
                await expect_rejected(direct["msg_id"], ProjectLayoutUnavailable, "project_layout_unavailable")
        finally:
            await app_runner.cleanup()

        assert await link(http, hub, "fixture-destination") != gate_key
        await expect_rejected(direct["msg_id"], ProjectLayoutUnavailable, "project_layout_unavailable")
        assert not any(row["type"] == "message" and row["role"] == "employee" for row in gate.journal.records)
        assert len(runner.events) == seed_turns
    finally:
        await ws.close()
