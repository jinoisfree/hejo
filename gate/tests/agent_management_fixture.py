"""Provisioner double for isolated HTTP, websocket and AppKit tests."""
import json
from pathlib import Path
from threading import Lock
from uuid import uuid4

from hermes_cli.profiles import create_profile

MODEL = {"provider": "fixture", "model": "local-model", "effort": "high"}


class Provisioner:
    def __init__(self, home):
        self.home = Path(home).resolve()
        self.path = self.home / "fixture-provisioner.json"
        self.lock = Lock()
        self.interrupt_next = False
        self.stop_ready = True
        self.purge_ready = True
        self.unsupported_retry = False
        self.unsupported_name = None
        if not self.path.exists():
            self.write({"agents": {name: {"name": name, "revision": "1", "brain": None}
                                   for name in ("alpha", "beta")}, "receipts": {}})

    def read(self):
        return json.loads(self.path.read_text())

    def write(self, state):
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(state))
        temporary.replace(self.path)

    def roster(self):
        with self.lock:
            return {profile: {"name": item["name"]} for profile, item in self.read()["agents"].items()}

    def snapshot(self):
        with self.lock:
            agents = [{"id": profile, "revision": item["revision"], "brain": item["brain"]}
                      for profile, item in self.read()["agents"].items()]
            return {"can_create": True, "agents": agents, "models": [MODEL]}

    def save(self, *, request_id, action, profile, revision, name, brain):
        with self.lock:
            state = self.read()
            intent = [action, profile, revision, name, brain]
            receipt = state["receipts"].get(request_id)
            if receipt is not None:
                if self.unsupported_retry:
                    self.unsupported_retry = False
                    return {"status": "unsupported"}
                return receipt["reply"] if receipt["intent"] == intent else {"status": "request_conflict"}
            if name == self.unsupported_name:
                return {"status": "unsupported"}
            agents = state["agents"]
            previous = agents.get(profile)
            if brain not in (None, MODEL) and (previous is None or brain != previous["brain"]):
                return {"status": "invalid_brain"}
            if action == "edit":
                if not previous or previous["revision"] != revision:
                    return {"status": "conflict"}
            else:
                profile = "fixture-" + uuid4().hex
                create_profile(profile, no_alias=True, no_skills=True)
            agents[profile] = {"name": name, "revision": str(int(previous["revision"]) + 1) if previous else "1",
                               "brain": brain}
            reply = {"status": "saved", "profile": profile}
            state["receipts"][request_id] = {"intent": intent, "reply": reply}
            self.write(state)
            if self.interrupt_next:
                self.interrupt_next = False
                raise OSError("fixture lost reply after commit")
            return reply

    def deletion_check(self, *, profile, revision, mode):
        record = self.read()["agents"].get(profile)
        return "ready" if record and record["revision"] == revision else "conflict"

    def quiesce(self, *, request_id, profile, revision, mode):
        from hermes_cli.profiles import parked_marker_path

        if not self.stop_ready:
            return "pending"
        with self.lock:
            state = self.read()
            stopped = state.setdefault("stopped", {})
            if stopped.get(request_id) == profile:
                return "stopped"
            previous = state["agents"].get(profile)
            if not previous or previous["revision"] != revision:
                return "conflict"
            parked_marker_path(self.home / "profiles" / profile).touch()
            del state["agents"][profile]
            stopped[request_id] = profile
            self.write(state)
        return "stopped"

    def purge(self, *, request_id, profile):
        import shutil

        if not self.purge_ready:
            return "pending"
        path = self.home / "profiles" / profile
        assert self.read()["stopped"][request_id] == profile and profile != "default"
        assert path.resolve().is_relative_to(self.home / "profiles") and not path.is_symlink()
        if path.exists():
            shutil.rmtree(path)
        return "purged"


def install_roster_double(monkeypatch, lookup):
    """Patch only the optional roster reader, leaving profile discovery and pictures real."""
    import sys
    from types import ModuleType

    if "hermes_facility" not in sys.modules:
        try:
            __import__("hermes_facility")
        except ModuleNotFoundError:
            package = ModuleType("hermes_facility")
            package.__path__ = []
            monkeypatch.setitem(sys.modules, "hermes_facility", package)
    module = ModuleType("hermes_facility.team_registry")
    module.roster = lookup
    monkeypatch.setitem(sys.modules, "hermes_facility.team_registry", module)
    monkeypatch.setattr(sys.modules["hermes_facility"], "team_registry", module, raising=False)
