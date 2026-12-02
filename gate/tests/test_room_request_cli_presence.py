"""AC-W1-d: no room request CLI process is started for an owner message while the CLI is not installed.

Level 2: the real gate with the production service, the version 2 workshop double of test_room_request_v2.
A counter on the process launcher stands for "the CLI ran". The presence of the file is looked at on every
message, so the kit installed later works from the next message on, with no restart.
"""

import os

from aiohttp import ClientSession
import pytest

from gate import room_request_service
from gate.tests.test_room_request_flow import send_request
from gate.tests.test_room_request_service import workshop_gate  # noqa: F401
from gate.tests.test_room_request_v2 import Turns, install_cli, start, within  # noqa: F401


@pytest.fixture
def launches(monkeypatch):
    seen = []
    real = room_request_service.capture

    async def counted(argv, **kwargs):
        seen.append(argv)
        return await real(argv, **kwargs)

    monkeypatch.setattr(room_request_service, "capture", counted)
    return seen


async def owner_message(owner, room, thread, turns, flow):
    delivered = len(turns.events)
    await send_request(owner, room, thread)
    await within(2, lambda: len(turns.events) == delivered + 1)
    await within(2, lambda: not flow._discoveries and not flow._negotiations)


@pytest.mark.asyncio
async def test_a_missing_cli_is_never_started_and_one_installed_later_runs_from_the_next_message(
    airport, workshop_gate, install_cli, launches,
):
    flow = workshop_gate.room_requests
    executable = airport / "bin" / "hermes-room-request"
    assert not executable.exists()
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        for _ in range(3):
            await owner_message(owner, room, thread, turns, flow)
        assert launches == [] and flow._versions == {}
        # A file that is not executable counts as missing, too.
        executable.parent.mkdir(exist_ok=True)
        executable.write_text("#!/bin/sh\nexit 1\n")
        executable.chmod(0o600)
        await owner_message(owner, room, thread, turns, flow)
        assert launches == []
        executable.unlink()
        # The kit is installed: no restart, the very next message talks to it once (the version negotiation).
        install_cli(2, "compatible")
        assert os.access(executable, os.X_OK)
        await owner_message(owner, room, thread, turns, flow)
        assert len(launches) == 1
