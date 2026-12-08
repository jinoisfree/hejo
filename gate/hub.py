"""This gate's link to the hejo hub: members sign in at the hub, and the gate checks app tokens with it.
`<HOME>/hejo/hub.json` (0600) holds the hub URL and this member's gate key, written by `hejo-install --hub`."""
import json
import logging
import time
from pathlib import Path

import aiohttp

from .auth import AuthRejected, digest
from .files import ID

log = logging.getLogger(__name__)
HUB_FILE = "hub.json"
CACHE_SECONDS = 30
OUTAGE_GRACE_SECONDS = 300


class ProjectLayoutUnavailable(ValueError):
    def __init__(self):
        super().__init__("project_layout_unavailable")


def valid_member_scope(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def valid_project_layout(body, *, include_member_scope=False):
    def room_uuid(value):
        return isinstance(value, str) and ID.fullmatch(value.lower()) is not None

    if not isinstance(body, dict):
        return False
    fields = set(body)
    if include_member_scope and "member_scope" in fields:
        if not valid_member_scope(body["member_scope"]):
            return False
        fields.remove("member_scope")
    if fields != {"rev", "cutover", "rooms"}:
        return False
    rev, cutover, rooms = body["rev"], body["cutover"], body["rooms"]
    if not isinstance(cutover, dict) or set(cutover) != {"version", "room", "seq"}:
        return False
    version, seq = cutover["version"], cutover["seq"]
    return (type(rev) is int and rev >= 0 and type(version) is int and version == 1
            and type(seq) is int and 0 <= seq <= 2 ** 63 - 1 and room_uuid(cutover["room"])
            and isinstance(rooms, list) and all(room_uuid(room) for room in rooms)
            and len({room.lower() for room in rooms}) == len(rooms))


class HubLink:
    def __init__(self, home=None, clock=time.monotonic):
        """`home=None` is a disabled link (gate not joined to a hub)."""
        try:
            value = json.loads((Path(home) / "hejo" / HUB_FILE).read_text()) if home is not None else None
        except (FileNotFoundError, ValueError):
            value = None
        ok = isinstance(value, dict) and value.get("url") and value.get("gate_key")
        self.url, self.key = (value["url"].rstrip("/"), value["gate_key"]) if ok else (None, None)
        self.clock = clock
        self.cache = {}

    @property
    def enabled(self):
        return self.url is not None

    async def call(self, path, body, *, include_member_scope=False):
        headers = {"Authorization": "Gate " + self.key}
        if include_member_scope:
            headers["X-Hejo-Member-Scope"] = "1"
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
            async with session.post(self.url + path, json=body, headers=headers) as response:
                return response.status, await response.json(content_type=None)

    async def verify(self, token, fresh=False, *, allow_cached=False, include_member_scope=False):
        """Return a device ID, or (device ID, optional member scope) for a fresh scoped verification."""
        key = digest(token)
        cached = self.cache.get(key)
        if not include_member_scope and cached and not fresh and self.clock() - cached[1] < CACHE_SECONDS:
            return cached[0]
        try:
            scope_option = {"include_member_scope": True} if include_member_scope else {}
            status, body = await self.call("/v1/gate/verify", {"token": token}, **scope_option)
        except (aiohttp.ClientError, TimeoutError, ValueError):
            status, body = 503, None
        if status >= 500 or status == 429:
            if not include_member_scope and allow_cached and cached and self.clock() - cached[1] <= OUTAGE_GRACE_SECONDS:
                return cached[0]
            raise AuthRejected("hub_unavailable")
        if status != 200 or not isinstance(body, dict) or not body.get("device_id"):
            self.cache.pop(key, None)
            raise AuthRejected("revoked" if isinstance(body, dict) and body.get("error") == "revoked" else "unknown")
        device_id = body["device_id"]
        self.cache[key] = (device_id, self.clock())
        if include_member_scope:
            member_scope = body.get("member_scope")
            return device_id, member_scope if valid_member_scope(member_scope) else None
        return device_id

    async def project_layout(self, *, include_member_scope=False):
        if not self.enabled:
            raise ProjectLayoutUnavailable()
        try:
            scope_option = {"include_member_scope": True} if include_member_scope else {}
            status, body = await self.call("/v1/gate/project-layout", {}, **scope_option)
        except (aiohttp.ClientError, TimeoutError, ValueError):
            raise ProjectLayoutUnavailable() from None
        if status != 200 or not valid_project_layout(body, include_member_scope=include_member_scope):
            raise ProjectLayoutUnavailable()
        return body

    async def register(self, port):
        status, _ = await self.call("/v1/gate/register", {"port": port})
        return status == 200

    async def cleanup(self, **fields):
        try:
            status, body = await self.call("/v1/gate/cleanup", fields)
            return status == 200 and isinstance(body, dict) and body.get("ok") is True
        except (aiohttp.ClientError, TimeoutError, ValueError):
            return False

    async def cleanup_available(self):
        return await self.cleanup(action="check_pages")

    async def purge_state(self, generation, profile, messages):
        from .agent_deletion import PAGE_SIZE

        for offset in range(0, max(1, len(messages)), PAGE_SIZE):
            if not await self.cleanup(action="purge_page", generation=generation, profile=profile,
                                      page=offset // PAGE_SIZE, last=offset + PAGE_SIZE >= len(messages),
                                      messages=messages[offset:offset + PAGE_SIZE]):
                return False
        return True

    async def ack_cleanup(self, generation, device):
        return await self.cleanup(action="ack", generation=generation, device=device)

    async def reset(self, password, device_name):
        try:
            status, body = await self.call("/v1/gate/reset", {"password": password, "device_name": device_name})
        except (aiohttp.ClientError, TimeoutError, ValueError):
            raise AuthRejected("hub_unavailable") from None
        if status != 200:
            raise AuthRejected(body.get("error", "unknown") if isinstance(body, dict) else "unknown")
        return body["device_id"], body["token"]
