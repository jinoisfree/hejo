"""AC-W1-e: the first `message` row of an id comes from an index, and is the row a linear scan would find.

The journal is a fake one: messages in direct threads and in two rooms, edits, state rows and deletes (of one
message and of a whole thread), a second `message` row written under an id that already has one, and ids that were
never written. The oracle is the plain linear scan, written out here; no product function builds an expected value.
"""

import uuid

import pytest

from gate.journal import Journal

TS = "2026-01-01T00:00:00+00:00"


def message(msg_id, *, room=None, employee="alpha", thread="t", role="employee", text="글"):
    row = {"v": 1, "type": "message", "msg_id": msg_id, "employee": employee, "thread": thread, "role": role,
           "text": text, "files": [], "buttons": [], "ts": TS}
    if room:
        row["room"] = room
    return row


def linear(journal, msg_id):
    return next((row for row in journal.records if row["type"] == "message" and row["msg_id"] == msg_id), None)


def every_id(journal, extra=()):
    return {row["msg_id"] for row in journal.records if "msg_id" in row} | set(extra)


async def fill(journal):
    ids = {name: str(uuid.uuid4()) for name in ("dm", "room_a", "room_b", "edited", "deleted", "dup", "thread_gone")}
    for room in ("room-a", "room-b"):
        await journal.append({"v": 1, "type": "room", "room": {
            "id": room, "title": room, "description": "", "members": ["alpha", "beta"], "lead": "alpha", "picture": None}})
    await journal.append(message(ids["dm"], thread="dm-thread"))
    await journal.append(message(ids["room_a"], room="room-a", thread="ta"))
    await journal.append(message(ids["room_b"], room="room-b", thread="tb", employee="beta"))
    await journal.append(message(ids["edited"], room="room-a", thread="ta", text="처음"))
    await journal.append({"v": 1, "type": "edit", "msg_id": ids["edited"], "text": "고침"})
    await journal.append({"v": 1, "type": "state", "msg_id": ids["edited"], "reply_state": "answered"})
    await journal.append(message(ids["deleted"], room="room-b", thread="tb"))
    await journal.append({"v": 1, "type": "delete", "msg_id": ids["deleted"]})
    await journal.append(message(ids["dup"], room="room-a", thread="ta", text="첫 행"))
    await journal.append(message(ids["dup"], room="room-a", thread="ta", text="둘째 행"))
    await journal.append(message(ids["thread_gone"], thread="gone"))
    await journal.append({"v": 1, "type": "delete", "msg_id": ids["thread_gone"], "scope": "thread", "room": "alpha", "thread": "gone"})
    return ids


@pytest.mark.asyncio
async def test_the_index_answers_exactly_what_a_linear_scan_finds_for_every_id(tmp_path):
    journal = Journal(tmp_path)
    journal.open()
    try:
        ids = await fill(journal)
        never = [str(uuid.uuid4()), "", "dm-thread"]
        for msg_id in every_id(journal, never):
            assert journal.first_message(msg_id) is linear(journal, msg_id), msg_id
        # The first row wins even when the same id was written twice or edited later.
        assert journal.first_message(ids["dup"])["text"] == "첫 행"
        assert journal.first_message(ids["edited"])["text"] == "처음"
        # Deleted messages keep their first row: the callers ask for the row the flow first wrote.
        assert journal.first_message(ids["deleted"]) is linear(journal, ids["deleted"]) is not None
        assert journal.first_message(never[0]) is None
        # Rows that are not messages are never the answer, even when they carry the id.
        assert all(journal.first_message(row["msg_id"])["type"] == "message"
                   for row in journal.records if row["type"] in {"edit", "state", "delete"} and linear(journal, row["msg_id"]))
    finally:
        journal.close()


@pytest.mark.asyncio
async def test_the_index_follows_later_writes_and_is_rebuilt_when_the_journal_is_read_again(tmp_path):
    journal = Journal(tmp_path)
    journal.open()
    try:
        await fill(journal)
        late = str(uuid.uuid4())
        assert journal.first_message(late) is None
        await journal.append(message(late, room="room-b", thread="tb"))
        assert journal.first_message(late) is linear(journal, late) is not None
        before = {msg_id: linear(journal, msg_id) for msg_id in every_id(journal)}
    finally:
        journal.close()
    reread = Journal(tmp_path)
    reread.open()
    try:
        assert every_id(reread) == set(before)
        for msg_id in every_id(reread):
            assert reread.first_message(msg_id) is linear(reread, msg_id)
            assert reread.first_message(msg_id) == before[msg_id]
        # Rows put into the list from outside the journal's own writes do not leave a stale answer.
        outside = str(uuid.uuid4())
        reread.records.append(dict(message(outside), seq=reread.head + 1))
        assert reread.first_message(outside) is reread.records[-1]
    finally:
        reread.close()
