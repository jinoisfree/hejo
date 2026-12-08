import uuid

import pytest

from gate.tests.support import wait_for_turns


@pytest.mark.asyncio
async def test_project_direct_rechecks_policy_and_replays_only_the_original(gate, client, runner, airport, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    policy = airport / "owner" / "policy.yaml"
    policy.parent.mkdir(exist_ok=True)
    policy.write_text("routing:\n  project_direct_profiles: [beta, default, missing]\n")
    features = ["rooms", "project_direct_dm"]
    ws, welcome = await client.pair(features=features)
    legacy, legacy_welcome = await client.pair(features=["rooms"])
    assert welcome["project_direct_profiles"] == ["beta"]
    assert "project_direct_profiles" not in legacy_welcome

    before = gate.journal.head
    request_id = str(uuid.uuid4())
    frame = dict(v=1, type="send", id=request_id, client_msg_id=request_id, employee="beta",
                 thread=str(uuid.uuid4()), text="direct fixture", files=[], project_direct_dm=True)

    async def denied(socket, request, code="project_direct_unavailable"):
        await socket.send_json(request)
        error = (await client.until(socket, "error"))[-1]
        assert (error["ref"], error["code"]) == (request["id"], code)

    await denied(legacy, frame, "invalid_frame")
    await denied(ws, dict(frame, employee="alpha"))
    assert gate.journal.head == before and not runner.events

    await ws.send_json(frame)
    saved = (await client.until(ws, "message"))[-1]
    assert all(saved[key] == frame[key] for key in ("employee", "thread", "text", "client_msg_id"))
    assert "room" not in saved and "project_direct_dm" not in saved
    await wait_for_turns(runner, 1)
    assert runner.events[0].source.profile == "beta"
    await ws.close()

    policy.write_text("routing:\n  project_direct_profiles: [beta, 42]\n")
    roster_id = str(uuid.uuid4())
    await legacy.send_json(dict(v=1, type="roster", id=roster_id))
    assert "project_direct_profiles" not in (await client.until(legacy, "roster"))[-1]
    ws, welcome_again = await client.open(token=welcome["token"], features=features)
    assert welcome_again["project_direct_profiles"] == []
    await ws.send_json(dict(v=1, type="roster", id=roster_id))
    assert (await client.until(ws, "roster"))[-1]["project_direct_profiles"] == []

    await denied(ws, dict(frame, id=str(uuid.uuid4()), client_msg_id=str(uuid.uuid4())))
    roster = gate.employees()
    monkeypatch.setattr(gate, "employees", lambda: [item for item in roster if item["id"] != "beta"])
    await ws.send_json(frame)
    assert (await client.until(ws, "message"))[-1] == saved
    await denied(ws, dict(frame, text="different payload"))
    assert gate.journal.head == before + 1 and len(runner.events) == 1

    # The project allowlist also leaves existing DM senders free to use the old shape.
    await client.send(legacy, employee="alpha", thread=str(uuid.uuid4()))
    ordinary = (await client.until(legacy, "message"))[-1]  # It may still have the earlier broadcast.
    if ordinary == saved:
        ordinary = (await client.until(legacy, "message"))[-1]
    assert ordinary["employee"] == "alpha"
    await wait_for_turns(runner, 2)
    assert [event.source.profile for event in runner.events] == ["beta", "alpha"]
    await ws.close()
    await legacy.close()
