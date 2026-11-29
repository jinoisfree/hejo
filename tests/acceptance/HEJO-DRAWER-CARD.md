# HEJO-DRAWER-CARD 수락 시험

1판 · 2026-11-29 · 명세 [spec.md](../../docs/changes/HEJO-DRAWER-CARD-20261129/spec.md)

상태: 명세 완료 · 코드 미작성 · 미실행 · 사전 검토 없음.
모두 앱 시험(`app/Tests`, swiftc 묶음, 기존 `app/scripts/test.sh` 입구)이다. 가짜 명부(`alpha`, `beta`), 임시 `LocalStore`, 가짜 질문 행만 쓴다. 실제 `ConversationView`+`TodoDrawerView` 조립과 `cacheDisplay` 비트맵을 쓴다.
기대값 출처: spec 2절, 기존 상수(카드 52, 간격 7, 여백 6, 칸 너비 290), 사장 결정 D-01.

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-DW-01 | DW-01.AC-01 | 칸 높이 700pt, 질문 카드 2개(질문 2줄, 1줄)와 마감 카드 1개 | 각 묶음 frame 높이 = 그 묶음 `fittingSize.height` ±1, 마감 카드 52. 첫 항목 위쪽 끝이 칸 목록 위에서 6pt, 항목 사이 7pt. 마지막 항목 아래가 빈 칸 |
| AT-DW-02 | DW-01.AC-01 | AT-DW-01 상태에서 비트맵 | 첫 묶음 테두리 아래쪽 선의 y가 (위쪽 선 y + 자연 높이) ±1. 그 아래 빈 칸에 테두리 픽셀이 없다 |
| AT-DW-03 | DW-01.AC-02 | 질문 카드 8개(내용 > 700pt) | 항목 높이 AT-DW-01과 같음. 맨 위·맨 아래로 스크롤하면 첫 항목·마지막 항목이 보인다 |
| AT-DW-04 | DW-01.AC-03 | (가) 카드 1개 (나) 필터 전체 → 답 요청 → 전체 (다) "답한 질문 n개" 펼치기·접기 (라) 칸 높이 700 → 400 → 900 | 각 단계 뒤 AT-DW-01의 높이·위치 조건 성립 |
| AT-DW-05 | DW-02.AC-04 | 질문 카드 2개, 첫 카드 클릭 | 첫 묶음 테두리 = `controlAccentColor` 2pt, 둘째 = `separatorColor` 1pt. 비트맵에서 첫 묶음 테두리 표본이 강조색(채널 차 ≤ 8/255, 바탕 합성 고려 시 같은 조건의 기준 사각형과 비교), 묶음 안쪽 배경 표본은 선택 전과 같음(≤ 2/255) |
| AT-DW-06 | DW-02.AC-04·05 | ↓, ↓, ↑ 키 이동(첫 응답자 = 칸) | 매 단계 강조 테두리 묶음이 정확히 하나이고 `drawerSelectedID`의 카드다. 이전 묶음은 평소 테두리 |
| AT-DW-07 | DW-02.AC-05 | 선택을 없앰(칸 닫고 다시 열기로 `drawerSelectedID` = nil) | 모든 묶음 평소 테두리 |
| AT-DW-08 | DW-02.AC-06 | 마감 카드 선택·hover, 선택 안 된 질문 카드 | 마감 카드 픽셀이 기준본(`f85f205`)과 같음(≤ 2/255). 질문 카드 머리 줄(주의 줄·사진·제목·시간·상태 글) 픽셀이 기준본과 같음 |
| AT-DW-09 | DW-02.AC-07 | 첫 질문 카드 선택 후 다크 → 라이트 → 다크 | 매번 테두리 CGColor가 그 모드의 `controlAccentColor`와 같다 |
| AT-DW-10 | DW-02.AC-08 | 첫 질문 카드 선택, 이어서 마감 카드 선택 | 선택된 `TodoDrawerCardView`만 `isAccessibilitySelected()` 참 |
| AT-DW-11 | NFR-DW-01 | `HEJO_PYTHON=<Hermes venv> bash scripts/test.sh` | 종료 0, 기존 기대값 변경 없음 |
