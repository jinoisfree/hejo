"""Actual AppKit, gate and isolated Hermes profiles with a provisioner/model double."""
import asyncio
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


async def exercise(binary, directory, supported, deletion=False):
    from hermes_cli.profiles import create_profile
    from hermes_cli.plugins import PluginContext, PluginManager
    from hermes_cli.plugins_manifest import PluginManifest
    from gateway.config import GatewayConfig, PlatformConfig
    from gateway.authz_mixin import GatewayAuthorizationMixin
    from gate import register
    from gate.adapter import HejoAdapter
    from gate.tests.agent_management_fixture import Provisioner, install_roster_double
    from gate.tests.support import use_fixture_ingress
    from gate.tests.test_pictures import png

    home = directory / "airport"
    home.mkdir()
    os.environ["HERMES_HOME"] = str(home)
    os.environ["HEJO_ALLOWED_USERS"] = "owner"
    for name in ("alpha", "beta"):
        create_profile(name, no_alias=True, no_skills=True)
    register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
    gate = HejoAdapter(PlatformConfig(enabled=True, extra={"port": 0, "listen": ["127.0.0.1"],
                                                         "room_membership_writes": True,
                                                         "agent_deletion_writes": deletion}))
    provisions = Provisioner(home) if supported else None
    seen = []
    class Runner(GatewayAuthorizationMixin):
        def __init__(self):
            self.config = GatewayConfig(multiplex_profiles=True)
            self.adapters = {gate.platform: gate}
        async def handle(self, event):
            assert self._is_user_authorized(event.source)
            profile = event.source.profile
            brain = provisions.read()["agents"][profile]["brain"]
            effort = brain["effort"] if brain else "default"
            seen.append((profile, effort))
            result = await gate.send(event.source.chat_id, "fixture " + effort,
                                     metadata={"hermes_profile": profile, "thread_id": event.source.thread_id})
            assert result.success

    handle = Runner().handle
    gate.set_message_handler(handle)
    use_fixture_ingress(gate)
    new_forwarders = []
    with pytest.MonkeyPatch.context() as patch:
        if provisions:
            install_roster_double(patch, provisions.roster)
            if not deletion:
                provisions.interrupt_next = True
                provisions.unsupported_retry = True
                provisions.unsupported_name = "Fixture Unsupported"
        assert await gate.connect()
        try:
            assert gate.server.agent_management.service is None
            gate.server.agent_management.service = provisions
            if provisions and not deletion:
                perform = gate.server.agent_management.perform

                async def provision_and_connect(device, frame):
                    result = await perform(device, frame)
                    if frame["action"] == "create":
                        # A create may commit even when the provisioner loses its reply.
                        for profile in provisions.roster():
                            if gate._recipient_adapter(profile) is not None:
                                continue
                            forwarder = HejoAdapter(PlatformConfig(enabled=True, extra={"role": "forwarder"}))
                            forwarder.set_owner_profile(profile)
                            forwarder.set_message_handler(handle)
                            assert await forwarder.connect()
                            new_forwarders.append(forwarder)
                    return result

                patch.setattr(gate.server.agent_management, "perform", provision_and_connect)
            photo_results = []
            picture = gate.server._picture

            async def observe_picture(request):
                try:
                    response = await picture(request)
                except Exception as exc:
                    photo_results.append((request.method, getattr(exc, "status", None)))
                    raise
                photo_results.append((request.method, response.status))
                return response

            patch.setattr(gate.server, "_picture", observe_picture)
            bad, image = directory / "bad.png", directory / "fixture.png"
            bad.write_text("invalid image")
            image.write_bytes(png())
            if deletion:
                _, peer_token = gate.auth.pair(gate.auth.pair_code(), "fixture second")
                args = ["--agent-deletion", str(directory / "app"), f"127.0.0.1:{gate.server.port}",
                        gate.auth.pair_code(), peer_token]
            else:
                args = ["--agent-management", str(directory / "app"), f"127.0.0.1:{gate.server.port}",
                        gate.auth.pair_code(), str(bad), str(image), *(["--unsupported"] if not supported else [])]
            process = await asyncio.create_subprocess_exec(binary, *args)
            try:
                code = await asyncio.wait_for(process.wait(), 90)
                assert code == 0, (seen, photo_results, [row["type"] for row in gate.journal.records],
                                   [(row["action"], row["outcome"]) for row in gate.server.agent_management.audit.rows()])
            finally:
                if process.returncode is None:
                    process.kill()
                    await process.wait()
            if deletion:
                assert (home / "profiles/alpha/gateway.parked").is_file()
                assert not (home / "profiles/beta").exists()
                assert gate.server.agent_deletion.generation == 1
                print("AGENT_DELETION_GATE_APP_PASS")
            elif provisions:
                state = provisions.read()
                created = [profile for profile in state["agents"] if profile not in {"alpha", "beta"}]
                assert len(created) == 1
                profile, = created
                assert seen == [(profile, "high"), (profile, "high"), (profile, "default"),
                                ("alpha", "high"), ("alpha", "default")]
                assert state["agents"][profile]["name"] == "Fixture Renamed"
                assert (home / "profiles" / profile / "assets/avatar.png").is_file()
                print("AGENT_MANAGEMENT_GATE_APP_PASS")
            else:
                assert gate.journal.head == 0 and not gate.server.agent_management.audit.path.exists()
        finally:
            for forwarder in reversed(new_forwarders):
                await forwarder.disconnect()
            await gate.cancel_background_tasks()
            await gate.disconnect()
            from gateway.status import flush_runtime_status_async
            assert await flush_runtime_status_async()


async def main():
    binary = Path(sys.argv[1]).resolve()
    for supported in (True, False):
        with TemporaryDirectory(prefix="hejo-ag.", dir="/tmp") as directory:
            await exercise(binary, Path(directory).resolve(), supported)
    with TemporaryDirectory(prefix="hejo-ag.", dir="/tmp") as directory:
        await exercise(binary, Path(directory).resolve(), True, deletion=True)

if __name__ == "__main__":
    asyncio.run(main())
