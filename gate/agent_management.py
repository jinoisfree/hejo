"""The provisioner owns agent definitions and their application. The door owns access and publication."""
import asyncio
from importlib import import_module
import logging
import re

from .connection_runtime import ActionJournal

FEATURE = "agent_management"
FAILURES = {"unsupported", "pending", "conflict", "invalid_brain", "invalid_name", "request_conflict", "failed"}
PROFILE = re.compile(r"[A-Za-z0-9_-]{1,128}")
log = logging.getLogger(__name__)


def discover(home):
    name = "hermes_facility.agent_management"
    try:
        module = import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name not in {"hermes_facility", name}:
            log.warning("agent_service_import_failed")
        return None
    except Exception:
        log.warning("agent_service_import_failed")
        return None
    try:
        return module.open_service(home)
    except Exception:
        log.warning("agent_service_open_failed")
        return None


class AgentManagement:
    def __init__(self, home, employees, document_validator):
        self.service = discover(home)
        self.employees = employees
        self.document_validator = document_validator
        self.audit = ActionJournal(home)

    def inspect(self):
        if self.service is None:
            return {"status": "unsupported"}
        document = self.service.snapshot()
        if document is None:
            return {"status": "unsupported"}
        if not self.document_validator.is_valid(document):
            return {"status": "failed"}
        serving = {employee["id"] for employee in self.employees()}
        agents = [entry for entry in document["agents"] if entry["id"] in serving]
        if len({entry["id"] for entry in agents}) != len(agents):
            return {"status": "failed"}
        return {"status": "ready", "document": {**document, "agents": agents}}

    def save(self, device, frame):
        if self.service is None:
            return {"status": "unsupported"}
        operation = frame["action"]
        name = frame["name"].strip()
        if not name or any(ord(character) < 32 for character in name):
            return {"status": "invalid_name"}
        fields = dict(request_id=frame["id"], action=operation, profile=frame.get("profile"),
                      revision=frame.get("revision"), name=name, brain=frame["brain"])
        audit = dict(device=device, profile=fields["profile"] or "", connection=FEATURE,
                     action=operation, job=frame["id"])
        self.audit.append(**audit, outcome="requested")
        try:
            result = self.service.save(**fields)
        except Exception:
            # The provisioner may have settled the request before losing its reply.
            log.warning("agent_service_save_failed action=%s", operation)
            result = {"status": "failed"}
        status = result.get("status") if isinstance(result, dict) else None
        if status == "saved":
            profile = result.get("profile")
            if (not isinstance(profile, str) or not PROFILE.fullmatch(profile)
                    or operation == "edit" and profile != fields["profile"]):
                status = "failed"
            elif not any(employee["id"] == profile for employee in self.employees()):
                status = "pending"
            else:
                self.audit.append(**{**audit, "profile": profile}, outcome=status)
                return {"status": status, "profile": profile}
        if not isinstance(status, str) or status not in FAILURES:
            status = "failed"
        self.audit.append(**audit, outcome=status)
        return {"status": status}

    async def perform(self, device, frame):
        try:
            if frame["action"] == "inspect":
                return await asyncio.to_thread(self.inspect)
            return await asyncio.to_thread(self.save, device, frame)
        except Exception:
            # Keep uncertain requests retryable and never expose external exceptions.
            log.warning("agent_service_request_failed action=%s", frame["action"])
            return {"status": "failed"}
