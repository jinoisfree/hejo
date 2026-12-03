"""Exercise app startup against a fake hub and the real loopback gate read planner."""

import asyncio
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import sys
import uuid

import pytest

from gate.tests.support import airport, gate, registered


BINARY = Path("app/.build/app-tests").resolve()


async def run_app(tmp_path, scenario, *args):
    app = await asyncio.create_subprocess_exec(
        str(BINARY), "--member-settings-retry", scenario, str(tmp_path / "app-home"), *args,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(app.communicate(), timeout=5)
    finally:
        if app.returncode is None:
            app.kill()
            await app.wait()
    assert app.returncode == 0, (stdout + stderr).decode()
    print(stdout.decode(), end="")


@pytest.mark.asyncio
@pytest.mark.parametrize(("criterion", "scenario"), [
    ("AT-SR-01", "backoff"),
    ("AT-SR-02", "late-credential"),
    ("AT-SR-04", "failure"),
    ("AT-SR-05", "rejected"),
    ("AT-SR-06", "logout-sleep"),
    ("AT-SR-06", "logout-request"),
    ("AT-SR-06", "login-sleep"),
    ("AT-SR-06", "login-request"),
    ("AT-SR-06", "terminate-sleep"),
    ("AT-SR-06", "terminate-request"),
    ("AT-SR-07", "healthy"),
])
async def test_startup_retry(airport, tmp_path, criterion, scenario):
    await run_app(tmp_path, scenario)
    print(f"{criterion} {scenario} PASS")


@pytest.mark.asyncio
async def test_mixed_room(gate, tmp_path, monkeypatch):
    normal, alert, question = (str(uuid.uuid4()) for _ in range(3))
    stamp = datetime.now(timezone.utc).isoformat()

    async def append(thread, role, reply_state=None):
        return await gate.journal.append({
            "type": "message", "v": 1, "msg_id": str(uuid.uuid4()), "employee": "alpha",
            "thread": thread, "role": role, "text": "fixture message", "files": [], "buttons": [],
            "reply_state": reply_state, "ts": stamp,
        })

    await append(normal, "owner")
    await append(normal, "employee")
    await append(normal, "employee")
    notice = await append(alert, "employee")
    asked = await append(question, "employee", "asked")
    plans = []
    query = gate.server.history_query

    async def observe_read_plan(session, context, document, rooms):
        plan = await query(session, context, document, rooms)
        if document["kind"] == "read_plan" and document["action"] == "enter":
            plans.append((document["scope"], plan))
        return plan

    monkeypatch.setattr(gate.server, "history_query", observe_read_plan)
    await run_app(tmp_path, "mixed-room", f"127.0.0.1:{gate.server.port}", gate.auth.pair_code(),
                  normal, alert, question, str(min(notice["seq"], asked["seq"])))
    assert any(scope == "alpha" for scope, _ in plans)
    print("AT-SR-03 mixed-room PASS")


def test_app_delegate_wiring():
    source = Path("app/Sources/AppDelegate.swift").read_text()
    assert "0..<20 where client.bearer == nil" not in source
    assert re.search(r"client\.resume\(\);\s*startMemberSettingsSync\(\)", source)
    assert re.search(r"memberSettingsTask = Task .*?await Self\.syncMemberSettings\(", source, re.S)
    assert re.search(r"connection\.onSignedIn = .*?cancelMemberSettingsSync\(\).*?applyMemberSettings\(me\.settings\)", source, re.S)
    for signature in ("func signOut()", "func applicationWillTerminate(_ notification: Notification)"):
        assert re.search(re.escape(signature) + r"\s*\{\s*cancelMemberSettingsSync\(\)", source)
    assert re.search(r"func cancelMemberSettingsSync\(\)\s*\{\s*memberSettingsTask\?\.cancel\(\)", source)
    assert re.search(r"apply: \{ me in.*?currentAccount = me\.account.*?accountName\.stringValue = me\.account.*?applyMemberSettings\(me\.settings\)", source, re.S)


def check_scope(base):
    assert not subprocess.check_output([
        "git", "diff", base, "--", "gate/", "hub/", "schemas/", "app/Sources/LocalStore.swift",
    ]), "AT-SR-08 contract paths changed"
    print("AT-SR-08 public contracts and LocalStore unchanged")


if __name__ == "__main__":
    check_scope(sys.argv[1])
