"""AT-HAF-02 hub side: `remind:<thread id>` is member state with the same bounded-decimal check and cap as `bell:`."""
import uuid

import pytest

from hub.state import MemberStateStore
from hub.store import Rejected


def entry(value, at=10, dev="device-a"):
    return {"v": value, "at": at, "dev": dev}


def test_at_haf_02_ac04_remind_accepts_decimal_due_time_null_and_boundary(tmp_path):
    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    doc = state.patch(member, {"remind:alpha/thread-1": entry("1790000000"), "remind:alpha/zero": entry("0"),
                               "remind:alpha/max": entry(str(2 ** 53 - 1))})
    assert doc["items"]["remind:alpha/thread-1"]["v"] == "1790000000"
    assert doc["items"]["remind:alpha/max"]["v"] == str(2 ** 53 - 1)
    cleared = state.patch(member, {"remind:alpha/thread-1": entry(None, 11)})
    assert cleared["items"]["remind:alpha/thread-1"] == entry(None, 11)  # a tombstone, so another device's clear wins by time


def test_at_haf_02_ac04_remind_last_writer_wins_not_the_larger_number(tmp_path):
    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    state.patch(member, {"remind:alpha/t": entry("2000", 10)})
    assert state.patch(member, {"remind:alpha/t": entry("1000", 11)})["items"]["remind:alpha/t"]["v"] == "1000"
    assert state.patch(member, {"remind:alpha/t": entry("9000", 9)})["items"]["remind:alpha/t"]["v"] == "1000"


@pytest.mark.parametrize("value", ["soon", "1.5", "-1", "+5", " 5", "5 ", "", "٣", "1" * 17, str(2 ** 53), "1e9", 123])
def test_at_haf_02_ac04_remind_bad_value_rejects_whole_request(tmp_path, value):
    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    state.patch(member, {"hide:alpha": entry("1")})
    before = state.get(member)
    with pytest.raises(Rejected, match="bad_state"):
        state.patch(member, {"remind:alpha/t": entry(value), "pin:alpha": entry("1")})
    assert state.get(member) == before


def test_at_haf_02_ac04_remind_keeps_the_latest_thousand(tmp_path):
    state, member = MemberStateStore(tmp_path), str(uuid.uuid4())
    doc = state.patch(member, {"remind:" + str(i): entry(str(1_000_000 + i), i) for i in range(1001)})
    kept = [key for key in doc["items"] if key.startswith("remind:")]
    assert len(kept) == 1000
    assert "remind:0" not in doc["items"] and "remind:1000" in doc["items"]
    # Other families are untouched by the remind cap.
    other = state.patch(member, {"bell:x": entry("1", 5), "pin:a": entry("1")})
    assert sum(key.startswith("remind:") for key in other["items"]) == 1000 and "bell:x" in other["items"]


def test_at_haf_02_ac05_gate_never_reads_or_writes_remind_keys():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    offenders = [str(path.relative_to(root)) for path in (root / "gate").rglob("*.py")
                 if "/tests/" not in str(path) and "remind:" in path.read_text()]
    assert offenders == []
