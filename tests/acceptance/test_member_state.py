"""AT-HF-73: screen state never crosses members, loses concurrent keys, or regresses read positions."""
import asyncio
import json
import stat
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import uuid

import pytest

from hub.state import MemberStateStore
from hub.store import Rejected
from test_hub import hub, http, call


def entry(value, at=10, dev="device-a"):
    return {"v": value, "at": at, "dev": dev}


def test_at_hf_73_bell_uses_lww_and_read_positions_still_advance(tmp_path):
    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    state.patch(member, {"bell:alpha/thread": entry("100"), "thread:alpha/thread": entry("100")})
    doc = state.patch(member, {"bell:alpha/thread": entry(None, 11), "thread:alpha/thread": entry("0", 11)})
    assert doc["items"]["bell:alpha/thread"]["v"] is None
    assert doc["items"]["thread:alpha/thread"]["v"] == "100"
    assert state.patch(member, {"bell:alpha/thread": entry("100", 9)})["items"]["bell:alpha/thread"]["v"] is None


def test_at_hf_73_lww_reads_tombstones_caps_and_atomic_failure(tmp_path):
    state = MemberStateStore(tmp_path)
    member = str(uuid.uuid4())
    first = state.patch(member, {"pin:alpha": entry("1"), "read:alpha": entry("20")})
    second = state.patch(member, {"pin:alpha": entry("2", 9), "read:alpha": entry("19", 99)})
    assert second["items"] == first["items"] and second["rev"] > first["rev"]
    assert state.patch(member, {"pin:alpha": entry("3", 10, "device-b")})["items"]["pin:alpha"]["v"] == "3"
    assert state.patch(member, {"pin:alpha": entry(None, 11)})["items"]["pin:alpha"] == entry(None, 11)
    for prefix, keep in (("thread:", 3000), ("bell:", 1000), ("confirm:", 2000), ("check:", 2000)):
        doc = state.patch(member, {prefix + str(i): entry(str(i), i) for i in range(keep + 1)})
        assert sum(key.startswith(prefix) for key in doc["items"]) == keep
        assert prefix + "0" not in doc["items"] and prefix + str(keep) in doc["items"]
    path = tmp_path / "state" / (member + ".json")
    original = path.read_bytes()
    with patch("hub.state.os.replace", side_effect=OSError("injected replace failure")):
        with pytest.raises(OSError):
            state.patch(member, {"title:alpha": entry("new")})
    assert path.read_bytes() == original and stat.S_IMODE(path.stat().st_mode) == 0o600
    assert not list(path.parent.glob(".state-*"))
    assert state.get(member, json.loads(original)["rev"])["items"] == {}


def test_at_hf_73_concurrent_patch_preserves_both_documents(tmp_path):
    member = str(uuid.uuid4())
    def write(key):
        return MemberStateStore(tmp_path).patch(member, {key: entry("1")})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, ["hide:alpha", "mute:beta"]))
    assert sorted(item["rev"] for item in results) == [1, 2]
    assert MemberStateStore(tmp_path).get(member)["items"] == {"hide:alpha": entry("1"), "mute:beta": entry("1")}


@pytest.mark.parametrize("items", [
    {"x" * 201: entry("x")}, {"x": entry("x" * 4097)}, {"x": entry("x", float("nan"))},
    {"x": entry("x", True)}, {"x": {"v": "x", "at": 1}}, {"read:alpha": entry("-1")},
    {"bell:alpha": entry("1.5")}, {"x\ny": entry("x")},
    {"x": entry("x", 10 ** 400)},
])
def test_at_hf_73_bad_state_is_rejected_without_changes(tmp_path, items):
    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    state.patch(member, {"hide:alpha": entry("1")})
    before = state.get(member)
    with pytest.raises(Rejected, match="bad_state"):
        state.patch(member, items)
    assert state.get(member) == before


def test_at_hf_73_member_size_limit_keeps_previous_file(tmp_path):
    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    before = state.patch(member, {"hide:alpha": entry("1")})
    with pytest.raises(Rejected, match="bad_state"):
        state.patch(member, {"layout:" + str(i): entry("x" * 4096) for i in range(260)})
    assert state.get(member) == before


@pytest.mark.asyncio
async def test_at_hf_73_authenticated_state_api_and_member_isolation(hub, http):
    _, a = await call(http, hub, "POST", "/v1/signup", {"account": "member-a", "password": "correct horse", "device_name": "a"})
    _, b = await call(http, hub, "POST", "/v1/signup", {"account": "member-b", "password": "another horse", "device_name": "b"})
    assert (await call(http, hub, "GET", "/v1/me/state"))[0] == 401
    assert (await call(http, hub, "PATCH", "/v1/me/state", {"items": {}}, token="foreign-hub-token"))[0] == 401
    status, saved = await call(http, hub, "PATCH", "/v1/me/state", {"items": {"hide:alpha": entry("1")}}, token=a["token"])
    assert status == 200 and saved["rev"] == 1
    assert (await call(http, hub, "GET", "/v1/me/state", token=b["token"]))[1] == {"rev": 0, "items": {}}
    assert (await call(http, hub, "GET", "/v1/me/state?since=1", token=a["token"]))[1] == {"rev": 1, "items": {}}
    responses = await asyncio.gather(*(call(http, hub, "PATCH", "/v1/me/state", {"items": {key: entry("1")}}, token=a["token"]) for key in ("mute:alpha", "pin:beta")))
    assert all(status == 200 for status, _ in responses)
    assert sorted(body["rev"] for _, body in responses) == [2, 3]
    assert len((await call(http, hub, "GET", "/v1/me/state", token=a["token"]))[1]["items"]) == 3
    assert (await call(http, hub, "PATCH", "/v1/me/state", {"items": {"x" * 201: entry("x")}}, token=a["token"]))[1]["error"] == "bad_state"
    large = {"layout:" + str(i): entry("x" * 4096) for i in range(260)}
    assert (await call(http, hub, "PATCH", "/v1/me/state", {"items": large}, token=a["token"]))[1]["error"] == "bad_state"
    # A valid state request above the older settings endpoint's 64 KiB body limit must work.
    bulk = {"check:bulk:" + str(i): entry("x" * 4096) for i in range(20)}
    status, saved = await call(http, hub, "PATCH", "/v1/me/state", {"items": bulk}, token=a["token"])
    assert status == 200 and all(saved["items"][key] == value for key, value in bulk.items())


@pytest.mark.asyncio
async def test_project_cutover_is_first_write_and_registrations_survive_old_layout_copy(hub, http):
    from hub.state import PROJECT_CUTOVER, PROJECT_ROOM_PREFIX

    credentials = {"account": "fixture-project", "password": "fixture password", "device_name": "a"}
    _, first = await call(http, hub, "POST", "/v1/signup", credentials)
    _, second = await call(http, hub, "POST", "/v1/login", {**credentials, "device_name": "b"})
    room_a, room_b = (str(uuid.uuid4()) for _ in range(2))
    values = [json.dumps({"version": 1, "room": room, "seq": seq})
              for seq, room in enumerate((room_a, room_b), start=1)]
    keys = [PROJECT_ROOM_PREFIX + room for room in (room_a, room_b)]
    responses = await asyncio.gather(*(
        call(http, hub, "PATCH", "/v1/me/state",
             {"items": {PROJECT_CUTOVER: entry(value, seq),
                        key: entry("1")}}, token=device["token"])
        for seq, (device, value, key) in enumerate(zip((first, second), values, keys), start=1)
    ))
    assert all(status == 200 for status, _ in responses)
    winner = min((document for _, document in responses), key=lambda document: document["rev"])
    assert winner["items"][PROJECT_CUTOVER]["v"] in values
    assert all(document["items"][PROJECT_CUTOVER] == winner["items"][PROJECT_CUTOVER]
               for _, document in responses)
    old_copy = {key: entry(None, 99) for key in [PROJECT_CUTOVER, *keys]}
    status, copied = await call(http, hub, "PATCH", "/v1/me/state",
                                {"items": old_copy}, token=second["token"])
    assert status == 200 and copied["items"][PROJECT_CUTOVER] == winner["items"][PROJECT_CUTOVER]
    assert all(copied["items"][key]["v"] == "1" for key in keys)


@pytest.mark.asyncio
async def test_project_cutover_invalid_patch_is_atomic_before_valid_first_write(hub, http):
    from hub.state import PROJECT_CUTOVER

    _, device = await call(http, hub, "POST", "/v1/signup",
                           {"account": "fixture-validation", "password": "fixture password", "device_name": "a"})
    token, room = device["token"], str(uuid.uuid4())
    async def patch_items(items):
        return await call(http, hub, "PATCH", "/v1/me/state", {"items": items}, token=token)

    _, before = await patch_items({"layout:existing": entry("keep")})
    for invalid in ("broken", "[]", json.dumps(dict(version=1, room=room, seq=-1)),
                    json.dumps(dict(version=1.0, room=room, seq=1)),
                    json.dumps(dict(version=1, room=room, seq=1.0)),
                    json.dumps(dict(version=1, room=room, seq=True)),
                    json.dumps(dict(version=1, room=room, seq=2 ** 63)),
                    json.dumps(dict(version=1, room=room.replace("-", ""), seq=1)),
                    json.dumps(dict(version=2, room=room, seq=1)),
                    f'{{"version":1,"room":"{room}","seq":0,}}',
                    f'{{"version":1,"room":"{room}","seq":0,"seq":2}}'):
        assert await patch_items({PROJECT_CUTOVER: entry(invalid), "layout:existing": entry("changed", 20),
                                  "layout:new": entry("blocked")}) == (400, {"error": "bad_state"})
        assert (await call(http, hub, "GET", "/v1/me/state", token=token))[1] == before
    value = json.dumps(dict(version=1, room=room.upper(), seq=2 ** 63 - 1))
    status, saved = await patch_items({PROJECT_CUTOVER: entry(value)})
    assert status == 200 and saved["rev"] == before["rev"] + 1
    assert saved["items"] == {**before["items"], PROJECT_CUTOVER: entry(value)}


@pytest.mark.parametrize("legacy", ["broken", '{"version":1,"room":"invalid","seq":-1}',
                                    '{"version":2,}', '{"version":2,"version":1}'])
def test_project_cutover_repairs_old_corruption_once_under_lock(tmp_path, legacy):
    from hub.state import PROJECT_CUTOVER

    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    before = {"rev": 7, "items": {PROJECT_CUTOVER: entry(legacy), "layout:existing": entry("keep")}}
    with state.locked(member) as path:
        state.write(path, json.dumps(before).encode())
    assert state.patch(member, {PROJECT_CUTOVER: entry(None, 99)})["items"] == before["items"]

    candidates = [entry(json.dumps(dict(version=1, room=str(uuid.uuid4()), seq=n)), n, f"mac-{n}")
                  for n in (1, 2)]
    def recover(candidate):
        return state.patch(member, {PROJECT_CUTOVER: candidate})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(recover, candidates))
    first, second = sorted(results, key=lambda doc: doc["rev"])
    winner = first["items"][PROJECT_CUTOVER]
    assert winner in candidates and second["items"] == first["items"]
    assert state.get(member)["items"] == {**before["items"], PROJECT_CUTOVER: winner}


def test_project_cutover_preserves_stored_future_format(tmp_path):
    from hub.state import PROJECT_CUTOVER

    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    future = entry(json.dumps({"version": 2, "future": {"format": True}}))
    with state.locked(member) as path:
        state.write(path, json.dumps({"rev": 1, "items": {PROJECT_CUTOVER: future}}).encode())
    valid = entry(json.dumps(dict(version=1, room=str(uuid.uuid4()), seq=0)), 20)
    for replacement in (valid, entry(None, 99)):
        assert state.patch(member, {PROJECT_CUTOVER: replacement})["items"][PROJECT_CUTOVER] == future
