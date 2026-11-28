# HEJO-BUTTONS 수락 시험 명세

7판 · 2026-11-28(계획 검증 7회차 HB-R7-01~07 반영, TASK-01 크기 한계 반영: `asksPreview`·`asks` 조회, AT-HB-14b / 6판: 5회차 HB-R5-01~07 반영: 직원 쪽 반영 방향·처리 함수 범위·AT-HB-42 강화 / 5판: TASK-04 조사 반영: 취소 알림 고정 문구·직원 쪽 공통 검사 AT-HB-42 / 4판: 3회차 HB-R3-01~03 / 3판: 2회차 HB-R2-01~03 / 2판: 1회차 HB-R1-01·04, 취소 방식: 먼저 보내고 되돌리기) · 명세 [spec.md](../../docs/changes/HEJO-BUTTONS-20261127/spec.md) · 시안 [mockups/](../../docs/changes/HEJO-BUTTONS-20261127/mockups/)

상태: 명세 완료 · 코드 미작성 · 미실행 · 계획 검증 7회차 APPROVED(7판).

기대값 출처는 spec 3·4절이다. 구현 담당이 코드로 옮기며 기대값·합격 기준을 바꾸지 않는다(바꿔야 하면 멈추고 보고).

공통 조건: 임시 `HERMES_HOME`, 가짜 직원 `alpha`·`beta`, 가짜 디스코드 서버·사용자 id(정수 1~9 자리 임의값), 주입 가능한 시계(취소 시간 판정용). 기본값 `undo_seconds` 5·`UNDO_GRACE_SECONDS` 6은 AT-HB-01에서 따로 확인. 실제 직원 id·본문·주소는 쓰지 않는다.

## 문 (`tests/acceptance/test_buttons.py`(새), 필요한 가짜 확장은 이 파일 안에서만)

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-HB-01 | AC-01·02, 4.2 | 직원 글 다섯 개: 표준 4개, 메모 묶음, 결과 묶음, 영상 `제작해|수정|취소`, 번호 `1|2|의견` | 기록된 `message` 프레임과 이력 `messages` 응답 모두에서 각 버튼의 `role`·`icon`·`primary`·`accent`·`repeat`가 spec 4.2 표와 같다. 표준: 승인만 `green`, 첫 버튼만 `primary`. 메모 묶음: 모두 `blue`. 되돌리기만 `repeat:true`. 영상 `수정`은 `role:"other"`. 번호 버튼 `role:"other"`·아이콘 없음, `의견`은 `comment`. 기본값 `UNDO_GRACE_SECONDS == 6`, `undo_seconds == 5` |
| AT-HB-02 | AC-01 (옛 기록) | 모양 값 없이 기록된 옛 버튼 글을 기록장에 직접 넣고 문 재시작 | 이력 응답에 모양 값이 붙는다. 기록장 파일 바이트는 바뀌지 않는다 |
| AT-HB-03 | AC-03 | (가) `reply_state:"asked"` 버튼 없음 (나) 승인 요청 문구만 (다) 체크리스트 글 (라) 평범한 직원 글 (마) 사장 글 | (가)(나): 버튼 4개, id `std:approve`·`std:reject`·`std:comment`·`std:confirm`, 모양 값 표준과 같음. (다)(라)(마): 기본 버튼 없음 |
| AT-HB-04 | AC-06 | 직원 버튼 글 Q1, 기본 버튼 글 Q2. 각각 승인 `click` | 각 누름마다 사장 `message` 하나: `text` = "승인", `answer_to` = Q. `send` 프레임 0. **누름 처리 안에서 바로** 가짜 Hermes가 받은 `MessageEvent`: text "승인", `raw_message._hermes_button` = `{label, message_id:Q, message_text}`, 클릭 처리기 호출 1번. 전달 뒤 기록장에 같은 답 글이 두 번 생기지 않는다 |
| AT-HB-05 | AC-07 | 기본 의견 `click{text:"  내용  "}` / `text` 없음 / `text` 4001자 / 승인 버튼에 `text` | 첫째: 사장 글 본문 "내용", `answer_to`=Q, 전달 이벤트 text "내용", `_hermes_button.label` "의견", `comment:true`. 나머지: `invalid_text`, 기록 0 |
| AT-HB-05b | AC-08 | 결과 묶음 질문, 메모 묶음 질문, 체크리스트 질문, 표준 질문에 `click{button_id:"std:comment", text:"내용"}` / 같은 id에 `text` 없음 / 질문 아닌 직원 글에 같은 id | 앞 넷: AT-HB-05 첫째와 같은 기록·전달(`_hermes_button.label` "의견", `comment:true`). 이력 버튼 목록에 `std:comment`가 그 묶음에 새로 나타나지 않음. 둘째 `invalid_text`, 셋째 `button_expired` |
| AT-HB-06 | AC-09 | 질문 아닌 직원 글의 `std:approve`, 없는 id, 지워진 글, 다른 방 글, `send`에 `answer_to` | 모두 `button_expired`(마지막은 기존 거부 그대로). 기록·전달 0 |
| AT-HB-07 | AC-10 | 기본 확인 누름 / 이미 `confirm:Q` 회원 값이 있는 질문 | 앞: `assess`에서 Q가 답한 질문, `waitingButtonIDs`에서 빠짐. 뒤: 지금처럼 기다림에서 빠짐 |
| AT-HB-08 | AC-11·12 | 승인 누름(클릭 처리기가 `answered`로 바꿈) → `click_ack` 확인 → 시계 3초 → `retract{answer_id}` | `click_ack` 필드 5개, `undo_until - 누른 시각 == 6초`, 전달 1번(누를 때). 취소: 답 글 `delete` 1, `state{reply_state:"asked"}` 1, 가짜 Hermes가 받은 취소 알림 1(text가 spec 4.4의 고정 문구와 같고 라벨·의견 글을 포함하지 않음, `raw_message._hermes_retract` = `{message_id:Q, answer_id, label}`), 기록장에 알림 글 0, `retract_ack`, Q가 다시 기다림. 다시 승인 누름은 정상 |
| AT-HB-09 | AC-13 | 시계 6.1초 뒤 `retract` / 같은 id 두 번 / 직원 글 id | 모두 `retract_expired`, 기록·알림 0 |
| AT-HB-10 | AC-14 | 승인 누름 → 문 재시작 → (가) 시계 3초에 `retract` (나) 7초에 `retract` | (가) 정상 취소(AT-HB-08과 같은 결과) (나) `retract_expired`. 재시작 때 직원에게 다시 전달 0(총 전달 1) |
| AT-HB-10b | AC-14b | 가짜 Hermes 넘김 직전에 문 프로세스를 멈추는 주입(기록 뒤·전달 전) → 재시작 / 넘김 뒤·전달 표시 전 멈춤 → 재시작 / 각각 `redeliver` / 정상 전달된 답에 `redeliver` | 두 경우 모두 재시작 뒤 자동 전달 0, 이력 `answer.delivery == "unknown"`. `redeliver` → 전달 정확히 1번 추가 + `delivery == "sent"`, 같은 `redeliver` 두 번째는 `already_sent`. 정상 답은 `already_sent`. 지워진 답은 `retract_expired`. 수신 측 전달 횟수: 첫 경우 총 1, 둘째 경우 사장이 다시 보내기를 누르면 총 2(이 경우만 사장 선택에 따른 중복 허용, 화면 문구가 미리 알림) |
| AT-HB-10c | AC-14b (옛 답) | `_meta.undo` 없는 옛 형식 사장 답(`answer_to` 있음, 전달 표시 없음)을 기록장에 직접 넣고 시작 / 그 답에 `redeliver` | 이력 `answer`에 `delivery` 키 없음. `redeliver` → `already_sent`, 가짜 Hermes 전달 0, 기록 변화 0 |
| AT-HB-11b | AC-12·16b | 연결 1이 Q에 승인 A → `retract{A}` 처리(A 지움) → 연결 2가 Q에 거절 B → 연결 1이 다시 `retract{A}` | 두 번째 `retract{A}` → `retract_expired`, B 글·`answer`는 그대로(삭제 0, 취소 알림 추가 0) |
| AT-HB-11 | AC-15 | 두 연결이 같은 Q의 승인·거절을 동시에(같은 루프 틱) 누름 / 결과 묶음 되돌리기를 답한 뒤 다시 누름 | 앞: 답 글 1, 다른 쪽 `button_expired`. 뒤: 두 번째 누름도 정상 기록 |
| AT-HB-11c | 4.3 (1)(2)·AC-15(TK1-01) | 스레드에 원래 버튼 질문 Q(승인 요청)와 기본 버튼 질문 R → 사장이 갈래 없는 일반 글 G → (가) 이력·`notices` (나) Q 승인 누름 → (다) Q 다시 누름 (라) R 승인 누름 | (가) Q `answer:null`·기다림·`asksWaiting`에 포함, R `answer{label:null, text:G 앞 30자}`. (나) 해결기 1번, Q `answer` = 새 목표 답, `assess`의 판정도 G가 아니라 이 목표 답을 쓴다(`approved` = 목표 답 기준, `pendingID` 없음). (다) `button_expired`, 해결기 추가 0. (라) `button_expired`. 별도로: (마) 일반 글 G 뒤 목표 답이 기록된 원래 버튼 질문은 `answer` = 목표 답이고, 그 답을 취소하면 버튼이 이미 지워졌으므로 `answer` = G 일반 답(기다림 아님, 버튼 없음). (바) 기본 버튼 질문에 목표 답 A → 취소 시간 안에 일반 글 G → A 취소: `answer` = G 일반 답. (사) 원래 버튼 해결 실패(가짜 해결기 False): 답 글 `delete`, 직원 글 버튼 `[]`, 이후 G가 있으면 G가 답 |
| AT-HB-12b | 4.4(TK2-01·03) | (가) 원래 버튼 승인 요청 Q에 Hermes가 `hejo_buttons` 키 없이 `finalize=False` 고침(시간 초과 문구)을 보냄(0.5초 미뤄 쓰기 경로) → 사장이 일반 글 G (다) 고르기 질문 C(고침 없음, Hermes 쪽 요청은 이미 만료)에 일반 글 G → C 누름 (나) 답 A를 누른 뒤 취소, 가짜 Hermes `receive`가 취소 알림에서 실패 | (가) 고침 뒤 Q의 버튼 `[]`, Q는 G를 답으로 본다(기다림·종 아님), Q 누름은 `button_expired`. (다) 누르기 전 C `answer:null`(기다림, 버튼 있음). 누름 → 해결기 1번 False → `button_expired` + 답 글 `delete` + 버튼 `[]`, 그 뒤 C `answer` = G 일반 답(기다림 아님). (나) 그 요청에 오는 프레임은 `retract_ack` 하나뿐(같은 ref 오류 0), `delete` 1, 문 로그에 알림 실패 종류 한 줄 |
| AT-HB-12 | 4.4 원래 버튼 | 승인 요청(원래 버튼) 누름 / 그 뒤 취소 / 해결기 실패 | 누름 즉시 사장 답 글 + 해결기 호출 1 + 직원 글 버튼 지움 + `click_ack`. 취소: 답 글 `delete`, 취소 알림 1, 해결기 추가 호출 0, 질문은 기다림으로 돌아가지 않음(이력 `answer` 없음·버튼 없음). 실패면 `button_expired` + 답 글 `delete` + 직원 글 버튼 `[]` |
| AT-HB-13 | AC-17·19, 4.3 | 스레드: Q1, 사장 Q1 답, 직원 뒤이음 A, 직원 뒤이음 B, Q2, 사장 일반 글 G, 직원 C, Q3, 사장 Q3 의견, 직원 D | `branch`: Q1·Q2·Q3 null, Q1답·A·B = Q1, G·C = null, Q3의견·D = Q3. Q1 `answer.label` "승인", Q2 `answer.label` null·`text` G 앞 30자, Q3 `answer.role` comment |
| AT-HB-14 | AC-20·21, 4.2 | 질문 3개 스레드(1개 답함)와 질문 5개 스레드(모두 안 끝남)로 `notices`(sidebar) | 앞: `asksPreview` 2개(안 끝난 것, 스레드 순서), `asksWaiting` 2, `asksAnswered` 1, 각 `buttons`에 모양 값. 뒤: `asksPreview` 앞 3개, `asksWaiting` 5. 모두 답하고 직원 마지막 글이 오면 행이 질문 카드에서 빠진다(기존 settled 규칙) |
| AT-HB-14b | 4.2 크기 | (가) 질문 774개 스레드 하나 (나) 질문마다 라벨 30자 버튼 5개 + 긴 첫 줄(이모지 포함 300자)인 질문이 각 4개 이상 있는 스레드 50개로 `notices` 한 페이지(limit 50) (다) (가) 스레드에 `asks` limit 50 으로 끝까지 | (나') (나)의 글을 C0 제어 문자·`"`·`\\`로 채운 경우, 원래 버튼 선택지 7개인 질문(남는 버튼 = 선택지 앞 4개 + "기타", 같은 질문의 `messages` 이력 버튼은 전체) (가)(나)(나') 응답 성공(413 없음), 행마다 `asksPreview` ≤ 3, 질문마다 버튼 ≤ 5, `encoded(text)` ≤ 240바이트, 미리보기 글에 C0 제어 문자 0. (다) 페이지마다 성공, 모든 페이지를 이으면 774개가 빠짐·중복 없이 스레드 순서, 행마다 `id == msg_id`, 마지막 `complete:true`. 이어 읽는 중 (다-1) 한 질문의 답을 지우면 그 행은 `answer:null`로 나오고 (다-2) 질문 글 자체를 지우면 `{id, removed:true}` 행이 나온다. (라) 질문 50개 모두에 4000자 한글 의견 답이 달린 스레드에 `asks` limit 50 | (라) 413 없음, 행마다 `answer.text` ≤ 240바이트. 질문 행 `preview`는 결합 문자가 많은 300 묶음이어도 ≤ 900바이트 |
| AT-HB-15 | 4.2 규격 | `schemas/hejo-wire-v1.json`·`hejo-history-v1.json` | 새 필드가 모두 선택이며, 옛 프레임 표본(기존 시험 표본)이 새 규격에서 그대로 통과. 고정 sha256 시험 값은 새 파일 값과 같다 |
| AT-HB-16 | 회귀 | 기존 문 시험 전체(`gate/tests`, `tests/acceptance/test_*.py`) | 기준본에서 통과하던 것은 모두 통과(기준본 실패 목록은 착수 때 `.build/buttons/baseline.log`) |

## 디스코드 문 (`tests/acceptance/test_discord_buttons.py`(새), 가짜 디스코드)

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-HB-20 | AC-29 | 기다림 질문(표준 4개), 원래 버튼 질문, 2통으로 나뉘는 긴 질문, custom_id 100자 넘는 경우 | 마지막 본문 통에만 버튼 줄. 승인 `primary`, 나머지 `secondary`, 라벨 "○ 승인"처럼 아이콘 글자 + 라벨. 본문에 `선택:` 줄·"hejo 앱에서 눌러 주세요" 줄 없음. 넘는 경우만 옛 글 줄 |
| AT-HB-21 | AC-30 | 짝 사용자 승인 누름 | 1차 응답(지연) 호출이 처리 시작 전, 문 `click`과 같은 기록·`click_ack`. 본인만 보이는 후속 답 + [취소] 버튼(custom_id `hejo:<tag>:x:<answer_id>`). [취소] 누름 → `retract`와 같은 결과 |
| AT-HB-22 | AC-31 | (가) 앱에서 답 (나) 디스코드에서 답 (다) 취소 (라) 의견 | (가)(나) 정착 뒤 그 질문 디스코드 글 고침 1번: 버튼 줄 없음, 끝 줄 `○ 승인함 · hejo에서`/`· 디스코드에서`. 버튼 답 사장 글 발신 0. (다) 다시 고쳐 버튼 줄 돌아옴. (라) 의견 사장 글은 발신 1 |
| AT-HB-23 | AC-32 | 의견 버튼 누름 → 모달 제출 "내용" | 1차 응답이 모달 열기. 제출 뒤 AT-HB-05 첫째와 같은 기록 |
| AT-HB-24 | AC-33 | 다른 사용자 / 다른 서버 / 옛 짝 표지 custom_id | 본인만 보이는 안내(앞 둘 "사장만 누를 수 있어요", 옛 짝 "다시 연결한 뒤에는 hejo에서 눌러 주세요"), 기록·전달 0 |
| AT-HB-25 | AC-34 | custom_id `clarify:1:0`, `model_cancel`, 무작위 id | 문은 응답 0, 예외 0 |
| AT-HB-26 | AC-35, NFR-HB-02 | 고치기·후속 답 호출이 예외 | 로그 한 줄(종류 이름만, 사용자 id·본문 없음), 기록장·다른 글 발신 영향 0 |
| AT-HB-27b | 4.6 보충(TK3) | (가) 버튼 글자: 메모·메모+노션 ✎, 제작해 ▶, 표에 없는 라벨은 글자 없이 라벨만 (나) 시작 맞추기: 답한 옛 질문 3개 + 기다림 질문 1개가 있는 상태로 문 시작 (다) 승인 직후 직원 입력 중 (라) 조작한 custom_id(그 글에 없는 버튼 id, 다른 스레드 글 id), 옛 표지로 모달 제출 (마) 일반 글 답 뒤 결과 줄 (바) 기록 뒤 전달 실패 | (가) 라벨이 정확히 `✎ 메모`, `▶ 제작해`, `선택6`. (나) 디스코드 고치기 호출은 기다림 질문 1개에만, 옛 질문 0. (다) 입력 중이어도 정착 시간 뒤 버튼 줄 제거. (라) 기록 0, 본인만 보이는 안내. (마) 결과 줄 고침 1. (바) 본인만 보이는 안내가 4.6 '전달 확인 못 함' 문구 |
| AT-HB-27 | 회귀 | 기존 디스코드 시험(`test_discord.py`·`test_discord_sections.py`·`test_discord_follow.py`) | 모두 통과. `on_interaction` 듣기 등록은 여러 번 붙여도 1개 |

## 직원 쪽 (운영 저장소 확인용 worktree, team-kit 시험 + `.build/buttons/consumers-check.py` 재실행)

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-HB-42 | spec 4.4 3·4.9 | 4.9 목록의 **실제 처리 함수마다**, 그 함수가 원래 소비·처리하는 스레드 조건(활성 번호형 연결 묶음, 충돌 질문, 보고 스레드, 등록 제안, 앱 쓰기 영수증, 학습 보고, instagram-dm 사장 글 등)에서 (가) `_hermes_retract` + 그 함수가 원래 소비하는 `_hermes_button` 승인 누름(라벨·`message_id` 일치)을 함께 가진 이벤트, 본문은 고정 문구 (나) 같은 고정 문구지만 `_hermes_retract` 없음 (다) 기존 승인·확인·의견 누름 | (가) 모든 처리 함수가 `None`이고 부수효과 0: 결정·`decide`·실행기 호출 0, 상태 파일 바이트 변화 0, 안내 답 0, rewrite 0. `dispatcher.capture`는 뒤이은 `admitted` 호출 뒤에도 `record_request` 0. (나)(다) **변경 전 코드에서 같은 입력으로 먼저 돌린 결과**(`.build/buttons/consumers-fixed-before.log`)와 같다. 처리 함수 목록 = `hooks.txt`(4.9 `grep` + realpath 중복 제거)이고, 시험이 목록의 각 함수를 이름으로 하나씩 부른다(목록에 있는데 시험이 없으면 실패). 기존 team-kit·instagram-dm 시험과 `./airport-check` 통과 |

## 앱 (`app/Tests/ButtonsTests.swift`(새) + `scripts/test.sh` 가짜 문)

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-HB-30 | AC-04 | 출시 빌드 소스(`build.sh`가 컴파일하는 파일, `HEJO_LEGACY_REFERENCE` 블록 제외) | `ReplyButtonPolicy`의 `standard`·`mail`·`contexts`·`allowed`·`script`·`pressable`·`symbol` 참조 0(소스 검사 시험) |
| AT-HB-31 | AC-05·06 | 가짜 문이 (가) 모양 값 있는 표준 버튼 (나) 모양 값 없는 옛 버튼 (다) 기본 4개를 줌. 각 승인 누름 | 프레임 기록: `click{msg_id, button_id}` 각 1, `send` 0. (나)는 회색 + 첫 버튼 파랑으로 그려짐 |
| AT-HB-32 | AC-07·08 | 의견 누름 → 입력 줄에 "내용" 보내기 / 대화창 갈래 고름 → 입력창에 "내용2" 보내기 / 의견 버튼 없는 질문(결과 묶음 `확인|되돌리기`, 메모 묶음, 체크리스트 질문)의 갈래에 "내용4" / 갈래 풀고 "내용3" | 첫째 `click{…, 의견 버튼 id, text}`, 둘째("내용2")·셋째("내용4", 세 종류 질문 각각) `click{…, button_id:"std:comment", text}`, 넷째("내용3", 갈래 풀고) `send`. 의견 버튼 없는 묶음의 버튼 줄에 의견 버튼이 그려지지 않는다. 갈래 표시 문구 "↳ <질문 첫 줄 30자> 갈래에 쓰기" |
| AT-HB-33b | AC-16b | 승인 누름 → 가짜 문이 `retract`에 (가) `retract_expired`·`journal_write_failed` (나) `invalid_frame`(옛 문) (다) 요청을 받기 전에 연결 끊음, 다시 연결 뒤 이력에 답 있음, `undo_until` 2초 남음 (라) 요청을 처리(답 지움)한 뒤 응답 전에 끊음, 다시 연결 뒤 이력에 답 없음 (마) `click` 처리 뒤 `click_ack` 전에 끊음 (바) (라)와 같되 끊긴 동안 다른 창이 같은 질문에 거절 B(남은 취소 시간 3초) | (가)(나) 결과 알약 유지 + "지금은 취소할 수 없어요". (다)(라) 끊긴 동안 그 줄 "확인 중", 실패 풍선 없음, 자동 `retract` 재전송 0. 다시 연결 뒤 (다) 답함 + "취소되지 않았어요" + 남은 2초 파이(눌러 `retract` 가능) (라) 기다림 + "취소했어요". (마) 다시 연결 뒤 이력 `answer`로 답함 + 남은 시간 파이. (바) A 결과 "취소했어요"(이력에 A id 없음) + 줄은 B 결과 알약 "거절함"과 B의 남은 3초 파이, 이때 앱이 보내는 `retract` 0(B 파이를 사장이 누를 때만 `retract{B}`) |
| AT-HB-33 | AC-16 | 승인 누름 → `click_ack` → 2초 뒤 같은 버튼 누름 / 누르지 않고 5초 | 앞: `retract{answer_id}` 1, `retract_ack` 뒤 버튼 원래 모양 + 풍선 "취소했어요 · 직원이 이미 처리했다면 되돌려지지 않아요". 뒤: 결과 알약 "승인함" 초록. 메모 묶음 "메모"(라벨 그대로)는 파랑. 알약 글자는 이력 `answer.result` 그대로 |
| AT-HB-33c | AC-14b | 이력 `answer.delivery:"unknown"`인 질문 / `delivery` 키 없는 옛 답 / `sent` | 첫째: 결과 알약 옆 "직원에게 갔는지 확인 못 했어요" + [다시 보내기]. 누르면 확인 창 문구 "이미 갔다면 직원이 같은 답을 두 번 받을 수 있어요. 다시 보낼까요?"가 뜨고 그 시점까지 `redeliver` 0. [그만두기] → `redeliver` 0, [다시 보내기] → `redeliver{answer_id}` 1. 둘째·셋째: 표시·[다시 보내기] 없음 |
| AT-HB-34 | AC-17·18 | AT-HB-13 스레드 이력 | 갈래 글이 질문 아래 들여 그려짐(뷰 계층에서 질문 뷰 아래 갈래 컨테이너), 질문 번호 글자(숫자+`.`/`번`) 0 |
| AT-HB-35 | AC-20~22, NFR-HB-03 | AT-HB-14 행, 폭 290 | 카드 1개에 줄 2개 + "▸ 답한 질문 1개", 동그라미 크기 22, 글자·동그라미 겹침 0, 막대 색 회색/파랑(고름)/초록(답함), ✓ 띠 0. 동그라미 누름 = AT-HB-31 프레임. 모두 답하면 초록 한 줄 뒤 목록에서 빠짐. 질문 5개 스레드: 줄 3개 + "질문 2개 더", 누르면 `asks` 조회 첫 페이지 1번 뒤 줄 5개. 펼친 상태에서 줄 하나에 답하면 `click_ack`로 그 줄만 바뀌고, 가짜 문이 그 행 `revision`을 바꾸면 첫 페이지부터 다시 읽는다. 가짜 문이 `asks`에 409를 한 번 주면 첫 페이지부터 한 번 다시 읽어 성공한다. 옛 문(행에 `asksPreview` 없음, `asks`에는 `invalid_query` 400)이면 질문 줄·"더" 줄 없이 지금 카드 모양, `asks` 요청 0(모아서 보내기를 켜도), 오류 표시 0. 모아서 보내기를 켜면 미리보기 밖 질문도 `asks`로 읽어 고를 수 있다 |
| AT-HB-36 | AC-23~25 | 모아서 보내기 켬 → 줄1 승인, 줄2 거절, 줄3 확인, 줄2 다시 눌러 풀고 줄2 의견 "x" → 보내기 / 가짜 문이 줄2에 `button_expired` | 아래 막대 "3개 정함 · 승인 1 · 확인 1 · 의견 1". 보내기 전 `click` 0, 보낸 뒤 순서대로 3개. 파이 안 누름 → `retract` 3. 실패 경우 줄2만 원래대로 + 풍선 |
| AT-HB-37 | AC-26~28 | 각 자리(답 버튼·체크리스트·카드 아래·펫 말풍선·알림 말풍선·가운데 창·멈춤·섬) | 각 버튼 클래스가 `HejoButton`(섬은 알약 그리기). 기존 동작 시험(CardTests·CardDoneTests의 마감·알림 부분·BubbleReply·ThreadTools 체크리스트) 통과. 삭제 두 번 누름 유지. 손쉬운 사용 이름 = 라벨 |
| AT-HB-38 | AC-27 | 표준 4개 줄에서 마우스 이벤트 주입: 평소 → 거절 진입 → 거절 이탈 → 승인 진입 → 승인 이탈. 다크·라이트 | 각 단계 부품 상태와 픽셀: 평소 = 승인만 파랑 채움. 거절 진입 = 거절 파랑 채움, 승인은 채움 없음 + 파란 1px 테두리 + 파란 아이콘, 의견·확인 회색. 거절 이탈 = 평소와 같은 픽셀. 승인 진입 = 승인 초록 채움, 나머지 회색. 승인 이탈 = 평소와 같은 픽셀. 모든 단계에서 버튼 테두리 바깥 2pt 고리 영역에 테두리 발광 색(채움색 불투명 50% 이상의 선)이 없다(그림자 흐림은 허용 범위 안). 메모 묶음은 승인 초록 대신 파랑. 가운데 창 동그라미도 같은 진입·이탈 시험. 계획 담당이 스냅숏을 시안과 나란히 확인(증거 3) |
| AT-HB-39 | 회귀 | `bash scripts/test.sh` 전체 | 기준본에서 통과하던 것 모두 통과. 바꾼 기대값(CardDone 질문 카드 ✓ 띠, ResultDone 기본 버튼 `sendText`)은 이 명세 AT 번호를 주석에 |

## 운영

| ID | AC | 절차 | 기대 |
|---|---|---|---|
| AT-HB-40 | AC-36·37 | 운영 worktree에서 AT-HB-01~16·20~27 → 릴리스·설치·재시작 1회 → (가) 실서버 관측 (나) 설치본 코드로 띄운 임시 문에 0.2.10 규격(태그 `v0.2.10` `740f3af`의 프레임·조회 모양)과 새 규격으로 `hello`/`welcome`·이력 `messages`·`notices`·`asks` 요청 | (가) 재시작 뒤 새 문 로그 오류·경고 줄 0, Hermes 시작 로그 처리기 등록 오류 0, 디스코드 연결 유지, 문 포트의 ESTABLISHED 연결 수(`lsof`, 비밀 아님) 기록(사장 앱 재접속 여부는 참고, 없으면 AT-HB-41로 넘김). 직원 쪽: 교체 뒤 실행본 파일별 sha256 = TASK-07 후보, 롤백 연습(재시작 없음) 결과 sha256 = 적용 전. (나) 임시 문: Hermes venv python, 0700 임시 HERMES_HOME은 `~/.hermes`와 저장소 **밖**(`$TMPDIR` 아래, 소켓 경로 104바이트 안으로 짧게), `HEJO_*`·`GATEWAY_*`·`HERMES_PROFILE*` 환경 변수 제거, `listen 127.0.0.1`·`port 0`, 직원 프로필은 운영 것을 복사하지 않고 `create_profile(이름, no_alias=True, no_skills=True)`로 빈 프로필 생성, 기록장은 `shared/hejo/journal/????-??.jsonl`만 `cp`(APFS `cp -c` 허용, 하드링크 금지, `.lock` 제외)로 복사, 디스코드·허브 설정 없음(꺼짐). 클라이언트는 `.build/buttons/` 아래 추적 안 하는 시험 파일에서 `gate/tests/support.py` fixture 방식(`auth.pair_code()`로 임시 짝)을 쓰고, `sys.path`가 설치본 폴더의 `gate`를 먼저 잡는지와 그 경로·sha256을 증거에 남김. 두 규격 응답이 모두 `schemas/hejo-wire-v1.json`·`hejo-history-v1.json` 통과, 오류 응답 0(`journal_tail_recovered` 경고 1줄은 정상). 증거는 통과 여부·개수만(본문·직원 id·짝 코드 없음), 끝나면 임시 집 삭제 기록. (다) 새 앱 실물은 AT-HB-41. 실패 시 spec 5.3 롤백 |
| AT-HB-41 | AC-38 | 사장 관측(새 앱 0.2.11 + 디스코드) | 승인 → 5초 안 취소 → 다시 승인, 모아서 2개, 디스코드 승인·의견. 직원이 각 답을 맞는 질문의 답으로 받음(직원 회신이 그 질문 갈래에 보임) |
