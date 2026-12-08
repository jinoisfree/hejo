"""Hermes adapter: routes normalized events and commits outbound frames before delivery."""
import asyncio
from datetime import datetime, timezone
from dataclasses import replace
from functools import partial
from contextvars import ContextVar, copy_context
from contextlib import AsyncExitStack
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
from . import roster
from . import buttons as native_buttons
from .files import FileStore, ID, UnknownFile, RETENTION_SECONDS
from .server import GateServer, LIMITS
from .context import conversation_lines, thinking, with_context, split_text
from .rooms import RoomCommands, recipients
from .project_assignment import (
    ASSIGNMENT_EVENT, CHIEF_EVENT, CHIEF_FEATURE, assignment_target, finish_assignment_turn,
    intake_connected, intake_disconnected, start_assignment_turn,
)
from .project_assist import consult, eligible_peers, finish_helper, helper_turn, start_helper
from .project_turn import PROJECT_REQUEST, ProjectTurn, describe_destinations, project_turn, turn_choices

log = logging.getLogger(__name__)
_primary = None
# The primary is the transport for routed profiles too. Background delivery and
# its scheduled callbacks inherit the admitted event's scope, not the listener's
# default profile. No process-global current employee or second message store.
_delivery_scope = ContextVar("hejo_delivery_scope", default=None)
REPLY_STATES = {"asked", "answered", "closed"}


def _project_report_result(row, status):
    return {"status": status, "room_id": row["room"], "thread_id": row["thread"], "msg_id": row["msg_id"]}


class ThreadDeleted(ValueError):
    def __init__(self):
        super().__init__("thread_deleted_drop")


class RoomDeleted(ValueError):
    def __init__(self):
        super().__init__("room_deleted_drop")


class HejoAdapter(RoomCommands, BasePlatformAdapter):
    MAX_MESSAGE_LENGTH = 65536
    splits_long_messages = True
    supports_code_blocks = True

    def __init__(self, config, *, project_assignment_enabled=False):
        super().__init__(config, Platform("hejo"))
        self.project_assignment_enabled = project_assignment_enabled
        self.telegram = None
        self.journal = None
        self.files = None
        self._file_cleanup_task = None
        self.auth = None
        self.hub = HubLink()  # disabled until connect() reads hub.json
        self._register_task = None
        self.server = None
        self.helper_replies = {}
        self._publish_lock = asyncio.Lock()
        self._edit_lock = asyncio.Lock()
        self._pending_edits = {}
        self._edit_tasks = {}
        self._typing_threads = {}
        self._click_handlers = {}
        self._native_click_lock = asyncio.Lock()
        self._stream_parts = {}

    def employees(self):
        runner = self.gateway_runner
        multiplex = getattr(getattr(runner, "config", None), "multiplex_profiles", True)
        return roster.employees(multiplex is not False)

    @property
    def forwarder(self):
        return getattr(self, "_owner_profile", None) not in {None, "default"}

    def register_post_delivery_callback(self, session_key, callback, *, generation=None):
        # Ingress and final delivery belong to the primary even for a multiplexed turn.
        if self.forwarder:
            if _primary is not None:
                _primary.register_post_delivery_callback(session_key, callback, generation=generation)
            return
        return super().register_post_delivery_callback(session_key, callback, generation=generation)

    def pop_post_delivery_callback(self, session_key, *, generation=None):
        if self.forwarder:
            return _primary.pop_post_delivery_callback(session_key, generation=generation) if _primary is not None else None
        return super().pop_post_delivery_callback(session_key, generation=generation)

    async def _forward(self, method, *args, metadata=None, chat_id=None, **kwargs):
        target = _primary
        if target is None or not target.is_connected:
            log.error("hejo_primary_unavailable")
            return SendResult(success=False, error="hejo_primary_unavailable")
        if method in {"owner_message", "employee_message", "latest_employee_message"}:
            return await getattr(target, method)(self._owner_profile, chat_id, *args)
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
        global _primary
        if self.forwarder:
            self._mark_connected()
            intake_connected(self._owner_profile, self)
            return True
        self.journal = Journal(get_hermes_home())
        try:
            self.journal.open()
            self.files = FileStore(get_hermes_home(), self.journal)
            self.files.cleanup()
            self.auth = AuthStore(get_hermes_home())
            from .telegram import Telegram
            self.telegram = Telegram(self, get_hermes_home())
            self.server = GateServer(self)
            await self._finish_thread_deletions()
            self.cleanup_rooms()
            await self.server.start(self.config.extra.get("listen", ["127.0.0.1"]),
                                    self.config.extra.get("port", 47820))
            self.auth.local_code(self.server.port)
            self.hub = HubLink(get_hermes_home())
            if self.hub.enabled:
                self._register_task = asyncio.ensure_future(self._register())
        except (OSError, ValueError, HejoJournalError):
            if self.telegram:
                await self.telegram.close()
            if self.server:
                await self.server.stop()
            self.journal.close()
            self._set_fatal_error("hejo_start_failed", "hejo listener or journal unavailable", retryable=False)
            return False
        self._wire_plugin_handlers(self.server)
        self._mark_connected()
        _primary = self
        self._file_cleanup_task = asyncio.create_task(self._cleanup_files())
        return True

    def claims_external(self, event):
        return bool(self.telegram and self.telegram.claims_external(event))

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
        global _primary
        if _primary is self:
            _primary = None
        if self.forwarder:
            intake_disconnected(self._owner_profile, self)
            self._mark_disconnected()
            return
        if self.telegram:
            await self.telegram.close()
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
            saved = await self._record_locked(frame, internal)
        if self.telegram:
            self.telegram.recorded(saved)
        return saved

    async def _record_locked(self, frame, internal=None, *, project_report=None, project_assignment=None):
        key = ((frame.get("room", frame.get("employee")), frame.get("thread"))
               if frame["type"] == "message" else self.journal.message_threads.get(frame.get("msg_id")))
        if key and key[0] in self.journal.deleted_rooms:
            log.warning("room_deleted_drop")
            raise RoomDeleted()
        if frame["type"] != "delete" and key in self.journal.deleted_threads:
            log.warning("thread_deleted_drop")
            raise ThreadDeleted()
        self._validate_frame(frame)
        try:
            saved = await self.journal.append(dict(frame, v=1), internal)
        except HejoJournalError:
            await self.server.error("journal_write_failed")
            raise
        await self.server.broadcast(saved, project_report=project_report, project_assignment=project_assignment)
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
            context = conversation_lines(posts, names, limit=50, characters=16000, line_characters=2000)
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
        return buttons, {"buttons": mappings} if mappings else None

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
                    await self._record(frame, internal)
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
        scope = _delivery_scope.get() if not self.forwarder else None
        if scope is not None:
            owner, scoped_chat, scoped_thread = scope
            if chat_id != scoped_chat:
                return False
        target = _primary if self.forwarder else self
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
        except (ThreadDeleted, RoomDeleted):
            pass
        except ValueError:
            log.warning("stream_edit_too_large")
            await self.server.error("too_large")
        except HejoJournalError:
            log.error("stream_edit_journal_failed")
        finally:
            if self._edit_tasks.get(msg_id) is asyncio.current_task():
                self._edit_tasks.pop(msg_id, None)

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
        if self.telegram:
            self.telegram.recorded(row)
        return _project_report_result(row, "reported")

    async def on_processing_start(self, event):
        start_assignment_turn(self, event)
        project_turn.set(None)
        if start_helper(self, event):
            return
        request_id = event.metadata.get(PROJECT_REQUEST)
        primary = _primary if self.forwarder else self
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
        if room:
            if (room not in self.journal.rooms or room in self.journal.deleted_rooms
                    or profile not in message.get("_meta", {}).get("recipients", [])):
                return None
        elif message.get("employee") != profile:
            return None
        return {"msg_id": message["msg_id"], "text": message["text"], "chat_id": actual_chat,
                "thread_id": message["thread"], "answer_to": message.get("answer_to"), "ts": message["ts"]}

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
            target = _primary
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
        except (ThreadDeleted, RoomDeleted):
            pass

    def register_click_handler(self, kind, handler):
        if kind != "reply" or not callable(handler):
            raise ValueError("invalid_click_handler")
        self._click_handlers[kind] = handler

    async def click(self, frame, conn):
        message = self.journal.message(frame["msg_id"])
        button = (message or {}).get("_meta", {}).get("buttons", {}).get(frame["button_id"])
        if button and button["kind"] != "reply":
            async with self._native_click_lock:
                message = self.journal.message(frame["msg_id"])
                if not message or not any(b["id"] == frame["button_id"] for b in message.get("buttons", [])):
                    return
                if self._is_sender_authorized("owner", "dm", "room:"+message["room"] if message.get("room") else message["employee"], thread_id=message["thread"]) is False:
                    await self.server.error("unauthorized", frame.get("id"), conn)
                    return
                if not await native_buttons.resolve(button):
                    await self.server.error("button_expired", frame.get("id"), conn)
                    return
                result = await self.edit_message("room:"+message["room"] if message.get("room") else message["employee"],
                    message["msg_id"], message["text"] + "\n\n" + native_buttons.decision(button),
                    finalize=True, metadata={"hejo_buttons":[]})
                if not result.success:
                    await self.server.error("journal_write_failed", frame.get("id"), conn)
            return
        if not button or not any(b["id"] == frame["button_id"] for b in message.get("buttons", [])):
            await self.server.error("button_expired", frame.get("id"), conn)
            return
        click = {key: button[key] for key in
                 ("msg_id", "button_id", "label", "employee", "thread", "message_text")}
        if message.get("room"):
            click["room"]=message["room"]
        click["message_text"] = message["text"]
        handler = self._click_handlers.get("reply")
        if handler and await handler(click):
            return
        await self.receive({"employee": click["employee"], "thread": click["thread"],
                            "targeted": True,
                            "text": click["label"], "client_msg_id": str(uuid.uuid4()),
                            "id": frame.get("id"), "answer_to": click["msg_id"], **({"room":click["room"]} if click.get("room") else {})}, conn,
                           raw={"_hermes_button": {"label": click["label"], "message_id": click["msg_id"],
                                                   "message_text": click["message_text"]}})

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

    async def receive(self, frame, conn, raw=None):
        room_id = frame.get("room")
        employee = frame["employee"]
        thread = frame.get("thread") or str(uuid.uuid4())
        project_direct = frame.get("project_direct_dm") is True
        chief = frame.get(CHIEF_FEATURE) is True
        scoped_dm = CHIEF_FEATURE if chief else "project_direct_dm"
        followup = frame.get("project_followup_for")
        async with self.files.lock, AsyncExitStack() as admission:
            if chief and (not conn.project_chief_request or employee != "default" or room_id is not None):
                await self.server.error("project_chief_unavailable", frame.get("id"), conn)
                return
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
            if project_direct or chief:
                saved = next((row for row in self.journal.records if row.get("role") == "owner"
                              and row.get("client_msg_id") == frame["client_msg_id"]), None)
                if saved is not None:
                    meta = saved.get("_meta", {})
                    if (meta.get(scoped_dm) is True
                            and (not chief or meta.get("project_member_scope") == conn.member_scope)
                            and saved["employee"] == employee and saved["thread"] == thread
                            and saved["text"] == frame["text"]
                            and [file["file_id"] for file in saved.get("files", [])] == frame.get("files", [])):
                        await conn.send(self.server.project(saved, conn))
                        return True
                    await self.server.error("project_chief_unavailable" if chief else "project_direct_unavailable",
                                            frame.get("id"), conn)
                    return
            if room_id in self.journal.deleted_rooms:
                await self.server.error("room_deleted", frame.get("id"), conn)
                return
            room = self.journal.rooms.get(room_id)
            if room_id and not room:
                await self.server.error("room_not_found", frame.get("id"), conn)
                return
            if room and employee not in room['members']:
                await self.server.error('room_member_required', frame.get('id'), conn)
                return
            known = {e["id"] for e in self.employees()}
            if project_direct and employee not in roster.project_direct_profiles(known):
                await self.server.error("project_direct_unavailable", frame.get("id"), conn)
                return
            if employee not in known:
                await self.server.error("unknown_employee", frame.get("id"), conn)
                return
            scope = room_id or employee
            if self.journal.deleted(scope, thread):
                await self.server.error("thread_deleted", frame.get("id"), conn)
                return
            answer_to = frame.get("answer_to")
            already_answered = False
            # Keep retry lookup, decision admission, and owner append in this files.lock scope.
            for row in self.journal.records:
                if row.get("role") != "owner":
                    continue
                if row.get("client_msg_id") == frame["client_msg_id"]:
                    if row.get("_meta", {}).get("project_followup_for"):
                        await self.server.error("project_followup_unavailable", frame.get("id"), conn)
                        return
                    if row.get("_meta", {}).get(CHIEF_FEATURE):
                        await self.server.error("project_chief_unavailable", frame.get("id"), conn)
                        return
                    await conn.send(self.server.project(row, conn))
                    return True
                if answer_to and row.get("answer_to") == answer_to:
                    already_answered = True
            if answer_to and raw is None:
                request = self.journal.message(answer_to)
                if (already_answered or not room or not request or request["role"] != "employee"
                        or request.get("room") != room_id or request["thread"] != thread
                        or request["employee"] != employee or request.get("buttons") or request.get("checklist")
                        or request.get("reply_state") in {"answered", "closed"}):
                    await self.server.error("button_expired", frame.get("id"), conn)
                    return
            targets = ([employee] if followup or answer_to or frame.get('targeted')
                       else recipients(frame["text"], room, self.employees(), self.journal, thread)) if room else [employee]
            if not set(targets) <= known:
                await self.server.error("unknown_employee", frame.get("id"), conn)
                return
            contexts = {target:self.room_context(room_id, thread, target) for target in targets} if room else {}
            previous = [row for row in self.journal.records if row["type"] == "message"
                        and self.journal.message_threads.get(row["msg_id"]) == (scope, thread)]
            branch = next((row.get("_meta", {}).get("branch_context", "") for row in previous), "") if not any(row.get("role") == "owner" for row in previous) else ""
            history = [self.journal.message(row["msg_id"]) for row in previous] if not room and not branch else []
            history = [row for row in history if row]
            try:
                attachments, moved = self.files.promote(employee, frame.get("files", []))
            except (UnknownFile, OSError):
                await self.server.error("unknown_file", frame.get("id"), conn)
                return
            try:
                registrations = self.files.registration(employee, "owner", attachments)
                internal = {"files":registrations, **({"recipients":targets} if room else {})}
                if project_direct or chief:
                    internal[scoped_dm] = True
                    if conn.member_scope is not None:
                        internal["project_member_scope"] = conn.member_scope
                if followup:
                    internal["project_followup_for"] = followup
                    internal["project_member_scope"] = conn.member_scope
                msg_id = str(uuid.uuid4())
                message = {"type":"message", "msg_id":msg_id, "employee":employee,
                    "thread":thread, "role":"owner", "text":frame["text"], "files":attachments,
                    "buttons":[], "reply_state":None, "client_msg_id":frame["client_msg_id"],
                    "ts":datetime.now(timezone.utc).isoformat(), **({"room":room_id} if room else {}),
                    **({"answer_to":frame["answer_to"]} if frame.get("answer_to") else {})}
                saved = await (self._record_locked if followup else self._record)(message, internal)
            except HejoJournalError:
                self.files.rollback(moved)
                return
        if followup and self.telegram:
            self.telegram.recorded(saved)
        async def deliver(target):
            source = self.build_source(chat_id="room:"+room_id if room else employee, chat_type="dm", user_id="owner", thread_id=thread, message_id=msg_id)
            source.profile = target
            text = with_context(contexts.get(target, ""), frame["text"], "방 대화 — 받기 전 글") if room else frame["text"]
            text = with_context(branch, text, "이전 스레드 대화")
            restored = None
            if history:
                store = getattr(self, "_session_store", None)
                entry = store.lookup_by_session_key(self._source_session_key(source)) if store else None
                if entry is None or entry.suspended:
                    names = {item["id"]:item["name"] for item in self.employees()}
                    context = conversation_lines(history, names, limit=50, characters=16000, line_characters=2000)
                    if context:
                        restored = "[이전 스레드 대화]\n" + context
            # The saved room role comes first, then the restored conversation.
            room_role = (room.get("description") or "") if room else ""
            channel_context = "\n\n".join(
                part for part in (f"[방 역할]\n{room_role}" if room_role.strip() else None, restored) if part) or None
            token = _delivery_scope.set((target, source.chat_id, thread))
            try:
                await self.handle_message(MessageEvent(text=text, source=source, user_id="owner", message_id=msg_id,
                    channel_context=channel_context,
                    metadata={CHIEF_EVENT: msg_id} if chief else {PROJECT_REQUEST: msg_id} if project_direct else {},
                    raw_message=raw or frame, media_urls=[entry["path"] for entry in registrations],
                    media_types=[entry["mime"] for entry in registrations]))
            finally:
                _delivery_scope.reset(token)
        await asyncio.gather(*(deliver(target) for target in targets))
        return True

    async def send_typing(self, chat_id, metadata=None):
        if self.forwarder:
            return await self._forward("send_typing", metadata=metadata, chat_id=chat_id)
        metadata = metadata or {}
        if chat_id.startswith("room:") and chat_id[5:] in self.journal.deleted_rooms:
            log.warning("room_deleted_drop")
            return
        employee = self._sending_employee(chat_id, metadata)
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
            if self.telegram:
                self.telegram.send_typing((room or chat_id, thread))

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
            except (ThreadDeleted, RoomDeleted):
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
        if self.telegram:
            room = chat_id[5:] if chat_id.startswith("room:") else None
            for _, thread in sorted(stopping):
                self.telegram.wake((room or chat_id, thread))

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
        from tools.url_safety import create_ssrf_safe_async_client, is_safe_url, redirect_target_from_response
        import httpx
        async def guard(response):
            target = redirect_target_from_response(response)
            if target and not is_safe_url(target):
                raise ValueError("unsafe_image")
        try:
            if not is_safe_url(image_url):
                raise ValueError("unsafe_image")
            async with asyncio.timeout(30), create_ssrf_safe_async_client(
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
            target = _primary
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
            from tools.clarify_gateway import mark_awaiting_text
            mark_awaiting_text(clarify_id)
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
