"""AT-V1-07: promotion, reverse and failed-transaction recovery never touch the owner's room material.

Level 3: the released installer and checker and the room-request candidate deployer run in an
isolated HERMES_HOME with fake roster, workshop, credentials and journal. The harness walks
the whole home itself (path, SHA-256, mode, link target); no product function builds the
expectation. Protected and allowed path lists are literals in room_bundle_harness.py.
"""
import hashlib
from pathlib import Path
import shutil

import pytest

from room_bundle_harness import (CANDIDATE_TAR, ROOM_CLI, assert_preserved, extract,
                                 required_input, run_entry, run_injected, stage_verified, walk)
from test_google_deployment import team_library
from test_google_release import package
from test_room_bundle_transition import make_world, world

ANCHOR = "        deploy(args.root, args.bundle or args.source, bundle=args.bundle is not None)\n"
MUTATION = "        (Path(args.root) / 'owner/team.yaml').open('ab').write(b'\\n')\n"


def test_baseline_has_every_protected_kind(world):
    snapshot = walk(world['home'])
    for name in ('owner/team.yaml', 'owner/vault.yaml', 'owner/.app-connect.lock', 'hejo/devices.json',
                 'hejo/admin.json', 'config.yaml', 'profiles/alpha/config.yaml', 'profiles/beta/config.yaml',
                 'profiles/alpha/.env', 'profiles/beta/.env', 'profiles/alpha/auth.json', 'profiles/beta/auth.json'):
        assert name in snapshot, name
    assert any(name.startswith('owner/workshop/changes/') for name in snapshot)
    assert any(name.startswith('owner/workshop/attachments/') for name in snapshot)
    assert any(name.startswith('shared/hejo/journal/') for name in snapshot)
    assert ROOM_CLI not in snapshot


def test_failure_recovery_promotion_and_reverse_preserve_owner_material(world):
    policy, home, released, env = world['policy'], world['home'], world['released'], world['env']
    baseline = walk(home)

    # ④ the error arrives right after the kit was renamed into place.
    stage = stage_verified(policy, home, world['candidate'], world['tmp'], 'stage-rename')
    result = run_injected(stage, home, 'after-kit-rename', env)
    assert result.returncode != 0 and 'injected right after the kit was renamed' in result.stderr
    assert_preserved(baseline, walk(home), 'after rename failure', bundle_restored=True)

    # ③ the error arrives right after the room CLI was created.
    stage = stage_verified(policy, home, world['candidate'], world['tmp'], 'stage-cli')
    result = run_injected(stage, home, 'after-cli', env)
    assert result.returncode != 0 and 'injected after the room CLI was created' in result.stderr
    assert_preserved(baseline, walk(home), 'after CLI creation failure', bundle_restored=True)

    # ① promotion through the trusted entry.
    result = run_entry(released, home, world['candidate'], 'apply', env)
    assert result.returncode == 0, result.stdout + result.stderr
    promoted = walk(home)
    assert ROOM_CLI in promoted
    assert_preserved(baseline, promoted, 'after promotion')

    # ② normal reverse with the predecessor as source.
    result = run_entry(released, home, world['predecessor'], 'rollback', env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert_preserved(baseline, walk(home), 'after reverse', bundle_restored=True)


def test_preservation_comparison_detects_a_deployer_that_rewrites_the_roster(package, team_library, tmp_path):
    """Detection power. The tampered deployer is accepted by a policy copy made to match it, so the
    run reaches the protected-material comparison, which must fail on owner/team.yaml."""
    probe = extract(required_input(CANDIDATE_TAR), tmp_path / 'probe')
    text = (probe / 'bin/hermes-team-kit-deploy').read_text()
    assert text.count(ANCHOR) == 1
    mutated = text.replace(ANCHOR, ANCHOR + MUTATION)
    original_sha = hashlib.sha256(text.encode()).hexdigest()
    mutated_sha = hashlib.sha256(mutated.encode()).hexdigest()

    def match_policy(path):
        body = path.read_text()
        assert body.count(original_sha) == 1
        path.write_text(body.replace(original_sha, mutated_sha))

    (tmp_path / 'mutant').mkdir()
    world = make_world(package, team_library, tmp_path / 'mutant', patch_policy=match_policy)
    deployer = world['candidate'] / 'bin/hermes-team-kit-deploy'
    deployer.write_text(mutated)
    baseline = walk(world['home'])
    result = run_entry(world['released'], world['home'], world['candidate'], 'apply', world['env'])
    # Verification and the post-deploy identity check accept it; only the comparison can tell.
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'BUNDLE_TRANSITION_VERIFIED' in result.stdout
    with pytest.raises(AssertionError) as caught:
        assert_preserved(baseline, walk(world['home']), 'tampered deployer')
    diagnostic = str(caught.value)
    print('DETECTION_DIAGNOSTIC\n' + diagnostic)
    assert 'preservation comparison failed' in diagnostic
    assert 'PROTECTED_CHANGED owner/team.yaml' in diagnostic
    assert 'UNLISTED_CHANGE' not in diagnostic
