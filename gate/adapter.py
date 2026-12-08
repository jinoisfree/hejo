"""Hermes adapter: routes normalized events and commits outbound frames before delivery."""
import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from weakref import WeakValueDictionary
from dataclasses import replace
from contextlib import AsyncExitStack, asynccontextmanager, nullcontext
from contextvars import ContextVar, copy_context
import mimetypes
import logging
import json
import uuid
from agent.i18n import t
from hermes_constants import get_hermes_home
from gateway.config import Platform
from gateway.platforms.base import BasePlatformAdapter, SendResult
from gateway.platforms.event import MessageEvent
from .auth import AuthStore
from .hub import HubLink, ProjectLayoutUnavailable, valid_member_scope
from .journal import Journal, HejoJournalError
from . import owner, roster, reply_rules
from . import registrations as adapter_registry
from .registrations import delivery_scope as _delivery_scope
from .registrations import project_delivery as _project_delivery
from . import buttons as native_buttons
from .hermes_modules import load as load_hermes_module
from .files import FileStore, ID, UnknownFile, RETENTION_SECONDS
from .server import FrameError, GateServer, LIMITS
from .context import conversation_lines, with_context, split_text
from .rooms import RoomCommands, recipients
from .room_management import change_room_policy
from .room_request_flow import META as ROOM_REQUEST_META, RoomRequestFlow
from .room_request_approvals import Request as RoomRequest
from . import room_request_approvals as room_decisions
from . import room_request_proposal as room_proposals

from functools import partial
from .project_assignment import (
    ASSIGNMENT_EVENT, CHIEF_EVENT, CHIEF_FEATURE, assignment_target, finish_assignment_turn,
    start_assignment_turn,
)
from .project_assist import consult, eligible_peers, finish_helper, helper_turn, start_helper
from .project_turn import PROJECT_REQUEST, ProjectTurn, describe_destinations, project_turn, turn_choices

def _project_report_result(row, status):
    return {"status": status, "room_id": row["room"], "thread_id": row["thread"], "msg_id": row["msg_id"]}


log = logging.getLogger(__name__)
_reply_task = ContextVar("hejo_reply_task", default=None)
_owner_event_recipient = ContextVar("hejo_owner_event_recipient", default=None)
REPLY_STATES = {"asked", "answered", "closed"}


class ThreadDeleted(ValueError):
    def __init__(self):
        super().__init__("thread_deleted_drop")


class RoomDeleted(ValueError):
    def __init__(self):
        super().__init__("room_deleted_drop")


class RoomReadOnly(ValueError):
    def __init__(self):
        super().__init__("room_read_only")


class ProfileUnserved(ValueError):
    def __init__(self):
        super().__init__("hejo_profile_unserved")


class HejoAdapter(RoomCommands, BasePlatformAdapter):
    MAX_MESSAGE_LENGTH = 65536
    splits_long_messages = True
    supports_code_blocks = True

    def __init__(self, config, *, project_assignment_enabled=False, room_request_service=None, room_catalog=None, workshop_originals=None):
        super().__init__(config, Platform("hejo"))
        self.project_assignment_enabled = project_assignment_enabled
        self.helper_replies = {}
        self.discord = None
        self.journal = None
        self.files = None
        self._file_cleanup_task = None
        self.auth = None
        self.hub = HubLink()  # disabled until connect() reads hub.json
        self._register_task = None
        self.server = None
        self._publish_lock = asyncio.Lock()
        self._edit_lock = asyncio.Lock()
        self._pending_edits = {}
        self._edit_tasks = {}
        self._typing_threads = {}
        self._click_handlers = {}
        self._question_locks = WeakValueDictionary()
        self._reply_clock = lambda: datetime.now(timezone.utc)
        self._stream_parts = {}
        self.room_requests = RoomRequestFlow(self, room_request_service)
        self.room_catalog = room_catalog
        self.workshop_originals = workshop_originals
        self._room_request_recovery = None

    def employees(self):
        runner = self.gateway_runner
        multiplex = getattr(getattr(runner, "config", None), "multiplex_profiles", True)
        rows = roster.employees(multiplex is not False)
        served = getattr(runner, "served_profile_names", None)
        management = getattr(self.server, "agent_management", None)
        if callable(served) and management is not None and management.service is not None:
            live = set(served())
            rows = [employee for employee in rows if employee["id"] in live]
        cleanup = getattr(self.server, "agent_deletion", None)
        return [employee for employee in rows if not cleanup.blocked(employee["id"])] if cleanup else rows

    def owner_label(self, default):
        return owner.read(self.server.home)["name"] or default

    @property
    def forwarder(self):
        return getattr(self, "_owner_profile", None) not in {None, "default"}

    def _recipient_adapter(self, profile):
        return adapter_registry.connected(profile)

    def _owner_source(self, profile, *args, **kwargs):
        adapter = self._recipient_adapter(profile)
        if adapter is None:
            log.warning("hejo_profile_unserved")
            raise ProfileUnserved()
        source = adapter.build_source(*args, **kwargs)
        source.profile = profile
        return adapter, source

    async def _dispatch_owner_event(self, adapter, event, *, require_idle=False):
        if self._recipient_adapter(event.source.profile) is not adapter:
            log.warning("hejo_profile_unserved")
            raise ProfileUnserved()
        if require_idle and adapter._event_session_key(event) in adapter._active_sessions:
            raise ValueError("recipient_busy")
        # Enter through the primary's plugin wrapper while keeping the recipient's turn.
        token = _owner_event_recipient.set((event, adapter))
        try:
            await self.handle_message(event)
        finally:
            _owner_event_recipient.reset(token)

    async def handle_message(self, event):
        delivery = _owner_event_recipient.get()
        if delivery is not None and delivery[0] is event and delivery[1] is not self:
            await delivery[1].handle_message(event)
        else:
            await super().handle_message(event)

    async def _forward(self, method, *args, metadata=None, chat_id=None, **kwargs):
        target = adapter_registry.connected()
        if target is None or not target.is_connected:
            log.error("hejo_primary_unavailable")
            return SendResult(success=False, error="hejo_primary_unavailable")
        if method in {"owner_message", "employee_message", "latest_employee_message"}:
            return await getattr(target, method)(self._owner_profile, chat_id, *args)
        delivery = _project_delivery.get()
        if delivery and delivery["target"] == self._owner_profile and chat_id == delivery["chat"]:
            if method in {"send", "send_typing", "stop_typing"}:
                return await getattr(target, method)(chat_id, *args, metadata={
                    **(metadata or {}), "thread_id": delivery["thread"],
                    "hermes_profile": self._owner_profile if chat_id.startswith("room:") else chat_id,
                }, **kwargs)
            return SendResult(success=False, error="project_transport_unsupported")
        if method == "edit_message":
            if target.journal.room_id({"type":"edit","msg_id":args[0]}) in target.journal.deleted_rooms:
                log.warning("room_deleted_drop")
                return SendResult(success=False,error="room_deleted_drop")
            if target.journal.message_threads.get(args[0]) in target.journal.deleted_threads:
                log.warning("thread_deleted_drop")
                return SendResult(success=False, error="thread_deleted_drop")
            message = target.journal.message(args[0])
            if not message or message.get("employee") != self._owner_profile:
                return SendResult(success=False, error="message_not_found")
        if metadata is not None or method not in {"stop_typing", "get_chat_info"}:
            kwargs["metadata"] = {**(metadata or {}), "hermes_profile": self._owner_profile}
        return await getattr(target, method)(chat_id if chat_id and chat_id.startswith("room:") else self._owner_profile, *args, **kwargs)

    async def connect(self, *, is_reconnect=False):
        if not adapter_registry.available():
            return False
        if self.forwarder:
            if not adapter_registry.bind(self._owner_profile, self):
                return False
            self._mark_connected()
            return True
        self.journal = Journal(get_hermes_home())
        try:
            self.journal.open()
            self.files = FileStore(get_hermes_home(), self.journal)
            self.auth = AuthStore(get_hermes_home())
            from .discord import Discord
            self.discord = Discord(self, get_hermes_home())
            self.server = GateServer(self)
            self.files.agent_blocked = self.server.agent_deletion.blocked
            self.server.agent_deletion.recover()
            await self._finish_thread_deletions()
            self.cleanup_rooms()
            await self.room_requests.recover_workshop_choices()
            await self.server.start(self.config.extra.get("listen", ["127.0.0.1"]),
                                    self.config.extra.get("port", 47820))
            self.auth.local_code(self.server.port)
            self.hub = HubLink(get_hermes_home())
            self.server.tasks.add(asyncio.create_task(self.server.agent_deletion.recover_pending()))
            if self.hub.enabled:
                self._register_task = asyncio.ensure_future(self._register())
        except (OSError, ValueError, HejoJournalError):
            if self.discord:
                await self.discord.close()
            if self.server:
                await self.server.stop()
            self.journal.close()
            self._set_fatal_error("hejo_start_failed", "hejo listener or journal unavailable", retryable=False)
            return False
        self._wire_plugin_handlers(self.server)
        if not adapter_registry.bind("default", self):
            await self.disconnect()
            return False
        self._mark_connected()
        if self.room_requests.service is not None:
            self._room_request_recovery = asyncio.create_task(self.room_requests.recover())
            self.room_requests.start()
        self._file_cleanup_task = asyncio.create_task(self._cleanup_files())
        return True

    async def _register(self):
        """Tell the hub which port this member's gate serves; retried until the hub answers."""
        delay = 1
        while True:
            try:
                if await self.hub.register(self.server.port):
                    return
            except Exception:
                log.warning("hejo_hub_register_failed")
            await asyncio.sleep(delay)
            delay = min(60, delay * 2)

    async def _cleanup_files(self):
        while True:
            await asyncio.sleep(RETENTION_SECONDS)
            async with self.files.lock:
                self.files.cleanup()

    async def disconnect(self):
        adapter_registry.unbind(self._owner_profile if self.forwarder else "default", self)
        if self.forwarder:
            self._mark_disconnected()
            return
        if self._room_request_recovery is not None:
            self._room_request_recovery.cancel()
            await asyncio.gather(self._room_request_recovery, return_exceptions=True)
            self._room_request_recovery = None
        await self.room_requests.stop()
        if self.discord:
            await self.discord.close()
        if self._register_task:
            self._register_task.cancel()
            await asyncio.gather(self._register_task, return_exceptions=True)
        if self._file_cleanup_task:
            self._file_cleanup_task.cancel()
            await asyncio.gather(self._file_cleanup_task, return_exceptions=True)
        for task in tuple(self._edit_tasks.values()):
            task.cancel()
        await asyncio.gather(*self._edit_tasks.values(), return_exceptions=True)
        self._edit_tasks.clear()
        self._pending_edits.clear()
        self._typing_threads.clear()
        self._stream_parts.clear()
        if self.server:
            await self.server.stop()
        if self.journal:
            self.journal.close()
        self._mark_disconnected()

    async def _record(self, frame, internal=None):
        # Keep journal commit and publication in the same ordered lane.
        async with self._publish_lock:
            saved = await self._write_record(frame, internal)
        if self.discord:
            self.discord.recorded(saved)
        return saved

    async def record_held(self, frame, internal=None):
        """`_record` for a caller that already holds `_publish_lock` (the room request flow).

        The lock is not reentrant, so the same checks, journal write, broadcast and Discord mirror run
        here without taking it again. There is one write body: `_record` and this path cannot drift apart.
        """
        saved = await self._write_record(frame, internal)
        if self.discord:
            self.discord.recorded(saved)
        return saved

    async def _record_locked(self, frame, internal=None, **correlation):
        return await self._write_record(frame, internal, **correlation)

    async def _write_record(self, frame, internal, **correlation):
        """The write itself; the caller holds `_publish_lock`."""
        key = ((frame.get("room", frame.get("employee")), frame.get("thread"))
               if frame["type"] == "message" else self.journal.message_threads.get(frame.get("msg_id")))
        cleanup = getattr(self.server, "agent_deletion", None)
        if cleanup and (cleanup.history_locked or cleanup.blocked(frame.get("employee"))
                        or key and cleanup.blocked(key[0])):
            raise HejoJournalError("agent_retired")
        if key and key[0] in self.journal.deleted_rooms:
            log.warning("room_deleted_drop")
            raise RoomDeleted()
        room = self.journal.rooms.get(key[0]) if key else None
        if room is not None:
            if not room['members']:
                raise RoomReadOnly()
            if frame['type'] == 'message' and frame['employee'] not in room['members']:
                raise ValueError('room_member_required')
        if frame["type"] != "delete" and key in self.journal.deleted_threads:
            log.warning("thread_deleted_drop")
            raise ThreadDeleted()
        self._validate_frame(frame)
        try:
            saved = await self.journal.append(dict(frame, v=1), internal)
        except HejoJournalError:
            # A click/retract request reports this failure once, with its request id.
            # Background writes still broadcast the journal fault.
            if _reply_task.get() is not asyncio.current_task():
                await self.server.error("journal_write_failed")
            raise
        await self.server.broadcast(saved, **correlation)
        return saved

    def _validate_frame(self, frame):
        candidate = dict(frame, v=1, seq=self.journal.head + 1)
        if len(json.dumps(candidate, ensure_ascii=False, separators=(",", ":")).encode()) > LIMITS["frame_bytes"]:
            raise ValueError("too_large")

    def _checklist(self, metadata):
        value = metadata.get("hejo_checklist")
        if value is None:
            return {}
        if (not isinstance(value, dict) or set(value) != {"items", "selected", "can_skip"}
                or not isinstance(value["items"], list) or not isinstance(value["selected"], list)
                or not all(isinstance(item, str) and item for item in value["items"])
                or not all(isinstance(item, str) for item in value["selected"])
                or not set(value["selected"]).issubset(value["items"])
                or type(value["can_skip"]) is not bool):
            raise ValueError("invalid_checklist")
        return {"checklist": value}

    async def _finish_thread_deletions(self):
        deleted = {row["msg_id"] for row in self.journal.records if row["type"] == "delete"}
        for msg_id, key in tuple(self.journal.message_threads.items()):
            if key in self.journal.deleted_threads and key[0] not in self.journal.deleted_rooms and msg_id not in deleted:
                saved = await self.journal.append({"v": 1, "type": "delete", "msg_id": msg_id})
                await self.server.broadcast(saved)
                self.discord.recorded(saved)
        self.files.cleanup()

    async def thread_delete(self, frame, conn):
        key = (frame["room"], frame["thread"])
        if key[0] in self.journal.deleted_rooms:
            await self.server.error("room_deleted", frame.get("id"), conn)
            return
        async with self.files.lock, self._publish_lock:
            if key[0] in self.journal.deleted_rooms:
                await self.server.error("room_deleted", frame.get("id"), conn)
                return
            cleanup = getattr(self.server, "agent_deletion", None)
            if cleanup and (cleanup.history_locked or cleanup.blocked(key[0])):
                await self.server.error("agent_retired", frame.get("id"), conn)
                return
            if key[0] in self.journal.rooms and not self.journal.rooms[key[0]]['members']:
                await self.server.error("room_read_only", frame.get("id"), conn)
                return
            if key not in self.journal.deleted_threads:
                first = next((row for row in self.journal.records if row["type"] == "message"
                              and self.journal.message_threads.get(row["msg_id"]) == key), None)
                if first is None:
                    await self.server.error("thread_not_found", frame.get("id"), conn)
                    return
                try:
                    saved = await self.journal.append({"v": 1, "type": "delete", "msg_id": first["msg_id"],
                        "scope": "thread", "room": key[0], "thread": key[1],
                        "at": datetime.now(timezone.utc).isoformat()})
                except HejoJournalError:
                    await self.server.error("journal_write_failed", frame.get("id"), conn)
                    return
                await self.server.broadcast(saved)
                self.discord.recorded(saved)
            else:
                await conn.send(self.journal.public(self.journal.deleted_threads[key]))
            try:
                await self._finish_thread_deletions()
            except (OSError, HejoJournalError):
                # The scope record is already committed; restart retries missing deletions/cleanup.
                log.warning("thread_cleanup_pending")

    async def thread_branch(self, frame, conn):
        room, thread = frame["room"], frame["thread"]
        async with self._publish_lock:
            if room in self.journal.deleted_rooms:
                await self.server.error("room_deleted", frame.get("id"), conn)
                return
            cleanup = getattr(self.server, "agent_deletion", None)
            if cleanup and (cleanup.history_locked or cleanup.blocked(room)):
                await self.server.error("agent_retired", frame.get("id"), conn)
                return
            if room in self.journal.rooms and not self.journal.rooms[room]['members']:
                await self.server.error("room_read_only", frame.get("id"), conn)
                return
            if self.journal.deleted(room, thread):
                await self.server.error("thread_deleted", frame.get("id"), conn)
                return
            for row in self.journal.records:
                if row.get("_meta", {}).get("branch_client_msg_id") == frame["client_msg_id"]:
                    await conn.send(self.journal.replay(row))
                    return
            posts = [self.journal.message(row["msg_id"]) for row in self.journal.records
                     if row["type"] == "message" and self.journal.message_threads.get(row["msg_id"]) == (room, thread)]
            posts = [row for row in posts if row]
            if not posts:
                await self.server.error("thread_not_found", frame.get("id"), conn)
                return
            title = posts[0]["text"].split("\n", 1)[0][:30]
            names = {entry["id"]: entry["name"] for entry in self.employees()}
            context = conversation_lines(posts, names, owner=self.owner_label("나"), limit=50, characters=16000, line_characters=2000)
            try:
                saved = await self.journal.append({"v": 1, "type": "message", "msg_id": str(uuid.uuid4()),
                    "employee": self.journal.rooms[room]["lead"] if room in self.journal.rooms else room, **({"room":room} if room in self.journal.rooms else {}), "thread": str(uuid.uuid4()), "role": "employee",
                    "text": f"‘{title}’에서 이어지는 스레드", "files": [], "buttons": [], "reply_state": None,
                    "branch_from": {"thread": thread}, "ts": datetime.now(timezone.utc).isoformat()},
                    {"branch_context": context, "branch_client_msg_id": frame["client_msg_id"]})
            except HejoJournalError:
                await self.server.error("journal_write_failed", frame.get("id"), conn)
                return
            await self.server.broadcast(saved)

    def _buttons(self, metadata, context):
        buttons, mappings = [], {}
        for entry in (metadata or {}).get("hejo_buttons", []):
            if len(buttons) == 5:
                raise ValueError("too_many_buttons")
            label, style = entry["label"], entry["style"]
            if not isinstance(label, str) or not 1 <= len(label) <= 30 or style not in {"primary", "danger", "default"}:
                raise ValueError("invalid_button")
            button_id = str(uuid.uuid4())
            buttons.append({"id": button_id, "label": label, "kind": "reply", "style": style})
            mappings[button_id] = dict(context, button_id=button_id, label=label, kind="reply")
        for entry in (metadata or {}).get("_hejo_native_buttons", []):
            button_id = str(uuid.uuid4())
            buttons.append({"id": button_id, "label": entry["label"],
                            "kind": entry["kind"], "style": entry["style"]})
            mappings[button_id] = {**context, **entry, "button_id": button_id}
        return reply_rules.styled(buttons), {"buttons": mappings} if mappings else None

    def _button_policy_metadata(self, metadata, internal):
        version = (metadata or {}).get("hejo_button_policy_version")
        if version is None:
            return internal
        if type(version) is not int or version != reply_rules.EXPLICIT_BUTTONS_VERSION:
            raise ValueError("invalid_frame")
        return {**(internal or {}), "button_policy_version": version}

    def _sending_employee(self, chat_id, metadata):
        return (metadata or {}).get("hermes_profile") or (
            (getattr(self, "_owner_profile", None) or "default") if chat_id.startswith("room:") else chat_id)

    @property
    def SUPPORTS_MESSAGE_EDITING(self):
        turn = project_turn.get()
        # Wait for the final result on report turns, so a streamed draft does not duplicate it in DM.
        return helper_turn.get() is None and not (turn and turn.active and turn.offered)

    async def send(self, chat_id, content, reply_to=None, metadata=None):
        helper = helper_turn.get()
        if helper:
            fields = metadata or {}
            if (chat_id == helper.employee and fields.get("thread_id") == helper.event_id
                    and reply_to in (None, helper.event_id) and fields.get("notify")
                    and not fields.get("_interim_send") and not fields.get("expect_edits")
                    and isinstance(content, str) and len(content.encode("utf-8")) <= LIMITS["text_bytes"]):
                helper.text = content
            return SendResult(success=True)
        if self.forwarder:
            return await self._forward("send", content, chat_id=chat_id, reply_to=reply_to, metadata=metadata)
        metadata = metadata or {}
        turn = project_turn.get()
        if (turn and turn.active and turn.offered and chat_id == turn.employee
                and metadata.get("thread_id") == turn.thread and reply_to in (None, turn.event_id)):
            if turn.reported:
                return SendResult(success=True)
            if metadata.get("expect_edits") or metadata.get("_interim_send"):
                return SendResult(success=False, error="project_report_dm_preview_suppressed")
        room = chat_id[5:] if chat_id.startswith("room:") else None
        if room in self.journal.deleted_rooms:
            log.warning("room_deleted_drop")
            return SendResult(success=False, error="room_deleted_drop")
        if room and room not in self.journal.rooms:
            return SendResult(success=False, error="room_not_found")
        if not metadata.get("hejo_buttons"):
            content = native_buttons.plain_labels(content)
        delivery = _project_delivery.get()
        if delivery and chat_id == delivery["chat"] and not chat_id.startswith("room:") and not metadata.get("_project_prefixed"):
            speaker = next((e["name"] for e in self.employees() if e["id"] == delivery["target"]), delivery["target"])
            content = f"{speaker} · 인계 답변\n\n{content}"
            metadata = {**metadata, "_project_prefixed": True}
        chunks = split_text(content, LIMITS["text_bytes"])
        employee = self._sending_employee(chat_id, metadata)
        if room and employee not in self.journal.rooms[room]['members']:
            return SendResult(success=False, error='room_member_required')
        thread = metadata.get("thread_id")
        if not thread and reply_to:
            previous = self.journal.message(reply_to)
            key = self.journal.message_threads.get(reply_to)
            thread = previous.get("thread") if previous else (key[1] if key else None)
        thread = thread or str(uuid.uuid4())
        if len(chunks) > 1:
            sent = []
            for index, chunk in enumerate(chunks):
                last = index == len(chunks) - 1
                piece = dict(metadata, thread_id=thread)
                if not last:
                    for field in ("hejo_buttons", "_hejo_native_buttons", "hejo_checklist", "hejo_reply_state",
                                  "_hejo_files", "_hejo_file_registration"):
                        piece.pop(field, None)
                result = await self.send(chat_id, chunk, reply_to, piece)
                if not result.success:
                    return result
                sent.append(result.message_id)
            if metadata.get("expect_edits"):
                self._stream_parts[sent[0]] = sent
                return SendResult(success=True, message_id=sent[0])
            return result
        msg_id = str(uuid.uuid4())
        context = dict(msg_id=msg_id, employee=employee, thread=thread, message_text=content, **({"room":room} if room else {}))
        try:
            buttons, internal = self._buttons(metadata, context)
            internal = self._button_policy_metadata(metadata, internal)
            if metadata.get("_project_referral"):
                internal = {**(internal or {}), "project_referral": metadata["_project_referral"]}
            if metadata.get("_hejo_local"):
                internal = {**(internal or {}), "local": metadata["_hejo_local"]}
            if metadata.get("_hejo_file_registration"):
                internal = {**(internal or {}), "files": metadata["_hejo_file_registration"]}
            state = metadata.get("hejo_reply_state")
            if state is not None and state not in REPLY_STATES:
                raise ValueError("invalid_reply_state")
            await self._record({"type": "message", "msg_id": msg_id, "employee": employee,
                                "thread": thread, "role": "employee", "text": content, "files": metadata.get("_hejo_files", []),
                                "buttons": buttons, "reply_state": state,
                                "ts": datetime.now(timezone.utc).isoformat(), **({"room":room} if room else {}), **self._checklist(metadata)}, internal)
            return SendResult(success=True, message_id=msg_id)
        except (HejoJournalError, ValueError) as exc:
            return SendResult(success=False, error=str(exc))

    async def edit_message(self, chat_id, message_id, content, *, finalize=False, metadata=None):
        if self.forwarder:
            return await self._forward("edit_message", message_id, content, chat_id=chat_id, finalize=finalize, metadata=metadata)
        if self.journal.room_id({"type":"edit", "msg_id":message_id}) in self.journal.deleted_rooms:
            log.warning("room_deleted_drop")
            return SendResult(success=False, error="room_deleted_drop")
        if not (metadata or {}).get("hejo_buttons"):
            content = native_buttons.plain_labels(content)
        previous = self.journal.message(message_id)
        if self.journal.message_threads.get(message_id) in self.journal.deleted_threads:
            log.warning("thread_deleted_drop")
            return SendResult(success=False, error="thread_deleted_drop")
        if not previous or ("room:" + previous["room"] if previous.get("room") else previous.get("employee")) != chat_id:
            return SendResult(success=False, error="message_not_found", error_kind="not_found")
        chunks = split_text(content, LIMITS["text_bytes"])
        if len(chunks) > 1 or message_id in self._stream_parts:
            policy = self.journal.history.message(message_id) or {}
            if reply_rules.explicit_buttons_only(policy):
                metadata = {**(metadata or {}), "hejo_button_policy_version": reply_rules.EXPLICIT_BUTTONS_VERSION}
            return await self._edit_split(chat_id, message_id, previous, chunks, finalize, metadata or {})
        frame = {"type": "edit", "msg_id": message_id, "text": content, "final": finalize}
        if previous.get("room"):
            frame["room"] = previous["room"]
        try:
            frame.update(self._checklist(metadata or {}))
            self._validate_frame(frame)
        except ValueError as exc:
            return SendResult(success=False, error=str(exc))
        internal = None
        if metadata and "hejo_buttons" in metadata:
            try:
                frame["buttons"], internal = self._buttons(metadata, dict(
                    msg_id=message_id, employee=previous["employee"], thread=previous["thread"], message_text=content, **({"room":previous["room"]} if previous.get("room") else {})))
            except ValueError as exc:
                return SendResult(success=False, error=str(exc))
        elif reply_rules.has_native_buttons(previous):
            frame["buttons"] = []
        try:
            internal = self._button_policy_metadata(metadata, internal)
        except ValueError as exc:
            return SendResult(success=False, error=str(exc))
        async with self._edit_lock:
            self._pending_edits[message_id] = (frame, internal)
            if finalize:
                task = self._edit_tasks.pop(message_id, None)
                if task:
                    task.cancel()
                try:
                    await self._flush_edit(message_id)
                except (HejoJournalError, ValueError) as exc:
                    return SendResult(success=False, error=str(exc))
            elif message_id not in self._edit_tasks:
                self._edit_tasks[message_id] = asyncio.create_task(self._deferred_edit(message_id))
        return SendResult(success=True, message_id=message_id)

    async def _edit_split(self, chat_id, message_id, previous, chunks, finalize, metadata):
        async with self._edit_lock:
            task = self._edit_tasks.pop(message_id, None)
            if task:
                task.cancel()
            self._pending_edits.pop(message_id, None)
            parts = self._stream_parts.setdefault(message_id, [message_id])
            last_message = self.journal.message(parts[-1]) or previous
            if "hejo_buttons" not in metadata and reply_rules.has_native_buttons(last_message):
                # The prompt belongs to the last part, even when the first part is the edit target.
                metadata = dict(metadata, hejo_buttons=[])
                metadata.pop("_hejo_native_buttons", None)
            try:
                for index, chunk in enumerate(chunks):
                    last = index == len(chunks) - 1
                    piece = dict(metadata, thread_id=previous["thread"], hermes_profile=previous["employee"])
                    if not last:
                        for field in ("hejo_buttons", "_hejo_native_buttons", "hejo_checklist", "hejo_reply_state"):
                            piece.pop(field, None)
                    if index >= len(parts):
                        result = await self.send(chat_id, chunk, metadata=piece)
                        if not result.success:
                            return result
                        parts.append(result.message_id)
                    frame = {"type":"edit", "msg_id":parts[index], "text":chunk,
                             "final":finalize or not last, "buttons":[], **self._checklist(piece)}
                    internal = None
                    if last and ("hejo_buttons" in piece or "_hejo_native_buttons" in piece):
                        frame["buttons"], internal = self._buttons(piece, dict(msg_id=parts[index],
                            employee=previous["employee"], thread=previous["thread"], message_text=chunk,
                            **({"room":previous["room"]} if previous.get("room") else {})))
                    elif last:
                        frame["buttons"] = last_message.get("buttons", [])
                        mappings = last_message.get("_meta", {}).get("buttons", {})
                        if mappings:
                            internal = {"buttons":{key:{**value, "msg_id":parts[index], "message_text":chunk}
                                                   for key, value in mappings.items()}}
                    if previous.get("room"):
                        frame["room"] = previous["room"]
                    await self._record(frame, self._button_policy_metadata(piece, internal))
                for extra in parts[len(chunks):]:
                    await self._record({"type":"delete", "msg_id":extra})
                del parts[len(chunks):]
                return SendResult(success=True, message_id=message_id)
            except (HejoJournalError, ValueError) as exc:
                return SendResult(success=False, error=str(exc))

    async def _flush_edit(self, msg_id):
        frame, internal = self._pending_edits.pop(msg_id)
        await self._record(frame, internal)

    async def delete_message(self, chat_id, message_id):
        owner = getattr(self, "_owner_profile", None) or "default"
        scope = _delivery_scope.get()
        if scope is not None:
            if self.forwarder and scope[0] != owner:
                return False
            # Local deletion supplies the address and thread without an origin message.
            owner, scoped_chat, scoped_thread = scope[:3]
            if chat_id != scoped_chat:
                return False
        target = adapter_registry.connected() if self.forwarder else self
        if target is None or not target.is_connected:
            return False
        address = chat_id if chat_id.startswith("room:") else (owner if self.forwarder else chat_id)
        async with target._edit_lock:
            message = target.journal.message(message_id)
            if (not message or message.get("role") != "employee" or message.get("employee") != owner
                    or (scope is not None and message.get("thread") != scoped_thread)
                    or ("room:"+message["room"] if message.get("room") else message["employee"]) != address):
                return False
            task = target._edit_tasks.pop(message_id, None)
            if task:
                task.cancel()
            target._pending_edits.pop(message_id, None)
            try:
                await target._record({"type":"delete", "msg_id":message_id})
                return True
            except (HejoJournalError, ValueError):
                return False

    async def _finish_streams(self, chat_id, employee, thread):
        async with self._edit_lock:
            for msg_id, key in tuple(self.journal.message_threads.items()):
                if key != (chat_id[5:] if chat_id.startswith("room:") else chat_id, thread):
                    continue
                message = self.journal.message(msg_id)
                if not message or message.get("role") != "employee" or message.get("employee") != employee:
                    continue
                pending = self._pending_edits.get(msg_id)
                if pending:
                    frame, internal = pending
                else:
                    frame, internal = {"type":"edit", "msg_id":msg_id, "text":message["text"], "final":message.get("final", True)}, None
                    if message.get("room"):
                        frame["room"] = message["room"]
                if frame["final"]:
                    continue
                task = self._edit_tasks.pop(msg_id, None)
                if task:
                    task.cancel()
                self._pending_edits.pop(msg_id, None)
                await self._record({**frame, "final":True}, internal)

    async def _deferred_edit(self, msg_id):
        try:
            await asyncio.sleep(0.5)
            async with self._edit_lock:
                await self._flush_edit(msg_id)
        except (ThreadDeleted, RoomDeleted, RoomReadOnly):
            pass
        except ValueError:
            log.warning("stream_edit_too_large")
            await self.server.error("too_large")
        except HejoJournalError:
            log.error("stream_edit_journal_failed")
        finally:
            if self._edit_tasks.get(msg_id) is asyncio.current_task():
                self._edit_tasks.pop(msg_id, None)

    async def owner_message(self, profile, chat_id, thread_id, msg_id):
        """Read an owner's original message only within this employee's delivery scope."""
        if self.forwarder:
            result = await self._forward("owner_message", thread_id, msg_id, chat_id=chat_id)
            return result if isinstance(result, dict) else None
        message = self.journal.message(msg_id)
        if not message or message.get("role") != "owner" or message.get("thread") != thread_id:
            return None
        room = message.get("room")
        actual_chat = "room:" + room if room else message.get("employee")
        if not profile or chat_id != actual_chat:
            return None
        metadata = message.get("_meta", {})
        delivery = _project_delivery.get()
        carried = (delivery is not None and (profile, chat_id, thread_id, msg_id) ==
                   (delivery["target"], delivery["chat"], delivery["thread"], delivery["message"]))
        if room:
            if (room not in self.journal.rooms or room in self.journal.deleted_rooms
                    or (profile not in metadata.get("recipients", []) and
                        not (carried and profile in self.journal.rooms[room]["members"]))):
                return None
        elif message.get("employee") != profile and not carried:
            return None
        return {"msg_id": message["msg_id"], "text": message["text"], "chat_id": actual_chat,
                "thread_id": message["thread"], "answer_to": message.get("answer_to"), "ts": message["ts"],
                "files": [{key: entry[key] for key in ("path", "mime", "name")}
                          for entry in metadata.get("files", [])]}

    async def employee_message(self, profile, chat_id, thread_id, msg_id):
        """Read one live post written by this employee in the specified conversation."""
        if self.forwarder:
            result = await self._forward("employee_message", thread_id, msg_id, chat_id=chat_id)
            return result if isinstance(result, dict) else None
        message = self.journal.message(msg_id)
        if (not profile or not message or message.get("role") != "employee"
                or message.get("employee") != profile or message.get("thread") != thread_id):
            return None
        room = message.get("room")
        actual_chat = "room:" + room if room else message.get("employee")
        if chat_id != actual_chat:
            return None
        if room and (room not in self.journal.rooms or room in self.journal.deleted_rooms):
            return None
        return {"msg_id": message["msg_id"], "text": message["text"], "chat_id": actual_chat,
                "thread_id": message["thread"], "employee": profile, "ts": message["ts"]}

    async def latest_employee_message(self, profile, chat_id, thread_id, before_msg_id):
        """Last live employee post preceding a verified owner event in this scope."""
        if self.forwarder:
            return await self._forward('latest_employee_message', thread_id, before_msg_id, chat_id=chat_id)
        if await self.owner_message(profile, chat_id, thread_id, before_msg_id) is None:
            return None
        boundary = self.journal.message(before_msg_id)['seq']
        for row in reversed(self.journal.records):
            if row['type'] != 'message' or row['seq'] >= boundary:
                continue
            post = await self.employee_message(profile, chat_id, thread_id, row['msg_id'])
            if post and post['text'].strip():
                return post
        return None

    async def first_thread_message(self, chat_id, thread_id, *, metadata=None):
        """Return the first live message this employee wrote, never another speaker's.

        Report integrations use a projected copy, not the journal or transport cache.
        """
        if self.forwarder:
            return await self._forward("first_thread_message", thread_id,
                                       chat_id=chat_id, metadata=metadata)
        employee = (metadata or {}).get("hermes_profile") or chat_id
        room = chat_id[5:] if chat_id.startswith("room:") else None
        if room and (room not in self.journal.rooms or room in self.journal.deleted_rooms):
            return None
        for row in self.journal.records:
            if (row["type"] != "message" or row.get("role") != "employee"
                    or row.get("employee") != employee or row.get("thread") != thread_id
                    or row.get("room") != room):
                continue
            message = self.journal.message(row["msg_id"])
            if message:
                return {"msg_id": message["msg_id"], "text": message["text"]}
        return None

    async def set_reply_state(self, msg_id, state):
        if self.forwarder:
            target = adapter_registry.connected()
            if target is None or not target.is_connected:
                log.error("hejo_primary_unavailable")
                return SendResult(success=False, error="hejo_primary_unavailable")
            if target.journal.room_id({"type":"state","msg_id":msg_id}) in target.journal.deleted_rooms:
                log.warning("room_deleted_drop")
                return
            message = target.journal.message(msg_id)
            if target.journal.message_threads.get(msg_id) in target.journal.deleted_threads:
                log.warning("thread_deleted_drop")
                return
            if not message or message["employee"] != self._owner_profile:
                raise ValueError("message_not_found")
            return await target.set_reply_state(msg_id, state)
        if state not in REPLY_STATES:
            raise ValueError("invalid_reply_state")
        if self.journal.message_threads.get(msg_id) in self.journal.deleted_threads:
            log.warning("thread_deleted_drop")
            return
        if self.journal.room_id({"type":"state","msg_id":msg_id}) in self.journal.deleted_rooms:
            log.warning("room_deleted_drop")
            return
        message = self.journal.message(msg_id)
        if not message:
            raise ValueError("message_not_found")
        try:
            await self._record({"type": "state", "msg_id": msg_id, "reply_state": state, **({"room":message["room"]} if message.get("room") else {})})
        except (ThreadDeleted, RoomDeleted, RoomReadOnly):
            pass

    def register_click_handler(self, kind, handler):
        if kind not in {"reply", "project_referral", "project_connection"} or not callable(handler):
            raise ValueError("invalid_click_handler")
        self._click_handlers[kind] = handler

    def project_scope(self):
        gate = adapter_registry.connected() if self.forwarder else self
        if not gate or not gate.server:
            return None
        return "hejo:" + hashlib.sha256(str(gate.server.home.resolve()).encode()).hexdigest()

    def project_recipient(self, source, target):
        if self.forwarder:
            primary = adapter_registry.connected()
            return primary is not None and primary.project_recipient(source, target)
        if (not self.is_connected or source.get("scope_id") != self.project_scope() or
                not self._is_sender_authorized("owner", "dm", source["chat_id"], thread_id=source["thread_id"]) or
                target not in {employee["id"] for employee in self.employees()}):
            return False
        chat = source["chat_id"]
        if not chat.startswith("room:"):
            return True
        room = self.journal.rooms.get(chat[5:])
        return bool(room and chat[5:] not in self.journal.deleted_rooms and target in room["members"])

    def project_connection_question(self, identifier, profile):
        row = self.journal.message(identifier)
        if not row or row.get("role") != "employee" or row.get("employee") != profile:
            return None
        pending = self.journal.history.resolve(identifier, include_policy=True)
        proposal = row.get("_meta", {}).get("project_referral")
        if not pending or pending.get("answer") or not reply_rules.defer_decision(pending):
            return None
        if proposal and not self.project_recipient(proposal["source"], profile):
            return None
        return proposal, row

    async def recheck_project_connection(self, identifier, profile):
        question = self.project_connection_question(identifier, profile)
        handler = self._click_handlers.get("project_connection")
        if not question or not question[0] or not handler:
            return {"status":"unavailable", "notice":"원 요청을 다시 열어 연결과 결정 상태를 확인해 주세요."}
        return await handler(*question, profile)

    async def deliver_project(self, source, target, delivery_id):
        if self.forwarder:
            primary = adapter_registry.connected()
            if primary is None:
                raise ProfileUnserved()
            return await primary.deliver_project(source, target, delivery_id)
        if not self.project_recipient(source, target):
            raise ValueError("recipient_unavailable")
        chat, thread, msg = source["chat_id"], source["thread_id"], source["message_id"]
        original = await self.owner_message(source["profile"], chat, thread, msg)
        row = self.journal.message(msg)
        if not original or not row or row["files"] or original.get("answer_to"):
            raise ValueError("original_unavailable")
        adapter, transport = self._owner_source(target, chat, user_id="owner", thread_id=thread,
                                               message_id=msg, scope_id=self.project_scope())
        event = MessageEvent(text=original["text"], source=transport, user_id="owner", message_id=msg,
            allow_gateway_control=False, raw_message={"text": original["text"]},
            metadata={"project_continuation": True, "project_delivery": delivery_id})
        token = _project_delivery.set(dict(target=target, chat=chat, thread=thread, message=msg))
        scope = _delivery_scope.set((target, chat, thread, msg))
        try:
            await self._dispatch_owner_event(adapter, event, require_idle=True)
        finally:
            _delivery_scope.reset(scope)
            _project_delivery.reset(token)

    def _question_lock(self, identifier):
        return self._question_locks.setdefault(identifier, asyncio.Lock())

    def _question_error(self, question, conn):
        room = question.get("room")
        if room:
            current = self.journal.rooms.get(room)
            if "rooms" not in conn.features or not current or question["employee"] not in current["members"]:
                return "button_expired"
        if question["employee"] not in {employee["id"] for employee in self.employees()}:
            return "button_expired"
        if self._is_sender_authorized("owner", "dm", "room:" + room if room else question["employee"],
                                      thread_id=question["thread"]) is False:
            return "unauthorized"

    @asynccontextmanager
    async def _reply_errors(self, request, conn):
        token = _reply_task.set(asyncio.current_task())
        try:
            yield
        except FrameError as exc:
            await self.server.error(str(exc), request.get("id"), conn)
        except HejoJournalError:
            await self.server.error("journal_write_failed", request.get("id"), conn)
        except (ThreadDeleted, RoomDeleted, RoomReadOnly):
            await self.server.error("button_expired", request.get("id"), conn)
        except Exception as exc:
            log.warning("reply_dispatch_failed type=%s", type(exc).__name__)
            await self.server.error("dispatch_failed", request.get("id"), conn)
        finally:
            _reply_task.reset(token)

    async def click(self, frame, conn, *, source=None):
        identifier = frame["msg_id"]
        async with self._reply_errors(frame, conn), self._question_lock(identifier):
            client_key = frame.get("client_msg_id")
            if client_key is not None and (source is not None or "question_opinion" not in conn.features):
                raise FrameError("invalid_frame")
            # The ordinary send path takes the same lock before checking and recording a key.
            async with self.files.lock if client_key is not None else nullcontext():
                original = self.journal.message(identifier)
                if not original:
                    return await self.server.error("button_expired", frame.get("id"), conn)
                if error := self._question_error(original, conn):
                    return await self.server.error(error, frame.get("id"), conn)
                # The first row determines whether the room request flow owns this prompt.
                first = self.journal.first_message(identifier)
                request_prompt = (first or original).get("_meta", {}).get(ROOM_REQUEST_META)
                if request_prompt is not None and "state" in request_prompt:
                    # Anything written by the room request flow, answered or not: its own journal state decides.
                    # There is no undo window or click_ack, and a stale click must not become an owner answer.
                    if source is not None or client_key is not None:
                        raise FrameError("button_expired")
                    await self.room_requests.click(frame, conn, request_prompt)
                    return
                button_id = frame["button_id"]

                if client_key is not None:
                    policy = self.journal.history.message(identifier) or {}
                    if reply_rules.defer_decision(policy) and not getattr(conn, "defer_ready", False):
                        raise FrameError("button_expired")
                    previous = self._owner_message_by_client_key(client_key)
                    if previous is not None:
                        undo = previous.get("_meta", {}).get("undo", {})
                        if (not undo.get("keyed_opinion") or previous.get("answer_to") != identifier
                                or previous["text"] != frame.get("text") or undo.get("button_id") != button_id):
                            raise FrameError("client_msg_id_conflict")
                        if not self.journal.message(previous["msg_id"]):
                            raise FrameError("button_expired")
                        delivery = self.journal.history.undo(previous["msg_id"])
                        if not delivery or not delivery.get("delivered"):
                            raise FrameError("delivery_unconfirmed")
                        remaining = max(0, min(reply_rules.UNDO_SECONDS,
                                               int((datetime.fromisoformat(undo["until"]) - self._reply_clock()).total_seconds())))
                        await self._ack_click(conn, identifier, previous["msg_id"], undo, remaining, frame.get("id"))
                        return
                projected = self.journal.history.resolve(identifier, include_policy=True)
                if not projected or "answer" not in projected:
                    raise FrameError("button_expired")
                button = next((b for b in projected["buttons"] if b["id"] == button_id), None)
                if button_id == "std:comment" and not reply_rules.explicit_buttons_only(projected):
                    button = reply_rules.standard()[2]
                if not button or (reply_rules.defer_decision(projected) and (
                        not getattr(conn, "defer_ready", False) or button["role"] == "confirm")):
                    return await self.server.error("button_expired", frame.get("id"), conn)
                if client_key is not None and (button["role"] != "comment" or button["kind"] != "reply"):
                    raise FrameError("invalid_frame")
                text = button["label"]
                if button["role"] == "comment":
                    if client_key is not None and (
                            original.get("reply_state") in {"closed", "answered"} or original.get("checklist") is not None):
                        raise FrameError("button_expired")
                    text = frame.get("text")
                    if not isinstance(text, str) or not text.strip() or len(text) > 4000:
                        return await self.server.error("invalid_text", frame.get("id"), conn)
                    if client_key is None:
                        text = text.strip()
                elif "text" in frame:
                    return await self.server.error("invalid_text", frame.get("id"), conn)
                if projected["answer"] and not button["repeat"]:
                    return await self.server.error("button_expired", frame.get("id"), conn)
                proposal = original.get("_meta", {}).get("project_referral")
                referral_decision = proposal and button["role"] in {"approve", "reject"}
                if referral_decision:
                    handler = self._click_handlers.get("project_referral")
                    if source is not None or not handler or not getattr(conn, "defer_ready", False):
                        raise FrameError("button_expired")
                    outcome = await handler(proposal, original, button["role"])
                    if outcome != "accepted":
                        await self.send("room:" + original["room"] if original.get("room") else original["employee"],
                                        outcome, metadata={"hermes_profile":original["employee"],
                                        "thread_id":original["thread"], "hejo_button_policy_version":1})
                        raise FrameError("dispatch_failed")
                now = self._reply_clock()
                until = (now if referral_decision else now + timedelta(seconds=reply_rules.UNDO_GRACE_SECONDS)).isoformat()
                undo = dict(until=until, button_id=button_id, kind=button["kind"], label=button["label"])
                if client_key is not None:
                    undo["keyed_opinion"] = True
                if source is not None:
                    undo["source"] = source
                room = {"room": original["room"]} if original.get("room") else {}
                prior_context = self.room_context(original["room"], original["thread"], original["employee"]) if room else None
                answer = await self._record(dict(type="message", msg_id=str(uuid.uuid4()), employee=original["employee"],
                    thread=original["thread"], role="owner", text=text, files=[], buttons=[], reply_state=None,
                    client_msg_id=client_key or str(uuid.uuid4()), ts=now.isoformat(), answer_to=identifier, undo_until=until, **room),
                    {"undo":undo, **({"recipients":[original["employee"]]} if room else {})})
            if referral_decision:
                await self._record(dict(type="state", msg_id=answer["msg_id"], **room),
                                   {"delivered": self._reply_clock().isoformat()})
                await conn.send(dict(v=1, type="click_ack", msg_id=identifier, button_id=button_id,
                    answer_id=answer["msg_id"], undo_seconds=0, undo_until=until))
            else:
                await self._deliver_answer(original, answer, undo, conn, retry=False, prior_context=prior_context,
                                           request_id=frame.get("id") if client_key is not None else None)

    async def _deliver_answer(self, question, answer, undo, conn, *, retry, prior_context=None, request_id=None):
        room = {"room": question["room"]} if question.get("room") else {}
        identifier = question["msg_id"]
        if undo["kind"] == "reply":
            click = dict(msg_id=identifier, button_id=undo["button_id"], label=undo["label"],
                         employee=question["employee"], thread=question["thread"], message_text=question["text"], **room)
            policy = self.journal.history.message(identifier) or {}
            if reply_rules.defer_decision(policy):
                click["defer_decision"] = True
            handler = self._click_handlers.get("reply")
            if not handler or not await handler(click):
                metadata = dict(label=undo["label"], message_id=identifier, message_text=question["text"])
                if reply_rules.word(undo["label"]) == "의견":
                    metadata.update(label="의견", comment=True)
                if retry and room:
                    prior_context = self.room_context(question["room"], question["thread"], question["employee"],
                                                      before=answer["seq"])
                text = answer["text"]
                if metadata.get("comment") and undo.get("keyed_opinion"):
                    quoted = "\n".join("> " + line for line in question["text"].split("\n"))
                    text = with_context(f"{identifier}\n{quoted}", text, "원 질문")
                delivered = await self._reply_event(question, text, answer["msg_id"],
                                                    {"_hermes_button": metadata}, conn, prior_context=prior_context)
                if not delivered:
                    raise FrameError("delivery_failed" if undo.get("keyed_opinion") else "button_expired")
        else:
            mapping = question.get("_meta", {}).get("buttons", {}).get(undo["button_id"])
            if retry and not mapping:
                mapping = next((row["_meta"]["buttons"][undo["button_id"]] for row in reversed(self.journal.records)
                                if row.get("msg_id") == identifier and undo["button_id"] in
                                row.get("_meta", {}).get("buttons", {})), None)
            try:
                resolved = mapping is not None and await native_buttons.resolve(mapping)
            except Exception as exc:
                log.warning("native_reply_failed type=%s", type(exc).__name__)
                if not retry:
                    await self._record(dict(type="delete", msg_id=answer["msg_id"], **room))
                raise FrameError("button_expired") from None
            if not resolved and not retry:
                await self._record(dict(type="delete", msg_id=answer["msg_id"], **room))
            chat = "room:" + question["room"] if room else question["employee"]
            text = question["text"]
            if resolved:
                text += "\n\n" + native_buttons.decision(mapping, self.owner_label("나"))
            if question.get("buttons"):
                result = await self.edit_message(chat, identifier, text, finalize=True, metadata={"hejo_buttons":[]})
                if not result.success:
                    raise FrameError("journal_write_failed")
            if not resolved:
                raise FrameError("button_expired")
        await self._record(dict(type="state", msg_id=answer["msg_id"], **room),
                           {"delivered": self._reply_clock().isoformat()})
        await self._ack_click(conn, identifier, answer["msg_id"], undo, reply_rules.UNDO_SECONDS, request_id)

    async def _ack_click(self, conn, identifier, answer_id, undo, seconds, request_id):
        frame = dict(v=1, type="click_ack", msg_id=identifier, button_id=undo["button_id"],
                     answer_id=answer_id, undo_seconds=seconds, undo_until=undo["until"])
        if request_id is not None:
            frame["id"] = request_id
        await conn.send(frame)

    def _owner_message_by_client_key(self, key):
        return next((row for row in self.journal.records
                     if row.get("role") == "owner" and row.get("client_msg_id") == key), None)

    async def _reply_event(self, question, text, event_id, raw, conn, *, prior_context=None):
        frame = dict(employee=question["employee"], thread=question["thread"], targeted=True, text=text)
        if question.get("room"):
            frame["room"] = question["room"]
        return await self.receive(frame, conn, raw=raw, event_id=event_id, prior_context=prior_context)

    async def change_answer(self, frame, conn):
        identifier = frame["answer_id"]
        answer = self.journal.message(identifier)
        if not answer or answer.get("role") != "owner":
            return await self.server.error("retract_expired", frame.get("id"), conn)
        async with self._reply_errors(frame, conn), self._question_lock(answer.get("answer_to") or identifier):
            if not self.journal.message(identifier):
                raise FrameError("retract_expired")
            if error := self._question_error(answer, conn):
                raise FrameError(error)
            if not answer.get("answer_to"):
                raise FrameError("already_sent" if frame["type"] == "redeliver" else "retract_expired")
            question = self.journal.message(answer["answer_to"])
            if question and question.get("_meta", {}).get("project_referral"):
                raise FrameError("already_sent" if frame["type"] == "redeliver" else "retract_expired")
            policy = self.journal.history.message(answer["answer_to"]) or {}
            if reply_rules.defer_decision(policy) and not getattr(conn, "defer_ready", False):
                raise FrameError("retract_expired")
            undo = self.journal.history.undo(identifier)
            if frame["type"] == "redeliver":
                if not undo or undo.get("delivered"):
                    return await self.server.error("already_sent", frame.get("id"), conn)
                if question is None:
                    return await self.server.error("button_expired", frame.get("id"), conn)
                return await self._deliver_answer(question, answer, undo, conn, retry=True)
            if not undo or self._reply_clock() > datetime.fromisoformat(undo["until"]):
                return await self.server.error("retract_expired", frame.get("id"), conn)
            try:
                await self._record(dict(type="delete", msg_id=identifier,
                                        **({"room": answer["room"]} if answer.get("room") else {})))
            except Exception as exc:
                # Publication can fail after the journal has already committed the delete.
                if identifier not in self.journal.deleted_messages:
                    raise FrameError("journal_write_failed") from exc
                log.warning("retract_publish_failed type=%s", type(exc).__name__)
            try:
                if undo["kind"] == "reply" and question and question.get("reply_state") == "answered":
                    records = reversed(self.journal.records)
                    state = next((r for r in records if r.get("msg_id") == question["msg_id"] and "reply_state" in r), {})
                    remaining = self.journal.history.resolve(question["msg_id"]).get("answer")
                    if state.get("seq", 0) > answer["seq"] and not remaining:
                        await self.set_reply_state(question["msg_id"], "asked")
            except Exception as exc:
                log.warning("retract_state_failed type=%s", type(exc).__name__)
            try:
                metadata = dict(message_id=answer["answer_to"], answer_id=identifier, label=undo["label"])
                notified = await self._reply_event(answer, reply_rules.RETRACT_TEXT, str(uuid.uuid4()),
                                                   {"_hermes_retract": metadata}, conn)
                if not notified:
                    log.warning("retract_notify_failed type=not_delivered")
            except Exception as exc:
                log.warning("retract_notify_failed type=%s", type(exc).__name__)
            await conn.send(dict(v=1, type="retract_ack", answer_id=identifier))

    def current_delivery(self):
        """(employee, room_id, thread_id, message_id) of the owner message being delivered now, else None."""
        scope = _delivery_scope.get()
        if (not scope or len(scope) != 4 or not isinstance(scope[1], str) or not scope[1].startswith("room:")
                or not isinstance(scope[3], str)):
            return None
        employee, chat, thread, message = scope
        return employee, chat[5:], thread, message

    def _room_requests_for(self, request):
        """The flow that owns the journal when the request is the delivery being handled now, else None."""
        if _delivery_scope.get() != (request.employee_id, "room:" + request.room_id, request.thread_id, request.id):
            return None
        target = adapter_registry.connected() if self.forwarder else self
        return target.room_requests if target is not None else None

    async def offer_room_request(self, check, selection, progress):
        flow = self._room_requests_for(check.request)
        return await flow.offer(check, selection, progress) if flow is not None else False

    async def propose_room_request(self, kind, payload):
        """An employee's proposal for the owner's approval: "offered", "denied" or "unavailable".

        kind is "referral" (publish a draft and assign it to the requesting employee) or "revoke" (revoke
        one employee's assignment). The payload names the delivery it belongs to; the gate accepts it
        only while that is the owner message being delivered. A refused proposal writes nothing.
        """
        proposal = room_proposals.parse(kind, payload)
        flow = self._room_requests_for(proposal.request) if proposal is not None else None
        if flow is None or flow.service is None:
            return "denied" if flow is None else "unavailable"
        request = proposal.request
        target = adapter_registry.connected() if self.forwarder else self
        if (
            flow._latest(request.id) or not flow._live(request)
            or (proposal.target is not None and not any(item["id"] == proposal.target for item in target.employees()))
        ):
            return "denied"
        if await flow.negotiated(request) != 2:
            return "unavailable"
        check = room_decisions.Preparation(request, item_available=False, access_allowed=True)
        selection = room_decisions.Selection(room_decisions.CandidateStatus.ELIGIBLE, proposal.plan)
        return await flow.offer_as(
            check, selection, proposal.progress, revoking=proposal.kind == "revoke",
            carried={"version": 2, "proposal": proposal.record},
        )

    async def room_turn_finished(self):
        """The turn of the delivery being handled is over. Only that delivery's own turn is ended; a call
        from outside a delivery, or for a turn already ended, is ignored."""
        target = adapter_registry.connected() if self.forwarder else self
        return target is not None and target.room_requests.turn_finished(self.current_delivery())

    async def wake_room_request(self, request_id):
        """Look again now at a request waiting for a guidebook read. Only a delivery of that request may ask."""
        scope = self.current_delivery()
        target = adapter_registry.connected() if self.forwarder else self
        return target is not None and target.room_requests.wake(request_id, scope)

    async def room_shelf_context(self, room_id, thread, employee):
        """The "[방 선반]" lines for one recipient: the room's pins that this employee's owner view of the shelf lists.

        Kinds and names only. Nothing is asked of the catalog when the room has no pin, and a lookup that fails or a
        CLI that is not installed only leaves the lines out: the delivery itself never waits on, or fails with, the shelf.
        """
        pins = self.journal.room_shelf_pins.get(room_id, ())
        provider = self.room_catalog
        if not pins or provider is None:
            return None
        try:
            async with asyncio.timeout(5):
                items = await provider(room_id, employee, thread)
        except Exception:
            return None
        names = {"tool": "도구", "guidebook": "가이드북"}
        lines = [f"- {names[item['kind']]}: {item['title']}" for item in items
                 if (item["kind"], item["id"]) in pins and item["kind"] in names]
        return "[방 선반]\n" + "\n".join(lines) if lines else None

    async def deliver_start(self, request, start_id, note, basis):
        """One employee turn in the request's room thread, caused by the owner's recorded start approval.

        It is not an owner message: nothing is written as one, and the event carries its basis in raw_message.
        """
        room = self.journal.rooms.get(request.room_id)
        cleanup = getattr(self.server, "agent_deletion", None)
        if (
            room is None or request.employee_id not in room.get("members", ()) or room.get("archived")
            or (cleanup and cleanup.blocked(request.employee_id)) or request.room_id in self.journal.deleted_rooms
            or self.journal.deleted(request.room_id, request.thread_id)
        ):
            return False
        try:
            adapter, source = self._owner_source(request.employee_id, chat_id="room:" + request.room_id,
                                                 chat_type="dm", user_id="owner",
                                                 thread_id=request.thread_id, message_id=start_id)
        except ProfileUnserved:
            return False
        description = (room.get("description") or "")
        shelf = await self.room_shelf_context(request.room_id, request.thread_id, request.employee_id)
        token = _delivery_scope.set((request.employee_id, source.chat_id, request.thread_id, start_id))
        try:
            await self._dispatch_owner_event(adapter, MessageEvent(
                text=note, source=source, user_id="owner", message_id=start_id,
                channel_context="\n\n".join(part for part in (
                    f"[방 역할]\n{description}" if description.strip() else None, shelf) if part) or None,
                raw_message={"hejo_start_delivery": basis}))
        except ProfileUnserved:
            return False
        finally:
            _delivery_scope.reset(token)
        return True

    async def delegated_room_policy(self, target_room_id, prompt, *, approval=None):
        """Preview or apply a change from the gate's verified owner-message delivery."""
        scope = _delivery_scope.get()
        primary = adapter_registry.connected() if self.forwarder else self
        if not scope or len(scope) != 4 or not scope[1].startswith("room:") or primary is None or primary.server is None:
            return {"outcome": "denied", "effects": []}
        employee, chat, thread, message = scope
        return await change_room_policy(primary.server, RoomRequest(message, chat[5:], thread, employee),
                                        target_room_id, prompt, approval)

    def _project_report_employee(self, journal, request, assignment_id):
        meta = request.get("_meta", {}) if request else {}
        if (not self.is_connected or journal is not self.journal or not request or journal.hidden(request)
                or request["role"] != "owner" or "room" in request or not valid_member_scope(meta.get("project_member_scope"))):
            raise ValueError("project_direct_unavailable")
        if assignment_id is None and meta.get("project_direct_dm") is True:
            employee = request["employee"]
        elif assignment_id and meta.get(CHIEF_FEATURE) is True and request["employee"] == "default":
            assignment = journal.message(assignment_id)
            if (not assignment or "room" in assignment or assignment["role"] != "employee"
                    or assignment["employee"] != "default" or assignment["thread"] != request["thread"]
                    or assignment.get("_meta", {}).get("project_assignment_for") != request["msg_id"]):
                raise ValueError("project_direct_unavailable")
            employee = assignment["_meta"].get("project_assignee")
        else:
            raise ValueError("project_direct_unavailable")
        if employee not in roster.project_direct_profiles(entry["id"] for entry in self.employees()):
            raise ValueError("project_direct_unavailable")
        return employee

    async def _project_destination_layout(self, request_id, source, assignment_id=None):
        if self.forwarder or not self.is_connected:
            raise ValueError("project_direct_unavailable")
        journal, hub = self.journal, self.hub
        request = next((row for row in journal.records
                        if row["type"] == "message" and row["msg_id"] == request_id), None)
        employee = self._project_report_employee(journal, request, assignment_id)
        if source is not None and (source.profile != employee or source.chat_id != employee
                                   or source.thread_id != (assignment_id or request["thread"]) or source.user_id != "owner"
                                   or source.message_id != (assignment_id or request_id)):
            raise ValueError("project_direct_unavailable")
        layout = await hub.project_layout(include_member_scope=True)
        if layout.get("member_scope") != request["_meta"]["project_member_scope"]:
            raise ValueError("project_direct_unavailable")
        return journal, hub, request, layout, assignment_id

    def _project_destination_threads(self, journal, hub, request, layout, assignment_id):
        if self.hub is not hub:
            raise ValueError("project_direct_unavailable")
        employee = self._project_report_employee(journal, request, assignment_id)
        cutover = layout["cutover"]["seq"]
        threads = {
            room_id: {}
            for room_id in layout["rooms"]
            if (room := journal.rooms.get(room_id)) is not None
            and not room.get("archived") and employee in room["members"]
        }
        if not threads:
            return threads
        starts = {}
        for row in journal.records:
            if row["type"] != "message" or row.get("room") not in threads:
                continue
            room, thread = row["room"], row["thread"]
            start = starts.setdefault((room, thread), row["seq"])
            if start > cutover and not journal.hidden(row):
                threads[room].setdefault(thread, row)
        return threads

    async def _project_destination_candidates(self, request_id, *, source=None, assignment_id=None):
        scope = await self._project_destination_layout(request_id, source, assignment_id)
        journal, _, request, layout, _ = scope
        threads = self._project_destination_threads(*scope)
        if source is not None:
            return {"rev": layout["rev"], "rooms": describe_destinations(journal, threads), "text": request["text"]}
        return {"rev": layout["rev"], "rooms": {room: sorted(ids) for room, ids in threads.items()}}

    async def _submit_project_report(self, turn, args, *, source):
        if not isinstance(args, dict) or set(args) != {"room_id", "thread_id", "text"}:
            return {"error": "invalid_project_destination"}
        room, thread, text = args["room_id"], args["thread_id"], args["text"]
        if (not isinstance(room, str) or not ID.fullmatch(room)
                or (thread is not None and (not isinstance(thread, str) or not ID.fullmatch(thread)))):
            return {"error": "invalid_project_destination"}
        if not isinstance(text, str) or not text.strip():
            return {"error": "invalid_project_report_text"}
        try:
            size = len(text.encode("utf-8"))
        except UnicodeEncodeError:
            return {"error": "invalid_project_report_text"}
        if size > LIMITS["text_bytes"]:
            return {"error": "too_large"}
        if not turn.matches(source) or not turn.offers(room, thread):
            return {"error": "invalid_project_destination"}
        try:
            scope = await self._project_destination_layout(turn.request_id, source, turn.assignment_id)
            async with self._publish_lock:
                if not turn.active:
                    return {"error": "project_direct_unavailable"}
                rooms = self._project_destination_threads(*scope)
                if room not in rooms or (thread is not None and thread not in rooms[room]):
                    return {"error": "invalid_project_destination"}
                prior = next((row for row in self.journal.records
                              if row["type"] == "message" and row.get("_meta", {}).get("project_report_for") == turn.request_id), None)
                if prior is not None:
                    if (prior["thread"] not in rooms.get(prior["room"], {}) or self.journal.hidden(prior)):
                        return {"error": "project_report_unavailable"}
                    turn.reported = True
                    return _project_report_result(prior, "already_reported")
                original_scope = scope[2]["_meta"]["project_member_scope"]
                metadata = {"project_report_for": turn.request_id}
                if turn.assignment_id:
                    metadata["project_assignment_id"] = turn.assignment_id
                row = await self._record_locked({
                    "type": "message", "msg_id": str(uuid.uuid4()), "employee": turn.employee,
                    "room": room, "thread": thread or str(uuid.uuid4()), "role": "employee",
                    "text": text, "files": [], "buttons": [], "reply_state": None,
                    "ts": datetime.now(timezone.utc).isoformat(),
                }, metadata, project_report=(turn.request_id, original_scope, turn.assignment_id))
                turn.reported = True
        except ProjectLayoutUnavailable:
            return {"error": "project_layout_unavailable"}
        except HejoJournalError:
            return {"error": "journal_write_failed"}
        except ValueError as exc:
            return {"error": str(exc)}
        if self.discord:
            self.discord.recorded(row)
        return _project_report_result(row, "reported")

    async def on_processing_start(self, event):
        start_assignment_turn(self, event)
        project_turn.set(None)
        if start_helper(self, event):
            return
        request_id = event.metadata.get(PROJECT_REQUEST)
        primary = adapter_registry.connected() if self.forwarder else self
        assignment_id = event.metadata.get(ASSIGNMENT_EVENT)
        if assignment_id:
            request_id = event.metadata.get(CHIEF_EVENT)
            if not primary or not self.forwarder or assignment_target(primary, event.source.profile) is not self:
                return
        if event.internal or not request_id or event.message_id != (assignment_id or request_id):
            return
        rooms, request_text = [], ""
        try:
            if primary is None:
                raise ProjectLayoutUnavailable()
            candidates = await primary._project_destination_candidates(
                request_id, source=event.source, assignment_id=assignment_id)
            rooms, request_text = candidates["rooms"], candidates["text"]
            status = "ready" if rooms else "empty"
        except ProjectLayoutUnavailable:
            status = "layout_unavailable"
        except ValueError:
            status = "request_unavailable"
        choices, offered = turn_choices(status, rooms, request_text)
        submit = partial(primary._submit_project_report, source=event.source) if offered else None
        peers = frozenset(eligible_peers(primary, event.source.profile)) if assignment_id and status in {"empty", "ready"} else frozenset()
        consult_peer = partial(consult, primary, source=event.source) if peers else None
        project_turn.set(ProjectTurn(request_id, event.source.profile, event.source.thread_id, choices,
                                     offered=offered, loop=asyncio.get_running_loop(),
                                     on_delivery=partial(asyncio.get_running_loop().call_soon_threadsafe,
                                                         primary.server.project_delivery, request_id, assignment_id,
                                                         "assigned") if assignment_id and status in {"empty", "ready"} else None,
                                     gateway_context=copy_context(), submit=submit, peers=peers, consult=consult_peer, assignment_id=assignment_id))

    async def on_processing_complete(self, event, outcome):
        finish_helper(event, outcome)
        finish_assignment_turn(event)
        turn = project_turn.get()
        if turn is not None and turn.event_id == event.message_id:
            turn.active = False
            project_turn.set(None)
        await super().on_processing_complete(event, outcome)

    async def _project_followup_layout(self, report_id, member_scope):
        report = self.journal.message(report_id)
        request_id = report.get("_meta", {}).get("project_report_for") if report else None
        if request_id is None:
            raise ValueError("project_followup_unavailable")
        layout = await self._project_destination_layout(request_id, None, report["_meta"].get("project_assignment_id"))
        if layout[2]["_meta"]["project_member_scope"] != member_scope:
            raise ValueError("project_followup_unavailable")
        return layout

    def _project_followup_employee(self, layout, report_id, room, thread):
        journal, _, original, _, assignment_id = layout
        report = journal.message(report_id)
        if (report is None or report["role"] != "employee" or report.get("room") != room or report["thread"] != thread
                or report["employee"] != self._project_report_employee(journal, original, assignment_id)
                or report.get("_meta", {}).get("project_report_for") != original["msg_id"]
                or thread not in self._project_destination_threads(*layout).get(room, {})):
            raise ValueError("project_followup_unavailable")
        return report["employee"]

    async def receive(self, frame, conn, raw=None, *, event_id=None, prior_context=None):
        room_id = frame.get("room")
        employee = frame["employee"]
        thread = frame.get("thread") or str(uuid.uuid4())
        chief = frame.get(CHIEF_FEATURE) is True
        if chief and (not conn.project_chief_request or employee != "default" or room_id or event_id):
            await self.server.error("project_chief_unavailable", frame.get("id"), conn)
            return
        followup = frame.get("project_followup_for")
        if followup and (not conn.project_followup or chief or not room_id or not frame.get("thread")):
            await self.server.error("project_followup_unavailable", frame.get("id"), conn)
            return
        async with self.files.lock, AsyncExitStack() as admission:
            if followup:
                saved = next((row for row in self.journal.records if row.get("role") == "owner"
                              and row.get("client_msg_id") == frame["client_msg_id"]), None)
                if saved is not None:
                    metadata = saved.get("_meta", {})
                    if (metadata.get("project_followup_for") == followup
                            and metadata.get("project_member_scope") == conn.member_scope
                            and saved.get("room") == room_id and saved["thread"] == thread
                            and saved["text"] == frame["text"]
                            and [file["file_id"] for file in saved.get("files", [])] == frame.get("files", [])):
                        await conn.send(self.server.project(saved, conn))
                        return True
                    await self.server.error("project_followup_unavailable", frame.get("id"), conn)
                    return
                try:
                    layout = await self._project_followup_layout(followup, conn.member_scope)
                    await admission.enter_async_context(self._publish_lock)
                    employee = self._project_followup_employee(layout, followup, room_id, thread)
                except (ValueError, ProjectLayoutUnavailable):
                    await self.server.error("project_followup_unavailable", frame.get("id"), conn)
                    return
            room = self.journal.rooms.get(room_id)
            known = {e["id"] for e in self.employees()}
            scope = room_id or employee
            error = None
            if room_id in self.journal.deleted_rooms:
                error = "room_deleted"
            elif room_id and not room:
                error = "room_not_found"
            elif room and not room['members']:
                error = "room_read_only"
            elif room and employee not in room['members']:
                error = "room_member_required"
            elif employee not in known:
                error = "unknown_employee"
            elif self.journal.deleted(scope, thread):
                error = "thread_deleted"
            if error:
                if event_id is not None:
                    raise FrameError(error)
                await self.server.error(error, frame.get("id"), conn)
                return
            if event_id is None:
                row = self._owner_message_by_client_key(frame["client_msg_id"])
                if row is not None:
                    if chief or row.get("_meta", {}).get(CHIEF_FEATURE):
                        meta = row.get("_meta", {})
                        if (not chief or not meta.get(CHIEF_FEATURE)
                                or meta.get("project_member_scope") != conn.member_scope or row["thread"] != thread
                                or row["text"] != frame["text"] or [f["file_id"] for f in row.get("files", [])] != frame.get("files", [])):
                            await self.server.error("client_msg_id_conflict", frame.get("id"), conn)
                            return
                    if row.get("_meta", {}).get("undo", {}).get("keyed_opinion"):
                        await self.server.error("client_msg_id_conflict", frame.get("id"), conn)
                        return
                    await conn.send(self.server.project(row, conn))
                    return True
            targets = ([employee] if followup or frame.get('targeted') else recipients(frame["text"], room, self.employees(), self.journal, thread)) if room else [employee]
            if not set(targets) <= known:
                await self.server.error("unknown_employee", frame.get("id"), conn)
                return
            room_role = (room.get("description") or "") if room else ""
            if prior_context is not None:
                contexts = {employee: prior_context}
            else:
                contexts = {target:self.room_context(room_id, thread, target) for target in targets} if room else {}
            previous = [row for row in self.journal.records if row["type"] == "message"
                        and row["msg_id"] != event_id and self.journal.message_threads.get(row["msg_id"]) == (scope, thread)]
            branch = next((row.get("_meta", {}).get("branch_context", "") for row in previous), "") if not any(row.get("role") == "owner" for row in previous) else ""
            history = [self.journal.message(row["msg_id"]) for row in previous] if not room and not branch else []
            history = [row for row in history if row]
            msg_id = event_id
            registrations = []
            if event_id is None:
                try:
                    attachments, moved = self.files.promote(employee, frame.get("files", []))
                except (UnknownFile, OSError):
                    await self.server.error("unknown_file", frame.get("id"), conn)
                    return
                try:
                    registrations = self.files.registration(employee, "owner", attachments)
                    internal = {"files":registrations, **({"recipients":targets} if room else {})}
                    if followup:
                        internal.update(project_followup_for=followup, project_member_scope=conn.member_scope)
                    if chief:
                        internal.update(project_chief_request=True, project_member_scope=conn.member_scope)
                    msg_id = str(uuid.uuid4())
                    await (self.record_held if followup else self._record)({"type":"message", "msg_id":msg_id, "employee":employee,
                        "thread":thread, "role":"owner", "text":frame["text"], "files":attachments,
                        "buttons":[], "reply_state":None, "client_msg_id":frame["client_msg_id"],
                        "ts":datetime.now(timezone.utc).isoformat(), **({"room":room_id} if room else {}),
                        **({"answer_to":frame["answer_to"]} if frame.get("answer_to") else {})}, internal)
                except HejoJournalError:
                    self.files.rollback(moved)
                    return
        name = self.owner_label(None)
        source_name = {"user_name": name} if name is not None else {}

        async def deliver(target):
            cleanup = getattr(self.server, "agent_deletion", None)
            if cleanup and cleanup.blocked(target):
                return
            if room and target not in self.journal.rooms.get(room_id, {}).get('members', ()):
                return
            try:
                adapter, source = self._owner_source(
                    target, chat_id="room:"+room_id if room else employee, chat_type="dm", user_id="owner",
                    thread_id=thread, message_id=msg_id, scope_id=self.project_scope(), **source_name)
            except ProfileUnserved:
                return False
            text = with_context(contexts.get(target, ""), frame["text"], "방 대화 — 받기 전 글") if room else frame["text"]
            text = with_context(branch, text, "이전 스레드 대화")
            restored = None
            if event_id is not None:
                context = contexts.get(target) or branch
                if context:
                    heading = "방 대화 — 받기 전 글" if room else "이전 스레드 대화"
                    restored = f"[{heading}]\n{context}"
                text = frame["text"]
            if history:
                store = getattr(adapter, "_session_store", None)
                entry = store.lookup_by_session_key(adapter._source_session_key(source)) if store else None
                if entry is None or entry.suspended:
                    names = {item["id"]:item["name"] for item in self.employees()}
                    context = conversation_lines(history, names, owner=name or "나", limit=50, characters=16000, line_characters=2000)
                    if context:
                        restored = "[이전 스레드 대화]\n" + context
            # The saved room role comes first, then the pinned shelf references, then the restored conversation.
            shelf = await self.room_shelf_context(room_id, thread, target) if room else None
            channel_context = "\n\n".join(
                part for part in (f"[방 역할]\n{room_role}" if room_role.strip() else None, shelf, restored) if part) or None
            primary = adapter_registry.connected() if self.forwarder else self
            # Every delivery of a room thread is a running turn, a button answer (event_id set) as well as an owner
            # message; only a genuine owner message may start a request discovery (below).
            if room_id and primary is not None:
                primary.room_requests.turn_started((target, room_id, thread), msg_id)
            token = _delivery_scope.set((target, source.chat_id, thread, msg_id))
            try:
                await self._dispatch_owner_event(adapter, MessageEvent(text=text, source=source, user_id="owner", message_id=msg_id,
                    metadata={CHIEF_EVENT:msg_id} if chief else {}, channel_context=channel_context,
                    raw_message=raw or frame, media_urls=[entry["path"] for entry in registrations],
                    media_types=[entry["mime"] for entry in registrations]))
                if room_id and event_id is None and self.room_requests.service is not None:
                    self.room_requests.observe_delivery(RoomRequest(msg_id, room_id, thread, target))
            except ProfileUnserved:
                if room_id and primary is not None:
                    primary.room_requests.turn_ended((target, room_id, thread), msg_id)
                return False
            except BaseException:
                # A delivery that failed has no turn whose end hook will ever run: end it here so it never holds
                # a start for the whole safety limit. A normal return leaves the end to the end-of-turn hook.
                if room_id and primary is not None:
                    primary.room_requests.turn_ended((target, room_id, thread), msg_id)
                raise
            finally:
                _delivery_scope.reset(token)
        results = await asyncio.gather(*(deliver(target) for target in targets))
        if False in results:
            await self.server.error("hejo_profile_unserved", frame.get("id"), conn)
            return False
        return True

    async def send_typing(self, chat_id, metadata=None):
        if self.forwarder:
            return await self._forward("send_typing", metadata=metadata, chat_id=chat_id)
        metadata = metadata or {}
        if chat_id.startswith("room:") and chat_id[5:] in self.journal.deleted_rooms:
            log.warning("room_deleted_drop")
            return
        employee = self._sending_employee(chat_id, metadata)
        room = self.journal.rooms.get(chat_id[5:]) if chat_id.startswith("room:") else None
        if room is not None and not room['members']:
            return
        thread = metadata.get("thread_id")
        if thread:
            self._typing_threads.setdefault(chat_id, set()).add((employee, thread))
            threads = [thread]
        else:
            threads = [entry[1] for entry in sorted(self._typing_threads.get(chat_id, set()))]
        for thread in threads:
            async with self._publish_lock:
                room = chat_id[5:] if chat_id.startswith("room:") else None
                if room in self.journal.deleted_rooms:
                    log.warning("room_deleted_drop")
                    continue
                if self.journal.deleted(room or employee, thread):
                    log.warning("thread_deleted_drop")
                    continue
                await self.server.broadcast({"v": 1, "type": "typing", "employee": employee,
                                             "thread": thread, "on": True, "ttl_seconds": 6, **({"room":room} if room else {})})
            if self.discord:
                self.discord.send_typing((room or chat_id, thread))

    async def stop_typing(self, chat_id, metadata=None):
        if self.forwarder:
            return await self._forward("stop_typing", chat_id=chat_id, metadata=metadata or {})
        active=self._typing_threads.get(chat_id,set())
        owner=self._sending_employee(chat_id, metadata)
        selected=(metadata or {}).get("thread_id")
        stopping={entry for entry in active if (not chat_id.startswith("room:") or entry[0]==owner)
                  and (selected is None or entry[1]==selected)}
        self._typing_threads[chat_id]=active-stopping
        for employee, thread in sorted(stopping):
            try:
                await self._finish_streams(chat_id, employee, thread)
            except (ThreadDeleted, RoomDeleted, RoomReadOnly):
                continue
            async with self._publish_lock:
                room = chat_id[5:] if chat_id.startswith("room:") else None
                if room in self.journal.deleted_rooms:
                    log.warning("room_deleted_drop")
                    continue
                if self.journal.deleted(room or chat_id, thread):
                    log.warning("thread_deleted_drop")
                    continue
                await self.server.broadcast({"v": 1, "type": "typing", "employee": employee, "thread": thread, "on": False, **({"room":room} if room else {})})
        if self.discord:
            room = chat_id[5:] if chat_id.startswith("room:") else None
            for _, thread in sorted(stopping):
                self.discord.wake((room or chat_id, thread))

    async def get_chat_info(self, chat_id):
        if self.forwarder:
            return await self._forward("get_chat_info", chat_id=chat_id)
        employee = next((e for e in self.employees() if e["id"] == chat_id), None)
        return {"name": employee["name"] if employee else chat_id, "type": "dm", "chat_id": chat_id}

    async def send_document(self, chat_id, file_path, caption=None, file_name=None,
                            reply_to=None, metadata=None, **kwargs):
        if helper_turn.get():
            return SendResult(success=False, error="project_assist_text_only")
        if self.forwarder:
            return await self._forward("send_document", file_path, chat_id=chat_id, caption=caption, file_name=file_name,
                                       reply_to=reply_to, metadata=metadata, **kwargs)
        employee = self._sending_employee(chat_id, metadata)
        room = chat_id[5:] if chat_id.startswith("room:") else None
        if room in self.journal.deleted_rooms:
            log.warning("room_deleted_drop")
            return SendResult(success=False, error="room_deleted_drop")
        thread = (metadata or {}).get("thread_id")
        if not thread and reply_to:
            key = self.journal.message_threads.get(reply_to)
            thread = key[1] if key else None
        if self.journal.deleted(room or employee, thread):
            log.warning("thread_deleted_drop")
            return SendResult(success=False, error="thread_deleted_drop")
        path = self.validate_media_delivery_path(file_path)
        if path is None:
            return SendResult(success=False, error="invalid_file")
        try:
            info = await self.files.copy(employee, path, file_name)
        except (OSError, ValueError):
            return SendResult(success=False, error="attachment_send_failed")
        async with self.files.lock:
            if room in self.journal.deleted_rooms:
                log.warning("room_deleted_drop")
                return SendResult(success=False, error="room_deleted_drop")
            try:
                descriptors, moved = self.files.promote(employee, [info["file_id"]])
                registrations = self.files.registration(employee, "employee", descriptors)
                result = await self.send(chat_id, caption or "", reply_to, {
                    **(metadata or {}), "_hejo_files": descriptors,
                    "_hejo_file_registration": registrations})
                if not result.success:
                    self.files.rollback(moved)
                return result
            except (OSError, ValueError):
                log.error("attachment_send_failed")
                return SendResult(success=False, error="attachment_send_failed")

    async def send_image_file(self, chat_id, image_path, caption=None, reply_to=None, metadata=None, **kwargs):
        if self.forwarder:
            return await self._forward("send_image_file", image_path, chat_id=chat_id, caption=caption,
                                       reply_to=reply_to, metadata=metadata, **kwargs)
        return await self.send_document(chat_id, image_path, caption=caption,
                                        reply_to=reply_to, metadata=metadata, **kwargs)

    async def send_image(self, chat_id, image_url, caption=None, reply_to=None, metadata=None):
        if helper_turn.get():
            return SendResult(success=False, error="project_assist_text_only")
        if self.forwarder:
            return await self._forward("send_image", image_url, chat_id=chat_id, caption=caption,
                                       reply_to=reply_to, metadata=metadata)
        safety = load_hermes_module("url_safety")
        import httpx
        async def guard(response):
            target = safety.redirect_target_from_response(response)
            if target and not safety.is_safe_url(target):
                raise ValueError("unsafe_image")
        try:
            if not safety.is_safe_url(image_url):
                raise ValueError("unsafe_image")
            async with asyncio.timeout(30), safety.create_ssrf_safe_async_client(
                    timeout=30, follow_redirects=True, event_hooks={"response":[guard]}) as client:
                async with client.stream("GET", image_url) as response:
                    response.raise_for_status()
                    mime = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                    if not mime.startswith("image/"):
                        raise ValueError("invalid_image")
                    extension = mimetypes.guess_extension(mime)
                    if not extension:
                        raise ValueError("invalid_image")
                    employee = self._sending_employee(chat_id, metadata)
                    info = await self.files.stage(employee, "image"+extension, response.aiter_bytes())
            async with self.files.lock:
                descriptors, moved = self.files.promote(employee, [info["file_id"]])
                registrations = self.files.registration(employee, "employee", descriptors)
                result = await self.send(chat_id, caption or "", reply_to, {
                    **(metadata or {}), "_hejo_files":descriptors, "_hejo_file_registration":registrations})
                if not result.success:
                    self.files.rollback(moved)
                return result
        except (OSError, ValueError, TimeoutError, httpx.HTTPError):
            return await self.send(chat_id, (caption+"\n" if caption else "") + t("platform.shared.media.image_failed"),
                                   reply_to, metadata)

    async def send_voice(self, chat_id, audio_path, caption=None, reply_to=None, metadata=None, **kwargs):
        return await self.send_document(chat_id, audio_path, caption=caption, reply_to=reply_to, metadata=metadata)

    async def send_video(self, chat_id, video_path, caption=None, reply_to=None, metadata=None, **kwargs):
        return await self.send_document(chat_id, video_path, caption=caption, reply_to=reply_to, metadata=metadata, **kwargs)

    async def _send_exec_approval_prompt(self, prompt):
        if self.forwarder:
            target = adapter_registry.connected()
            if target is None or not target.is_connected:
                log.error("hejo_primary_unavailable")
                return SendResult(success=False, error="hejo_primary_unavailable")
            return await target._send_exec_approval_prompt(replace(prompt, chat_id=prompt.chat_id if prompt.chat_id.startswith("room:") else self._owner_profile,
                metadata={**(prompt.metadata or {}), "hermes_profile": self._owner_profile}))
        return await self.send(prompt.chat_id, prompt.text, metadata={
            **(prompt.metadata or {}), "_hejo_native_buttons": native_buttons.native_metadata(
                "approval", prompt.session_key, prompt.actions)})

    async def send_clarify(self, chat_id, question, choices, clarify_id, session_key, metadata=None):
        if self.forwarder:
            return await self._forward("send_clarify", question, choices, clarify_id, session_key, chat_id=chat_id, metadata=metadata)
        if not choices:
            load_hermes_module("clarify_gateway").mark_awaiting_text(clarify_id)
            return await self.send(chat_id, question, metadata=metadata)
        native = native_buttons.native_metadata("clarify", session_key,
            [(str(choice), str(choice), "default") for choice in choices], clarify_id=clarify_id)
        native += native_buttons.native_metadata("clarify", session_key, [(t("platform.slack.clarify.other"), "", "default")],
                                           clarify_id=clarify_id, other=True)
        return await self.send(chat_id, question, metadata={**(metadata or {}), "_hejo_native_buttons": native})

    async def send_slash_confirm(self, chat_id, title, message, session_key, confirm_id, metadata=None):
        if self.forwarder:
            return await self._forward("send_slash_confirm", title, message, session_key, confirm_id, chat_id=chat_id, metadata=metadata)
        return await self.send(chat_id, title + "\n\n" + message, metadata={**(metadata or {}),
            "_hejo_native_buttons": native_buttons.native_metadata("slash", session_key,
                [(t("platform.slack.confirm.approve_once"), "once", "primary"),
                 (t("platform.slack.confirm.always_approve"), "always", "default"),
                 (t("platform.slack.confirm.cancel"), "cancel", "danger")], confirm_id=confirm_id)})
