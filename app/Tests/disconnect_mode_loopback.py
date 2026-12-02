"""AC-W1-a loopback: the frames the app really builds, handled by a real gate with a fake team-kit.

usage: disconnect_mode_loopback.py <frames.json> <gate-root> <public|server-line>

`frames.json` comes from `app-tests --disconnect-mode-frames <path>` (the app's own frames for a row that
declares `disconnect_mode`, and for a row that declares nothing, which is also the frame of app 0.2.14).
The gate is imported from <gate-root>; the team-kit is a fake executable in a temporary home.

- public: the gate of this repository never learned the declaration. Both frames must still disconnect,
  and the kit must not receive a meaning argument.
- server-line: a gate that enforces the declaration. The declared frame must reach the kit with
  `--disconnect-mode forget_account`; the old frame must be refused UPDATE_REQUIRED without any kit call.
"""
import asyncio
import json
import os
import pathlib
import shutil
import sys
import tempfile

KIT = """#!%(python)s
import json, os, sys
argv = sys.argv[1:]
with open(os.path.join(os.environ['HERMES_HOME'], 'kit-calls.log'), 'a') as log:
    log.write(json.dumps(argv) + '\\n')
ROW = %(row)s
if argv[:1] == ['status']:
    reply = {'schema': 'hermes-connections/1', 'agents': [{'profile': 'alpha', 'connections': [ROW]}]}
elif argv[:1] == ['apps']:
    reply = {'schema': 'hermes-installed-apps/1', 'agents': [{'profile': 'alpha', 'connected': [], 'connectable': [], 'unavailable': []}]}
elif argv[:2] == ['account', 'disconnect']:
    reply = {'outcome': 'done', 'reason': 'DISCONNECTED'}
else:
    reply = {'outcome': 'done'}
print(json.dumps(reply))
"""


class Admin:
    async def request(self, method, route, **kwargs):
        if route == '/api/env':
            return {}
        if route == '/api/mcp/servers':
            return {'servers': []}
        if route == '/api/mcp/catalog':
            return {'entries': []}
        return []


def kit_row(connection):
    return {'id': connection.split(':', 1)[1], 'group': 'account', 'service': 'synthetic', 'scope': 'personal',
            'reconnect': 'personal', 'label': 'Synthetic', 'state': 'connected', 'account': None,
            'disconnect_mode': 'forget_account',
            'actions': [{'id': 'account_connect', 'label': '연결', 'primary': False},
                        {'id': 'account_disconnect', 'label': '연결 해제', 'primary': True}]}


def validate_client_frame(root, frame):
    from jsonschema import Draft202012Validator
    contract = json.loads((root / 'schemas/hejo-wire-v1.json').read_text())
    Draft202012Validator(dict(contract, oneOf=[{'$ref': '#/$defs/clientFrame'}])).validate(dict(frame, id='loopback-1'))


async def run_case(root, name, frame, mode):
    from gate.connection_manager import Connections
    home = pathlib.Path(tempfile.mkdtemp(prefix='hjw1.'))
    try:
        (home / 'bin').mkdir()
        kit = home / 'bin/hermes-connections'
        kit.write_text(KIT % {'python': sys.executable, 'row': repr(kit_row(frame['connection']))})
        kit.chmod(0o755)
        os.environ.update(HOME=str(home), HERMES_ROOT=str(home), HERMES_HOME=str(home))
        manager = Connections(home, lambda: [{'id': 'alpha', 'name': 'Synthetic'}], admin=Admin(), snapshot=lambda: None)
        reply = await manager.perform('device', json.loads(json.dumps(frame)))
        calls = [json.loads(line) for line in (home / 'kit-calls.log').read_text().splitlines()]
        sent = [argv for argv in calls if argv[:2] == ['account', 'disconnect']]
        return reply, sent
    finally:
        shutil.rmtree(home, ignore_errors=True)


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print('PASS', message)


async def main():
    frames = json.loads(pathlib.Path(sys.argv[1]).read_text())
    root = pathlib.Path(sys.argv[2]).resolve()
    mode = sys.argv[3]
    sys.path.insert(0, str(root))
    declared, legacy = frames['declared'], frames['legacy']
    for name, frame in (('declared', declared), ('legacy', legacy)):
        validate_client_frame(root, frame)
        check(frame['action'] == 'account_disconnect' and frame['reauth'] is True, f'{name} frame is a reauthenticated account_disconnect')
    check(declared['values'] == {'disconnect_mode': 'forget_account'} and 'values' not in legacy, 'app frames: declared carries the meaning, legacy carries no values')
    reply, sent = await run_case(root, 'declared', declared, mode)
    check(reply.get('outcome') == 'done' and len(sent) == 1, f'{mode} gate: declared frame disconnects once')
    if mode == 'server-line':
        args = sent[0]
        at = args.index('--disconnect-mode')
        check(args[at + 1] == 'forget_account', 'server-line gate: fake kit received --disconnect-mode forget_account')
    else:
        check('--disconnect-mode' not in sent[0], 'public gate: disconnects without a meaning argument')
    reply, sent = await run_case(root, 'legacy', legacy, mode)
    if mode == 'server-line':
        check(reply.get('outcome') == 'refused' and reply.get('reason') == 'UPDATE_REQUIRED' and not sent, 'server-line gate: app 0.2.14 frame (no values) is UPDATE_REQUIRED, kit not called')
    else:
        check(reply.get('outcome') == 'done' and len(sent) == 1, 'public gate: old frame still disconnects')
    print('AC-W1-a LOOPBACK PASS', mode)


if len(sys.argv) != 4 or sys.argv[3] not in ('public', 'server-line'):
    sys.exit(__doc__)
asyncio.run(main())
