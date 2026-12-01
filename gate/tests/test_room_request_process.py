"""Separate gate process and durable isolated service for crash recovery."""

import asyncio
from contextlib import closing
import json
import os
from pathlib import Path
import signal
import sqlite3
import sys
from types import SimpleNamespace

from aiohttp import ClientSession
import pytest

from gate.room_request_flow import Receipt, Status
from gate.tests.test_room_request_flow import (
    AutomaticService, EXECUTE, PLAN, PREPARE, RECIPIENT, click, connect_owner, offer, receive,
    start_gate, until,
)


class DurableService(AutomaticService):
    def __init__(self, path, pause_after_execution):
        super().__init__()
        self.path = path
        self.pause_after_execution = pause_after_execution
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS receipts (key TEXT PRIMARY KEY, effect TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS attempts (effect TEXT NOT NULL)")

    async def lookup(self, key):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT effect FROM receipts WHERE key = ?", (key,)).fetchone()
        if row is None:
            return None
        executor = RECIPIENT if row[0] == EXECUTE.value else None
        return Receipt(Status.DONE, executor, "영속 시험 영수증")

    async def dispatch(self, key, effect, operation, *, prepared_revision):
        assert operation.plan == PLAN
        assert self.gate.room_requests._latest(operation.request.id)["effect_key"] == key
        assert operation.executor == (RECIPIENT if effect is EXECUTE else None)
        assert prepared_revision == ("sample-ready" if effect is EXECUTE else None)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO attempts VALUES (?)", (effect.value,))
            db.execute("INSERT OR IGNORE INTO receipts VALUES (?, ?)", (key, effect.value))
        if effect is EXECUTE and self.pause_after_execution:
            # Parent waits for the committed receipt, then kills the gate
            # before the service can return its reply.
            await asyncio.Event().wait()
        return await self.lookup(key)


async def child_main(database, pause):
    from gate import register
    from hermes_cli.plugins import PluginContext, PluginManager
    from hermes_cli.plugins_manifest import PluginManifest

    register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
    gate = await start_gate(DurableService(database, pause), manual=False)
    print("HEJO_FIXTURE_READY " + json.dumps({"port": gate.server.port, "code": gate.auth.pair_code()}), flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await gate.disconnect()


async def child_start(database, pause):
    child = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "gate.tests.test_room_request_process", str(database), str(int(pause)),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        env={**os.environ, "HEJO_ALLOWED_USERS": "owner"},
    )
    try:
        async with asyncio.timeout(8):
            while True:
                line = await child.stdout.readline()
                if not line:
                    raise RuntimeError("isolated gate did not start")
                if line.startswith(b"HEJO_FIXTURE_READY "):
                    ready = json.loads(line.split(b" ", 1)[1])
                    return child, SimpleNamespace(
                        server=SimpleNamespace(port=ready["port"]),
                        auth=SimpleNamespace(pair_code=lambda: ready["code"]),
                    )
    except BaseException:
        if child.returncode is None:
            child.kill()
        await child.wait()
        raise


def count(path, table, effect):
    with closing(sqlite3.connect(path)) as db:
        query = {"attempts": "SELECT COUNT(*) FROM attempts WHERE effect = ?",
                 "receipts": "SELECT COUNT(*) FROM receipts WHERE effect = ?"}[table]
        return db.execute(query, (effect.value,)).fetchone()[0]


@pytest.mark.asyncio
async def test_sigkill_after_durable_execution_replays_one_report(airport):
    database = airport / "isolated-receipts.sqlite"
    child, endpoint = await child_start(database, True)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, endpoint)
            room, thread, _ = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert count(database, "attempts", PREPARE) == 0
            await click(owner, first)
            second = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert count(database, "receipts", PREPARE) == 1 and count(database, "attempts", EXECUTE) == 0
            await click(owner, second)
            await until(lambda: count(database, "receipts", EXECUTE) == 1)
            child.kill()
            assert await child.wait() == -signal.SIGKILL
            rows = [
                json.loads(line) for file in (airport / "shared/hejo/journal").glob("*.jsonl")
                for line in file.read_text().splitlines()
            ]
            assert not any(row.get("text", "").startswith("위임한 단계가 완료") for row in rows)

            child, endpoint = await child_start(database, False)
            owner, _ = await connect_owner(session, endpoint, token=welcome["token"])
            await owner.send_json({"v": 1, "type": "sync", "id": "sample-replay", "since": 0})
            reports = []
            while True:
                frame = await receive(owner, lambda _: True)
                if frame["type"] == "sync_done":
                    break
                if frame.get("text", "").startswith("위임한 단계가 완료"):
                    reports.append(frame)
            assert [(report["room"], report["thread"]) for report in reports] == [(room, thread)]
            assert count(database, "receipts", EXECUTE) == count(database, "attempts", EXECUTE) == 1
            print("SIGKILL_REPLAY_PASS execute=1 report=1")
        finally:
            if child.returncode is None:
                child.kill()
            await child.wait()


if __name__ == "__main__":
    asyncio.run(child_main(sys.argv[1], sys.argv[2] == "1"))
