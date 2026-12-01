"""Pure delegation decisions for room previews and writes.

Callers supply authenticated context, authoritative IDs, and current policy
snapshots. This module does not interpret prompts or store or apply changes.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from enum import Enum


class ItemKind(str, Enum):
    TOOL = "tool"
    GUIDEBOOK = "guidebook"


class Action(str, Enum):
    EDIT_INSTRUCTIONS = "edit_instructions"
    GRANT = "grant"
    REVOKE = "revoke"
    CHANGE_DELEGATION = "change_delegation"


class Mode(str, Enum):
    DIRECT = "direct"
    PROPOSAL = "proposal"


class Outcome(str, Enum):
    DIRECT = "direct"
    PROPOSAL = "proposal"
    DENIED = "denied"


@dataclass(frozen=True)
class Scope:
    ids: frozenset[str] = frozenset()
    all_ids: bool = False

    def is_known(self, known: frozenset[str]) -> bool:
        return (
            type(self.all_ids) is bool
            and isinstance(self.ids, frozenset)
            and (not self.all_ids or not self.ids)
            and self.ids <= known
        )

    def contains(self, identifier: str) -> bool:
        return self.all_ids or identifier in self.ids


@dataclass(frozen=True)
class Rule:
    origin_room_id: str
    rooms: Scope
    action: Action
    mode: Mode
    employees: Scope | None
    kind: ItemKind | None
    items: Scope | None


@dataclass(frozen=True)
class Permission:
    kind: ItemKind
    items: Scope
    # None denotes the room's original-edit policy. An ID denotes item access.
    employee_id: str | None


@dataclass(frozen=True)
class RoomPolicy:
    instructions: str
    permissions: tuple[Permission, ...] = ()
    delegations: tuple[Rule, ...] = ()


@dataclass(frozen=True)
class KnownTargets:
    rooms: frozenset[str]
    employees: frozenset[str]
    tools: frozenset[str]
    guidebooks: frozenset[str]

    def items(self, kind: ItemKind) -> frozenset[str]:
        return self.tools if kind is ItemKind.TOOL else self.guidebooks


@dataclass(frozen=True)
class Effect:
    action: Action
    employee_id: str | None = None
    kind: ItemKind | None = None
    item_id: str | None = None
    # A kind with no item_id denotes an entire kind, less these exclusions.
    excluded_ids: frozenset[str] = frozenset()
    instructions: tuple[str, str] | None = None


@dataclass(frozen=True)
class Decision:
    outcome: Outcome
    effects: tuple[Effect, ...] = ()


def _known_id(identifier: str | None, known: frozenset[str]) -> bool:
    return isinstance(identifier, str) and bool(identifier) and identifier in known


def _valid_rule(rule: Rule, known: KnownTargets) -> bool:
    if (
        not isinstance(rule, Rule)
        or not _known_id(rule.origin_room_id, known.rooms)
        or not isinstance(rule.rooms, Scope)
        or not rule.rooms.is_known(known.rooms)
        or not isinstance(rule.mode, Mode)
    ):
        return False
    if rule.action is Action.EDIT_INSTRUCTIONS:
        return rule.employees is None and rule.kind is None and rule.items is None
    return (
        isinstance(rule.action, Action)
        and rule.action in (Action.GRANT, Action.REVOKE)
        and isinstance(rule.kind, ItemKind)
        and isinstance(rule.items, Scope)
        and rule.items.is_known(known.items(rule.kind))
        and (
            rule.employees is None
            or (isinstance(rule.employees, Scope) and rule.employees.is_known(known.employees))
        )
    )


def _permissions(policy: RoomPolicy, known: KnownTargets) -> dict[tuple[str | None, ItemKind], Scope]:
    result: dict[tuple[str | None, ItemKind], Scope] = {}
    for permission in policy.permissions:
        if (
            not isinstance(permission, Permission)
            or not isinstance(permission.kind, ItemKind)
            or not isinstance(permission.items, Scope)
            or not permission.items.is_known(known.items(permission.kind))
            or (permission.employee_id is not None and not _known_id(permission.employee_id, known.employees))
        ):
            raise ValueError("invalid room permission")
        key = (permission.employee_id, permission.kind)
        if key in result and result[key] != permission.items:
            raise ValueError("conflicting room permissions")
        result[key] = permission.items
    return result


def _subtract(
    action: Action, employee_id: str | None, kind: ItemKind, left: Scope, right: Scope
) -> Iterator[Effect]:
    if right.all_ids:
        return
    if left.all_ids:
        yield Effect(action, employee_id, kind, excluded_ids=right.ids)
    else:
        for item_id in sorted(left.ids - right.ids):
            yield Effect(action, employee_id, kind, item_id)


def policy_effects(before: RoomPolicy, after: RoomPolicy, known: KnownTargets) -> tuple[Effect, ...]:
    """Compute normalized policy differences without making a delegation decision."""
    if not isinstance(before.instructions, str) or not isinstance(after.instructions, str):
        raise ValueError("invalid room instructions")
    if not all(_valid_rule(rule, known) for rule in (*before.delegations, *after.delegations)):
        raise ValueError("invalid room delegation")
    previous = _permissions(before, known)
    proposed = _permissions(after, known)
    changes = []
    if before.instructions != after.instructions:
        changes.append(Effect(Action.EDIT_INSTRUCTIONS, instructions=(before.instructions, after.instructions)))
    if frozenset(before.delegations) != frozenset(after.delegations):
        changes.append(Effect(Action.CHANGE_DELEGATION))
    empty = Scope()
    keys = sorted(previous.keys() | proposed.keys(), key=lambda key: (key[0] or "", key[1].value))
    for employee_id, kind in keys:
        old = previous.get((employee_id, kind), empty)
        new = proposed.get((employee_id, kind), empty)
        changes.extend(_subtract(Action.REVOKE, employee_id, kind, old, new))
        changes.extend(_subtract(Action.GRANT, employee_id, kind, new, old))
    return tuple(changes)


def _matches(rule: Rule, origin_room_id: str, target_room_id: str, effect: Effect) -> bool:
    if (
        rule.origin_room_id != origin_room_id
        or not rule.rooms.contains(target_room_id)
        or rule.action is not effect.action
        or rule.kind is not effect.kind
    ):
        return False
    if effect.employee_id is None:
        if rule.employees is not None:
            return False
    elif rule.employees is None or not rule.employees.contains(effect.employee_id):
        return False
    if effect.kind is None:
        return True
    if rule.items is None:
        return False
    if effect.item_id is None:
        return rule.items.all_ids
    return rule.items.contains(effect.item_id)


def decide(
    *,
    origin_room_id: str | None,
    is_current_member: bool,
    rules: tuple[Rule, ...],
    target_room_id: str,
    before: RoomPolicy,
    after: RoomPolicy,
    known: KnownTargets,
) -> Decision:
    """Evaluate the complete change using one matching rule per effect.

    An empty effect list never authorizes a write. When applying the decision,
    callers must re-evaluate with fresh snapshots under their write lock.
    """
    denied = Decision(Outcome.DENIED)
    if (
        is_current_member is not True
        or not _known_id(origin_room_id, known.rooms)
        or not _known_id(target_room_id, known.rooms)
        or not isinstance(rules, tuple)
        or not isinstance(before, RoomPolicy)
        or not isinstance(after, RoomPolicy)
        or not all(_valid_rule(rule, known) for rule in rules)
    ):
        return denied
    try:
        changes = policy_effects(before, after, known)
    except (TypeError, ValueError):
        return denied
    if not changes:
        return denied

    outcome = Outcome.DIRECT
    for effect in changes:
        modes = {rule.mode for rule in rules if _matches(rule, origin_room_id, target_room_id, effect)}
        if not modes:
            return Decision(Outcome.DENIED, changes)
        if Mode.DIRECT not in modes:
            outcome = Outcome.PROPOSAL
    return Decision(outcome, changes)
