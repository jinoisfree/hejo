"""Standalone double of the operating CLI in a temporary airport."""

import hashlib
import json
import os
from pathlib import Path
import socket
import sys


REVISION = "sample-readiness-1"
LEGACY_KIND = "legacy-v1"


def digest(content):
    return "sha256:" + hashlib.sha256(content).hexdigest()


def plan_for(kind):
    change = {"id": "sample-change", "scope": kind, "version": digest(b"approved")}
    if kind == LEGACY_KIND:
        change.update(scope="발행 승인본", version="sample-approved-1")
    return {
        "step_id": "sample-step", "capability": "sample-work",
        "referrals": [{
            "destination": "workshop", "recipient": {"kind": "room", "id": "sample-workshop"},
            "materials": [change],
        }],
    }


def receipt(status, *, usage=None):
    return {"status": status, "executor": None, "detail": "Fixture result" if usage else "", "usage": usage}


def preparation(request, referral, item, state, mode):
    delivered = any(entry["effect"] == "submit_referrals" for entry in state.values())
    delivery = None
    if delivered:
        assigned = {**item, "version": "sample-publication-older"} if mode == "old-publication" else item
        delivery = {"request": request, "referral": referral, "published": item, "assigned": assigned}
    return {
        "request": request, "item_available": delivered, "access_allowed": True,
        "revision": REVISION if delivered else None, "workshop_delivery": delivery,
    }


def respond(home, message):
    method, params = message["method"], message["params"]
    if message["version"] != 1:
        # A version 1 CLI refuses any other version before it looks at the method, and records nothing.
        return {"version": 1, "method": method, "error": "unsupported_version"}
    with (home / "workshop-calls").open("a") as calls:
        calls.write(json.dumps(message) + "\n")
    state_file = home / "workshop-effects"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    response = {"version": 1, "method": method}
    mode = (home / "workshop-mode").read_text()
    kind = (home / "workshop-kind").read_text()
    plan = plan_for(kind)
    referral, = plan["referrals"]
    scope = "검토 절차" if kind == LEGACY_KIND else kind
    item = {"id": "sample-item", "scope": scope, "version": "sample-publication-1"}
    if method == "version":
        assert params == {}
        if mode == "mismatch":
            response["version"] = 2
        elif mode == "unsupported":
            return {**response, "error": "unsupported_version"}
        elif mode == "duplicate-version":
            print('{"version": 2, "version": 1, "method": "version", "result": null}')
            return None
        result = None
    elif method == "discover":
        result = {
            "plan": plan, "preparation": preparation(params, referral, item, state, mode),
            "progress": {"prepared": [], "remaining": ["sample-step"], "blocked_reason": "Fixture needs an item"},
        }
    elif method == "current":
        assert params["plan"] == plan
        if mode == "current-unavailable" and (home / "workshop-lookup-started").exists():
            return {**response, "error": "unavailable"}
        check = preparation(params["request"], referral, item, state, mode)
        if mode == "wrong-origin":
            check["request"] = {**params["request"], "thread_id": "sample-other-thread"}
        result = {"status": "eligible", "plan": plan, "preparation": check}
    elif method == "lookup":
        (home / "workshop-lookup-started").touch()
        key = params["effect_key"]
        entry = state.get(key)
        found = None if entry is None else entry["receipt"]
        if entry is not None and entry["effect"] == mode:
            found = receipt("unknown")
        if mode == "wrong-method":
            response["method"] = "dispatch"
            found = receipt("unknown")
        result = {"effect_key": "sample-wrong-key" if mode == "mismatched-key" else key, "receipt": found}
    else:
        assert method == "dispatch"
        key, effect, approval = params["effect_key"], params["effect"], params["approval"]
        assert key not in state, "gate redispatched an effect that already happened"
        assert approval["plan"] == plan
        approved = referral["materials"][0]
        approved_version = approved["version"]
        if kind == LEGACY_KIND:
            approved_version = {"sample-approved-1": digest(b"approved")}[approved_version]
        candidate = b"changed" if mode == "changed-hash" else b"approved"
        allowed = mode != "revoked" and approval["request"]["employee_id"] == "alpha"
        if approved_version != digest(candidate) or not allowed:
            return {**response, "result": {"effect_key": key, "receipt": receipt("no_effect")}}
        usage = None
        if effect == "submit_referrals":
            assert approval["purpose"] == "referral" and approval["round"] == 1
            assert params["referral"] == referral
            observed = ["publish", "grant"]
        else:
            assert effect == "run_original"
            assert approval["purpose"] == "start_original" and approval["round"] == 2
            assert params["prepared_revision"] == REVISION and params["prepared_workshop_item"] == item
            observed = ["use"]
            usage = {"effect_key": key, "request": approval["request"], "item": item, "verified_result": True}
        found = receipt("done", usage=usage)
        state[key] = {"effect": effect, "observed": observed, "receipt": found}
        staging = state_file.with_suffix(".pending")
        staging.write_text(json.dumps(state))
        staging.replace(state_file)
        if mode == effect:
            return None
        result = {"effect_key": key, "receipt": found}
    return {**response, "result": result}


def authenticate(home, payload, message):
    mode = (home / "workshop-mode").read_text()
    method, params = message["method"], message["params"]
    with socket.socket(fileno=int(os.environ["HEJO_ROOM_REQUEST_AUTHORITY_FD"])) as channel:
        if method == "lookup" and mode == "wrong-channel":
            # stdout alone cannot finish the parent's authenticated exchange.
            return
        if method == "discover" and mode == "hold-discover":
            (home / "workshop-child-ready").touch()
            channel.recv(1)
            return
        if method == "lookup" and mode == "wrong-key-on-channel":
            payload = json.dumps({**message, "params": {"effect_key": "wrong-effect"}}).encode()
        channel.sendall(payload)
        channel.shutdown(socket.SHUT_WR)
        with channel.makefile("rb") as source:
            wire = source.read()
    proof = json.loads(wire)
    assert proof["version"] == 1 and proof["method"] == method
    if method == "discover":
        assert proof["request"] == params and proof["effect_key"] is None
    elif method == "current":
        assert proof["request"] == params["request"]
    elif method == "lookup":
        assert proof["effect_key"] == params["effect_key"]
    elif method == "dispatch":
        assert all(proof[field] == params[field] for field in params)
    with (home / "workshop-authorities").open("a") as trace:
        trace.write(json.dumps(proof) + "\n")


if __name__ == "__main__":
    home = Path(os.environ["HERMES_HOME"])
    payload = sys.stdin.buffer.read()
    message = json.loads(payload)
    if message["version"] == 1:
        authenticate(home, payload, message)
    response = respond(home, message)
    if response is not None:
        print(json.dumps(response))
