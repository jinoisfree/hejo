"""Single-writer durable JSONL journal. JSONL alone is the recovery authority."""
import asyncio
from bisect import bisect_right
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import json
import logging
import os
from pathlib import Path
from tempfile import mkstemp

from .history import HistoryIndex
from .room_pins import ROOM_SHELF_PINS_META, decode_pins
from .room_policy import ROOM_DELEGATIONS_META, ROOM_POLICY_META, StoredRoomPolicy, decode_delegations

log = logging.getLogger(__name__)
RECORD_TYPES = {"message", "edit", "delete", "state", "room", "room_delete"}


def atomic_write(path, data):
    fd, temporary = mkstemp(prefix=".agent-cleanup-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        fsync_directory(path.parent)
    finally:
        Path(temporary).unlink(missing_ok=True)


def fsync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class HejoJournalError(Exception):
    pass


class Journal:
    def __init__(self, home):
        self.path = Path(home) / "shared" / "hejo" / "journal"
        self.lock = asyncio.Lock()
        self.records = []
        self.head = 0
        self.faulted = False
        self.fd = None
        self.history = HistoryIndex()
        self.message_threads = {}
        self.deleted_threads = {}
        self.deleted_messages = set()
        self.rooms, self.deleted_rooms = {}, {}
        self.room_revisions = {}
        self.room_policies = {}
        self.room_delegations = {}
        self.has_compact_rooms = False
        # msg_id -> the first `message` row of that id. Derived from `records`, memory only, rebuilt on every read.
        self._first_messages, self._first_counted = {}, 0

    def open(self):
        # mkdir's mode applies only to the final component, so create the shared root first.
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        self.path.mkdir(mode=0o700, exist_ok=True)
        self.fd = os.open(self.path / ".lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.close()
            raise HejoJournalError("journal_locked") from exc
        try:
            self._recover()
        except Exception:
            self.close()
            raise

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def _recover(self):
        records = []
        # Trim only trailing damage, never discard a valid later record.
        for path in sorted(self.path.glob("????-??.jsonl")):
            raw = path.read_bytes()
            lines = raw.splitlines(keepends=True)
            decoded = []
            for line in lines:
                try:
                    row = json.loads(line) if line.endswith(b"\n") else None
                    valid = (isinstance(row, dict) and type(row.get("seq")) is int
                             and row["seq"] > 0 and row.get("type") in RECORD_TYPES)
                except (ValueError, UnicodeDecodeError):
                    row, valid = None, False
                decoded.append(row if valid else None)
            last = max((i for i, row in enumerate(decoded) if row is not None), default=-1)
            if any(row is None for row in decoded[:last + 1]):
                raise HejoJournalError("journal_corrupt_interior")
            kept = sum(len(line) for line in lines[:last + 1])
            if kept < len(raw):
                with path.open("r+b") as stream:
                    stream.truncate(kept)
                    stream.flush()
                    os.fsync(stream.fileno())
                log.warning("journal_tail_recovered")
            records.extend(decoded[:last + 1])
        previous = 0
        for row in records:
            if row["seq"] <= previous:
                raise HejoJournalError("journal_seq_order")
            previous = row["seq"]
        self.records, self.head = records, previous
        self.message_threads, self.deleted_threads = {}, {}
        self.rooms, self.deleted_rooms = {}, {}
        self.room_revisions = {}
        self.room_policies = {}
        self.room_delegations = {}
        self.room_shelf_pins = {}
        self.has_compact_rooms = False
        self.deleted_messages = set()
        self.history = HistoryIndex()
        self._first_messages, self._first_counted = {}, 0
        for row in records:
            self._index(row)

    def first_message(self, msg_id):
        """The first `message` row written for msg_id (never an edit, state or delete), or None.

        The same row a linear scan of `records` finds first. The index follows every journal read and write;
        if rows were put into `records` any other way, it is rebuilt from `records` before answering.
        """
        if self._first_counted != len(self.records):
            self._first_messages, self._first_counted = {}, 0
            for row in self.records:
                self._index_first_message(row)
        return self._first_messages.get(msg_id)

    def _index_first_message(self, row):
        self._first_counted += 1
        if row["type"] == "message":
            self._first_messages.setdefault(row["msg_id"], row)

    def _index(self, row):
        self.history.apply(row)
        self._index_first_message(row)
        if row["type"] == "delete" and row.get("scope") != "thread":
            self.deleted_messages.add(row["msg_id"])
        if row["type"] == "room":
            room = row["room"]
            self.rooms[room["id"]] = room
            self.room_revisions[room["id"]] = row["seq"]
            self.has_compact_rooms |= len(room["members"]) < 2
            internal = row.get("_meta", {})
            if ROOM_POLICY_META in internal:
                try:
                    self.room_policies[room["id"]] = StoredRoomPolicy.decode(internal[ROOM_POLICY_META])
                except ValueError as exc:
                    raise HejoJournalError("invalid_room_policy") from exc
            if ROOM_DELEGATIONS_META in internal:
                self.room_delegations[room["id"]] = self._room_delegations(row, internal)
            if ROOM_SHELF_PINS_META in internal:
                try:
                    pins = decode_pins(internal[ROOM_SHELF_PINS_META])
                except ValueError as exc:
                    raise HejoJournalError("invalid_room_shelf_pins") from exc
                if pins:
                    self.room_shelf_pins[room["id"]] = pins
                else:
                    self.room_shelf_pins.pop(room["id"], None)
        if row["type"] == "room_delete":
            self.deleted_rooms[row["room"]] = row
            self.rooms.pop(row["room"], None)
            self.room_revisions.pop(row["room"], None)
            self.room_policies.pop(row["room"], None)
            self.room_delegations.pop(row["room"], None)
            self.room_shelf_pins.pop(row["room"], None)
        if row["type"] == "message":
            self.message_threads[row["msg_id"]] = (row.get("room", row["employee"]), row["thread"])
        if row["type"] == "delete" and row.get("scope") == "thread":
            self.deleted_threads.setdefault((row["room"], row["thread"]), row)

    def agent_cleanup_plan(self, profile):
        if any(path.is_symlink() for path in (self.path, self.path.parent, self.path.parent.parent,
                                             *self.path.glob("????-??.jsonl"))):
            raise ValueError("unsafe_journal_path")
        messages = {msg_id for msg_id, (scope, _) in self.message_threads.items() if scope == profile}
        rows, removed_files, retained_files = {}, set(), set()
        for row in self.records:
            msg_id = row.get("msg_id")
            is_thread = row["type"] == "delete" and row.get("scope") == "thread"
            erase = row.get("room") == profile if is_thread else msg_id in messages
            references = {item["file_id"] for item in row.get("files", [])}
            references.update(item["file_id"] for item in row.get("_meta", {}).get("files", []))
            if erase:
                rows[str(row["seq"])] = f"agent-cleanup-{row['seq']}" if is_thread else msg_id
                removed_files.update(references)
            else:
                retained_files.update(references)
        return {"rows": rows, "messages": sorted(messages), "files": sorted(removed_files - retained_files)}

    def clean_agent_rows(self, replacements):
        # The caller holds the publication and file locks, or the listener has not started.
        for temporary in self.path.glob(".agent-cleanup-*"):
            temporary.unlink()
        fsync_directory(self.path)
        seen = set()
        for path in sorted(self.path.glob("????-??.jsonl")):
            if path.is_symlink():
                raise ValueError("unsafe_journal_path")
            changed, data = False, bytearray()
            for line in path.read_bytes().splitlines(keepends=True):
                row = json.loads(line)
                seq = str(row["seq"])
                if seq in replacements:
                    replacement = {"v": 1, "type": "delete", "seq": row["seq"], "msg_id": replacements[seq]}
                    seen.add(seq)
                    if row != replacement:
                        line = (json.dumps(replacement, separators=(",", ":")) + "\n").encode()
                        changed = True
                data.extend(line)
            if changed:
                atomic_write(path, data)
        if seen != replacements.keys():
            raise HejoJournalError("incomplete_agent_cleanup")
        self._recover()

    def deleted(self, room, thread):
        return (room, thread) in self.deleted_threads

    def has_live_thread(self, room, thread):
        if self.deleted(room, thread) or room in self.deleted_rooms:
            return False
        return any(scope == (room, thread) and msg_id not in self.deleted_messages
                   for msg_id, scope in self.message_threads.items())

    def hidden(self, row):
        key = self.message_threads.get(row.get("msg_id"))
        return row.get("msg_id") in self.deleted_messages or key in self.deleted_threads or (key is not None and key[0] in self.deleted_rooms)

    def room_id(self, row):
        if row["type"] == "room":
            return row["room"]["id"]
        if row["type"] in {"room_delete", "room_deleted"}:
            return row.get("room", row.get("id"))
        if isinstance(row.get("room"), str):
            return row["room"] if row["room"] in self.rooms or row["room"] in self.deleted_rooms else None
        key = self.message_threads.get(row.get("msg_id"))
        return key[0] if key and (key[0] in self.rooms or key[0] in self.deleted_rooms) else None

    def replay(self, row):
        room = self.room_id(row)
        if row["type"] == "room_delete":
            return {"v": 1, "type": "room_deleted", "seq": row["seq"], "id": room}
        if room in self.deleted_rooms:
            if row["type"] == "room":
                return {"v": 1, "type": "room", "seq": row["seq"], "room": {"id": room, "deleted": True}}
            if row["type"] in {"message", "edit", "state"}:
                return {"v": 1, "type": "delete", "seq": row["seq"], "msg_id": row["msg_id"]}
        point = self.deleted_threads.get(self.message_threads.get(row.get("msg_id")))
        if point and row["seq"] < point["seq"] and row["type"] in {"message", "edit", "state"}:
            return {"v": 1, "type": "delete", "seq": row["seq"], "msg_id": row["msg_id"]}
        return self.public(row)

    @staticmethod
    def _room_delegations(row, internal):
        try:
            return decode_delegations(row["room"]["id"], internal[ROOM_DELEGATIONS_META])
        except (TypeError, ValueError) as exc:
            raise HejoJournalError("invalid_room_delegations") from exc

    async def append(self, frame, internal=None):
        async with self.lock:
            if self.fd is None or self.faulted:
                raise HejoJournalError("journal_unavailable")
            row = dict(frame, seq=self.head + 1)
            if internal:
                row["_meta"] = internal
                # Validate before committing the row to disk.
                if row["type"] == "room" and ROOM_POLICY_META in internal:
                    try:
                        StoredRoomPolicy.decode(internal[ROOM_POLICY_META])
                    except ValueError as exc:
                        raise HejoJournalError("invalid_room_policy") from exc
                if row["type"] == "room" and ROOM_DELEGATIONS_META in internal:
                    self._room_delegations(row, internal)
                if row["type"] == "room" and ROOM_SHELF_PINS_META in internal:
                    try:
                        decode_pins(internal[ROOM_SHELF_PINS_META])
                    except ValueError as exc:
                        raise HejoJournalError("invalid_room_shelf_pins") from exc
            data = (json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
            month = datetime.now(timezone.utc).strftime("%Y-%m")
            month = max([month] + [p.stem for p in self.path.glob("????-??.jsonl")])
            path = self.path / (month + ".jsonl")
            created = not path.exists()
            fd, before = None, None
            try:
                fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_APPEND, 0o600)
                before = os.lseek(fd, 0, os.SEEK_END)
                if os.write(fd, data) != len(data):
                    raise OSError("short journal write")
                # os.write is unbuffered; fsync is the commit boundary.
                os.fsync(fd)
                if created:
                    directory = os.open(self.path, os.O_RDONLY)
                    try: os.fsync(directory)
                    finally: os.close(directory)
            except OSError as exc:
                if fd is not None and before is not None:
                    try:
                        os.ftruncate(fd, before)
                        os.fsync(fd)
                    except OSError:
                        self.faulted = True
                log.error("journal_write_failed")
                raise HejoJournalError("journal_write_failed") from exc
            finally:
                if fd is not None:
                    os.close(fd)
            self.records.append(row)
            self.head = row["seq"]
            self._index(row)
            return self.public(row)

    @staticmethod
    def public(row):
        return deepcopy({k: v for k, v in row.items() if k != "_meta"})

    def page(self, since, limit=500):
        first = bisect_right(self.records, since, key=lambda row: row["seq"])
        return [self.replay(row) for row in self.records[first:first + limit]]

    def message(self, msg_id):
        if self.hidden({"msg_id": msg_id}):
            return None
        result = None
        for row in self.records:
            if row.get("msg_id") != msg_id:
                continue
            if row["type"] == "message":
                result = deepcopy(row)
            elif row["type"] == "delete":
                result = None
            elif result is not None:
                result.update({k: v for k, v in row.items() if k not in {"v", "type", "seq", "_meta"}})
                if "_meta" in row:
                    result["_meta"] = {**result.get("_meta", {}), **row["_meta"]}
                if row["type"] == "edit" and row.get("buttons") == [] and "buttons" in result.get("_meta", {}):
                    # The edit retires resolver ids as well as visible buttons, including on recovery.
                    result["_meta"] = {k: v for k, v in result["_meta"].items() if k != "buttons"}
        return result
