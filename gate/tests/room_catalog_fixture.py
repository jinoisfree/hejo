"""Executable test double for the planned read-only room catalog CLI.

The JSON field names are provisional fixture data until TASK-05K confirms
the team-kit contract. The fixture does not resolve permissions.
"""

import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import time

try:
    from gate.tests.room_catalog_authority import authenticate
except ModuleNotFoundError:   # run as a script by the installed double
    from room_catalog_authority import authenticate


def install_room_catalog(bin_dir: Path, scenario: str, request_log: Path) -> Path:
    """Create a fresh test bin directory, leaving it empty for the missing case."""
    if scenario not in {"success", "unsupported_version", "missing", "error", "timeout", "inherited_stdout"}:
        raise ValueError(f"unknown room catalog fixture scenario: {scenario}")

    bin_dir.mkdir()
    executable = bin_dir / "hermes-room-catalog"
    if scenario != "missing":
        args = [sys.executable, str(Path(__file__).resolve()), scenario, str(request_log.resolve())]
        executable.write_text("#!/bin/sh\nexec " + shlex.join(args) + "\n", encoding="utf-8")
        executable.chmod(0o700)
    return executable


def fixture_catalog(executable, *, env, timeout=5):
    """Only this adapter knows the provisional fixture envelope and field names."""
    from gate.room_catalog import RoomCatalogProcess, RoomCatalogUnsupported

    def encode(room, employee, thread):
        return json.dumps({"version": 1, "room": room, "profile": employee, "thread": thread}).encode()

    def decode(output):
        document = json.loads(output)
        if not isinstance(document, dict) or type(document.get("version")) is not int:
            raise ValueError("invalid fixture catalog document")
        if document["version"] != 1:
            raise RoomCatalogUnsupported
        if not isinstance(document.get("items"), list):
            raise ValueError("invalid fixture catalog items")
        return [{"kind": row["kind"], "id": row["id"], "title": row["name"]} for row in document["items"]]

    return RoomCatalogProcess(executable, encode_request=encode, decode_response=decode, env=env, timeout=timeout)


def process_exited(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


def _serve(scenario: str, request_log: str) -> int:
    raw = sys.stdin.buffer.read()
    request = json.loads(raw)
    Path(request_log).write_text(json.dumps(request) + "\n", encoding="utf-8")
    authenticate(raw)
    if scenario == "timeout":
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        Path(request_log).with_suffix(".pid").write_text(str(os.getpid()))
        signal.pause()
    if scenario == "inherited_stdout":
        marker = Path(request_log).with_suffix(".pid")
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--hold-stdout", str(marker)])
        return 0
    if scenario == "error":
        print("synthetic catalog error", file=sys.stderr)
        return 1

    # Keep populated items in the unsupported response so consumers must
    # reject the envelope before projecting any items.
    version = 2 if scenario == "unsupported_version" else 1
    json.dump(
        {
            "version": version,
            "items": [
                {"kind": "tool", "id": "sample-tool", "name": "시험 도구"},
                {"kind": "guidebook", "id": "sample-guide", "name": "시험 가이드북"},
            ],
        },
        sys.stdout,
    )
    print()
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "--hold-stdout":
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        Path(sys.argv[2]).write_text(str(os.getpid()))
        time.sleep(4)
        raise SystemExit(0)
    raise SystemExit(_serve(*sys.argv[1:]))
