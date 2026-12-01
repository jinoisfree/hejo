"""Version 2 proposals: what an employee may put in front of the owner, and how it is recorded.

An employee's tool hands the gate a draft (publish) or a revocation. The gate checks the
form, turns it into the same plan the approval buttons already carry, and keeps the exact
draft bytes in its own journal. Nothing here writes the owner's workshop or roster; that
happens only after the owner approves, through the CLI effect.
"""

import base64
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from . import room_request_approvals as decisions

SCHEMA_V2 = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "hejo-room-request-v2.json").read_text())
CHANGE_LIMIT = SCHEMA_V2["x-limits"]["change_bytes"]
# Same forms the workshop accepts for ids and content addresses.
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}")
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
_KINDS = ("guidebook", "tool")
_SHAPES = {
    "guidebook": {"id", "kind", "body"},
    "tool": {"id", "kind", "pack", "tool", "args"},
}
_REQUEST = {"id", "room_id", "thread_id", "employee_id"}
# A draft whose content is longer than this is not put in the approval text: its whole bytes
# are attached to the approval message instead.
TEXT_LIMIT = 2000


@dataclass(frozen=True)
class Proposal:
    kind: str                       # "referral" (publish and assign) or "revoke"
    request: decisions.Request
    plan: decisions.ReferralPlan
    progress: decisions.Progress
    record: dict                    # what the journal keeps next to the request state
    target: str | None = None       # employee whose assignment a revocation names


def digest(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def canonical(draft):
    """The draft as the bytes that are approved, published and addressed by digest."""
    return json.dumps(draft, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _id(value):
    return isinstance(value, str) and _ID.fullmatch(value) is not None


def _request(value):
    if not isinstance(value, dict) or set(value) != _REQUEST or not all(_text(item) for item in value.values()):
        return None
    return decisions.Request(value["id"], value["room_id"], value["thread_id"], value["employee_id"])


def _draft(value):
    """The approved bytes for a well-formed draft, else None."""
    if not isinstance(value, dict) or value.get("kind") not in _KINDS or set(value) != _SHAPES[value["kind"]]:
        return None
    if not _id(value["id"]):
        return None
    if value["kind"] == "guidebook":
        if not isinstance(value["body"], str):
            return None
    elif not (_id(value["pack"]) and _id(value["tool"]) and isinstance(value["args"], dict)):
        return None
    try:
        raw = canonical(value)
    except (TypeError, ValueError, RecursionError):
        return None
    return raw if len(raw) <= CHANGE_LIMIT else None


def _plan(step, capability, recipient, material):
    return decisions.ReferralPlan(step, capability, frozenset({
        decisions.Referral(decisions.Destination.WORKSHOP, recipient, frozenset({material})),
    }))


def parse(kind, payload):
    """A proposal for a well-formed payload, else None. Form only: scope and liveness are the gate's."""
    if not isinstance(payload, dict) or kind not in ("referral", "revoke"):
        return None
    request = _request(payload.get("request"))
    if request is None:
        return None
    if kind == "referral":
        if set(payload) != {"request", "change"}:
            return None
        raw = _draft(payload["change"])
        if raw is None:
            return None
        draft = payload["change"]
        material = decisions.MaterialRef(draft["id"], draft["kind"], digest(raw))
        recipient = decisions.Recipient(decisions.RecipientKind.EMPLOYEE, request.employee_id)
        record = {"kind": "referral", "digest": material.version,
                  "change": {"id": draft["id"], "kind": draft["kind"], "bytes_b64": base64.b64encode(raw).decode("ascii")}}
        reason = "직원이 " + ("가이드북" if draft["kind"] == "guidebook" else "도구") + " 제안을 보냈어요"
        step = draft["id"]
        return Proposal(kind, request, _plan(step, draft["kind"], recipient, material),
                        decisions.Progress((), frozenset({step}), reason), record)
    if set(payload) != {"request", "employee", "item", "expected_generation"}:
        return None
    item, generation, employee = payload["item"], payload["expected_generation"], payload["employee"]
    if (
        not _id(employee) or not isinstance(item, dict) or set(item) != {"id", "kind", "version"}
        or not _id(item["id"]) or item["kind"] not in _KINDS
        or not isinstance(item["version"], str) or _DIGEST.fullmatch(item["version"]) is None
        or type(generation) is not int or generation < 1
    ):
        return None
    material = decisions.MaterialRef(item["id"], item["kind"], item["version"])
    record = {"kind": "revoke", "expected_generation": generation, "employee": employee}
    step = "revoke-" + item["id"]
    return Proposal(kind, request, _plan(step, "revoke", decisions.Recipient(decisions.RecipientKind.EMPLOYEE, employee), material),
                    decisions.Progress((), frozenset({step}), "직원이 지급 회수를 제안했어요"), record, target=employee)


def recorded_change(record, referral):
    """The recorded draft as a dispatch field, only while its bytes still equal the one approved material.

    Raises ValueError otherwise. The caller must not dispatch then.
    """
    if not isinstance(record, dict) or record.get("kind") != "referral" or not isinstance(record.get("change"), dict):
        raise ValueError("no recorded draft")
    change = record["change"]
    refs = tuple(referral.materials) if referral is not None else ()
    try:
        raw = base64.b64decode(change["bytes_b64"], validate=True)
        shape = (change["id"], change["kind"]) if set(change) == {"id", "kind", "bytes_b64"} else None
    except (KeyError, TypeError, ValueError):
        raise ValueError("unreadable recorded draft") from None
    if (
        len(refs) != 1 or shape != (refs[0].id, refs[0].scope) or len(raw) > CHANGE_LIMIT
        or digest(raw) != refs[0].version or record.get("digest") != refs[0].version
    ):
        raise ValueError("recorded draft differs from the approved material")
    return dict(change)


def _content(record):
    """The draft and the text an owner reads in it: the body of a guidebook, the arguments of a tool."""
    item = json.loads(base64.b64decode(record["change"]["bytes_b64"]))
    return item, (item["body"] if item["kind"] == "guidebook" else json.dumps(item["args"], sort_keys=True, ensure_ascii=False))


def needs_attachment(record):
    return record["kind"] == "referral" and len(_content(record)[1]) > TEXT_LIMIT


def attachment(record):
    """(file name, the whole approved bytes) for a draft too long for the approval text."""
    return record["change"]["id"] + ".json", base64.b64decode(record["change"]["bytes_b64"])


def preview(record, plan):
    """Owner-facing lines about what the buttons would approve: the whole draft, or a pointer to its attachment."""
    ref, = next(iter(plan.referrals)).materials
    label = "가이드북" if ref.scope == "guidebook" else "도구"
    if record["kind"] == "revoke":
        return [f"회수 대상 직원 · {record['employee']}", f"항목 · {label} {ref.id} ({ref.version})",
                f"기대 세대 · {record['expected_generation']}"]
    item, text = _content(record)
    lines = [f"종류 · {label} {ref.id} ({ref.version})"]
    if item["kind"] == "tool":
        lines.append(f"도구 · {item['pack']}/{item['tool']}")
    if len(text) <= TEXT_LIMIT:
        return [*lines, "내용:" if item["kind"] == "guidebook" else "인자:", text]
    return [*lines, f"내용이 길어요(전체 {len(text)}자). 첨부 파일이 승인할 전체본이에요.", f"첨부 sha256 · {ref.version}"]
