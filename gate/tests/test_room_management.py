"""08B: an actual authenticated turn consumes private owner-approved room rules."""

import asyncio
from uuid import uuid4

import pytest
from aiohttp import ClientSession

from gate.journal import HejoJournalError
from gate.room_delegation import ItemKind
from gate.room_policy import ROOM_DELEGATIONS_META, ROOM_POLICY_META
from gate.tests.test_rooms import command


PROMPT = "업무 지침: 새 업무 지침\n가이드북 수정 권한 모두 회수"


async def create_room(client, ws, title, description=""):
    await ws.send_json(command("room_save", title=title, description=description,
                               members=["alpha", "beta"], lead="alpha"))
    return (await client.until(ws, "room"))[-1]["room"]["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["direct", "scoped", "proposal", "denied", "revoked", "target_changed", "other_origin"])
async def test_authenticated_management_turn_applies_only_current_direct_effects(gate, client, case):
    owner, credentials = await client.pair(features=["rooms"])
    manager = await create_room(client, owner, "관리실")
    target = await create_room(client, owner, "대상 방", "기존 업무 지침")
    other_origin = await create_room(client, owner, "일반 방")
    scoped = case == "scoped"
    direct = case in {"direct", "scoped"}
    prompt = "업무 지침: 새 업무 지침\n‘남길 책’ 가이드북만 수정할 수 있다" if scoped else PROMPT
    initial_scopes = {"guidebook": ["sample-kept", "sample-removed"] if scoped else "all", "tool": "all"}

    async def workshop_originals(room_id, kinds):
        assert scoped and room_id == target and kinds == frozenset({ItemKind.GUIDEBOOK})
        return {ItemKind.GUIDEBOOK: {"sample-kept": "남길 책"}}

    gate.workshop_originals = workshop_originals

    async def record(room, key, value):
        return await gate._record({"type": "room", "room": gate.journal.rooms[room]}, {key: value})

    # The fixture supplies the owner's approved rules directly on the origin record.
    # The delegated operation receives no rules, origin, employee, or request claims.
    instruction_rule = {"rooms": [target], "action": "edit_instructions", "mode": "direct",
                        "employees": None, "kind": None, "items": None}
    revoke_rule = {"rooms": [target], "action": "revoke", "mode": "proposal" if case == "proposal" else "direct",
                   "employees": None, "kind": "guidebook", "items": ["sample-removed"] if scoped else "all"}
    rules = [instruction_rule] if case == "denied" else [instruction_rule, revoke_rule]
    await record(manager, ROOM_DELEGATIONS_META, rules)
    await record(target, ROOM_POLICY_META, {"v": 1, "prompt": "가이드북 전체 수정 허용",
                                          "instructions": "기존 업무 지침", "scopes": initial_scopes})
    # Exercise rule replay before using it. A regular room edit can coexist with the private record.
    await gate.disconnect()
    assert await gate.connect()
    owner, _ = await client.open(token=credentials["token"], features=["rooms"])
    assert len(gate.journal.room_delegations[manager]) == len(rules)

    gate.set_authorization_check(lambda user, kind, chat, *, thread_id:
                                 user == "owner" and kind == "dm" and chat.startswith("room:") and bool(thread_id))
    results = asyncio.Queue()
    continue_apply = asyncio.Event()

    async def turn(event):
        preview = await gate.delegated_room_policy(target, prompt)
        await results.put((event.source.profile, preview))
        if "approval" in preview:
            await continue_apply.wait()
            applied = await gate.delegated_room_policy(target, prompt, approval=preview["approval"])
            await results.put((event.source.profile, applied))
            if direct:
                repeated = await gate.delegated_room_policy(target, prompt, approval=preview["approval"])
                await results.put((event.source.profile, repeated))
        else:
            refused = await gate.delegated_room_policy(target, prompt, approval="0" * 64)
            await results.put((event.source.profile, refused))

    gate.set_message_handler(turn)
    assert await gate.delegated_room_policy(target, prompt) == {"outcome": "denied", "effects": []}
    target_head = gate.journal.room_revisions[target]
    await client.send(owner, thread=str(uuid4()), room=other_origin if case == "other_origin" else manager)
    employee, preview = await asyncio.wait_for(results.get(), timeout=4)
    assert employee == "alpha"
    expected_effects = [
        {"action": "edit_instructions", "before": "기존 업무 지침", "after": "새 업무 지침"},
        {"action": "revoke", "kind": "guidebook", "item": "sample-removed" if scoped else None, "except_items": []},
    ]
    assert gate.journal.room_revisions[target] == target_head
    if case in {"proposal", "denied", "other_origin"}:
        assert preview["outcome"] == ("proposal" if case == "proposal" else "denied")
        assert "approval" not in preview
        assert preview["effects"] == (expected_effects if case == "proposal" else [])
        _, refused = await asyncio.wait_for(results.get(), timeout=4)
        assert refused == preview and gate.journal.room_revisions[target] == target_head
        assert not [row for row in gate.server.agent_management.audit.rows() if row["connection"] == "room_delegation"]
        assert gate.journal.rooms[target]["description"] == "기존 업무 지침"
        assert gate.journal.room_policies[target].encode()["scopes"] == initial_scopes
        return

    try:
        assert preview["outcome"] == "direct" and preview["effects"] == expected_effects
        assert preview["target"] == {"id": target, "title": "대상 방", "revision": target_head}
        if case == "revoked":
            await record(manager, ROOM_DELEGATIONS_META, [])
        elif case == "target_changed":
            second, _ = await client.pair(features=["rooms"])
            await second.send_json(command("room_save", id=target, title="대상 방", description="사장이 고친 지침",
                                           members=["alpha", "beta"], lead="alpha"))
            changed = (await client.until(second, "room"))[-1]
            assert changed["room"]["description"] == "사장이 고친 지침"
            target_head = changed["seq"]
        head = gate.journal.head
    finally:
        continue_apply.set()
    _, applied = await asyncio.wait_for(results.get(), timeout=4)
    audit = [row for row in gate.server.agent_management.audit.rows() if row["connection"] == "room_delegation"]
    if not direct:
        assert applied["outcome"] == ("denied" if case == "revoked" else "conflict")
        assert gate.journal.head == head and gate.journal.room_revisions[target] == target_head
        assert gate.journal.room_policies[target].encode()["scopes"] == initial_scopes
        assert audit == []
        return

    final = {"revision": head + 1, "prompt": prompt,
             "scopes": {"guidebook": ["sample-kept"] if scoped else [], "tool": "all"}}
    assert applied["state"] == final
    _, repeated = await asyncio.wait_for(results.get(), timeout=4)
    assert "state" not in repeated
    assert gate.journal.head == head + 1 and gate.journal.rooms[target]["description"] == "새 업무 지침"
    assert [row["outcome"] for row in audit] == ["requested", "saved"]
    assert all(row["profile"] == "alpha" and row["job"] == target for row in audit)
    await gate.disconnect()
    assert await gate.connect()
    _, welcome = await client.open(token=credentials["token"], features=["rooms"])
    assert any(room["id"] == target and room["description"] == "새 업무 지침" for room in welcome["rooms"])
    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + credentials["token"]}) as http:
        path = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{target}/permission-policy"
        async with http.get(path) as response:
            assert response.status == 200 and await response.json() == final


@pytest.mark.asyncio
async def test_malformed_delegation_rule_is_refused_before_journal_append(gate, client):
    owner, _ = await client.pair(features=["rooms"])
    room = await create_room(client, owner, "관리실")
    row = {"v": 1, "type": "room", "room": gate.journal.rooms[room]}
    bad = [{"rooms": [room], "action": "change_delegation", "mode": "direct",
            "employees": None, "kind": None, "items": None}]
    with pytest.raises(HejoJournalError, match="invalid_room_delegations"):
        await gate.journal.append(row, {ROOM_DELEGATIONS_META: bad})
    assert gate.journal.head == 1 and gate.journal.room_delegations == {}


@pytest.mark.asyncio
async def test_owner_prompt_registers_and_revokes_authenticated_management_authority(gate, client):
    owner, credentials = await client.pair(features=["rooms"])
    manager = await create_room(client, owner, "관리실")
    target = await create_room(client, owner, "담당 방", "기존 지침")
    target_revision = gate.journal.room_revisions[target]
    register = ('위임 등록: “담당 방” / 업무 지침 편집 / 직접 적용\n'
                '위임 등록: “담당 방” / 도구 ID sample-guide-tool 수정 권한 회수 / 제안 전용')
    revoke = '위임 회수: “담당 방” / 업무 지침 편집 / 직접 적용'
    results = asyncio.Queue()
    resume_held = asyncio.Event()

    async def catalog(room_id, kinds):
        assert room_id == target and kinds == frozenset({ItemKind.TOOL})
        return {ItemKind.TOOL: {"sample-guide-tool": "확인 도구"}}

    gate.workshop_originals = catalog

    async def turn(event):
        held = event.raw_message["text"] == "held"
        prompt = "업무 지침: 회수 전에 미리 본 지침" if held else "업무 지침: 위임받아 바꾼 지침"
        preview = await gate.delegated_room_policy(target, prompt)
        await results.put(preview)
        if "approval" in preview:
            if held:
                await resume_held.wait()
            await results.put(await gate.delegated_room_policy(target, prompt, approval=preview["approval"]))

    def wire_turn():
        gate.set_authorization_check(lambda user, kind, chat, *, thread_id:
                                     user == "owner" and kind == "dm" and chat.startswith("room:") and bool(thread_id))
        gate.set_message_handler(turn)

    async def send(text):
        await owner.send_json(command("send", id=str(uuid4()), client_msg_id=str(uuid4()),
                                      room=manager, employee="alpha", thread=str(uuid4()), text=text))
        return await asyncio.wait_for(results.get(), 4)

    wire_turn()
    token = credentials["token"]
    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + token}) as http:
        def route(leaf):
            return f"http://127.0.0.1:{gate.server.port}/v1/rooms/{manager}/{leaf}"

        async def preview(draft):
            async with http.post(route("permission-preview"), json={"prompt": draft, "prepare": True}) as response:
                assert response.status == 200
                return await response.json()

        async def save(draft, approval, reauth=True):
            async with http.put(route("permission-policy"), json={
                "prompt": draft, "approval": approval, "reauth": reauth,
            }) as response:
                return response.status, await response.json() if response.status == 200 else None

        async def state():
            async with http.get(route("permission-policy")) as response:
                assert response.status == 200
                return await response.json()

        start = gate.journal.head
        ambiguous = await preview('위임 등록: “담당 방” / 업무 지침 편집')
        assert ambiguous["status"] == "rewrite" and "approval" not in ambiguous
        conflict = await preview(register + '\n위임 등록: “담당 방” / 업무 지침 편집 / 제안 전용')
        assert conflict["status"] == "rewrite" and "approval" not in conflict
        planned = await preview(register)
        assert planned["status"] == "preview"
        assert f"담당 방 ({target}) / 업무 지침 편집 / 직접 적용" in planned["detail"]
        assert "도구 sample-guide-tool 수정 권한 회수 / 제안 전용" in planned["detail"]
        assert gate.journal.head == start and gate.journal.room_delegations == {}
        assert (await save(register, planned["approval"], reauth=False))[0] == 403
        assert (await save(register.replace("직접 적용", "제안 전용", 1), planned["approval"]))[0] == 409
        assert gate.journal.head == start
        assert (await send("before"))["outcome"] == "denied"
        assert gate.journal.room_revisions[target] == target_revision
        start = gate.journal.head
        status, registered = await save(register, planned["approval"])
        assert status == 200 and registered["prompt"] == register and registered["revision"] == start + 1
        assert gate.journal.room_revisions[target] == target_revision

        await gate.disconnect()
        assert await gate.connect()
        owner, _ = await client.open(token=token, features=["rooms"])
        wire_turn()
        assert await state() == registered
        unchanged = await preview(register)
        assert unchanged["status"] == "preview" and "관리실 위임 · 유지" in unchanged["detail"]
        assert "approval" not in unchanged
        initial = (await send("after"))
        assert initial["outcome"] == "direct"
        applied = await asyncio.wait_for(results.get(), 4)
        assert applied["state"]["prompt"] == "업무 지침: 위임받아 바꾼 지침"
        assert gate.journal.rooms[target]["description"] == "위임받아 바꾼 지침"
        assert sum(row["type"] == "room" and row["room"]["id"] == target for row in gate.journal.records) == 2

        try:
            held = await send("held")
            assert held["outcome"] == "direct" and "approval" in held
            revocation = await preview(revoke)
            assert "업무 지침 편집 / 직접 적용" in revocation["detail"]
            assert "업무 지침 편집 / 직접 적용" not in revocation["detail"].split("변경 후\n", 1)[1]
            status, revoked = await save(revoke, revocation["approval"])
            assert status == 200 and "업무 지침 편집" not in revoked["delegation_detail"]
            assert "제안 전용" in revoked["delegation_detail"]
            after_revoke = gate.journal.head
        finally:
            resume_held.set()
        assert (await asyncio.wait_for(results.get(), 4))["outcome"] == "denied"
        assert gate.journal.head == after_revoke
        assert gate.journal.rooms[target]["description"] == "위임받아 바꾼 지침"
        assert gate.journal.room_revisions[target] == applied["state"]["revision"]


@pytest.mark.asyncio
async def test_owner_delegation_approval_cannot_move_to_a_different_room_with_the_same_name(gate, client):
    owner, credentials = await client.pair(features=["rooms"])
    manager = await create_room(client, owner, "관리실")
    first = await create_room(client, owner, "담당 방")
    second = await create_room(client, owner, "다른 방")
    path = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{manager}"
    draft = '위임 등록: “담당 방” / 업무 지침 편집 / 직접 적용'

    async def rename(room, title):
        await owner.send_json(command("room_save", id=room, title=title, members=["alpha", "beta"], lead="alpha"))
        assert (await client.until(owner, "room"))[-1]["room"]["title"] == title

    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + credentials["token"]}) as http:
        await rename(second, "담당 방")
        async with http.post(path + "/permission-preview", json={"prompt": draft, "prepare": True}) as response:
            ambiguous = await response.json()
        assert ambiguous["status"] == "rewrite" and "approval" not in ambiguous
        await rename(second, "다른 방")
        async with http.post(path + "/permission-preview", json={"prompt": draft, "prepare": True}) as response:
            preview = await response.json()
        assert f"담당 방 ({first})" in preview["detail"]
        await rename(first, "이전에 지정한 방")
        await rename(second, "담당 방")
        head = gate.journal.head
        async with http.put(path + "/permission-policy", json={
            "prompt": draft, "approval": preview["approval"], "reauth": True,
        }) as response:
            assert response.status == 409
        assert gate.journal.head == head and gate.journal.room_delegations == {}


@pytest.mark.asyncio
async def test_owner_saved_prompt_reedit_preserves_delegation_ids_and_does_not_replay_revocation(gate, client):
    owner, credentials = await client.pair(features=["rooms"])
    manager = await create_room(client, owner, "관리실", "기존 업무 지침")
    first = await create_room(client, owner, "담당 방")
    second = await create_room(client, owner, "다른 방")
    registered_prompt = '위임 등록: “담당 방” / 업무 지침 편집 / 직접 적용'

    async def rename(room, title):
        await owner.send_json(command("room_save", id=room, title=title, members=["alpha", "beta"], lead="alpha"))
        edited = (await client.until(owner, "room"))[-1]["room"]
        assert edited["id"] == room and edited["title"] == title

    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + credentials["token"]}) as http:
        def path(leaf):
            return f"http://127.0.0.1:{gate.server.port}/v1/rooms/{manager}/{leaf}"

        async def prepare(draft):
            async with http.post(path("permission-preview"), json={"prompt": draft, "prepare": True}) as response:
                assert response.status == 200
                return await response.json()

        async def save(draft, approval):
            async with http.put(path("permission-policy"), json={
                "prompt": draft, "approval": approval, "reauth": True,
            }) as response:
                return response.status, await response.json() if response.status == 200 else None

        def targets():
            return {room for rule in gate.journal.room_delegations[manager] for room in rule.rooms.ids}

        registration = await prepare(registered_prompt)
        assert (await save(registered_prompt, registration["approval"]))[0] == 200
        assert targets() == {first}
        await client.until(owner, "room")
        await rename(first, "이전 담당 방")
        await rename(second, "담당 방")
        await gate.disconnect()
        assert await gate.connect()
        owner, _ = await client.open(token=credentials["token"], features=["rooms"])
        async with http.get(path("permission-policy")) as response:
            restored = await response.json()
        assert restored["prompt"] == registered_prompt and first in restored["delegation_detail"]
        assert second not in restored["delegation_detail"] and targets() == {first}

        role_only = restored["prompt"] + "\n업무 지침: 새 관리실 지침"
        head = gate.journal.head
        preview = await prepare(role_only)
        assert "관리실 위임 · 유지" in preview["detail"] and first in preview["detail"]
        assert second not in preview["detail"] and gate.journal.head == head
        status, saved = await save(role_only, preview["approval"])
        assert status == 200 and saved["revision"] == head + 1 and saved["prompt"] == role_only
        assert gate.journal.rooms[manager]["description"] == "새 관리실 지침" and targets() == {first}
        assert ROOM_DELEGATIONS_META not in gate.journal.records[-1]["_meta"]

        explicit = role_only + f"\n위임 등록: ID {second} / 업무 지침 편집 / 직접 적용"
        head = gate.journal.head
        new_target = await prepare(explicit)
        before, after = new_target["detail"].split("관리실 위임 · 변경\n현재\n", 1)[1].split("\n변경 후\n", 1)
        assert first in before and second not in before and first in after and second in after
        assert gate.journal.head == head and targets() == {first}
        status, saved = await save(explicit, new_target["approval"])
        assert status == 200 and saved["revision"] == head + 1 and targets() == {first, second}

        stale_role = "업무 지침: 회수 전에 미리 본 후속 지침"
        stale_approval = (await prepare(stale_role))["approval"]
        revocation = f"위임 회수: ID {first} / 업무 지침 편집 / 직접 적용"
        withdraw = await prepare(revocation)
        assert (await save(revocation, withdraw["approval"]))[0] == 200 and targets() == {second}
        head = gate.journal.head
        assert (await save(explicit, new_target["approval"]))[0] == 409
        assert (await save(stale_role, stale_approval))[0] == 409
        assert gate.journal.head == head and targets() == {second}

        revised = revocation + "\n업무 지침: 권한을 회수한 뒤의 지침"
        after_revoke = await prepare(revised)
        assert after_revoke["status"] == "preview" and "관리실 위임 · 유지" in after_revoke["detail"]
        assert first not in after_revoke["detail"] and second in after_revoke["detail"]
        status, saved = await save(revised, after_revoke["approval"])
        assert status == 200 and saved["revision"] == head + 1 and targets() == {second}
        assert gate.journal.rooms[manager]["description"] == "권한을 회수한 뒤의 지침"
