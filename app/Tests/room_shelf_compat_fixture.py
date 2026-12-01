"""Check the new AppKit shelf against the previous gate's room-wide catalog."""
import asyncio
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from aiohttp import ClientSession


async def main(binary, previous_source):
    assert previous_source != Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(previous_source))
    with TemporaryDirectory(prefix="hejo-shelf-compat.", dir="/tmp") as directory:
        airport = Path(directory)
        os.environ["HERMES_HOME"] = str(airport / "server")
        os.environ["HEJO_ALLOWED_USERS"] = "owner"
        from hermes_cli.profiles import create_profile
        for employee in ("alpha", "beta"):
            create_profile(employee, no_alias=True, no_skills=True)
        import gate as plugin
        from gate.adapter import HejoAdapter
        from gateway.config import PlatformConfig
        from hermes_cli.plugins import PluginContext, PluginManager
        from hermes_cli.plugins_manifest import PluginManifest

        assert Path(plugin.__file__).resolve().is_relative_to(previous_source)
        plugin.register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
        calls = []
        item = {"kind": "tool", "id": "room-only-tool", "title": "방 단위 시험 도구"}

        async def catalog(room, employee):
            calls.append((room, employee))
            return [item]

        gate = HejoAdapter(PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0}), room_catalog=catalog)
        assert await gate.connect()
        try:
            room, thread = str(uuid4()), str(uuid4())
            frame = gate.room_save_record({"title": "혼합판 시험 방", "members": ["alpha", "beta"], "lead": "alpha"}, room)
            await gate._record(frame)
            seeded = await gate.send("room:" + room, "스레드 시험", metadata={"hermes_profile": "alpha", "thread_id": thread})
            assert seeded.success
            head = gate.journal.head
            address = f"127.0.0.1:{gate.server.port}"
            _, token = gate.auth.pair(gate.auth.pair_code(), "isolated http control")
            async with ClientSession(headers={"Authorization": "Bearer " + token}, trust_env=False) as session:
                async with session.get(f"http://{address}/v1/rooms/{room}/shelf/alpha", params={"thread": thread}) as response:
                    assert response.status == 200 and await response.json() == {"items": [item]}
                async with session.get(f"http://{address}/v1/rooms/{room}/threads/{thread}/shelf/alpha") as response:
                    assert response.status == 404
            print("ROOM_SHELF_LEGACY_CONTROL_PASS room_route=200 thread_route=404", flush=True)
            process = await asyncio.create_subprocess_exec(
                str(binary), "--room-shelf-legacy", str(airport / "app"), address, gate.auth.pair_code(),
            )
            try:
                assert await asyncio.wait_for(process.wait(), 30) == 0
            finally:
                if process.returncode is None:
                    process.kill()
                    await process.wait()
            assert calls == [(room, "alpha")] and gate.journal.head == head
            print("ROOM_SHELF_LEGACY_NO_FALLBACK_PASS app_provider_calls=0", flush=True)
        finally:
            await gate.disconnect()
            from gateway.status import flush_runtime_status_async
            assert await flush_runtime_status_async()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()))
