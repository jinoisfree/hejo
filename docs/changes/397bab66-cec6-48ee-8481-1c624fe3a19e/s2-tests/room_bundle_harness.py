"""Isolated-airport harness for the room-request bundle transition (V-1). Not a test module.

Inputs are read-only archives named by environment variables; no private path or
value is kept here. The airport is a temporary HERMES_HOME with a fake roster.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tarfile

import pytest

from test_google_release import release, install

PREDECESSOR_TAR = 'HEJO_V1_PREDECESSOR_TAR'
CANDIDATE_TAR = 'HEJO_V1_CANDIDATE_TAR'
TOOLS = ['google_mail_workspace', 'google_calendar_workspace', 'google_files_workspace', 'google_contacts_workspace']
MANUAL = 'shared/secretary-skills/employee-google-workspace/SKILL.md'
ROOM_CLI = 'bin/hermes-room-request'


def required_input(name):
    value = os.environ.get(name)
    if not value or not Path(value).is_file():
        pytest.skip(name + ' is not set to an archive file')
    return Path(value)


def extract(archive, destination):
    """Unpack a fixed-hash input archive; modes are part of the identity under test."""
    destination.mkdir(parents=True)
    with tarfile.open(archive) as handle:
        handle.extractall(destination, filter='tar')
    return destination / 'team-bundle'


def load_policy(path):
    spec = importlib.util.spec_from_file_location('v1_policy_' + hashlib.sha256(str(path).encode()).hexdigest()[:8], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def seal_candidate(bundle, policy, predecessor):
    """Seal a candidate tree with its own declaration (kit identity excludes the declaration file).

    The kit hash is the candidate's own observed identity: the policy pins only the six bundle
    members, so the kit folder is sealed by the team-kit side, as an operator release would be.
    """
    path = bundle / 'plugin-store/team-kit/google-connection-support.json'
    path.write_text(json.dumps({
        'schema': 'google-connection-support/1', 'component': 'team-kit', 'versions': [1],
        'disconnect_mode': 'forget_account',
        'bundle': {'version': 1, 'kit_sha256': policy.kit_identity(bundle / 'plugin-store/team-kit'),
                   'files': policy.TRANSITION_CANDIDATE['files'],
                   'predecessor': {'kit_sha256': policy.kit_identity(predecessor / 'plugin-store/team-kit'),
                                   'files': policy.TRANSITION_PREDECESSOR['files']}}}, indent=2) + '\n')
    path.chmod(0o644)


def walk(root):
    """Independent observation: every path's bytes, mode and link target. Never a product function."""
    values = {}
    for path in sorted(root.rglob('*')):
        name = str(path.relative_to(root))
        if '__pycache__' in path.parts:
            continue
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            values[name] = ('link', os.readlink(path))
        elif stat.S_ISDIR(info.st_mode):
            values[name] = ('directory', info.st_mode & 0o777)
        else:
            values[name] = ('file', hashlib.sha256(path.read_bytes()).hexdigest(), info.st_mode & 0o777)
    return values


def changed(before, after):
    return {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}


PROTECTED_TEXT = {
    'owner/team.yaml': None,
    'owner/.app-connect.lock': None,
    'hejo/devices.json': '{"devices": {"fake-device": {"revoked": false}}}\n',
    'hejo/admin.json': '{"admin": "fake"}\n',
    'owner/workshop/changes/' + 'a' * 64 + '.json': '{"id":"fake-guide","kind":"guidebook","body":"fake body"}',
    'owner/workshop/attachments/fake-attachment.bin': 'fake attachment bytes',
    'shared/hejo/journal/fake.jsonl': '{"type":"message","msg_id":"fake"}\n',
}


def build_airport(tmp_path, source_release, env, predecessor, soul_assemble, library):
    """Install the official package, then the predecessor bundle, then fake owner material."""
    home = tmp_path / 'airport'
    home.mkdir()
    (home / 'config.yaml').write_text('{}\n')
    result = install(source_release, home, env)
    assert result.returncode == 0, result.stdout + result.stderr
    shutil.copytree(predecessor / 'plugin-store', home / 'plugin-store', symlinks=True)
    for name in (*[p for p in sorted((predecessor / 'bin').iterdir())], ):
        target = home / 'bin' / name.name
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(name, target)
    (home / MANUAL).parent.mkdir(parents=True)
    shutil.copy2(predecessor / MANUAL, home / MANUAL)
    shutil.copy2(soul_assemble, home / 'bin/hermes-soul-assemble')
    (home / 'plugin-store/team-delegation/__init__.py').write_text('# synthetic existing bridge\n')
    (home / 'owner').mkdir(exist_ok=True)
    (home / 'owner/team.yaml').write_text(json.dumps({'version': 1, 'agents': {
        'default': {'roles': ['personal'], 'apps': []},
        'alpha': {'roles': ['personal'], 'apps': [], 'workshop': {'fake-guide': {
            'version': 'sha256:' + 'a' * 64, 'generation': 1, 'active': True, 'effect_key': 'fake-key-alpha',
            'stamp': '1' * 32, 'history': {}}}},
        'beta': {'roles': ['personal'], 'apps': [], 'workshop': {'fake-guide': {
            'version': 'sha256:' + 'a' * 64, 'generation': 1, 'active': True, 'effect_key': 'fake-key-beta',
            'stamp': '2' * 32, 'history': {}}}}}}))
    (home / 'owner/skill-assembly.yaml').write_text(json.dumps({'version': 1, 'employees': {'alpha': {}}}))
    (home / 'owner/policy.yaml').write_text('unrelated: keep\n')
    vault = home / 'owner/vault.yaml'
    vault.write_text(json.dumps({'google_connections': {'version': 1, 'profiles': {'alpha': {'scope': 'personal', 'account': None}}},
                                 'manuals': {'repository_name': 'synthetic-repository'}}))
    for name, text in PROTECTED_TEXT.items():
        if text is None:
            continue
        path = home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    (home / 'owner/.app-connect.lock').touch()
    for profile in ('alpha', 'beta'):
        folder = home / 'profiles' / profile
        (folder / 'plugins').mkdir(parents=True)
        (folder / 'config.yaml').write_text('{"packs":{"enabled":["mail"]},"custom":"preserve"}\n')
        (folder / '.env').write_text('FAKE_TOKEN=' + hashlib.sha256(profile.encode()).hexdigest() + '\n')
        (folder / 'auth.json').write_text(json.dumps({'fake': hashlib.sha256((profile + 'x').encode()).hexdigest()}))
    ledger = subprocess.run([sys.executable, '-B', '-c', LEDGER, str(home), str(predecessor / 'plugin-store/team-kit/lib')],
                            capture_output=True, text=True, timeout=30)
    assert ledger.returncode == 0, ledger.stderr
    return home


LEDGER = r'''
import json, sys
from pathlib import Path
root, lib = Path(sys.argv[1]), sys.argv[2]
sys.path.insert(0, lib)
from hermes_facility import plugin_store as hosts
for profile in ('default', 'alpha', 'beta'):
    home = root if profile == 'default' else root / 'profiles' / profile
    (home / 'plugins').mkdir(parents=True, exist_ok=True)
    for plugin in hosts.PLUGINS:
        host = home / 'plugins' / plugin
        if profile == 'default':
            hosts.relative_link(root / 'plugin-store' / plugin, host)
        else:
            manifest = b'provides_tools: [gmail_direct]\ncustom: keep\ngrants: [explicit-only]\n'
            hosts.restore_host(root, host, hosts.overlay(root, host, manifest))
            (host / 'plugin.yaml').chmod(0o640)
(root / 'plugin-store/links.json').write_text(json.dumps(hosts.read_links(root)))
'''


def run_entry(source_release, home, source, action, env, *extra):
    """The trusted entry: the installed checker verifies, then runs the candidate deployer."""
    return subprocess.run(
        [sys.executable, '-B', str(source_release / 'install/check_google_compat.py'), '--home', str(home),
         '--component', 'team-kit', '--target', str(source), '--deploy-bundle', action, *extra],
        env={**env, 'HERMES_HOME': str(home)}, capture_output=True, text=True, timeout=240)


def transition_cli(source_release, home, source, env):
    return subprocess.run(
        [sys.executable, '-B', str(source_release / 'install/check_google_compat.py'), '--home', str(home),
         '--component', 'team-kit', '--target', str(source), '--bundle-transition'],
        env={**env, 'HERMES_HOME': str(home)}, capture_output=True, text=True, timeout=60)


def copy_tree(source, destination):
    shutil.copytree(source, destination, symlinks=True)
    return destination


def stage_verified(policy, home, candidate, tmp_path, name='verified-stage'):
    """Reproduce the trusted entry's verify-then-copy step so faults can be injected after it."""
    identities = policy.verify_bundle_transition(home, candidate)
    stage = tmp_path / name
    shutil.copytree(candidate / 'plugin-store/team-kit', stage / 'plugin-store/team-kit', symlinks=True)
    for path in policy.BUNDLE_PATHS:
        if identities['after']['files'][path] is not None:
            (stage / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(candidate / path, stage / path)
    policy.verify_bundle(stage, identities['after'])
    return stage


INJECT = r"""
import sys
from pathlib import Path
mode, root, stage = sys.argv[1:4]
sys.path.insert(0, stage + '/plugin-store/team-kit/lib')
from hermes_facility import config_assembly
import hermes_facility.google_deployment as deployment
if mode == 'after-cli':
    real, cli = config_assembly.atomic_write, Path(root) / 'bin/hermes-room-request'
    def faulty(path, data, *args, **kwargs):
        result = real(path, data, *args, **kwargs)
        if Path(path) == cli:
            raise OSError('injected after the room CLI was created')
        return result
    config_assembly.atomic_write = faulty
elif mode == 'after-kit-rename':
    real_rename, kit = Path.rename, Path(root) / 'plugin-store/team-kit'
    def faulty(self, destination, *args, **kwargs):
        result = real_rename(self, destination, *args, **kwargs)
        if Path(destination) == kit:
            raise OSError('injected right after the kit was renamed into place')
        return result
    Path.rename = faulty
deployment.deploy_bundle(Path(root), Path(stage))
"""


def run_injected(stage, home, mode, env):
    return subprocess.run([sys.executable, '-B', '-s', '-c', INJECT, mode, str(home), str(stage)],
                          env={**env, 'HERMES_HOME': str(home)}, capture_output=True, text=True, timeout=240)


def under(name, prefixes):
    return any(name == prefix or name.startswith(prefix + '/') for prefix in prefixes)


# Literal lists: what the owner's room material is, and the only paths a bundle change may touch.
PROTECTED = ('owner/team.yaml', 'owner/vault.yaml', 'owner/policy.yaml', 'owner/skill-assembly.yaml',
             'owner/workshop', 'owner/.app-connect.lock', 'hejo/devices.json', 'hejo/admin.json',
             'config.yaml', 'profiles/alpha/config.yaml', 'profiles/beta/config.yaml',
             'profiles/alpha/.env', 'profiles/beta/.env', 'profiles/alpha/auth.json', 'profiles/beta/auth.json',
             'shared/hejo/journal')
ALLOWED = ('plugin-store/team-kit', 'plugin-store/links.json', 'plugin-store/team-delegation/plugin.yaml',
           'bin/hermes-plugin-store', 'bin/hermes-skill-assemble', 'bin/hermes-team-kit-deploy',
           'bin/hermes-room-request', 'shared/secretary-skills/employee-google-workspace/SKILL.md',
           'hejo/install-receipt.json', 'plugins/team-kit', 'plugins/team-delegation',
           'profiles/alpha/plugins', 'profiles/beta/plugins', 'profiles/alpha/skills', 'profiles/beta/skills')
BUNDLE_REGION = ('plugin-store/team-kit', 'plugin-store/team-delegation/plugin.yaml', 'bin/hermes-plugin-store',
                 'bin/hermes-skill-assemble', 'bin/hermes-team-kit-deploy', 'bin/hermes-room-request',
                 'shared/secretary-skills/employee-google-workspace/SKILL.md')


def protected_view(snapshot):
    return {name: value for name, value in snapshot.items() if under(name, PROTECTED)}


def assert_preserved(baseline, after, label, *, bundle_restored=False):
    """Protected owner material is byte/mode-identical; only allowed facility paths may differ."""
    lines = []
    before_view, after_view = protected_view(baseline), protected_view(after)
    for name in sorted(changed(before_view, after_view)):
        lines.append('PROTECTED_CHANGED ' + name)
    for name in sorted(changed(baseline, after)):
        if not under(name, ALLOWED) and not under(name, PROTECTED):
            lines.append('UNLISTED_CHANGE ' + name)
        elif under(name, ('plugin-store',)) and '.team-kit-deploy-' in name:
            lines.append('STAGE_LEFT ' + name)
    if bundle_restored:
        for name in sorted(changed({k: v for k, v in baseline.items() if under(k, BUNDLE_REGION)},
                                   {k: v for k, v in after.items() if under(k, BUNDLE_REGION)})):
            lines.append('BUNDLE_NOT_RESTORED ' + name)
        if ROOM_CLI in after:
            lines.append('BUNDLE_NOT_RESTORED ' + ROOM_CLI + ' exists')
    assert not lines, label + ' preservation comparison failed:\n' + '\n'.join(lines)
