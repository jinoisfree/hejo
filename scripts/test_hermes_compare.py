"""AT-HHF-09 through 11: test the comparison decision and process boundaries."""
import os
from pathlib import Path
import signal
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import hermes_compare as compare


class ComparisonTests(unittest.TestCase):
    def test_candidate_must_prove_each_promise(self):
        file = "gate/tests/test_progress.py"
        node = file + "::test_contract"
        extra = "gate/tests/test_other.py"
        cases = (
            ("candidate failure", compare.PASS, compare.FAIL, 1),
            ("non-promise failure", compare.PASS, compare.PASS, 0),
            ("all pass", compare.PASS, compare.PASS, 0),
            ("common failure", compare.FAIL, compare.FAIL, 1),
            ("skip", compare.PASS, compare.UNOBSERVED, 1),
            ("collection error", compare.PASS, None, 1),
            ("missing", None, None, 1),
            ("timeout", compare.PASS, compare.TIMEOUT, 1),
        )
        with patch.object(compare, "PROMISE_NODES", {node}):
            for title, base, candidate, expected_exit in cases:
                with self.subTest(title=title):
                    base_runs = {
                        file: {"nodes": {node: base} if base else {}, "exit_code": 0},
                        extra: {"nodes": {extra: compare.PASS}, "exit_code": 0},
                    }
                    candidate_runs = {
                        file: {"nodes": {node: candidate} if candidate else {}, "exit_code": 2 if title == "collection error" else 0},
                        extra: {"nodes": {extra: compare.FAIL if title == "non-promise failure" else compare.PASS}, "exit_code": 0},
                    }
                    rows = compare.comparison([file, extra], base_runs, candidate_runs)
                    unproven, warnings, known = compare.decisions(rows)
                    self.assertEqual(compare.exit_code(unproven, [], known), expected_exit)
                    self.assertEqual(unproven, [node] if expected_exit else [])
                    self.assertEqual(warnings, [extra] if title == "non-promise failure" else [])

    def test_missing_case_from_promised_file_blocks_candidate(self):
        file = "gate/tests/test_progress.py"
        kept = file + "::test_kept"
        missing = file + "::test_missing"
        baseline = {file: {"nodes": {kept: compare.PASS, missing: compare.PASS}, "exit_code": 0}}
        candidate = {file: {"nodes": {kept: compare.PASS}, "exit_code": 0}}
        rows = compare.comparison([file], baseline, candidate)
        absent = next(row for row in rows if row["test"] == missing)
        self.assertTrue(absent["promise"])
        self.assertEqual(absent["candidate"], compare.UNOBSERVED)
        unproven, warnings, known = compare.decisions(rows)
        self.assertEqual(unproven, [missing])
        self.assertEqual(warnings, [])
        self.assertEqual(compare.exit_code(unproven, [], known), 1)

    def test_known_blocker_is_reported_separately_and_still_blocks(self):
        project, = compare.KNOWN_BLOCKERS
        other = f"{compare.DELIVERY}::owner_allowed"
        with patch.object(compare, "PROMISE_NODES", {other}):
            for project_result, other_result in ((compare.FAIL, compare.PASS),
                                                 (compare.PASS, compare.PASS),
                                                 (compare.FAIL, compare.FAIL)):
                with self.subTest(project=project_result, other=other_result):
                    baseline = {compare.DELIVERY: {"nodes": {project: compare.PASS, other: compare.PASS}, "exit_code": 0}}
                    candidate = {compare.DELIVERY: {"nodes": {project: project_result, other: other_result}, "exit_code": 0}}
                    rows = compare.comparison([compare.DELIVERY], baseline, candidate)
                    missing, warnings, known = compare.decisions(rows)
                    self.assertEqual(missing, [other] if other_result == compare.FAIL else [])
                    if project_result == compare.FAIL:
                        self.assertEqual([(item["test"], item["followup"]) for item in known], [(project, "F7")])
                        self.assertEqual(warnings, [])
                        self.assertEqual(compare.exit_code(missing, [], known), 1)
                    else:
                        self.assertEqual(known, [])
                        self.assertIn("막힘 해소됨: 목록에서 지울 것", warnings[0])
                        self.assertEqual(compare.exit_code(missing, [], known), 0)

    def test_collection_and_skip_are_unobserved(self):
        node = "test_probe.py::test_contract"
        skip = [("collected", [node]), ("test", node, "setup", "skipped")]
        self.assertEqual(compare.collected_results(skip, 0), {node: compare.UNOBSERVED})
        self.assertEqual(compare.collected_results(skip[:1], 2), {node: compare.UNOBSERVED})

    def test_timeout_kills_group(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            script = (
                "import subprocess, sys, time\n"
                "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                "print(child.pid, flush=True)\n"
                "time.sleep(60)\n"
            )
            log = root / "child.log"
            begin = time.monotonic()
            self.assertIsNone(compare.run_process(
                [sys.executable, "-c", script], root, {"PATH": os.defpath}, log, 1))
            self.assertLess(time.monotonic() - begin, 5)
            pid = int(log.read_text())
            deadline = time.monotonic() + 3
            while True:
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    break
                if time.monotonic() >= deadline:
                    # Avoid leaving a sleeping child even if the test detects a regression.
                    os.kill(pid, signal.SIGKILL)
                    self.fail("timed-out process group left a child alive")
                time.sleep(0.02)

    def test_protected_write_is_seen_even_when_test_catches_the_error(self):
        root = Path(compare.__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            scratch = Path(temp)
            protected = scratch / "operating-airport"
            protected.mkdir()
            output = scratch / "output"
            output.mkdir()
            fake = scratch / "test_attempt.py"
            fake.write_text(
                "from pathlib import Path\n"
                "import pytest\n"
                "def test_attempt():\n"
                "    with pytest.raises(PermissionError):\n"
                f"        Path({str(protected / 'attempt')!r}).write_text('fixture')\n"
            )
            run, = compare.run_suite(
                root, "test", scratch, Path(sys.executable),
                [str(fake)], output, 20, (protected,), [],
            ).values()
            self.assertEqual(run["exit_code"], 0, (output / run["log"]).read_text())
            self.assertTrue(run["guard_active"])
            self.assertTrue(run["temporary_removed"])
            self.assertFalse((protected / "attempt").exists())
            self.assertEqual([row["event"] for row in run["write_attempts"]], ["open"])
            self.assertEqual(compare.exit_code([], run["write_attempts"]), 1)


if __name__ == "__main__":
    unittest.main()
