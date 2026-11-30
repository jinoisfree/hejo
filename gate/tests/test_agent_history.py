"""Exercise irreversible cleanup through the public history session boundary."""
import asyncio
from datetime import datetime, timezone
from uuid import uuid4

from aiohttp import ClientSession
import pytest

from gate.tests.support import airport, client, gate, registered
from gate.tests.test_agent_deletion import FEATURES, provisioner
from gate.tests.test_agent_management import request
from gate.tests.test_history_transport import context


HISTORY = [*FEATURES, 'agent_cleanup_pages', 'history-v1', 'history-defer-v1']


@pytest.mark.asyncio
async def test_permanent_cleanup_invalidates_live_history_query_and_old_content(
        gate, client, airport, provisioner, monkeypatch):
    secret = 'fixture private owner text'
    shared_bytes = b'fixture shared attachment'
    asset = airport / 'fixture.txt'
    asset.write_bytes(shared_bytes)
    dm = str(uuid4())
    group, thread = str(uuid4()), str(uuid4())
    room = dict(id=group, title='Fixture group', description='', members=['alpha', 'beta'],
                lead='alpha', archived=False, picture=None)
    await gate.journal.append({'v': 1, 'type': 'room', 'room': room})
    private = await gate.send('alpha', secret, metadata={'thread_id': dm})
    assert private.success
    edited = await gate.edit_message('alpha', private.message_id, secret + ' edited', finalize=True)
    assert edited.success
    shared = await gate.send_document('room:' + group, str(asset), caption='fixture shared text',
                                      metadata={'hermes_profile': 'alpha', 'thread_id': thread})
    assert shared.success
    file_id = gate.journal.message(shared.message_id)['files'][0]['file_id']

    writer, welcome = await client.pair(since=0, features=HISTORY)
    peer, other = await client.pair(since=0, features=HISTORY)
    session = welcome['history']['session']
    original = gate.journal.history
    from gate.server import Connection
    conn = next(item for item in gate.server.connections if item.device_id == welcome['device_id'])
    content = conn.history.content_ref(private.message_id, original.message(private.message_id)['revision'])
    entered, release = asyncio.Event(), asyncio.Event()
    reply_ready, reply_release = asyncio.Event(), asyncio.Event()
    send = Connection.send

    async def hold_reply(connection, frame):
        if (connection is conn and frame['type'] == 'agent_manage_result'
                and frame.get('status') == 'removed'):
            reply_ready.set()
            await reply_release.wait()
        await send(connection, frame)

    monkeypatch.setattr(Connection, 'send', hold_reply)
    query_before = gate.server.history_query

    async def hold(history, ctx, document, rooms):
        result = await query_before(history, ctx, document, rooms)
        if document['request'] == 'old-connection':
            assert secret in str(result)
            entered.set()
            await release.wait()
        return result

    monkeypatch.setattr(gate.server, 'history_query', hold)
    base = f'http://127.0.0.1:{gate.server.port}/v1/'
    headers = {'Authorization': 'Bearer ' + welcome['token']}
    now = int(datetime.now(timezone.utc).timestamp()) + 1

    async with ClientSession(trust_env=False, headers=headers) as http:
        async def post(name, payload):
            async with http.post(base + 'history/' + name, json=payload) as response:
                return response.status, await response.json()

        status, installed = await post('context', context(session, home=['alpha', group], now=now))
        assert status == 200
        document = {'session': session, 'context': installed['context'], 'request': 'old-connection',
                    'kind': 'messages', 'scope': 'alpha', 'target': {'room': 'alpha', 'thread': dm}}
        waiting = asyncio.create_task(post('query', document))
        deletion = None
        try:
            await asyncio.wait_for(entered.wait(), 5)
            deletion = asyncio.create_task(request(client, writer, 'delete', profile='alpha',
                                                   revision='1', mode='permanent'))
            # The requester's websocket is still open for its result, but its
            # old HTTP result has already been computed and must be discarded.
            await asyncio.wait_for(reply_ready.wait(), 5)
            release.set()
            status, response = await waiting
            assert status == 409 and response['code'] == 'session_expired' and secret not in str(response)
        finally:
            release.set()
            reply_release.set()
            await waiting
            if deletion is not None:
                removed = (await deletion)[-1]
        assert removed['status'] == 'removed'

        assert original is not gate.journal.history
        assert gate.journal.history.message(private.message_id) is None
        assert gate.journal.history.message(shared.message_id)['text'] == 'fixture shared text'
        assert all(secret.encode() not in source.read_bytes() for source in gate.journal.path.glob('*.jsonl'))
        closed = await peer.receive(timeout=5)
        while closed.type.name == 'TEXT':
            assert secret not in closed.data
            closed = await peer.receive(timeout=5)
        assert closed.type.name in ('CLOSE', 'CLOSED')
        status, response = await post('content', {'session': session, 'ref': content})
        assert status == 409 and response['code'] == 'session_expired'

        reconnect, restored = await client.open(token=welcome['token'], since=0, features=HISTORY)
        assert restored['cleanup_paged'] and restored['cleanup_generation'] == 1
        pages = [(await client.read(reconnect))]
        while not pages[-1]['last']:
            pages.append(await client.read(reconnect))
        assert private.message_id in {msg for page in pages for msg in page['purged_messages']}
        assert shared.message_id not in {msg for page in pages for msg in page['purged_messages']}
        session = restored['history']['session']
        status, installed = await post('context', context(session, home=[group], now=now))
        assert status == 200
        query = {**document, 'session': session, 'context': installed['context'], 'request': 'after-cleanup'}
        status, response = await post('query', query)
        assert status == 404 and response['code'] == 'target_missing'
        search = {k: v for k, v in query.items() if k != 'target'}
        status, response = await post('query', {**search, 'kind': 'search', 'scope': 'home',
                                                'mode': 'sidebar', 'query': secret})
        assert status == 200 and response['items'] == []
        status, response = await post('query', {**query, 'scope': group, 'target': {'room': group, 'thread': thread}})
        assert status == 200 and [item['text'] for item in response['items']] == ['fixture shared text']
        async with http.get(base + f'files/alpha/{file_id}') as response:
            assert response.status == 200 and await response.read() == shared_bytes
        await reconnect.close()
    await writer.close()
    await peer.close()


@pytest.mark.asyncio
async def test_history_welcome_buffers_latest_roster_and_contiguous_rows(
        gate, client, provisioner, monkeypatch):
    from gate.server import Connection

    writer, _ = await client.pair(since=0, features=HISTORY)
    ready, release = asyncio.Event(), asyncio.Event()
    send = Connection.send

    async def pause(conn, frame):
        if frame['type'] == 'welcome':
            ready.set()
            await release.wait()
        await send(conn, frame)

    monkeypatch.setattr(Connection, 'send', pause)
    opening = asyncio.create_task(client.pair(since=0, features=HISTORY))
    try:
        await asyncio.wait_for(ready.wait(), 5)
        renamed = (await request(client, writer, 'edit', profile='alpha', revision='1',
                                 name='Fixture renamed', brain=None))[-1]
        assert renamed['status'] == 'saved'
        sent = await gate.send('alpha', 'fixture during welcome')
        assert sent.success
    finally:
        release.set()
        reader, welcome = await opening
    assert welcome['history']['through'] == 0
    changed = await client.read(reader)
    assert changed['type'] == 'roster'
    assert any(person['name'] == 'Fixture renamed' for person in changed['employees'])
    message = await client.read(reader)
    assert message['seq'] == 1 and message['msg_id'] == sent.message_id
    await reader.close()
    await writer.close()
