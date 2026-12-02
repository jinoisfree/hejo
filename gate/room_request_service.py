"""Workshop request provider using the installed operations-side CLI."""

import asyncio
import json
import os
from pathlib import Path
from socket import SHUT_WR, socketpair

from jsonschema import Draft202012Validator

from . import room_request_approvals as decisions
from .room_request_flow import (
    EffectDeferred, Receipt, Status, UsageEvidence, _effect_key, _encode, _plan, _progress, _referral,
)
from .room_request_proposal import SCHEMA_V2
from .command import capture


SCHEMA = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "hejo-room-request-v1.json").read_text())
VERSION = SCHEMA["$defs"]["version"]["const"]
MESSAGE_LIMIT = SCHEMA["x-limits"]["message_bytes"]
AUTHORITY_FD = "HEJO_ROOM_REQUEST_AUTHORITY_FD"
REQUEST = Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/request"})
RESPONSE = Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/response"})
# VERSION and the validators above stay version 1: the installed operations side compares
# them with its own. Version 2 is a separate, additive set.
VERSION_2 = SCHEMA_V2["$defs"]["version"]["const"]
REQUEST_2 = Draft202012Validator({"$defs": SCHEMA_V2["$defs"], "$ref": "#/$defs/request"})
RESPONSE_2 = Draft202012Validator({"$defs": SCHEMA_V2["$defs"], "$ref": "#/$defs/response"})
VALIDATORS = {VERSION: (REQUEST, RESPONSE), VERSION_2: (REQUEST_2, RESPONSE_2)}
SPOKEN = {"versions": [VERSION, VERSION_2]}


def _material(value):
    return None if value is None else decisions.MaterialRef(**value)


def _unique_object(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("duplicate workshop CLI field")
    return value


def _preparation(value, request, plan):
    if value is None:
        return None
    if decisions.Request(**value["request"]) != request:
        raise OSError("workshop preparation did not match the request")
    raw = value["workshop_delivery"]
    delivery = None
    if raw is not None:
        referral = plan.workshop
        if decisions.Request(**raw["request"]) != request or _referral(raw["referral"]) != referral:
            raise OSError("workshop delivery did not match the request and approved referral")
        delivery = decisions.WorkshopDelivery(
            request, referral, _material(raw["published"]), _material(raw["assigned"]),
        )
    return decisions.Preparation(
        request, value["item_available"], value["access_allowed"], value["revision"],
        service_connected=True, workshop_delivery=delivery,
    )


def _receipt(result, key):
    if result["effect_key"] != key:
        raise OSError("workshop receipt did not match the effect")
    value = result["receipt"]
    if value is None:
        return None
    raw = value["usage"]
    usage = None
    if raw is not None:
        if raw["effect_key"] != key:
            raise OSError("workshop usage did not match the effect")
        usage = UsageEvidence(
            raw["effect_key"], decisions.Request(**raw["request"]),
            decisions.MaterialRef(**raw["item"]), raw["verified_result"],
        )
    return Receipt(Status(value["status"]), detail=value["detail"], usage=usage)


async def _exchange_authority(parent, payload, proof):
    loop = asyncio.get_running_loop()
    offset = 0
    while offset < len(payload):
        block = await loop.sock_recv(parent, len(payload) - offset)
        if not block or block != payload[offset:offset + len(block)]:
            raise OSError("workshop authority request did not match the call")
        offset += len(block)
    if await loop.sock_recv(parent, 1):
        raise OSError("workshop authority channel accepts one request")
    wire = json.dumps(proof(), ensure_ascii=False).encode("utf-8")
    if len(wire) > 2 * MESSAGE_LIMIT:
        raise OSError("workshop authority exceeds byte limit")
    await loop.sock_sendall(parent, wire)
    parent.shutdown(SHUT_WR)


class RoomRequestService:
    referral_routes = frozenset({decisions.Destination.WORKSHOP})
    supports_delegation = False
    requires_call_authority = True

    def __init__(self, executable, *, env, timeout=2):
        self.executable = os.fspath(executable)
        if not os.path.isabs(self.executable):
            raise ValueError("workshop executable must be configured by absolute path")
        self.env = dict(env)
        self.timeout = timeout

    async def _run(self, speak, method, authority, params, *, proofless=False):
        if authority is None:
            raise EffectDeferred("workshop call has no journal authority")
        # Looked at on every call and remembered nowhere: a kit installed later works from the next message on,
        # and a missing one costs no process at all.
        if not (os.path.isfile(self.executable) and os.access(self.executable, os.X_OK)):
            raise OSError("workshop CLI is not installed")
        request = {"version": speak, "method": method, "params": params}
        if not VALIDATORS[speak][0].is_valid(request):
            raise OSError("invalid workshop request")
        payload = json.dumps(request, ensure_ascii=False).encode("utf-8")
        if len(payload) > MESSAGE_LIMIT:
            raise OSError("workshop request exceeds byte limit")

        def proof():
            return {"version": speak, "method": method, **authority(method, params)}

        authority(method, params)
        try:
            if proofless:
                # Negotiation reads nothing and changes nothing, so the CLI answers it by itself.
                status, output = await capture(
                    (self.executable,), env=dict(self.env), timeout=self.timeout, max_output=MESSAGE_LIMIT,
                    input_bytes=payload,
                )
            else:
                parent, child = socketpair()
                with parent, child:
                    parent.setblocking(False)
                    status, output = await capture(
                        (self.executable,), env={**self.env, AUTHORITY_FD: str(child.fileno())},
                        timeout=self.timeout, max_output=MESSAGE_LIMIT, input_bytes=payload, child_socket=child,
                        exchange=lambda: _exchange_authority(parent, payload, proof),
                    )
            if status:
                raise OSError("workshop CLI failed")
            return json.loads(output.decode("utf-8"), object_pairs_hook=_unique_object)
        except (ValueError, RecursionError):
            raise OSError("invalid workshop CLI output") from None

    async def _call(self, method, authority, *, speak=VERSION, **params):
        document = await self._run(speak, method, authority, params)
        if (
            not isinstance(document, dict)
            or type(document.get("version")) is not int
            or document["version"] != speak
            or document.get("method") != method
            or not VALIDATORS[speak][1].is_valid(document)
            or "error" in document
        ):
            raise OSError("unsupported or unavailable workshop CLI response")
        return document["result"]

    async def negotiate(self, *, authority=None):
        """The version this CLI speaks for a new request: 2, or 1 when it refuses version 2.

        Any other outcome raises and the request does not start.
        """
        document = await self._run(VERSION_2, "version", authority, {}, proofless=True)
        if (
            isinstance(document, dict) and document.keys() == {"version", "method", "error"}
            and type(document["version"]) is int and document["version"] == VERSION
            and document["method"] == "version" and document["error"] == "unsupported_version"
        ):
            return VERSION
        if (
            isinstance(document, dict) and type(document.get("version")) is int
            and document["version"] == VERSION_2 and document.get("method") == "version"
            and "error" not in document and RESPONSE_2.is_valid(document) and document["result"] == SPOKEN
        ):
            return VERSION_2
        raise OSError("unsupported or unavailable workshop CLI response")

    async def discover(self, request, *, authority=None):
        result = await self._call("discover", authority, **_encode(request))
        if result is None:
            return None
        plan = _plan(result["plan"])
        return (
            _preparation(result["preparation"], request, plan),
            decisions.Selection(decisions.CandidateStatus.ELIGIBLE, plan),
            _progress(result["progress"]),
        )

    async def current(self, state, *, authority=None, version=VERSION):
        result = await self._call("current", authority, speak=version,
                                  request=_encode(state.request), plan=_encode(state.plan))
        plan = None if result["plan"] is None else _plan(result["plan"])
        selection = decisions.Selection(decisions.CandidateStatus(result["status"]), plan)
        if not selection.allows(state.plan):
            return selection, None
        return selection, _preparation(result["preparation"], state.request, state.plan)

    async def lookup(self, key, *, authority=None, version=VERSION, start_approved_at=None):
        extra = {"start_approved_at": start_approved_at} if version == VERSION_2 else {}
        try:
            return _receipt(await self._call("lookup", authority, speak=version, effect_key=key, **extra), key)
        except (OSError, TimeoutError) as exc:
            # The gate can retry this read. A failed read never establishes absence.
            raise EffectDeferred("workshop receipt lookup unavailable") from exc

    async def dispatch(self, key, effect, operation, *, prepared_revision, referral=None,
                       prepared_workshop_item=None, authority=None, version=VERSION, change=None,
                       expected_generation=None, start_approved_at=None):
        if key != _effect_key(operation, referral) or (referral is not None and referral != operation.plan.workshop):
            raise EffectDeferred("workshop effect did not match the recorded approval")
        try:
            # This read-only operation precedes every effect attempt. The CLI must
            # also validate the dispatch version before effect in its own process.
            await self._call("version", authority, speak=version)
        except (OSError, TimeoutError) as exc:
            raise EffectDeferred("workshop dispatch version unavailable") from exc
        wire = _encode(referral)
        params = {}
        if version == VERSION_2:
            if effect is decisions.Effect.REVOKE_REFERRALS:
                wire = {**wire, "expected_generation": expected_generation}
            params["change"] = change
            params["start_approved_at"] = start_approved_at
        result = await self._call(
            "dispatch", authority, speak=version, effect_key=key, effect=effect.value, approval=_encode(operation),
            referral=wire, prepared_revision=prepared_revision,
            prepared_workshop_item=_encode(prepared_workshop_item), **params,
        )
        return _receipt(result, key)
