"""Run one AppKit client across two real gates in temporary airports."""

import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch


async def gate_process(source, airport):
    sys.path.insert(0, str(source))
    os.environ["HERMES_HOME"] = str(airport)
    os.environ["HEJO_ALLOWED_USERS"] = "owner"
    from hermes_cli.profiles import create_profile
    for profile in ("alpha", "beta", "gamma"):
        create_profile(profile, no_alias=True, no_skills=True)
    import gate as plugin
    from gate.adapter import HejoAdapter
    from gate.server import Connection
    from gateway.config import PlatformConfig
    from hermes_cli.plugins import PluginContext, PluginManager
    from hermes_cli.plugins_manifest import PluginManifest

    assert Path(plugin.__file__).resolve().is_relative_to(source)
    plugin.register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
    gate = HejoAdapter(PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0}))
    room_command = gate.room_command
    enqueue = Connection.enqueue
    with (airport / "fixture-room-saves.jsonl").open("w", encoding="utf-8", buffering=1) as calls:
        assert await gate.connect()
        second_id, second_token = gate.auth.pair(gate.auth.pair_code(), "isolated second device")
        held = []
        released = False

        async def record(frame, connection):
            device = "second" if connection.device_id == second_id else "first"
            calls.write(json.dumps({"device": device, "frame": frame}, ensure_ascii=False) + "\n")
            await room_command(frame, connection)

        def delay_first(connection, frame):
            starts_delay = frame.get("type") == "room" and frame["room"].get("description") == "두 번째 기기의 새 역할"
            if not released and connection.device_id != second_id and "seq" in frame and (held or starts_delay):
                if not held:
                    (airport / "fixture-notices-held").touch()
                held.append((connection, frame))
                queued = asyncio.get_running_loop().create_future()
                queued.set_result(True)
                return queued
            return enqueue(connection, frame)

        async def release_notices():
            nonlocal released
            while not (airport / "fixture-release-notices").exists():
                await asyncio.sleep(0.01)
            released = True
            await asyncio.gather(*(enqueue(connection, frame) for connection, frame in held))

        gate.room_command = record
        with patch.object(Connection, "enqueue", delay_first):
            release = asyncio.create_task(release_notices())
            try:
                payload = [f"127.0.0.1:{gate.server.port}", gate.auth.pair_code(), second_token]
                print("READY " + json.dumps(payload), flush=True)
                await asyncio.to_thread(sys.stdin.readline)
            finally:
                release.cancel()
                await asyncio.gather(release, return_exceptions=True)
                await gate.disconnect()


@asynccontextmanager
async def running_gate(source, airport):
    airport.mkdir()
    process = await asyncio.create_subprocess_exec(
        sys.executable, str(Path(__file__).resolve()), "--gate", str(source), str(airport),
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
    )
    try:
        async with asyncio.timeout(15):
            while line := await process.stdout.readline():
                if line.startswith(b"READY "):
                    break
            else:
                raise AssertionError(f"gate exited before welcome: {await process.wait()}")
        yield json.loads(line.removeprefix(b"READY "))
    finally:
        if process.returncode is None:
            process.stdin.close()
            try:
                await asyncio.wait_for(process.wait(), timeout=5)
            except TimeoutError:
                process.kill()
                await process.wait()


def saves(airport):
    return [json.loads(line) for line in (airport / "fixture-room-saves.jsonl").read_text().splitlines()]


def room_history(airport):
    rows = [json.loads(line) for path in (airport / "shared/hejo/journal").glob("*.jsonl")
            for line in path.read_text().splitlines()]
    return [row["room"] for row in sorted(rows, key=lambda row: row["seq"]) if row["type"] == "room"]


async def main(binary, legacy_source):
    current_source = Path(__file__).resolve().parents[2]
    assert legacy_source != current_source and (legacy_source / "gate/server.py").is_file()
    with TemporaryDirectory(prefix="hejo-room-compat.", dir="/tmp") as directory:
        fixture = Path(directory)
        legacy_home = fixture / "legacy"
        current_home = fixture / "current"
        async with running_gate(legacy_source, legacy_home) as legacy, running_gate(current_source, current_home) as current:
            process = await asyncio.create_subprocess_exec(
                str(binary), "--room-description-versions", str(fixture), *legacy, *current,
            )
            try:
                assert await asyncio.wait_for(process.wait(), timeout=90) == 0
            finally:
                if process.returncode is None:
                    process.kill()
                    await process.wait()
        for home in (legacy_home, current_home):
            assert (home / "fixture-notices-held").exists()
            assert (home / "fixture-release-notices").exists()
        role = "두 번째 기기의 새 역할"
        expected = [
            ("first", "이름 시험 방", "첫 기기가 읽은 역할"),
            ("first", "참여자 시험 방", "첫 기기가 읽은 역할"),
            ("second", "이름 시험 방", role),
            ("second", "참여자 시험 방", role),
        ]

        def summary(airport):
            return [(row["device"], row["frame"]["title"], row["frame"].get("description")) for row in saves(airport)]

        # A gate that does not announce room_description_preserve gets the role the app holds, which on the first device
        # is the one it read before the second device's change: the ordinary edits are sent and that role is saved.
        held = "첫 기기가 읽은 역할"
        assert summary(legacy_home) == expected + [
            ("first", "이름 변경 성공", held),
            ("first", "참여자 시험 방", held),
        ]
        legacy_rooms = room_history(legacy_home)
        assert len(legacy_rooms) == 6
        renamed, added = legacy_rooms[-2:]
        assert renamed["title"] == "이름 변경 성공" and renamed["description"] == held
        assert added["members"] == ["alpha", "beta", "gamma"] and added["description"] == held
        assert summary(current_home) == expected + [
            ("first", "이름 변경 성공", None),
            ("first", "참여자 시험 방", None),
            ("first", "이름 변경 성공", ""),
        ]
        current_rooms = room_history(current_home)
        assert len(current_rooms) == 7
        renamed, added, cleared = current_rooms[-3:]
        assert renamed["title"] == "이름 변경 성공" and renamed["description"] == role
        assert added["members"] == ["alpha", "beta", "gamma"] and added["description"] == role
        assert cleared["id"] == renamed["id"] and cleared["description"] == ""
        print("ROOM_DESCRIPTION_DELAYED_GATE_FRAMES_PASS legacy_ordinary=2 current_ordinary=2")


if __name__ == "__main__":
    if sys.argv[1] == "--gate":
        asyncio.run(gate_process(Path(sys.argv[2]).resolve(), Path(sys.argv[3])))
    else:
        asyncio.run(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()))
