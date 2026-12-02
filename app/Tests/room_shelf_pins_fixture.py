"""AC-W4-d: real AppKit pin buttons against the real gate, with an isolated catalog child that speaks the 05A channel.

The app pins, is refused once, and unpins. The gate side checks every effect in the journal itself:
one `room` row per change, each carrying the whole pin list, and no row for a refused pin.
"""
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
    from gate.room_pins import ROOM_SHELF_PINS_META
    from gate.tests.room_catalog_fixture import fixture_catalog, install_room_catalog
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

    def pin_rows():
        return [row.get("_meta", {}).get(ROOM_SHELF_PINS_META) for row in gate.journal.records
                if row["type"] == "room" and ROOM_SHELF_PINS_META in row.get("_meta", {})]

    try:
        room, first = str(uuid4()), str(uuid4())
        await gate._record(gate.room_save_record({"title": "선반 시험 방", "members": ["alpha", "beta"], "lead": "alpha"}, room))
        assert (await gate.send("room:" + room, "첫 조회 스레드", metadata={"hermes_profile": "alpha", "thread_id": first})).success
        stages = [("initial", "success"), ("pinned-once", "success"), ("failing", "error"), ("recover", "success"),
                  ("unpinned", "success"), ("done", "success")]
        app = await asyncio.create_subprocess_exec(
            str(binary), "--room-shelf-pins", str(fixture), f"127.0.0.1:{gate.server.port}", gate.auth.pair_code(),
        )
        head_before_failure = None
        for name, scenario in stages:
            async with asyncio.timeout(20):
                while not (fixture / ("use-" + name)).exists():
                    assert app.returncode is None, f"AppKit exited ({app.returncode}) before {name}"
                    await asyncio.sleep(.01)
            if name == "pinned-once":
                assert gate.journal.room_shelf_pins == {room: (("tool", "sample-tool"),)}
                assert pin_rows() == [[{"kind": "tool", "id": "sample-tool"}]]
            if name == "failing":
                head_before_failure = gate.journal.head
            if name == "recover":
                # the refused pin wrote nothing
                assert gate.journal.head == head_before_failure
                assert gate.journal.room_shelf_pins == {room: (("tool", "sample-tool"),)}
            if name == "unpinned":
                assert gate.journal.room_shelf_pins == {} and pin_rows() == [[{"kind": "tool", "id": "sample-tool"}], []]
            executable = install_room_catalog(fixture / ("bin-" + name), scenario, fixture / (name + ".json"))
            gate.room_catalog = fixture_catalog(executable, env={"HERMES_HOME": os.environ["HERMES_HOME"]}, timeout=4)
            (fixture / ("ready-" + name)).touch()
        assert await asyncio.wait_for(app.wait(), 20) == 0
        assert gate.journal.room_shelf_pins == {} and len(pin_rows()) == 2
        print("ROOM_SHELF_PINS_LOOPBACK_PASS put=1 refused=1 delete=1 journal_rows=2")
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
