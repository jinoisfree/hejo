"""V-1 (S2 판 A안): official bundle transition verifier and the trusted verify-then-deploy entry.

The policy pins only the six bundle members of the two transition states. The team-kit folder
itself is sealed by its own declaration (forward) and its observed identity is what the deployer
is held to; the kit folder content may differ from the reference archives (server drift).

Level 3: the released installer and checker, and the room-request candidate deployer
supplied as a read-only archive, run against an isolated HERMES_HOME with a fake roster.
Expected identities are the literals in the V-1 design, never values read from the code
under test.
"""
import hashlib
import json
from pathlib import Path
import shutil

import pytest

from room_bundle_harness import (CANDIDATE_TAR, PREDECESSOR_TAR, ROOM_CLI, MANUAL, build_airport, changed,
                                 copy_tree, extract, load_policy, required_input, run_entry, seal_candidate,
                                 transition_cli, walk)
from test_google_deployment import team_library
from test_google_release import package, release

PREDECESSOR_KIT = '028a2ac04978f6e5085d6fb2b439ef1235acd34bd2c85afd407844546e41526e'
CANDIDATE_KIT = 'aa605348321444da5f38af13718c527ebb7e940ba3ce4229cb52bdea2589cfa3'
CANDIDATE_CLI = 'b4118abc5673c2ca1dc8dae80452403f7864b0d3c4801ec195eebdb4bdb8fe25'
CANDIDATE_DEPLOYER = 'ec4105faadd9a3102f57662f7b59ea5140e594ac8256eaa07a45393dc2fc490e'
PREDECESSOR_DEPLOYER = '310fd4d5e5d516c7d0029dbae076668434bf9884da230157fe73ba5dfcee2734'
STALE_DECLARATION_KIT = 'c1b1a81e4dda23858ff0cb84e48432658ae06cf97bbc3e8b9305443d527ef5f0'
COMPANIONS = ('bin/hermes-plugin-store', 'bin/hermes-skill-assemble', 'bin/hermes-team-kit-deploy',
              'plugin-store/team-delegation/plugin.yaml', MANUAL, ROOM_CLI)


def make_world(package, team_library, tmp_path, *, patch_policy=None):
    predecessor = extract(required_input(PREDECESSOR_TAR), tmp_path / 'inputs-predecessor')
    candidate = extract(required_input(CANDIDATE_TAR), tmp_path / 'inputs-candidate')
    source, env = package
    shutil.copyfile(Path(__file__).resolve().parents[2] / 'LICENSE', source / 'LICENSE')
    released = tmp_path / 'released'
    result = release(source, released, env)
    assert result.returncode == 0, result.stderr
    if patch_policy is not None:
        patch_policy(released / 'install/check_google_compat.py')
    policy = load_policy(released / 'install/check_google_compat.py')
    seal_candidate(candidate, policy, predecessor)
    soul = team_library.parents[2] / 'bin/hermes-soul-assemble'
    home = build_airport(tmp_path, released, env, predecessor, soul, team_library)
    return dict(home=home, released=released, env=env, policy=policy, predecessor=predecessor,
                candidate=candidate, tmp=tmp_path)


@pytest.fixture
def world(package, team_library, tmp_path):
    return make_world(package, team_library, tmp_path)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def kit_of(world, root):
    return world['policy'].kit_identity(Path(root) / 'plugin-store/team-kit')


def test_forward_transition_returns_exact_identities(world):
    policy, home = world['policy'], world['home']
    result = policy.verify_bundle_transition(home, world['candidate'])
    assert set(result) == {'before', 'after'}
    assert result['before']['kit_sha256'] == PREDECESSOR_KIT and result['after']['kit_sha256'] == CANDIDATE_KIT
    assert set(result['before']['files']) == set(COMPANIONS) == set(result['after']['files'])
    assert result['before']['files'][ROOM_CLI] is None
    assert result['before']['files']['bin/hermes-team-kit-deploy']['sha256'] == PREDECESSOR_DEPLOYER
    assert result['after']['files'][ROOM_CLI] == {'sha256': CANDIDATE_CLI, 'mode': 0o755}
    assert result['after']['files']['bin/hermes-team-kit-deploy'] == {'sha256': CANDIDATE_DEPLOYER, 'mode': 0o755}


def test_cli_transition_check_is_read_only_and_matches(world):
    before = walk(world['home'])
    result = transition_cli(world['released'], world['home'], world['candidate'], world['env'])
    assert result.returncode == 0, result.stderr
    assert 'GOOGLE_COMPAT_OK' in result.stdout
    assert json.loads(result.stdout.splitlines()[0])['after']['kit_sha256'] == CANDIDATE_KIT
    assert walk(world['home']) == before


def test_forward_promotion_then_exact_reverse_with_cli_absent(world):
    policy, home, released, env = world['policy'], world['home'], world['released'], world['env']
    original = walk(home)
    result = run_entry(released, home, world['candidate'], 'apply', env)
    assert result.returncode == 0, result.stdout + result.stderr
    lines = result.stdout.splitlines()
    verified = next(i for i, line in enumerate(lines) if line.startswith('BUNDLE_TRANSITION_VERIFIED'))
    started = next(i for i, line in enumerate(lines) if line.startswith('BUNDLE_DEPLOYER_START'))
    assert verified < started < lines.index('BUNDLE_DEPLOYER_EXIT 0') and lines[-1] == 'GOOGLE_COMPAT_OK'
    assert kit_of(world, home) == CANDIDATE_KIT
    assert (home / ROOM_CLI).is_file() and sha(home / ROOM_CLI) == CANDIDATE_CLI
    assert (home / ROOM_CLI).stat().st_mode & 0o777 == 0o755
    assert sha(home / 'bin/hermes-team-kit-deploy') == CANDIDATE_DEPLOYER
    policy.verify_bundle(home)
    # Exact reverse: the predecessor bytes come back and the CLI is exactly absent again.
    result = run_entry(released, home, world['predecessor'], 'rollback', env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not (home / ROOM_CLI).exists() and not (home / ROOM_CLI).is_symlink()
    assert kit_of(world, home) == PREDECESSOR_KIT
    assert sha(home / 'bin/hermes-team-kit-deploy') == PREDECESSOR_DEPLOYER
    restored = walk(home)
    bundle = ('plugin-store/team-kit', *COMPANIONS)
    assert {k: v for k, v in restored.items() if any(k == p or k.startswith(p + '/') for p in bundle)} == {
        k: v for k, v in original.items() if any(k == p or k.startswith(p + '/') for p in bundle)}


@pytest.mark.parametrize('damage', ['kit-byte', 'kit-extra', 'kit-mode', 'companion-byte', 'companion-mode',
                                    'cli-missing', 'deployer-byte', 'cli-extra-in-predecessor'])
def test_candidate_mismatch_is_denied_and_deployer_never_runs(world, damage):
    policy, home, candidate, released, env = (world[k] for k in ('policy', 'home', 'candidate', 'released', 'env'))
    marker = world['tmp'] / 'deployer-ran'
    kit = candidate / 'plugin-store/team-kit'
    if damage == 'kit-byte':
        with (kit / '__init__.py').open('a') as stream: stream.write('\n# changed\n')
    elif damage == 'kit-extra':
        (kit / 'extra.txt').write_text('unexpected\n')
    elif damage == 'kit-mode':
        (kit / '__init__.py').chmod(0o600)
    elif damage == 'companion-byte':
        with (candidate / 'bin/hermes-plugin-store').open('a') as stream: stream.write('\n# changed\n')
    elif damage == 'companion-mode':
        (candidate / ROOM_CLI).chmod(0o700)
    elif damage == 'cli-missing':
        (candidate / ROOM_CLI).unlink()
    elif damage == 'deployer-byte':
        with (candidate / 'bin/hermes-team-kit-deploy').open('a') as stream:
            stream.write('\nopen(%r, "w").write("ran")\n' % str(marker))
    elif damage == 'cli-extra-in-predecessor':
        shutil.copy2(candidate / ROOM_CLI, home / ROOM_CLI)
    before = walk(home)
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle_transition(home, candidate)
    result = run_entry(released, home, candidate, 'apply', env)
    assert result.returncode != 0
    assert 'BUNDLE_DEPLOYER_START' not in result.stdout and not marker.exists()
    assert walk(home) == before


def test_candidate_cannot_authorize_itself_by_sealing_its_own_declaration(world):
    policy, home, candidate, released, env = (world[k] for k in ('policy', 'home', 'candidate', 'released', 'env'))
    marker = world['tmp'] / 'deployer-ran'
    with (candidate / 'bin/hermes-team-kit-deploy').open('a') as stream:
        stream.write('\nopen(%r, "w").write("ran")\n' % str(marker))
    support = candidate / 'plugin-store/team-kit/google-connection-support.json'
    document = json.loads(support.read_text())
    document['bundle']['files']['bin/hermes-team-kit-deploy'] = policy.file_identity(candidate / 'bin/hermes-team-kit-deploy')
    support.write_text(json.dumps(document))
    policy.verify_bundle(candidate)  # self-consistent, which is exactly what must not be enough
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle_transition(home, candidate)
    result = run_entry(released, home, candidate, 'apply', env)
    assert result.returncode != 0 and not marker.exists() and 'BUNDLE_DEPLOYER_START' not in result.stdout


def test_installed_home_drift_and_unapproved_directions_are_denied(world):
    policy, home, candidate, predecessor = (world[k] for k in ('policy', 'home', 'candidate', 'predecessor'))
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle_transition(home, predecessor)           # no change is not a transition
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle_transition(home, home / 'plugin-store')  # the source cannot be inside the home
    with (home / 'bin/hermes-skill-assemble').open('a') as stream: stream.write('\n# local edit\n')
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle_transition(home, candidate)


def test_rollback_source_declaration_is_schema_checked_not_byte_pinned(world):
    policy, home, predecessor, candidate = (world[k] for k in ('policy', 'home', 'predecessor', 'candidate'))
    declared = json.loads((predecessor / 'plugin-store/team-kit/google-connection-support.json').read_text())
    assert declared['bundle']['kit_sha256'] == STALE_DECLARATION_KIT
    with pytest.raises(policy.CompatibilityError) as caught:        # ordinary verification stays strict
        policy.verify_bundle(home)
    assert str(caught.value) == 'GOOGLE_BUNDLE_KIT_MISMATCH'
    policy.verify_bundle(candidate)                                  # the sealed candidate verifies by itself
    assert policy.verify_bundle_transition(home, candidate)['before']['kit_sha256'] == PREDECESSOR_KIT
    # A rollback source is the pinned predecessor shape by its six members. Its declaration is the
    # server's own (stale or not); it is read for versions after a schema check, never byte-pinned.
    installed = copy_tree(candidate, world['tmp'] / 'installed-candidate-copy')
    other = copy_tree(predecessor, world['tmp'] / 'other-predecessor')
    support = other / 'plugin-store/team-kit/google-connection-support.json'
    document = json.loads(support.read_text()); document['versions'] = [1, 2]
    support.write_text(json.dumps(document))
    result = policy.verify_bundle_transition(installed, other)
    assert result['after']['kit_sha256'] == kit_of(world, other)
    assert result['after']['files'] == policy.TRANSITION_PREDECESSOR['files']
    for broken in ({'component': 'hejo'}, {'disconnect_mode': None}, {'versions': []}, {'schema': 'other/1'}):
        bad = copy_tree(predecessor, world['tmp'] / ('bad-' + next(iter(broken))))
        path = bad / 'plugin-store/team-kit/google-connection-support.json'
        value = json.loads(path.read_text()); value.update(broken)
        path.write_text(json.dumps(value))
        with pytest.raises(policy.CompatibilityError):
            policy.verify_bundle_transition(installed, bad)


def test_server_like_home_with_kit_drift_promotes_and_reverses(world):
    # The server's kit folder has moved on since the reference archive; its six members have not.
    policy, home, released, env = world['policy'], world['home'], world['released'], world['env']
    (home / 'plugin-store/team-kit/lib/server-drift.txt').write_text('later kit update\n')
    drifted = kit_of(world, home)
    assert drifted != PREDECESSOR_KIT
    backup = copy_tree(home, world['tmp'] / 'server-kit-backup')
    result = policy.verify_bundle_transition(home, world['candidate'])
    assert result['before'] == {'kit_sha256': drifted, 'files': policy.TRANSITION_PREDECESSOR['files']}
    assert result['after']['kit_sha256'] == CANDIDATE_KIT
    ran = run_entry(released, home, world['candidate'], 'apply', env)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert 'BUNDLE_DEPLOYER_START after' in ran.stdout
    assert kit_of(world, home) == CANDIDATE_KIT and sha(home / ROOM_CLI) == CANDIDATE_CLI
    back = run_entry(released, home, backup, 'rollback', env)
    assert back.returncode == 0, back.stdout + back.stderr
    assert 'BUNDLE_DEPLOYER_START before' in back.stdout
    assert kit_of(world, home) == drifted and not (home / ROOM_CLI).exists()
    assert sha(home / 'bin/hermes-team-kit-deploy') == PREDECESSOR_DEPLOYER


def test_resealed_candidate_with_other_kit_content_is_accepted_and_deployed_as_sealed(world):
    policy, home, candidate, released, env = (world[k] for k in ('policy', 'home', 'candidate', 'released', 'env'))
    (candidate / 'plugin-store/team-kit/newer-kit-module.txt').write_text('operator kit moved on\n')
    with pytest.raises(policy.CompatibilityError):                  # unsealed change: the seal no longer holds
        policy.verify_bundle_transition(home, candidate)
    seal_candidate(candidate, policy, world['predecessor'])
    sealed = kit_of(world, candidate)
    assert sealed != CANDIDATE_KIT
    result = policy.verify_bundle_transition(home, candidate)
    assert result['after'] == {'kit_sha256': sealed, 'files': policy.TRANSITION_CANDIDATE['files']}
    ran = run_entry(released, home, candidate, 'apply', env)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert kit_of(world, home) == sealed and (home / 'plugin-store/team-kit/newer-kit-module.txt').is_file()


def test_policy_pins_only_the_six_members(world):
    policy = world['policy']
    for row in (policy.TRANSITION_PREDECESSOR, policy.TRANSITION_CANDIDATE):
        assert set(row) == {'files'} and set(row['files']) == set(COMPANIONS)
    assert not hasattr(policy, 'PREDECESSOR_EMBEDDED_DECLARATION_SHA256')


@pytest.mark.parametrize('version', [2, 'one'])
def test_account_version_guard_still_applies(world, version):
    policy, home, candidate = world['policy'], world['home'], world['candidate']
    vault = home / 'owner/vault.yaml'
    document = json.loads(vault.read_text()); document['google_connections']['version'] = version
    vault.write_text(json.dumps(document))
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle_transition(home, candidate)
    result = run_entry(world['released'], home, candidate, 'apply', world['env'])
    assert result.returncode != 0 and 'BUNDLE_DEPLOYER_START' not in result.stdout


def test_entry_refuses_a_checker_that_is_not_the_installed_policy(world):
    foreign = world['tmp'] / 'foreign-release'
    copy_tree(world['released'], foreign)
    before = walk(world['home'])
    result = run_entry(foreign, world['home'], world['candidate'], 'apply', world['env'])
    assert result.returncode != 0 and 'BUNDLE_TRANSITION_VERIFIED' not in result.stdout
    assert walk(world['home']) == before


def test_five_member_identity_means_the_room_cli_is_absent(world):
    policy, home = world['policy'], world['home']
    five = {'kit_sha256': PREDECESSOR_KIT, 'files': {n: v for n, v in policy.TRANSITION_PREDECESSOR['files'].items()
                                                      if n != ROOM_CLI}}
    policy.verify_bundle(home, five)
    shutil.copy2(world['candidate'] / ROOM_CLI, home / ROOM_CLI)
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle(home, five)                              # unexpected presence
    six = {'kit_sha256': PREDECESSOR_KIT, 'files': dict(policy.TRANSITION_PREDECESSOR['files'])}
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle(home, six)
    missing = {'kit_sha256': PREDECESSOR_KIT, 'files': {n: v for n, v in six['files'].items() if n != MANUAL}}
    with pytest.raises(policy.CompatibilityError):
        policy.verify_bundle(home, missing)                           # a dropped notation is refused


def test_release_gate_and_schemas_equal_the_source_projection(world, package):
    source, _ = package
    released = world['released']
    def projection(root, top):
        files = {}
        for path in sorted((root / top).rglob('*')):
            relative = path.relative_to(root).as_posix()
            if '__pycache__' in path.parts or path.suffix == '.pyc' or relative.startswith('gate/tests'):
                continue
            files[relative] = path.read_bytes() if path.is_file() else None
        return files
    for top in ('gate', 'schemas'):
        assert projection(released, top) == projection(source, top)
