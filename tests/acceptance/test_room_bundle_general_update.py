"""V-1 AC-V1-01 (general updates): an ordinary team-kit bundle update still goes through the same checks.

The room-request deployer asks the installed checker about every bundle deployment, not only the pinned
5-to-6 change. An update that leaves the room CLI present in both or absent in both is judged by the
existing general verification; adding or removing the CLI any other way is refused. The deployer is the
read-only candidate tree, run as an operator would run it. Fake roster only.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from room_bundle_harness import ROOM_CLI, assert_preserved, copy_tree, run_entry, walk
from test_google_deployment import team_library
from test_google_release import package
from test_room_bundle_transition import world, make_world

SUPPORT = 'plugin-store/team-kit/google-connection-support.json'


def identity(policy, root):
    return {'kit_sha256': policy.kit_identity(root / 'plugin-store/team-kit'),
            'files': {name: (policy.file_identity(root / name) if (root / name).exists() else None)
                      for name in policy.BUNDLE_PATHS}}


def seal(policy, source, predecessor):
    """Give a source tree its own declaration (kit hash excludes the declaration file)."""
    row = identity(policy, source)
    files = {name: item for name, item in row['files'].items() if item is not None}  # five members when no CLI
    (source / SUPPORT).write_text(json.dumps({
        'schema': 'google-connection-support/1', 'component': 'team-kit', 'versions': [1],
        'disconnect_mode': 'forget_account',
        'bundle': {'version': 1, 'kit_sha256': row['kit_sha256'], 'files': files, 'predecessor': predecessor}}))
    return row


def deploy(world, source, action='apply'):
    """An ordinary operator run of the v6 deployer tree against the home."""
    env = {**world['env'], 'HERMES_HOME': str(world['home'])}
    return subprocess.run([sys.executable, '-B', '-s', str(world['candidate'] / 'bin/hermes-team-kit-deploy'),
                           action, '--root', str(world['home']), '--bundle', str(source)],
                          env=env, capture_output=True, text=True, timeout=240)


def undeclared_home(world):
    """The installed predecessor with a plain support declaration and no bundle claim of its own."""
    (world['home'] / SUPPORT).write_text(json.dumps({
        'schema': 'google-connection-support/1', 'component': 'team-kit', 'versions': [1],
        'disconnect_mode': 'forget_account'}))
    return identity(world['policy'], world['home'])


def promote(world):
    result = run_entry(world['released'], world['home'], world['candidate'], 'apply', world['env'])
    assert result.returncode == 0, result.stdout + result.stderr


def refused(world, source, before):
    policy, home = world['policy'], world['home']
    with pytest.raises(policy.CompatibilityError) as caught:
        policy.verify_bundle_transition(home, source)
    assert str(caught.value) == 'GOOGLE_BUNDLE_TRANSITION_UNAPPROVED'
    result = deploy(world, source)
    assert result.returncode != 0 and walk(home) == before
    entry = run_entry(world['released'], home, source, 'apply', world['env'])
    assert entry.returncode != 0 and 'BUNDLE_DEPLOYER_START' not in entry.stdout and walk(home) == before


def test_cli_absent_to_absent_update_is_judged_by_general_verification(world):
    policy, home = world['policy'], world['home']
    predecessor = undeclared_home(world)
    source = copy_tree(world['predecessor'], world['tmp'] / 'update-without-cli')
    (source / 'plugin-store/team-kit/general-update.txt').write_text('ordinary update\n')
    seal(policy, source, predecessor)
    result = policy.verify_bundle_transition(home, source)
    assert result['before'] == predecessor and set(result['after']['files']) == set(predecessor['files'])
    assert result['before']['files'][ROOM_CLI] is None and result['after']['files'][ROOM_CLI] is None
    before = walk(home)
    ran = deploy(world, source)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert (home / 'plugin-store/team-kit/general-update.txt').read_text() == 'ordinary update\n'
    assert not (home / ROOM_CLI).exists()
    assert policy.kit_identity(home / 'plugin-store/team-kit') == result['after']['kit_sha256']
    assert_preserved(before, walk(home), 'general update without CLI')


def test_cli_present_to_present_update_then_pinned_reverse_is_still_available(world):
    policy, home = world['policy'], world['home']
    promote(world)
    installed = identity(policy, home)
    source = copy_tree(world['candidate'], world['tmp'] / 'update-with-cli')
    (source / 'plugin-store/team-kit/general-update.txt').write_text('ordinary update\n')
    seal(policy, source, installed)
    result = policy.verify_bundle_transition(home, source)
    assert result['before'] == installed and result['after']['files'][ROOM_CLI] == installed['files'][ROOM_CLI]
    before = walk(home)
    ran = deploy(world, source)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert (home / 'plugin-store/team-kit/general-update.txt').is_file()
    assert (home / ROOM_CLI).is_file()
    assert_preserved(before, walk(home), 'general update with CLI')
    # Only the kit folder moved; the six members are still the pinned candidate, so the pinned
    # reverse stays available (an ordinary kit update must not strand the rollback).
    result = policy.verify_bundle_transition(home, world['predecessor'])
    assert result['before']['files'] == policy.TRANSITION_CANDIDATE['files']
    assert result['after']['files'] == policy.TRANSITION_PREDECESSOR['files']
    back = run_entry(world['released'], home, world['predecessor'], 'rollback', world['env'])
    assert back.returncode == 0, back.stdout + back.stderr
    assert not (home / ROOM_CLI).exists()


def test_self_declared_cli_addition_is_refused(world):
    policy, home = world['policy'], world['home']
    predecessor = identity(policy, home)
    source = copy_tree(world['predecessor'], world['tmp'] / 'adds-cli')
    shutil.copy2(world['candidate'] / ROOM_CLI, source / ROOM_CLI)
    seal(policy, source, predecessor)
    policy.verify_bundle(source)  # self-consistent: its own declaration agrees with it
    refused(world, source, walk(home))


def test_cli_removal_to_a_source_whose_members_are_not_the_pinned_predecessor_is_refused(world):
    policy, home = world['policy'], world['home']
    promote(world)
    installed = identity(policy, home)
    source = copy_tree(world['predecessor'], world['tmp'] / 'drops-cli')
    with (source / 'bin/hermes-skill-assemble').open('a') as stream: stream.write('\n# not the pinned member\n')
    seal(policy, source, installed)
    policy.verify_bundle(source)
    refused(world, source, walk(home))


def test_pinned_stale_declaration_is_not_an_ordinary_update_source(world):
    policy, home, predecessor = world['policy'], world['home'], world['predecessor']
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle_transition(home, predecessor)       # no change, stale declaration: no gate opens
    # The entry only runs the pinned transitions; an ordinary update never starts a deployer from it.
    source = copy_tree(predecessor, world['tmp'] / 'ordinary')
    (source / 'plugin-store/team-kit/general-update.txt').write_text('x\n')
    seal(policy, source, undeclared_home(world))
    assert policy.verify_bundle_transition(home, source)['after']['kit_sha256'] == policy.kit_identity(source / 'plugin-store/team-kit')
    before = walk(home)
    entry = run_entry(world['released'], home, source, 'apply', world['env'])
    assert entry.returncode != 0 and 'BUNDLE_DEPLOYER_START' not in entry.stdout and walk(home) == before
