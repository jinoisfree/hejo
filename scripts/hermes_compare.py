#!/usr/bin/env python3
"""Compare the same hejo tests against two archived Hermes sources."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time


PASS = "통과"
FAIL = "실패"
TIMEOUT = "멈춤"
UNOBSERVED = "관측 못함"
DELIVERY = "gate/tests/gateway_delivery.py"
KNOWN_BLOCKERS = {
    f"{DELIVERY}::project": ("F7", "AT-HHF-20 (다) 프로젝트 이어 보내기의 메타데이터를 후보판이 거부"),
}
PROMISE_FILES = {
    DELIVERY,
    "gate/tests/test_delivery_parity.py",
    "gate/tests/test_progress.py",
    "gate/tests/test_gateway_progress.py",
    "gate/tests/test_result_done.py",
    "gate/tests/test_hermes_modules.py",
    "tests/acceptance/test_install.py",
}
PROMISE_NODES = {
    "gate/tests/test_boundaries.py::test_yaml_env_precedence",
    "gate/tests/test_boundaries.py::test_unreadable_auth_store_fails_closed",
    "gate/tests/test_boundaries.py::test_yaml_allowed_users_returned",
    f"{DELIVERY}::owner_allowed",
    f"{DELIVERY}::invalid_pass_rejected",
    f"{DELIVERY}::owner_excluded",
    f"{DELIVERY}::forwarder_missing",
    f"{DELIVERY}::forwarder_allowlist_missing",
    f"{DELIVERY}::room",
    f"{DELIVERY}::start",
    f"{DELIVERY}::default",
    f"{DELIVERY}::busy_stop",
}


EVENTS_PATH = os.environ.get("HEJO_COMPARE_EVENTS")


def emit(kind, *values):
    with open(EVENTS_PATH, "a", encoding="utf-8") as journal:
        journal.write(json.dumps([kind, *values]) + "\n")


def pytest_collection_finish(session):
    emit("collected", [item.nodeid for item in session.items])


def pytest_runtest_logreport(report):
    emit("test", report.nodeid, report.when, report.outcome)


def classify(base, candidate):
    if TIMEOUT in (base, candidate):
        return "멈춤 있음"
    if UNOBSERVED in (base, candidate):
        return "관측 못함 있음"
    return {
        (PASS, PASS): "둘 다 통과",
        (FAIL, FAIL): "둘 다 실패",
        (PASS, FAIL): "후보판만 실패",
        (FAIL, PASS): "기준판만 실패",
    }[base, candidate]


def source_digest(source):
    digest = hashlib.sha256()
    for path in sorted(source.rglob("*")):
        digest.update(os.fsencode(path.relative_to(source)) + b"\0")
        if path.is_symlink():
            digest.update(b"L" + os.fsencode(os.readlink(path)))
        elif path.is_file():
            with path.open("rb") as handle:
                digest.update(b"F" + hashlib.file_digest(handle, "sha256").digest())
        else:
            digest.update(b"D")
        digest.update(b"\0")
    return digest.hexdigest()


def run_process(command, root, env, log, timeout):
    with log.open("w", encoding="utf-8") as output:
        child = subprocess.Popen(command, cwd=root, env=env, stdout=output,
                                 stderr=subprocess.STDOUT, start_new_session=True)
        try:
            return child.wait(timeout)
        except subprocess.TimeoutExpired:
            return None
        finally:
            # The probe can start its own Python child. Reap the process group
            # even if the group leader is the first process to exit.
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()


def collected_results(events, code):
    collected = set()
    reports = {}
    for kind, *values in events:
        if kind == "collected":
            collected.update(values[0])
        else:
            node, phase, outcome = values
            reports.setdefault(node, {})[phase] = outcome
    results = {}
    for node in collected:
        phases = reports.get(node, {})
        if code is None:
            results[node] = TIMEOUT
        elif code in (0, 1) and "failed" in phases.values():
            results[node] = FAIL
        elif code in (0, 1) and all(phases.get(phase) == "passed" for phase in ("setup", "call", "teardown")):
            results[node] = PASS
        else:
            results[node] = UNOBSERVED
    return results


def delivery_results(log, code):
    data = {}
    observations = {}
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        heading, _, payload = line.partition(" ")
        if heading == "ACCEPTANCE_RESULT":
            data = json.loads(payload)
        elif heading in {"AUTHORIZATION_RESULT", "INGRESS_PATHS_RESULT", "BUSY_STOP_RESULT"}:
            observations.update(json.loads(payload))
    status = TIMEOUT if code is None else PASS if code == 0 and data.get("delivered") == 4 else FAIL
    nodes = {DELIVERY: status}
    for case, evidence in observations.items():
        nodes[f"{DELIVERY}::{case}"] = FAIL if evidence.get("refused") else PASS
    return nodes, data


def run_suite(root, label, source, python, files, output, timeout, protected, test_dependencies):
    runs = {}
    for index, file in enumerate(files):
        log = output / f"{label}-{index:03d}.log"
        with tempfile.TemporaryDirectory(prefix="hf.", dir="/tmp") as temporary:
            scratch = Path(temporary)
            home, airport = scratch / "home", scratch / "airport"
            home.mkdir()
            airport.mkdir()
            writes = scratch / "writes.jsonl"
            activation = scratch / "guard-active"
            (scratch / "sitecustomize.py").write_text(
                "from hermes_compare_audit import install\n"
                f"install({tuple(map(str, protected))!r}, {str(writes)!r}, {str(activation)!r})\n",
                encoding="utf-8",
            )
            events = scratch / "events.jsonl"
            env = {
                "PATH": os.defpath,
                "HOME": str(home),
                "HERMES_HOME": str(airport),
                "TMPDIR": str(scratch),
                "XDG_STATE_HOME": str(scratch / "state"),
                "XDG_CONFIG_HOME": str(scratch / "config"),
                "XDG_CACHE_HOME": str(scratch / "cache"),
                "HERMES_GATEWAY_LOCK_DIR": str(scratch / "locks"),
                "HEJO_GATE_TEST_TMPDIR": str(scratch),
                "PYTHONPATH": os.pathsep.join(map(str, (scratch, source, root, root / "scripts", *test_dependencies))),
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONNOUSERSITE": "1",
                "HERMES_DISABLE_LAZY_INSTALLS": "1",
                "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                "HEJO_COMPARE_EVENTS": str(events),
                "NO_COLOR": "1",
            }
            command = [str(python), "-m"]
            if file == DELIVERY:
                command += ["gate.tests.gateway_delivery"]
            else:
                command += [
                    "pytest", file, "-q", "--color=no", "-p", "no:cacheprovider",
                    "--basetemp", str(scratch / "p"),
                    "-p", "pytest_asyncio.plugin", "-p", "hermes_compare",
                    "-o", "asyncio_default_fixture_loop_scope=function",
                ]
            started = time.monotonic()
            code = run_process(command, root, env, log, timeout)
            elapsed = round(time.monotonic() - started, 3)
            records = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
            attempts = [json.loads(line) for line in writes.read_text().splitlines()] if writes.exists() else []
            guarded = activation.exists()
            if file == DELIVERY:
                nodes, delivery = delivery_results(log, code)
            else:
                nodes, delivery = collected_results(records, code), None
            runs[file] = {
                "exit_code": code, "log": log.name, "seconds": elapsed,
                "home": str(home), "hermes_home": str(airport), "guard_active": guarded,
                "write_attempts": attempts, "nodes": nodes, "delivery": delivery,
            }
        runs[file]["temporary_removed"] = not scratch.exists()
    return runs


def comparison(files, baseline, candidate):
    rows = []
    for file in files:
        base_run, candidate_run = baseline[file], candidate[file]
        expected = {node for node in PROMISE_NODES | KNOWN_BLOCKERS.keys() if node.startswith(file + "::")}
        if file in PROMISE_FILES:
            expected.update(base_run["nodes"])
            if not expected and not candidate_run["nodes"]:
                expected.add(file)
        discovered = base_run["nodes"].keys() | candidate_run["nodes"].keys()
        for node in sorted(expected | discovered or {file}):
            outcomes = [
                run["nodes"].get(node, TIMEOUT if run["exit_code"] is None else UNOBSERVED)
                for run in (base_run, candidate_run)
            ]
            base, new = outcomes
            promise = node in expected or file in PROMISE_FILES
            blocker = KNOWN_BLOCKERS.get(node)
            rows.append({
                "test": node, "baseline": base, "candidate": new,
                "classification": f"알려진 막힘({blocker[0]})" if blocker and new != PASS else classify(base, new),
                "baseline_original_failure": base == FAIL,
                "promise": promise, "candidate_promise_proven": promise and new == PASS,
            })
    return rows


def decisions(rows):
    known, unproven, warnings = [], [], []
    for row in rows:
        test = row["test"]
        blocker = KNOWN_BLOCKERS.get(test)
        if blocker:
            followup, reason = blocker
            if row["candidate"] == PASS:
                warnings.append(f"막힘 해소됨: 목록에서 지울 것 ({followup}, {test})")
            else:
                known.append({"test": test, "followup": followup, "reason": reason})
        elif row["promise"] and not row["candidate_promise_proven"]:
            unproven.append(test)
        elif not row["promise"] and row["classification"] in {
            "후보판만 실패", "둘 다 실패", "관측 못함 있음", "멈춤 있음"
        }:
            warnings.append(test)
    return unproven, warnings, known


def exit_code(unproven, isolation_failures, known=()):
    return int(bool(unproven or isolation_failures or known))


def write_report(output, report):
    (output / "compare.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    heading = [
        "# Hermes 두 판 비교", "",
        f"- hejo `{report['hejo_commit']}`",
        f"- 기준판 `{report['baseline_commit']}` ({report['baseline_python']})",
        f"- 후보판 `{report['candidate_commit']}` ({report['candidate_python']})",
        f"- 판정 {report['verdict']}", "",
    ]
    notes = [f"- 보류 `{node}`" for node in report["unproven_promises"]]
    notes += [f"- 알려진 막힘({item['followup']}) `{item['test']}` — {item['reason']}"
              for item in report["known_blockers"]]
    notes += [f"- 경고 `{node}`" for node in report["warnings"]]
    notes += [f"- 격리 검사 실패 `{reason}`" for reason in report["isolation_failures"]]
    table = [
        "", "| 시험 | 기준판 | 후보판 | 분류 | 기준판 원래 실패 | 후보판 약속 입증 |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["tests"]:
        node = row["test"].replace("|", r"\|")
        table.append(
            f"| `{node}` | {row['baseline']} | {row['candidate']} | {row['classification']} "
            f"| {'예' if row['baseline_original_failure'] else '아니요'} "
            f"| {'예' if row['candidate_promise_proven'] else '아니요' if row['promise'] else '해당 없음'} |"
        )
    (output / "compare.md").write_text("\n".join(heading + notes + table) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for edition in ("baseline", "candidate"):
        parser.add_argument(f"--{edition}-source", type=Path, required=True)
        parser.add_argument(f"--{edition}-python", type=Path, required=True)
        parser.add_argument(f"--{edition}-commit", required=True)
    parser.add_argument("--operating-home", type=Path, default=Path.home().joinpath(".hermes"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", default=600, type=float)
    parser.add_argument("--test-dependencies", type=Path, action="append", default=[])
    parser.add_argument("--extra-test", type=Path, action="append", default=[])
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    sources = [args.baseline_source.resolve(), args.candidate_source.resolve()]
    # Do not resolve the venv interpreter symlink: Python uses its entry path
    # to locate pyvenv.cfg.
    pythons = [args.baseline_python.absolute(), args.candidate_python.absolute()]
    protected = (args.operating_home.resolve(), *sources)
    if any(output.is_relative_to(path) for path in protected):
        parser.error("output must be outside operating home and source folders")
    if any(not source.is_dir() for source in sources):
        parser.error("both Hermes source folders must exist")
    output.mkdir(parents=True, exist_ok=True)
    files = sorted({
        str(path.relative_to(root))
        for folder in ("gate/tests", "tests/acceptance")
        for path in (root / folder).glob("test_*.py")
    } | PROMISE_FILES | {str(path.absolute()) for path in args.extra_test})
    test_dependencies = [path.resolve(strict=True) for path in args.test_dependencies]
    before = [source_digest(source) for source in sources]
    baseline, candidate = [
        run_suite(root, label, source, python, files, output, args.timeout, protected, test_dependencies)
        for label, source, python in zip(("baseline", "candidate"), sources, pythons)
    ]
    after = [source_digest(source) for source in sources]
    rows = comparison(files, baseline, candidate)
    unproven, warnings, known = decisions(rows)
    isolation_failures = [
        f"{label}: {file}"
        for label, runs in (("baseline", baseline), ("candidate", candidate))
        for file, run in runs.items()
        if run["write_attempts"] or not run["guard_active"] or not run["temporary_removed"]
    ]
    if before != after:
        isolation_failures.append("Hermes 소스 변경")
    python_versions = [
        subprocess.check_output([python, "-I", "-S", "--version"], text=True).strip()
        for python in pythons
    ]
    report = {
        "hejo_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
        "baseline_commit": args.baseline_commit, "candidate_commit": args.candidate_commit,
        "baseline_python": python_versions[0], "candidate_python": python_versions[1],
        "environment": "allowlist; fresh HOME, HERMES_HOME and XDG dirs per child",
        "baseline_runs": baseline, "candidate_runs": candidate,
        "source_digests_before": before, "source_digests_after": after,
        "tests": rows, "unproven_promises": unproven, "warnings": warnings,
        "isolation_failures": isolation_failures, "known_blockers": known,
        "verdict": ("보류: 약속 미입증" if unproven else
                    "보류: 격리 검사 실패" if isolation_failures else
                    "보류: 알려진 막힘" if known else "통과"),
    }
    write_report(output, report)
    return exit_code(unproven, isolation_failures, known)


def interrupted(signum, frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupted)
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
