"""Standalone double of a version 2 operating CLI in a temporary airport.

It speaks version 2 and, like the real CLI, still serves version 1 requests with the version 1
double that sits next to it. Everything it receives and sends is validated against the version 2
schema and written down so the tests can check it again independently.
"""

import base64
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import socket
import sys

from jsonschema import Draft202012Validator

import room_workshop_fixture as v1

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / "hejo-room-request-v2.json").read_text())
REQUEST = Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/request"})
RESPONSE = Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/response"})
AUTHORITY = "HEJO_ROOM_REQUEST_AUTHORITY_FD"
REVISION = "v2-readiness-1"


def note(home, name, value):
    with (home / name).open("a") as trace:
        trace.write(json.dumps(value) + "\n")


def digest(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def receipt(status, detail=""):
    return {"status": status, "executor": None, "detail": detail, "usage": None}


def load(home, name):
    path = home / name
    return json.loads(path.read_text()) if path.exists() else {}


def store(home, name, value):
    staging = home / (name + ".pending")
    staging.write_text(json.dumps(value))
    staging.replace(home / name)


def negotiate(home, mode):
    reply = {"version": 2, "method": "version"}
    if mode == "negotiate-unavailable":
        return {**reply, "error": "unavailable"}
    if mode == "negotiate-wrong-set":
        return {**reply, "result": {"versions": [2]}}
    if mode == "negotiate-garbage":
        print("not json")
        return None
    if mode == "negotiate-hold":
        import time
        time.sleep(30)
        return None
    return {**reply, "result": {"versions": [1, 2]}}


def respond(home, message):
    method, params = message["method"], message["params"]
    mode = (home / "workshop-mode").read_text()
    response = {"version": 2, "method": method}
    effects, grants = load(home, "workshop2-effects"), load(home, "workshop2-grants")
    if method == "version":
        if AUTHORITY not in os.environ:
            return negotiate(home, mode)   # negotiation carries no authority channel
        return {**response, "result": {"versions": [1, 2]}}
    assert method != "discover", "a version 2 request never starts from discovery"
    if method == "current":
        if mode == "forbidden":
            return {**response, "result": {"status": "forbidden", "plan": None, "preparation": None}}
        if mode == "current-unavailable":
            return {**response, "error": "unavailable"}
        plan = params["plan"]
        referral = plan["referrals"][0]
        item = referral["materials"][0]
        delivered = any(entry["kind"] == "submit_referrals" and entry["approval"]["request"]["id"] == params["request"]["id"]
                        for entry in effects.values())
        preparation = None
        if delivered:
            # The publication and the employee's assignment, observed after the effect.
            preparation = {"request": params["request"], "item_available": True, "access_allowed": True,
                           "revision": REVISION, "workshop_delivery": {
                               "request": params["request"], "referral": referral, "published": item, "assigned": item}}
        return {**response, "result": {"status": "eligible", "plan": plan, "preparation": preparation}}
    if method == "lookup":
        key = params["effect_key"]
        entry = effects.get(key)
        if entry is not None:
            assert params["start_approved_at"] == entry.get("start_approved_at"), "the approval time changed between calls"
        if entry is not None and entry["receipt"]["status"] == "unknown" and entry.get("start_approved_at") and (
                home / "workshop2-now").exists():
            # The unbound start expires fifteen minutes after its approval, by the clock the test sets.
            now = datetime.fromisoformat((home / "workshop2-now").read_text().strip())
            if now >= datetime.fromisoformat(entry["start_approved_at"]) + timedelta(minutes=15):
                entry["receipt"] = receipt("no_effect", "guidebook_start_unbound")
                store(home, "workshop2-effects", effects)
        if entry is not None and entry["receipt"]["status"] == "unknown" and (home / "workshop2-no-effect").exists():
            entry["receipt"] = receipt("no_effect", "guidebook_start_unbound")
            store(home, "workshop2-effects", effects)
        if entry is not None and entry["receipt"]["status"] == "unknown" and (home / "workshop2-read-done").exists():
            entry["receipt"] = {**receipt("done", "original work done"), "usage": entry["usage"]}
            store(home, "workshop2-effects", effects)
        found = None if entry is None else entry["receipt"]
        if entry is not None and mode == "lost-" + entry["kind"]:
            found = receipt("unknown")
        return {**response, "result": {"effect_key": key, "receipt": found}}
    assert method == "dispatch"
    key, effect, referral = params["effect_key"], params["effect"], params["referral"]
    assert key not in effects, "gate redispatched an effect that already happened"
    item = params["approval"]["plan"]["referrals"][0]["materials"][0]
    if effect == "run_original":
        assert params["approval"]["purpose"] == "start_original" and params["approval"]["round"] == 2
        assert referral is None and params["change"] is None
        assert datetime.fromisoformat(params["start_approved_at"]).tzinfo is not None
        assert params["prepared_revision"] == REVISION and params["prepared_workshop_item"] == item
        usage = {"effect_key": key, "request": params["approval"]["request"], "item": item, "verified_result": True}
        found = {**receipt("done", "original work done"), "usage": usage}
        if mode == "reading":
            # The approved guidebook is waiting for its first read; the CLI says so with an unknown receipt.
            effects[key] = {"kind": "run_original", "receipt": receipt("unknown"), "usage": usage, "approval": params["approval"],
                            "start_approved_at": params["start_approved_at"]}
            store(home, "workshop2-effects", effects)
            return {**response, "result": {"effect_key": key, "receipt": receipt("unknown")}}
        effects[key] = {"kind": "run_original", "receipt": found, "approval": params["approval"],
                        "start_approved_at": params["start_approved_at"]}
        store(home, "workshop2-effects", effects)
        if mode == "lost-run_original":
            return None
        return {**response, "result": {"effect_key": key, "receipt": found}}
    employee = referral["recipient"]["id"] if effect == "revoke_referrals" else params["approval"]["request"]["employee_id"]
    slot = f"{employee}/{item['id']}"
    if effect == "submit_referrals":
        assert params["approval"]["purpose"] == "referral" and params["referral"]["recipient"]["id"] == employee
        raw = base64.b64decode(params["change"]["bytes_b64"], validate=True)
        assert digest(raw) == item["version"], "approved bytes do not hold the approved digest"
        assert (params["change"]["id"], params["change"]["kind"]) == (item["id"], item["scope"])
        published = load(home, "workshop2-published")
        published[item["version"]] = raw.decode()
        store(home, "workshop2-published", published)
        grants[slot] = {"generation": grants.get(slot, {"generation": 0})["generation"] + 1, "version": item["version"], "active": True}
        found = receipt("done", "published and assigned")
        kind = "submit_referrals"
    else:
        assert effect == "revoke_referrals" and params["approval"]["purpose"] == "revoke" and params["change"] is None
        current = grants.get(slot)
        if current is None or not current["active"] or current["generation"] != referral["expected_generation"]:
            return {**response, "result": {"effect_key": key, "receipt": receipt("no_effect")}}
        grants[slot] = {**current, "generation": current["generation"] + 1, "active": False}
        found = receipt("done", "revoked")
        kind = "revoke_referrals"
    effects[key] = {"kind": kind, "receipt": found, "approval": params["approval"]}
    store(home, "workshop2-grants", grants)
    store(home, "workshop2-effects", effects)
    if mode == "lost-" + kind:
        return None
    return {**response, "result": {"effect_key": key, "receipt": found}}


def authenticate(home, payload, message):
    method, params = message["method"], message["params"]
    with socket.socket(fileno=int(os.environ[AUTHORITY])) as channel:
        channel.sendall(payload)
        channel.shutdown(socket.SHUT_WR)
        with channel.makefile("rb") as source:
            wire = source.read()
    proof = json.loads(wire)
    assert proof["version"] == 2 and proof["method"] == method
    if method == "current":
        assert proof["request"] == params["request"]
    elif method == "lookup":
        assert proof["effect_key"] == params["effect_key"] and proof["start_approved_at"] == params["start_approved_at"]
    elif method == "dispatch":
        assert all(proof[field] == params[field] for field in params)
        assert proof["change"] == params["change"]
    note(home, "workshop-authorities", proof)


if __name__ == "__main__":
    home = Path(os.environ["HERMES_HOME"])
    payload = sys.stdin.buffer.read()
    message = json.loads(payload)
    if message["version"] == 1:
        if AUTHORITY in os.environ:
            v1.authenticate(home, payload, message)
        response = v1.respond(home, message)
        if response is not None:
            print(json.dumps(response))
        raise SystemExit(0)
    assert message["version"] == 2
    if not REQUEST.is_valid(message):
        note(home, "workshop2-violations", {"request": message})
        raise SystemExit(1)
    note(home, "workshop2-calls", message)
    if AUTHORITY in os.environ:
        authenticate(home, payload, message)
    response = respond(home, message)
    if response is not None:
        note(home, "workshop2-responses", response)
        if not RESPONSE.is_valid(response) and not (home / "workshop-mode").read_text().startswith("negotiate-"):
            note(home, "workshop2-violations", {"response": response})
        print(json.dumps(response))
