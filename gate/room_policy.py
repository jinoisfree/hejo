"""Room-edit policy payload stored privately on existing room journal records."""

from dataclasses import dataclass

from .room_delegation import Action, ItemKind, Mode, Permission, RoomPolicy, Rule, Scope

ROOM_POLICY_META = "room_permission"
ROOM_DELEGATIONS_META = "room_delegations"


def encode_delegations(rules):
    def scope(value):
        if value is None:
            return None
        return "all" if value.all_ids else sorted(value.ids)

    return [{"rooms": scope(rule.rooms), "action": rule.action.value, "mode": rule.mode.value,
             "employees": scope(rule.employees), "kind": rule.kind.value if rule.kind else None,
             "items": scope(rule.items)} for rule in rules]


def _decode_scope(value):
    if value == "all":
        return Scope(all_ids=True)
    if (isinstance(value, list) and all(isinstance(item, str) and item for item in value)
            and len(set(value)) == len(value)):
        return Scope(frozenset(value))
    raise ValueError("invalid room policy scope")


def decode_delegations(origin_room_id, payload):
    """Read owner-approved rules from a room record, binding their origin to that record."""
    if not isinstance(payload, list):
        raise ValueError("invalid room delegations")
    rules = []
    for entry in payload:
        if not isinstance(entry, dict) or entry.keys() != {"rooms", "action", "mode", "employees", "kind", "items"}:
            raise ValueError("invalid delegation rule")
        action = Action(entry["action"])
        mode = Mode(entry["mode"])
        if action is Action.EDIT_INSTRUCTIONS:
            if any(entry[key] is not None for key in ("employees", "kind", "items")):
                raise ValueError("invalid instruction rule")
        elif action not in (Action.GRANT, Action.REVOKE) or entry["kind"] is None or entry["items"] is None:
            raise ValueError("invalid permission rule")
        rules.append(Rule(origin_room_id, _decode_scope(entry["rooms"]), action, mode,
                          None if entry["employees"] is None else _decode_scope(entry["employees"]),
                          None if entry["kind"] is None else ItemKind(entry["kind"]),
                          None if entry["items"] is None else _decode_scope(entry["items"])))
    return tuple(rules)


@dataclass(frozen=True)
class StoredRoomPolicy:
    prompt: str
    policy: RoomPolicy

    def encode(self):
        return {
            "v": 1,
            "prompt": self.prompt,
            "instructions": self.policy.instructions,
            "scopes": {
                permission.kind.value: "all" if permission.items.all_ids else sorted(permission.items.ids)
                for permission in self.policy.permissions
            },
        }

    @classmethod
    def decode(cls, payload):
        if (
            not isinstance(payload, dict) or payload.keys() != {"v", "prompt", "instructions", "scopes"}
            or type(payload["v"]) is not int or payload["v"] != 1
            or not isinstance(payload["prompt"], str) or not isinstance(payload["instructions"], str)
            or not isinstance(payload["scopes"], dict)
        ):
            raise ValueError("invalid room policy")
        permissions = tuple(Permission(ItemKind(kind), _decode_scope(value), None)
                            for kind, value in sorted(payload["scopes"].items()))
        return cls(payload["prompt"], RoomPolicy(payload["instructions"], permissions))
