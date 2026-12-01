"""The real hejo journal supplies the current attachment to the CCTV reference tool."""
import asyncio
import json
import os
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from gate.tests.extension_support import upload
from gate.tests.support import wait_for_turns
from gate.tests.test_owner_query_attachments import PNG


@pytest.mark.asyncio
@pytest.mark.skipif(not os.environ.get("HEJO_TEAM_KIT_LIB"), reason="requires the team-kit candidate library")
async def test_owner_room_attachment_is_saved_as_cctv_reference(gate, client, runner, airport, monkeypatch):
    from gateway.run import GatewayRunner
    from gateway.session_context import clear_session_vars
    from hermes_packs.cctv import reference, state
    from hermes_reply import plugin

    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    ws, _ = await client.pair(features=["rooms"])
    await ws.send_json({"v": 1, "type": "room_save", "title": "customer room",
                        "members": ["alpha", "beta"], "lead": "alpha"})
    room = (await client.until(ws, "room"))[-1]["room"]["id"]
    chat = "room:" + room
    owner = airport / "owner"
    owner.mkdir(exist_ok=True)
    (owner / "team.yaml").write_text("agents:\n  alpha:\n    name: Fixture\n", encoding="utf-8")
    (owner / "policy.yaml").write_text("delivery:\n  platform: hejo\n", encoding="utf-8")
    (owner / "vault.yaml").write_text(f"hejo:\n  channels:\n    customer_room: {chat}\n", encoding="utf-8")
    home = airport / "profiles" / "alpha"

    proof_text = "진행중 참고사진 저장"
    assert plugin.install_hejo(gate)
    picture, _ = await upload(gate, data=PNG)
    await client.send(ws, room=room, text=proof_text, files=[picture["file_id"]])
    row = (await client.until(ws, "message"))[-1]
    await wait_for_turns(runner, 1)
    event = runner.events[0]
    assert event.message_id == row["msg_id"]
    session_id = "fixture-session"
    with sqlite3.connect(home / "state.db") as db:
        db.execute("CREATE TABLE messages(id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, platform_message_id TEXT)")
        db.execute("INSERT INTO messages(session_id, role, platform_message_id) VALUES (?, 'user', ?)",
                   (session_id, event.message_id))

    context = SimpleNamespace(source=event.source, session_key="fixture-key")
    host = SimpleNamespace(adapters={gate.platform: gate})
    tokens = GatewayRunner._set_session_env(host, context)
    await gate.on_processing_start(event)
    try:
        assert plugin.current_hejo_turn()[:2] == (gate, event)
        result = json.loads(await asyncio.to_thread(
            reference.handle, home, {"action": "add", "label": "진행중", "user_said": proof_text},
            session_id=session_id,
        ))
    finally:
        await gate.on_processing_complete(event, None)
        clear_session_vars(tokens)
        await ws.close()

    assert result["ok"] is True, result
    folder = state.reference_folder(home)
    items = json.loads((folder / "index.json").read_text())["items"]
    assert [(item["id"], item["label"]) for item in items] == [(result["id"], "진행중")]
    original = Path(gate.journal.message(event.message_id)["_meta"]["files"][0]["path"])
    assert list(folder.glob("*.png")) == [folder / items[0]["file"]]
    assert (folder / items[0]["file"]).read_bytes() == original.read_bytes() == PNG
