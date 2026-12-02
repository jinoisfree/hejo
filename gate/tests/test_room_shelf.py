"""Exercise the authenticated shelf projection without an installed team-kit."""
import asyncio
from contextlib import AsyncExitStack
import json
import os
import sys
from uuid import uuid4

from aiohttp import ClientSession
import pytest

from gate.tests.test_rooms import command, create
from gate.tests.room_catalog_fixture import fixture_catalog, install_room_catalog, process_exited
from gate.tests.test_room_request_flow import until


@pytest.mark.asyncio
async def test_shelf_requires_a_current_room_member_and_projects_only_item_metadata(gate, client):
    ws, welcome = await client.pair(features=["rooms"])
    room_id = await create(client, ws)
    thread = str(uuid4())
    await gate.send("room:" + room_id, "합성 질문", metadata={"hermes_profile": "alpha", "thread_id": thread})
    await client.read(ws)
    room_url = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room_id}"
    route = f"{room_url}/threads/{thread}/shelf"
    calls = []
    released, started = asyncio.Event(), asyncio.Event()

    async def provider(room, employee, selected_thread):
        calls.append((room, employee, selected_thread))
        if employee == "beta":
            started.set()
            await released.wait()
        return [{"kind": "guidebook", "id": "guide", "title": "합성 지침", "internal": "excluded"}]

    async with ClientSession(trust_env=False) as session:
        async with session.get(route + "/alpha") as response:
            assert response.status == 401
        session.headers["Authorization"] = "Bearer " + welcome["token"]
        async with session.get(route + "/alpha") as response:
            assert response.status == 501
        gate.room_catalog = provider
        async with session.get(f"{room_url}/shelf/alpha", params={"thread": thread}) as response:
            assert response.status == 404
        async with session.get(f"{room_url}/threads/shelf/alpha") as response:
            assert response.status == 404
        async with session.get(route + "/default") as response:
            assert response.status == 403
        async with session.get(route + "/alpha") as response:
            assert response.status == 200 and response.headers["Cache-Control"] == "no-store"
            assert await response.json() == {"items": [{"kind": "guidebook", "id": "guide", "title": "합성 지침", "pinned": False}]}

        async def pending_read():
            async with session.get(route + "/beta") as response:
                return response.status

        read = asyncio.create_task(pending_read())
        try:
            await asyncio.wait_for(started.wait(), 2)
            await ws.send_json(command("room_archive", id=room_id, archived=True))
            assert (await client.read(ws))["room"]["archived"]
            head = gate.journal.head
            released.set()
            assert await read == 403
            async with session.get(route + "/alpha") as response:
                assert response.status == 403
            assert gate.journal.head == head
        finally:
            released.set()
            await asyncio.gather(read, return_exceptions=True)
    assert calls == [(room_id, "alpha", thread), (room_id, "beta", thread)]


@pytest.mark.asyncio
@pytest.mark.parametrize("authority", ["gate", "hub"])
async def test_shelf_withholds_pending_items_after_device_revocation(gate, client, tmp_path, authority):
    async with AsyncExitStack() as stack:
        if authority == "hub":
            from hub.server import Hub

            hub = Hub(tmp_path / "shelf-hub")
            await hub.start(["127.0.0.1"], 0)
            stack.push_async_callback(hub.stop)
            account, password = "fixture-member", "isolated fixture passphrase"
            first = hub.store.signup(account, password, "first")
            second = hub.store.login(account, password, "second")
            gate.hub.url = f"http://127.0.0.1:{hub.port}"
            gate.hub.key = hub.store.link(account, password)
            ws, first_welcome = await client.open(token=first["token"], features=["rooms"])
            _, second_welcome = await client.open(token=second["token"], features=["rooms"])
            assert first_welcome["device_id"] == first["device_id"]
            assert second_welcome["device_id"] == second["device_id"]
            revoke = hub.store.revoke
        else:
            ws, first = await client.pair(features=["rooms"])
            _, second = await client.pair(features=["rooms"])
            revoke = gate.auth.revoke
        assert first["device_id"] != second["device_id"]
        assert first["token"] != second["token"]

        room = await create(client, ws)
        thread = str(uuid4())
        sent = await gate.send("room:" + room, "합성 질문", metadata={"hermes_profile": "alpha", "thread_id": thread})
        assert sent.success
        await client.read(ws)
        scope = (room, "alpha", thread)
        route = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room}/threads/{thread}/shelf/alpha"
        calls = []
        started, release = asyncio.Event(), asyncio.Event()
        item = {"kind": "tool", "id": "sample-pending-tool", "title": "시험 선반 항목"}

        async def provider(*selected_scope):
            calls.append(selected_scope)
            if len(calls) == 2:
                started.set()
            await release.wait()
            return [item]

        gate.room_catalog = provider
        session = await stack.enter_async_context(ClientSession(trust_env=False))

        async def read(device):
            async with session.get(route, headers={"Authorization": "Bearer " + device["token"]}) as response:
                return response.status, await response.text()

        pending = [asyncio.create_task(read(device)) for device in (first, second)]
        try:
            await asyncio.wait_for(started.wait(), 3)
            assert not any(task.done() for task in pending)
            assert calls == [scope, scope]
            head = gate.journal.head
            revoke(first["device_id"])
            release.set()
            revoked, allowed = await asyncio.gather(*pending)
            assert revoked[0] == 401
            assert item["id"] not in revoked[1] and item["title"] not in revoked[1]
            assert allowed[0] == 200 and json.loads(allowed[1]) == {"items": [{**item, "pinned": False}]}
            assert (await read(first))[0] == 401
            # The successful response leaves this device's hub cache warm.
            revoke(second["device_id"])
            assert (await read(second))[0] == 401
            assert calls == [scope, scope] and gate.journal.head == head
            print(f"SHELF_DEVICE_REVOKE authority={authority} revoked=401 valid=200 items=0/1 seq_unchanged=1")
        finally:
            release.set()
            await asyncio.gather(*pending, return_exceptions=True)


@pytest.mark.asyncio
async def test_shelf_disposes_a_pending_result_after_thread_deletion(gate, client):
    ws, welcome = await client.pair(features=["rooms"])
    room_id = await create(client, ws)
    other_room = await create(client, ws)
    thread = str(uuid4())
    await gate.send("room:" + room_id, "삭제할 질문", metadata={"hermes_profile": "alpha", "thread_id": thread})
    await client.read(ws)
    route = f"http://127.0.0.1:{gate.server.port}/v1/rooms"
    calls = []
    started, release = asyncio.Event(), asyncio.Event()

    async def provider(*scope):
        calls.append(scope)
        started.set()
        await release.wait()
        return [{"kind": "tool", "id": "old", "title": "오래된 도구"}]

    gate.room_catalog = provider
    headers = {"Authorization": "Bearer " + welcome["token"]}
    selected = f"{route}/{room_id}/threads/{thread}/shelf/alpha"
    async with ClientSession(headers=headers, trust_env=False) as session:
        async with session.get(f"{route}/{other_room}/threads/{thread}/shelf/alpha") as response:
            assert response.status == 403
        async with session.get(f"{route}/{room_id}/threads/{uuid4()}/shelf/alpha") as response:
            assert response.status == 403
        read = asyncio.create_task(session.get(selected))
        try:
            await asyncio.wait_for(started.wait(), 2)
            await ws.send_json(command("thread_delete", room=room_id, thread=thread, id=str(uuid4())))
            assert (await client.read(ws))["scope"] == "thread"
            release.set()
            async with await read as response:
                assert response.status == 403
            async with session.get(selected) as response:
                assert response.status == 403
        finally:
            release.set()
            await asyncio.gather(read, return_exceptions=True)
    assert calls == [(room_id, "alpha", thread)]


@pytest.mark.asyncio
@pytest.mark.parametrize(("scenario", "status"), [
    ("success", 200), ("unsupported_version", 501), ("missing", 501), ("error", 503), ("timeout", 503), ("cancel", None),
])
async def test_shelf_process_uses_authenticated_scope_and_reaps_children(gate, client, tmp_path, scenario, status):
    ws, welcome = await client.pair(features=["rooms"])
    room = await create(client, ws)
    other = await create(client, ws)
    thread = str(uuid4())
    assert (await gate.send("room:" + room, "시험 스레드", metadata={"hermes_profile": "alpha", "thread_id": thread})).success
    await client.read(ws)
    head = gate.journal.head
    request_log = tmp_path / "invocation.json"
    pid_file = request_log.with_suffix(".pid")
    executable = install_room_catalog(tmp_path / "bin", "timeout" if scenario == "cancel" else scenario, request_log)
    gate.room_catalog = fixture_catalog(executable, env={"HERMES_HOME": os.environ["HERMES_HOME"]},
                                       timeout=4 if scenario == "cancel" else 1)
    base = f"http://127.0.0.1:{gate.server.port}/v1/rooms"
    path = f"{base}/{room}/threads/{thread}/shelf/alpha"
    async with ClientSession(trust_env=False) as session:
        async with session.get(path) as response:
            assert response.status == 401
        session.headers["Authorization"] = "Bearer " + welcome["token"]
        async with session.get(f"{base}/{other}/threads/{thread}/shelf/alpha") as response:
            assert response.status == 403
        assert not request_log.exists()
        if scenario == "cancel":
            async def get():
                async with session.get(path) as response:
                    await response.read()

            pending = asyncio.create_task(get())
            try:
                await until(pid_file.exists)
                pid = int(pid_file.read_text())
                assert not process_exited(pid)
                pending.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await pending
                # Cleanup must happen before either the child or GET deadline.
                async with asyncio.timeout(2):
                    while not process_exited(pid):
                        await asyncio.sleep(.01)
            finally:
                pending.cancel()
                await asyncio.gather(pending, return_exceptions=True)
        else:
            async with session.get(path) as response:
                assert response.status == status and response.headers["Cache-Control"] == "no-store"
                if status == 200:
                    assert await response.json() == {"items": [
                        {"kind": "tool", "id": "sample-tool", "title": "시험 도구", "pinned": False},
                        {"kind": "guidebook", "id": "sample-guide", "title": "시험 가이드북", "pinned": False},
                    ]}
                else:
                    data = await response.text()
                    assert "sample-tool" not in data and "synthetic catalog error" not in data
            if scenario == "timeout":
                assert process_exited(int(pid_file.read_text()))
        if scenario == "missing":
            assert not request_log.exists()
        else:
            assert json.loads(request_log.read_text()) == {"version": 1, "room": room, "thread": thread, "profile": "alpha"}
        assert gate.journal.head == head
        print(f"ROOM_CATALOG_PROCESS scenario={scenario} status={status} seq_unchanged=1")


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel", [False, True], ids=["timeout", "disconnect"])
async def test_shelf_reaps_only_its_processes_with_inherited_stdout(gate, client, tmp_path, cancel):
    ws, welcome = await client.pair(features=["rooms"])
    room = await create(client, ws)
    thread = str(uuid4())
    assert (await gate.send("room:" + room, "시험 스레드",
                            metadata={"hermes_profile": "alpha", "thread_id": thread})).success
    await client.read(ws)
    head = gate.journal.head
    request_log = tmp_path / "invocation.json"
    pid_file = request_log.with_suffix(".pid")
    executable = install_room_catalog(tmp_path / "bin", "inherited_stdout", request_log)
    gate.room_catalog = fixture_catalog(executable, env={"HERMES_HOME": os.environ["HERMES_HOME"]},
                                       timeout=4.5 if cancel else 1)
    path = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room}/threads/{thread}/shelf/alpha"
    headers = {"Authorization": "Bearer " + welcome["token"]}
    unrelated = await asyncio.create_subprocess_exec(
        sys.executable, "-c", "import time; time.sleep(20)", start_new_session=True,
    )
    try:
        async with ClientSession(headers=headers, trust_env=False) as session:
            async def lookup():
                async with session.get(path) as response:
                    await response.read()
                    return response.status

            clock = asyncio.get_running_loop().time
            started = clock()
            pending = asyncio.create_task(lookup())
            try:
                await until(pid_file.exists)
                helper = int(pid_file.read_text())
                assert not process_exited(helper)
                if cancel:
                    started = clock()
                    pending.cancel()
                    with pytest.raises(asyncio.CancelledError):
                        await pending
                else:
                    assert await pending == 503
                elapsed = clock() - started
                print(f"INHERITED_STDOUT cancel={int(cancel)} elapsed={elapsed:.3f} "
                      f"helper_exited={int(process_exited(helper))} unrelated_alive={int(not process_exited(unrelated.pid))}",
                      flush=True)
                async with asyncio.timeout(max(.01, 2.5 - elapsed)):
                    while not process_exited(helper):
                        await asyncio.sleep(.01)
                assert clock() - started < 2.5
                assert unrelated.returncode is None and not process_exited(unrelated.pid)
                assert gate.journal.head == head
                print(f"INHERITED_STDOUT_REAPED cancel={int(cancel)} total={clock() - started:.3f} "
                      "unrelated_alive=1 seq_unchanged=1", flush=True)
            finally:
                pending.cancel()
                await asyncio.gather(pending, return_exceptions=True)
    finally:
        if unrelated.returncode is None:
            unrelated.kill()
        await unrelated.wait()
