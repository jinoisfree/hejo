from unicodedata import normalize

import pytest
from aiohttp import ClientSession

from gate import room_permission_preview
from gate.room_delegation import ItemKind, Permission, RoomPolicy, Scope
from gate.room_permission_preview import preview


def test_named_original_requires_unique_authoritative_item():
    prompt = "월말 정산 가이드북만 수정할 수 있다. 도구는 사용만 한다"
    assert preview(prompt, RoomPolicy(""))["status"] == "unavailable"
    catalog = {ItemKind.GUIDEBOOK: {"sample-guide": "월말 정산", "another-guide": "다른 책"}}
    result = preview(prompt, RoomPolicy(""), catalog=catalog)
    assert result == {"status": "preview", "detail": "가이드북 · 월말 정산만 수정 허용 (변경)\n"
                                                   "가이드북 원본 ID · sample-guide\n도구 · 수정 불가 (유지)"}
    catalog[ItemKind.GUIDEBOOK]["another-guide"] = "월말 정산"
    assert preview(prompt, RoomPolicy(""), catalog=catalog)["status"] == "rewrite"


def test_explicit_original_id_is_exact_even_when_display_names_and_normalized_ids_match():
    displayed = "작업 절차"
    composed = "가.원본"
    decomposed = normalize("NFD", composed)
    catalog = {ItemKind.GUIDEBOOK: {composed: displayed, decomposed: displayed}}
    prompt = f"원본 ID ‘{decomposed}’ 가이드북만 수정할 수 있다."
    result, candidate = room_permission_preview.interpret(prompt, RoomPolicy(""), catalog=catalog)
    assert result["status"] == "preview"
    assert candidate.permissions == (Permission(ItemKind.GUIDEBOOK, Scope(frozenset({decomposed})), None),)
    assert preview(prompt, RoomPolicy(""), catalog={ItemKind.GUIDEBOOK: {composed: displayed}})["status"] == "rewrite"


def test_room_introduction_is_not_part_of_the_named_original():
    prompt = "이 방에서는 월말 정산 가이드북만 수정할 수 있다. 도구는 사용만 한다."
    catalog = {ItemKind.GUIDEBOOK: {"sample-guide": "월말 정산"}}
    result = preview(prompt, RoomPolicy(""), catalog=catalog)
    assert result == {"status": "preview", "detail": "가이드북 · 월말 정산만 수정 허용 (변경)\n"
                                                   "가이드북 원본 ID · sample-guide\n도구 · 수정 불가 (유지)"}
    assert preview(prompt, RoomPolicy("")) == {
        "status": "unavailable", "detail": "‘월말 정산’ 원본을 확인할 수 없어 미리보기를 준비 중이에요.",
    }
    catalog[ItemKind.GUIDEBOOK]["same-title"] = "월말 정산"
    assert "이름이 같은 항목" in preview(prompt, RoomPolicy(""), catalog=catalog)["detail"]
    catalog[ItemKind.GUIDEBOOK]["same-title"] = "이 방에서는 월말 정산"
    result = preview(prompt, RoomPolicy(""), catalog=catalog)
    assert result["status"] == "rewrite" and "따옴표" in result["detail"]
    assert "가이드북 · 월말 정산만 수정 허용" in preview(
        prompt.replace("월말 정산", "“월말 정산”"), RoomPolicy(""), catalog=catalog,
    )["detail"]
    assert "가이드북 · 이 방에서는 월말 정산만 수정 허용" in preview(
        "“이 방에서는 월말 정산” 가이드북만 수정할 수 있다.", RoomPolicy(""), catalog=catalog,
    )["detail"]
    catalog[ItemKind.GUIDEBOOK]["other-title"] = "월말. 정산"
    assert "가이드북 · 월말. 정산만 수정 허용" in preview(
        "이 방에서 “월말. 정산” 가이드북만 수정할 수 있다.", RoomPolicy(""), catalog=catalog,
    )["detail"]


def test_preview_keeps_unmentioned_kind_and_never_partially_accepts():
    current = RoomPolicy("기존 지침", (Permission(ItemKind.TOOL, Scope(all_ids=True), None),))
    assert preview("가이드북 전체 수정 허용", current)["detail"].endswith("도구 · 전체 수정 허용 (유지)")
    assert preview("업무 지침: 이번 달 업무를 요약한다.", current)["status"] == "rewrite"
    for prompt in (
        "가이드북 전체 수정 허용. 도구를 관리한다",
        "가이드북 전체 수정 허용. 가이드북 수정 권한 모두 회수",
        "가이드북 전체 수정 허용. 도구를 외부로 게시한다",
    ):
        result = preview(prompt, current)
        assert result["status"] == "rewrite"
        assert "전체 수정 허용 (변경)" not in result["detail"]


@pytest.mark.parametrize(("prompt", "question"), [
    ("도구 전체 수정 허용?", "도구 전체 수정 허용?"),
    ("도구 수정 권한 모두 회수？", "도구 수정 권한 모두 회수？"),
    ("가이드북 전체 수정 허용. 도구 전체 수정 허용?", "도구 전체 수정 허용?"),
    ("월말 정산 가이드북만 수정할 수 있다. 도구 전체 수정 허용?", "도구 전체 수정 허용?"),
    ("“무엇을 할까?” 가이드북만 수정할 수 있다?!", "“무엇을 할까?” 가이드북만 수정할 수 있다?!"),
])
def test_permission_questions_request_rewrite_of_the_entire_draft(prompt, question):
    result = preview(prompt, RoomPolicy(""))
    assert result["status"] == "rewrite"
    assert question in result["detail"] and "전체 초안" in result["detail"]
    assert "(변경)" not in result["detail"]


def test_question_marks_in_quoted_titles_and_instructions_are_preserved(monkeypatch):
    original = room_permission_preview.policy_effects
    seen = []

    def effects(before, after, known):
        seen.append(after.instructions)
        return original(before, after, known)

    monkeypatch.setattr(room_permission_preview, "policy_effects", effects)
    instructions = "오늘 무엇을 확인할까요? 빠진 자료가 있나요？"
    current = RoomPolicy("기존 지침", (Permission(ItemKind.TOOL, Scope(all_ids=True), None),))
    result = preview(
        f"업무 지침: {instructions}\n“무엇을 할까?” 가이드북만 수정할 수 있다. 도구 수정 권한 모두 회수.",
        current, catalog={ItemKind.GUIDEBOOK: {"sample-guide": "무엇을 할까?"}},
    )
    assert result == {
        "status": "preview",
        "detail": "가이드북 · 무엇을 할까?만 수정 허용 (변경)\n가이드북 원본 ID · sample-guide\n도구 · 수정 불가 (변경)\n"
                  f"업무 지침 · 변경\n현재\n기존 지침\n변경 후\n{instructions}",
    }
    assert seen == [instructions]


@pytest.mark.asyncio
async def test_authenticated_room_preview_leaves_journal_unchanged(gate, client):
    ws, welcome = await client.pair(features=["rooms"])
    await ws.send_json({
        "v": 1, "type": "room_save", "title": "시험 방", "description": "기존 지침",
        "members": ["alpha", "beta"], "lead": "alpha",
    })
    room = (await client.read(ws))["room"]
    head = gate.journal.head
    route = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room['id']}/permission-preview"
    async with ClientSession(trust_env=False) as session:
        async with session.post(route, json={"prompt": "가이드북 전체 수정 허용"}) as response:
            assert response.status == 401
        session.headers["Authorization"] = "Bearer " + welcome["token"]
        for prompt, expected in (
            ("도구 전체 수정 허용?", "rewrite"),
            ("가이드북 전체 수정 허용. 도구 전체 수정 허용?", "rewrite"),
            ("가이드북 전체 수정 허용. 도구는 사용만 한다.", "preview"),
            ("가이드북 전체 수정 허용", "preview"),
            ("도구를 관리한다", "rewrite"),
            ("월말 정산 가이드북만 수정할 수 있다", "unavailable"),
            ("이 방에서는 월말 정산 가이드북만 수정할 수 있다. 도구는 사용만 한다.", "unavailable"),
        ):
            async with session.post(route, json={"prompt": prompt}) as response:
                assert response.status == 200 and response.headers["Cache-Control"] == "no-store"
                result = await response.json()
                assert result["status"] == expected and set(result) == {"status", "detail"}
                if "?" in prompt:
                    assert "전체 초안" in result["detail"] and "(변경)" not in result["detail"]
                if expected == "preview" and prompt.startswith("가이드북 전체 수정 허용."):
                    assert result["detail"] == "가이드북 · 전체 수정 허용 (변경)\n도구 · 수정 불가 (유지)"
            assert gate.journal.head == head and gate.journal.rooms[room["id"]] == room
        async with session.post(route, json={"prompt": "가" * 3000}) as response:
            assert response.status == 413
        async with session.post(route, json={"prompt": "가이드북 전체 수정 허용", "policy": {}}) as response:
            assert response.status == 400
    assert gate.journal.head == head
    assert gate.journal.rooms[room["id"]] == room
