"""AT-SV-10..15 (ported for AC-PD-03E): the gate's `shelf` frame. A fake `bin/hermes-shelf` and real sockets.

Fake homes and invented names only; the list shown to the app is checked strictly and passed on
without keeping it. Origin: public line 1be6812b tests/acceptance/test_shelf.py. Here the frame is
used only on connections that negotiated the `shelf` feature (old apps keep `unexpected_frame`).
"""
import asyncio
import copy
import json
import logging
import os
from pathlib import Path
import stat
import sys

import pytest
from jsonschema import Draft202012Validator
from gate.server import SCHEMA
from gate.shelf import MAX_OUTPUT, Shelf
from gate.tests.support import airport, registered, gate, client

TEXT = {'easy': True, 'title': 'fake title marker', 'what': 'fake what marker', 'when': 'fake when marker'}
DOCUMENT = {
    'version': 1,
    'cells': [{'id': 'cell-a', 'kind': 'pack', **TEXT, 'tools': ['tool-a'], 'toolsets': ['core-a']},
              {'id': 'cell-b', 'kind': 'guide', **TEXT, 'tools': [], 'toolsets': []}],
    'tools': [{'id': 'tool-a', 'cell': 'cell-a', **TEXT}],
    'toolsets': [{'id': 'core-a', **TEXT}],
    'guidebooks': [{'id': 'book-a', 'origin': 'shelf', **TEXT},
                   {'id': 'book-b', 'origin': 'staff', 'easy': False, 'title': 'book-b', 'what': 'fake original words', 'when': ''}],
    'employees': [{'id': 'alpha', 'access': ['cell-a'], 'guidebooks': ['book-a'], 'tools': ['tool-a'], 'toolsets': ['core-a']},
                  {'id': 'ghost', 'access': ['cell-b'], 'guidebooks': ['book-b'], 'tools': [], 'toolsets': []}],
}
SERVED = {'alpha', 'beta', 'default'}
FEATURES = ['rooms', 'shelf']


def command(home, body):
    path = home / 'bin/hermes-shelf'
    path.parent.mkdir(exist_ok=True)
    path.write_text('#!' + sys.executable + '\n' + body)
    path.chmod(0o700)
    return path


def fake(home, document=DOCUMENT, delay=0):
    """Prints `document`; every run appends its pid to `<home>/runs`."""
    return command(home, 'import json,os,time\nfrom pathlib import Path\n'
                   "Path(os.environ['HERMES_HOME'],'runs').open('a').write(str(os.getpid())+'\\n')\n"
                   f'time.sleep({delay})\nprint({json.dumps(json.dumps(document))})\n')


def runs(home):
    path = home / 'runs'
    return len(path.read_text().splitlines()) if path.exists() else 0


def served_document(document=DOCUMENT):
    value = copy.deepcopy(document)
    value['employees'] = [e for e in value['employees'] if e['id'] in SERVED]
    return value


def validator(kind):
    return Draft202012Validator({**SCHEMA, 'oneOf': [{'$ref': f'#/$defs/{kind}'}]})


@pytest.mark.asyncio
async def test_at_sv_10_checked_projected_document_without_unserved_employees(tmp_path):
    document = copy.deepcopy(DOCUMENT)
    document['surprise'] = 'dropped'
    document['cells'][0]['surprise'] = 'dropped'
    document['employees'][0]['surprise'] = 'dropped'
    fake(tmp_path, document)
    result = await Shelf(tmp_path).read(SERVED)
    assert result == {'ok': True, 'document': served_document()}
    validator('serverFrame').validate({'v': 1, 'type': 'shelf_status', 'ref': 'test', **result})


@pytest.mark.asyncio
async def test_at_sv_10_over_a_socket(gate, client, airport):
    fake(airport)
    ws, welcome = await client.pair(features=FEATURES)
    assert welcome['shelf'] is True
    await ws.send_json({'v': 1, 'type': 'shelf', 'id': 'shelf-1'})
    frame = await client.read(ws)  # validated against serverFrame by the client helper
    assert frame['type'] == 'shelf_status' and frame['ref'] == 'shelf-1' and frame['ok'] is True
    assert [e['id'] for e in frame['document']['employees']] == ['alpha']
    assert 'ghost' not in json.dumps(frame['document']['employees'])


@pytest.mark.asyncio
async def test_at_sv_11_missing_or_not_executable_command(tmp_path, gate, client, airport):
    assert await Shelf(tmp_path).read(SERVED) == {'ok': False, 'reason': 'unavailable'}
    path = fake(tmp_path)
    path.chmod(stat.S_IRUSR | stat.S_IWUSR)
    assert await Shelf(tmp_path).read(SERVED) == {'ok': False, 'reason': 'unavailable'}
    ws, _ = await client.pair(features=FEATURES)
    await ws.send_json({'v': 1, 'type': 'shelf', 'id': 'none'})
    assert (await client.read(ws))['reason'] == 'unavailable'


@pytest.mark.asyncio
@pytest.mark.parametrize('body,reason', [
    ('raise SystemExit(1)', 'failed'),
    ('import time;time.sleep(21)', 'timeout'),
    (f'print("x"*{MAX_OUTPUT + 1})', 'invalid_response'),
    ('print("not json")', 'invalid_response'),
])
async def test_at_sv_12_command_failures(tmp_path, caplog, body, reason):
    command(tmp_path, body)
    result = await Shelf(tmp_path, timeout=.3 if 'sleep' in body else 20).read(SERVED)
    assert result == {'ok': False, 'reason': reason}
    assert f'shelf_failed reason={reason}' in caplog.text
    validator('serverFrame').validate({'v': 1, 'type': 'shelf_status', 'ref': 'test', **result})


def with_change(change):
    document = copy.deepcopy(DOCUMENT)
    change(document)
    return document


@pytest.mark.asyncio
@pytest.mark.parametrize('change', [
    lambda d: d.update(version=2),
    lambda d: d['cells'][0].update(title='t' * 121),
    lambda d: d['cells'][0].update(what='w' * 301),
    lambda d: d['cells'][0].update(title=''),
    lambda d: d['cells'][0].update(easy='yes'),
    lambda d: d['cells'][0].update(kind='other'),
    lambda d: d['guidebooks'][0].update(origin='other'),
    lambda d: d['employees'][0].update(tools=['no-such-tool']),
    lambda d: d['employees'][0].update(access=['no-such-cell']),
    lambda d: d['cells'][0].update(toolsets=['no-such-toolset']),
    lambda d: d['tools'][0].update(cell='no-such-cell'),
    lambda d: d['tools'].append(copy.deepcopy(d['tools'][0])),
    lambda d: d['employees'][0].update(id='Bad Id'),
    lambda d: d['guidebooks'][0].update(id='has space'),
    lambda d: d.update(cells=[copy.deepcopy(d['cells'][0]) for _ in range(2001)]),
    lambda d: d.pop('employees'),
], ids=['version', 'title-121', 'what-301', 'title-empty', 'easy-not-bool', 'kind', 'origin', 'tool-ref',
        'access-ref', 'toolset-ref', 'cell-ref', 'repeated-id', 'employee-id', 'guidebook-id', 'too-many', 'no-employees'])
async def test_at_sv_12_documents_that_break_the_rules_are_refused_whole(tmp_path, change):
    fake(tmp_path, with_change(change))
    assert await Shelf(tmp_path).read(SERVED) == {'ok': False, 'reason': 'invalid_response'}


@pytest.mark.asyncio
async def test_at_sv_12_a_large_document_within_the_limits_is_accepted(tmp_path):
    document = copy.deepcopy(DOCUMENT)
    document['guidebooks'] = [{'id': f'book-{n}', 'origin': 'hermes', 'easy': True, 'title': 't' * 120,
                               'what': 'w' * 300, 'when': 'n' * 300} for n in range(1000)]
    document['employees'][0]['guidebooks'] = [row['id'] for row in document['guidebooks']]
    document['employees'][1]['guidebooks'] = []
    size = len(json.dumps(document).encode())
    assert MAX_OUTPUT // 2 < size < MAX_OUTPUT
    fake(tmp_path, document)
    result = await Shelf(tmp_path).read(SERVED)
    assert result['ok'] is True and len(result['document']['guidebooks']) == 1000


@pytest.mark.asyncio
async def test_at_sv_13_overlapping_requests_share_one_run_and_survive_a_closed_connection(gate, client, airport):
    fake(airport, delay=1)
    a, _ = await client.pair(features=FEATURES)
    b, _ = await client.pair(features=FEATURES)
    for ws, ref in ((a, 'a1'), (a, 'a2'), (b, 'b1')):
        await ws.send_json({'v': 1, 'type': 'shelf', 'id': ref})
    async with asyncio.timeout(3):
        while runs(airport) < 1:
            await asyncio.sleep(.01)
    await a.close()
    answer = await client.read(b)
    assert answer['ref'] == 'b1' and answer['ok'] is True
    assert runs(airport) == 1
    # nothing is kept: the next request runs the command again
    await b.send_json({'v': 1, 'type': 'shelf', 'id': 'b2'})
    assert (await client.read(b))['ref'] == 'b2'
    assert runs(airport) == 2


@pytest.mark.asyncio
async def test_at_sv_14_logs_carry_reason_codes_only(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    fake(tmp_path)
    await Shelf(tmp_path).read(SERVED)
    command(tmp_path, 'raise SystemExit(1)')
    await Shelf(tmp_path).read(SERVED)
    bad = copy.deepcopy(DOCUMENT)
    bad['cells'][0]['title'] = 't' * 121
    fake(tmp_path, bad)
    await Shelf(tmp_path).read(SERVED)
    for marker in ('fake title marker', 'fake what marker', 'fake when marker', 'alpha', 'ghost', 'book-a'):
        assert marker not in caplog.text
    assert 'shelf_failed reason=failed' in caplog.text and 'shelf_failed reason=invalid_response' in caplog.text


def test_at_sv_15_wire_schema_examples():
    ok = {'v': 1, 'type': 'shelf_status', 'ref': 'r', 'ok': True, 'document': served_document()}
    failed = {'v': 1, 'type': 'shelf_status', 'ref': 'r', 'ok': False, 'reason': 'timeout'}
    request = {'v': 1, 'type': 'shelf', 'id': 'r'}
    server, client = validator('serverFrame'), validator('clientFrame')
    server.validate(ok)
    server.validate(failed)
    client.validate(request)
    root = Draft202012Validator(SCHEMA)
    for frame in (ok, failed, request):
        root.validate(frame)

    def broken(frame, mutate):
        value = copy.deepcopy(frame)
        mutate(value)
        return value
    for frame in (
        broken(ok, lambda f: f.pop('document')),
        broken(ok, lambda f: f.update(reason='failed')),
        broken(ok, lambda f: f['document'].pop('employees')),
        broken(ok, lambda f: f['document']['cells'][0].pop('toolsets')),
        broken(ok, lambda f: f['document']['guidebooks'][0].update(origin='other')),
        broken(ok, lambda f: f['document']['tools'][0].update(surprise=1)),
        broken(ok, lambda f: f.pop('ref')),
        broken(failed, lambda f: f.pop('reason')),
        broken(failed, lambda f: f.update(reason='other')),
        broken(failed, lambda f: f.update(document=served_document())),
    ):
        assert not server.is_valid(frame), frame
    assert not client.is_valid(broken(request, lambda f: f.pop('id')))
    assert not client.is_valid(broken(request, lambda f: f.update(extra=1)))


@pytest.mark.asyncio
async def test_shelf_frame_needs_the_negotiated_feature(gate, client, airport):
    """An app that did not ask for `shelf` gets the old answer and the command never runs."""
    fake(airport)
    ws, welcome = await client.pair(features=['rooms'])
    assert 'shelf' not in welcome
    await ws.send_json({'v': 1, 'type': 'shelf', 'id': 'old-app'})
    frame = await client.read(ws)
    assert frame == {'v': 1, 'type': 'error', 'code': 'unexpected_frame', 'ref': 'old-app'}
    assert runs(airport) == 0
