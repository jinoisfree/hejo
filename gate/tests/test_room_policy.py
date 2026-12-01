import asyncio

import pytest
from aiohttp import ClientSession

from gate.journal import HejoJournalError, Journal
from gate.room_catalog import RoomCatalogUnsupported
from gate.room_delegation import ItemKind, Permission, RoomPolicy, Scope
from gate.room_policy import ROOM_POLICY_META, StoredRoomPolicy
from gate.tests.test_rooms import command, create


@pytest.mark.asyncio
async def test_room_policy_reopens_original_and_policy_records_in_one_journal(tmp_path):
    original = {"id": "sample-room", "title": "기존 방", "description": "기존 지침",
                "members": ["alpha", "beta"], "lead": "alpha", "archived": False, "picture": None}
    frame = {"v": 1, "type": "room", "room": original}
    initial = Journal(tmp_path)
    initial.open()
    try:
        assert (await initial.append(frame))["seq"] == 1
    finally:
        initial.close()

    stored = StoredRoomPolicy("가이드북 전체 수정 허용", RoomPolicy("기존 지침", (
        Permission(ItemKind.GUIDEBOOK, Scope(all_ids=True), None),
    )))
    reader = Journal(tmp_path)
    reader.open()
    try:
        assert reader.rooms == {"sample-room": original} and reader.room_policies == {}
        assert reader.head == 1
        with pytest.raises(HejoJournalError, match="invalid_room_policy"):
            await reader.append(frame, {ROOM_POLICY_META: {**stored.encode(), "v": 2}})
        assert reader.head == 1
        assert await reader.append(frame, {ROOM_POLICY_META: stored.encode()}) == {**frame, "seq": 2}
        renamed = {**original, "title": "새 이름"}
        assert (await reader.append({**frame, "room": renamed}))["seq"] == 3
    finally:
        reader.close()

    reopened = Journal(tmp_path)
    reopened.open()
    try:
        assert reopened.room_revisions == {"sample-room": 3} and reopened.head == 3
        assert reopened.rooms == {"sample-room": renamed}
        assert reopened.room_policies == {"sample-room": stored}
        assert reopened.page(0) == [{**frame, "seq": 1}, {**frame, "seq": 2},
                                    {**frame, "room": renamed, "seq": 3}]
        await reopened.append({"v": 1, "type": "room_delete", "room": "sample-room"})
        assert reopened.room_policies == {} and reopened.head == 4
    finally:
        reopened.close()


@pytest.mark.asyncio
async def test_room_permission_requires_matching_approval_and_replays_revoke(gate, client):
    ws, welcome = await client.pair(features=["rooms"])
    other, paired = await client.pair(features=["rooms"])
    room_id = await create(client, ws)
    assert (await client.read(other))["type"] == "room"
    initial = gate.journal.rooms[room_id]
    prompt = "업무 지침: 저장할 지침\n가이드북 전체 수정 허용. 도구 전체 수정 허용"

    def url(operation):
        return f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room_id}/{operation}"

    async with ClientSession(trust_env=False) as http:
        route = url("permission-policy")

        async def call(method, location, token, body=None):
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            async with http.request(method, location, headers=headers, json=body) as response:
                return response.status, await response.json() if response.status == 200 else None

        token = welcome["token"]
        assert (await call("GET", route, None))[0] == 401
        default = {"revision": 1, "prompt": None, "scopes": {}}
        assert await call("GET", route, token) == (200, default)

        async def prepare(draft):
            status, result = await call("POST", url("permission-preview"), token, {"prompt": draft, "prepare": True})
            assert status == 200 and result["status"] == "preview"
            return result["approval"]

        grant = {"prompt": prompt, "reauth": True, "approval": await prepare(prompt)}
        assert (await call("PUT", route, None, grant))[0] == 401
        assert (await call("PUT", route, token, {**grant, "reauth": False}))[0] == 403
        assert (await call("PUT", route, paired["token"], grant))[0] == 409
        assert (await call("PUT", route, token, {**grant, "prompt": prompt + "."}))[0] == 409
        assert gate.journal.head == 1 and gate.journal.rooms[room_id] == initial

        assert await call("PUT", route, token, grant) == (
            200, {"revision": 2, "prompt": prompt, "scopes": {"guidebook": "all", "tool": "all"}},
        )
        modified = (await client.read(ws))["room"]
        assert modified["description"] == "저장할 지침"
        assert await client.read(other) == {"v": 1, "type": "room", "room": modified, "seq": 2}
        assert (await call("PUT", route, token, grant))[0] == 409
        revoke = "가이드북 수정 권한 모두 회수"
        outdated = {"prompt": revoke, "reauth": True, "approval": await prepare(revoke)}
        await ws.send_json(command("room_save", id=room_id, title="다른 이름", members=["alpha", "beta"], lead="alpha"))
        assert (await client.read(ws))["seq"] == 3
        assert (await call("PUT", route, token, outdated))[0] == 409
        assert gate.journal.head == 3
        assert gate.journal.room_policies[room_id].prompt == prompt

        expected = {"revision": 4, "prompt": revoke, "scopes": {"guidebook": [], "tool": "all"}}
        approval = await prepare(revoke)
        assert await call("PUT", route, token, {**outdated, "approval": approval}) == (200, expected)
        await gate.disconnect()
        assert await gate.connect()
        assert await call("GET", url("permission-policy"), token) == (200, expected)
        assert gate.journal.head == 4 and gate.journal.rooms[room_id]["title"] == "다른 이름"
        assert gate.journal.rooms[room_id]["description"] == "저장할 지침"
        audit = [row["outcome"] for row in gate.server.agent_management.audit.rows()
                 if row["connection"] == "room_permission"]
        assert audit == ["requested", "saved", "requested", "saved"]


@pytest.mark.asyncio
@pytest.mark.parametrize("initial_prompt", [
    "업무 지침: 첫 지침\n도구 전체 수정 허용",
    "도구 전체 수정 허용. 업무 지침: 첫 지침",
])
async def test_permission_reedit_preserves_role_from_another_device(gate, client, initial_prompt):
    first, owner = await client.pair(features=["rooms"])
    second, _ = await client.pair(features=["rooms"])
    room_id = await create(client, first)
    await client.read(second)
    permission_only = initial_prompt + "\n가이드북 전체 수정 허용"
    explicit_change = "업무 지침: 의도한 새 지침\n가이드북 수정 권한 모두 회수"

    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + owner["token"]}) as http:
        def url(operation):
            return f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room_id}/{operation}"

        async def prepare(draft):
            async with http.post(url("permission-preview"), json={"prompt": draft, "prepare": True}) as response:
                assert response.status == 200
                result = await response.json()
                assert result["status"] == "preview"
                return result

        async def save(draft, approval):
            async with http.put(url("permission-policy"), json={
                "prompt": draft, "approval": approval["approval"], "reauth": True,
            }) as response:
                assert response.status == 200
                return await response.json()

        async def stored():
            async with http.get(url("permission-policy")) as response:
                assert response.status == 200
                return await response.json()

        await save(initial_prompt, await prepare(initial_prompt))
        assert (await client.read(second))["room"]["description"] == "첫 지침"
        await first.close()
        await second.send_json(command("room_save", id=room_id, title="시험 방", description="다른 기기의 최신 지침",
                                       members=["alpha", "beta"], lead="alpha"))
        assert (await client.read(second))["room"]["description"] == "다른 기기의 최신 지침"

        first, reopened = await client.open(token=owner["token"], features=["rooms"])
        assert any(room["id"] == room_id and room["description"] == "다른 기기의 최신 지침"
                   for room in reopened["rooms"])
        assert await stored() == {"revision": 3, "prompt": initial_prompt, "scopes": {"tool": "all"}}

        keep_preview = await prepare(permission_only)
        assert gate.journal.head == 3
        both = {"guidebook": "all", "tool": "all"}
        assert await save(permission_only, keep_preview) == {"revision": 4, "prompt": permission_only, "scopes": both}
        assert gate.journal.rooms[room_id]["description"] == "다른 기기의 최신 지침"
        assert (await client.read(first))["room"]["description"] == "다른 기기의 최신 지침"
        assert "업무 지침 · 유지\n다른 기기의 최신 지침" in keep_preview["detail"]

        # The raw prompt still contains the older wording after a permission-only save.
        revocation_draft = initial_prompt + "\n가이드북 수정 권한 모두 회수"
        assert "업무 지침 · 유지\n다른 기기의 최신 지침" in (await prepare(revocation_draft))["detail"]
        change_preview = await prepare(explicit_change)
        assert "업무 지침 · 변경\n현재\n다른 기기의 최신 지침\n변경 후\n의도한 새 지침" in change_preview["detail"]
        assert gate.journal.head == 4 and (await stored())["prompt"] == permission_only
        final = {"revision": 5, "prompt": explicit_change, "scopes": {"guidebook": [], "tool": "all"}}
        assert await save(explicit_change, change_preview) == final

        await gate.disconnect()
        assert await gate.connect()
        assert await stored() == final
        assert gate.journal.head == 5 and gate.journal.rooms[room_id]["description"] == "의도한 새 지침"


@pytest.mark.asyncio
async def test_named_workshop_original_is_bound_to_room_approval(gate, client):
    ws, owner = await client.pair(features=["rooms"])
    room_id = await create(client, ws)
    prompt = "‘실험 지침’ 가이드북만 수정할 수 있다. 도구는 사용만 한다."
    calls = []
    originals = {"workshop-guide-a": "실험 지침"}
    supported = False

    async def workshop_originals(room, kinds):
        calls.append((room, kinds))
        if not supported:
            raise RoomCatalogUnsupported
        return {ItemKind.GUIDEBOOK: dict(originals)}

    async def employee_shelf(*scope):
        pytest.fail("original-edit policy must not consult the employee shelf")

    gate.room_catalog = employee_shelf
    gate.workshop_originals = workshop_originals
    base = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room_id}"
    async with ClientSession(trust_env=False) as http:
        async with http.post(base + "/permission-preview", json={"prompt": prompt, "prepare": True}) as response:
            assert response.status == 401 and calls == []
        http.headers["Authorization"] = "Bearer " + owner["token"]

        async def prepare(draft=prompt):
            async with http.post(base + "/permission-preview", json={"prompt": draft, "prepare": True}) as response:
                assert response.status == 200
                return await response.json()

        async def save(approval):
            async with http.put(base + "/permission-policy", json={
                "prompt": prompt, "approval": approval, "reauth": True,
            }) as response:
                return response.status, await response.json() if response.status == 200 else None

        unsupported = await prepare()
        assert unsupported["status"] == "unavailable" and "approval" not in unsupported
        supported = True
        originals["workshop-guide-duplicate"] = "실험 지침"
        duplicate = await prepare()
        assert duplicate["status"] == "rewrite" and "이름이 같은" in duplicate["detail"] and "approval" not in duplicate
        originals.pop("workshop-guide-duplicate")
        unique = await prepare()
        assert unique["status"] == "preview" and "가이드북 · 실험 지침만 수정 허용" in unique["detail"]
        assert "가이드북 원본 ID · workshop-guide-a" in unique["detail"]
        assert gate.journal.head == 1 and gate.journal.room_policies == {}

        originals = {"workshop-guide-b": "실험 지침"}
        assert (await save(unique["approval"]))[0] == 409
        assert gate.journal.head == 1 and gate.journal.room_policies == {}
        assert not [row for row in gate.server.agent_management.audit.rows() if row["connection"] == "room_permission"]
        replacement = await prepare()
        assert "가이드북 원본 ID · workshop-guide-b" in replacement["detail"]
        assert replacement["approval"] != unique["approval"]
        expected = {"revision": 2, "prompt": prompt, "scopes": {"guidebook": ["workshop-guide-b"], "tool": []}}
        assert await save(replacement["approval"]) == (200, expected)
        assert (await client.read(ws))["seq"] == 2
        await gate.disconnect()
        assert await gate.connect()
        async with http.get(f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room_id}/permission-policy") as response:
            assert response.status == 200 and await response.json() == expected
        assert gate.journal.head == 2
        assert calls == [(room_id, frozenset({ItemKind.GUIDEBOOK}))] * 6


@pytest.mark.asyncio
@pytest.mark.parametrize(("method", "expected"), [("POST", 401), ("PUT", 409)])
async def test_original_lookup_rechecks_device_and_room_after_await(gate, client, method, expected):
    first, owner = await client.pair(features=["rooms"])
    second, _ = await client.pair(features=["rooms"])
    room_id = await create(client, first)
    await client.read(second)
    entered, release = asyncio.Event(), asyncio.Event()
    held = False

    async def workshop_originals(room, kinds):
        assert room == room_id and kinds == frozenset({ItemKind.TOOL})
        if held:
            entered.set()
            await release.wait()
        return {ItemKind.TOOL: {"workshop-tool-a": "확인"}}

    gate.workshop_originals = workshop_originals
    base = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room_id}"
    prompt = "확인 도구만 수정할 수 있다"
    preview = {"prompt": prompt, "prepare": True}
    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + owner["token"]}) as http:
        if method == "PUT":
            async with http.post(base + "/permission-preview", json=preview) as response:
                approval = (await response.json())["approval"]
            path = "/permission-policy"
            body = {"prompt": prompt, "reauth": True, "approval": approval}
        else:
            path, body = "/permission-preview", preview
        held = True

        async def request():
            async with http.request(method, base + path, json=body) as response:
                return response.status

        pending = asyncio.create_task(request())
        try:
            await asyncio.wait_for(entered.wait(), 3)
            if method == "POST":
                gate.auth.revoke(owner["device_id"])
                head = 1
            else:
                await second.send_json(command("room_save", id=room_id, title="조회 중에 바꾼 방",
                                               members=["alpha", "beta"], lead="alpha"))
                assert (await client.read(second))["seq"] == 2
                head = 2
        finally:
            release.set()
            result = await pending
        assert result == expected
        assert gate.journal.head == head and gate.journal.room_policies == {}


@pytest.mark.asyncio
@pytest.mark.parametrize(("kind", "label"), [(ItemKind.GUIDEBOOK, "가이드북"), (ItemKind.TOOL, "도구")])
async def test_original_edit_reopens_saved_scope_without_following_reused_name(gate, client, kind, label):
    first, owner = await client.pair(features=["rooms"])
    room_id = await create(client, first)
    a, b = f"workshop.{kind.value}-a", f"workshop.{kind.value}-b"
    originals = {a: "작업 절차"}
    calls = []

    async def workshop_originals(room, kinds):
        calls.append((room, kinds))
        return {kind: dict(originals)}

    gate.workshop_originals = workshop_originals
    saved_prompt = f"‘작업 절차’ {label}만 수정할 수 있다."
    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + owner["token"]}) as http:
        def path(leaf):
            return f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room_id}/{leaf}"

        async def prepare(draft):
            async with http.post(path("permission-preview"), json={"prompt": draft, "prepare": True}) as response:
                assert response.status == 200
                return await response.json()

        async def save(draft, preview):
            async with http.put(path("permission-policy"), json={
                "prompt": draft, "approval": preview["approval"], "reauth": True,
            }) as response:
                assert response.status == 200
                return await response.json()

        async def read_state():
            async with http.get(path("permission-policy")) as response:
                assert response.status == 200
                return await response.json()

        initial = await prepare(saved_prompt)
        assert f"{label} 원본 ID · {a}" in initial["detail"]
        saved = await save(saved_prompt, initial)
        assert saved["scopes"] == {kind.value: [a]}
        assert calls == [(room_id, frozenset({kind}))] * 2

        originals = {b: "작업 절차"}
        await gate.disconnect()
        assert await gate.connect()
        _, welcome = await client.open(token=owner["token"], features=["rooms"])
        assert any(room["id"] == room_id for room in welcome["rooms"])
        assert await read_state() == saved

        role_only = saved["prompt"] + "\n업무 지침: 최신 업무 지침"
        head = gate.journal.head
        kept = await prepare(role_only)
        assert kept["status"] == "preview" and f"{label} 원본 ID · {a}" in kept["detail"]
        assert b not in kept["detail"] and "업무 지침 · 변경" in kept["detail"]
        assert gate.journal.head == head
        preserved = await save(role_only, kept)
        assert preserved["scopes"] == {kind.value: [a]} and preserved["revision"] == head + 1
        assert len(calls) == 2 and gate.journal.rooms[room_id]["description"] == "최신 업무 지침"

        replacement = f"원본 ID “{b}” {label}만 수정할 수 있다."
        head = gate.journal.head
        changed = await prepare(replacement)
        assert changed["status"] == "preview"
        assert f"{label} 이전 원본 ID · {a}" in changed["detail"]
        assert f"{label} 원본 ID · {b}" in changed["detail"]
        assert gate.journal.head == head and await read_state() == preserved
        after = await save(replacement, changed)
        assert after["scopes"] == {kind.value: [b]} and after["revision"] == head + 1 and len(calls) == 4

        revoke = f"{label} 수정 권한 모두 회수"
        withdrawal = await prepare(revoke)
        assert "수정 불가 (변경)" in withdrawal["detail"] and await read_state() == after
        removed = await save(revoke, withdrawal)
        assert removed["scopes"] == {kind.value: []} and removed["revision"] == head + 2 and len(calls) == 4
