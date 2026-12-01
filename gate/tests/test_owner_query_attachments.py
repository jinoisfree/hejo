"""Attachment provenance follows the same delivery scope as the owner's text."""
import base64
import uuid

import pytest

from gate.adapter import HejoAdapter
from gate.tests.extension_support import upload

pytestmark = pytest.mark.asyncio

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a3n0AAAAASUVORK5CYII="
)


async def test_owner_query_projects_registered_attachments(gate, client):
    picture, _ = await upload(gate, data=PNG)
    document, _ = await upload(gate, name="sample.pdf", data=b"%PDF-1.4")
    ws, _ = await client.pair()
    thread = str(uuid.uuid4())
    await client.send(ws, thread=thread, text="save reference", files=[picture["file_id"], document["file_id"]])
    row = (await client.until(ws, "message"))[-1]
    mid = row["msg_id"]
    registrations = gate.journal.message(mid)["_meta"]["files"]
    expected = {
        "msg_id": mid, "text": "save reference", "chat_id": "alpha",
        "thread_id": thread, "answer_to": None, "ts": row["ts"],
        "files": [
            {"path": entries["path"], "mime": mime, "name": name}
            for entries, mime, name in zip(registrations, ("image/png", "application/pdf"),
                                           ("sample.png", "sample.pdf"))
        ],
    }
    result = await gate.owner_message("alpha", "alpha", thread, mid)
    assert result == expected
    result["files"][0]["path"] = "changed"
    assert await gate.owner_message("alpha", "alpha", thread, mid) == expected
    assert gate.journal.message(mid)["_meta"]["files"] == registrations

    for query in (("beta", "alpha", thread, mid), ("alpha", "beta", thread, mid),
                  ("alpha", "alpha", "foreign", mid), ("alpha", "alpha", thread, "missing")):
        assert await gate.owner_message(*query) is None
    staff = await gate.send("alpha", "staff reply", metadata={"thread_id": thread})
    assert await gate.owner_message("alpha", "alpha", thread, staff.message_id) is None
    await gate._record({"type": "delete", "msg_id": mid})
    assert await gate.owner_message("alpha", "alpha", thread, mid) is None
    await ws.close()


async def test_room_attachment_query_forwards_only_for_recipients(gate, client):
    ws, _ = await client.pair(features=["rooms"])
    await ws.send_json({"v": 1, "type": "room_save", "title": "test room",
                        "members": ["alpha", "beta"], "lead": "alpha"})
    room = (await client.until(ws, "room"))[-1]["room"]["id"]
    chat = "room:" + room
    thread = str(uuid.uuid4())
    second = HejoAdapter(gate.config)
    second.set_owner_profile("beta")
    assert await second.connect()
    try:
        picture, _ = await upload(gate, data=PNG)
        document, _ = await upload(gate, name="sample.pdf", data=b"%PDF-1.4")
        await client.send(ws, thread=thread, room=room, text="@alpha @beta save reference",
                          files=[picture["file_id"], document["file_id"]])
        mid = (await client.until(ws, "message"))[-1]["msg_id"]
        direct = await gate.owner_message("beta", chat, thread, mid)
        assert direct["files"] == [
            {"path": entry["path"], "mime": entry["mime"], "name": entry["name"]}
            for entry in gate.journal.message(mid)["_meta"]["files"]
        ]
        assert len(direct["files"]) == 2
        assert await second.owner_message("beta", chat, thread, mid) == direct

        picture, _ = await upload(gate, data=PNG)
        await client.send(ws, thread=thread, room=room, text="@alpha save reference",
                          files=[picture["file_id"]])
        mid = (await client.until(ws, "message"))[-1]["msg_id"]
        assert (await gate.owner_message("alpha", chat, thread, mid))["files"]
        assert await gate.owner_message("beta", chat, thread, mid) is None
        assert await second.owner_message("alpha", chat, thread, mid) is None
        await gate.room_command({"type": "room_delete", "id": room}, None)
        assert await gate.owner_message("alpha", chat, thread, mid) is None
    finally:
        await second.disconnect()
        await ws.close()
