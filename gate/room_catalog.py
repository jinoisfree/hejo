"""Read-only room shelf process and its team-kit wire codec."""
import json
import os
from socket import socketpair
import uuid

from .command import capture, exchange_authority


VERSION = 1
AUTHORITY_FD = "HEJO_ROOM_CATALOG_AUTHORITY_FD"
# The gate, never the caller, decides the view: the owner's own room settings, the pin check, and the context of
# a room message are all "owner" views (05A contract 3). The turn view is the operations side's next step.
PURPOSE_OWNER = "room_catalog_owner"
PROOF_LIMIT = 4096


class RoomCatalogUnsupported(Exception):
    """The configured provider cannot serve this version of the catalog."""


def encode_request(room, employee, thread):
    return json.dumps({
        "version": VERSION, "room": room, "profile": employee, "thread": thread,
    }, ensure_ascii=False).encode("utf-8")


def decode_response(output):
    document = json.loads(output.decode("utf-8"))
    if not isinstance(document, dict) or type(document.get("version")) is not int:
        raise ValueError("invalid catalog version")
    if (document["version"] != VERSION
            or document == {"version": VERSION, "error": "unsupported_version"}):
        raise RoomCatalogUnsupported
    if "error" in document or not isinstance(document.get("items"), list):
        raise ValueError("invalid catalog response")

    items = []
    for item in document["items"]:
        if not isinstance(item, dict) or item.get("kind") not in ("tool", "guidebook"):
            raise ValueError("invalid catalog item kind")
        identifier, name = item.get("id"), item.get("name")
        if not all(isinstance(value, str) and value for value in (identifier, name)):
            raise ValueError("invalid catalog item metadata")
        items.append({"kind": item["kind"], "id": identifier, "title": name})
    return items


class RoomCatalogProcess:
    """The caller supplies the command contract and its trusted scope encoding."""

    def __init__(self, executable, *, encode_request, decode_response, env, timeout=5):
        self.executable = os.fspath(executable)
        if not os.path.isabs(self.executable):
            raise ValueError("catalog executable must be configured by absolute path")
        self.encode_request = encode_request
        self.decode_response = decode_response
        self.env = dict(env)
        self.timeout = timeout

    def installed(self):
        """Looked at on every call and remembered nowhere, like the room request CLI."""
        return os.path.isfile(self.executable) and os.access(self.executable, os.X_OK)

    async def __call__(self, room, employee, thread):
        if not self.installed():
            raise RoomCatalogUnsupported
        payload = self.encode_request(room, employee, thread)
        call_id = str(uuid.uuid4())

        def proof():
            return {"version": VERSION, "purpose": PURPOSE_OWNER, "call_id": call_id,
                    "room": room, "profile": employee, "thread": thread}

        parent, child = socketpair()
        try:
            with parent, child:
                parent.setblocking(False)
                status, output = await capture(
                    (self.executable,), env={**self.env, AUTHORITY_FD: str(child.fileno())}, timeout=self.timeout,
                    max_output=512 * 1024, input_bytes=payload, child_socket=child,
                    exchange=lambda: exchange_authority(parent, payload, proof, limit=PROOF_LIMIT),
                )
        except FileNotFoundError:
            raise RoomCatalogUnsupported from None
        if status:
            raise ValueError("catalog process failed")
        return self.decode_response(output)
