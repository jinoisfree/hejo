"""AC-W4-a/e: the owner view of the room shelf is asked for over a per-call authority channel (05A contract 3).

Level 2: the real gate and HTTP, the production RoomCatalogProcess and capture, and a child that behaves like the
operations CLI at the channel (reads the request, echoes it, reads the one proof, refuses anything else).
Expected values are written out by hand.
"""
import json
import os
import uuid

import pytest

from gate.tests.test_room_catalog_v1 import (  # noqa: F401
    GUIDE, ITEMS, TOOL, catalog_calls, catalog_child, gate, shelf,
)

pytestmark = pytest.mark.asyncio


def proofs(airport):
    path = airport / "proofs"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def open_descriptors():
    return len(os.listdir("/dev/fd"))


async def test_each_call_carries_exactly_the_owner_proof_with_its_own_call_id(gate, shelf, airport, catalog_child):
    lookup, _, _, room, thread, _ = shelf
    catalog_child({"version": 1, "items": [TOOL, GUIDE]})
    assert (await lookup())[0] == 200                                           # warm up the keep-alive connection
    before = open_descriptors()
    for _ in range(3):
        status, body = await lookup()
        assert status == 200 and json.loads(body) == {"items": ITEMS}
    seen = proofs(airport)[1:]
    assert len(seen) == 3
    for proof in seen:
        assert set(proof) == {"version", "purpose", "call_id", "room", "profile", "thread"}
        assert proof["version"] == 1 and proof["purpose"] == "room_catalog_owner"
        assert (proof["room"], proof["profile"], proof["thread"]) == (room, "alpha", thread)
        assert str(uuid.UUID(proof["call_id"], version=4)) == proof["call_id"]
    assert len({proof["call_id"] for proof in seen}) == 3                      # one proof, one call
    assert open_descriptors() <= before                                         # both channel ends are closed


@pytest.mark.parametrize("fault", ["silent", "wrong-bytes", "turn-view"])
async def test_a_child_that_does_not_complete_the_owner_channel_gives_503_and_no_items(
    gate, shelf, airport, catalog_child, catalog_calls, fault,
):
    lookup, *_ = shelf
    catalog_child({"version": 1, "items": [TOOL, GUIDE]})
    assert (await lookup())[0] == 200                                           # warm up the keep-alive connection
    catalog_calls.clear()
    catalog_child({"version": 1, "items": [TOOL, GUIDE]}, mode="authority:" + fault)
    before = open_descriptors()
    status, body = await lookup()
    assert (status, body) == (503, "503: Service Unavailable")
    assert TOOL["id"] not in body and TOOL["name"] not in body
    # "turn-view": the child demanded the turn purpose; the owner proof is refused and never retried as another view.
    assert len(catalog_calls) == 1
    assert open_descriptors() <= before


async def test_a_missing_or_unrunnable_cli_is_never_started_and_means_501(gate, shelf, airport, catalog_child, catalog_calls):
    lookup, *_ = shelf
    catalog_child({"version": 1, "items": [TOOL]})
    executable = airport / "bin" / "hermes-room-catalog"
    installed = executable.read_text()
    executable.chmod(0o600)                                                      # present but not executable
    assert await lookup() == (501, "501: Not Implemented")
    executable.unlink()
    assert await lookup() == (501, "501: Not Implemented")
    assert catalog_calls == []
    executable.write_text(installed)                                             # installed later: next call works
    executable.chmod(0o700)
    status, body = await lookup()
    assert status == 200 and len(catalog_calls) == 1
