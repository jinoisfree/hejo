"""GD-T06/T18 (S1 판): 키트가 선언한 해제 방식과 문이 발급한 OAuth 작업 손잡이.

문은 연결 이름을 고정하지 않는다(HAF-04). 키트 연결 문서의 행이 `disconnect_mode`를 선언하면
그 행의 해제는 같은 값을 앱이 명시하고 재인증해야만 키트로 간다. 선언이 없는 행은 기존 동작 그대로다.
`verified_by == 'employee_binding'` 행의 연결 작업은 문이 발급한 손잡이로만 조회·취소한다.
"""
import asyncio

import pytest

from gate.connection_manager import Connections, public


class Admin:
    async def request(self, method, route, **kwargs):
        assert method == 'GET'
        if route == '/api/env': return {}
        if route == '/api/mcp/servers': return {'servers': []}
        if route == '/api/mcp/catalog': return {'entries': []}
        return []


def row(identifier, **extra):
    value = {'id': identifier, 'group': 'account', 'service': 'synthetic', 'scope': 'personal',
             'reconnect': 'personal', 'label': 'Synthetic ' + identifier, 'state': 'not_connected', 'account': None,
             'actions': [{'id': 'account_connect', 'label': '연결', 'primary': True},
                         {'id': 'account_disconnect', 'label': '연결 해제', 'primary': False}]}
    value.update(extra)
    return value


class Team:
    available = True
    def __init__(self):
        self.calls = []
        self.jobs = 0
    async def run(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if command == 'status':
            return {'schema': 'hermes-connections/1', 'agents': [{'profile': 'alpha', 'connections': [
                # 고정 이름이 아님을 보이려고 두 번째 이름에도 같은 선언을 둔다.
                row('google-personal', service='google', verified_by='employee_binding', disconnect_mode='forget_account'),
                row('synthetic-mail', verified_by='employee_binding', disconnect_mode='forget_account'),
                row('synthetic-plain', verified_by='employee_binding')]}]}
        if command == 'apps':
            return {'schema': 'hermes-installed-apps/1', 'agents': [{'profile': 'alpha', 'connected': [], 'connectable': [], 'unavailable': []}]}
        if command == 'account_connect':
            self.jobs += 1
            return {'outcome': 'pending', 'session_id': f'synthetic-worker-job-{self.jobs}',
                    'verification_url': 'https://accounts.example.invalid/auth?state=synthetic'}
        if command == 'account_status':
            return {'outcome': 'pending'}
        return {'outcome': 'done', 'reason': 'CANCELLED' if command == 'account_cancel' else 'CONNECTED'}


class Clock:
    def __init__(self): self.now = 1000.0
    def __call__(self): return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def manager(tmp_path, monkeypatch, clock):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('HERMES_ROOT', str(tmp_path))
    monkeypatch.setenv('HERMES_HOME', str(tmp_path))
    value = Connections(tmp_path, lambda: [{'id': 'alpha', 'name': 'Synthetic'}], admin=Admin(), snapshot=lambda: None, clock=clock)
    value.team = Team()
    return value


def frame(action, connection='team:google-personal', *, values=None, reauth=True):
    return {'profile': 'alpha', 'connection': connection, 'action': action, 'reauth': reauth, 'values': values or {}}


def calls(manager, command):
    return [kw for name, kw in manager.team.calls if name == command]


def test_t18_capability_survives_public_projection():
    assert public({'disconnect_mode': 'forget_account'}) == {'disconnect_mode': 'forget_account'}


@pytest.mark.asyncio
async def test_t18_declared_mode_is_projected_to_the_app(manager):
    document = await manager.document('alpha')
    (agent,) = [agent for agent in document['agents'] if agent['profile'] == 'alpha']
    rows = {item['id']: item for item in agent['connections']}
    assert rows['team:google-personal']['disconnect_mode'] == 'forget_account'
    assert rows['team:synthetic-mail']['disconnect_mode'] == 'forget_account'
    assert 'disconnect_mode' not in rows['team:synthetic-plain']


@pytest.mark.asyncio
@pytest.mark.parametrize('connection', ['team:google-personal', 'team:synthetic-mail'])
@pytest.mark.parametrize('values', [{}, {'disconnect_mode': 'keep_values'}, {'disconnect_mode': []}, {'disconnect_mode': None}])
async def test_t18_old_or_invalid_client_cannot_delete(manager, connection, values):
    result = await manager.perform('device', frame('account_disconnect', connection, values=values))
    assert result['outcome'] == 'refused' and result['reason'] == 'UPDATE_REQUIRED'
    assert not calls(manager, 'account_disconnect')


@pytest.mark.asyncio
@pytest.mark.parametrize('connection,name', [('team:google-personal', 'google-personal'), ('team:synthetic-mail', 'synthetic-mail')])
async def test_t18_explicit_meaning_and_reauthentication_both_required(manager, connection, name):
    values = {'disconnect_mode': 'forget_account'}
    denied = await manager.perform('device', frame('account_disconnect', connection, values=values, reauth=False))
    assert denied['reason'] == 'reauth_required'
    result = await manager.perform('device', frame('account_disconnect', connection, values=values))
    assert result['outcome'] == 'done'
    sent = calls(manager, 'account_disconnect')
    assert len(sent) == 1 and sent[0]['profile'] == 'alpha' and sent[0]['connection'] == name
    assert sent[0]['options']['disconnect_mode'] == 'forget_account'


@pytest.mark.asyncio
async def test_t18_undeclared_row_keeps_the_existing_disconnect(manager):
    result = await manager.perform('device', frame('account_disconnect', 'team:synthetic-plain'))
    assert result['outcome'] == 'done'
    sent = calls(manager, 'account_disconnect')
    assert len(sent) == 1 and sent[0]['connection'] == 'synthetic-plain'
    assert not (sent[0].get('options') or {}).get('disconnect_mode')


@pytest.mark.asyncio
async def test_t06_poll_and_cancel_are_bound_to_originating_device(manager):
    started = await manager.perform('device', frame('account_connect'))
    assert started['outcome'] == 'pending' and started.get('session_id')
    session = started['session_id']
    assert 'synthetic-worker-job' not in session
    before = len(manager.team.calls)
    for verb in ('oauth_poll', 'oauth_cancel', 'account_cancel'):
        denied = await manager.perform('other-device', frame(verb, session, reauth=False))
        assert denied.get('outcome') == 'refused' or denied.get('reason') == 'UNKNOWN_JOB'
    assert len(manager.team.calls) == before
    await manager.perform('device', frame('oauth_poll', session, reauth=False))
    poll = calls(manager, 'account_status')
    assert len(poll) == 1 and poll[0]['profile'] == 'alpha' and poll[0]['connection'] == 'google-personal'
    assert poll[0]['options']['session'] == 'synthetic-worker-job-1'
    cancelled = await manager.perform('device', frame('oauth_cancel', session, reauth=False))
    assert cancelled['reason'] == 'CANCELLED'
    assert not any(command.startswith('reconnect_') for command, _ in manager.team.calls)
    assert 'synthetic-worker-job' not in manager.audit.path.read_text()


@pytest.mark.asyncio
async def test_t06_cancel_without_session_does_not_bypass_reauth(manager):
    for verb in ('oauth_cancel', 'account_cancel'):
        result = await manager.perform('device', frame(verb, reauth=False))
        assert result.get('outcome') == 'refused' or result.get('reason') == 'UNKNOWN_JOB'
    assert not calls(manager, 'account_cancel')


@pytest.mark.asyncio
async def test_t06_cross_profile_cannot_read_job(manager):
    started = await manager.perform('device', frame('account_connect'))
    manager.employees = lambda: [{'id': p, 'name': 'Synthetic'} for p in ('alpha', 'beta')]
    request = frame('oauth_poll', started['session_id'], reauth=False)
    request['profile'] = 'beta'
    before = len(manager.team.calls)
    denied = await manager.perform('device', request)
    assert (denied.get('outcome') == 'refused' or denied.get('reason') == 'UNKNOWN_JOB') and len(manager.team.calls) == before


@pytest.mark.asyncio
@pytest.mark.parametrize('verb', ['oauth_cancel', 'account_cancel'])
async def test_t06_active_cancel_is_one_use_and_audits_only_public_labels(manager, verb):
    started = await manager.perform('device', frame('account_connect'))
    session = started['session_id']
    result = await manager.perform('device', frame(verb, session, reauth=False))
    assert result['reason'] == 'CANCELLED'
    before = len(manager.team.calls)
    repeated = await manager.perform('device', frame(verb, session, reauth=False))
    assert repeated['reason'] == 'UNKNOWN_JOB' and len(manager.team.calls) == before
    text = manager.audit.path.read_text()
    assert 'account_cancel' in text and 'synthetic-worker-job' not in text and session not in text


@pytest.mark.asyncio
async def test_t06_new_connect_and_disconnect_invalidate_prior_gate_capabilities(manager):
    first = await manager.perform('device', frame('account_connect'))
    second = await manager.perform('other-device', frame('account_connect'))
    assert second['session_id'] != first['session_id']
    assert (await manager.perform('device', frame('oauth_poll', first['session_id'], reauth=False)))['reason'] == 'UNKNOWN_JOB'
    await manager.perform('device', frame('account_disconnect', values={'disconnect_mode': 'forget_account'}))
    before = len(manager.team.calls)
    assert (await manager.perform('other-device', frame('oauth_cancel', second['session_id'], reauth=False)))['reason'] == 'UNKNOWN_JOB'
    assert len(manager.team.calls) == before


@pytest.mark.asyncio
@pytest.mark.parametrize('replacement', ['account_connect', 'account_disconnect'])
@pytest.mark.parametrize('pause_before_dispatch', [False, True], ids=['late-reply', 'late-document'])
async def test_q2_only_latest_request_can_publish_a_handle(manager, monkeypatch, replacement, pause_before_dispatch):
    opened = await manager.perform('device', frame('account_connect'))
    unrelated = await manager.perform('device', frame('account_connect', 'team:synthetic-mail'))
    original_run, original_document = manager.team.run, manager.document
    old_waiting, release_old = asyncio.Event(), asyncio.Event()

    async def slow_document(profile):
        if not old_waiting.is_set():
            old_waiting.set()
            await release_old.wait()
        return await original_document(profile)

    async def slow_result(command, **kwargs):
        result = await original_run(command, **kwargs)
        if command == 'account_connect' and not old_waiting.is_set():
            old_waiting.set()
            await release_old.wait()
        return result

    if pause_before_dispatch:
        monkeypatch.setattr(manager, 'document', slow_document)
    else:
        monkeypatch.setattr(manager.team, 'run', slow_result)

    old = asyncio.create_task(manager.perform('device', frame('account_connect')))
    try:
        async with asyncio.timeout(3):
            await old_waiting.wait()
            values = {'disconnect_mode': 'forget_account'} if replacement == 'account_disconnect' else {}
            latest = await manager.perform('other-device', frame(replacement, values=values))
    finally:
        release_old.set()
        stale = await old

    assert stale == {'outcome': 'refused', 'reason': 'UNKNOWN_JOB'}
    started_before_replacement = 0 if pause_before_dispatch else 1
    assert len(calls(manager, 'account_connect')) == 2 + started_before_replacement + (replacement == 'account_connect')
    before = len(calls(manager, 'account_status'))
    gone = await manager.perform('device', frame('oauth_poll', opened['session_id'], reauth=False))
    assert gone['reason'] == 'UNKNOWN_JOB' and len(calls(manager, 'account_status')) == before
    assert (await manager.perform('device', frame('oauth_poll', unrelated['session_id'], reauth=False)))['status'] == 'pending'
    if replacement == 'account_connect':
        handle = latest['session_id']
        assert latest['outcome'] == 'pending' and 'synthetic-worker-job' not in handle
        assert (await manager.perform('other-device', frame('oauth_poll', handle, reauth=False)))['status'] == 'pending'
        expected = 3 if pause_before_dispatch else 4
        # In either ordering only the last worker job for this connection can
        # be queried. The late-document case never dispatched the old request.
        assert calls(manager, 'account_status')[-1]['options']['session'] == f'synthetic-worker-job-{expected}'
    else:
        assert latest['outcome'] == 'done' and 'session_id' not in latest
    assert 'synthetic-worker-job' not in manager.audit.path.read_text()


@pytest.mark.asyncio
async def test_q2_late_disconnect_cannot_invalidate_a_newer_connect(manager, monkeypatch):
    original_document = manager.document
    disconnect_waiting, release_disconnect = asyncio.Event(), asyncio.Event()

    async def slow_document(profile):
        if not disconnect_waiting.is_set():
            disconnect_waiting.set()
            await release_disconnect.wait()
        return await original_document(profile)

    monkeypatch.setattr(manager, 'document', slow_document)
    old = asyncio.create_task(manager.perform(
        'device', frame('account_disconnect', values={'disconnect_mode': 'forget_account'})))
    try:
        async with asyncio.timeout(3):
            await disconnect_waiting.wait()
            latest = await manager.perform('other-device', frame('account_connect'))
    finally:
        release_disconnect.set()
        stale = await old

    assert stale == {'outcome': 'refused', 'reason': 'UNKNOWN_JOB'}
    assert not calls(manager, 'account_disconnect')
    assert (await manager.perform(
        'other-device', frame('oauth_poll', latest['session_id'], reauth=False)))['status'] == 'pending'


@pytest.mark.asyncio
async def test_t06_job_handle_expires_after_fifteen_minutes_on_the_injected_clock(manager, clock):
    started = await manager.perform('device', frame('account_connect'))
    session = started['session_id']
    clock.now += 899
    assert (await manager.perform('device', frame('oauth_poll', session, reauth=False)))['status'] == 'pending'
    clock.now += 2
    expired = await manager.perform('device', frame('oauth_poll', session, reauth=False))
    assert expired['status'] == 'error' and expired['reason'] == 'TIMEOUT'
    before = len(manager.team.calls)
    again = await manager.perform('device', frame('oauth_poll', session, reauth=False))
    assert again['reason'] == 'UNKNOWN_JOB' and len(manager.team.calls) == before


@pytest.mark.asyncio
async def test_t18_real_team_transport_forwards_declared_mode_and_job_flags(tmp_path, monkeypatch):
    from gate.connection_runtime import TeamKit
    from gate.connections import ConnectionFailure
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('HERMES_HOME', str(tmp_path))
    script = tmp_path / 'bin/hermes-connections'
    script.parent.mkdir()
    script.write_text('#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps({"outcome":"done","args":sys.argv[1:]}))\n')
    script.chmod(0o700)
    team = TeamKit(tmp_path)
    for name in ('google-personal', 'synthetic-mail'):
        result = await team.run('account_disconnect', profile='alpha', connection=name, options={'disconnect_mode': 'forget_account'})
        assert result['args'] == ['account','disconnect','--profile','alpha','--connection',name,'--json','--disconnect-mode','forget_account']
        plain = await team.run('account_disconnect', profile='alpha', connection=name)
        assert plain['args'] == ['account','disconnect','--profile','alpha','--connection',name,'--json']
    for verb in ('status', 'cancel'):
        result = await team.run('account_' + verb, profile='alpha', connection='google-personal', options={'session': 'synthetic-worker-job'})
        assert result['args'][-2:] == ['--session', 'synthetic-worker-job']
    for bad in ('', True, [], 'Bad Mode', 'x' * 40):
        with pytest.raises(ConnectionFailure):
            await team.run('account_disconnect', profile='alpha', connection='google-personal', options={'disconnect_mode': bad})
