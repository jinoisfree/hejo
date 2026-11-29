"""HEJO-ARCH-FIT REQ-HAF-04: the gate checks only the shape of a connection name; team-kit owns the list of names."""
import json

import pytest

from gate.connection_runtime import TeamKit
from gate.connections import ConnectionFailure

ACCOUNT_VERBS = ('account_connect', 'account_disconnect', 'account_undo')


def team_kit(tmp_path, reply='{"outcome":"done"}'):
    """A fake team-kit entry point that records every argv in a log and prints a canned reply."""
    entry = tmp_path / 'bin/hermes-connections'
    entry.parent.mkdir()
    log = tmp_path / 'argv.jsonl'
    entry.write_text('#!/usr/bin/env python3\nimport sys,json\n'
                     f'open({str(log)!r},"a").write(json.dumps(sys.argv[1:])+"\\n")\n'
                     f'print({reply!r})\n')
    entry.chmod(0o700)
    return TeamKit(tmp_path), lambda: [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


@pytest.mark.asyncio
@pytest.mark.parametrize('verb', ACCOUNT_VERBS)
@pytest.mark.parametrize('name', ['example-mail', 'a', '0', 'a' * 64, 'x-1-y'])
async def test_haf04_ac01_well_formed_names_pass_through_to_team_kit(tmp_path, verb, name):
    team, calls = team_kit(tmp_path)
    assert (await team.run(verb, profile='alpha', connection=name)) == {'outcome': 'done'}
    assert calls() == [['account', verb.split('_')[1], '--profile', 'alpha', '--connection', name, '--json']]


@pytest.mark.asyncio
@pytest.mark.parametrize('verb', ['reconnect_start', 'reconnect_status'])
async def test_haf04_ac01_reconnect_uses_the_same_shape_check(tmp_path, verb):
    team, calls = team_kit(tmp_path)
    await team.run(verb, connection='example-mail')
    assert calls() == [['reconnect', verb.split('_')[1], '--account', 'example-mail', '--json']]


BAD_NAMES = ['', 'Upper', 'mixedCase', '-lead', '-', 'a' * 65, 'a/b', 'a b', 'a..b', '..', '../x', 'a\n', 'a_b', 'é', None, 7, ['a'], {'a': 1}]


@pytest.mark.asyncio
@pytest.mark.parametrize('verb', ACCOUNT_VERBS + ('reconnect_start', 'reconnect_status'))
@pytest.mark.parametrize('name', BAD_NAMES)
async def test_haf04_ac02_malformed_names_never_run_team_kit(tmp_path, verb, name):
    team, calls = team_kit(tmp_path)
    with pytest.raises(ConnectionFailure) as failure:
        await team.run(verb, profile='alpha', connection=name)
    assert failure.value.reason == 'invalid_action'
    assert calls() == []


@pytest.mark.asyncio
async def test_haf04_ac03_team_kit_refusal_of_an_unknown_name_is_returned_as_before(tmp_path):
    refusal = '{"outcome":"refused","reason":"UNKNOWN_CONNECTION"}'
    team, calls = team_kit(tmp_path, refusal)
    assert (await team.run('account_connect', profile='alpha', connection='not-installed')) == json.loads(refusal)
    assert len(calls()) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize('name', ['personal', 'company', 'google', 'google-personal', 'google-company', 'x', 'instagram'])
async def test_haf04_ac04_existing_names_keep_their_argument_arrays(tmp_path, name):
    team, calls = team_kit(tmp_path)
    for verb in ACCOUNT_VERBS:
        await team.run(verb, profile='alpha', connection=name)
    expected = [['account', verb.split('_')[1], '--profile', 'alpha', '--connection', name, '--json'] for verb in ACCOUNT_VERBS]
    if name in ('personal', 'company'):
        await team.run('reconnect_start', connection=name)
        expected.append(['reconnect', 'start', '--account', name, '--json'])
    assert calls() == expected


def test_haf04_ac04_gate_has_no_fixed_connection_name_set():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / 'connection_runtime.py').read_text()
    assert "'google-personal'" not in source and "'instagram'" not in source
