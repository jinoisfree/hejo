"""Per-member screen state: one locked, atomic document; reads advance and other keys use LWW."""
from contextlib import contextmanager
import fcntl
import json
import math
import os
from pathlib import Path
import tempfile
import time
import uuid

from .store import Rejected

MAX_BYTES = 1024 * 1024
DEFER_PREFIX = "defer:"
DEFER_HEADER = "X-Hejo-State-Defer"
MAX_DEFER_BYTES = MAX_BYTES // 4
MAX_DEFER_ITEMS = 2000
MAX_VALUE_BYTES = 4096
READ_PREFIXES = ("read:", "thread:")
CAPS = {"thread:": 3000, "bell:": 1000, "remind:": 1000, "confirm:": 2000, "check:": 2000}
# `bell:` is a read position; `remind:` is a due time in unix seconds. Both are bounded decimal strings (or null).
DECIMAL_PREFIXES = ("bell:", "remind:")
PROFILE_KEYS = {"read", "pin", "zone", "hide", "mute", "title"}
THREAD_KEYS = {"thread", "bell"}
MESSAGE_KEYS = {"confirm", "check", "defer", "remind"}


def purge_entries(items, cleanup):
    profiles, messages = set(cleanup["profiles"]), set(cleanup["messages"])
    result = {}
    for key, entry in items.items():
        kind, _, identifier = key.partition(":")
        if ((kind in PROFILE_KEYS and identifier in profiles)
                or (kind in THREAD_KEYS and identifier.split("/", 1)[0] in profiles)
                or (kind in MESSAGE_KEYS and identifier.split(":", 1)[0] in messages)):
            continue
        if key == "layout:home" and entry["v"] is not None:
            try:
                layout = json.loads(entry["v"])
                if isinstance(layout, dict):
                    before = layout.copy()
                    if isinstance(layout.get("members"), list):
                        layout["members"] = [member for member in layout["members"]
                                             if not isinstance(member, str) or member not in profiles]
                    if isinstance(layout.get("recipient"), str) and layout["recipient"] in profiles:
                        layout.pop("recipient")
                    if layout != before:
                        entry = {**entry, "v": encoded(layout).decode()}
            except (TypeError, ValueError):
                pass
        result[key] = entry
    return result


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def read_value(entry):
    return int(entry["v"]) if entry and entry["v"] is not None else 0


def validate(items, *, defer=False):
    if not isinstance(items, dict):
        raise Rejected("bad_state")
    for key, entry in items.items():
        if (not isinstance(key, str) or not 1 <= len(key.encode()) <= 200 or "\n" in key
                or not isinstance(entry, dict) or set(entry) != {"v", "at", "dev"}):
            raise Rejected("bad_state")
        value, at, device = entry["v"], entry["at"], entry["dev"]
        try:
            valid_time = not isinstance(at, bool) and isinstance(at, (int, float)) and math.isfinite(at) and at >= 0
        except OverflowError:
            valid_time = False
        if (value is not None and (not isinstance(value, str) or len(value.encode()) > MAX_VALUE_BYTES)
                or not valid_time
                or not isinstance(device, str) or not 1 <= len(device.encode()) <= 200 or "\n" in device):
            raise Rejected("bad_state")
        if key.startswith(DEFER_PREFIX):
            if not defer:
                raise Rejected("defer_unsupported")
            if key == DEFER_PREFIX or value not in ("1", None):
                raise Rejected("bad_state")
        if key.startswith(READ_PREFIXES + DECIMAL_PREFIXES) and value is not None:
            if not value.isascii() or not value.isdecimal() or len(value) > 16 or int(value) > 2 ** 53 - 1:
                raise Rejected("bad_state")


def wins(key, new, old):
    if old is None:
        return True
    if key.startswith(READ_PREFIXES):
        return read_value(new) > read_value(old)
    return (new["at"], new["dev"]) > (old["at"], old["dev"])


class MemberStateStore:
    def __init__(self, home):
        self.directory = Path(home) / "state"

    @contextmanager
    def locked(self, member):
        member = str(uuid.UUID(member))  # Authenticated HubStore identity, never an account name/path.
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(self.directory / (member + ".lock"), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield self.directory / (member + ".json")
        finally:
            os.close(fd)

    def read(self, path):
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        except FileNotFoundError:
            return {"rev": 0, "items": {}}
        with os.fdopen(fd) as stream:
            return json.load(stream)

    def get(self, member, since=None):
        with self.locked(member) as path:
            doc = self.read(path)
        return {"rev": doc["rev"], "items": {} if since == doc["rev"] else doc["items"]}

    def write(self, path, data):
        fd, temporary = tempfile.mkstemp(prefix=".state-", dir=self.directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
            fd = os.open(self.directory, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def patch(self, member, items, *, defer=False, generation=0, device=None):
        validate(items, defer=defer)
        ceiling = time.time() + 300
        items = {key: {**entry, "at": min(entry["at"], ceiling)} for key, entry in items.items()}
        with self.locked(member) as path:
            doc = self.read(path)
            if "pending_cleanup" in doc:
                raise Rejected("cleanup_required")
            cleanup = doc.get("cleanup")
            if cleanup:
                if generation != cleanup["generation"] or device not in cleanup["devices"]:
                    raise Rejected("cleanup_required")
                items = purge_entries(items, cleanup)
            merged = {key: {**entry, "at": min(entry["at"], ceiling)} for key, entry in doc["items"].items()}
            for key, entry in items.items():
                if wins(key, entry, merged.get(key)):
                    if key.startswith(DEFER_PREFIX) and entry["v"] is None:
                        merged.pop(key, None)
                    else:
                        merged[key] = entry
            for prefix, keep in CAPS.items():
                keys = [key for key in merged if key.startswith(prefix)]
                def rank(key):
                    return read_value(merged[key]) if key.startswith(READ_PREFIXES) else merged[key]["at"]
                for key in sorted(keys, key=lambda key: (rank(key), key), reverse=True)[keep:]:
                    del merged[key]
            adding_defer = any(key.startswith(DEFER_PREFIX) and entry["v"] == "1"
                               and wins(key, entry, doc["items"].get(key)) for key, entry in items.items())
            if adding_defer:
                deferred = {key: entry for key, entry in merged.items() if key.startswith(DEFER_PREFIX)}
                if len(deferred) > MAX_DEFER_ITEMS or len(encoded(deferred)) > MAX_DEFER_BYTES:
                    raise Rejected("defer_full")
            result = {"rev": doc["rev"] + 1, "items": merged}
            data = encoded(result)
            if len(data) > MAX_BYTES:
                raise Rejected("defer_full" if adding_defer else "bad_state")
            self.write(path, encoded({**doc, **result}))
            return result

    def purge(self, member, generation, profile, messages, *, page=0, last=True):
        with self.locked(member) as path:
            doc = self.read(path)
            previous = doc.get("cleanup", {"generation": 0, "profiles": [], "messages": []})
            if generation == previous["generation"] and profile in previous["profiles"]:
                return True
            if generation != previous["generation"] + 1:
                raise Rejected("cleanup_required")
            pending = doc.get("pending_cleanup", {"profile": profile, "next": 0, "messages": []})
            if pending["profile"] != profile or page > pending["next"]:
                raise Rejected("cleanup_required")
            if page < pending["next"]:
                return False
            if not last:
                pending["next"] += 1
                pending["messages"].extend(messages)
                self.write(path, encoded({**doc, "pending_cleanup": pending}))
                return False
            doc.pop("pending_cleanup", None)
            cleanup = {"generation": generation, "profiles": sorted(set(previous["profiles"]) | {profile}),
                       "messages": sorted(set(previous["messages"]).union(pending["messages"], messages)), "devices": []}
            self.write(path, encoded({**doc, "rev": doc["rev"] + 1, "items": purge_entries(doc["items"], cleanup),
                                      "cleanup": cleanup}))
            return True

    def acknowledge(self, member, generation, device):
        with self.locked(member) as path:
            doc = self.read(path)
            cleanup = doc.get("cleanup")
            if "pending_cleanup" in doc or not cleanup or cleanup["generation"] != generation:
                raise Rejected("cleanup_required")
            if device not in cleanup["devices"]:
                cleanup["devices"].append(device)
                self.write(path, encoded(doc))
