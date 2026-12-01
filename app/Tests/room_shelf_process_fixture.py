"""Real AppKit and gate with an explicitly injected, isolated catalog process."""
import asyncio
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4


async def main(binary, fixture):
    os.environ["HERMES_HOME"] = str(fixture / "server")
    os.environ["HEJO_ALLOWED_USERS"] = "owner"
    from gate import register
    from gate.tests.room_catalog_fixture import fixture_catalog, install_room_catalog, process_exited
    from gate.tests.test_room_request_flow import start_gate
    from gateway.status import flush_runtime_status_async
    from hermes_cli.plugins import PluginContext, PluginManager
    from hermes_cli.plugins_manifest import PluginManifest
    from hermes_cli.profiles import create_profile

    for employee in ("alpha", "beta"):
        create_profile(employee, no_alias=True, no_skills=True)
    register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
    gate = await start_gate(None, manual=False)
    app = None
    try:
        room, first, second = (str(uuid4()) for _ in range(3))
        await gate._record(gate.room_save_record({"title": "선반 시험 방", "members": ["alpha", "beta"], "lead": "alpha"}, room))
        for thread, title in ((first, "첫 조회 스레드"), (second, "다음 조회 스레드")):
            assert (await gate.send("room:" + room, title, metadata={"hermes_profile": "alpha", "thread_id": thread})).success
        head = gate.journal.head
        stages = [("initial", "success")]
        for mode in ("unsupported_version", "missing", "error", "timeout"):
            stages.extend([(mode, mode), ("recover-" + mode, "success")])
        stages.extend([("cancel", "timeout"), ("second", "success")])
        app = await asyncio.create_subprocess_exec(
            str(binary), "--room-shelf-process", str(fixture), f"127.0.0.1:{gate.server.port}", gate.auth.pair_code(),
        )
        for name, scenario in stages:
            async with asyncio.timeout(10):
                while not (fixture / ("use-" + name)).exists():
                    assert app.returncode is None, f"AppKit exited before {name}"
                    await asyncio.sleep(.01)
            executable = install_room_catalog(fixture / ("bin-" + name), scenario, fixture / (name + ".json"))
            gate.room_catalog = fixture_catalog(executable, env={"HERMES_HOME": os.environ["HERMES_HOME"]},
                                               timeout=4 if name == "cancel" else 1)
            (fixture / ("ready-" + name)).touch()
        pid = int((fixture / "cancel.pid").read_text())
        async with asyncio.timeout(2):
            while not process_exited(pid):
                await asyncio.sleep(.01)
        (fixture / "cancel-reaped").touch()
        assert await asyncio.wait_for(app.wait(), 10) == 0

        for name, scenario in stages:
            invocation = fixture / (name + ".json")
            if scenario == "missing":
                assert not invocation.exists()
                continue
            expected = {"version": 1, "room": room, "profile": "alpha", "thread": second if name == "second" else first}
            assert json.loads(invocation.read_text()) == expected
        assert process_exited(int((fixture / "timeout.pid").read_text())) and gate.journal.head == head
        print("ROOM_SHELF_PROCESS_LOOPBACK_PASS previous_lists_cleared=4 children_reaped=2 seq_unchanged=1")
    finally:
        if app is not None and app.returncode is None:
            app.kill()
            await app.wait()
        await gate.disconnect()
        assert await flush_runtime_status_async()


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    with TemporaryDirectory(prefix="hejo-catalog.", dir="/tmp") as directory:
        asyncio.run(main(Path(sys.argv[1]).resolve(), Path(directory)))
