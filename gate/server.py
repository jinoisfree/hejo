"""Address/auth boundary, websocket framing and per-device replay state."""
import asyncio
from dataclasses import dataclass, field
import hmac
import ipaddress
import json
import logging
import os
import secrets
import traceback
import time
from collections import deque
from pathlib import Path
from aiohttp import web, WSMsgType
from jsonschema import Draft202012Validator
from . import owner, reply_rules
from .auth import AuthRejected
from .agent_management import AgentManagement, FEATURE as AGENT_MANAGEMENT
from .agent_deletion import AgentDeletion, FEATURE as AGENT_CLEANUP, PAGES_FEATURE as AGENT_CLEANUP_PAGES
from .connection_manager import Connections
from .connections import ConnectionFailure
from .deadlines import Deadlines
from .files import MAX_FILE_BYTES, UnknownFile
from .shelf import Shelf
from .pictures import Pictures, MAX_PICTURE_BYTES, picture_address, valid_png
from .journal import HejoJournalError
from .history import HistorySession, HistoryError, encoded, PAGE_BYTES
from .history_queries import HistoryQueries, stamp
from .history_search import available as history_search_available
from .room_catalog import RoomCatalogUnsupported
from .room_delegation import RoomPolicy
from .room_delegation_prompt import delegation_detail, draft_delegations, split_prompt
from .room_permission_preview import MAX_PROMPT_BYTES, interpret, named_original_kinds
from .room_pins import MAX_PINS, ROOM_SHELF_PINS_META, encode_pins, valid_key as valid_pin_key
from .room_policy import ROOM_DELEGATIONS_META, ROOM_POLICY_META, StoredRoomPolicy, encode_delegations
from .rooms import ROOM_DESCRIPTION_PRESERVE, ROOM_MEMBERSHIP
from hermes_constants import get_hermes_home

SEND_TIMEOUT = 5.0
PONG_TIMEOUT = 30.0
log = logging.getLogger(__name__)
SCHEMA = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "hejo-wire-v1.json").read_text())
LIMITS = SCHEMA["x-limits"]
PIN_BODY_LIMIT = 1024
HISTORY_SCHEMA = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "hejo-history-v1.json").read_text())
HISTORY_VALIDATORS = {kind: Draft202012Validator({**HISTORY_SCHEMA, "oneOf": [{"$ref": "#/$defs/" + kind}]})
                      for kind in ("context", "query", "content")}
CLIENT_VALIDATOR = Draft202012Validator({**SCHEMA, "oneOf": [{"$ref": "#/$defs/clientFrame"}]})
AGENT_DOCUMENT = Draft202012Validator({**SCHEMA, "oneOf": [{"$ref": "#/$defs/agent_management_document"}]})
NETWORKS = tuple(ipaddress.ip_network(net) for net in
                 ("127.0.0.0/8", "::1/128", "100.64.0.0/10", "fd7a:115c:a1e0::/48"))


class BoundedWebSocket(web.WebSocketResponse):
    async def close(self, *, code=1000, message=b"", drain=True):
        # aiohttp enforces the bound while assembling fragments, before JSON parsing.
        if code == 1009 and not self.closed:
            try:
                await self.send_json({"v": 1, "type": "error", "code": "too_large", "ref": None})
            except (ConnectionError, RuntimeError):
                # The peer may still be sending or already disconnected. An error
                # frame is best effort; its failure must not skip the 1009 close.
                pass
        return await super().close(code=code, message=message, drain=drain)


def allowed_address(address):
    try:
        ip = ipaddress.ip_address(address)
        return any(ip in net for net in NETWORKS)
    except (ValueError, TypeError):
        return False


class FrameError(ValueError):
    def __init__(self, code, ref=None):
        self.ref = ref
        super().__init__(code)


@dataclass(eq=False)
class Connection:
    ws: object
    device_id: str
    replaying: bool = False
    queue: list = field(default_factory=list)
    overflow: bool = False
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    hub_token: str = None  # set for hub-issued sign-ins; re-checked with the hub while connected
    member_scope: str = None
    project_chief_request: bool = False
    features: set = field(default_factory=set)

    history: object = None
    pending_roster: dict | None = None

    @property
    def defer_ready(self):
        return bool(self.history and self.history.defer_ready and reply_rules.HISTORY_DEFER in self.features)
    command_waiters: set = field(default_factory=set)

    outgoing: deque = field(default_factory=deque)
    sender: object = None
    pong_deadline: float = None

    @property
    def project_followup(self):
        return self.member_scope is not None and {"rooms", "project_report_follow", "project_followup_for"} <= self.features

    @property
    def assignment_follow(self):
        return self.project_chief_request and self.project_followup and "project_assignment_follow" in self.features

    def enqueue(self, frame):
        done = asyncio.get_running_loop().create_future()
        if self.ws.closed:
            done.set_result(False)
            return done
        if len(self.outgoing) >= LIMITS['sync_queue']:
            done.set_result(False)
            asyncio.create_task(self.close())
            return done
        self.outgoing.append((frame, done))
        if self.sender is None or self.sender.done():
            self.sender = asyncio.create_task(self.drain())
        return done

    async def close(self, code=1000):
        try:
            await asyncio.wait_for(self.ws.close(code=code), 1.0)
        except (TimeoutError, ConnectionError, RuntimeError):
            transport = getattr(getattr(self.ws, '_req', None), 'transport', None)
            if transport is not None: transport.close()

    async def drain(self):
        try:
            while self.outgoing:
                frame, done = self.outgoing.popleft()
                success = False
                try:
                    if not self.ws.closed:
                        await asyncio.wait_for(self.ws.send_json(frame), SEND_TIMEOUT)
                        success = True
                except (TimeoutError, ConnectionError, RuntimeError):
                    await self.close()
                finally:
                    if not done.done(): done.set_result(success)
        finally:
            while self.outgoing:
                _, done = self.outgoing.popleft()
                if not done.done(): done.set_result(False)

    async def send(self, frame):
        await asyncio.shield(self.enqueue(frame))


class GateServer:
    def __init__(self, adapter):
        self.adapter = adapter
        self.connections = set()
        self.welcoming = set()
        self.room_membership_writes = adapter.config.extra.get('room_membership_writes') is True
        self.room_policy_preview_key = secrets.token_bytes(32)
        self.runner = None
        self.sites = []
        self.tasks = set()
        self.port = None
        self.local = None
        self.home = Path(get_hermes_home())
        self.deadlines = Deadlines(self.home)
        self.shelf = Shelf(self.home)
        self.admin_connections = Connections(self.home, adapter.employees, project=adapter)
        self.agent_management = AgentManagement(self.home, adapter.employees, AGENT_DOCUMENT)
        self.agent_deletion = AgentDeletion(self.home, self)
        runner = getattr(adapter, "_message_handler", None)
        runner = getattr(runner, "__self__", None)
        self.pictures = Pictures(self.home, getattr(getattr(runner, "config", None), "multiplex_profiles", True))

    async def start(self, listen, port):
        if not listen or any(not allowed_address(addr) for addr in listen):
            raise ValueError("listen_address_forbidden")
        app = web.Application(client_max_size=MAX_FILE_BYTES + LIMITS["frame_bytes"])
        app.router.add_get("/v1/ws", self.websocket)
        app.router.add_get("/v1/history/capabilities", self.history_capabilities)
        for kind in ("context", "query", "content"):
            app.router.add_post("/v1/history/" + kind, self.history_request)
        app.router.add_post("/v1/files", self.upload)
        app.router.add_get("/v1/files/{employee}/{file_id}", self.download)
        app.router.add_get("/v1/files/{employee}/{file_id}/metadata", self.file_metadata)
        app.router.add_get("/v1/owner", self.owner_profile)
        app.router.add_put("/v1/owner", self.owner_profile)
        app.router.add_route("GET", "/v1/pictures/{kind}/{identifier}", self.picture)
        app.router.add_route("PUT", "/v1/pictures/{kind}/{identifier}", self.picture)
        app.router.add_route("DELETE", "/v1/pictures/{kind}/{identifier}", self.picture)
        app.router.add_post("/v1/rooms/{room}/permission-preview", self.room_permission_preview)
        app.router.add_get("/v1/rooms/{room}/permission-policy", self.read_room_policy)
        app.router.add_put("/v1/rooms/{room}/permission-policy", self.save_room_policy)
        app.router.add_get("/v1/rooms/{room}/threads/{thread}/shelf/{employee}", self.room_shelf)
        app.router.add_put("/v1/rooms/{room}/threads/{thread}/shelf/{employee}/pins", self.room_shelf_pin)
        app.router.add_delete("/v1/rooms/{room}/threads/{thread}/shelf/{employee}/pins", self.room_shelf_pin)
        # Access logs contain no credential-bearing frame data or query strings.
        self.runner = web.AppRunner(app, access_log=None)
        await self.runner.setup()
        try:
            for address in listen:
                site = web.TCPSite(self.runner, address, port if self.port is None else self.port)
                await site.start()
                self.sites.append(site)
                self.port = site._server.sockets[0].getsockname()[1]
            from .local import LocalIngress
            self.local = LocalIngress(self.adapter, get_hermes_home())
            await self.local.start()
        except Exception:
            await self.stop()
            raise
        self.tasks.add(asyncio.create_task(self.maintenance()))

    async def stop(self):
        if self.local:
            await self.local.stop()
            self.local = None
        await self.deadlines.stop()
        await self.shelf.stop()
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        self.tasks.clear()
        await asyncio.gather(*(c.close() for c in self.connections | self.welcoming))
        if self.runner:
            await self.runner.cleanup()
            self.runner = None
        self.sites.clear()

    async def send_deadlines(self, conn, ref):
        try:
            result = await self.deadlines.list()
            await conn.send({'v': 1, 'type': 'deadlines_status', 'ref': ref, **result})
        except (ConnectionError, RuntimeError, TimeoutError):
            log.warning('deadlines_failed reason=connection_closed')

    async def send_shelf(self, conn, ref):
        served = {e['id'] for e in self.adapter.employees()} | {'default'}
        try:
            result = await self.shelf.read(served)
            await conn.send({'v': 1, 'type': 'shelf_status', 'ref': ref, **result})
        except (ConnectionError, RuntimeError, TimeoutError):
            log.warning('shelf_failed reason=connection_closed')

    async def send_deadline_close(self, conn, frame):
        employees = {e['id'] for e in self.adapter.employees()} | {'default'}
        try:
            result = await self.deadlines.close(conn.device_id, frame['employee'], frame['deadline'],
                                                frame['outcome'], employees)
            await conn.send({'v': 1, 'type': 'deadline_close_status', 'ref': frame['id'], **result})
        except (ConnectionError, RuntimeError, TimeoutError):
            log.warning('deadline_close_failed reason=connection_closed')

    async def http_auth(self, request, *, fresh=False):
        if self.agent_deletion.history_locked:
            raise web.HTTPServiceUnavailable()
        if not allowed_address(request.remote):
            raise web.HTTPForbidden()
        authorization = request.headers.get("Authorization", "")
        if not authorization.startswith("Bearer "):
            raise web.HTTPUnauthorized()
        try:
            return await self.authenticate(authorization[7:], fresh=fresh)
        except AuthRejected:
            raise web.HTTPUnauthorized() from None

    @staticmethod
    async def room_policy_input(request, *allowed_keys):
        if request.content_type != "application/json":
            raise web.HTTPUnsupportedMediaType()
        body_limit = MAX_PROMPT_BYTES * 6 + 256  # JSON may escape a character.
        try:
            await request.content.readexactly(body_limit + 1)
        except asyncio.IncompleteReadError as exc:
            body = exc.partial
        else:
            raise web.HTTPRequestEntityTooLarge(max_size=body_limit, actual_size=body_limit + 1)
        try:
            payload = json.loads(body)
            if not isinstance(payload, dict) or payload.keys() not in allowed_keys or not isinstance(payload.get("prompt"), str):
                raise ValueError("invalid preview input")
            prompt = payload["prompt"]
            size = len(prompt.encode("utf-8"))
        except (ValueError, RecursionError):
            raise web.HTTPBadRequest() from None
        if size > MAX_PROMPT_BYTES:
            raise web.HTTPRequestEntityTooLarge(max_size=MAX_PROMPT_BYTES, actual_size=size)
        return payload

    async def room_permission_catalog(self, request, prompt):
        room_id = request.match_info["room"]
        kinds = self.room_permission_original_kinds(room_id, prompt) if self.adapter.workshop_originals is not None else frozenset()
        if not kinds:
            return {}, None
        await self.http_auth(request, fresh=True)
        if self.active_room(room_id) is None:
            raise web.HTTPNotFound()
        revision = self.adapter.journal.room_revisions[room_id]
        return await self.lookup_workshop_originals(room_id, kinds), revision

    async def lookup_workshop_originals(self, room_id, kinds):
        provider = self.adapter.workshop_originals
        if provider is None or not kinds:
            return {}
        try:
            async with asyncio.timeout(5):
                catalog = await provider(room_id, kinds)
            if not isinstance(catalog, dict) or not catalog.keys() <= kinds:
                raise ValueError("invalid original catalog")
            for items in catalog.values():
                if not isinstance(items, dict) or not all(
                    isinstance(value, str) and value.strip() for item in items.items() for value in item
                ):
                    raise ValueError("invalid original entries")
        except Exception:
            # Missing, unsupported, or invalid authority cannot confirm an original.
            return {}
        return catalog

    def current_room_policy(self, room):
        stored = self.adapter.journal.room_policies.get(room["id"])
        return RoomPolicy(room.get("description", ""), stored.policy.permissions if stored else ())

    def saved_room_permission_prompt(self, room_id):
        stored = self.adapter.journal.room_policies.get(room_id)
        return split_prompt(stored.prompt)[0] if stored else None

    def room_permission_original_kinds(self, room_id, prompt):
        return named_original_kinds(prompt, saved_prompt=self.saved_room_permission_prompt(room_id))

    def interpret_room_permission(self, prompt, room, catalog):
        current = self.current_room_policy(room)
        saved_prompt = self.saved_room_permission_prompt(room["id"])
        return interpret(prompt, current, catalog=catalog, saved_prompt=saved_prompt)

    @staticmethod
    def room_policy_response(result):
        return web.json_response(result, headers={"Cache-Control": "no-store"})

    def room_policy_approval(self, room_id, device, revision, candidate, delegations=None):
        values = [room_id, device, revision, candidate.encode()]
        if delegations is not None:
            values.append(encode_delegations(delegations))
        binding = json.dumps(values, sort_keys=True, separators=(",", ":")).encode()
        return hmac.digest(self.room_policy_preview_key, binding, "sha256").hex()

    def pending_owner_delegation_edits(self, origin, edits):
        # The saved prompt is a record of completed commands. Current rules are
        # authoritative for those lines, even if a room name now resolves differently.
        stored = self.adapter.journal.room_policies.get(origin)
        saved_lines = set(split_prompt(stored.prompt)[1]) if stored else set()
        return [line for line in edits if line not in saved_lines]

    async def owner_delegation_catalog(self, request, edits):
        if not edits:
            return {}
        await self.http_auth(request, fresh=True)
        origin = request.match_info["room"]
        if self.active_room(origin) is None:
            raise web.HTTPNotFound()
        journal = self.adapter.journal
        edits = self.pending_owner_delegation_edits(origin, edits)
        try:
            _, checks = draft_delegations(origin, edits, journal.rooms, journal.room_delegations.get(origin, ()))
        except ValueError:
            return {}
        kinds_by_room = {}
        for target, kind, _ in checks:
            kinds_by_room.setdefault(target, set()).add(kind)
        catalogs = await asyncio.gather(*(self.lookup_workshop_originals(target, frozenset(kinds))
                                          for target, kinds in kinds_by_room.items()))
        return dict(zip(kinds_by_room, catalogs, strict=True))

    def owner_room_permission_candidate(self, room, prompt, ordinary, edits, catalog, original_catalogs):
        if edits and not ordinary.strip():
            result, policy = {"status": "preview", "detail": ""}, self.current_room_policy(room)
        else:
            result, policy = self.interpret_room_permission(ordinary, room, catalog)
        if policy is None:
            return result, None, None
        candidate = StoredRoomPolicy(prompt, policy)
        if not edits:
            return result, candidate, None

        journal = self.adapter.journal
        current = journal.room_delegations.get(room["id"], ())
        try:
            pending = self.pending_owner_delegation_edits(room["id"], edits)
            rules, checks = draft_delegations(room["id"], pending, journal.rooms, current)
        except ValueError as exc:
            return {"status": "rewrite", "detail": str(exc)}, None, None
        for target, kind, item in checks:
            listed = original_catalogs.get(target, {}).get(kind)
            if listed is None:
                return {"status": "unavailable", "detail": "대상 방의 원본 ID를 확인할 수 없어요."}, None, None
            if item not in listed:
                return {"status": "rewrite", "detail": "대상 방에서 확인된 공방 원본 ID를 적어 주세요."}, None, None
        before, after = delegation_detail(current, journal.rooms), delegation_detail(rules, journal.rooms)
        changed = frozenset(rules) != frozenset(current)
        heading = "관리실 위임 · 변경" if changed else "관리실 위임 · 유지"
        result["detail"] = "\n".join(filter(None, (result["detail"], heading, "현재", before, "변경 후", after)))
        if not changed and not ordinary.strip():
            return result, None, None
        return result, candidate, rules if changed else None

    async def room_permission_preview(self, request):
        await self.http_auth(request)
        payload = await self.room_policy_input(request, {"prompt"}, {"prompt", "prepare"})
        if "prepare" in payload and payload["prepare"] is not True:
            raise web.HTTPBadRequest()
        ordinary, edits = split_prompt(payload["prompt"])
        catalog, lookup_revision = await self.room_permission_catalog(request, ordinary)
        original_catalogs = await self.owner_delegation_catalog(request, edits)
        device, _ = await self.http_auth(request, fresh=True)
        room = self.active_room(request.match_info["room"])
        if room is None:
            raise web.HTTPNotFound()
        revision = self.adapter.journal.room_revisions[room["id"]]
        if lookup_revision is not None and lookup_revision != revision:
            raise web.HTTPConflict()
        result, candidate, rules = self.owner_room_permission_candidate(
            room, payload["prompt"], ordinary, edits, catalog, original_catalogs,
        )
        if candidate is not None and "prepare" in payload:
            result["approval"] = self.room_policy_approval(room["id"], device, revision, candidate, rules)
        return self.room_policy_response(result)

    def room_policy_state(self, room):
        journal = self.adapter.journal
        stored = journal.room_policies.get(room["id"])
        state = {"revision": journal.room_revisions[room["id"]], "prompt": stored.prompt if stored else None,
                 "scopes": stored.encode()["scopes"] if stored else {}}
        if room["id"] in journal.room_delegations:
            state["delegation_detail"] = delegation_detail(journal.room_delegations[room["id"]], journal.rooms)
        return state

    async def read_room_policy(self, request):
        await self.http_auth(request, fresh=True)
        room = self.active_room(request.match_info["room"])
        if room is None:
            raise web.HTTPNotFound()
        return self.room_policy_response(self.room_policy_state(room))

    async def save_room_policy(self, request):
        await self.http_auth(request)
        payload = await self.room_policy_input(request, {"prompt", "approval", "reauth"})
        approval = payload["approval"]
        if (not isinstance(approval, str) or len(approval) != 64
                or any(character not in "0123456789abcdef" for character in approval)):
            raise web.HTTPBadRequest()
        if payload["reauth"] is not True:
            raise web.HTTPForbidden()
        ordinary, edits = split_prompt(payload["prompt"])
        catalog, lookup_revision = await self.room_permission_catalog(request, ordinary)
        original_catalogs = await self.owner_delegation_catalog(request, edits)
        async with self.adapter.files.lock, self.adapter._publish_lock:
            device, _ = await self.http_auth(request, fresh=True)
            room_id = request.match_info["room"]
            room = self.active_room(room_id)
            if room is None:
                raise web.HTTPNotFound()
            journal = self.adapter.journal
            revision = journal.room_revisions[room_id]
            if lookup_revision is not None and lookup_revision != revision:
                raise web.HTTPConflict()
            _, candidate, rules = self.owner_room_permission_candidate(
                room, payload["prompt"], ordinary, edits, catalog, original_catalogs,
            )
            if candidate is None:
                raise web.HTTPConflict()
            if not hmac.compare_digest(approval, self.room_policy_approval(room_id, device, revision, candidate, rules)):
                raise web.HTTPConflict()
            audit = dict(device=device, profile="", connection="room_permission", action="save",
                         job=room_id, expected=revision)
            state = await self.commit_room_policy(room, candidate, audit, rules)
        return self.room_policy_response(state)

    async def commit_room_policy(self, room, candidate, audit, delegations=None):
        """Commit a validated candidate while the caller holds file and publication locks."""
        frame = {"v": 1, "type": "room", "room": {**room, "description": candidate.policy.instructions}}
        self.adapter._validate_frame(frame)
        internal = {ROOM_POLICY_META: candidate.encode()}
        if delegations is not None:
            internal[ROOM_DELEGATIONS_META] = encode_delegations(delegations)
        try:
            self.agent_management.audit.append(**audit, outcome="requested")
            committed = await self.adapter.journal.append(frame, internal)
        except (OSError, HejoJournalError):
            raise web.HTTPServiceUnavailable() from None
        try:
            self.agent_management.audit.append(**audit, outcome="saved")
        except OSError:
            log.warning("room_permission_audit_failed")
        await self.broadcast(committed)
        return self.room_policy_state(frame["room"])

    def active_room(self, room_id):
        room = self.adapter.journal.rooms.get(room_id)
        return room if room is not None and not room.get("archived") else None

    def shelf_member(self, room_id, employee):
        room = self.active_room(room_id)
        return (room is not None and employee in room["members"]
                and any(person["id"] == employee for person in self.adapter.employees()))

    def shelf_scope_allowed(self, room_id, employee, thread):
        return self.shelf_member(room_id, employee) and self.adapter.journal.has_live_thread(room_id, thread)

    async def shelf_items(self, request, room_id, employee, thread, headers):
        """The owner's view of one employee's shelf in one room thread.

        Authentication, membership and the live thread are checked before the catalog child runs and again before
        its answer leaves, so a revoked device or a deleted thread never receives an item.
        """
        if not self.shelf_scope_allowed(room_id, employee, thread):
            raise web.HTTPForbidden(headers=headers)
        provider = self.adapter.room_catalog
        if provider is None:
            raise web.HTTPNotImplemented(headers=headers)

        async def lookup():
            return await provider(room_id, employee, thread)

        pending = asyncio.create_task(lookup())
        try:
            async with asyncio.timeout(5):
                while not pending.done():
                    transport = request.transport
                    if transport is None or transport.is_closing():
                        raise asyncio.CancelledError
                    await asyncio.wait({pending}, timeout=.05)
                items = pending.result()
            projected = []
            for item in items:
                kind, identifier, title = item["kind"], item["id"], item["title"]
                if kind not in ("tool", "guidebook") or not all(isinstance(value, str) and value for value in (identifier, title)):
                    raise ValueError("invalid catalog item")
                projected.append({"kind": kind, "id": identifier, "title": title})
        except RoomCatalogUnsupported:
            raise web.HTTPNotImplemented(headers=headers) from None
        except Exception:
            raise web.HTTPServiceUnavailable(headers=headers) from None
        finally:
            if not pending.done():
                pending.cancel()
            await asyncio.gather(pending, return_exceptions=True)
        await self.http_auth(request, fresh=True)
        if not self.shelf_scope_allowed(room_id, employee, thread):
            raise web.HTTPForbidden(headers=headers)
        return projected

    async def room_shelf(self, request):
        await self.http_auth(request, fresh=True)
        room_id, employee = request.match_info["room"], request.match_info["employee"]
        headers = {"Cache-Control": "no-store"}
        thread = request.match_info["thread"]
        projected = await self.shelf_items(request, room_id, employee, thread, headers)
        pins = set(self.adapter.journal.room_shelf_pins.get(room_id, ()))
        return web.json_response(
            {"items": [{**item, "pinned": (item["kind"], item["id"]) in pins} for item in projected]}, headers=headers)

    @staticmethod
    async def room_shelf_pin_input(request, headers):
        """The one pin named by the body: exactly {"kind", "id"}; anything else is 400."""
        try:
            if request.content_type != "application/json":
                raise ValueError("pin input must be JSON")
            raw = await request.content.read(PIN_BODY_LIMIT + 1)
            if len(raw) > PIN_BODY_LIMIT:
                raise ValueError("pin input too large")
            body = json.loads(raw)
            if not isinstance(body, dict) or set(body) != {"kind", "id"} or not valid_pin_key(body["kind"], body["id"]):
                raise ValueError("invalid pin")
        except (ValueError, RecursionError, UnicodeDecodeError):
            raise web.HTTPBadRequest(headers=headers) from None
        return body["kind"], body["id"]

    async def room_shelf_pin(self, request):
        """Pin (PUT) or unpin (DELETE) one shelf reference of a room. The gate alone writes it (05A write contract)."""
        await self.http_auth(request, fresh=True)
        room_id, employee = request.match_info["room"], request.match_info["employee"]
        thread = request.match_info["thread"]
        headers = {"Cache-Control": "no-store"}
        key = await self.room_shelf_pin_input(request, headers)
        pin = request.method == "PUT"
        if pin:
            # Only what the owner can see for this employee right now may be pinned; checked again at the write.
            items = await self.shelf_items(request, room_id, employee, thread, headers)
            if not any((item["kind"], item["id"]) == key for item in items):
                raise web.HTTPForbidden(headers=headers)
        elif not self.shelf_scope_allowed(room_id, employee, thread):
            raise web.HTTPForbidden(headers=headers)
        async with self.adapter.files.lock, self.adapter._publish_lock:
            await self.http_auth(request, fresh=True)
            room = self.active_room(room_id)
            if room is None or not room["members"] or not self.shelf_scope_allowed(room_id, employee, thread):
                raise web.HTTPForbidden(headers=headers)
            current = self.adapter.journal.room_shelf_pins.get(room_id, ())
            wanted = current if (key in current) == pin else (
                (*current, key) if pin else tuple(item for item in current if item != key))
            if wanted != current:
                if len(wanted) > MAX_PINS:
                    raise web.HTTPBadRequest(headers=headers)
                try:
                    await self.adapter.record_held({"v": 1, "type": "room", "room": room},
                                                   {ROOM_SHELF_PINS_META: encode_pins(wanted)})
                except (HejoJournalError, OSError, ValueError):
                    raise web.HTTPServiceUnavailable(headers=headers) from None
        return web.Response(status=204, headers=headers)

    async def history_capabilities(self, request):
        if not allowed_address(request.remote):
            return web.json_response({'code': 'auth', 'request': None, 'retryable': False}, status=403)
        if not history_search_available():
            return web.json_response({'code': 'unavailable', 'request': None, 'retryable': True}, status=503)
        return web.json_response({'version': 1, 'mode': 'history-v1', 'limits': HISTORY_SCHEMA['x-limits']},
                                 headers={'Cache-Control': 'no-store', 'X-Hejo-History-Defer': reply_rules.HISTORY_DEFER})

    async def history_request(self, request):
        ref = None
        try:
            device, hub_token = await self.http_auth(request)
            kind = request.path.rsplit('/', 1)[-1]
            limit = HISTORY_SCHEMA['x-limits']['context_bytes' if kind == 'context' else 'query_bytes']
            body = bytearray()
            async for chunk in request.content.iter_chunked(16384):
                body.extend(chunk)
                if len(body) > limit:
                    raise HistoryError('too_large', 413)
            try:
                document = json.loads(body, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
            except (ValueError, UnicodeError, RecursionError):
                raise HistoryError('invalid_query') from None
            if not HISTORY_VALIDATORS[kind].is_valid(document):
                raise HistoryError('invalid_query')
            try:
                encoded(document)  # Reject non-finite numbers and unpaired Unicode surrogates.
            except (ValueError, UnicodeError, RecursionError):
                raise HistoryError('invalid_query') from None
            ref = document.get('request')
            conn = next((c for c in self.connections if c not in self.welcoming and c.history is not None
                         and c.history.token == document['session'] and not c.ws.closed), None)
            if conn is None:
                raise HistoryError('session_expired', 409)
            if conn.device_id != device or bool(conn.hub_token) != bool(hub_token):
                raise HistoryError('auth', 403)
            session = conn.history
            rooms = {e['id'] for e in self.adapter.employees()} | set(self.adapter.journal.rooms)
            rooms.update(r["profile"] for r in self.agent_deletion.receipts.values()
                         if r["mode"] == "preserve" and r["phase"] == "done")
            if kind == 'context':
                if document.get('deferReady') and reply_rules.HISTORY_DEFER not in conn.features:
                    raise HistoryError('invalid_query')
                context = session.set_context(document, rooms)
                result = {'context': context.token, 'generation': document['generation'],
                          'memberRevision': document['memberRevision']}
            elif kind == 'content':
                result = session.content(document['ref'], document.get('cursor'), rooms=rooms)
            else:
                context = session.context(document['context'])
                if len(document.get('query', '').encode()) > HISTORY_SCHEMA['x-limits']['query_text_bytes']:
                    raise HistoryError('too_large', 413)
                result = await self.history_query(session, context, document, rooms)
            if conn not in self.connections or conn.history is not session or conn.ws.closed:
                raise HistoryError('session_expired', 409)
            if kind == 'query':
                session.context(document['context'])
            payload = encoded(result)
            if len(payload) > PAGE_BYTES:
                raise HistoryError('too_large', 413)
            return web.Response(body=payload, content_type='application/json', headers={'Cache-Control': 'no-store'})
        except web.HTTPException as error:
            if error.status not in (401, 403):
                raise
            return web.json_response({'code': 'auth', 'request': None, 'retryable': False}, status=error.status)
        except HistoryError as error:
            return web.json_response({'code': error.code, 'request': ref,
                                      'retryable': error.status == 503}, status=error.status)

    async def history_query(self, session, context, document, rooms):
        kind, scope = document['kind'], document['scope']
        if scope != 'home' and scope not in rooms:
            raise HistoryError('target_missing', 404)
        allowed = set(context.document['home']) & rooms if scope == 'home' else {scope}
        if document.get('mode') == 'sidebar' and kind in ('overview', 'read_plan', 'notices'):
            if scope != 'home' or kind == 'read_plan' and document.get('action') != 'seed':
                raise HistoryError('invalid_query')
            allowed = rooms
        result = {'session': session.token, 'context': context.token, 'request': document['request'],
                  'through': session.index.head, 'items': [], 'next': None, 'complete': True}
        if not hasattr(context, 'queries'):
            context.queries = HistoryQueries(session.index, context)
        queries = context.queries
        if kind in ('messages', 'copy', 'asks') or kind == 'resolve' and isinstance(document.get('target'), dict):
            target = document.get('target')
            if not isinstance(target, dict) or target['room'] not in allowed:
                raise HistoryError('invalid_query')
            if kind == 'copy' and document.get('action') == 'finalize':
                return {**result, **session.finish_copy(document.get('copyRef'), context=context.token, key=(target['room'], target['thread']))}
            key = (target['room'], target['thread'])
            if kind == 'asks':
                if 'cursor' not in document and next(session.index.ids(key), None) is None:
                    raise HistoryError('target_missing', 404)
                return session.rows(document, queries.asks(key))
            root = await queries.summary(key)
            if root is None:
                raise HistoryError('target_missing', 404)
            page = session.messages(context=context.token, request=document['request'],
                                    key=(target['room'], target['thread']), limit=document.get('limit', 50),
                                    cursor=document.get('cursor'), copy=kind == 'copy', anchor=document.get('anchor'))
            page['root'] = root
            return page
        if kind == 'message_state':
            if not context.document['ready']:
                raise HistoryError('context_not_ready', 409)
            from .history_queries import thinking
            for identifier in document['target']:
                key = session.index._keys.get(identifier)
                item = session.index.resolve(identifier) if key and key[0] in rooms else None
                state = {'id': identifier, 'status': 'missing'}
                if item and item.get('deleted'):
                    state = {'id': identifier, 'status': 'deleted', 'revision': item['revision']}
                elif item:
                    state = {'id': identifier, 'status': 'present',
                             'key': {'room': key[0], 'thread': key[1]},
                             'seq': item['seq'], 'revision': item['revision'],
                             'read': item['revision'] <= max(context.read('read:'+key[0]),
                                                            context.read('thread:'+key[0]+'/'+key[1])),
                             'eligible': item['role'] == 'employee' and not thinking(item['text'])}
                if session.defer_ready and context.defer_ready and state['status'] == 'present':
                    projected = session.index.resolve(identifier, include_policy=True)
                    if projected and reply_rules.defer_decision(projected):
                        answer = projected.get('answer')
                        state['finalDecision'] = bool(answer and answer.get('role') in ('approve', 'reject'))
                result['items'].append(state)
            return result
        if kind in ('receipt', 'resolve'):
            target = document.get('target')
            if not isinstance(target, list):
                raise HistoryError('invalid_query')
            for identifier in target:
                if kind == 'receipt':
                    item = session.index.receipt(identifier)
                    if 'key' in item and item['key']['room'] not in allowed:
                        item = {'client_msg_id': identifier, 'status': 'not_found'}
                else:
                    item = session.index.present(identifier, defer_ready=session.defer_ready and context.defer_ready)
                    key = session.index._keys.get(identifier)
                    if key is not None and key[0] not in allowed:
                        item = None
                    item = item or {'msg_id': identifier, 'missing': True}
                    if len(encoded(item)) > (PAGE_BYTES - 4096) // len(target):
                        item = {'msg_id': identifier, 'revision': item['revision'],
                                'contentRef': session.content_ref(identifier, item['revision'])}
                result['items'].append(item)
            return result
        if kind == 'read_plan':
            # Cursor pages reuse the complete original plan, even if live messages
            # or thread membership changed after its first page.
            values = [] if document.get('cursor') else await queries.read_plan(
                sorted(allowed), document.get('action'), document.get('target'))
            if len(encoded(values)) > 1024 * 1024:
                raise HistoryError('too_large', 413)
            result = session.rows(document, values, freeze=True)
            result['action'] = document.get('action')
            result['changes'] = {item['id']: item['value'] for item in result.pop('items')}
            return result
        if kind == 'questions':
            if scope != 'home':
                raise HistoryError('invalid_query')
            return session.rows(document, await queries.questions(sorted(rooms)))
        if kind == 'search':
            mode = document.get('mode', 'groups')
            if mode not in ('groups', 'sidebar', 'room'):
                raise HistoryError('unsupported_query')
            if mode == 'room' and scope == 'home':
                raise HistoryError('invalid_query')
            # Workspace and sidebar search cover every authorized room, independent of home filters.
            if mode in ('groups', 'sidebar') and scope == 'home':
                allowed = rooms
            values = await queries.search(document.get('query', ''), sorted(allowed), mode)
            return session.rows(document, values)
        if kind in ('threads', 'overview', 'notices'):
            summaries = await queries.summaries(sorted(allowed))
            notices = queries.notices(summaries)
            totals = {'unread': sum(s['unread'] for s in summaries),
                      'questions': sum(n['questions'] for n in notices),
                      'alerts': sum(not n['questions'] for n in notices)}
            expiries = [s['nextNoticeExpiry'] for s in summaries if s['nextNoticeExpiry'] is not None]
            totals['nextNoticeExpiry'] = min(expiries, default=None)
            if kind == 'notices':
                return session.rows(document, notices, totals=totals)
            if kind == 'overview':
                values = []
                for room in sorted(allowed):
                    scoped = [s for s in summaries if s['key']['room'] == room]
                    scoped_notices = [n for n in notices if n['key']['room'] == room]
                    values.append({'id': room, 'unread': sum(s['unread'] for s in scoped),
                                   'questions': sum(n['questions'] for n in scoped_notices),
                                   'alerts': sum(not n['questions'] for n in scoped_notices),
                                   'latestSeq': max((s['latestSeq'] for s in scoped), default=0),
                                   'latestActivity': max((s['sidebarActivity'] for s in scoped), default=0)})
                return session.rows(document, values, totals=totals)
            if document.get('mode') == 'selection':
                summaries.sort(key=lambda s: (-s['latestSeq'], s['key']['thread']))
                older = False
            elif document.get('mode') is not None:
                raise HistoryError('invalid_query')
            elif scope == 'home':
                summaries.sort(key=lambda s: (stamp(s['lastTime']), s['key']['thread']))
                older = True
            else:
                summaries.sort(key=lambda s: s['rootSeq'])
                older = True
            return session.rows(document, summaries, older=older, totals=totals)
        raise HistoryError('unsupported_query')

    async def upload(self, request):
        await self.http_auth(request)
        employee = request.query.get("employee", "")
        if employee not in {e["id"] for e in self.adapter.employees()}:
            raise web.HTTPBadRequest(text="unknown_employee")
        try:
            reader = await request.multipart()
            part = await reader.next()
            if part is None or part.name != "file" or not part.filename:
                raise ValueError("invalid_upload")
            async def chunks():
                while chunk := await part.read_chunk(65536):
                    yield chunk
            info = await self.adapter.files.stage(employee, part.filename, chunks())
            return web.json_response(info)
        except ValueError as exc:
            if str(exc) == "too_large":
                raise web.HTTPRequestEntityTooLarge(max_size=MAX_FILE_BYTES, actual_size=MAX_FILE_BYTES + 1) from None
            raise web.HTTPBadRequest(text="invalid_upload") from None
        except OSError:
            log.error("attachment_upload_failed")
            raise web.HTTPInternalServerError() from None

    async def file_metadata(self, request):
        await self.http_auth(request)
        try:
            _, entry, timestamp = self.adapter.files.registered_entry(request.match_info["employee"], request.match_info["file_id"])
        except (UnknownFile, OSError):
            raise web.HTTPNotFound() from None
        if not isinstance(timestamp, str) or not timestamp:
            raise web.HTTPNotFound()
        return web.json_response({"file": {key: entry[key] for key in ("file_id", "name", "mime", "size")}, "ts": timestamp})

    async def download(self, request):
        await self.http_auth(request)
        try:
            path, mime = self.adapter.files.registered(request.match_info["employee"], request.match_info["file_id"])
        except (UnknownFile, OSError):
            raise web.HTTPNotFound() from None
        return web.FileResponse(path, headers={"Content-Type": mime, "X-Content-Type-Options": "nosniff"})

    def roster_frame(self, ref, profile):
        return {"v": 1, "type": "roster", "ref": ref,
                "employees": self.adapter.employees(), "owner": profile}

    async def owner_profile(self, request):
        await self.http_auth(request)
        if request.method == "PUT":
            try:
                data = await request.json()
                if not isinstance(data, dict) or "name" not in data:
                    raise ValueError("invalid_name")
                owner.write_name(self.home, data["name"])
            except (ValueError, RecursionError):
                raise web.HTTPBadRequest(text="invalid_name") from None
            except OSError:
                log.error("owner_profile_write_failed")
                raise web.HTTPInternalServerError() from None
        profile = owner.profile(self.home)
        if request.method == "PUT":
            await self.broadcast(self.roster_frame("owner", profile))
        return web.json_response({"ok": True, "owner": profile})

    async def picture(self, request):
        await self.http_auth(request)
        identifier = request.match_info["identifier"]
        if request.match_info["kind"] == "room" and not identifier.startswith(("home-", "section-")) and request.method != "GET":
            async with self.adapter.files.lock, self.adapter._publish_lock:
                room = self.adapter.journal.rooms.get(identifier)
                if room is None:
                    raise web.HTTPNotFound()
                if not room['members'] or (len(room['members']) == 1 and not self.room_membership_writes):
                    raise web.HTTPConflict(text='room_read_only')
                path = self.pictures.path("room", identifier)
                before = path.read_bytes() if path.is_file() else None
                response = await self._picture(request)
                picture = json.loads(response.body)["picture"]
                try:
                    saved = await self.adapter.journal.append({"v": 1, "type": "room", "room": {**room, "picture": picture}})
                except HejoJournalError:
                    if before is None:
                        self.pictures.delete("room", identifier)
                    else:
                        self.pictures.put("room", identifier, before)
                    raise web.HTTPInternalServerError(text="journal_write_failed") from None
                await self.broadcast(saved)
                return response
        return await self._picture(request)

    async def _picture(self, request):
        kind, identifier = request.match_info["kind"], request.match_info["identifier"]
        if kind == "owner" and identifier != "owner":
            raise web.HTTPNotFound()
        if kind == "employee" and identifier not in {e["id"] for e in self.adapter.employees()}:
            raise web.HTTPNotFound()
        if kind == "room" and not identifier.startswith(("home-", "section-")) and identifier not in self.adapter.journal.rooms:
            raise web.HTTPNotFound()
        try:
            picture = None
            if request.method == "GET":
                path = self.pictures.path(kind, identifier)
                if not path.is_file():
                    raise KeyError("unknown_picture")
                return web.FileResponse(path, headers={"Content-Type": "image/png", "X-Content-Type-Options": "nosniff"})
            if request.method == "PUT":
                data = bytearray()
                async for chunk in request.content.iter_chunked(65536):
                    data.extend(chunk)
                    if len(data) > MAX_PICTURE_BYTES:
                        raise web.HTTPRequestEntityTooLarge(max_size=MAX_PICTURE_BYTES, actual_size=len(data))
                if not valid_png(bytes(data)):
                    raise web.HTTPUnsupportedMediaType(text="invalid_picture")
                path = self.pictures.put(kind, identifier, bytes(data))
                picture = picture_address(kind, identifier, path)
            else:
                self.pictures.delete(kind, identifier)
            result = {"ok": True, "picture": picture}
            if kind in {"employee", "owner"}:
                profile = owner.profile(self.home)
                await self.publish_roster("owner" if kind == "owner" else "picture")
                if kind == "owner":
                    result["owner"] = profile
            return web.json_response(result)
        except KeyError:
            raise web.HTTPNotFound() from None
        except OSError:
            log.error("picture_write_failed")
            raise web.HTTPInternalServerError() from None

    async def maintenance(self):
        ticks = 0
        while True:
            await asyncio.sleep(0.5)
            try:
                devices = self.adapter.auth.devices()
            except (OSError, ValueError, KeyError, TypeError):
                log.error("auth_store_unavailable")
                await asyncio.gather(*(c.close(code=1008) for c in tuple(self.connections)))
                continue
            revoked = [conn for conn in tuple(self.connections)
                       if conn.hub_token is None and devices.get(conn.device_id, {}).get("revoked", True)]
            if ticks and ticks % 60 == 0:
                for conn in tuple(self.connections):
                    if conn.hub_token is not None:
                        try:
                            await self.adapter.hub.verify(conn.hub_token, fresh=True, allow_cached=True)
                        except AuthRejected as exc:
                            if exc.reason == 'hub_unavailable':
                                await conn.close(code=1001)
                            else:revoked.append(conn)
            await asyncio.gather(*(conn.close(code=1008) for conn in revoked))
            for conn in tuple(self.connections - set(revoked)):
                if conn.pong_deadline is not None and time.monotonic() >= conn.pong_deadline:
                    await conn.close()
                elif ticks and ticks % 60 == 0:
                    conn.pong_deadline = time.monotonic() + PONG_TIMEOUT
                    conn.enqueue({"v": 1, "type": "ping"})
            try:
                self.admin_connections.secrets.purge()
            except (OSError,ValueError,KeyError):
                log.error("connection_undo_cleanup_failed")
            ticks += 1

    async def error(self, code, ref=None, conn=None):
        frame = {"v": 1, "type": "error", "code": code, "ref": ref}
        if conn:
            await conn.send(frame)
        else:
            await self.broadcast(frame)

    async def publish_roster(self, ref):
        await self.broadcast(self.roster_frame(ref, owner.profile(self.home)))
        if self.adapter.discord:
            self.adapter.discord.request_sync()

    async def manage_agent(self, conn, credential, frame):
        result = {"status": "unsupported"}
        generation = self.agent_deletion.generation
        runner = self.adapter.gateway_runner
        tracks_live = runner is None or callable(getattr(runner, "served_profile_names", None))
        if AGENT_MANAGEMENT in conn.features and tracks_live:
            try:
                if frame["action"] != "inspect":
                    device, _ = await self.authenticate(credential, fresh=True)
                    if device != conn.device_id:
                        raise AuthRejected("revoked")
                if frame["action"] == "delete":
                    result = await self.agent_deletion.run(conn, frame)
                else:
                    if frame["action"] == "inspect":
                        result = await self.agent_management.perform(conn.device_id, frame)
                    else:
                        async with self.agent_deletion.lock:
                            if self.agent_deletion.history_locked or self.agent_deletion.blocked(frame.get("profile")):
                                result = {"status": "conflict"}
                            else:
                                result = await self.agent_management.perform(conn.device_id, frame)
                if result["status"] == "ready" and AGENT_CLEANUP in conn.features and self.agent_deletion.supported():
                    result["document"]["can_delete"] = True
            except AuthRejected:
                result = {"status": "unauthorized"}
        if result["status"] in {"saved", "removed"}:
            await self.publish_roster(frame["id"])
        reply = {"v": 1, "type": "agent_manage_result", "ref": frame["id"], **result}
        if len(json.dumps(reply)) > LIMITS["frame_bytes"]:
            reply = {"v": 1, "type": "agent_manage_result", "ref": frame["id"], "status": "failed"}
        await conn.send(reply)
        if generation != self.agent_deletion.generation:
            await conn.close(code=1012)

    async def close_cleanup_peers(self, except_conn):
        peers = (self.connections | self.welcoming) - {except_conn}
        if except_conn is not None:
            # Invalidate the requesting socket's HTTP session before rewriting the index.
            # Its websocket stays open only for the result of the delete command.
            except_conn.history = None
        self.connections.difference_update(peers)
        self.welcoming.difference_update(peers)
        async def close(conn):
            if AGENT_CLEANUP not in conn.features:
                try:
                    await asyncio.wait_for(self.error("update_required", conn=conn), 1)
                except TimeoutError:
                    pass
            await conn.close(code=1012)
        await asyncio.gather(*(close(conn) for conn in peers))

    @staticmethod
    def room_membership_peer(conn):
        return {'rooms', ROOM_MEMBERSHIP} <= conn.features

    async def close_legacy_room_peers(self):
        # Called in the publication lane before committing a compact room.
        legacy = {conn for conn in self.connections | self.welcoming if not self.room_membership_peer(conn)}
        self.connections.difference_update(legacy)
        self.welcoming.difference_update(legacy)

        async def close(conn):
            try:
                await asyncio.wait_for(self.error('update_required', conn=conn), 1)
            except TimeoutError:
                pass
            await conn.close(code=1008)

        await asyncio.gather(*(close(conn) for conn in legacy))

    def project_delivery(self, request_id, assignment_id, stage, helper_id=None):
        journal = self.adapter.journal
        if not self.adapter.is_connected or journal is None:
            return
        original, assignment = journal.message(request_id), journal.message(assignment_id)
        if (not original or not original.get("_meta", {}).get("project_chief_request") or not assignment
                or assignment.get("_meta", {}).get("project_assignment_for") != request_id):
            return
        scope = original["_meta"].get("project_member_scope")
        if not scope:
            return
        worker = assignment["_meta"]["project_assignee"]
        frame = dict(v=1, type="project_delivery", request_id=request_id, assignment_id=assignment_id,
                     stage=stage, employee=worker)
        if helper_id:
            row = journal.message(helper_id)
            meta = row.get("_meta", {}) if row else {}
            if (meta.get("project_assist_for") != request_id or meta.get("project_assignment_id") != assignment_id
                    or meta.get("project_member_scope") != scope or meta.get("unavailable") or row["employee"] != worker):
                return
            frame.update(helper=meta["helper"], assist_id=helper_id)
        for conn in tuple(self.connections):
            if (not conn.replaying and conn.member_scope == scope and conn.assignment_follow
                    and "project_delivery" in conn.features):
                conn.enqueue(frame)

    async def broadcast(self, frame, *, project_report=None, project_assignment=None):
        # All queue transitions are synchronous on the server loop. Socket backpressure
        # belongs to each connection, outside the journal's publication lane.
        for conn in tuple(self.connections):
            if conn.history is not None and frame.get('seq', conn.history.through + 1) <= conn.history.through:
                continue
            if "seq" not in frame:
                if conn in self.welcoming:
                    if frame["type"] == "roster":
                        conn.pending_roster = frame
                    continue
                if not self.adapter.journal.room_id(frame) or "rooms" in conn.features:
                    conn.enqueue(frame)
            elif conn.replaying:
                if not conn.overflow:
                    conn.queue.append(frame)
                    if len(conn.queue) > LIMITS["sync_queue"]:
                        conn.queue.clear(); conn.overflow = True
            else:
                live = self.project(frame, conn)
                if project_report is not None and live["type"] == "message":
                    request_id, member_scope, assignment_id = project_report
                    if "project_report_follow" in conn.features and conn.member_scope == member_scope:
                        if not assignment_id:
                            live = dict(live, project_report_for=request_id)
                        elif conn.assignment_follow:
                            live = dict(live, project_report_for=request_id, project_assignment_id=assignment_id)
                if project_assignment and conn.assignment_follow and live["type"] == "message":
                    request_id, employee, member_scope = project_assignment
                    if conn.member_scope == member_scope:
                        live = dict(live, project_assignment_for=request_id, project_assignee=employee)
                conn.enqueue(live)

    def project(self, frame, conn):
        room = self.adapter.journal.room_id(frame)
        if room and "rooms" not in conn.features:
            return {"v": 1, "type": "delete", "seq": frame["seq"], "msg_id": frame.get("msg_id", "room:" + room)}
        public = self.adapter.journal.replay(frame)
        if public["type"] in ("message", "edit", "state"):
            projected = self.adapter.journal.history.button_change(public["seq"])
            if projected is not None:
                public["buttons"] = projected
            elif public["type"] == "message" and public.get("role") == "employee":
                from .history_queries import question_buttons
                public["buttons"] = question_buttons(public)
            elif "buttons" in public:
                from . import reply_rules
                public["buttons"] = reply_rules.styled(public["buttons"])
        if (public["type"] in ("message", "edit", "state")
                and public["seq"] in self.adapter.journal.history.defer_frames
                and not getattr(conn, "defer_ready", False)):
            public["buttons"] = []
        return public

    async def sync(self, conn, since, ref):
        conn.replaying = True; conn.overflow = False; conn.queue.clear()
        page = self.adapter.journal.page(since, LIMITS["sync_page"])
        for frame in page:
            if self.agent_deletion.history_locked or conn not in self.connections:
                return
            await conn.send(self.project(frame, conn))
        through = page[-1]["seq"] if page else since
        head = self.adapter.journal.head
        more = through < head or conn.overflow
        # Queue the boundary and buffered records atomically before live publication resumes.
        pending = [conn.enqueue({"v": 1, "type": "sync_done", "ref": ref,
                                "through": through, "more": more, "head_seq": head})]
        if not more:
            pending += [conn.enqueue(self.project(frame, conn)) for frame in conn.queue if frame["seq"] > through]
            conn.replaying = False
        conn.queue.clear()
        await asyncio.gather(*pending)

    def parse(self, message):
        if message.type != WSMsgType.TEXT:
            raise FrameError("invalid_frame")
        if len(message.data.encode()) > LIMITS["frame_bytes"]:
            raise FrameError("too_large")
        try:
            frame = json.loads(message.data)
        except (ValueError, UnicodeDecodeError):
            raise FrameError("invalid_frame") from None
        ref = frame.get("id") if isinstance(frame, dict) else None
        ref = ref if isinstance(ref, str) else None
        # Removed feature frames are unknown, as are any other unregistered types.
        kinds = {SCHEMA['$defs'][item['$ref'].split('/')[-1]]['properties']['type']['const']
                 for item in SCHEMA['$defs']['clientFrame']['oneOf']}
        if isinstance(frame, dict) and isinstance(frame.get('type'), str) and frame['type'] not in kinds:
            raise FrameError("unexpected_frame", ref)
        if isinstance(frame, dict) and frame.get("type") == "click" and "text" in frame:
            text = frame["text"]
            if not isinstance(text, str) or not text.strip() or len(text) > 4000:
                raise FrameError("invalid_text", ref)
        if not CLIENT_VALIDATOR.is_valid(frame):
            raise FrameError("invalid_frame", ref)
        if len(frame.get("text", "").encode()) > LIMITS["text_bytes"]:
            raise FrameError("too_large", ref)
        return frame

    async def authenticate(self, token, *, fresh=False):
        """(device id, hub token or None): this gate's own devices first, then the member's hub sign-ins."""
        try:
            return self.adapter.auth.authenticate(token), None
        except AuthRejected as exc:
            if exc.reason != "unknown" or not self.adapter.hub.enabled:
                raise
        return await self.adapter.hub.verify(token, fresh=fresh), token

    @staticmethod
    def peer(request):
        try:
            return ipaddress.ip_address(request.remote)
        except (ValueError, TypeError):
            return None

    async def websocket(self, request):
        # Never trust forwarded headers; use the actual TCP peer.
        if not allowed_address(request.remote):
            raise web.HTTPForbidden()
        ws = BoundedWebSocket(max_msg_size=LIMITS["frame_bytes"] + 1, autoping=True, timeout=0.5)
        await ws.prepare(request)
        conn = None
        try:
            try:
                message = await asyncio.wait_for(ws.receive(), LIMITS["hello_seconds"])
                if ws.closed:
                    return ws
                hello = self.parse(message)
                if hello["type"] != "hello":
                    raise ValueError("hello_required")
            except (ValueError, asyncio.TimeoutError) as exc:
                code = str(exc) if isinstance(exc, ValueError) else "hello_timeout"
                await ws.send_json({"v": 1, "type": "error", "code": code, "ref": None})
                return ws
            features = set(hello.get('features', []))
            if self.agent_deletion.generation and AGENT_CLEANUP not in features:
                await ws.send_json({"v": 1, "type": "error", "code": "update_required", "ref": None})
                return ws
            if self.adapter.journal.has_compact_rooms and not {'rooms', ROOM_MEMBERSHIP} <= features:
                await ws.send_json({"v": 1, "type": "error", "code": "update_required", "ref": None})
                return ws
            member_scope = None
            paired = "token" not in hello
            peer = self.peer(request)
            auth, name, hub_token = self.adapter.auth, hello["device_name"], None
            try:
                if "local" in hello:
                    # Password reset without the old password: only on the Mac that runs this member's Hermes.
                    if (peer is None or not peer.is_loopback or not self.adapter.hub.enabled
                            or not auth.consume_local(hello["local"]["code"])):
                        raise AuthRejected("local_only")
                    device_id, token = await self.adapter.hub.reset(hello["local"]["password"], name)
                    hub_token = token
                elif "pair_code" in hello:
                    device_id, token = auth.pair(hello["pair_code"], name)
                else:
                    if "project_chief_request" in features and self.adapter.hub.enabled:
                        try:
                            device_id = auth.authenticate(hello["token"])
                        except AuthRejected as exc:
                            if exc.reason != "unknown":
                                raise
                            hub_token = hello["token"]
                            device_id, member_scope = await self.adapter.hub.verify(hub_token, fresh=True, include_member_scope=True)
                    else:
                        device_id, hub_token = await self.authenticate(hello["token"], fresh=True)
            except AuthRejected as exc:
                if exc.reason == 'hub_unavailable':
                    # Old apps treat unknown pre-welcome frames as retryable protocol
                    # failures, preserving credentials; auth_rejected would erase them.
                    await ws.send_json({'v':1,'type':'error','code':'hub_unavailable','ref':None})
                    return ws
                await ws.send_json({"v": 1, "type": "pair_rejected" if paired else "auth_rejected",
                                    "reason": exc.reason})
                return ws
            conn = Connection(ws, device_id, replaying=True, hub_token=hub_token, features=features, member_scope=member_scope, project_chief_request=(member_scope is not None and self.adapter.project_assignment_enabled and "project_chief_request" in features))
            previous_cleanup = hello.get("cleanup_generation", 0)
            async with self.adapter._publish_lock:
                journal = self.adapter.journal
                room_peer = self.room_membership_peer(conn)
                welcome = None
                cleanup = self.agent_deletion.generation
                if self.agent_deletion.history_locked:
                    await self.error("cleanup_pending", conn=conn)
                    return ws
                if (room_peer or not journal.has_compact_rooms) and (not cleanup or AGENT_CLEANUP in features):
                    welcome = {"v": 1, "type": "welcome", "device_id": device_id,
                               "gate_version": "1.0.0", "employees": self.adapter.employees(),
                               "head_seq": journal.head, "owner": owner.profile(self.home)}
                    if conn.project_chief_request:
                        welcome["project_chief_request"] = True
                        if conn.assignment_follow:
                            welcome["project_report_follow"] = True
                            welcome["project_followup_for"] = True
                            welcome["project_assignment_follow"] = True
                            if "project_delivery" in features:
                                welcome["project_delivery"] = True
                    if "question_opinion" in features:
                        welcome["question_opinion"] = True
                    if 'rooms' in features:
                        welcome['rooms'] = [
                            dict(room, revision=journal.room_revisions[room['id']]) if room_peer else room
                            for room in journal.rooms.values()
                        ]
                    if room_peer or AGENT_MANAGEMENT in features:
                        welcome['features'] = [ROOM_MEMBERSHIP] if room_peer and self.room_membership_writes else []
                        if AGENT_MANAGEMENT in features:
                            welcome['features'].append(AGENT_MANAGEMENT)
                        if 'rooms' in features:
                            welcome['features'].append(ROOM_DESCRIPTION_PRESERVE)
                    if paired:
                        welcome['token'] = token
                    if AGENT_CLEANUP in features and cleanup:
                        welcome["cleanup_generation"] = cleanup
                        if previous_cleanup < cleanup:
                            if AGENT_CLEANUP_PAGES in features:
                                welcome["cleanup_paged"] = True
                            else:
                                purged = self.agent_deletion.purged()
                                welcome["purged_profiles"] = sorted({row["profile"] for row in purged})
                                welcome["purged_messages"] = sorted({msg for row in purged for msg in row["messages"]})
                                if len(json.dumps(welcome).encode()) > LIMITS["frame_bytes"]:
                                    welcome = None
                    if welcome is not None:
                        # Pin the initial head and enroll before any await. Live rows are
                        # buffered until the cleanup stream has crossed the socket.
                        self.welcoming.add(conn)
                        if "history-v1" in features:
                            conn.history = HistorySession(journal.history)
                            welcome["history"] = {"version": 1, "session": conn.history.token,
                                                  "through": conn.history.through}
                            self.connections.add(conn)
            if welcome is None:
                await self.error('update_required', conn=conn)
                return ws
            await conn.send(welcome)
            if welcome.get("cleanup_paged"):
                index = 0
                for index, (profiles, messages) in enumerate(self.agent_deletion.pages(previous_cleanup, cleanup), 1):
                    if ws.closed or conn not in self.welcoming:
                        return ws
                    await conn.send({"v": 1, "type": "cleanup_page", "generation": cleanup, "page": index - 1,
                                     "purged_profiles": profiles, "purged_messages": messages, "last": False})
                if not ws.closed and conn in self.welcoming:
                    await conn.send({"v": 1, "type": "cleanup_page", "generation": cleanup, "page": index,
                                     "purged_profiles": [], "purged_messages": [], "last": True})
            if ws.closed or conn not in self.welcoming:
                return ws
            self.welcoming.discard(conn)
            if conn.history is not None:
                if conn.overflow:
                    await conn.close(code=1012)
                    return ws
                # Enrollment, draining and live publication share the same event loop.
                pending = []
                if conn.pending_roster is not None:
                    pending.append(conn.enqueue(conn.pending_roster))
                    conn.pending_roster = None
                pending.extend(conn.enqueue(self.project(row, conn)) for row in conn.queue)
                conn.queue.clear()
                conn.replaying = False
                await asyncio.gather(*pending)
            else:
                since = hello.get("since", welcome["head_seq"])
                if cleanup and previous_cleanup != cleanup:
                    since = 0
                if since > welcome["head_seq"]:
                    await self.error("invalid_since", hello.get("id"), conn)
                    return ws
                self.connections.add(conn)
                await self.sync(conn, since, hello.get("id", "hello"))
            async for message in ws:
                if conn not in self.connections or message.type in {WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.ERROR}:
                    break
                try:
                    frame = self.parse(message)
                except ValueError as exc:
                    await self.error(str(exc), getattr(exc, "ref", None), conn)
                    continue
                try:
                    if self.agent_deletion.history_locked and frame["type"] != "agent_manage":
                        await self.error("cleanup_pending", frame.get("id"), conn)
                        continue
                    if frame["type"] in {"discord", "discord_pair", "discord_unpair", "discord_save", "discord_layout"}:
                        await self.adapter.discord.command(frame, conn)
                    elif frame["type"] == "roster":
                        await conn.send(self.roster_frame(frame["id"], owner.profile(self.home)))
                    elif frame["type"] == "agent_manage":
                        await self.manage_agent(conn, token if paired else hello["token"], frame)
                    elif frame["type"] == "cleanup_ack":
                        generation = frame["generation"]
                        if (AGENT_CLEANUP in conn.features and not conn.replaying and generation
                                and generation == cleanup == self.agent_deletion.generation and conn.hub_token):
                            if not await self.adapter.hub.ack_cleanup(generation, conn.device_id):
                                await conn.close(code=1012)
                    elif frame['type'] == 'deadlines':
                        waiter = asyncio.create_task(self.send_deadlines(conn, frame['id']))
                        conn.command_waiters.add(waiter)
                        waiter.add_done_callback(conn.command_waiters.discard)
                    elif frame['type'] == 'shelf':
                        waiter = asyncio.create_task(self.send_shelf(conn, frame['id']))
                        conn.command_waiters.add(waiter)
                        waiter.add_done_callback(conn.command_waiters.discard)
                    elif frame['type'] == 'deadline_close':
                        # The close itself is shielded inside Deadlines: dropping this waiter never stops it.
                        waiter = asyncio.create_task(self.send_deadline_close(conn, frame))
                        conn.command_waiters.add(waiter)
                        waiter.add_done_callback(conn.command_waiters.discard)
                    elif frame['type'] in {'connections','connection_action'}:
                        try:
                            if frame['type']=='connections':
                                document=await self.admin_connections.document(frame.get('profile'))
                                await conn.send({'v':1,'type':'connections_status','ref':frame['id'],'document':document})
                            else:
                                reply=await self.admin_connections.perform(conn.device_id,frame)
                                await conn.send({'v':1,'type':'connection_result','ref':frame['id'],'reply':reply})
                        except (ConnectionFailure,OSError,ValueError) as error:
                            reason=error.reason if isinstance(error,ConnectionFailure) else 'invalid_response'
                            log.warning('connections_failed type=%s profile=%s reason=%s',frame['type'],frame.get('profile','-'),reason)
                            await conn.send({'v':1,'type':'connection_result','ref':frame['id'],
                                             'reply':{'outcome':'failed','reason':reason}})
                        finally:
                            frame.pop('values',None)
                    elif frame["type"] == "sync":
                        if conn.history is not None:
                            await self.error("unsupported_mode", frame.get("id"), conn)
                        elif frame["since"] > self.adapter.journal.head:
                            await self.error("invalid_since", frame.get("id"), conn)
                        else:
                            await self.sync(conn, frame["since"], frame["id"])
                    elif frame["type"] == "send":
                        await self.adapter.receive(frame, conn)
                    elif frame["type"] == "click":
                        await self.adapter.click(frame, conn)
                    elif frame["type"] in ("retract", "redeliver"):
                        await self.adapter.change_answer(frame, conn)
                    elif frame["type"] == "thread_delete":
                        await self.adapter.thread_delete(frame, conn)
                    elif frame["type"] == "thread_branch":
                        await self.adapter.thread_branch(frame, conn)
                    elif frame["type"] in {"room_save", "room_archive", "room_delete"}:
                        await self.adapter.room_command(frame, conn)
                    elif frame["type"] == "pong":
                        conn.pong_deadline = None
                    else:
                        await self.error("unexpected_frame", frame.get("id"), conn)
                except Exception as exc:
                    # Exception messages may embed frame text. Keep only type and stack.
                    log.error("inbound_dispatch_failed exception_type=%s.%s\n%s",
                              type(exc).__module__, type(exc).__qualname__,
                              "".join(traceback.format_tb(exc.__traceback__)))
                    await self.error("dispatch_failed", frame.get("id"), conn)
        finally:
            if conn:
                self.welcoming.discard(conn)
                self.connections.discard(conn)
                self.admin_connections.disconnected(conn.device_id)
                for waiter in tuple(conn.command_waiters):
                    waiter.cancel()
                await asyncio.gather(*conn.command_waiters, return_exceptions=True)
                if conn.sender is not None and not conn.sender.done():
                    conn.sender.cancel()
                    await asyncio.gather(conn.sender, return_exceptions=True)
            await ws.close()
        return ws
