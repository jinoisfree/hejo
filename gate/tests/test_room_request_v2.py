"""Room request version 2: negotiation, proposals, publication, revocation, version 1 compatibility.

Level 2: the real gate talks to doubles of the operating CLI over its real subprocess channel.
Expected values come from the handoff and the version 2 schema file, written out here by hand; no
product function builds them. A version 1 double and a version 2 double are installed in turn.
"""

import asyncio
import base64
import contextvars
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import sys
import uuid

from aiohttp import ClientSession
from jsonschema import Draft202012Validator
import pytest

from gate import room_request_service
from gate.tests.test_room_request_flow import click, connect_owner, receive, send_request, until
from gate.tests.test_room_request_service import trace, workshop_adapter, workshop_gate  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
V1_FILE = ROOT / "schemas" / "hejo-room-request-v1.json"
V2_FILE = ROOT / "schemas" / "hejo-room-request-v2.json"
V1_SHA = "9580b0c1783c758e5a26d5cbb77b9f2c13841f16df773637fb3976d7350449b3"
V2 = json.loads(V2_FILE.read_text())
REQUEST_2 = Draft202012Validator({"$defs": V2["$defs"], "$ref": "#/$defs/request"})
RESPONSE_2 = Draft202012Validator({"$defs": V2["$defs"], "$ref": "#/$defs/response"})
LIMIT = 65536
GUIDE = {"id": "guide-1", "kind": "guidebook", "body": "손님 응대 순서\n1. 인사\n2. 확인"}
TOOL = {"id": "tool-1", "kind": "tool", "pack": "pack-a", "tool": "lookup", "args": {"name": "sample"}}


def canon(draft):
    return json.dumps(draft, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def digest(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


# --- doubles -----------------------------------------------------------------------------------------------------

@pytest.fixture
def install_cli(airport):
    def install(version, mode="compatible", kind="guidebook"):
        executable = airport / "bin" / "hermes-room-request"
        executable.parent.mkdir(exist_ok=True)
        fixtures = Path(__file__).parent
        if version == 1:
            script = airport / "sample-workshop.py"
            script.write_bytes((fixtures / "room_workshop_fixture.py").read_bytes())
        else:
            folder = airport / "double2"
            folder.mkdir(exist_ok=True)
            shutil.copy(fixtures / "room_workshop_fixture.py", folder)
            shutil.copy(fixtures / "room_workshop_v2_fixture.py", folder)
            shutil.copy(V2_FILE, folder)
            script = folder / "room_workshop_v2_fixture.py"
        executable.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(script))}\n")
        executable.chmod(0o700)
        (airport / "workshop-mode").write_text(mode)
        (airport / "workshop-kind").write_text("tool")
        return executable
    return install


def lines(airport, name):
    path = airport / name
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


class Turns:
    """Stands in for the agent turn: it runs inside the gate's delivery of an owner message."""

    def __init__(self, gate):
        self.gate = gate
        self.script = None
        self.seen = []
        self.events = []
        self.deferred = []          # contexts of turns that stay busy until the test ends them
        self.hold_next = False
        self.outcome = None
        self.done = asyncio.Event()
        gate.set_message_handler(self.handle)

    def arm(self, script):
        self.script, self.outcome = script, None
        self.done.clear()

    async def handle(self, event):
        source = event.source
        origin = {"id": source.message_id, "room_id": source.chat_id[5:] if source.chat_id.startswith("room:") else None,
                  "thread_id": source.thread_id, "employee_id": source.profile}
        self.seen.append((self.gate.current_delivery(), origin))
        self.events.append(event)
        if self.script is not None:
            script, self.script = self.script, None
            self.outcome = await script(origin)
            self.done.set()
        if self.hold_next:
            # This turn goes on: the hook that ends it has not run yet.
            self.hold_next = False
            self.deferred.append(contextvars.copy_context())
        else:
            await self.gate.room_turn_finished()      # what the end-of-turn hook does

    async def end_held(self):
        """Run the end-of-turn hook inside the context of the oldest held turn."""
        context = self.deferred.pop(0)
        return await asyncio.create_task(self.gate.room_turn_finished(), context=context)

    async def wait(self):
        async with asyncio.timeout(5):
            await self.done.wait()
        return self.outcome


async def start(session, gate):
    owner, welcome = await connect_owner(session, gate)
    await owner.send_json({"v": 1, "type": "room_save", "title": "작업 방", "members": ["alpha", "beta"], "lead": "alpha"})
    room = (await receive(owner, lambda frame: frame["type"] == "room"))["room"]["id"]
    return owner, room, str(uuid.uuid4())


def snapshot(gate):
    return json.dumps(gate.journal.records, sort_keys=True)


def entry_of(gate, origin):
    return gate.room_requests._latest(origin)


def propose(kind, payload):
    return lambda gate: (lambda origin: gate.propose_room_request(kind, payload(origin)))


def referral_payload(draft):
    return lambda origin: {"request": origin, "change": draft}


def revoke_payload(employee="beta", item_id="guide-1", version=None, generation=1):
    version = version or digest(canon(GUIDE))
    return lambda origin: {"request": origin, "employee": employee, "expected_generation": generation,
                           "item": {"id": item_id, "kind": "guidebook", "version": version}}


async def deliver(owner, room, thread, turns, gate, script):
    turns.arm(script)
    message = await send_request(owner, room, thread)
    return message["msg_id"], await turns.wait()


async def offered(gate, owner, room, thread, turns, kind, payload):
    origin, outcome = await deliver(owner, room, thread, turns, gate, propose(kind, payload)(gate))
    assert outcome == "offered"
    question = await receive(owner, lambda frame: bool(frame.get("buttons")))
    return origin, question


# --- AC-V4-01 negotiation -------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_a_new_request_negotiates_version_2_and_records_it(airport, workshop_gate, install_cli):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        calls = lines(airport, "workshop2-calls")
        assert calls[0] == {"version": 2, "method": "version", "params": {}}
        assert [call["method"] for call in calls] == ["version", "current"]    # never discover
        assert entry_of(workshop_gate, origin)["version"] == 2
        await until(lambda: not workshop_gate.room_requests._discoveries)
        assert [call["method"] for call in lines(airport, "workshop2-calls")] == ["version", "current"]
        assert (question["room"], question["thread"]) == (room, thread)
        # The answer is remembered for the request: one negotiation for the whole request.
        assert sum(call["method"] == "version" for call in lines(airport, "workshop2-calls")) == 1


@pytest.mark.asyncio
async def test_a_version_1_cli_refusal_selects_version_1_and_nothing_else_is_version_2(
    airport, workshop_gate, install_cli, monkeypatch,
):
    install_cli(1)
    sent = []
    capture = room_request_service.capture

    async def observe(argv, **kwargs):
        sent.append(json.loads(kwargs["input_bytes"]))
        return await capture(argv, **kwargs)

    monkeypatch.setattr(room_request_service, "capture", observe)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, outcome = await deliver(owner, room, thread, turns, workshop_gate,
                                        propose("referral", referral_payload(GUIDE))(workshop_gate))
        assert outcome == "unavailable"
        first = await receive(owner, lambda frame: bool(frame.get("buttons")))     # version 1 discovery still offers
        await click(owner, first)
        second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
        await click(owner, second)
        await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
    spoken = [(call["version"], call["method"]) for call in sent]
    assert spoken[0] == (2, "version")
    assert all(version == 1 for version, _ in spoken[1:]) and (1, "discover") in spoken
    assert "version" not in entry_of(workshop_gate, origin)
    assert not (airport / "workshop2-calls").exists()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["negotiate-unavailable", "negotiate-wrong-set", "negotiate-garbage", "missing"])
async def test_any_other_negotiation_outcome_starts_no_request(airport, workshop_gate, install_cli, mode):
    if mode != "missing":
        install_cli(2, mode)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        before = snapshot(workshop_gate)
        origin, outcome = await deliver(owner, room, thread, turns, workshop_gate,
                                        propose("referral", referral_payload(GUIDE))(workshop_gate))
        await until(lambda: not workshop_gate.room_requests._discoveries)
        assert outcome == "unavailable"
        assert entry_of(workshop_gate, origin) is None
        assert not any(row.get("buttons") for row in workshop_gate.journal.records)
        assert not any(call["method"] not in ("version",) for call in lines(airport, "workshop2-calls"))
        assert not (airport / "workshop2-effects").exists()
        assert [row for row in workshop_gate.journal.records if row.get("role") != "owner"] == [
            row for row in json.loads(before) if row.get("role") != "owner"]


@pytest.mark.asyncio
async def test_an_existing_version_1_entry_finishes_as_version_1_after_the_cli_learns_version_2(
    airport, workshop_gate, install_cli,
):
    install_cli(1)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin = (await send_request(owner, room, thread))["msg_id"]
        first = await receive(owner, lambda frame: bool(frame.get("buttons")))
        assert "version" not in entry_of(workshop_gate, origin)
        install_cli(2)                                  # the CLI now also speaks version 2 (and still serves version 1)
        await click(owner, first)
        second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
        await click(owner, second)
        await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
        assert not (airport / "workshop2-calls").exists()             # no version 2 request after the entry began
        assert all(call["version"] == 1 for call in trace(airport, "calls"))


# --- AC-V4-02 proposal door --------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_an_offer_records_draft_bytes_and_digest_and_asks_in_the_original_thread(airport, workshop_gate, install_cli):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        raw = json.dumps(GUIDE, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        expected = "sha256:" + hashlib.sha256(raw).hexdigest()
        entry = entry_of(workshop_gate, origin)
        assert entry["proposal"] == {"kind": "referral", "digest": expected, "change": {
            "id": "guide-1", "kind": "guidebook", "bytes_b64": base64.b64encode(raw).decode()}}
        material, = entry["state"]["plan"]["referrals"][0]["materials"]
        assert material == {"id": "guide-1", "scope": "guidebook", "version": expected}
        assert entry["state"]["phase"] == "awaiting_referral_approval" and entry["state"]["request"] == turns.seen[-1][1]
        assert (question["room"], question["thread"]) == (room, thread)
        assert [button["label"] for button in question["buttons"]] == ["승인", "거절"]
        assert "손님 응대 순서" in question["text"] and expected in question["text"]
        assert "_meta" not in question


TEXT_LIMIT = 2000


def with_body(length):
    return {"id": "guide-1", "kind": "guidebook", "body": "가" * length}


def attachments(gate):
    """(descriptor, registration) for every attachment the gate recorded on a message."""
    return [(row["files"], row["_meta"]["files"]) for row in gate.journal.records if row.get("files")]


@pytest.mark.asyncio
async def test_a_draft_above_the_text_limit_is_attached_whole_and_its_hash_is_the_approved_version(
    airport, workshop_gate, install_cli,
):
    install_cli(2)
    turns = Turns(workshop_gate)
    draft = {"id": "guide-1", "kind": "guidebook", "body": "앞" * TEXT_LIMIT + "끝에 있는 문장"}
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(draft))
        raw = canon(draft)
        (shown, registered), = attachments(workshop_gate)
        assert len(shown) == 1 and len(registered) == 1 and question["files"] == shown
        path, mime = workshop_gate.files.registered("alpha", shown[0]["file_id"])
        assert path.read_bytes() == raw and mime == "application/json" and shown[0]["size"] == len(raw)
        assert digest(path.read_bytes()) == digest(raw)
        material, = entry_of(workshop_gate, origin)["state"]["plan"]["referrals"][0]["materials"]
        assert digest(path.read_bytes()) == material["version"]
        assert "첨부 파일이 승인할 전체본" in question["text"] and material["version"] in question["text"]
        assert "끝에 있는 문장" not in question["text"]
        assert (question["room"], question["thread"]) == (room, thread)
        await click(owner, question)
        await until(lambda: any(c["method"] == "dispatch" for c in lines(airport, "workshop2-calls")))
        dispatch, = [c["params"] for c in lines(airport, "workshop2-calls") if c["method"] == "dispatch"]
        assert base64.b64decode(dispatch["change"]["bytes_b64"]) == path.read_bytes()      # approved = shown = published


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["guidebook", "tool"])
async def test_a_draft_within_the_text_limit_is_in_the_text_and_has_no_attachment(airport, workshop_gate, install_cli, kind):
    install_cli(2)
    turns = Turns(workshop_gate)
    if kind == "guidebook":
        draft = with_body(TEXT_LIMIT)                                  # exactly at the limit stays in the text
        shown = draft["body"]
    else:
        draft = {**TOOL, "args": {"note": "나" * 100}}
        shown = json.dumps(draft["args"], sort_keys=True, ensure_ascii=False)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(draft))
        assert attachments(workshop_gate) == [] and question["files"] == []
        assert shown in question["text"] and digest(canon(draft)) in question["text"]
        assert not (airport / "shared/hejo/files/.pending").exists() or not list((airport / "shared/hejo/files/.pending").rglob("*.json"))


@pytest.mark.asyncio
async def test_a_refused_long_proposal_leaves_no_attachment_behind(airport, workshop_gate, install_cli):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)

        async def twice(origin):
            first = await workshop_gate.propose_room_request("referral", {"request": origin, "change": with_body(TEXT_LIMIT + 1)})
            second = await workshop_gate.propose_room_request("referral", {"request": origin, "change": with_body(TEXT_LIMIT + 5)})
            return first, second

        origin, outcome = await deliver(owner, room, thread, turns, workshop_gate, twice)
        assert outcome == ("offered", "denied")
        assert len(attachments(workshop_gate)) == 1
        stored = [p for p in (airport / "shared/hejo/files").rglob("*") if p.is_file()]
        assert len(stored) == 1                       # the refused proposal's staged copy was removed


@pytest.mark.asyncio
async def test_a_forbidden_long_proposal_stages_nothing(airport, workshop_gate, install_cli):
    install_cli(2, "forbidden")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, outcome = await deliver(owner, room, thread, turns, workshop_gate,
                                        propose("referral", referral_payload(with_body(TEXT_LIMIT + 1)))(workshop_gate))
        assert outcome == "denied" and attachments(workshop_gate) == []
        assert not [p for p in (airport / "shared/hejo/files").rglob("*") if p.is_file()]


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", [
    "other-employee", "other-thread", "other-message", "other-room", "bad-request-keys", "unknown-kind",
    "outside-delivery", "not-a-dict", "past-delivery",
])
async def test_a_proposal_that_is_not_the_current_delivery_is_denied_and_writes_nothing(
    airport, workshop_gate, install_cli, fault,
):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        old = {}

        async def remember(origin):
            old.update(origin)
            return "seen"

        await deliver(owner, room, thread, turns, workshop_gate, remember)

        async def attempt(origin):
            kind, request = "referral", dict(origin)
            if fault == "other-employee":
                request["employee_id"] = "beta"
            elif fault == "other-thread":
                request["thread_id"] = "another-thread"
            elif fault == "other-message":
                request["id"] = "another-message"
            elif fault == "other-room":
                request["room_id"] = "another-room"
            elif fault == "bad-request-keys":
                request["extra"] = "x"
            elif fault == "past-delivery":
                request = dict(old)                      # the earlier owner message, not the one being delivered
            payload = {"request": request, "change": GUIDE}
            if fault == "unknown-kind":
                kind = "publish"
            if fault == "not-a-dict":
                payload = "referral"
            return await workshop_gate.propose_room_request(kind, payload)

        await until(lambda: not workshop_gate.room_requests._discoveries)
        before = snapshot(workshop_gate)
        calls_before = len(lines(airport, "workshop2-calls"))
        if fault == "outside-delivery":
            assert workshop_gate.current_delivery() is None
            outcome = await workshop_gate.propose_room_request("referral", {"request": old, "change": GUIDE})
            await send_request(owner, room, thread)
        else:
            turns.arm(attempt)
            await send_request(owner, room, thread)
            outcome = await turns.wait()
        await until(lambda: not workshop_gate.room_requests._discoveries)
        assert outcome == "denied"
        assert not [row for row in workshop_gate.journal.records if row.get("buttons")]
        assert all("room_request_v1" not in row.get("_meta", {}) for row in workshop_gate.journal.records)
        # Only the version question for the new owner message itself; the denied proposal asked nothing.
        assert {call["method"] for call in lines(airport, "workshop2-calls")[calls_before:]} <= {"version"}
        assert not (airport / "workshop2-effects").exists()
        assert [row for row in workshop_gate.journal.records if row.get("role") != "owner"] == [
            row for row in json.loads(before) if row.get("role") != "owner"]


@pytest.mark.asyncio
async def test_one_active_proposal_per_original_message(airport, workshop_gate, install_cli):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)

        async def twice(origin):
            first = await workshop_gate.propose_room_request("referral", {"request": origin, "change": GUIDE})
            during = snapshot(workshop_gate)
            second = await workshop_gate.propose_room_request("referral", {"request": origin, "change": TOOL})
            return first, second, during == snapshot(workshop_gate)

        origin, outcome = await deliver(owner, room, thread, turns, workshop_gate, twice)
        assert outcome == ("offered", "denied", True)
        assert sum(bool(row.get("buttons")) for row in workshop_gate.journal.records) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,answer", [("forbidden", "denied"), ("current-unavailable", "unavailable")])
async def test_the_cli_can_refuse_or_be_unavailable_for_the_plan(airport, workshop_gate, install_cli, mode, answer):
    install_cli(2, mode)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, outcome = await deliver(owner, room, thread, turns, workshop_gate,
                                        propose("referral", referral_payload(GUIDE))(workshop_gate))
        assert outcome == answer
        assert entry_of(workshop_gate, origin) is None
        assert not any(row.get("buttons") for row in workshop_gate.journal.records)


# --- AC-V4-03 draft form -------------------------------------------------------------------------------------------

def padded(size):
    body = ""
    base = len(canon({"id": "guide-1", "kind": "guidebook", "body": body}))
    return {"id": "guide-1", "kind": "guidebook", "body": "x" * (size - base)}


GOOD = [("guidebook", GUIDE), ("tool", TOOL), ("exactly-at-the-limit", padded(LIMIT))]
BAD = [
    ("extra-key", {**GUIDE, "title": "t"}), ("missing-body", {"id": "guide-1", "kind": "guidebook"}),
    ("other-kind", {"id": "x-1", "kind": "script", "body": "b"}), ("tool-missing-args", {k: v for k, v in TOOL.items() if k != "args"}),
    ("tool-extra-key", {**TOOL, "extra": 1}), ("bad-id", {**GUIDE, "id": "-bad"}), ("empty-id", {**GUIDE, "id": ""}),
    ("long-id", {**GUIDE, "id": "a" * 121}), ("body-not-text", {**GUIDE, "body": 5}), ("args-not-object", {**TOOL, "args": []}),
    ("bad-pack", {**TOOL, "pack": "a b"}), ("over-the-limit", padded(LIMIT + 1)), ("not-an-object", ["guide-1"]),
    ("lone-surrogate", {**GUIDE, "body": "\ud800"}),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("name,draft", GOOD, ids=[name for name, _ in GOOD])
async def test_a_well_formed_draft_is_recorded_as_its_canonical_bytes(airport, workshop_gate, install_cli, name, draft):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, _ = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(draft))
        entry = entry_of(workshop_gate, origin)
        raw = base64.b64decode(entry["proposal"]["change"]["bytes_b64"])
        assert raw == json.dumps(draft, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        assert len(raw) <= LIMIT
        material, = entry["state"]["plan"]["referrals"][0]["materials"]
        assert material["version"] == "sha256:" + hashlib.sha256(raw).hexdigest() == entry["proposal"]["digest"]
        assert (material["id"], material["scope"]) == (draft["id"], draft["kind"])


@pytest.mark.asyncio
@pytest.mark.parametrize("name,draft", BAD, ids=[name for name, _ in BAD])
async def test_a_malformed_or_oversized_draft_is_denied_and_writes_nothing(airport, workshop_gate, install_cli, name, draft):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, outcome = await deliver(owner, room, thread, turns, workshop_gate,
                                        propose("referral", referral_payload(draft))(workshop_gate))
        assert outcome == "denied"
        assert entry_of(workshop_gate, origin) is None
        assert not any(row.get("buttons") for row in workshop_gate.journal.records)
        assert not (airport / "workshop2-calls").exists()


# --- AC-V4-04 publish and assign ---------------------------------------------------------------------------------

@pytest.mark.asyncio
@pytest.mark.parametrize("draft", [GUIDE, TOOL], ids=["guidebook", "tool"])
async def test_approval_dispatches_the_recorded_bytes_then_asks_to_start_in_the_same_thread(airport, workshop_gate, install_cli, draft):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(draft))
        await click(owner, question)
        second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != question["msg_id"])
        assert (second["room"], second["thread"]) == (room, thread) and "원래 업무를 시작할까요?" in second["text"]
        raw = json.dumps(draft, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        version = "sha256:" + hashlib.sha256(raw).hexdigest()
        calls = [c for c in lines(airport, "workshop2-calls") if c["method"] == "dispatch"]
        dispatch, = [c["params"] for c in calls]
        assert dispatch["effect"] == "submit_referrals" and dispatch["approval"]["purpose"] == "referral"
        assert base64.b64decode(dispatch["change"]["bytes_b64"]) == raw
        assert (dispatch["change"]["id"], dispatch["change"]["kind"]) == (draft["id"], draft["kind"])
        assert dispatch["approval"]["plan"]["referrals"][0]["materials"][0]["version"] == version
        assert dispatch["referral"]["recipient"] == {"kind": "employee", "id": "alpha"}
        assert dispatch["prepared_revision"] is None and dispatch["prepared_workshop_item"] is None
        assert json.loads((airport / "workshop2-grants").read_text()) == {
            f"alpha/{draft['id']}": {"generation": 1, "version": version, "active": True}}
        # Publication is not the end: the original work waits for its own approval.
        await asyncio.sleep(0.3)
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "awaiting_start_approval"
        assert [c for c in lines(airport, "workshop2-calls") if c["params"].get("effect") == "run_original"] == []
        assert sum(bool(row.get("buttons")) for row in workshop_gate.journal.records) == 2
        await click(owner, second)
        report = await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
        assert (report["room"], report["thread"]) == (room, thread)
        runs = [c["params"] for c in lines(airport, "workshop2-calls") if c["params"].get("effect") == "run_original"]
        assert len(runs) == 1
        item = {"id": draft["id"], "scope": draft["kind"], "version": version}
        assert runs[0]["approval"]["purpose"] == "start_original" and runs[0]["approval"]["round"] == 2
        assert runs[0]["prepared_workshop_item"] == item and runs[0]["referral"] is None and runs[0]["change"] is None
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "finished"
        await workshop_gate.room_requests.recover()
        assert len([c for c in lines(airport, "workshop2-calls") if c["method"] == "dispatch"]) == 2
        assert sum("원래 업무가 완료" in row.get("text", "") for row in workshop_gate.journal.records) == 1
        assert not (airport / "workshop2-violations").exists()


@pytest.mark.asyncio
async def test_declining_the_start_question_runs_no_original_work(airport, workshop_gate, install_cli):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        await click(owner, question)
        second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != question["msg_id"])
        await click(owner, second, "거절")
        await until(lambda: entry_of(workshop_gate, origin)["state"]["phase"] == "start_declined")
        assert [c for c in lines(airport, "workshop2-calls") if c["params"].get("effect") == "run_original"] == []


@pytest.mark.asyncio
async def test_bytes_that_no_longer_hold_the_approved_digest_are_never_dispatched(airport, workshop_gate, install_cli):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        entry = entry_of(workshop_gate, origin)
        changed = canon({**GUIDE, "body": "다른 내용"})
        entry["proposal"]["change"]["bytes_b64"] = base64.b64encode(changed).decode()    # the record is corrupted
        await click(owner, question)
        await until(lambda: entry_of(workshop_gate, origin)["job"] == "submit_referrals" and not workshop_gate.room_requests._drivers)
        await workshop_gate.room_requests.recover()
        await until(lambda: not workshop_gate.room_requests._drivers)
        assert all(call["method"] != "dispatch" for call in lines(airport, "workshop2-calls"))
        assert not (airport / "workshop2-effects").exists() and not (airport / "workshop2-grants").exists()
        assert not any("마쳤어요" in row.get("text", "") for row in workshop_gate.journal.records)


@pytest.mark.asyncio
@pytest.mark.parametrize("effect", ["submit", "run_original", "revoke"])
async def test_a_lost_response_is_resolved_with_the_same_key_after_a_restart(airport, registered, install_cli, monkeypatch, effect):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    install_cli(2, {"submit": "lost-submit_referrals", "run_original": "lost-run_original", "revoke": "lost-revoke_referrals"}[effect])
    gate = workshop_adapter()
    assert await gate.connect()
    turns = Turns(gate)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, room, thread = await start(session, gate)
            if effect == "revoke":
                (airport / "workshop2-grants").write_text(json.dumps(
                    {"beta/guide-1": {"generation": 1, "version": digest(canon(GUIDE)), "active": True}}))
                origin, question = await offered(gate, owner, room, thread, turns, "revoke", revoke_payload())
            else:
                origin, question = await offered(gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
            await click(owner, question)
            if effect == "run_original":
                second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != question["msg_id"])
                await click(owner, second)
            await receive(owner, lambda frame: "기존 실행 결과를 확인 중" in frame.get("text", ""))
            key = entry_of(gate, origin)["effect_key"]
            assert entry_of(gate, origin)["state"]["phase"] == "awaiting_outcome"
            await gate.disconnect()
            (airport / "workshop-mode").write_text("compatible")
            gate = workshop_adapter()
            assert await gate.connect()
            await gate._room_request_recovery
            final = {"submit": "awaiting_start_approval", "run_original": "finished", "revoke": "finished"}[effect]
            await until(lambda: entry_of(gate, origin)["state"]["phase"] == final)
            await gate.room_requests.recover()
            dispatches = [c["params"] for c in lines(airport, "workshop2-calls") if c["method"] == "dispatch"]
            assert [d["effect"] for d in dispatches] == {
                "submit": ["submit_referrals"], "run_original": ["submit_referrals", "run_original"], "revoke": ["revoke_referrals"]}[effect]
            assert dispatches[-1]["effect_key"] == key
            lookups = [c["params"]["effect_key"] for c in lines(airport, "workshop2-calls") if c["method"] == "lookup"]
            assert key in lookups and set(lookups) <= {key, dispatches[0]["effect_key"]}
            assert len(json.loads((airport / "workshop2-effects").read_text())) == len(dispatches)
            done = {"submit": None, "run_original": "원래 업무가 완료", "revoke": "지급을 회수했어요"}[effect]
            if done:
                assert sum(done in row.get("text", "") for row in gate.journal.records) == 1
            assert sum(bool(row.get("buttons")) for row in gate.journal.records) == {"submit": 2, "run_original": 2, "revoke": 1}[effect]
        finally:
            await gate.disconnect()


# --- V-3 F-3 waiting for a guidebook read ---------------------------------------------------------------------------

class Clock:
    """A fake clock: the gate's waiting schedule reads this instead of the real one."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


async def run_for(clock, seconds, step=0.5):
    for _ in range(int(seconds / step)):
        clock.now += step
        await asyncio.sleep(0.02)


@pytest.mark.asyncio
async def test_waiting_for_a_guidebook_read_is_quiet_sparse_and_ends_with_one_report(
    airport, workshop_gate, install_cli, monkeypatch,
):
    from gate import room_request_flow
    clock = Clock()
    monkeypatch.setattr(room_request_flow, "_clock", clock)
    monkeypatch.setattr(room_request_flow, "RECOVERY_INTERVAL", 0.01)
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        await click(owner, question)
        second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != question["msg_id"])
        before = len(lines(airport, "workshop2-calls"))
        rows_before = len(workshop_gate.journal.records)
        await click(owner, second)
        waiting = await receive(owner, lambda frame: "읽는 중" in frame.get("text", ""))
        assert (waiting["room"], waiting["thread"]) == (room, thread)
        await run_for(clock, 60)                                  # sixty seconds, none of them real
        runs = lines(airport, "workshop2-calls")[before:]
        assert len(runs) <= 10, [(c["method"], c["params"].get("effect")) for c in runs]
        assert [c["params"].get("effect") for c in runs if c["method"] == "dispatch"] == ["run_original"]
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "awaiting_outcome"
        # One calm status line, and none of the failure wording on this normal path.
        texts = [row.get("text", "") for row in workshop_gate.journal.records[rows_before:] if row["type"] == "message"]
        assert sum("읽는 중" in text for text in texts) == 1
        assert not any(word in text for text in texts for word in ("보류", "확인 중"))
        assert not any("원래 업무가 완료" in text for text in texts)
        # The read finishes: the next look finds it, and the one report follows.
        (airport / "workshop2-read-done").write_text("")
        await run_for(clock, 40)
        await until(lambda: entry_of(workshop_gate, origin)["state"]["phase"] == "finished")
        await workshop_gate.room_requests.recover()
        assert sum("원래 업무가 완료" in row.get("text", "") for row in workshop_gate.journal.records) == 1
        assert len([c for c in lines(airport, "workshop2-calls") if c["params"].get("effect") == "run_original"]) == 1
        assert not any(word in row.get("text", "") for row in workshop_gate.journal.records[rows_before:]
                       for word in ("보류", "확인 중"))


@pytest.mark.asyncio
async def test_a_lost_dispatch_response_still_uses_the_failure_wording(airport, workshop_gate, install_cli):
    install_cli(2, "lost-run_original")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        await click(owner, question)
        second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != question["msg_id"])
        await click(owner, second)
        held = await receive(owner, lambda frame: "기존 실행 결과를 확인 중" in frame.get("text", ""))
        assert "보류" in held["text"] and "읽는 중" not in held["text"]


# --- V3-R N-1 start delivery, N-2 wake --------------------------------------------------------------------------------

@pytest.fixture
def frozen(monkeypatch):
    """A clock that does not move and a fast poll: the gate looks again only when it is woken."""
    from gate import room_request_flow
    clock = Clock()
    monkeypatch.setattr(room_request_flow, "_clock", clock)
    monkeypatch.setattr(room_request_flow, "RECOVERY_INTERVAL", 0.01)
    return clock


async def approved_publication(owner, room, thread, gate, turns):
    origin, question = await offered(gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
    await click(owner, question)
    second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != question["msg_id"])
    return origin, second


def owner_rows(gate):
    return [row for row in gate.journal.records if row.get("role") == "owner"]


def lookups(airport):
    return sum(call["method"] == "lookup" for call in lines(airport, "workshop2-calls"))


async def within(seconds, predicate):
    async with asyncio.timeout(seconds):
        while not predicate():
            await asyncio.sleep(0.01)


@pytest.mark.asyncio
async def test_the_start_approval_makes_one_employee_turn_that_reads_and_reports_once_woken(
    airport, workshop_gate, install_cli, frozen,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        assert len(turns.events) == 1 and len(owner_rows(workshop_gate)) == 1
        seen = {}

        async def reading_turn(start_origin):
            (airport / "workshop2-read-done").write_text("")          # the guidebook was read
            seen["scope"] = workshop_gate.current_delivery()
            seen["woke"] = await workshop_gate.wake_room_request(origin)
            seen["proposal"] = await workshop_gate.propose_room_request(
                "referral", {"request": start_origin, "change": TOOL})
            return start_origin

        turns.arm(reading_turn)
        await click(owner, second)
        start_origin = await turns.wait()
        woken = asyncio.get_running_loop().time()
        await within(1, lambda: any("원래 업무가 완료" in row.get("text", "") for row in workshop_gate.journal.records))
        assert asyncio.get_running_loop().time() - woken < 1
        # Exactly one start turn, in the request's thread, for the request's employee.
        assert len(turns.events) == 2
        event = turns.events[1]
        start_id = event.message_id
        assert start_id not in (origin, second["msg_id"]) and start_origin["id"] == start_id
        assert (event.source.profile, event.source.chat_id, event.source.thread_id) == ("alpha", f"room:{room}", thread)
        assert seen["scope"] == ("alpha", room, thread, start_id) and seen["woke"] is True
        # It is told apart from an owner message in the journal and in the event's own metadata.
        assert event.raw_message["hejo_start_delivery"] == {
            "request": origin, "approval_question": second["msg_id"], "round": 2}
        assert "새로 쓴 글이 아니라" in event.text and "요약을 게시해 줘" in event.text
        entry = entry_of(workshop_gate, origin)
        assert entry["start_delivery"] == {"id": start_id, "approval_question": second["msg_id"], "round": 2}
        assert workshop_gate.journal.message(start_id) is None and len(owner_rows(workshop_gate)) == 1
        assert seen["proposal"] == "denied"                              # a start turn cannot propose
        # No further owner text was needed: one report, one effect.
        assert entry["state"]["phase"] == "finished"
        assert sum("원래 업무가 완료" in row.get("text", "") for row in workshop_gate.journal.records) == 1
        assert len([c for c in lines(airport, "workshop2-calls") if c["params"].get("effect") == "run_original"]) == 1


@pytest.mark.asyncio
async def test_declining_the_start_question_makes_no_turn(airport, workshop_gate, install_cli, frozen):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await click(owner, second, "거절")
        await until(lambda: entry_of(workshop_gate, origin)["state"]["phase"] == "start_declined")
        await asyncio.sleep(0.5)
        assert len(turns.events) == 1 and "start_delivery" not in entry_of(workshop_gate, origin)


@pytest.mark.asyncio
async def test_repeated_clicks_and_recovery_never_make_a_second_turn(airport, workshop_gate, install_cli, frozen):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await asyncio.gather(click(owner, second), click(owner, second))
        await within(2, lambda: len(turns.events) == 2)
        await click(owner, second)
        for _ in range(3):
            await workshop_gate.room_requests.recover()
        await asyncio.sleep(0.5)
        assert len(turns.events) == 2
        assert len([c for c in lines(airport, "workshop2-calls") if c["params"].get("effect") == "run_original"]) == 1


@pytest.mark.asyncio
async def test_a_restart_does_not_deliver_the_start_turn_again(airport, registered, install_cli, monkeypatch, frozen):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    install_cli(2, "reading")
    gate = workshop_adapter()
    assert await gate.connect()
    turns = Turns(gate)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, room, thread = await start(session, gate)
            origin, second = await approved_publication(owner, room, thread, gate, turns)
            await click(owner, second)
            await within(2, lambda: len(turns.events) == 2)
            mark = entry_of(gate, origin)["start_delivery"]
            await gate.disconnect()
            gate = workshop_adapter()
            restarted = Turns(gate)
            assert await gate.connect()
            await gate._room_request_recovery
            await gate.room_requests.recover()
            await asyncio.sleep(0.5)
            assert restarted.events == [] and entry_of(gate, origin)["start_delivery"] == mark
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_a_wake_from_outside_the_requests_delivery_is_ignored(airport, workshop_gate, install_cli, frozen):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        results = {}

        async def start_turn(start_origin):
            (airport / "workshop2-read-done").write_text("")
            results["other-request"] = await workshop_gate.wake_room_request("another-request")
            return start_origin

        turns.arm(start_turn)
        await click(owner, second)
        await turns.wait()
        await asyncio.sleep(0.3)
        before = lookups(airport)
        # No delivery at all.
        results["outside"] = await workshop_gate.wake_room_request(origin)

        # The same employee, another thread of the room.
        async def elsewhere(other):
            results["other-thread"] = await workshop_gate.wake_room_request(origin)
            return other

        turns.arm(elsewhere)
        await send_request(owner, room, str(uuid.uuid4()))
        await turns.wait()
        await asyncio.sleep(0.3)
        assert results == {"other-request": False, "outside": False, "other-thread": False}
        assert lookups(airport) == before and entry_of(workshop_gate, origin)["state"]["phase"] == "awaiting_outcome"
        assert not any("원래 업무가 완료" in row.get("text", "") for row in workshop_gate.journal.records)


# --- V3-R2 B-1 a busy thread, and a read that never happens --------------------------------------------------------

async def busy_thread(owner, room, thread, gate, turns):
    """The employee is in the middle of another turn in this thread; its end-of-turn hook has not run."""
    turns.hold_next = True
    await send_request(owner, room, thread)
    await within(2, lambda: len(turns.deferred) == 1)


def start_events(turns):
    return [event for event in turns.events if isinstance(event.raw_message, dict) and "hejo_start_delivery" in event.raw_message]


async def read_and_wake(turns, gate, airport, origin):
    async def reading_turn(start_origin):
        (airport / "workshop2-read-done").write_text("")
        return await gate.wake_room_request(origin)
    turns.arm(reading_turn)


@pytest.mark.asyncio
async def test_a_start_approved_in_a_busy_thread_waits_for_the_turn_to_end_then_comes_once(
    airport, workshop_gate, install_cli, frozen,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await busy_thread(owner, room, thread, workshop_gate, turns)
        await click(owner, second)
        await until(lambda: workshop_gate.room_requests._held)
        await asyncio.sleep(0.5)
        # Held: a turn is running, so no start turn was sent and no mark was written.
        assert start_events(turns) == [] and "start_delivery" not in entry_of(workshop_gate, origin)
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "awaiting_outcome"
        # A call from outside any delivery ends nothing.
        assert await workshop_gate.room_turn_finished() is False
        await asyncio.sleep(0.2)
        assert start_events(turns) == []
        await read_and_wake(turns, workshop_gate, airport, origin)
        assert await turns.end_held() is True
        await within(2, lambda: len(start_events(turns)) == 1)
        await within(2, lambda: any("원래 업무가 완료" in row.get("text", "") for row in workshop_gate.journal.records))
        await asyncio.sleep(0.4)
        assert len(start_events(turns)) == 1 and not workshop_gate.room_requests._held
        assert entry_of(workshop_gate, origin)["start_delivery"]["id"] == start_events(turns)[0].message_id
        assert sum("원래 업무가 완료" in row.get("text", "") for row in workshop_gate.journal.records) == 1


@pytest.mark.asyncio
async def test_a_turn_end_from_another_thread_or_a_repeat_does_not_release_the_start(
    airport, workshop_gate, install_cli, frozen,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await busy_thread(owner, room, thread, workshop_gate, turns)
        await click(owner, second)
        await until(lambda: workshop_gate.room_requests._held)
        results = []

        async def elsewhere(other):
            results.append(await workshop_gate.room_turn_finished())      # its own turn only: not the busy one
            return other

        turns.arm(elsewhere)
        await send_request(owner, room, str(uuid.uuid4()))
        await turns.wait()
        await asyncio.sleep(0.4)
        assert results == [True] and start_events(turns) == []              # it ended its own turn, not ours
        assert workshop_gate.room_requests._held
        busy_context = turns.deferred[0]
        assert await turns.end_held() is True
        await within(2, lambda: len(start_events(turns)) == 1)
        # The turn is already over: a repeated end is ignored and delivers nothing more.
        assert await asyncio.create_task(workshop_gate.room_turn_finished(), context=busy_context) is False
        await asyncio.sleep(0.4)
        assert len(start_events(turns)) == 1


@pytest.mark.asyncio
async def test_a_turn_that_never_ends_stops_blocking_the_start_after_the_limit(airport, workshop_gate, install_cli, frozen):
    from gate import room_request_flow
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await busy_thread(owner, room, thread, workshop_gate, turns)
        await click(owner, second)
        await until(lambda: workshop_gate.room_requests._held)
        await run_for(frozen, room_request_flow.TURN_LIMIT - 60, step=20)
        assert start_events(turns) == []
        await run_for(frozen, 140, step=10)
        await within(3, lambda: len(start_events(turns)) == 1)
        await run_for(frozen, 120, step=20)
        assert len(start_events(turns)) == 1


@pytest.mark.asyncio
async def test_a_restart_with_the_start_still_held_delivers_it_once(airport, registered, install_cli, monkeypatch, frozen):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    install_cli(2, "reading")
    gate = workshop_adapter()
    assert await gate.connect()
    turns = Turns(gate)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, room, thread = await start(session, gate)
            origin, second = await approved_publication(owner, room, thread, gate, turns)
            await busy_thread(owner, room, thread, gate, turns)
            await click(owner, second)
            await until(lambda: gate.room_requests._held)
            assert "start_delivery" not in entry_of(gate, origin)
            await gate.disconnect()
            gate = workshop_adapter()
            restarted = Turns(gate)
            assert await gate.connect()
            await gate._room_request_recovery
            await within(3, lambda: len(start_events(restarted)) == 1)
            mark = entry_of(gate, origin)["start_delivery"]
            await gate.disconnect()
            gate = workshop_adapter()
            again = Turns(gate)
            assert await gate.connect()
            await gate._room_request_recovery
            await gate.room_requests.recover()
            await asyncio.sleep(0.5)
            assert start_events(again) == [] and entry_of(gate, origin)["start_delivery"] == mark
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_a_guidebook_start_that_ends_without_effect_says_so_once_and_reports_no_success(
    airport, workshop_gate, install_cli, frozen,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)

        async def unread_turn(start_origin):
            (airport / "workshop2-no-effect").write_text("")         # the CLI closed the preparation without a read
            return await workshop_gate.wake_room_request(origin)

        turns.arm(unread_turn)
        await click(owner, second)
        notice = await receive(owner, lambda frame: "읽지 못해" in frame.get("text", ""))
        assert (notice["room"], notice["thread"]) == (room, thread) and notice["reply_state"] == "closed"
        await workshop_gate.room_requests.recover()
        await asyncio.sleep(0.4)
        entry = entry_of(workshop_gate, origin)
        assert entry["state"]["phase"] == "blocked" and entry["job"] is None
        texts = [row.get("text", "") for row in workshop_gate.journal.records]
        assert sum("읽지 못해" in text for text in texts) == 1 and not any("원래 업무가 완료" in text for text in texts)
        assert len([c for c in lines(airport, "workshop2-calls") if c["params"].get("effect") == "run_original"]) == 1


# --- Start approval time contract ---------------------------------------------------------------------------------

def approval_rows(gate, origin):
    return [row["_meta"]["room_request_v1"] for row in gate.journal.records
            if row.get("_meta", {}).get("room_request_v1", {}).get("state", {}).get("request", {}).get("id") == origin]


async def run_for_idle(gate, clock, seconds, step=0.5):
    """Advance the fake clock only while the gate is not in the middle of a look, so real latency never counts."""
    for _ in range(int(seconds / step)):
        await within(10, lambda: not gate.room_requests._drivers)
        clock.now += step
        await asyncio.sleep(0.02)


@pytest.mark.asyncio
async def test_the_start_approval_time_is_stored_once_and_kept_everywhere(
    airport, registered, install_cli, monkeypatch, frozen,
):
    from datetime import datetime, timezone
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    install_cli(2, "reading")
    gate = workshop_adapter()
    assert await gate.connect()
    turns = Turns(gate)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, room, thread = await start(session, gate)
            origin, second = await approved_publication(owner, room, thread, gate, turns)
            assert all("start_approved_at" not in row for row in approval_rows(gate, origin))      # not yet approved
            earliest = datetime.now(timezone.utc)
            await click(owner, second)
            await within(3, lambda: entry_of(gate, origin).get("start_delivery"))
            latest = datetime.now(timezone.utc)
            stamp = entry_of(gate, origin)["start_approved_at"]
            moment = datetime.fromisoformat(stamp)
            assert moment.tzinfo is not None and earliest <= moment <= latest
            # Every record from the approval on, including the wait, the start mark and a wake, holds the same value.
            await gate.wake_room_request(origin)
            await asyncio.sleep(0.4)
            kept = [row["start_approved_at"] for row in approval_rows(gate, origin) if "start_approved_at" in row]
            assert len(kept) >= 3 and set(kept) == {stamp}
            first_row = next(row for row in approval_rows(gate, origin) if "start_approved_at" in row)
            assert first_row["job"] == "run_original" and first_row["state"]["phase"] == "running_original"
            await gate.disconnect()
            gate = workshop_adapter()
            Turns(gate)
            assert await gate.connect()
            await gate._room_request_recovery
            await gate.room_requests.recover()
            await asyncio.sleep(0.4)
            assert entry_of(gate, origin)["start_approved_at"] == stamp
            assert {row["start_approved_at"] for row in approval_rows(gate, origin) if "start_approved_at" in row} == {stamp}
        finally:
            await gate.disconnect()


@pytest.mark.asyncio
async def test_dispatch_and_lookup_carry_the_same_time_and_it_passes_the_schema(airport, workshop_gate, install_cli, frozen):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)

        async def reading(start_origin):
            (airport / "workshop2-read-done").write_text("")
            return await workshop_gate.wake_room_request(origin)

        turns.arm(reading)
        await click(owner, second)
        await turns.wait()
        await within(3, lambda: entry_of(workshop_gate, origin)["state"]["phase"] == "finished")
        stamp = entry_of(workshop_gate, origin)["start_approved_at"]
        calls = lines(airport, "workshop2-calls")
        run_key = next(c["params"]["effect_key"] for c in calls if c["params"].get("effect") == "run_original")
        mine = [c for c in calls if c["params"].get("effect_key") == run_key]
        assert [c["method"] for c in mine].count("dispatch") == 1 and [c["method"] for c in mine].count("lookup") >= 2
        assert {c["params"]["start_approved_at"] for c in mine} == {stamp}
        # Publication calls have no start time, and everything validates against the version 2 schema file.
        others = [c for c in calls if c["method"] in ("lookup", "dispatch") and c["params"].get("effect_key") != run_key]
        assert others and all(c["params"]["start_approved_at"] is None for c in others)
        assert all(REQUEST_2.is_valid(call) for call in calls)
        assert not (airport / "workshop2-violations").exists()
        assert {p["start_approved_at"] for p in lines(airport, "workshop-authorities") if p["method"] in ("lookup", "dispatch")
                and p["effect_key"] == run_key} == {stamp}


@pytest.mark.asyncio
async def test_a_start_approved_before_the_time_was_recorded_gets_it_once_and_keeps_it(
    airport, workshop_gate, install_cli, frozen,
):
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await click(owner, second)
        await within(3, lambda: entry_of(workshop_gate, origin).get("start_delivery"))
        await asyncio.sleep(0.3)
        # An older gate wrote none: take it out of the stored record, as an upgrade would find it.
        for row in approval_rows(workshop_gate, origin):
            row.pop("start_approved_at", None)
        before = len(workshop_gate.journal.records)
        await workshop_gate.room_requests.recover()
        await until(lambda: entry_of(workshop_gate, origin).get("start_approved_at"))
        stamp = entry_of(workshop_gate, origin)["start_approved_at"]
        assert len(workshop_gate.journal.records) == before + 1                 # one record, not one per look
        await asyncio.sleep(1.1)
        for _ in range(3):
            await workshop_gate.room_requests.recover()
        await asyncio.sleep(0.3)
        assert entry_of(workshop_gate, origin)["start_approved_at"] == stamp
        assert {row["start_approved_at"] for row in approval_rows(workshop_gate, origin) if "start_approved_at" in row} == {stamp}


@pytest.mark.asyncio
async def test_an_unbound_start_that_expires_is_told_within_thirty_one_seconds(airport, workshop_gate, install_cli, frozen):
    from datetime import datetime, timedelta
    install_cli(2, "reading")
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, second = await approved_publication(owner, room, thread, workshop_gate, turns)
        await click(owner, second)
        await within(3, lambda: entry_of(workshop_gate, origin).get("start_delivery"))
        approved = datetime.fromisoformat(entry_of(workshop_gate, origin)["start_approved_at"])
        now = airport / "workshop2-now"
        now.write_text((approved + timedelta(seconds=899)).isoformat())
        await run_for_idle(workshop_gate, frozen, 90)
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "awaiting_outcome"      # 899 s: still unknown
        assert not any("읽지 못해" in row.get("text", "") for row in workshop_gate.journal.records)
        # The fifteen minutes pass. Nobody wakes the gate; the next ordinary look finds the closed preparation.
        now.write_text((approved + timedelta(seconds=900)).isoformat())
        expired_at = frozen.now
        await run_for_idle(workshop_gate, frozen, 31)
        assert frozen.now - expired_at <= 31.5
        texts = [row.get("text", "") for row in workshop_gate.journal.records]
        assert sum("읽지 못해" in text for text in texts) == 1 and not any("원래 업무가 완료" in text for text in texts)
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "blocked"
        # A wake from outside the request's own delivery stays ignored.
        assert await workshop_gate.wake_room_request(origin) is False


# --- AC-V4-05 revoke -----------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_a_revocation_goes_through_its_own_button_key_and_effect(airport, workshop_gate, install_cli):
    install_cli(2)
    (airport / "workshop2-grants").write_text(json.dumps(
        {"beta/guide-1": {"generation": 3, "version": digest(canon(GUIDE)), "active": True}}))
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "revoke", revoke_payload(generation=3))
        entry = entry_of(workshop_gate, origin)
        assert entry["state"]["revoking"] is True and entry["state"]["phase"] == "awaiting_referral_approval"
        assert entry["proposal"] == {"kind": "revoke", "expected_generation": 3, "employee": "beta"}
        assert "회수" in question["text"] and "beta" in question["text"]
        await click(owner, question)
        report = await receive(owner, lambda frame: "지급을 회수했어요" in frame.get("text", ""))
        assert (report["room"], report["thread"]) == (room, thread)
        dispatch, = [c["params"] for c in lines(airport, "workshop2-calls") if c["method"] == "dispatch"]
        item = {"id": "guide-1", "scope": "guidebook", "version": digest(canon(GUIDE))}
        assert dispatch["effect"] == "revoke_referrals" and dispatch["approval"]["purpose"] == "revoke"
        assert dispatch["referral"] == {"destination": "workshop", "recipient": {"kind": "employee", "id": "beta"},
                                        "materials": [item], "expected_generation": 3}
        assert dispatch["change"] is None and dispatch["prepared_revision"] is None
        # Its effect key is in its own namespace: never the key a publication of the same item would have.
        key = json.loads(dispatch["effect_key"])
        publish_key = [origin, "referral", 1, "revoke-guide-1", ["workshop", {"kind": "employee", "id": "beta"}]]
        assert key == [origin, "revoke", 1, "revoke-guide-1", ["workshop", {"kind": "employee", "id": "beta"}]]
        assert key[1] != json.loads(json.dumps(publish_key))[1]
        assert dispatch["effect_key"] != json.dumps(publish_key, sort_keys=True, separators=(",", ":"))
        assert json.loads((airport / "workshop2-grants").read_text())["beta/guide-1"] == {
            "generation": 4, "version": digest(canon(GUIDE)), "active": False}
        assert entry_of(workshop_gate, origin)["state"]["phase"] == "finished"
        # A revocation has no original work: no second question, no run_original.
        assert sum(bool(row.get("buttons")) for row in workshop_gate.journal.records) == 1
        assert [c for c in lines(airport, "workshop2-calls") if c["params"].get("effect") == "run_original"] == []
        # A restart-style recovery pass finds nothing to do: the effect ran once.
        flow = workshop_gate.room_requests
        await flow.recover()
        assert len([c for c in lines(airport, "workshop2-calls") if c["method"] == "dispatch"]) == 1
        assert sum("지급을 회수했어요" in row.get("text", "") for row in workshop_gate.journal.records) == 1


@pytest.mark.asyncio
async def test_a_stale_generation_or_a_wrong_button_revokes_nothing(airport, workshop_gate, install_cli):
    install_cli(2)
    (airport / "workshop2-grants").write_text(json.dumps(
        {"beta/guide-1": {"generation": 2, "version": digest(canon(GUIDE)), "active": True}}))
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "revoke", revoke_payload(generation=1))
        # A button id that is not on the question changes nothing.
        await owner.send_json({"v": 1, "type": "click", "id": str(uuid.uuid4()), "msg_id": question["msg_id"],
                               "button_id": str(uuid.uuid4())})
        await asyncio.sleep(0.3)
        assert entry_of(workshop_gate, origin)["job"] is None
        assert all(call["method"] != "dispatch" for call in lines(airport, "workshop2-calls"))
        await click(owner, question)
        await receive(owner, lambda frame: "작업을 실행하지 않았어요" in frame.get("text", ""))
        assert json.loads((airport / "workshop2-grants").read_text())["beta/guide-1"]["active"] is True
        assert not any("지급을 회수했어요" in row.get("text", "") for row in workshop_gate.journal.records)


@pytest.mark.asyncio
async def test_declining_a_revocation_closes_it_without_an_effect(airport, workshop_gate, install_cli):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, question = await offered(workshop_gate, owner, room, thread, turns, "revoke", revoke_payload())
        await click(owner, question, "거절")
        await until(lambda: entry_of(workshop_gate, origin)["state"]["phase"] == "referral_declined")
        assert all(call["method"] != "dispatch" for call in lines(airport, "workshop2-calls"))


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", [
    "unknown-employee", "bad-generation", "zero-generation", "bad-digest", "missing-key", "bad-kind",
])
async def test_a_malformed_or_unknown_revocation_is_denied_and_writes_nothing(airport, workshop_gate, install_cli, fault):
    install_cli(2)
    turns = Turns(workshop_gate)
    payloads = {
        "unknown-employee": revoke_payload(employee="nobody"), "bad-generation": revoke_payload(generation="1"),
        "zero-generation": revoke_payload(generation=0), "bad-digest": revoke_payload(version="sha256:xyz"),
        "bad-kind": lambda o: {**revoke_payload()(o), "item": {"id": "guide-1", "kind": "script", "version": digest(b"x")}},
        "missing-key": lambda o: {k: v for k, v in revoke_payload()(o).items() if k != "expected_generation"},
    }
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        origin, outcome = await deliver(owner, room, thread, turns, workshop_gate,
                                        propose("revoke", payloads[fault])(workshop_gate))
        assert outcome == "denied" and entry_of(workshop_gate, origin) is None
        assert not any(row.get("buttons") for row in workshop_gate.journal.records)


# --- AC-V4-06 read scope -------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_current_delivery_names_the_owner_message_being_delivered(airport, workshop_gate, install_cli):
    install_cli(2)
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        assert workshop_gate.current_delivery() is None
        origin = (await send_request(owner, room, thread))["msg_id"]
        await until(lambda: turns.seen)
        scope, request = turns.seen[-1]
        assert scope == ("alpha", room, thread, origin)
        assert request == {"id": origin, "room_id": room, "thread_id": thread, "employee_id": "alpha"}
        assert workshop_gate.current_delivery() is None
        # An employee's direct conversation is not a room request scope.
        workshop_gate.set_authorization_check(lambda *args, **kwargs: True)
        dm = str(uuid.uuid4())
        await owner.send_json({"v": 1, "type": "send", "employee": "alpha", "thread": dm, "text": "안녕",
                               "client_msg_id": str(uuid.uuid4())})
        await until(lambda: len(turns.seen) == 2)
        assert turns.seen[-1][0] is None


# --- AC-V4-07 version 1 compatibility -----------------------------------------------------------------------------

def test_the_version_1_schema_file_is_byte_for_byte_unchanged():
    assert hashlib.sha256(V1_FILE.read_bytes()).hexdigest() == V1_SHA


@pytest.mark.asyncio
async def test_a_version_1_cli_never_receives_a_version_2_request_except_the_version_call(
    airport, workshop_gate, install_cli, monkeypatch,
):
    install_cli(1)
    sent = []
    capture = room_request_service.capture

    async def observe(argv, **kwargs):
        sent.append(json.loads(kwargs["input_bytes"]))
        return await capture(argv, **kwargs)

    monkeypatch.setattr(room_request_service, "capture", observe)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        await send_request(owner, room, thread)
        first = await receive(owner, lambda frame: bool(frame.get("buttons")))
        await click(owner, first)
        second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
        await click(owner, second)
        await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
    seconds = [call for call in sent if call["version"] == 2]
    assert seconds == [{"version": 2, "method": "version", "params": {}}]
    assert {call["method"] for call in sent if call["version"] == 1} == {"discover", "current", "lookup", "version", "dispatch"}
    assert room_request_service.VERSION == 1 and room_request_service.SCHEMA["$id"] == "urn:hejo:room-request:v1"


# --- AC-V4-08 schema -----------------------------------------------------------------------------------------------

def test_the_version_2_schema_differs_from_version_1_only_where_the_design_says():
    v1 = json.loads(V1_FILE.read_text())
    Draft202012Validator.check_schema(V2)
    assert V2["$id"] == "urn:hejo:room-request:v2"
    changed = {"version", "response", "approval", "dispatch", "key", "versions", "change", "revokeReferral", "approvedAt"}
    for name in v1["$defs"]:
        if name not in changed:
            assert V2["$defs"][name] == v1["$defs"][name], name
    assert set(V2["$defs"]) == set(v1["$defs"]) | {"versions", "change", "revokeReferral", "approvedAt"}
    assert V2["$defs"]["version"] == {"type": "integer", "const": 2}
    assert V2["$defs"]["approval"]["properties"]["purpose"] == {"enum": ["referral", "start_original", "revoke"]}
    assert V2["$defs"]["dispatch"]["properties"]["effect"] == {"enum": ["submit_referrals", "run_original", "revoke_referrals"]}
    assert V2["$defs"]["method"] == v1["$defs"]["method"]
    assert V2["x-limits"] == {"message_bytes": 524288, "change_bytes": LIMIT}


def dispatch_request(**over):
    approval = {"request": {"id": "m", "room_id": "r", "thread_id": "t", "employee_id": "alpha"}, "purpose": "referral",
                "round": 1, "executor": None, "plan": {"step_id": "s", "capability": "guidebook", "referrals": [{
                    "destination": "workshop", "recipient": {"kind": "employee", "id": "alpha"},
                    "materials": [{"id": "g", "scope": "guidebook", "version": digest(b"x")}]}]}}
    params = {"effect_key": "k", "effect": "submit_referrals", "approval": approval,
              "referral": approval["plan"]["referrals"][0], "prepared_revision": None, "prepared_workshop_item": None,
              "change": {"id": "g", "kind": "guidebook", "bytes_b64": base64.b64encode(b"x").decode()},
              "start_approved_at": None}
    return {"version": 2, "method": "dispatch", "params": {**params, **over}}


def test_the_schema_accepts_the_version_2_calls_and_rejects_anything_outside_them():
    assert REQUEST_2.is_valid({"version": 2, "method": "version", "params": {}})
    assert not REQUEST_2.is_valid({"version": 1, "method": "version", "params": {}})
    assert REQUEST_2.is_valid(dispatch_request())
    assert not REQUEST_2.is_valid(dispatch_request(change=None))                       # publication needs its bytes
    assert not REQUEST_2.is_valid(dispatch_request(extra="field"))                      # nothing outside the schema
    assert not REQUEST_2.is_valid(dispatch_request(change={"id": "g", "kind": "script", "bytes_b64": ""}))
    assert not REQUEST_2.is_valid(dispatch_request(change={"id": "g", "kind": "guidebook", "bytes_b64": "!"}))
    assert not REQUEST_2.is_valid(dispatch_request(change={"id": "g", "kind": "guidebook", "bytes_b64": "A" * 87385}))
    revoke = dispatch_request()["params"]
    revoke = {**revoke, "effect": "revoke_referrals", "change": None,
              "approval": {**revoke["approval"], "purpose": "revoke"},
              "referral": {**revoke["referral"], "expected_generation": 2}}
    assert REQUEST_2.is_valid({"version": 2, "method": "dispatch", "params": revoke})
    assert not REQUEST_2.is_valid({"version": 2, "method": "dispatch", "params": {**revoke, "referral": {
        k: v for k, v in revoke["referral"].items() if k != "expected_generation"}}})
    assert not REQUEST_2.is_valid({"version": 2, "method": "dispatch", "params": {**revoke, "change": dispatch_request()["params"]["change"]}})
    # The start approval time: required, with its time zone, for run_original, and for nothing else.
    start = dispatch_request()["params"]
    original = {**start, "effect": "run_original", "change": None, "referral": None,
                "approval": {**start["approval"], "purpose": "start_original", "round": 2},
                "prepared_revision": "r1", "prepared_workshop_item": start["referral"]["materials"][0]}
    stamp = "2026-12-01T12:00:00.123456+00:00"
    assert REQUEST_2.is_valid({"version": 2, "method": "dispatch", "params": {**original, "start_approved_at": stamp}})
    assert REQUEST_2.is_valid({"version": 2, "method": "dispatch", "params": {**original, "start_approved_at": "2026-12-01T12:00:00Z"}})
    for bad in (None, "2026-12-01T12:00:00", "2026-12-01 12:00:00+00:00", "yesterday", 5):
        assert not REQUEST_2.is_valid({"version": 2, "method": "dispatch", "params": {**original, "start_approved_at": bad}}), bad
    assert not REQUEST_2.is_valid({"version": 2, "method": "dispatch", "params": {
        k: v for k, v in original.items() if k != "start_approved_at"}})
    assert not REQUEST_2.is_valid(dispatch_request(start_approved_at=stamp))        # publication has no start time
    assert REQUEST_2.is_valid({"version": 2, "method": "lookup", "params": {"effect_key": "k", "start_approved_at": stamp}})
    assert REQUEST_2.is_valid({"version": 2, "method": "lookup", "params": {"effect_key": "k", "start_approved_at": None}})
    assert not REQUEST_2.is_valid({"version": 2, "method": "lookup", "params": {"effect_key": "k"}})
    assert RESPONSE_2.is_valid({"version": 2, "method": "version", "result": {"versions": [1, 2]}})
    assert not RESPONSE_2.is_valid({"version": 2, "method": "version", "result": None})
    assert not RESPONSE_2.is_valid({"version": 2, "method": "version", "result": {"versions": [2]}})


@pytest.mark.asyncio
async def test_every_request_the_gate_sends_and_every_response_validates_against_the_schema(airport, workshop_gate, install_cli):
    install_cli(2)
    (airport / "workshop2-grants").write_text(json.dumps(
        {"beta/guide-1": {"generation": 1, "version": digest(canon(GUIDE)), "active": True}}))
    turns = Turns(workshop_gate)
    async with ClientSession(trust_env=False) as session:
        owner, room, thread = await start(session, workshop_gate)
        _, question = await offered(workshop_gate, owner, room, thread, turns, "referral", referral_payload(GUIDE))
        await click(owner, question)
        second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != question["msg_id"])
        await click(owner, second)
        await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
        _, question = await offered(workshop_gate, owner, room, str(uuid.uuid4()), turns, "revoke", revoke_payload())
        await click(owner, question)
        await receive(owner, lambda frame: "지급을 회수했어요" in frame.get("text", ""))
    calls, responses = lines(airport, "workshop2-calls"), lines(airport, "workshop2-responses")
    assert {call["method"] for call in calls} == {"version", "current", "lookup", "dispatch"}
    assert all(REQUEST_2.is_valid(call) for call in calls) and all(RESPONSE_2.is_valid(item) for item in responses)
    assert not (airport / "workshop2-violations").exists()           # the double validated the same on its side
    assert {call["params"]["effect"] for call in calls if call["method"] == "dispatch"} == {
        "submit_referrals", "run_original", "revoke_referrals"}
