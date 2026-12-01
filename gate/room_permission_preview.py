"""Read-only interpretation of supported room permission phrases."""

from dataclasses import replace
import re
from unicodedata import normalize

from .room_delegation import ItemKind, KnownTargets, Permission, RoomPolicy, Scope, policy_effects

MAX_PROMPT_BYTES = 8192
KIND_LABELS = {ItemKind.GUIDEBOOK: "가이드북", ItemKind.TOOL: "도구"}
KINDS = {label: kind for kind, label in KIND_LABELS.items()}
ALLOW_ALL = re.compile(r"(?:모든 (가이드북|도구)(?:을|를) 수정할 수 있다|(가이드북|도구) 전체 수정 허용)")
REVOKE_ALL = re.compile(r"(?:(가이드북|도구) 수정 권한 모두 회수|(가이드북|도구)(?:은|는) 사용만 한다)")
ALLOW_ONE = re.compile(r"(.+?)\s+(가이드북|도구)만 수정할 수 있다")
ROOM_INTRO = re.compile(r"이 방(?:에서는|에서)\s+")
TITLE_QUOTES = {'"': '"', "“": "”", "‘": "’"}
QUOTED_TEXT = r'"[^"]*"|“[^”]*”|‘[^’]*’'
QUOTED_PARTS = re.compile(f"({QUOTED_TEXT})")
CLAUSES = re.compile(rf"((?:{QUOTED_TEXT}|[^.?!？])*)([.?!？]*)")
INSTRUCTION_PREFIX = "업무 지침:"
EXAMPLE = "‘가이드북 전체 수정 허용’처럼 수정 범위를 적어 주세요."


def _response(status, detail, candidate=None):
    return {"status": status, "detail": detail}, candidate


def preview(prompt: str, current: RoomPolicy, *, catalog=None):
    """Return a display result. Catalog maps kind to verified original IDs and titles."""
    return interpret(prompt, current, catalog=catalog)[0]


def _instruction(line):
    if line.startswith(INSTRUCTION_PREFIX):
        return line.removeprefix(INSTRUCTION_PREFIX).strip()
    return ""


def _prompt_clauses(prompt):
    clauses = []
    for raw_line in prompt.splitlines():
        line = raw_line.strip()
        normalized = normalize("NFC", line)
        if normalized.startswith(INSTRUCTION_PREFIX):
            clauses.append(normalized)
            continue
        # Syntax and display names are normalized, but quoted stable IDs are opaque.
        line = "".join(part if index % 2 else normalize("NFC", part)
                       for index, part in enumerate(QUOTED_PARTS.split(line)))
        for part, ending in CLAUSES.findall(line):
            clause = part.strip()
            if "?" in ending or "？" in ending:
                return [], clause + ending
            if clause:
                clauses.append(clause)
    return clauses, None


def _permission_phrase(clause, intro):
    return clause[intro.end():] if intro else clause


def named_original_kinds(prompt, *, saved_prompt=None):
    clauses, _ = _prompt_clauses(prompt)
    saved_clauses, _ = _prompt_clauses(saved_prompt or "")
    retained = set(saved_clauses)
    kinds = set()
    for clause in clauses:
        if clause in retained or _instruction(clause):
            continue
        phrase = _permission_phrase(clause, ROOM_INTRO.match(clause))
        if match := ALLOW_ONE.fullmatch(phrase):
            kinds.add(KINDS[match[2]])
    return frozenset(kinds)


def _quoted(value):
    return len(value) > 1 and TITLE_QUOTES.get(value[0]) == value[-1]


def interpret(prompt: str, current: RoomPolicy, *, catalog=None, saved_prompt=None):
    clauses, question = _prompt_clauses(prompt)
    if question is not None:
        return _response(
            "rewrite",
            f"‘{question}’\n이 범위를 허용할지 회수할지 정한 뒤, 같은 입력란에서 전체 초안을 다시 적어 주세요.",
        )
    if not clauses:
        return _response("rewrite", EXAMPLE)

    catalog = catalog or {}
    scopes = {
        permission.kind: permission.items
        for permission in current.permissions if permission.employee_id is None
    }
    changes = {}
    instruction_lines = []
    saved_clauses, _ = _prompt_clauses(saved_prompt or "")
    retained = set(saved_clauses)
    retains_permission = False
    for clause in clauses:
        if instruction := _instruction(clause):
            instruction_lines.append(instruction)
            continue

        intro = ROOM_INTRO.match(clause)
        permission = _permission_phrase(clause, intro)
        match = ALLOW_ALL.fullmatch(permission)
        if match:
            kind, scope = KINDS[match[1] or match[2]], Scope(all_ids=True)
        elif match := REVOKE_ALL.fullmatch(permission):
            kind, scope = KINDS[match[1] or match[2]], Scope()
        elif match := ALLOW_ONE.fullmatch(permission):
            if clause in retained:
                retains_permission = True
                continue
            title, kind = match[1], KINDS[match[2]]
            quoted = _quoted(title)
            name = normalize("NFC", title[1:-1] if quoted else title)
            explicit = title.removeprefix("원본 ID ") if title.startswith("원본 ID ") else ""
            original_id = explicit[1:-1] if _quoted(explicit) else None
            if kind not in catalog:
                return _response("unavailable", f"‘{name}’ 원본을 확인할 수 없어 미리보기를 준비 중이에요.")
            if original_id is None:
                titles = {item_id: normalize("NFC", title) for item_id, title in catalog[kind].items()}
                if intro and not quoted and clause[:intro.end()] + name in titles.values():
                    return _response("rewrite", f"‘{clause}’\n어느 원본을 뜻하나요? 원본 이름만 따옴표로 감싸 주세요.")
                hits = [item_id for item_id, title in titles.items() if title == name]
                if len(hits) != 1:
                    question = "이름이 같은 항목이 있어요." if hits else "수정할 원본을 찾지 못했어요."
                    return _response("rewrite", f"‘{clause}’\n{question} 원본 이름을 확인하거나 원본 ID를 적어 주세요.")
                original_id = hits[0]
            elif original_id not in catalog[kind]:
                return _response("rewrite", "공방에서 확인된 원본 ID를 적어 주세요.")
            scope = Scope(frozenset({original_id}))
        else:
            question = (
                "연결·회수와 원본 수정 중 어떤 작업인가요? 원본 수정이라면 대상과 범위를 적어 주세요."
                if "관리" in clause and any(label in clause for label in KINDS) else EXAMPLE
            )
            return _response("rewrite", f"‘{clause}’\n{question}")

        if kind in changes and changes[kind] != scope:
            return _response("rewrite", f"‘{clause}’\n{KIND_LABELS[kind]} 수정 범위가 서로 달라요. 하나의 범위로 다시 적어 주세요.")
        changes[kind] = scope

    # A draft that omits prior permission language cannot silently revoke it.
    if not changes and not retains_permission and any(scope != Scope() for scope in scopes.values()):
        return _response("rewrite", "기존 수정 권한을 유지할까요? 유지할 범위나 회수를 같은 입력란에 적어 주세요.")

    proposed = scopes | changes
    current = replace(current, permissions=tuple(p for p in current.permissions if p.employee_id is None), delegations=())
    requested_instructions = "\n".join(instruction_lines)
    saved_instructions = "\n".join(filter(None, map(_instruction, saved_clauses)))
    instructions = current.instructions
    # The saved prompt is an editing baseline. Ordinary room edits may have superseded its wording.
    if requested_instructions and requested_instructions not in (saved_instructions, normalize("NFC", instructions)):
        instructions = requested_instructions
    after = replace(
        current,
        instructions=instructions,
        permissions=tuple(Permission(kind, scope, None) for kind, scope in proposed.items()),
    )
    known = KnownTargets(
        rooms=frozenset(), employees=frozenset(),
        tools=frozenset(catalog.get(ItemKind.TOOL, ())) | scopes.get(ItemKind.TOOL, Scope()).ids,
        guidebooks=frozenset(catalog.get(ItemKind.GUIDEBOOK, ())) | scopes.get(ItemKind.GUIDEBOOK, Scope()).ids,
    )
    try:
        effects = policy_effects(current, after, known)
    except ValueError:
        return _response("unavailable", "현재 권한과 원본을 확인할 수 없어 미리보기를 준비 중이에요.")

    changed_kinds = {effect.kind for effect in effects}
    lines = []
    for kind, label in KIND_LABELS.items():
        scope = proposed.get(kind, Scope())
        if scope.all_ids:
            target = "전체 수정 허용"
        elif scope.ids:
            titles = catalog.get(kind, {})
            target = ", ".join(titles.get(item_id, item_id) for item_id in sorted(scope.ids)) + "만 수정 허용"
        else:
            target = "수정 불가"
        change = "변경" if kind in changed_kinds else "유지"
        lines.append(f"{label} · {target} ({change})")
        previous = scopes.get(kind, Scope())
        if previous.ids and previous != scope:
            lines.append(f"{label} 이전 원본 ID · {', '.join(sorted(previous.ids))}")
        if scope.ids:
            lines.append(f"{label} 원본 ID · {', '.join(sorted(scope.ids))}")
    if instructions != current.instructions:
        lines.extend(("업무 지침 · 변경", "현재", current.instructions or "없음", "변경 후", instructions))
    elif requested_instructions:
        lines.extend(("업무 지침 · 유지", instructions or "없음"))
    return _response("preview", "\n".join(lines), after)
