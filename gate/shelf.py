"""team-kit boundary: the read-only shelf list (what each employee may open and use, in plain words).

The gate runs `<home>/bin/hermes-shelf --json`, checks the document strictly, and passes on only the
fields the app draws. Nothing is kept between requests; overlapping requests wait for one run.
"""
import asyncio
import json
import logging
import os
from pathlib import Path
import re

from hermes_constants import PROFILE_ID_RE

from . import command

log = logging.getLogger(__name__)
MAX_OUTPUT = 1024 * 1024
TIMEOUT = 20  # seconds
MAX_ITEMS = 2000
ID = re.compile(r'[A-Za-z0-9._:-]{1,120}')
ORIGINS = {'shelf', 'hermes', 'staff'}
KINDS = {'pack', 'guide'}
TEXTS = (('title', 1, 120), ('what', 0, 300), ('when', 0, 300))


class ShelfFailure(ValueError):
    pass


def _identifier(value, pattern=ID):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ShelfFailure('invalid_response')
    return value


def _rows(document, key):
    rows = document.get(key)
    if not isinstance(rows, list) or len(rows) > MAX_ITEMS or any(not isinstance(row, dict) for row in rows):
        raise ShelfFailure('invalid_response')
    return rows


def _refs(row, key, known):
    refs = row.get(key)
    if (not isinstance(refs, list) or len(refs) > MAX_ITEMS
            or any(not isinstance(ref, str) or ref not in known for ref in refs) or len(set(refs)) != len(refs)):
        raise ShelfFailure('invalid_response')
    return list(refs)


def _item(row, *extra):
    """The fields every listed thing has, kept in order; anything else the command sent is dropped."""
    item = {'id': _identifier(row.get('id'))}
    for key, check in extra:
        value = row.get(key)
        if not check(value):
            raise ShelfFailure('invalid_response')
        item[key] = value
    if type(row.get('easy')) is not bool:
        raise ShelfFailure('invalid_response')
    item['easy'] = row['easy']
    for key, lower, upper in TEXTS:
        value = row.get(key)
        if not isinstance(value, str) or not lower <= len(value) <= upper:
            raise ShelfFailure('invalid_response')
        item[key] = value
    return item


def _table(document, key, *extra):
    rows = [_item(row, *extra) for row in _rows(document, key)]
    table = {row['id']: row for row in rows}
    if len(table) != len(rows):
        raise ShelfFailure('invalid_response')  # a repeated id
    return table


def public_document(document):
    """The checked, projected document, or ShelfFailure('invalid_response'). Employees are not filtered here."""
    if not isinstance(document, dict) or type(document.get('version')) is not int or document['version'] != 1:
        raise ShelfFailure('invalid_response')
    cells = _table(document, 'cells', ('kind', lambda v: v in KINDS))
    tools = _table(document, 'tools', ('cell', lambda v: isinstance(v, str)))
    toolsets = _table(document, 'toolsets')
    guidebooks = _table(document, 'guidebooks', ('origin', lambda v: v in ORIGINS))
    for row in _rows(document, 'cells'):
        cells[row['id']].update(tools=_refs(row, 'tools', tools), toolsets=_refs(row, 'toolsets', toolsets))
    if any(tool['cell'] not in cells for tool in tools.values()):
        raise ShelfFailure('invalid_response')
    employees = []
    for row in _rows(document, 'employees'):
        employee = {'id': _identifier(row.get('id'), PROFILE_ID_RE)}
        for key, known in (('access', cells), ('guidebooks', guidebooks), ('tools', tools), ('toolsets', toolsets)):
            employee[key] = _refs(row, key, known)
        employees.append(employee)
    if len({employee['id'] for employee in employees}) != len(employees):
        raise ShelfFailure('invalid_response')
    return {'version': 1, 'cells': list(cells.values()), 'tools': list(tools.values()),
            'toolsets': list(toolsets.values()), 'guidebooks': list(guidebooks.values()), 'employees': employees}


class Shelf:
    def __init__(self, home, *, timeout=TIMEOUT):
        self.home = Path(home)
        self.executable = self.home / 'bin/hermes-shelf'
        self.timeout = timeout
        self._running = None
        self._stopped = False

    @property
    def available(self):
        return self.executable.is_file() and os.access(self.executable, os.X_OK)

    async def read(self, served):
        """`{'ok': True, 'document': …}` for the employees in `served`, or `{'ok': False, 'reason': …}`."""
        if self._stopped: raise asyncio.CancelledError
        if self._running is None:
            self._running = asyncio.create_task(self._execute())
        result = await asyncio.shield(self._running)
        if not result['ok']:
            return result
        document = result['document']
        return {'ok': True, 'document': {**document, 'employees': [
            employee for employee in document['employees'] if employee['id'] in served]}}

    async def stop(self):
        self._stopped = True
        if self._running is not None:
            self._running.cancel()
            await asyncio.gather(self._running, return_exceptions=True)

    async def _execute(self):
        try:
            if not self.available:
                raise ShelfFailure('unavailable')
            try:
                code, output = await command.run(self.executable, ('--json',), home=self.home,
                                                 timeout=self.timeout, limit=MAX_OUTPUT)
            except command.OutputTooLarge:
                raise ShelfFailure('invalid_response') from None
            except TimeoutError:
                raise ShelfFailure('timeout') from None
            except OSError:
                raise ShelfFailure('failed') from None
            if code:
                raise ShelfFailure('failed')
            try:
                document = public_document(json.loads(output))
            except (ValueError, TypeError, RecursionError):
                raise ShelfFailure('invalid_response') from None
            log.info('shelf_read employees=%d guidebooks=%d', len(document['employees']), len(document['guidebooks']))
            return {'ok': True, 'document': document}
        except ShelfFailure as exc:
            log.warning('shelf_failed reason=%s', exc)
            return {'ok': False, 'reason': str(exc)}
        finally:
            self._running = None
