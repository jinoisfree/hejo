"""Group commands and delivery context; the journal alone owns room state."""
from datetime import datetime, timezone
import logging
import re
import uuid
from .context import conversation_lines
from .journal import HejoJournalError

log = logging.getLogger(__name__)
ROOM_MEMBERSHIP = 'room_membership'


def recipients(text, room, employees, journal, thread):
    called = []
    matches = []
    for employee in employees:
        if employee['id'] not in room['members']:
            continue
        for name in [employee['name'], employee['id'], *employee.get('aliases', [])]:
            if name:
                for match in re.finditer(r'@' + re.escape(name) + r'(?![^\W_])', text):
                    matches.append((match.start(), -len(name), match.end(), employee['id']))
    end = -1
    for start, _, stop, employee in sorted(matches):
        if start >= end:
            if employee not in called:
                called.append(employee)
            end = stop
    if called:
        return called
    first = next((row for row in journal.records if row['type'] == 'message'
                  and journal.message_threads.get(row['msg_id']) == (room['id'], thread)), None)
    owners = ([first['employee']] if first['role'] == 'employee'
              else first.get('_meta', {}).get('recipients', [])) if first else []
    eligible = set(room['members']) & {employee['id'] for employee in employees}
    return [owner for owner in owners if owner in eligible] or [room['lead']]


class RoomCommands:
    def room_save_record(self, frame, identifier, existing=None, *, membership=False):
        known = {entry['id'] for entry in self.employees()}
        members, title, lead = frame['members'], frame['title'].strip(), frame['lead']
        if not title or len(set(members)) != len(members):
            raise ValueError('invalid_room')
        if not set(members) <= known:
            raise ValueError('unknown_employee')
        if membership and existing:
            if not members and (lead is not None or not existing['members']):
                raise ValueError('invalid_room')
            if members and existing['lead'] not in members:
                lead = next((member for member in existing['members'] if member in members), members[0])
        if not members:
            if not membership or not existing:
                raise ValueError('invalid_room')
        elif lead not in members or (not membership and len(members) < 2):
            raise ValueError('invalid_room')
        room = {**(existing or {}), 'id': identifier, 'title': title,
                'description': frame.get('description', ''), 'members': members, 'lead': lead,
                'archived': not members or (existing or {}).get('archived', False),
                'picture': (existing or {}).get('picture')}
        return {'v': 1, 'type': 'room', 'room': room}

    async def room_command(self, frame, conn):
        async with self.files.lock, self._publish_lock:
            discord = getattr(self, 'discord', None)
            identifier = frame.get('id') or str(uuid.uuid4())
            if identifier in self.journal.deleted_rooms:
                await self.server.error('room_deleted', identifier, conn)
                return
            existing = self.journal.rooms.get(identifier)
            if frame['type'] != 'room_save' and existing is None or frame['type'] == 'room_save' and frame.get('id') and existing is None:
                await self.server.error('room_not_found', identifier, conn)
                return
            membership = self.server.room_membership_writes and self.server.room_membership_peer(conn)
            if self.server.room_membership_writes and not membership:
                await self.server.error('update_required', identifier, conn)
                return
            if frame['type'] == 'room_archive' and not frame['archived'] and not existing['members']:
                await self.server.error('invalid_room', identifier, conn)
                return
            if not membership and ('expected_revision' in frame or existing and len(existing['members']) < 2):
                await self.server.error('room_writes_disabled', identifier, conn)
                return
            if membership and existing and frame.get('expected_revision') != self.journal.room_revisions[identifier]:
                await self.server.error('room_conflict', identifier, conn)
                return
            if frame['type'] == 'room_save':
                try:
                    record = self.room_save_record(frame, identifier, existing, membership=membership)
                except ValueError as exc:
                    await self.server.error(str(exc), identifier, conn)
                    return
            elif frame['type'] == 'room_archive':
                record = {'v': 1, 'type': 'room', 'room': {**existing, 'archived': frame['archived']}}
            else:
                record = {'v': 1, 'type': 'room_delete', 'room': identifier, 'at': datetime.now(timezone.utc).isoformat()}
            self._validate_frame(record)
            if record['type'] == 'room' and len(record['room']['members']) < 2 and not self.journal.has_compact_rooms:
                await self.server.close_legacy_room_peers()
            try:
                saved = await self.journal.append(record)
            except HejoJournalError:
                await self.server.error('journal_write_failed', identifier, conn)
                return
            await self.server.broadcast(saved)
            if frame['type'] == 'room_delete':
                try:
                    self.cleanup_rooms()
                except OSError:
                    log.warning('room_cleanup_pending')
        if discord:
            discord.recorded(saved)

    def cleanup_rooms(self):
        self.files.cleanup()
        for identifier in self.journal.deleted_rooms:
            self.server.pictures.delete('room', identifier)

    def room_context(self, room, thread, employee, *, before=None):
        missed = []
        for row in self.journal.records:
            if before is not None and row['seq'] >= before:
                break
            if row['type'] != 'message' or self.journal.message_threads.get(row['msg_id']) != (room, thread):
                continue
            current = self.journal.history.message(row['msg_id'])
            if current is None:
                continue
            # The original message names the recipients. Later delivery markers have their own metadata.
            if employee in row.get('_meta', {}).get('recipients', ()) or (
                    row['role'] == 'employee' and row['employee'] == employee):
                missed.clear()
            else:
                missed.append(current)
        return conversation_lines(missed, {e['id']: e['name'] for e in self.employees()},
                                  owner=self.owner_label("나"), limit=20, characters=4000, line_characters=500)
