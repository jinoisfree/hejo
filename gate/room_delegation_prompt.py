"""Explicit owner instructions for registering and revoking room delegations."""

from dataclasses import replace
import re
from unicodedata import normalize

from .room_delegation import Action, ItemKind, Mode, Rule, Scope

EXAMPLE = "‘위임 등록: “작업 방” / 업무 지침 편집 / 직접 적용’처럼 대상 방, 효과, 적용 방식을 적어 주세요."
PERMISSION = re.compile(r"(가이드북|도구) (전체|ID [^\s/]+) 수정 권한 (부여|회수)")
MODES = {"직접 적용": Mode.DIRECT, "제안 전용": Mode.PROPOSAL}
KIND_NAMES = {ItemKind.GUIDEBOOK: "가이드북", ItemKind.TOOL: "도구"}


def split_prompt(prompt):
    ordinary, delegation = [], []
    for line in prompt.splitlines():
        if line.strip().startswith("위임"):
            delegation.append(line.strip())
        else:
            ordinary.append(line)
    return "\n".join(ordinary) if delegation else prompt, delegation


def _target(origin, text, rooms, *, active):
    if text == "다른 방 전체":
        return Scope(all_ids=True)
    candidates = {row["id"]: row for row in rooms.values() if not active or not row.get("archived")}
    if text.startswith("ID "):
        matches = [text[3:]] if text[3:] in candidates else []
    elif len(text) > 2 and (text[0], text[-1]) in {('"', '"'), ('“', '”'), ('‘', '’')}:
        matches = [room_id for room_id, room in candidates.items()
                   if normalize("NFC", room["title"]) == normalize("NFC", text[1:-1])]
    else:
        raise ValueError("어느 방인가요? 방 이름을 따옴표로 감싸거나 ID로 적어 주세요.")
    if len(matches) != 1:
        raise ValueError("대상 방을 하나로 확인할 수 없어요. 대상 방 ID를 적어 주세요.")
    if matches[0] == origin:
        raise ValueError("위임할 다른 방을 적어 주세요.")
    return Scope(frozenset(matches))


def draft_delegations(origin, lines, rooms, current):
    """Return the complete candidate and stable original IDs that still need checking."""
    if lines == ["위임 모두 회수"]:
        return (), ()
    candidate = list(current)
    seen = set()
    original_checks = []
    for line in lines:
        verb, _, specification = line.partition(":")
        parts = specification.rsplit(" / ", 2)
        if verb not in {"위임 등록", "위임 회수"} or len(parts) != 3 or parts[2] not in MODES:
            raise ValueError(EXAMPLE)
        register = verb == "위임 등록"
        target, effect, mode = parts
        rooms_scope = _target(origin, target.strip(), rooms, active=register)
        if effect == "업무 지침 편집":
            rule = Rule(origin, rooms_scope, Action.EDIT_INSTRUCTIONS, MODES[mode], None, None, None)
        elif match := PERMISSION.fullmatch(effect):
            kind = ItemKind.GUIDEBOOK if match[1] == "가이드북" else ItemKind.TOOL
            items = Scope(all_ids=True) if match[2] == "전체" else Scope(frozenset({match[2][3:]}))
            action = Action.GRANT if match[3] == "부여" else Action.REVOKE
            rule = Rule(origin, rooms_scope, action, MODES[mode], None, kind, items)
            if register and items.ids:
                if rooms_scope.all_ids:
                    raise ValueError("개별 원본 ID를 확인할 대상 방 하나를 적어 주세요.")
                original_checks.append((next(iter(rooms_scope.ids)), kind, next(iter(items.ids))))
        else:
            raise ValueError("업무 지침 편집 또는 종류·원본 범위·부여/회수를 명확히 적어 주세요.")
        key = replace(rule, mode=Mode.DIRECT)
        if key in seen:
            raise ValueError("같은 대상과 효과의 위임을 한 번만 적어 주세요.")
        seen.add(key)
        if register:
            candidate = [old for old in candidate if replace(old, mode=Mode.DIRECT) != key]
            candidate.append(rule)
        else:
            if rule not in candidate:
                raise ValueError("일치하는 위임이 없어요. 저장된 대상·효과·적용 방식을 확인해 주세요.")
            candidate = [old for old in candidate if old != rule]
    return tuple(candidate), tuple(original_checks)


def delegation_detail(rules, rooms):
    def room_title(room_id):
        return f"{rooms[room_id]['title']} ({room_id})" if room_id in rooms else room_id

    modes = {mode: title for title, mode in MODES.items()}
    lines = []
    for rule in rules:
        target = "다른 방 전체" if rule.rooms.all_ids else ", ".join(map(room_title, sorted(rule.rooms.ids)))
        if rule.kind is None:
            effect = "업무 지침 편집"
        else:
            items = "전체" if rule.items.all_ids else ", ".join(sorted(rule.items.ids))
            action = "부여" if rule.action is Action.GRANT else "회수"
            staff = ""
            if rule.employees is not None:
                staff = "직원 전체 / " if rule.employees.all_ids else ", ".join(sorted(rule.employees.ids)) + " / "
            effect = f"{staff}{KIND_NAMES[rule.kind]} {items} 수정 권한 {action}"
        lines.append(f"{target} / {effect} / {modes[rule.mode]}")
    return "\n".join(lines) if lines else "없음"
