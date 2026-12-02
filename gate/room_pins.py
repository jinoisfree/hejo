"""Room shelf pins: references (kind, id) to shelf items, stored privately on a room's journal record.

A pin is only a reference. It carries no name, path or permission, and no employee or thread: who may see the item
is decided again, from the owner's view of the shelf, every time a pin is shown or used. A room record without the
field keeps the pins the room had; the field only ever appears on records that change the pins.
"""

ROOM_SHELF_PINS_META = "room_shelf_pins"
KINDS = ("tool", "guidebook")
MAX_PINS = 100
MAX_ID_LENGTH = 200


def valid_key(kind, identifier):
    return (kind in KINDS and isinstance(identifier, str) and 0 < len(identifier) <= MAX_ID_LENGTH
            and identifier == identifier.strip() and "\x00" not in identifier)


def decode_pins(value):
    """The stored list as a tuple of (kind, id), or ValueError."""
    if not isinstance(value, list) or len(value) > MAX_PINS:
        raise ValueError("invalid room shelf pins")
    pins = []
    for row in value:
        if not isinstance(row, dict) or set(row) != {"kind", "id"} or not valid_key(row["kind"], row["id"]):
            raise ValueError("invalid room shelf pin")
        key = (row["kind"], row["id"])
        if key in pins:
            raise ValueError("duplicate room shelf pin")
        pins.append(key)
    return tuple(pins)


def encode_pins(pins):
    return [{"kind": kind, "id": identifier} for kind, identifier in pins]
