"""The child side of the room catalog authority channel (05A contract 3), for the test doubles.

A fake catalog CLI must behave like the real one: read the request from stdin, echo exactly those bytes on the
inherited channel, close its write side, read the one proof document, and refuse (exit 1, stderr
ROOM_CATALOG_CONTEXT_UNAVAILABLE) unless the proof is exactly the owner-view proof for that request.
"""
import json
import os
import socket
import sys
import uuid

FD = "HEJO_ROOM_CATALOG_AUTHORITY_FD"
FIELDS = {"version", "purpose", "call_id", "room", "profile", "thread"}


def refuse():
    print("ROOM_CATALOG_CONTEXT_UNAVAILABLE", file=sys.stderr)
    raise SystemExit(1)


def authenticate(raw, *, expect="room_catalog_owner", fault=None):
    """Return the verified proof. `fault` injects a broken child: "silent" never touches the channel,
    "wrong-bytes" echoes something else."""
    if fault == "silent":
        return None
    request = json.loads(raw)
    with socket.socket(fileno=int(os.environ[FD])) as channel:
        channel.sendall(b"{}" if fault == "wrong-bytes" else raw)
        channel.shutdown(socket.SHUT_WR)
        with channel.makefile("rb") as source:
            wire = source.read()
    try:
        proof = json.loads(wire)
        assert isinstance(proof, dict) and set(proof) == FIELDS
        assert type(proof["version"]) is int and proof["version"] == 1
        assert proof["purpose"] == expect
        assert uuid.UUID(proof["call_id"]).version == 4 and str(uuid.UUID(proof["call_id"])) == proof["call_id"]
        # A request of another version is answered "unsupported_version" before its fields mean anything.
        if request.get("version") == 1:
            assert (proof["room"], proof["profile"], proof["thread"]) == (request["room"], request["profile"], request["thread"])
    except (AssertionError, ValueError, KeyError, TypeError):
        refuse()
    return proof
