"""Exercise the production workshop provider through an installed test CLI."""

import asyncio
import json
import os
from pathlib import Path
import shlex
import sys

from aiohttp import ClientSession
from jsonschema import Draft202012Validator
import pytest
import pytest_asyncio

from gate import room_request_approvals as decisions
from gate.room_request_flow import EffectDeferred, _state
from gate import room_request_service
from gate.room_request_service import AUTHORITY_FD, SCHEMA
from gate.tests.room_workshop_fixture import LEGACY_KIND, REVISION, plan_for
from gate.tests.test_room_request_flow import click, connect_owner, offer, receive, until


def workshop_adapter():
    from gateway.config import PlatformConfig
    from gateway.platform_registry import platform_registry

    factory = platform_registry.get("hejo").adapter_factory
    gate = factory(PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0}))
    gate.set_authorization_check(
        lambda user, kind, chat, *, thread_id: user == "owner" and kind == "dm"
        and chat.startswith("room:") and bool(thread_id),
    )
    from gate.tests.support import use_fixture_ingress
    use_fixture_ingress(gate)
    gate.set_message_handler(asyncio.Queue().put)
    return gate


@pytest_asyncio.fixture
async def workshop_gate(registered, monkeypatch):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    gate = workshop_adapter()
    assert await gate.connect()
    try:
        yield gate
    finally:
        await gate.disconnect()


@pytest.fixture
def install_child(airport):
    def install(mode, kind="tool"):
        executable = airport / "bin" / "hermes-room-request"
        if not executable.exists():
            executable.parent.mkdir(exist_ok=True)
            script = airport / "sample-workshop.py"
            script.write_bytes(Path(__file__).with_name("room_workshop_fixture.py").read_bytes())
            executable.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(script))}\n")
            executable.chmod(0o700)
        (airport / "workshop-mode").write_text(mode)
        (airport / "workshop-kind").write_text(kind)
        return executable
    return install


def trace(airport, name):
    path = airport / f"workshop-{name}"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def effect_trace(airport):
    return trace(airport, "calls")


@pytest.fixture
def channels(monkeypatch):
    original = room_request_service.socketpair
    pairs = []

    def observe():
        pair = original()
        pairs.append(pair)
        return pair

    monkeypatch.setattr(room_request_service, "socketpair", observe)
    return pairs


@pytest.mark.asyncio
async def test_factory_holds_with_no_installed_workshop(airport, workshop_gate, monkeypatch, channels):
    captured = []
    capture = room_request_service.capture

    async def observe(argv, **kwargs):
        captured.append(argv)
        return await capture(argv, **kwargs)

    monkeypatch.setattr(room_request_service, "capture", observe)
    flow = workshop_gate.room_requests
    looked = []
    real = flow.observe_delivery
    monkeypatch.setattr(flow, "observe_delivery", lambda request: (looked.append(request), real(request))[1])
    async with ClientSession(trust_env=False) as session:
        owner, _ = await connect_owner(session, workshop_gate)
        _, _, request_id = await offer(owner)
        await until(lambda: looked and not flow._discoveries and not flow._negotiations)
        # With no CLI installed the gate does not even start a process to ask which version it speaks (AC-W1-d):
        # the request never starts, and discovery is not attempted.
        assert captured == []
        assert flow._latest(request_id) is None
        assert not (airport / "workshop-effects").exists()
        assert not any(row.get("buttons") for row in workshop_gate.journal.records)
        assert channels == []   # no negotiation and no discovery channel was opened


@pytest.mark.asyncio
async def test_concurrent_requests_receive_only_their_own_channel(airport, workshop_gate, install_child,
                                                         monkeypatch, channels):
    install_child("compatible")
    capture = room_request_service.capture
    both = asyncio.Event()
    children = set()

    async def observe(argv, **kwargs):
        if json.loads(kwargs["input_bytes"])["method"] == "discover":
            child = kwargs["child_socket"]
            assert kwargs["env"][AUTHORITY_FD] == str(child.fileno())
            children.add(child.fileno())
            if len(children) == 2:
                assert len({end.fileno() for pair in channels for end in pair}) == 4
                assert not any(os.get_inheritable(end.fileno()) for pair in channels for end in pair)
                both.set()
            await both.wait()
        return await capture(argv, **kwargs)

    monkeypatch.setattr(room_request_service, "capture", observe)
    async with ClientSession(trust_env=False) as session:
        owner, _ = await connect_owner(session, workshop_gate)
        first = await offer(owner)
        second = await offer(owner)
        for _ in range(2):
            await receive(owner, lambda frame: bool(frame.get("buttons")))
        proofs = [proof for proof in trace(airport, "authorities") if proof["method"] == "discover"]
        assert len(proofs) == 2
        assert {(p["request"]["room_id"], p["request"]["thread_id"], p["request"]["id"]) for p in proofs} == {
            first, second,
        }
        assert all(end.fileno() == -1 for pair in channels for end in pair)


@pytest.mark.asyncio
@pytest.mark.parametrize("stop", ["timeout", "cancel"])
async def test_failed_exchange_closes_both_ends_and_a_retry_uses_a_new_pair(
    airport, workshop_gate, install_child, channels, stop,
):
    install_child("hold-discover")
    flow = workshop_gate.room_requests
    flow.service.timeout = 1
    async with ClientSession(trust_env=False) as session:
        owner, _ = await connect_owner(session, workshop_gate)
        room, thread, request_id = await offer(owner)
        await until(lambda: (airport / "workshop-child-ready").exists())
        if stop == "cancel":
            task, = flow._discoveries
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        await until(lambda: not flow._discoveries)
        failed, = channels
        assert all(end.fileno() == -1 for end in failed)
        assert not trace(airport, "authorities")
        assert not effect_trace(airport)

        install_child("compatible")
        flow.observe_delivery(decisions.Request(request_id, room, thread, "alpha"))
        question = await receive(owner, lambda frame: bool(frame.get("buttons")))
        assert (question["room"], question["thread"]) == (room, thread)
        assert channels[1] != failed
        assert all(end.fileno() == -1 for pair in channels for end in pair)


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["mismatch", "unsupported", "duplicate-version", "current-unavailable"])
async def test_unavailable_cli_holds_the_effect_until_supported(airport, workshop_gate, install_child, mode):
    Draft202012Validator.check_schema(SCHEMA)
    assert Path(workshop_gate.room_requests.service.executable) == install_child(mode)
    async with ClientSession(trust_env=False) as session:
        owner, _ = await connect_owner(session, workshop_gate)
        room, thread, request_id = await offer(owner)
        first = await receive(owner, lambda frame: bool(frame.get("buttons")))
        assert (first["room"], first["thread"]) == (room, thread)
        await click(owner, first)
        if mode == "current-unavailable":
            await until(lambda: [call["method"] for call in effect_trace(airport)][-2:] == ["lookup", "current"])
        else:
            await until(lambda: any(call["method"] == "version" for call in effect_trace(airport)))
        await workshop_gate.room_requests.recover()
        entry = workshop_gate.room_requests._latest(request_id)
        assert entry["job"] == "submit_referrals" and entry["state"]["phase"] == "referring"
        assert not (airport / "workshop-effects").exists()
        assert all(call["method"] != "dispatch" for call in effect_trace(airport))

        install_child("compatible")
        second = await receive(owner, lambda frame: frame.get("buttons") and frame["msg_id"] != first["msg_id"])
        assert (second["room"], second["thread"]) == (room, thread)
        assert "원래 업무를 시작할까요?" in second["text"]
        calls = effect_trace(airport)
        first_dispatch = [call for call in calls if call["method"] == "dispatch"]
        assert len(first_dispatch) == 1 and first_dispatch[0]["params"]["effect_key"] == entry["effect_key"]

        await click(owner, second)
        report = await receive(owner, lambda frame: "원래 업무가 완료" in frame.get("text", ""))
        assert (report["room"], report["thread"]) == (room, thread)
        calls = effect_trace(airport)
        effects = [call["params"] for call in calls if call["method"] == "dispatch"]
        assert [effect["effect"] for effect in effects] == ["submit_referrals", "run_original"]
        assert {effect["approval"]["request"]["id"] for effect in effects} == {request_id}
        assert len({effect["effect_key"] for effect in effects}) == 2
        assert all(calls[index-1]["method"] == "version" for index, call in enumerate(calls) if call["method"] == "dispatch")
        await workshop_gate.room_requests.recover()
        assert effect_trace(airport) == calls
        assert sum("원래 업무가 완료" in row.get("text", "") for row in workshop_gate.journal.records) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["mismatched-key", "wrong-method", "wrong-channel", "wrong-key-on-channel"])
async def test_lookup_cannot_accept_a_response_for_another_call(workshop_gate, airport, install_child, mode, monkeypatch):
    install_child("compatible")
    flow = workshop_gate.room_requests
    lookup_attempts = []
    capture = room_request_service.capture

    async def observe(argv, **kwargs):
        call = json.loads(kwargs["input_bytes"])
        if call["method"] == "lookup":
            lookup_attempts.append(call["params"]["effect_key"])
        return await capture(argv, **kwargs)

    monkeypatch.setattr(room_request_service, "capture", observe)
    async with ClientSession(trust_env=False) as session:
        owner, _ = await connect_owner(session, workshop_gate)
        _, _, request_id = await offer(owner)
        first = await receive(owner, lambda frame: bool(frame.get("buttons")))
        install_child(mode)
        await click(owner, first)
        await until(lambda: lookup_attempts and not flow._drivers)
        entry = flow._latest(request_id)
        state = _state(entry["state"])
        assert state.phase is decisions.Phase.REFERRING
        assert set(lookup_attempts) == {entry["effect_key"]}
        with pytest.raises(EffectDeferred):
            await flow._call_service(flow.service.lookup, "lookup", state.request, entry, "sample-effect")
        with pytest.raises(EffectDeferred):
            await flow.service.lookup(entry["effect_key"])
        assert "sample-effect" not in lookup_attempts
        assert all(call["method"] != "dispatch" for call in effect_trace(airport))
        assert not (airport / "workshop-effects").exists()


@pytest.mark.asyncio
async def test_dispatch_channel_rechecks_the_latest_journal_before_grant(
    workshop_gate, airport, install_child, monkeypatch, channels,
):
    install_child("compatible")
    flow = workshop_gate.room_requests
    capture = room_request_service.capture
    attempts = []

    async def supersede(argv, **kwargs):
        request = json.loads(kwargs["input_bytes"])
        if request["method"] == "dispatch":
            approval = request["params"]["approval"]
            entry = flow._latest(approval["request"]["id"])
            attempts.append(kwargs["child_socket"])
            await flow._hold(_state(entry["state"]), entry["question"], decisions.Effect(entry["job"]))
        return await capture(argv, **kwargs)

    monkeypatch.setattr(room_request_service, "capture", supersede)
    async with ClientSession(trust_env=False) as session:
        owner, _ = await connect_owner(session, workshop_gate)
        _, _, request_id = await offer(owner)
        first = await receive(owner, lambda frame: bool(frame.get("buttons")))
        await click(owner, first)
        await until(lambda: attempts and not flow._drivers)
        entry = flow._latest(request_id)
        assert entry["state"]["phase"] == "awaiting_outcome"
        assert len(attempts) == 1
        pair, = [pair for pair in channels if pair[1] is attempts[0]]
        assert all(end.fileno() == -1 for end in pair)
        assert not any(proof["method"] == "dispatch" for proof in trace(airport, "authorities"))
        await flow.recover()
        assert effect_trace(airport)[-1]["method"] == "lookup"
        assert len(attempts) == 1
        assert not (airport / "workshop-effects").exists()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["changed-hash", "revoked"])
async def test_approved_change_requires_current_authority(workshop_gate, airport, install_child, mode):
    install_child(mode)
    async with ClientSession(trust_env=False) as session:
        owner, _ = await connect_owner(session, workshop_gate)
        _, _, request_id = await offer(owner)
        first = await receive(owner, lambda frame: bool(frame.get("buttons")))
        await click(owner, first)
        await receive(owner, lambda frame: "작업을 실행하지 않았어요" in frame.get("text", ""))
        dispatch, = [call["params"] for call in effect_trace(airport) if call["method"] == "dispatch"]
        assert dispatch["approval"]["request"]["id"] == request_id
        assert dispatch["referral"]["materials"] == plan_for("tool")["referrals"][0]["materials"]
        assert not (airport / "workshop-effects").exists()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["old-publication", "wrong-origin"])
async def test_preparation_requires_the_matching_publication_and_origin(workshop_gate, airport, install_child, mode):
    install_child("compatible")
    async with ClientSession(trust_env=False) as session:
        owner, _ = await connect_owner(session, workshop_gate)
        _, _, request_id = await offer(owner)
        first = await receive(owner, lambda frame: bool(frame.get("buttons")))
        if mode == "old-publication":
            install_child(mode)
        await click(owner, first)
        if mode == "old-publication":
            await until(lambda: workshop_gate.room_requests._latest(request_id)["state"]["phase"] == "verifying_preparation")
            assert (airport / "workshop-effects").exists()
        else:
            second = await receive(owner, lambda frame: frame.get("buttons") and frame["msg_id"] != first["msg_id"])
            install_child(mode)
            await click(owner, second)
            await receive(owner, lambda frame: "준비 상태가 바뀌어 실행을 보류" in frame.get("text", ""))
        assert workshop_gate.room_requests._latest(request_id)["state"]["phase"] == "verifying_preparation"
        await workshop_gate.room_requests.recover()
        assert all(call.get("params", {}).get("effect") != "run_original" for call in effect_trace(airport))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["tool", "guidebook", LEGACY_KIND])
@pytest.mark.parametrize("lost_effect", ["submit_referrals", "run_original"])
async def test_lost_response_recovers_same_key_after_factory_restart(registered, airport, install_child, monkeypatch,
                                                             kind, lost_effect):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    install_child(lost_effect, kind)
    gate = workshop_adapter()
    assert await gate.connect()
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            assert plan_for(kind)["referrals"][0]["materials"][0]["version"] in first["text"]
            assert not (airport / "workshop-effects").exists()
            await click(owner, first)
            if lost_effect == "run_original":
                second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
                await click(owner, second)

            await receive(owner, lambda frame: "기존 실행 결과를 확인 중" in frame.get("text", ""))
            entry = gate.room_requests._latest(request)
            assert entry["state"]["phase"] == "awaiting_outcome"
            lost_key = entry["effect_key"]
            await gate.disconnect()
            calls_before_restart = len(effect_trace(airport))
            proofs_before_restart = len(trace(airport, "authorities"))
            install_child("compatible", kind)
            gate = workshop_adapter()
            assert await gate.connect()
            await gate._room_request_recovery
            owner, _ = await connect_owner(session, gate, token=welcome["token"])
            if lost_effect == "submit_referrals":
                entry = gate.room_requests._latest(request)
                assert entry["state"]["phase"] == "awaiting_start_approval"
                await click(owner, gate.journal.message(entry["question"]))
                await until(lambda: gate.room_requests._latest(request)["state"]["phase"] == "finished")

            await gate.room_requests.recover()
            assert gate.room_requests._latest(request)["state"]["phase"] == "finished"
            reports = [row for row in gate.journal.records if "원래 업무가 완료" in row.get("text", "")]
            assert [(report["room"], report["thread"]) for report in reports] == [(room, thread)]
            calls = effect_trace(airport)
            submit, run = [call["params"] for call in calls if call["method"] == "dispatch"]
            assert [submit["effect"], run["effect"]] == ["submit_referrals", "run_original"]
            assert submit["referral"]["materials"] == plan_for(kind)["referrals"][0]["materials"]
            assert run["prepared_workshop_item"] == {
                "id": "sample-item", "scope": "검토 절차" if kind == LEGACY_KIND else kind,
                "version": "sample-publication-1",
            }
            assert run["prepared_revision"] == REVISION
            assert submit["approval"]["request"] == run["approval"]["request"] == {
                "id": request, "room_id": room, "thread_id": thread, "employee_id": "alpha",
            }
            effects = json.loads((airport / "workshop-effects").read_text())
            assert {key: value["observed"] for key, value in effects.items()} == {
                submit["effect_key"]: ["publish", "grant"], run["effect_key"]: ["use"],
            }
            assert calls[calls_before_restart] == {"version": 1, "method": "lookup", "params": {"effect_key": lost_key}}
            lookup = trace(airport, "authorities")[proofs_before_restart]
            assert lookup["method"] == "lookup" and lookup["effect_key"] == lost_key
            assert lookup["phase"] == "awaiting_outcome"
            assert lookup["request"] == submit["approval"]["request"]
            assert lookup["approval"] == (submit if lost_effect == "submit_referrals" else run)["approval"]
            print(f"factory+CLI double kind={kind} lost={lost_effect} publish=1 grant=1 use=1 original-report=1")
        finally:
            await gate.disconnect()
