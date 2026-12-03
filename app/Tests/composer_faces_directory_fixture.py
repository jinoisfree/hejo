"""Run one AppKit binary against the actual F4 directory-loaded gateway on loopback."""

import argparse
import asyncio
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from composer_faces_fixture import picture


def setup(root, mode):
    from gate.tests.gateway_delivery import setup_directory_plugin

    secondary = setup_directory_plugin(root, mode)
    app_home = root / "app"
    app_home.mkdir()
    for profile_home, name, red in ((root, "default", 55), (secondary, "beta", 175)):
        assets = profile_home / "assets"
        assets.mkdir(exist_ok=True)
        png = picture(red)
        (assets / "avatar.png").write_bytes(png)
        (app_home / (name + ".png")).write_bytes(png)
    return secondary


async def exercise(runner, secondary_home):
    from gateway.config import Platform

    platform = Platform("hejo")
    primary = runner.adapters[platform]
    secondary = runner._profile_adapters["beta"][platform]
    assert type(primary).__module__ != type(secondary).__module__
    assert primary._recipient_adapter("beta") is secondary and secondary.is_connected
    app_home = secondary_home.parent.parent / "app"

    deliveries = []

    def observe(adapter):
        handle = adapter._message_handler

        async def record(event):
            deliveries.append((event.source.profile, event.source.thread_id))
            return await handle(event)

        adapter.set_message_handler(record)

    observe(secondary)
    process = await asyncio.create_subprocess_exec(
        os.environ["FIXTURE_APP_BINARY"], "--composer-faces", str(app_home),
        f"127.0.0.1:{primary.server.port}", primary.auth.pair_code(), "--directory-loader",
    )

    async def observed(phase):
        async with asyncio.timeout(30):
            while not (app_home / (phase + ".observed")).is_file():
                if process.returncode is not None:
                    rows = [(row.get("role"), row.get("employee")) for row in primary.journal.records
                            if row["type"] == "message"]
                    raise AssertionError(f"app exited before {phase}: {process.returncode}; message roles: {rows}")
                await asyncio.sleep(0.025)

    def post(phase, replies):
        rows = [row for row in primary.journal.records if row["type"] == "message"]
        owner, = [row for row in rows if row["role"] == "owner" and row["text"] == "@beta Fixture " + phase]
        thread_rows = [row for row in rows if row["room"] == owner["room"] and row["thread"] == owner["thread"]]
        assert [row["role"] for row in thread_rows] == (["owner", "employee"] if replies else ["owner"])
        assert owner["employee"] == "beta" and owner["_meta"]["recipients"] == ["beta"]
        assert [entry for entry in deliveries if entry[1] == owner["thread"]] == (
            [("beta", owner["thread"])] if replies else [])
        if replies:
            assert thread_rows[1]["employee"] == "beta"
        return owner

    try:
        await observed("connected")
        post("connected", True)
        await secondary.disconnect()
        (app_home / "offline.ready").touch()
        await observed("offline")
        post("offline", False)
        await runner._handle_profile_adapter_fatal_error("beta", platform, secondary)
        async with asyncio.timeout(20):
            while (replacement := runner._profile_adapters.get("beta", {}).get(platform)) is None:
                await asyncio.sleep(0.025)
        assert replacement is not secondary and replacement.is_connected
        observe(replacement)
        (app_home / "restored.ready").touch()
        await observed("restored")
        assert await asyncio.wait_for(process.wait(), 10) == 0
        post("restored", True)
        post("offline", False)
        assert len(deliveries) == 2
        assert sum(row["type"] == "message" and row["role"] == "owner" for row in primary.journal.records) == 3
        print("DIRECTORY_APP PASS photos and click; two replies; three owner records; no offline replay")
        return {"directory_app": True}
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("server", type=Path)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        from gate.tests.gateway_delivery import child

        asyncio.run(child(Path(os.environ["HEJO_GATE_TEST_SANDBOX"]), "allowed",
                          scenario=exercise, fixture_setup=setup))
        return

    binary, server, script = args.binary.resolve(), args.server.resolve(), Path(__file__).resolve()
    with tempfile.TemporaryDirectory(prefix="ha.", dir="/tmp") as directory:
        sandbox = Path(directory).resolve()
        home, airport = sandbox / "home", sandbox / "airport"
        home.mkdir()
        airport.mkdir()
        # Match gateway_delivery's isolated child environment and prefer the server's modules.
        env = {"PATH": os.defpath, "HOME": str(home), "HERMES_HOME": str(airport),
               "TMPDIR": str(sandbox), "XDG_STATE_HOME": str(sandbox / "state"),
               "HERMES_GATEWAY_LOCK_DIR": str(sandbox / "locks"),
               "HEJO_GATE_TEST_SANDBOX": str(sandbox), "FIXTURE_APP_BINARY": str(binary),
               "HERMES_DISABLE_LAZY_INSTALLS": "1", "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONPATH": os.pathsep.join([str(server), *filter(None, sys.path)]), "NO_COLOR": "1"}
        command = [sys.executable, str(script), str(binary), str(server), "--child"]
        raise SystemExit(subprocess.run(command, cwd=sandbox, env=env, timeout=180).returncode)


if __name__ == "__main__":
    main()
