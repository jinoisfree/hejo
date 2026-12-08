"""Read-only view of each employee's brain (model and effort) for the composer.

The provisioner owns agent definitions; the door only reads its snapshot and passes on the employees it
serves. Nothing here writes: creating, editing or deleting agents is not part of this door.
"""
import asyncio
from importlib import import_module
import logging

FEATURE = "agent_management"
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

    async def perform(self, frame):
        if frame["action"] != "inspect":
            return {"status": "unsupported"}
        try:
            return await asyncio.to_thread(self.inspect)
        except Exception:
            # Never expose external exceptions; the app shows "미확인".
            log.warning("agent_service_request_failed action=inspect")
            return {"status": "failed"}
