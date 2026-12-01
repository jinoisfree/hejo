"""Apply an owner's existing room delegation from a verified delivery."""

import hmac

from aiohttp import web

from .room_delegation import ItemKind, KnownTargets, Outcome, decide
from .room_permission_preview import MAX_PROMPT_BYTES
from .room_policy import StoredRoomPolicy


def _origin_rules(server, request, room_id):
    adapter = server.adapter
    journal = adapter.journal
    origin = server.active_room(request.room_id)
    if (server.agent_deletion.history_locked or origin is None or origin["id"] == room_id
            or request.employee_id not in origin["members"]
            or not any(employee["id"] == request.employee_id for employee in adapter.employees())):
        return ()
    message = journal.message(request.id)
    if (message is None or message["role"] != "owner" or message.get("room") != request.room_id
            or message["thread"] != request.thread_id
            or request.employee_id not in message.get("_meta", {}).get("recipients", ())):
        return ()
    rules = journal.room_delegations.get(request.room_id, ())
    return rules if any(rule.rooms.contains(room_id) for rule in rules) else ()


def _effect(effect):
    output = {"action": effect.action.value}
    if effect.instructions is not None:
        before, after = effect.instructions
        output.update(before=before, after=after)
    if effect.kind is not None:
        output.update(kind=effect.kind.value, item=effect.item_id, except_items=sorted(effect.excluded_ids))
    return output


async def change_room_policy(server, request, room_id, prompt, approval):
    denied = {"outcome": "denied", "effects": []}
    conflict = {"outcome": "conflict", "effects": []}
    if not isinstance(room_id, str) or not isinstance(prompt, str):
        return denied
    try:
        if len(prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
            return denied
    except UnicodeError:
        return denied
    if approval is not None and (not isinstance(approval, str) or len(approval) != 64 or not approval.isascii()):
        return denied

    adapter = server.adapter
    journal = adapter.journal
    if not _origin_rules(server, request, room_id) or server.active_room(room_id) is None:
        return denied
    origin_revision, target_revision = (journal.room_revisions[key] for key in (request.room_id, room_id))
    catalog = await server.lookup_workshop_originals(room_id, server.room_permission_original_kinds(room_id, prompt))

    async with adapter.files.lock, adapter._publish_lock:
        rules = _origin_rules(server, request, room_id)
        if not rules:
            return denied
        target = server.active_room(room_id)
        if (target is None or journal.room_revisions[room_id] != target_revision
                or journal.room_revisions[request.room_id] != origin_revision):
            return conflict
        before = server.current_room_policy(target)
        preview, after = server.interpret_room_permission(prompt, target, catalog)
        if after is None:
            return {"outcome": preview["status"], "effects": [], "detail": preview["detail"]}

        # Stored rules and permissions contribute known stable IDs. New named grants
        # were resolved separately from the live workshop catalog by the interpreter.
        def known_items(kind):
            return (frozenset(catalog.get(kind, ()))
                    | frozenset(item for rule in rules if rule.kind is kind for item in rule.items.ids)
                    | frozenset(item for permission in before.permissions if permission.kind is kind
                                for item in permission.items.ids))

        known = KnownTargets(frozenset(journal.rooms), frozenset(e["id"] for e in adapter.employees()),
                             known_items(ItemKind.TOOL), known_items(ItemKind.GUIDEBOOK))
        decision = decide(origin_room_id=request.room_id, is_current_member=True, rules=rules,
                          target_room_id=room_id, before=before, after=after, known=known)
        if decision.outcome is Outcome.DENIED:
            return denied
        result = {"outcome": decision.outcome.value, "target": {"id": room_id, "title": target["title"],
                                                              "revision": target_revision},
                  "effects": [_effect(effect) for effect in decision.effects]}
        if decision.outcome is Outcome.PROPOSAL:
            return result

        candidate = StoredRoomPolicy(prompt, after)
        binding = ("delegated", request.room_id, request.thread_id, request.id, request.employee_id, origin_revision)
        expected = server.room_policy_approval(room_id, binding, target_revision, candidate)
        if approval is None:
            return {**result, "approval": expected}
        if not hmac.compare_digest(approval, expected):
            return conflict

        audit = dict(device="", profile=request.employee_id, connection="room_delegation", action="save",
                     job=room_id, expected=target_revision)
        try:
            state = await server.commit_room_policy(target, candidate, audit)
        except (ValueError, web.HTTPServiceUnavailable):
            return {"outcome": "unavailable", "effects": []}
        return {**result, "state": state}
