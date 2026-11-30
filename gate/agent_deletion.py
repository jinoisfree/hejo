"""Durable orchestration for retiring an agent. The provisioner owns the profile."""
import asyncio
import json
import logging
from pathlib import Path
from uuid import UUID

from .files import UnknownFile
from .journal import HejoJournalError, atomic_write, fsync_directory

FEATURE = "agent_cleanup"
PAGES_FEATURE = "agent_cleanup_pages"
PAGE_SIZE = 128
log = logging.getLogger(__name__)


class AgentDeletion:
    def __init__(self, home, server):
        self.server = server
        self.adapter = server.adapter
        self.home = Path(home).resolve()
        self.directory = self.adapter.files.checked(self.home / "hejo" / "agent-operations")
        self.receipts = {}
        self.lock = asyncio.Lock()
        self.resume = asyncio.Event()
        if self.directory.exists():
            for path in self.directory.glob("*.json"):
                if str(UUID(path.stem)) != path.stem:
                    raise ValueError("invalid_operation_receipt")
                self.receipts[path.stem] = json.loads(self.adapter.files.checked(path).read_bytes())

    def owner_available(self):
        service = self.server.agent_management.service
        return all(callable(getattr(service, name, None)) for name in ("deletion_check", "quiesce", "purge"))

    def supported(self):
        return self.adapter.config.extra.get("agent_deletion_writes") is True and self.owner_available()

    def protected(self, profile):
        return profile.lower() in {"default", (getattr(self.adapter, "_owner_profile", None) or "default").lower()}

    def blocked(self, profile):
        return any(receipt["profile"] == profile for receipt in self.receipts.values())

    @property
    def history_locked(self):
        return any(receipt["phase"] == "history" for receipt in self.receipts.values())

    @property
    def generation(self):
        return max((r.get("generation", 0) for r in self.receipts.values() if r["phase"] == "done"), default=0)

    def purged(self):
        return [r for r in self.receipts.values() if r["mode"] == "permanent" and r["phase"] == "done"]

    def pages(self, since, generation):
        for receipt in sorted(self.purged(), key=lambda r: r["generation"]):
            if not since < receipt["generation"] <= generation:
                continue
            messages = receipt["messages"]
            yield [receipt["profile"]], messages[:PAGE_SIZE]
            for offset in range(PAGE_SIZE, len(messages), PAGE_SIZE):
                yield [], messages[offset:offset + PAGE_SIZE]

    def store(self, request_id, receipt, **changes):
        receipt = {**receipt, **changes}
        self.directory.mkdir(parents=True, mode=0o700, exist_ok=True)
        fsync_directory(self.directory.parent)
        atomic_write(self.directory / (request_id + ".json"), json.dumps(receipt, separators=(",", ":")).encode())
        self.receipts[request_id] = receipt
        return receipt

    def recover(self):
        # The listener and general file cleanup start only after interrupted history work.
        for request_id, receipt in self.receipts.items():
            if receipt["phase"] == "history":
                self.finish_history(request_id, receipt)

    async def recover_pending(self):
        delay = 1
        while True:
            unresolved = False
            async with self.lock:
                for request_id, receipt in tuple(self.receipts.items()):
                    if receipt["phase"] == "done":
                        continue
                    result = await self.advance(request_id, receipt)
                    if result["status"] == "removed":
                        await self.server.publish_roster(request_id)
                    else:
                        unresolved = True
            if unresolved:
                await asyncio.sleep(delay)
                delay = min(delay * 2, 30)
            else:
                delay = 1
                await self.resume.wait()
                self.resume.clear()

    @staticmethod
    async def call_owner(method, **fields):
        # Wait for the current owner call before releasing the operation lock on cancellation.
        task = asyncio.create_task(asyncio.to_thread(method, **fields))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            await asyncio.gather(task, return_exceptions=True)
            raise

    def finish_history(self, request_id, receipt):
        self.adapter.journal.clean_agent_rows(receipt["rows"])
        self.adapter.files.clean_agent_files(receipt["profile"], receipt["files"])
        self.store(request_id, receipt, phase="done", rows={}, files=[])

    async def run(self, conn, frame):
        profile, request_id = frame["profile"], frame["id"]
        try:
            canonical_id = str(UUID(request_id))
        except ValueError:
            canonical_id = None
        if canonical_id != request_id:
            return {"status": "request_conflict"}
        if self.protected(profile):
            return {"status": "protected_profile"}
        intent = {key: frame[key] for key in ("profile", "revision", "mode")}
        async with self.lock:
            receipt = self.receipts.get(request_id)
            if receipt is not None:
                if any(receipt[key] != value for key, value in intent.items()) or receipt["device"] != conn.device_id:
                    return {"status": "request_conflict"}
                if receipt["phase"] == "done":
                    return {"status": "removed", "profile": profile}
            if FEATURE not in conn.features or not self.server.room_membership_peer(conn):
                return {"status": "pending" if receipt is not None else "unsupported"}
            if receipt is None:
                if not self.supported():
                    return {"status": "unsupported"}
                fields = dict(device=conn.device_id, profile=profile, connection=FEATURE, action="delete", job=request_id)
                try:
                    status, receipt = await self.begin(request_id, intent, fields)
                except Exception:
                    log.warning("agent_delete_preflight_failed")
                    return {"status": "failed"}
                if receipt is None:
                    return {"status": status}
                self.resume.set()
            return await self.advance(request_id, receipt, conn)

    async def advance(self, request_id, receipt, conn=None):
        if receipt["phase"] != "history" and not self.owner_available():
            return {"status": "pending"}
        try:
            return await self.apply(conn, request_id, receipt)
        except (OSError, ValueError, HejoJournalError, UnknownFile):
            log.warning("agent_delete_pending")
        except Exception:
            log.warning("agent_delete_service_unavailable")
        return {"status": "pending"}

    async def begin(self, request_id, intent, fields):
        profile, permanent = intent["profile"], intent["mode"] == "permanent"
        service = self.server.agent_management.service
        async with self.adapter.files.lock, self.adapter._publish_lock:
            if self.blocked(profile) or any(r["phase"] != "done" for r in self.receipts.values()):
                return "conflict", None
            if profile not in {row["id"] for row in self.adapter.employees()}:
                return "conflict", None
            self.adapter.files.checked(self.home / "profiles" / profile)
            if permanent and self.adapter.hub.enabled and not await self.adapter.hub.cleanup_available():
                return "unsupported", None
            checked = await self.call_owner(service.deletion_check, **intent)
            if checked != "ready":
                return checked if checked in ("unsupported", "conflict") else "failed", None
            # Validate every path we may mutate before calling the external owner.
            plan = self.adapter.journal.agent_cleanup_plan(profile) if permanent else {}
            if permanent:
                self.adapter.files.check_agent_cleanup(profile, plan["files"])
            self.server.agent_management.audit.append(**fields, outcome="requested")
            return "pending", self.store(request_id, intent, device=fields["device"], phase="stopping", **plan,
                                         generation=self.generation + 1 if permanent else 0)

    async def apply(self, conn, request_id, receipt):
        intent = {key: receipt[key] for key in ("profile", "revision", "mode")}
        profile = receipt["profile"]
        service = self.server.agent_management.service

        if receipt["phase"] == "stopping":
            # A stopping runtime can finish a send through the normal publication path.
            # The receipt already fences its profile, so do not hold publication locks while waiting.
            if await self.call_owner(service.quiesce, request_id=request_id, **intent) != "stopped":
                return {"status": "pending"}
            parked = self.adapter.files.checked(self.home / "profiles" / profile / "gateway.parked")
            if not parked.is_file():
                return {"status": "pending"}
            runner = self.adapter.gateway_runner
            served = getattr(runner, "served_profile_names", None)
            if callable(served) and profile in served():
                return {"status": "pending"}
            receipt = self.store(request_id, receipt, phase="rooms")

        async with self.adapter.files.lock, self.adapter._publish_lock:
            result = await self.finish(conn, request_id, receipt)
        if result["status"] == "removed":
            try:
                self.server.agent_management.audit.append(device=receipt["device"], profile=profile, connection=FEATURE,
                                                          action="delete", job=request_id, outcome="removed")
            except OSError:
                log.warning("agent_delete_audit_failed")
        return result

    async def finish(self, conn, request_id, receipt):
        profile, permanent = receipt["profile"], receipt["mode"] == "permanent"
        service = self.server.agent_management.service
        if receipt["phase"] == "rooms":
            if permanent:
                plan = self.adapter.journal.agent_cleanup_plan(profile)
                self.adapter.files.check_agent_cleanup(profile, plan["files"])
                receipt = self.store(request_id, receipt, **plan)
            if any(profile in room["members"] and len(room["members"]) <= 2 for room in self.adapter.journal.rooms.values()):
                await self.server.close_legacy_room_peers()
            for room in tuple(self.adapter.journal.rooms.values()):
                if profile not in room["members"]:
                    continue
                members = [member for member in room["members"] if member != profile]
                lead = room["lead"] if room["lead"] in members else next(iter(members), None)
                row = {"v": 1, "type": "room", "room": {**room, "members": members, "lead": lead,
                                                         "archived": room["archived"] or not members}}
                await self.server.broadcast(await self.adapter.journal.append(row))
            if self.adapter.discord:
                self.adapter.discord.request_sync()
            receipt = self.store(request_id, receipt, phase="purging" if permanent else "done")

        if receipt["phase"] == "purging":
            if await self.call_owner(service.purge, request_id=request_id, profile=profile) != "purged":
                return {"status": "pending"}
            if self.adapter.files.checked(self.home / "profiles" / profile).exists():
                return {"status": "pending"}
            if self.adapter.hub.enabled and not await self.adapter.hub.purge_state(
                    receipt["generation"], profile, receipt["messages"]):
                return {"status": "pending"}
            # No other socket can keep a replay page containing pre-cleanup text.
            await self.server.close_cleanup_peers(except_conn=conn)
            receipt = self.store(request_id, receipt, phase="history")

        if receipt["phase"] == "history":
            if conn is None:
                await self.server.close_cleanup_peers(except_conn=None)
            self.finish_history(request_id, receipt)
        return {"status": "removed", "profile": profile}
