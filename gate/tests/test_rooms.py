"""AT70/71: durable room boundary, projection/privacy, routing and restart cleanup."""
import asyncio
import uuid
from unittest.mock import patch
import pytest
from gate.tests.support import airport, registered, gate, client, runner, wait_for_turns
from gate.journal import HejoJournalError
from gate.adapter import HejoAdapter
from gateway.config import PlatformConfig


def command(kind, **values):
    return {'v':1,'type':kind,**values}


async def create(client, ws):
    await ws.send_json(command('room_save',title='시험 방',members=['alpha','beta'],lead='alpha'))
    frame = await client.read(ws)
    assert frame['type'] == 'room'
    return frame['room']['id']


@pytest.mark.asyncio
async def test_at70_room_lifecycle_broadcast_compatibility_and_seq(gate, client):
    ws, welcome = await client.pair(features=['rooms'])
    other, _ = await client.open(token=welcome['token'],features=['rooms'])
    old, _ = await client.open(token=welcome['token'])
    room = await create(client,ws)
    assert (await client.read(other))['room']['id'] == room
    legacy = await client.read(old)
    assert legacy == {'v':1,'type':'delete','seq':1,'msg_id':'room:'+room}
    for kind, fields in [('room_save',dict(title='새 이름',description='설명',members=['alpha','beta'],lead='beta')),
                         ('room_archive',dict(archived=True)),('room_archive',dict(archived=False))]:
        await ws.send_json(command(kind,id=room,**fields))
        assert (await client.read(ws))['type'] == 'room'
        assert (await client.read(other))['type'] == 'room'
        assert (await client.read(old))['type'] == 'delete'
    thread=str(uuid.uuid4())
    result=await gate.send('room:'+room,'hidden group body',metadata={'hermes_profile':'beta','thread_id':thread})
    msg=await client.read(ws);assert msg['room']==room and msg['employee']=='beta'
    await client.read(other);assert 'text' not in await client.read(old)
    await gate.edit_message('room:'+room,result.message_id,'secret edited',finalize=True)
    edited=await client.read(ws);await client.read(other);assert (await client.read(old))['type']=='delete'
    await gate.set_reply_state(result.message_id,'asked')
    await client.read(ws);await client.read(other);await client.read(old)
    await ws.send_json(command('room_delete',id=room))
    point=await client.read(ws);assert point=={'v':1,'type':'room_deleted','seq':gate.journal.head,'id':room}
    assert (await client.read(other))==point;assert (await client.read(old))['msg_id']=='room:'+room
    assert len([r for r in gate.journal.records if r['type']=='room_delete'])==1
    assert not [r for r in gate.journal.records if r['type']=='delete']
    page=gate.journal.page(0)
    assert [r['seq'] for r in page]==list(range(1,gate.journal.head+1))
    assert next(r for r in page if r['seq']==edited['seq'])=={'v':1,'type':'delete','seq':edited['seq'],'msg_id':result.message_id}
    assert all(r.get('room')=={'id':room,'deleted':True} for r in page if r['type']=='room')
    replay, new_welcome=await client.open(token=welcome['token'],features=['rooms'],since=0)
    assert new_welcome['rooms']==[]
    assert (await client.until(replay,'sync_done'))[:-1]==page
    legacy_replay,_=await client.open(token=welcome['token'],since=0)
    legacy_page=(await client.until(legacy_replay,'sync_done'))[:-1]
    assert all(r['type']=='delete' and 'text' not in r for r in legacy_page)
    assert [r['seq'] for r in legacy_page]==list(range(1,gate.journal.head+1))
    assert gate.journal.message(result.message_id) is None
    for kind,fields in [('room_save',dict(title='revive',members=['alpha','beta'],lead='alpha')),
                         ('send',dict(employee='alpha',room=room,text='no',client_msg_id=str(uuid.uuid4())))]:
        await ws.send_json(command(kind,id=room,**fields));assert (await client.read(ws))['code']=='room_deleted'


@pytest.mark.asyncio
async def test_staged_room_reader_replays_empty_archive_and_refuses_reopen(gate, client):
    room = {"id": str(uuid.uuid4()), "title": "Fixture", "description": "",
            "members": ["alpha"], "lead": "alpha", "archived": False, "picture": None}
    await gate.journal.append(command("room", room=room))
    archived = {**room, "members": [], "lead": None, "archived": True}
    await gate.journal.append(command("room", room=archived))
    await gate.disconnect()
    assert await gate.connect()

    ws, welcome = await client.pair(features=["rooms", "room_membership"], since=0)
    assert welcome["rooms"] == [dict(archived, revision=2)]
    assert welcome["features"] == ["room_description_preserve"]
    replay = (await client.until(ws, "sync_done"))[:-1]
    assert [(frame["seq"], frame["room"]) for frame in replay] == [(1, room), (2, archived)]
    await ws.send_json(command("room_archive", id=room["id"], archived=False))
    assert (await client.read(ws))["code"] == "invalid_room"
    assert gate.journal.head == 2
    assert gate.journal.rooms[room["id"]] == archived


@pytest.mark.asyncio
async def test_reopen_single_member_room_alongside_existing_room(gate, client, runner, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    features = ["rooms", "room_membership"]
    gate.config.extra["room_membership_writes"] = True
    await gate.disconnect()
    assert await gate.connect()
    ws, welcome = await client.pair(features=features)
    assert "room_membership" in welcome["features"]
    existing = await create(client, ws)
    thread = str(uuid.uuid4())
    await gate.send("room:" + existing, "existing record",
                    metadata={"hermes_profile": "beta", "thread_id": thread})
    original = (await client.until(ws, "message"))[-1]
    await ws.send_json(command("room_save", title="Single", members=["alpha"], lead="alpha"))
    single = (await client.until(ws, "room"))[-1]["room"]["id"]
    single_thread = str(uuid.uuid4())
    await client.send(ws, room=single, thread=single_thread, text="before reopen")
    first = (await client.until(ws, "message"))[-1]
    await wait_for_turns(runner, 1)
    await ws.close()
    await gate.disconnect()
    assert await gate.connect()
    ws, restored = await client.open(token=welcome["token"], features=features, since=0)
    rooms = {r["id"]: r for r in restored["rooms"]}
    assert rooms[single]["members"] == ["alpha"] and rooms[single]["lead"] == "alpha"
    assert rooms[existing]["members"] == ["alpha", "beta"]
    replay = await client.until(ws, "sync_done")
    assert original in replay and first in replay
    await client.send(ws, room=single, thread=single_thread, text="after reopen")
    continued = (await client.until(ws, "message"))[-1]
    assert (continued["room"], continued["thread"], continued["text"]) == (single, single_thread, "after reopen")
    await wait_for_turns(runner, 2)
    assert runner.events[-1].source.profile == "alpha"


@pytest.mark.asyncio
async def test_negotiated_room_membership_lifecycle(gate, client, runner, tmp_path, monkeypatch):
    from gate.server import Connection

    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    features = ["rooms", "room_membership"]
    ws, welcome = await client.pair(features=features)
    assert welcome["features"] == ["room_description_preserve"]
    one = command("room_save", title="Fixture", members=["alpha"], lead="alpha")
    await ws.send_json(one)
    assert (await client.read(ws))["code"] == "invalid_room"
    assert gate.journal.head == 0
    await ws.close()

    gate.config.extra["room_membership_writes"] = True
    await gate.disconnect()
    assert await gate.connect()
    token = welcome["token"]
    ws, enabled = await client.open(token=token, features=features)
    assert enabled["features"] == ["room_membership", "room_description_preserve"]
    other, second_device = await client.pair(features=features)
    assert second_device["device_id"] != enabled["device_id"]
    legacy, _ = await client.open(token=token, features=["rooms"])
    await legacy.send_json(one)
    assert (await client.read(legacy))["code"] == "update_required"
    await ws.send_json({**one, "members": [], "lead": None})
    assert (await client.read(ws))["code"] == "invalid_room"

    waiting, release = asyncio.Event(), asyncio.Event()
    send = Connection.send

    async def pause_legacy_welcome(conn, frame):
        if frame["type"] == "welcome" and conn.features == {"rooms"}:
            waiting.set()
            await release.wait()
        await send(conn, frame)

    with monkeypatch.context() as during_welcome:
        during_welcome.setattr(Connection, "send", pause_legacy_welcome)
        connecting = asyncio.create_task(client.open(token=token, features=["rooms"]))
        try:
            await asyncio.wait_for(waiting.wait(), 5)
            await ws.send_json(one)
            upgrade = command("error", code="update_required", ref=None)
            assert await client.read(legacy) == upgrade
            pending_legacy, first = await asyncio.wait_for(connecting, 5)
            assert first == upgrade
            assert (await legacy.receive(timeout=5)).type.name == "CLOSE"
            assert (await pending_legacy.receive(timeout=5)).type.name == "CLOSE"
        finally:
            release.set()
            if not connecting.done():
                connecting.cancel()
                await asyncio.gather(connecting, return_exceptions=True)
    created = await client.read(ws)
    assert await client.read(other) == created
    room = created['room']['id']
    thread = str(uuid.uuid4())
    await client.send(ws, thread=thread, room=room)
    await client.read(ws)
    await client.read(other)
    await wait_for_turns(runner, 1)
    assert runner.events[-1].source.profile == "alpha"

    file = tmp_path / "example.txt"
    file.write_bytes(b"fixture attachment")
    reply = await gate.send_document("room:" + room, str(file), metadata={"hermes_profile": "alpha", "thread_id": thread})
    assert reply.success
    shared = (await client.until(ws, "message"))[-1]
    assert shared == (await client.until(other, "message"))[-1]
    edit = {**one, "id": room, "expected_revision": created["seq"], "members": ["alpha", "beta"]}
    await ws.send_json(edit)
    joined = (await client.until(ws, "room"))[-1]
    assert joined["room"]["members"] == ["alpha", "beta"]
    assert (await client.until(other, "room"))[-1] == joined
    await other.send_json({**edit, "title": "Stale edit"})
    rejected = await client.until(other, "error")
    assert [frame["code"] for frame in rejected if frame["type"] == "error"] == ["room_conflict"]
    assert all("seq" not in frame for frame in rejected)

    await client.send(ws, thread=thread, room=room, text="@beta hello")
    await client.until(ws, "message")
    await client.until(other, "message")
    await wait_for_turns(runner, 2)
    assert runner.events[-1].source.profile == "beta"
    await ws.send_json({**edit, "expected_revision": joined["seq"], "members": ["beta"]})
    reduced = (await client.until(ws, "room"))[-1]
    assert (await client.until(other, "room"))[-1] == reduced
    assert reduced["room"]["lead"] == "beta" and not reduced["room"]["archived"]
    await client.send(ws, room=room, thread=thread, employee="beta", text="@alpha excluded")
    await client.until(ws, "message")
    await client.until(other, "message")
    await wait_for_turns(runner, 3)
    assert [event.source.profile for event in runner.events] == ["alpha", "beta", "beta"]

    head = gate.journal.head
    await ws.send_json({**edit, "expected_revision": reduced["seq"], "members": [], "lead": None})
    rejected = await client.until(ws, "error")
    assert rejected[-1]["code"] == "invalid_room" and all("seq" not in frame for frame in rejected)
    assert gate.journal.head == head and gate.journal.rooms[room] == reduced["room"]

    # The management deletion test covers the writer for this stored archive.
    archived = await gate.journal.append(command("room", room={
        **reduced["room"], "members": [], "lead": None, "archived": True,
    }))
    await gate.server.broadcast(archived)
    assert (await client.until(ws, "room"))[-1] == archived
    assert (await client.until(other, "room"))[-1] == archived
    assert archived["room"]["members"] == [] and archived["room"]["lead"] is None and archived["room"]["archived"]
    await client.send(ws, room=room, thread=thread, employee="beta")
    assert (await client.read(ws))["code"] == "room_read_only"
    assert not (await gate.edit_message("room:" + room, reply.message_id, "late", finalize=True)).success
    assert gate.journal.head == archived["seq"]
    page = gate.journal.page(0)
    await ws.close()
    await other.close()
    gate.config.extra["room_membership_writes"] = False
    await gate.disconnect()
    assert await gate.connect()

    refused, rejection = await client.open(token=token, features=["rooms"], since=0)
    assert rejection["code"] == "update_required"
    assert (await refused.receive(timeout=5)).type.name == "CLOSE"
    replay, restored = await client.open(token=token, features=features, since=0)
    assert restored["features"] == ["room_description_preserve"]
    assert restored["rooms"] == [dict(archived["room"], revision=archived["seq"])]
    assert (await client.until(replay, "sync_done"))[:-1] == page
    assert next(frame for frame in page if frame.get("msg_id") == reply.message_id and frame["type"] == "message") == shared
    from aiohttp import ClientSession
    file_id = shared["files"][0]["file_id"]
    async with ClientSession(trust_env=False) as session:
        async with session.get(f"http://127.0.0.1:{gate.server.port}/v1/files/alpha/{file_id}",
                               headers={"Authorization": f"Bearer {token}"}) as downloaded:
            assert downloaded.status == 200
            assert await downloaded.read() == b"fixture attachment"
    await replay.send_json({**edit, "expected_revision": archived["seq"]})
    assert (await client.read(replay))["code"] == "room_writes_disabled"
    assert gate.journal.head == archived["seq"]


@pytest.mark.asyncio
async def test_rw03_local_single_room_closes_legacy_peers_and_preserves_role(gate, client):
    from aiohttp import ClientSession, UnixConnector

    members = ["alpha"]
    payload = {"title": "시험 방", "members": members, "lead": "alpha"}

    async def post_room():
        socket = str(gate.server.local.path)
        async with ClientSession(connector=UnixConnector(path=socket), trust_env=False) as session:
            async with session.post("http://localhost/local/v1/rooms", json=payload) as response:
                return response.status, await response.json()

    assert await post_room() == (400, {"error": "invalid_room"})
    assert gate.journal.head == 0
    gate.config.extra["room_membership_writes"] = True
    await gate.disconnect()
    assert await gate.connect()

    legacy, legacy_welcome = await client.pair(features=["rooms"])
    features = ["rooms", "room_membership"]
    ws, welcome = await client.pair(features=features)
    assert "room_membership" in welcome["features"]
    status, body = await post_room()
    assert status == 200 and body["created"]
    room = body["room"]
    assert (await client.read(legacy))["code"] == "update_required"
    assert (await legacy.receive(timeout=5)).type.name == "CLOSE"
    denied, rejection = await client.open(token=legacy_welcome["token"], features=["rooms"])
    assert rejection["code"] == "update_required"
    assert (await denied.receive(timeout=5)).type.name == "CLOSE"
    created = await client.read(ws)
    assert created["seq"] == gate.journal.head == 1
    assert created["room"] == gate.journal.rooms[room]
    assert created["room"]["members"] == members and created["room"]["lead"] == "alpha"

    async def save(revision, **fields):
        await ws.send_json({**command("room_save", id=room, **payload), "expected_revision": revision, **fields})
        return await client.read(ws)

    role = "시험 역할"
    assert (await save(1, description=role))["room"]["description"] == role
    assert await post_room() == (200, {"room": room, "created": False})
    assert gate.journal.head == 2 and gate.journal.rooms[room]["description"] == role
    renamed = await save(2, title="새 이름")
    assert renamed["seq"] == 3 and renamed["room"]["description"] == role
    cleared = await save(3, title="새 이름", description="")
    assert cleared["seq"] == 4 and cleared["room"]["description"] == ""
    await gate.disconnect()
    assert await gate.connect()
    assert gate.journal.head == 4 and gate.journal.rooms[room] == cleared["room"]
    assert [row["room"]["description"] for row in gate.journal.records] == ["", role, role, ""]


@pytest.mark.asyncio
async def test_at70_delete_failure_cleanup_restart_and_late_output(gate,client,tmp_path,caplog):
    ws,welcome=await client.pair(features=['rooms']);room=await create(client,ws);thread=str(uuid.uuid4())
    path=tmp_path/'fake.txt';path.write_text('fake bytes')
    exclusive=await gate.send_document('room:'+room,str(path),metadata={'hermes_profile':'alpha','thread_id':thread});await client.read(ws)
    shared=await gate.send_document('room:'+room,str(path),metadata={'hermes_profile':'beta','thread_id':thread});await client.read(ws)
    row=gate.journal.message(shared.message_id)
    await gate.send('beta','survives',metadata={'_hejo_files':row['files'],'_hejo_file_registration':row['_meta']['files']});await client.read(ws)
    exclusive_id=gate.journal.message(exclusive.message_id)['files'][0]['file_id'];shared_id=row['files'][0]['file_id']
    # Existing valid PNG fixture; only fake picture bytes are read.
    from gate.tests.test_pictures import png
    gate.server.pictures.put('room',room,png())
    original=gate.journal.append
    async def fail(frame,internal=None):
        if frame['type']=='room_delete':raise HejoJournalError('journal_write_failed')
        return await original(frame,internal)
    head=gate.journal.head
    with patch.object(gate.journal,'append',side_effect=fail):
        await ws.send_json(command('room_delete',id=room));assert (await client.read(ws))['code']=='journal_write_failed'
    assert gate.journal.head==head and room in gate.journal.rooms
    assert (gate.files.root/exclusive_id).exists() and gate.server.pictures.path('room',room).exists()
    with patch.object(gate.files,'cleanup',side_effect=OSError('injected cleanup failure')):
        await ws.send_json(command('room_delete',id=room));assert (await client.read(ws))['type']=='room_deleted'
    head=gate.journal.head
    assert not (await gate.send('room:'+room,'late',metadata={'hermes_profile':'alpha','thread_id':thread})).success
    assert not (await gate.edit_message('room:'+room,exclusive.message_id,'late',finalize=True)).success
    assert (await gate.edit_message('room:'+room,exclusive.message_id,'x'*70000,finalize=True)).error=='room_deleted_drop'
    await gate.send_typing('room:'+room,{'hermes_profile':'alpha','thread_id':thread})
    assert 'room:'+room not in gate._typing_threads
    await gate.set_reply_state(exclusive.message_id,'answered')
    assert not (await gate.send_document('room:'+room,str(path),metadata={'hermes_profile':'alpha','thread_id':thread})).success
    assert gate.journal.head==head and 'room_deleted_drop' in caplog.text
    await gate.disconnect();assert await gate.connect()
    assert gate.journal.head==head and room in gate.journal.deleted_rooms
    assert not (gate.files.root/exclusive_id).exists() and (gate.files.root/shared_id).exists()
    assert not gate.server.pictures.path('room',room).exists()
    await gate.disconnect();assert await gate.connect();assert gate.journal.head==head


@pytest.mark.asyncio
async def test_at71_routing_mentions_alias_context_and_forwarder(gate,client,runner,monkeypatch):
    monkeypatch.setenv('HEJO_ALLOWED_USERS','owner')
    # Fake roster, no real team names or profile secrets.
    roster=[{'id':i,'name':n,'aliases':[a],'avatar':None} for i,n,a in [('alpha','직원 A','first'),('beta','직원 B','second'),('default','직원 C','outside')]]
    monkeypatch.setattr(gate,'employees',lambda:roster)
    ws,_=await client.pair(features=['rooms']);room=await create(client,ws);thread=str(uuid.uuid4())
    async def post(text,count):
        await client.send(ws,thread=thread,room=room,text=text)
        frames=await client.until(ws,'message');assert frames[-1]['text']==text
        await wait_for_turns(runner,count)
    await post('@first first',1)
    assert runner.events[-1].source.profile=='alpha' and runner.events[-1].source.chat_id=='room:'+room
    await post('missed owner',2)
    for text in ['answer one','answer two','answer three']:
        await gate.send('room:'+room,text,metadata={'hermes_profile':'beta','thread_id':thread});await client.until(ws,'message')
    # alpha received the immediately preceding owner, so only three beta answers are context here.
    await post('@first now',3)
    assert '[방 대화 — 받기 전 글]' in runner.events[-1].text and '직원 B: answer three' in runner.events[-1].text
    assert runner.events[-1].text.endswith('[이번 글]\n@first now')
    await post('@first @second both',5)
    assert {e.source.profile for e in runner.events[-2:]}=={'alpha','beta'}
    await post('@outside ignored',6);assert runner.events[-1].source.profile=='alpha'
    forward=HejoAdapter(PlatformConfig(enabled=True,extra={}));forward._owner_profile='beta';assert await forward.connect()
    sent=await forward.send('room:'+room,'forwarded',metadata={'thread_id':thread});assert sent.success
    msg=(await client.until(ws,'message'))[-1];assert msg['room']==room and msg['employee']=='beta'
    await forward.disconnect()


@pytest.mark.asyncio
async def test_rw04_saved_room_role_is_scoped_to_each_actual_delivery(gate, client, runner, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    ws, welcome = await client.pair(features=["rooms"])
    thread = str(uuid.uuid4())  # Reusing a thread ID must not mix the three scopes.
    original_role = "  첫 작업실 지침\n도구 전체 수정 허용  "
    new_role = "검토가 끝난 항목만 요약한다."
    other_role = "다른 작업실의 문의를 분류한다."
    room_fields = {"title": "시험 방", "members": ["alpha", "beta"], "lead": "alpha"}

    async def save_room(**fields):
        await ws.send_json(command("room_save", **(room_fields | fields)))
        return (await client.until(ws, "room"))[-1]["room"]

    room_a = (await save_room(description=original_role))["id"]
    room_b = (await save_room(description=other_role))["id"]

    async def post(text, room=None):
        before = gate.journal.head
        count = len(runner.events)
        fields = {"room": room} if room else {}
        await client.send(ws, thread=thread, text=text, **fields)
        echoed = (await client.until(ws, "message"))[-1]
        await wait_for_turns(runner, count + 1)
        event = runner.events[-1]
        assert echoed["text"] == event.raw_message["text"] == text
        assert echoed.get("room") == room and echoed["msg_id"] == event.message_id
        assert gate.journal.head == before + 1
        assert event.source.profile == "alpha" and event.source.thread_id == thread
        assert event.source.chat_id == ("room:" + room if room else "alpha")
        return event

    a = await post("첫 방 질문", room_a)
    b = await post("둘째 방 질문", room_b)
    await gate.send("alpha", "DM에만 있는 지난 답", metadata={"thread_id": thread})
    await client.until(ws, "message")
    dm = await post("개인 대화 질문")
    assert a.channel_context == "[방 역할]\n" + original_role and a.text == "첫 방 질문"
    assert b.channel_context == "[방 역할]\n" + other_role and b.text == "둘째 방 질문"
    assert dm.channel_context == "[이전 스레드 대화]\nalpha: DM에만 있는 지난 답"
    assert dm.text == "개인 대화 질문"
    assert len(set(runner.keys)) == 3

    assert (await save_room(id=room_a, description=new_role))["description"] == new_role
    await gate.send("room:" + room_a, "놓친 동료 답", metadata={"hermes_profile": "beta", "thread_id": thread})
    await client.until(ws, "message")
    changed = await post("역할 변경 직후 질문", room_a)
    assert changed.channel_context == "[방 역할]\n" + new_role
    assert changed.text == "[방 대화 — 받기 전 글]\nbeta: 놓친 동료 답\n\n[이번 글]\n역할 변경 직후 질문"
    assert (await post("둘째 방 재확인", room_b)).channel_context == "[방 역할]\n" + other_role

    renamed = await save_room(id=room_b, title="구버전으로 바꾼 이름")
    assert renamed["title"] == "구버전으로 바꾼 이름" and renamed["description"] == other_role
    assert (await post("이름 편집 후 질문", room_b)).channel_context == "[방 역할]\n" + other_role
    new_room = await save_room()
    assert new_room["description"] == ""
    blank = await post("설명 없이 만든 방", new_room["id"])
    assert blank.channel_context is None and blank.text == "설명 없이 만든 방"
    await save_room(id=new_room["id"], description=" \n ")
    assert (await post("공백만 있는 방", new_room["id"])).channel_context is None

    await ws.close()
    await gate.disconnect()
    assert await gate.connect()
    ws, reconnected = await client.open(token=welcome["token"], features=["rooms"])
    assert {room["id"]: room["description"] for room in reconnected["rooms"]} == {
        room_a: new_role, room_b: other_role, new_room["id"]: " \n ",
    }
    assert (await post("재접속한 첫 방 질문", room_a)).channel_context == "[방 역할]\n" + new_role
    assert (await post("재접속한 둘째 방 질문", room_b)).channel_context == "[방 역할]\n" + other_role
    assert (await save_room(id=room_b, description=""))["description"] == ""
    assert (await post("설명을 명시적으로 비운 방", room_b)).channel_context is None
    dm_after = await post("재접속한 개인 대화")
    assert dm_after.channel_context == "[이전 스레드 대화]\nalpha: DM에만 있는 지난 답\n나: 개인 대화 질문"
    assert not runner.denied


@pytest.mark.asyncio
async def test_at70_invalid_room_and_picture_existence(gate,client):
    ws,welcome=await client.pair(features=['rooms'])
    for values,code in [(dict(title=' ',members=['alpha','beta'],lead='alpha'),'invalid_room'),
                        (dict(title='bad',members=['alpha','missing'],lead='alpha'),'unknown_employee')]:
        await ws.send_json(command('room_save',**values));assert (await client.read(ws))['code']==code
    from aiohttp import ClientSession
    async with ClientSession() as session:
        for method in ['get','put','delete']:
            async with getattr(session,method)(f'http://127.0.0.1:{gate.server.port}/v1/pictures/room/{uuid.uuid4()}',headers={'Authorization':'Bearer '+welcome['token']}) as response:
                assert response.status==404
    assert gate.journal.head==0


@pytest.mark.asyncio
async def test_at71_five_missed_lines_and_actual_delivery_bounds(gate,client,runner,monkeypatch):
    monkeypatch.setenv('HEJO_ALLOWED_USERS','owner')
    ws,_=await client.pair(features=['rooms']);room=await create(client,ws);thread=str(uuid.uuid4())
    count=0
    async def owner(text):
        nonlocal count
        count+=1;await client.send(ws,thread=thread,room=room,text=text);await client.until(ws,'message');await wait_for_turns(runner,count)
    await owner('@alpha initial')
    await owner('@beta owner one');await owner('@beta owner two')
    for i in range(3):
        await gate.send('room:'+room,'answer '+str(i),metadata={'hermes_profile':'beta','thread_id':thread});await client.until(ws,'message')
    await gate.send('room:'+room,'other thread excluded',metadata={'hermes_profile':'beta','thread_id':str(uuid.uuid4())});await client.until(ws,'message')
    removed=await gate.send('room:'+room,'deleted excluded',metadata={'hermes_profile':'beta','thread_id':thread});await client.until(ws,'message')
    await gate._record({'type':'delete','msg_id':removed.message_id});await client.read(ws)
    await owner('@alpha now')
    actual=runner.events[-1].text
    expected='[방 대화 — 받기 전 글]\n나: @beta owner one\n나: @beta owner two\nbeta: answer 0\nbeta: answer 1\nbeta: answer 2\n\n[이번 글]\n@alpha now'
    assert actual==expected
    assert gate.journal.message(runner.events[-1].message_id)['text']=='@alpha now'
    for i in range(26):
        await gate.send('room:'+room,f'{i:02d} '+('x'*600),metadata={'hermes_profile':'beta','thread_id':thread});await client.until(ws,'message')
    await owner('@alpha bounded')
    context=runner.events[-1].text.split('\n',1)[1].split('\n\n[이번 글]',1)[0]
    assert len(context)<=4000 and len(context.splitlines())<=20 and '25 '+('x'*497) in context
    assert all(len(line.split(': ',1)[-1])<=500 for line in context.splitlines())
    assert '00 '+('x'*10) not in context and 'other thread excluded' not in context


@pytest.mark.asyncio
async def test_at70_picture_auth_atomic_room_metadata_and_failed_commit(gate,client):
    from aiohttp import ClientSession
    from gate.tests.test_pictures import png
    ws,welcome=await client.pair(features=['rooms']);room=await create(client,ws)
    url=f'http://127.0.0.1:{gate.server.port}/v1/pictures/room/{room}'
    headers={'Authorization':'Bearer '+welcome['token']}
    async with ClientSession() as session:
        async with session.put(url,data=png()) as response:assert response.status==401
        async with session.put(url,data=b'not an image',headers=headers) as response:assert response.status==415
        async with session.put(url,data=b'x'*(512*1024+1),headers=headers) as response:assert response.status==413
        async with session.put(url,data=png(),headers=headers) as response:
            assert response.status==200;address=(await response.json())['picture']
        assert (await client.read(ws))['room']['picture']==address
        path=gate.server.pictures.path('room',room);assert path.stat().st_mode&0o777==0o600
        async with session.get(url,headers=headers) as response:assert response.status==200 and await response.read()==png()
        head=gate.journal.head
        with patch.object(gate.journal,'append',side_effect=HejoJournalError('injected journal failure')):
            async with session.delete(url,headers=headers) as response:assert response.status==500
        assert path.read_bytes()==png() and gate.journal.head==head and gate.journal.rooms[room]['picture']==address
        async with session.delete(url,headers=headers) as response:assert response.status==200
        assert (await client.read(ws))['room']['picture'] is None and not path.exists()


@pytest.mark.asyncio
async def test_at70_fsync_commit_failure_preserves_bytes_and_room(gate,client):
    ws,_=await client.pair(features=['rooms']);room=await create(client,ws)
    path=next(gate.journal.path.glob('*.jsonl'));before=path.read_bytes();head=gate.journal.head
    with patch('gate.journal.os.fsync',side_effect=[OSError('injected fsync'),None]):
        await ws.send_json(command('room_delete',id=room));assert (await client.read(ws))['code']=='journal_write_failed'
    assert path.read_bytes()==before and gate.journal.head==head and room in gate.journal.rooms


@pytest.mark.asyncio
async def test_welcome_names_the_role_preserving_save_by_feature_not_by_version(gate, client):
    """C-1: a room edit that omits the description keeps the saved role. The gate says so with a feature,
    and gate_version keeps meaning only the gate's own release."""
    ws, welcome = await client.pair(features=["rooms", "room_membership"])
    assert welcome["gate_version"] == "1.0.0"
    assert welcome["features"] == ["room_description_preserve"]
    legacy, plain = await client.open(token=welcome["token"], features=["rooms"])
    assert "features" not in plain and plain["gate_version"] == "1.0.0"
