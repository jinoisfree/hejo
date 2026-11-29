# HEJO-DRAWER-CARD 명세·설계

- 상태: 1판 · 승인(사용자 결정 D-01, 2026-11-29) · 기준 커밋 `github/main` `f85f205` (앱 0.2.13)
- 작업 유형: 버그 수정 2건(화면 그리기) · 위험도: 일반 · 운영 모드: 교차 모델(연합개발)
- 시안: [mockup-selection.png](mockup-selection.png) (사용자가 C안을 고름)

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 가운데 창(처리할 일) 카드 배치·선택 그리기 | 관제 화면(hejo 앱) | `app/Sources/TodoDrawerView.swift` | 개발 | 앱 갱신 때 교체 |
| 선택한 카드 id(`drawerSelectedID`) | 관제 화면(hejo 앱), 메모리만 | `app/Sources/ConversationView.swift` | 앱(사장 클릭) | 앱 실행 동안. 바꾸지 않음 |
| 시험 | 정비 격납고 | `app/Tests/` | 개발 | 갱신 때 교체 |

1. 모든 부분이 관제 화면 칸이고, 시험은 정비 격납고 칸이다. 새로 저장하는 값이 없어서 두 번째 원본도 없다.
2. 쓰기 주체는 개발(코드)뿐이다. 사장 칸·금고·공용 창고는 쓰지 않는다.
3. 갱신하면 앱과 함께 교체되고 제거하면 앱과 함께 사라진다. 따로 남는 자료가 없다.
4. 색은 시스템 강조색(`controlAccentColor`)을 쓴다. 개인값이 없고, 시험은 가짜 명부를 쓴다.
5. 다른 사장의 공항에서도 코드 수정 없이 똑같이 동작한다. 문(`gate/`)·허브·규격은 건드리지 않는다.

## 1. 문제 ([확인] `f85f205`)
- **P-1 카드가 늘어남.** `TodoDrawerView.layout()`(108행)이 카드 목록(`stack`) 높이를 `max(스크롤 높이, 내용 높이)`로 정한다. 카드가 적으면 남는 높이가 생긴다. 이때 질문 카드 묶음(`group` NSStackView, 177~199행)은 세로로 늘어나도 되는 상태라 첫 묶음에 남는 높이가 몰린다. 사장 화면에서 첫 질문 카드가 창 높이 가까이 늘어났다.
- **P-2 선택이 안 보임.** `TodoDrawerCardView.draw`가 선택 배경과 테두리를 `card.asksPreview == nil`인 카드에만 그린다(502·519행). 질문 카드 묶음의 테두리는 늘 `separatorColor` 1pt로 고정이다(182~183행). 그래서 질문 카드를 클릭하거나 ↑↓로 골라도 선택 상태(`selected`)가 화면에 나타나지 않는다.

## 2. 요구와 수락 기준

### REQ-DW-01 카드는 내용 높이만큼만 차지
- AC-01 (정상) Given 가운데 창 스크롤 높이가 내용보다 크고(예: 700pt), 질문 카드 묶음 2개와 일반 카드 1개가 있음. When 그린다. Then 각 질문 카드 묶음의 높이는 그 묶음의 자연 높이(`fittingSize.height`)와 같고(±1pt), 일반 카드 높이는 52다. 첫 항목의 위쪽 끝은 목록 위 여백(6pt) 자리이고 항목 사이 간격은 7pt다. 남는 높이는 마지막 항목 아래에 빈 칸으로 남는다.
- AC-02 (경계) 내용이 스크롤 높이보다 길면 지금처럼 스크롤된다. 항목 높이는 AC-01과 같고, 맨 위·맨 아래까지 스크롤할 수 있다.
- AC-03 (경계) 카드 한 개만 있어도, 필터를 바꾸어도, 질문 더 보기·답한 질문 펼치기로 묶음 높이가 바뀌어도, 창 높이를 바꾸어도 AC-01이 성립한다.

### REQ-DW-02 질문 카드 선택 표시 (D-01 C안: 테두리만)
- AC-04 (정상) Given 질문 카드 묶음. When 그 카드를 클릭하거나 ↑↓로 선택한다(`selected == card.id`). Then 묶음 전체 테두리가 강조색(`controlAccentColor`), 두께 2pt가 된다. 묶음 배경·머리 줄 배경은 바뀌지 않는다.
- AC-05 (정상) 다른 카드를 선택하면 이전 묶음 테두리는 평소(`separatorColor` 1pt)로 돌아간다. 선택이 없으면 모든 묶음이 평소 테두리다. 한 번에 강조 테두리는 하나만 있다.
- AC-06 (보존) 질문이 없는 카드(마감 등)의 선택·hover 그림은 지금과 같다(`SidebarTone.cardFill/cardBorder`). 질문 카드 머리 줄의 빨간 주의 줄, 사진, 제목, 시간, 상태 글, 완료 체크 띠도 지금과 같다.
- AC-07 (경계) 다크·라이트 모드를 바꾸면 테두리 색이 그 모드의 강조색으로 바로 바뀐다(`layer.borderColor`는 CGColor라 모드 전환 때 다시 설정해야 함).
- AC-08 (접근성) 선택된 질문 카드 보기(`TodoDrawerCardView`)는 손쉬운 사용에서 선택됨(`isAccessibilitySelected` 참)으로 보이고, 나머지는 거짓이다. 일반 카드도 같다.

### NFR-DW-01 회귀
`bash scripts/test.sh`(Hermes venv 파이썬) 전체가 통과한다. 기존 시험의 기대값은 바꾸지 않는다. 클릭·↑↓·Enter, 우클릭 메뉴, 완료 체크, 모아서 보내기, 페이지 더 불러오기(`reportViewport`·`pageEnds`)가 지금처럼 동작한다.

## 3. 설계

### 3.1 책임과 흐름
- 카드 배치와 선택 그리기는 `TodoDrawerView`(같은 파일) 한 곳이 맡는다. 새 파일, 새 설정, 저장 값을 만들지 않는다. 선택 상태의 원본은 지금처럼 `ConversationView.drawerSelectedID` → `show(... selected:)`다.
- P-1: 목록이 짧을 때도 항목이 위에 붙고 자연 높이를 유지하게 한다. 방법은 구현 담당이 고른다. 예를 들어 문서 보기를 뒤집힌(flipped) 그릇으로 바꾸고 `stack`은 내용 높이만큼만 두기, 묶음·카드의 세로 끌어안기(hugging) 우선순위를 높이고 남는 높이는 아래 빈 칸이 받게 하기 등이다. 어느 방법이든 늘어날 수 있는 항목이 남으면 안 된다.
- P-2: 질문 카드 묶음(`group`)의 테두리를 선택 여부로 정한다(선택: 강조색 2pt, 평소: `separatorColor` 1pt). 모드 전환 때(`viewDidChangeEffectiveAppearance`, `ChatAppearance.didChange`) 다시 설정한다. 묶음 안 머리 카드(`TodoDrawerCardView`)는 지금처럼 질문 카드면 자기 배경·테두리를 그리지 않는다. 테두리 두 겹을 만들지 않는다.

### 3.2 기존 경로 판정
| 경로 | 판정 | 내용 |
|---|---|---|
| `layout()`의 `stack.frame.size.height=max(scroll,fitting)` | 교체 | 남는 높이를 항목이 받지 않는 방식으로. 옛 계산은 남기지 않는다 |
| 질문 묶음 고정 테두리(`separatorColor` 1pt) | 교체 | 선택 여부에 따른 테두리로 |
| `TodoDrawerCardView.draw`의 일반 카드 선택·hover | 유지 | 손대지 않음 |
| `drawerSelectedID`·`selectDrawerCard`·`onSelect/onCard` | 유지 | 선택 원본·흐름 그대로 |
| `reportViewport`·`pageEnds` | 유지 | 좌표 기준만 새 배치에 맞는지 확인 |

### 3.3 유지할 계약
`show(_:filter:selected:)` 인자, `cardViews`·`footerText`(시험이 씀), 카드 52pt·간격 7·여백 6, 칸 너비 290(`PetController.drawerWidth`), 기존 수락 시험 기대값(HEJO-DRAWER-INLINE, HEJO-TODO-DRAWER, HEJO-CARD-DONE, HEJO-BUTTONS).

### 3.4 대안
- A안(테두리+배경)·B안(머리 줄 배경) — 사장이 시안을 보고 C안을 골랐다(D-01).
- 늘어나는 높이를 시험에서만 고정하기 — 기각(덧대기).

## 4. 결정
- D-01(2026-11-29 사장): 질문 카드 선택 표시는 C안. 테두리만 강조색으로 굵게 하고 배경은 그대로 둔다. 시안 [mockup-selection.png](mockup-selection.png).
