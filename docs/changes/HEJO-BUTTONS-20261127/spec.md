# HEJO-BUTTONS 명세·설계

- 7판 · 상태: 승인(계획 검증 7회차 APPROVED, [plan-review.md](plan-review.md)) · 2026-11-28 · 변경 이력: [plan-review.md](plan-review.md)
- 기준: 공개 `github/main` `db5a446` + HEJO-DISCORD-FOLLOW 공개 결과(브랜치 `hejo-discord-follow-public-20261127`, 현재 `3fcf5d3`), 운영 문 줄 = HEJO-DISCORD-FOLLOW 운영 결과(`hejo-discord-follow-ops-20261127`, 시작 `c2b292d`). 착수 기준 커밋은 [handoff.md](handoff.md) 0번.
- 결정 근거: [brainstorm.md](brainstorm.md)(사장 결정), 확정 시안 [mockups/](mockups/)
- 1판 보충(2026-11-27): 사장 결정으로 취소 방식을 "모두 먼저 보내기 + 취소 알림"으로 바꿈(4.8).
- 위험도: **고위험**. 디스코드에서 사장 권한으로 누름(인증·권한), 이미 보낸 답 취소(데이터 무결성·동시성, 직원이 이미 한 일은 되돌리지 못함), 안내판 규격 변경, 운영 문 교체(재시작 1회).

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 버튼 규칙(라벨 → 역할·아이콘·주된 버튼·색·답한 뒤 누를 수 있는지, 기본 4개, 취소 시간) | 공항 시설 · 탑승교 | `gate/reply_rules.py`(새 모듈, 기존 `gate/buttons.py` 옆) | 개발 | 갱신 때 교체 |
| 누름·의견·취소·취소 알림 | 공항 시설 · 탑승교 | `gate/adapter.py` `click`·`retract`(새) | 개발 | 갱신 때 교체 |
| 질문 갈래·질문 줄 계산 | 공항 시설 · 탑승교 | `gate/history_queries.py` | 개발 | 갱신 때 교체 |
| 버튼 모양·누름·취소·갈래 규격 | 공항 시설 · 안내판 | `schemas/hejo-wire-v1.json`, `schemas/hejo-history-v1.json` | 개발 | 갱신 때 교체 |
| 공용 버튼 그리기, 갈래·가운데 창·모아 보내기 화면 | 관제 화면 | `app/Sources/`(새 공용 부품 1개, 앱의 `ReplyButtonPolicy` 실행 경로는 지움) | 개발 | 앱 갱신 때 교체 |
| 디스코드 버튼·누름 받기·의견 입력 창 | 공항 시설 · 탑승교의 디스코드 문 | `gate/discord.py` | 개발 | 갱신 때 교체 |
| 사장 답·취소 | 공용 창고 | 기존 기록장 `<HOME>/shared/hejo/journal`(레코드 종류 그대로: `message`·`delete`·`state`) | 시설 런타임(문 단독) | 영구 |
| 직원이 질문을 나눠 보내는 방식 | 기본 선반 / team-kit | 운영 저장소(이미 `[[글 나누기]]`로 글마다 나눔, 바꾸지 않음) | — | — |
| 취소 알림을 자동 처리기가 건드리지 않게 하는 공통 검사 | 기본 선반 / team-kit | 운영 저장소 `plugin-store`(공통 검사 하나 + `pre_gateway_dispatch` 등록처마다 맨 앞 한 줄) | 개발 | 갱신 때 교체(운영 저장소 규칙·`./airport-check`) |
| 문 릴리스·설치 | 정비 격납고 | `install/hejo-release`, `hejo-install`(코드 변경 없음) | 운영자 / 설치 도우미 | 릴리스 폴더 불변, 링크만 바뀜 |

점검표(ARCHITECTURE 8절):
1. 새 칸·두 번째 원본 없음. 버튼 규칙의 원본을 문 한 곳으로 모으고 앱의 사본(`ReplyButtonPolicy`)은 지운다. 답·취소는 기존 기록장의 기존 레코드 종류로 남긴다. 새 저장 파일 없음.
2. 쓰기 주체: 기록장은 문만 쓴다. 앱·디스코드는 문에 요청(`click`·`retract`)만 보낸다. 사장 칸(금고·지시서·회원 상태)은 쓰지 않는다(앱의 기본 "확인" 로컬 표시 `confirm:` 쓰기는 없어지고, 이미 있는 값은 읽기만 유지).
3. 갱신·롤백: 문은 새 공용 릴리스 폴더 + 링크 교체, 롤백은 이전 릴리스로 링크. 새 규격 필드는 모두 선택 필드라 옛 앱도 새 문에 붙는다(5.3). 롤백 뒤 남는 새 `_meta` 값은 옛 문이 무시한다.
4. 개인값: 시험은 가짜 명부·가짜 디스코드 id만 쓴다. 로그에 글 id·본문·디스코드 사용자 id를 남기지 않는다(종류·개수만).
5. 다른 공항: 디스코드를 켠 공항이면 코드 수정 없이 같게 동작. 디스코드를 안 켠 공항은 앱만 바뀐다. 직원 쪽(team-kit)은 취소 알림 통과 검사만 더해진다(2026-11-28 사장 결정 "직원 쪽 작은 수정").

## 1. 현황 [확인]

근거 줄은 공개 `740f3af`(=0.2.10, `db5a446`과 문·앱 코드 같음).

- 문 버튼: 직원 글의 `hejo_buttons`(team-kit이 `[[버튼: …]]`을 바꿔 넣음)만 `kind:"reply"` 버튼이 된다. 최대 5개, 라벨 1~30자(`gate/adapter.py` `_buttons` 308-324). 한 글에 표지 하나, team-kit이 `[[글 나누기]]`로 항목마다 글을 나눈다(`hermes_reply/plugin.py` `_post_pieces`, 운영 저장소).
- 누름: `click{msg_id, button_id}` → 답 버튼이면 클릭 처리기(team-kit `clicked`, `reply_state='answered'`) 뒤 `receive(text=라벨, answer_to=msg_id, raw._hermes_button)`로 **바로** 직원에게 간다(`adapter.py` 680-696). 원래 버튼(승인 요청·고르기·슬래시)은 바로 Hermes 해결기로 가고 글을 고쳐 버튼을 지운다(663-679).
- `answer_to`는 누름으로만 생긴다. `send` 프레임은 `answer_to`를 받지 않는다(`test_answer_targets.py`). 사장 글을 고치거나 거두는 요청이 없다. `delete_message`는 직원 글만 지운다(`adapter.py` 494).
- 기록장 레코드 종류는 `{message, edit, delete, state, room, room_delete}`로 고정(`journal.py` 14, `test_slack_move_gate.py` 67). 안내판 sha256이 시험에 박혀 있다(`test_slack_move_gate.py` 66).
- 질문 판정 `assess`(`history_queries.py` 55-112): 직원 글 중 `reply_state`·버튼·체크리스트·승인 요청 문구가 있으면 질문. 사장 글 중 `answer_to` 없는 글은 그 앞 모든 질문의 답, 있는 글은 그 질문의 답. 기다림 표시(`waitingButtonIDs`)는 버튼 글이 2개 이상일 때만 여럿.
- 앱 답 버튼(`ConversationView.swift` 1590-1634): 문이 기다림으로 본 글에만 그린다. 버튼 없는 질문은 앱이 `ReplyButtonPolicy.standard`(승인·거절·의견·확인)를 그려 승인·거절은 `sendText(글자)`로 **질문 연결 없이** 보낸다. 의견은 입력창으로 커서만, 확인은 앱 회원 상태 `confirm:<id>`만 쓴다. → **헷갈림의 원인**: 기본 버튼 답은 어느 질문의 답인지 기록이 없다.
- 앱 규칙 사본 `ReplyButtonPolicy`(`ThreadTools.swift` 123-182): 라벨 묶음·아이콘·누를 수 있는지(설명 줄 정규식)를 앱이 따로 판정. team-kit도 같은 묶음을 검사하고(`button_policy.py`), 허용 안 된 묶음은 글자로 되돌린다.
- 버튼 그리기가 흩어져 있다: 답 버튼·체크리스트 `FileChip`(`ConversationChrome.swift` 251-292), 카드 아래 `NativeThreadCard.Button`, 펫 말풍선 `BubbleActionButton`(`BubbleReveal.swift`), 가운데 창 `TodoDrawerButton`, 섬은 누르는 영역만(`IslandView.swift`).
- 가운데 창(`TodoDrawerView/Model.swift`): 폭 290, 질문 카드 = 스레드 하나(높이 52), 카드에 버튼 없음. 올리면 초록 ✓ 띠 → 5초 뒤 `sendText("확인")`(질문 연결 없음, HEJO-CARD-DONE), 아래에 "확인 보냄 · 되돌리기" 줄.
- 디스코드 문(`gate/discord.py` `_send_message` 568-572): 답 버튼을 `선택: 승인 / 거절` 글 줄로 붙임. `on_interaction`·`discord.ui`·`custom_id` 없음. 웹후크는 봇이 만든 것(`webhook()` 524-531, 애플리케이션 소유) → 누르는 버튼을 달 수 있다(Discord 공식 문서). Hermes 디스코드 어댑터는 자기 글에만 `discord.ui.View`를 쓰고 전역 `on_interaction`이 없다. custom_id는 `clarify:…`, `model_*`, 무작위 id.
- 디스코드 사장 확인: 짝 `pair{guild_id, user_id, tag}`(금고 `discord.json`, 문만 읽음)와 글쓴이를 비교(`discord.py` 264).
- 직원 쪽: 클릭 답은 지금처럼 "라벨 글 + `_hermes_button`"으로 받는다. 기본 버튼이 누름이 되어도 처리기들은 `text == 라벨` 또는 `_hermes_button` 일치로 같은 결과를 낸다(`app_results.py` 85-165, `vault_backup_approval.py` 261-266 등). 바꿀 코드 없음 [가정: TASK-04에서 확인]. → **TASK-04 1회차 반증(2026-11-28)**: 직원 쪽 소비 경로는 LLM 턴·`pre_gateway_dispatch` 사전 처리기·기록장 폴러 셋이고, 등록 보고 스레드(starter_plugins)는 사장 글을 모두 skip하고 기록장 폴링으로 처리해 취소 알림이 닿지 않는다. 경로별 조사 뒤 4.4 취소 알림 계약을 다시 정한다([verdict.md](verdict.md)).

## 2. 용어

- **질문:** `assess`가 질문으로 보는 직원 글 하나(1절 규칙 그대로). 한 글 = 한 질문. 직원이 여러 항목을 묻는 경우는 이미 team-kit이 글을 나눠 보낸다.
- **질문의 버튼:** 직원이 붙인 버튼이 있으면 그것. 없고 체크리스트도 없으면 **기본 4개**(승인·거절·의견·확인). 기본 버튼은 기록하지 않고 문이 계산하며 고정 id `std:approve`·`std:reject`·`std:comment`·`std:confirm`을 쓴다.
- **답:** 질문에 묶인 사장 글. 누름(라벨 글)과 의견(사장이 쓴 글)이 있다. 둘 다 `answer_to = 질문 id`를 가진다.
- **갈래:** 질문 하나 + 그 질문의 답 + 그 답 뒤 직원이 이어 쓴 글. 직원 글은 바로 앞 사장 글이 그 질문의 답이면 그 갈래에 들어가고, 다음 사장 글이나 다음 질문이 나오면 갈래가 끝난다(4.3).
- **전달:** 답을 직원(Hermes)에게 넘기는 일. 답 버튼은 클릭 처리기 + `receive`, 원래 버튼은 Hermes 해결기. **누르는 즉시** 한다(지금과 같음).
- **취소 시간:** 누른 뒤 사장이 다시 눌러 거둘 수 있는 시간. 화면 5초(`undo_seconds`), 문은 네트워크 여유를 더해 6초(`UNDO_GRACE_SECONDS`)까지 받는다. 기준 시각은 기록장의 답 글에 남긴다(`_meta.undo.until`).
- **취소 알림:** 취소 때 직원에게 보내는 글 이벤트. 직원이 이미 한 일은 되돌리지 못하며, 알림이 "그 답으로 시작한 일은 멈추고, 이미 한 일이 있으면 알려 달라"고 전한다.
- **버튼 모양 값:** 문이 버튼마다 붙이는 `role`·`icon`·`primary`·`accent`·`repeat`(4.2).

## 3. 요구와 수락 기준

**REQ-HB-01 버튼 규칙은 문 한 곳이 정하고, 앱·디스코드는 받은 값대로 그린다.**
- AC-01(정상): 직원이 `[[버튼: 승인 | 거절 | 의견 | 확인]]`을 붙인 글의 버튼은 차례대로 `role` approve·reject·comment·confirm, `icon` 4.2 표의 값, 첫 버튼만 `primary:true`, 승인만 `accent:"green"`, 나머지 `accent:"blue"`, `repeat:false`다.
- AC-02(묶음): 메모 묶음(`메모 | 메모+노션 | 확인`)은 모두 `accent:"blue"`(초록 없음). 결과 묶음(`확인 | 되돌리기`)은 되돌리기 `repeat:true`. 영상 묶음(`제작해 | 수정 | 취소`, `다운 | 수정 | 종결`)은 4.2 표의 아이콘, `accent:"blue"`. 표에 없는 라벨(예: 번호 버튼 `1`)은 아이콘 없음, `role:"other"`, `accent:"blue"`, 첫 버튼만 `primary`.
- AC-03(기본 4개): 버튼·체크리스트가 없는 질문(예: `reply_state:"asked"` 또는 승인 요청 문구만 있는 글)은 기록·이력 응답에서 기본 4개 버튼(고정 id)을 가진다. 질문이 아닌 직원 글과 사장 글은 버튼이 없다.
- AC-04(사본 없음): 출시 앱 빌드(`app/scripts/build.sh`)의 소스에서 `ReplyButtonPolicy`의 라벨 묶음·정규식·아이콘 대응이 쓰이지 않는다(옛 비교 시험용 `HEJO_LEGACY_REFERENCE` 안은 예외). 앱은 버튼의 `icon`·`primary`·`accent`·`repeat`만으로 그린다.
- AC-05(옛 값): 모양 값이 없는 버튼(옛 문)이 오면 앱은 회색 알약 + 첫 버튼 파랑으로 그리고 누름은 그대로 된다.

**REQ-HB-02 모든 답은 특정 질문 하나에 묶인다.**
- AC-06(정상): 어떤 질문의 어떤 버튼(직원 버튼·기본 버튼·원래 버튼)을 눌러도 앱이 보내는 것은 `click{msg_id, button_id}` 하나이고 `send`는 0번이다. 기록되는 사장 글은 `answer_to = msg_id`, 본문 = 라벨이다(원래 버튼은 4.4).
- AC-07(의견): 의견 버튼을 누르면 그 질문 아래 입력 줄이 열리고, 보내면 `click{msg_id, button_id:<의견 버튼>, text}` 하나가 간다. 기록되는 사장 글 본문은 `text`, `answer_to = msg_id`다. `text`는 1~4000자, 앞뒤 공백 제거 뒤 비면 `invalid_text`.
- AC-08(갈래 입력): 대화창에서 갈래를 고르면 입력창 위에 "↳ <질문 첫 줄 앞 30자> 갈래에 쓰기"가 뜨고, 보낸 글은 `click{msg_id, button_id:"std:comment", text}`가 된다. **`std:comment`는 모든 질문(직원 버튼 묶음·체크리스트 질문·의견 버튼이 없는 묶음 포함)에서 `text`와 함께일 때만 받는 숨은 의견 id**이며, 의견 버튼이 그 묶음에 없으면 버튼으로 그리지 않는다. 갈래를 풀면(✕·Esc) 지금처럼 `send`다.
- AC-09(거부): 질문이 아닌 글의 기본 id, 없는 버튼 id, 지워진 글, 다른 방의 글은 `button_expired`이고 기록·전달이 없다. `send`에 `answer_to`를 넣으면 지금처럼 거부한다(`test_answer_targets.py` 그대로).
- AC-10(판정): 기본 "확인"을 누르면 그 질문은 답한 질문이 된다(지금의 앱 로컬 `confirm:` 대신). 이미 있는 `confirm:` 값은 지금처럼 기다림에서 뺀다.

**REQ-HB-03 누르면 바로 보이고, 5초 안에 다시 누르면 취소된다.**
- AC-11(정상): 누르면 문이 즉시 사장 답을 기록하고 **바로 직원에게 전달**하며, 누른 클라이언트에 `click_ack{msg_id, button_id, answer_id, undo_seconds:5, undo_until}`을 보낸다. 모든 앱이 그 질문을 "답함"으로 본다.
- AC-12(취소): 취소 시간 안에 `retract{answer_id}`가 오면 문은 (1) 그 답에 `delete` 레코드를 쓰고, (2) 클릭 처리기가 질문을 `answered`로 바꿔 두었으면 `state{reply_state:"asked"}`로 되돌리고, (3) 같은 직원·스레드에 취소 알림 이벤트 하나를 보낸다(4.4). 질문은 다시 기다림이 된다(원래 버튼은 4.4 예외). 응답 `retract_ack{answer_id}`. 앱은 취소가 되면 "취소했어요 · 직원이 이미 처리했다면 되돌려지지 않아요" 풍선을 보인다.
- AC-13(늦은 취소): 취소 시간이 지난 `retract`, 같은 `answer_id`의 두 번째 `retract`, 사장 답이 아닌 id는 `retract_expired`이고 기록·알림이 없다.
- AC-14(재시작): 취소 시간 판정은 기록장의 `_meta.undo.until`로 하므로, 누른 직후 문이 재시작돼도 시간 안이면 취소된다. 재시작 때 문이 스스로 다시 전달하는 일은 없다(최대 한 번 전달).
- AC-14b(전달 확인 못 함): 문은 전달을 마치면 그 답 글에 `state{_meta.delivered}`를 쓴다. 기록 뒤 전달 표시 전에 문이 멈췄으면(전달됐는지 모름), 시작 뒤 그 답은 이력 `answer.delivery = "unknown"`으로 나온다(정상 = `"sent"`). **`unknown`은 새 전달 계약으로 만든 답(`_meta.undo`가 있는 사장 답)에만 붙는다.** `_meta.undo`가 없는 옛 답(이번 문 이전의 누름·옛 앱의 글)은 `delivery`를 내보내지 않으며(앱은 표시 없음), `redeliver`는 `already_sent`로 거부하고 직원 전달 0이다. 앱은 결과 알약 옆에 회색 "직원에게 갔는지 확인 못 했어요"와 [다시 보내기]를 보인다. [다시 보내기]를 누르면 먼저 확인 창("이미 갔다면 직원이 같은 답을 두 번 받을 수 있어요. 다시 보낼까요?" [다시 보내기]/[그만두기])을 보이고, 확인했을 때만 `redeliver{answer_id}` → 문이 같은 답을 한 번 전달하고 전달 표시를 쓴다(이미 `sent`면 `already_sent`, 지워진 답이면 `retract_expired`). 사장이 누르지 않으면 아무것도 보내지 않는다. 취소는 시간 안이면 그대로 된다(취소 알림은 "갔을 수도 있는 답" 기준으로 보낸다).
- AC-15(동시): 같은 질문을 두 클라이언트가 거의 동시에 누르면 먼저 기록된 하나만 답이 되고 나중 것은 `button_expired`(이미 답함). 단, 결과 묶음 되돌리기처럼 `repeat:true` 버튼은 답한 뒤에도 누를 수 있다. 취소된 질문은 다시 누를 수 있다.
- AC-16b(취소 응답을 못 받음·실패): `retract`에 `retract_expired`·`invalid_frame`이 오면 앱은 답한 상태로 두고 "지금은 취소할 수 없어요" 풍선을 보인다. 응답 전에 연결이 끊기면 실패로 확정하지 않는다. 그 줄은 "확인 중"(파이 멈춤, 회색)으로 두고, 다시 연결된 뒤 문 이력의 그 질문 상태로 맞춘다. (가) 요청이 문에 닿기 전 끊김: 이력에 답이 남아 있음 → 답함 + "취소되지 않았어요" 풍선, `undo_until`이 아직 남았으면 파이를 남은 시간으로 다시 보여 다시 누를 수 있다. (나) 문이 처리한 뒤 응답만 잃음: 이력에 답이 없음(지워짐) → 기다림 + "취소했어요" 풍선. 맞출 때는 질문 상태가 아니라 **취소한 `answer_id`로** 판단한다: 이력에 그 id가 없으면 "취소했어요", 있으면 "취소되지 않았어요". 그 사이 다른 창이 같은 질문에 새 답 B를 했으면 줄은 B를 현재 답(결과 알약·B의 남은 파이)으로 그리고 A의 결과 풍선과 따로 보인다. `retract`는 언제나 `answer_id` 하나만 대상으로 하므로 A에 대한 요청이 B를 지우지 않는다(문은 A가 이미 지워졌으면 `retract_expired`). 앱은 자동으로 `retract`를 다시 보내지 않는다. 누름(`click`) 뒤 `click_ack`를 잃은 경우도 다시 연결 뒤 이력의 `answer`(`answer_id`·`undo_until`)로 같은 줄을 맞춘다. 모아서 보내기도 줄마다 같다.
- AC-16(앱): 누른 동그라미/알약이 초록(메모 묶음은 파랑)으로 채워졌다가 5초 동안 파이처럼 줄어든다. 그 사이 다시 누르면 `retract`를 보내고 원래 버튼으로 돌아간다. 5초 뒤 결과 알약이 된다. 글자: 승인 "승인함", 거절 "거절함", 확인 "확인함", 의견 "의견 보냄", 그 밖은 라벨 그대로. 색: 승인함 초록, 메모 묶음 파랑, 나머지 회색. 결과 알약 글자는 문이 정한다(이력 `answer.result`). 따로 "되돌리기" 줄은 없다.

**REQ-HB-04 대화창은 질문마다 작은 갈래로 보인다.**
- AC-17: 이력 응답의 글마다 `branch`(속한 질문 id 또는 없음)가 있고, 앱은 같은 `branch`의 사장 답·직원 뒤이은 글을 그 질문 바로 아래 들여 쓴 작은 갈래로 그린다. 갈래 밖 글은 지금처럼 그린다.
- AC-18: 질문 글에는 그 질문의 버튼 줄이 붙는다(기다림이 아닌 질문은 결과 알약). 화면 어디에도 질문 번호를 넣지 않는다.
- AC-19(경계): 질문이 하나뿐인 스레드도 같은 규칙. 사장이 갈래 없이 쓴 글(`answer_to` 없음)은 지금처럼 앞 질문 전부의 답이며 갈래에 넣지 않는다.

**REQ-HB-05 가운데 창(처리할 일)은 스레드 카드 안에 질문 줄을 보인다.**
- AC-20: 답 요청 카드 하나 = 스레드 하나. 카드 안에 아직 안 끝난 질문 중 앞의 최대 3개를 한 줄씩(더 있으면 "질문 N개 더" 줄, 누르면 나머지를 읽어 같은 모양으로 펼침)(질문 첫 줄 한 줄 말줄임) + 오른쪽 작은 동그라미 버튼(아이콘만, 올리면 이름 풍선). 줄 왼쪽 막대: 기본 회색, 고른 줄 파랑, 답한 줄 초록. 반투명 채우기 없음.
- AC-21: 카드 머리에 진행 대시와 "N개 남음". 답한 줄은 "▸ 답한 질문 N개"로 접힌다. 모든 질문을 답한 카드는 초록 한 줄로 접혔다가 목록에서 빠진다. 번호 없음.
- AC-22: 동그라미 누름은 AC-11·16과 같다(파이 취소). 의견 동그라미는 그 줄 아래 입력 줄을 연다(AC-07). 질문 카드의 ✓ 띠·"확인 보냄 · 되돌리기" 줄은 없어진다. 마감·알림 카드의 동작은 그대로다(모양만 공용 부품).

**REQ-HB-06 여러 질문을 골라 한 번에 보낼 수 있다(모아서 보내기).**
- AC-23: 가운데 창 머리의 "모아서 보내기"를 켜면 누른 답이 바로 가지 않고 그 줄에 골라진 채(막대 파랑 + 고른 동그라미 채움) 표시된다. 질문마다 다른 답을 고를 수 있고, 같은 줄을 다시 누르면 고름이 풀린다. 의견은 입력 줄의 글을 고름으로 둔다.
- AC-24: 아래 막대 "N개 정함 · 승인 a · 거절 b · 확인 c · 의견 d · 한 번에 보내기"(0인 항목은 뺌). 보내면 고른 순서대로 `click`을 보내고, 막대 하나가 5초 파이를 보이며 그 사이 누르면 받은 `answer_id`마다 `retract`를 보낸다. 끄면 고름은 사라진다(아무것도 보내지 않음).
- AC-25(실패): 몇 개가 `button_expired`면 그 줄만 원래대로 돌아가고 이유 풍선을 보이며 나머지는 보낸다.

**REQ-HB-07 공용 버튼 부품 하나로 모든 버튼을 그린다.**
- AC-26: 대화창 답 버튼, 체크리스트 칸·작성·건너뛰기, 카드 아래(링크·복사·분기·삭제, 삭제는 빨강), 펫 말풍선 동작, 알림 말풍선(링크 열기·일정 보기·나중에 알려줘), 가운데 창 머리·카드 동그라미, 멈춤 버튼이 같은 부품(`HejoButton`, 모양: 알약·동그라미·글자)이다. 섬은 누르는 영역 대신 같은 부품의 알약 모양만 쓴다(동작 추가 없음).
- AC-27(모양, 시안 31 B + 승인 올림 C, `mockups/window-buttons.png`): 평소 = 회색 유리 알약(1px 옅은 흰 안쪽 테두리) + 주된 버튼만 파랑 채움. 주된 버튼이 아닌 버튼에 올리면 그 버튼이 파랑 채움이 되고, 주된 버튼은 채움을 잃고 **회색 바탕 + 1px 파란 안쪽 테두리 + 파란 아이콘**으로 남는다. `accent:"green"` 버튼에 올리면 그 버튼이 초록 채움. 채움 버튼 아래에는 채움색의 부드러운 그림자(지금 시안 값: 흐림 14~16pt, 불투명 35~45%)만 있고, **테두리 발광은 없다**(시안 32 "테두리가 빛남"은 사장이 31을 골라 기각, brainstorm 대안). 마우스가 나가면 평소 상태로 돌아간다. 누를 수 없으면 흐림. 다크·라이트 모두. 키보드 포커스 고리·손쉬운 사용 이름(라벨) 유지.
- AC-28(회귀): 각 자리의 기존 동작(링크 열기·복사·분기·삭제 두 번 누름·말풍선 동작·체크리스트 보내기 글)은 그대로다.

**REQ-HB-08 디스코드에서도 질문마다 진짜 버튼을 누른다(짝지은 사장만).**
- AC-29(그리기): 기다림 질문 글은 디스코드 마지막 통에 버튼 한 줄(최대 5개, 승인만 파랑 `primary`, 나머지 회색, 라벨 앞 아이콘 글자 ○ ✕ ✎ ✓)을 단다. `선택: …` 글 줄은 없어진다. 원래 버튼(승인 요청 등)도 같은 방식이다(지금의 "hejo 앱에서 눌러 주세요" 줄 대신).
- AC-30(누름): 짝지은 사장(현재 짝 표지의 `guild_id`·`user_id`)이 누르면 3초 안에 응답(지연 응답)하고, 문은 앱 누름과 같은 `click`을 처리한다. 사장에게만 보이는 답 "보냈어요"와 [취소] 버튼(취소 시간 동안)이 뜬다. [취소]는 `retract`와 같다.
- AC-31(결과): 답이 생기면(어느 창에서 눌렀든) 그 질문 디스코드 글의 버튼 줄이 사라지고 본문 끝에 결과 줄(`○ 승인함 · hejo에서` 또는 `· 디스코드에서`)이 붙는다. 취소되면 버튼 줄이 돌아온다. 버튼 답(라벨만 있는 사장 글)은 디스코드에 따로 사장 글로 올리지 않는다. 의견 글은 지금처럼 사장 글로 올린다.
- AC-32(의견): 디스코드 의견 버튼은 입력 창(모달, 한 칸 1~4000자)을 연다. 보내면 AC-07 의견과 같다.
- AC-33(남): 짝지은 사장이 아닌 사람, 다른 서버, 짝이 바뀐 뒤의 옛 글 버튼은 본인만 보이는 "사장만 누를 수 있어요"(옛 짝이면 "다시 연결한 뒤에는 hejo에서 눌러 주세요")만 보이고 기록·전달이 없다.
- AC-34(남의 버튼): `hejo:`로 시작하지 않는 누름(Hermes의 승인·고르기·모델 버튼 등)은 문이 응답하지도 막지도 않는다.
- AC-35(실패): 디스코드 호출 실패는 로그 한 줄(종류 이름만), 기록장·앱에 영향 없음. 문이 꺼져 있던 동안 눌린 버튼은 디스코드 "상호작용 실패"로 남고 기록이 없다.

**REQ-HB-09 서버 문에 적용한다.**
- AC-36: 운영 문 줄에 TASK-01·03의 문·안내판 변경을 옮겨 같은 문 시험이 통과한다(사장 이름표 한 줄 차이 유지).
- AC-37: 서버 설치·재시작 1회 뒤 문 시작 로그에 오류 없음, 디스코드 연결 유지, 기존 대화 이력 응답이 옛 앱(0.2.10)과 새 앱 모두에서 열린다. 실패하면 롤백(5.3).
- AC-38(사장 관측): 새 앱과 디스코드에서 질문 하나에 승인 → 5초 안 취소 → 다시 승인, 모아서 보내기 2개, 디스코드 승인·의견을 해 보고 직원이 각 답을 맞는 질문의 답으로 받는다.

### NFR
- NFR-HB-01: 누름 → `click_ack` 300ms 안(로컬). 디스코드 상호작용은 3초 안 1차 응답.
- NFR-HB-02: 로그·오류 응답에 글 본문·디스코드 사용자 id 없음. 시험은 가짜 id만.
- NFR-HB-03: 가운데 창 폭 290에서 질문 줄 글자·동그라미 4개가 겹치지 않는다(최소 줄 높이 30, 동그라미 22).

## 4. 설계

### 4.1 자료 흐름

```
직원 글(질문) ─ 문 기록 ─ 기록장 message(buttons?) ─┐
                                                   ├─ 문 reply_rules: 모양 값 + 기본 4개 → message 프레임·이력 응답
앱/디스코드 누름 ─ click{msg_id, button_id, text?} ─ 문
   문: 검사 → 기록장 message(owner, answer_to, _meta.undo) → 즉시 전달(클릭 처리기 + receive / 원래 버튼 해결기) → click_ack → 방송
       └─ 6초 안 retract{answer_id} → 기록장 delete (+ state asked) → 직원에게 취소 알림 → retract_ack → 방송(기다림 복귀)
디스코드 문: 기록장 레코드(답·취소) → 그 질문 디스코드 글 고침(버튼 줄 ↔ 결과 줄)
```

판정 원본은 기록장과 문 `assess`(+ 4.3 갈래 계산) 하나다. 앱·디스코드는 판정하지 않는다.

### 4.2 버튼 규칙(`gate/reply_rules.py`)과 규격

라벨 → 모양 값(라벨은 `:emoji:` 접두를 뗀 단어로 비교, 지금 앱 `ReplyButtonPolicy.word`와 같은 규칙):

| 라벨 | role | icon(SF Symbols 이름) | 디스코드 글자 |
|---|---|---|---|
| 승인 | approve | `circle` | ○ |
| 거절 | reject | `xmark` | ✕ |
| 의견 | comment | `pencil` | ✎ |
| 확인 | confirm | `checkmark` | ✓ |
| 메모 | other | `note.text` | ✎ |
| 메모+노션 | other | `doc.on.doc` | ✎ |
| 되돌리기 | undo | `arrow.uturn.backward` | ↶ |
| 제작해 | approve | `play` | ▶ |
| 다운 | approve | `arrow.down` | ↓ |
| 수정 | other | `pencil` | ✎ |
| 취소·종결 | reject | `xmark` | ✕ |
| 그 밖 | other | 없음 | 없음 |

- `primary`: 첫 버튼만 참. `accent`: 승인 라벨(표준·원래 버튼)만 `green`, 나머지 `blue`. 메모 묶음(라벨에 메모가 있는 묶음)은 전부 `blue`. `repeat`: 되돌리기만 참.
- 의견 role은 `의견` 라벨 하나뿐이다. 숨은 의견 id `std:comment`(AC-08)는 모든 질문에 유효하고 `text` 필수이며, 기록·전달은 의견 버튼과 같다(`_hermes_button.label = "의견"`, `comment:true`). 앱·디스코드는 의견을 누르면 입력을 받아 `text`와 함께 누른다(빈 글 불가). 영상 묶음의 `수정`은 지금처럼 라벨만 보낸다(직원 처리기가 `text == "수정"`으로 받으므로 바꾸지 않음).
- 문은 버튼 목록을 기록하던 곳(`_buttons`, 원래 버튼 `native_metadata`)과 이력 응답에서 모양 값을 붙인다. 기록장에 이미 있는 옛 버튼에도 읽을 때 붙인다(기록은 다시 쓰지 않는다). 기본 4개도 읽을 때 붙인다.
- 직원이 허용 안 된 묶음을 보내는 것은 team-kit이 이미 막는다. 문은 묶음 허용을 다시 판정하지 않는다(앱의 `pressable` 정규식은 사본이므로 지운다).

규격 변경(모두 선택 필드, 옛 클라이언트 호환):
- wire `button`: `role`(enum approve·reject·comment·confirm·undo·other), `icon`(문자열 ≤40), `primary`(bool), `accent`(enum blue·green), `repeat`(bool). 기본 버튼 id 패턴 `std:(approve|reject|comment|confirm)`.
- wire 클라이언트 `click`: `text`(문자열 1~4000) 추가. 새 클라이언트 프레임 `retract{answer_id}`.
- wire 클라이언트 프레임 `redeliver{answer_id}`, 서버 오류 코드 `already_sent`.
- wire 서버 프레임 `click_ack{msg_id, button_id, answer_id, undo_seconds, undo_until}`, `retract_ack{answer_id}`. 오류 코드 `retract_expired`, `invalid_text` 추가.
- wire `message`: 사장 답 글에 `undo_until`(선택, 취소 가능한 마지막 시각).
- history 글 줄: `branch`(질문 id 또는 null). 질문 글: `answer{answer_id, label, role, result, text?, at, undo_until?, delivery}`(`delivery` = `sent`·`unknown`)(`result` = AC-16 결과 글자) 또는 null, `buttons`(모양 값·기본 4개 포함).
- history `notices`(sidebar) 질문 행에는 **크기가 정해진 미리보기만** 둔다: `asksPreview[{msg_id, text, buttons, answer:null}]` = 안 끝난 질문 중 스레드 순서로 앞의 **최대 3개**, `asksWaiting`(안 끝난 질문 수), `asksAnswered`(답한 질문 수). `text`는 C0 제어 문자(탭 제외)를 지운 첫 줄 앞 80 글자 묶음이면서 `…`를 포함해 **JSON으로 인코딩한 뒤**(`encoded()`, 이스케이프 포함) 240바이트 이하(넘으면 글자 묶음 단위로 더 자르고 `…`). 이 작업에서 질문 행의 기존 `preview`에도 같은 방식(제어 문자 제거, JSON 인코딩 뒤 바이트)으로 `…` 포함 900바이트 상한을 더한다(글자 묶음 300개 규칙은 그대로, 결합 문자가 많은 경우만 더 짧아짐). 버튼은 질문의 버튼이며 문이 읽을 때 **최대 5개**로 강제한다(원래 버튼 고르기는 개수 제한이 없으므로, 5개를 넘으면 선택지 앞 4개 + clarify의 "기타" 버튼을 남기고 나머지는 대화에서 고르게 둔다. 이 5개 상한은 `notices`의 `asksPreview`와 `asks` 행에만 적용하고, `messages` 이력·wire `message`의 버튼은 전체를 그대로 준다. 라벨은 30자, 제어 문자 제거). 그래서 한 행의 크기는 질문 수와 무관하게 위쪽이 정해진다.
- 새 history 조회 `asks`: 질의 모양은 `messages`와 같다(`target{room, thread}` + 필수 `scope`, 방 권한은 `allowed`로 검사, `cursor?`, `limit?`). 규격 `kind` 목록과 `allOf` 규칙에 `asks`를 더한다. 한 스레드의 질문 전체를 스레드 순서로, 질문 하나 = 행 하나로 준다: `{id(= 질문 msg_id), msg_id, text, buttons, answer}`. 행의 `text`·`answer.text`(의견·일반 답)·버튼은 미리보기와 같은 규칙(제어 문자 제거, JSON 인코딩 뒤 `…` 포함 240바이트, 버튼 최대 5개)이다. 전문은 `messages`로 읽는다. 그래서 행 하나는 JSON 기준 6.5KB 이하이고 50행 페이지가 `PAGE_BYTES` 아래다. 기존 `HistorySession.rows`의 커서·스냅숏·`PAGE_BYTES` 규칙을 그대로 쓴다(limit 1~50, 기본 50). 6판의 한 행 `asks` 목록은 질문이 많으면 `PAGE_BYTES`(512 KiB)를 넘어 413이 났다(TASK-01 재현: 질문 774개 549,057바이트, limit=1에서도 413).
- 크기 보장 전제: 직원 id(speaker, 행에서 speaker·group·title로 최대 3번 쓰임)는 운영자 명부 값으로 200자 이하라고 가정한다(기존 필드, 이번 작업이 만든 위험 아님). 이 가정에서 최악 `notices` 50행은 약 442KB(독립 검토 실측)다.
- 크기 보장: `notices` 한 페이지(50행)를 모두 최대 미리보기(질문 3개 × 라벨 30자 버튼 5개 × 240바이트 글)로 채워도 `PAGE_BYTES` 아래여야 한다(AT-HB-14b).
- 안내판 sha256 고정 시험(`test_slack_move_gate.py` 66)의 값을 새 값으로 바꾼다(규격 변경의 정해진 절차, 바꾼 이유를 시험 주석에).
- `welcome.history.version`은 1 그대로(더해진 선택 필드만).

### 4.3 갈래 계산(`history_queries.py`)

스레드 글을 차례로 보며(생각 글 제외, `assess`와 같은 목록):
1. 질문 글: `branch = null`(갈래의 머리). 질문은 다른 질문의 갈래에 들어가지 않는다.
2. 사장 글: `answer_to = Q`면 `branch = Q`, "현재 갈래 = Q". 아니면 `branch = null`, "현재 갈래 = 없음".
3. 질문이 아닌 직원 글: `branch = 현재 갈래`.
4. 질문 글을 만나면 "현재 갈래 = 없음".

질문의 `answer` = `assess`의 그 질문 답(첫 목표 답 또는 일반 답)이 목표 답일 때 그 글. 일반 답(갈래 없이 쓴 글)이면 `answer{label: null, text: 앞 30자}`. 지워진 답은 없는 것과 같다(취소 = 기다림 복귀).

### 4.4 누름·취소(`adapter.py`)

- `click` 검사 순서: 글 있음 → 질문의 버튼(기록된 버튼, 기본 id, 또는 모든 질문의 숨은 `std:comment`) → 의견 role이면 `text` 필요, 아니면 `text` 거부 → 이미 살아 있는 답이 있고 `repeat` 아님이면 `button_expired`. 이 검사와 기록은 질문 id별 잠금 안에서 한다(AC-15).
- 기록: 사장 `message{text: 라벨 또는 text, answer_to, …}`, `_meta.undo{until, button_id, kind, label}`. 원래 버튼(승인 요청·고르기·슬래시)도 같은 사장 답 글을 남긴다(지금은 직원 글 고침만 남김 — 이번에 답 글이 하나 더 생긴다).
- 전달: 기록 직후 지금의 클릭 처리 순서 그대로(답 버튼: 클릭 처리기 → `receive(answer_to, raw._hermes_button)`; 원래 버튼: 해결기 → 직원 글 고침). `receive`가 기록장에 사장 글을 또 쓰지 않게 이미 쓴 답 글 id를 쓴다(직원에게 가는 `MessageEvent`는 지금과 같은 모양). 의견은 `MessageEvent.text = 사장이 쓴 글`, `raw._hermes_button = {label:"의견", message_id, message_text, comment:true}`(team-kit이 누른 질문 맥락 줄을 붙이는 기존 경로를 그대로 탄다). 원래 버튼 해결 실패는 지금처럼 `button_expired`를 그 클라이언트에 알리고 답 글을 지운다(`delete`).
- 전달 표시: 전달을 마치면(답 버튼은 `receive`의 Hermes 넘김 뒤, 원래 버튼은 해결기 뒤) `state{msg_id: 답 id, _meta.delivered: 시각}`. 시작 때 다시 전달하지 않는다(AC-14b). `redeliver{answer_id}`는 `_meta.undo`가 있고 전달 표시가 없고 지워지지 않은 사장 답에만 한 번 전달한다(질문 id별 잠금 안). 그 밖의 사장 답은 `already_sent`(옛 답 포함), 지워진 답은 `retract_expired`. 원래 버튼 답의 `redeliver`는 해결기를 다시 부르고, 재시작으로 Hermes 쪽 요청이 사라져 실패하면 `button_expired`를 돌려주고 답을 `delivery:"unknown"`으로 둔다.
- `retract{answer_id}`: 그 id가 사장 답 글이고, 지워지지 않았고, 지금 ≤ `_meta.undo.until`이면:
  1. `delete` 레코드(사장 글 지우기는 이 경로로만 열린다. `delete_message`의 직원 글 제한은 그대로).
  2. 질문의 `reply_state`가 이 답 뒤에 `answered`가 됐으면 `state{reply_state:"asked"}`.
  3. 취소 알림 이벤트: 같은 직원·스레드로 `MessageEvent.text` = **고정 문구** `"[답 취소] 사장이 방금 이 질문에 보낸 답을 취소했어요. 그 답으로 시작한 일은 멈춰 주세요. 이미 처리된 일은 되돌리지 말고, 무엇이 처리됐는지 사장에게 알려 주세요."`. 원래 답의 라벨·의견 글을 본문에 인용하지 않는다(TASK-04: 인용된 글자가 자동 처리기에서 새 명령으로 해석됨, verdict 2회차). `raw_message = {"_hermes_retract": {message_id: 질문 id, answer_id, label}}`. 이 알림은 기록장에 사장 글로 남기지 않는다(질문의 새 답으로 판정되지 않게).
     - 직원 쪽 계약(team-kit, 4.9): `_hermes_retract`가 있는 이벤트는 모든 `pre_gateway_dispatch` 처리기가 건드리지 않고 통과시켜 직원 대화(LLM 턴)로만 간다. 진행 중 턴은 Hermes 기본(interrupt, 하위 작업·압축 중이면 queue) 그대로다(TASK-04 보고, 본체 읽기).
     - 원래 답을 사전 처리기가 가져간 스레드(proposal·app_results·link·conflict·report_review·starter·org)에서는 직원 대화가 원래 답을 본 적이 없이 알림만 받는다. 이 경우를 받아들인다(사장 결정 범위). 문구가 "되돌리지 말고 알려 달라"로 제한하므로 롤백 도구를 부르지 않게 한다.
     - 기록장 폴러(org_review·starter_plugins)는 알림을 보지 않는다. 폴링 전에 취소하면 답이 기록장에서 사라져 결정이 생기지 않고(온전한 취소), 폴링 뒤면 결정이 남는다. 즉시 실행 처리기(app_results·proposal_decisions·link_decisions·conflict_decisions·report_review)의 결정도 남는다. 이는 사장 결정("이미 한 일은 되돌리지 못함")의 범위다.
  4. 원래 버튼 예외: Hermes 해결은 되돌릴 수 없고 직원 글의 버튼은 이미 지워졌으므로, 1·3만 하고 질문은 기다림으로 돌아가지 않는다(화면은 지금처럼 직원 글에 고쳐 붙은 결정 문구만 보인다).
- 같은 질문 동시 누름·취소는 질문 id별 잠금 안에서 처리한다(AC-15).
- 브로드캐스트: 답 글(`message`), 취소(`delete`·`state`)는 지금 기록장 방송과 같다.

### 4.5 앱

- 공용 부품 `HejoButton: NSButton`(새 파일 하나): 모양(알약·동그라미·글자), 강조(`primary`·`accent`·위험), 상태(보통·올림·누름·흐림·파이 남은 비율·결과). 마우스 올림 추적은 부품이 하고, 한 줄 안의 "파랑 옮겨감"은 줄 컨테이너가 이웃 버튼의 올림 상태를 끈다.
- 대화창: 버튼 없는 질문도 문이 준 기본 버튼으로 그린다(앱이 라벨을 지어내지 않음). 모든 누름 → `controller.click(msg_id, button_id, text?)`. 기본 확인의 `model.confirm` 쓰기와 승인·거절 `sendText` 경로를 지운다. 갈래 그리기(AC-17), 입력창 갈래 표시(AC-08).
- 가운데 창: 카드는 `asksPreview` 줄(최대 3개)을 바로 그리고, "N개 남음"은 `asksWaiting`, "▸ 답한 질문 N개"는 `asksAnswered`로 쓴다. `asksWaiting` > 3이면 미리보기 아래에 "질문 N개 더" 줄을 둔다. 그 줄을 누르거나, 답한 질문 접기를 펴거나, 그 카드에서 모아서 보내기를 켜면 그때 `asks` 조회의 **첫 페이지 한 번**을 읽어 줄을 채운다(다음 페이지는 목록 끝까지 스크롤할 때). 맞추기: 펼친 줄은 `click_ack`·`retract_ack`로 그 자리에서 고치고, 그 스레드의 `notices` 행 `revision`이 바뀌면 펼친 목록을 첫 페이지부터 다시 읽는다. `asks` 조회가 409 `cursor_expired`나 503 `unavailable`이면 첫 페이지부터 한 번 다시 읽고, 또 실패하면 미리보기만 두고 "질문 N개 더" 줄을 다시 누를 수 있게 둔다. 미리보기와 개수는 `notices` 갱신으로 맞춘다. 카드마다 줄마다 막대·동그라미·의견 입력 줄, 진행 대시, 접기. 질문 카드의 ✓ 띠·닫기 5초 대기(`closeUndoSeconds`) 경로를 지운다(마감 카드의 닫기·알림 카드 읽음은 유지). 높이 가변.
- 모아서 보내기: 가운데 창 머리 토글. 고름은 앱 메모리에만(창을 닫으면 사라짐).
- 취소 시간 표시: `click_ack.undo_until`/`undo_seconds`로 파이. 다른 앱 창에서도 `undo_until`이 남은 답은 남은 시간 파이로 보인다.
- 앱 버전 0.2.11 / 빌드 13.

### 4.6 디스코드 문

- 렌더: 기다림 질문(이력 `assess`의 질문, 답 없음)이면 마지막 본문 통에 `discord.ui.View`(시간 제한 없음, 저장 없이 매번 만든 버튼 줄). custom_id = `hejo:<짝 표지 8자>:<msg_id>:<button_id>`(≤100자, 넘으면 버튼 대신 지금의 글 줄 + "hejo 앱에서 눌러 주세요").
- 전역 상호작용 듣기: `attach_discord`에서 `on_interaction` 하나를 더한다(멱등 표시는 지금 `on_message`와 같은 방식). `hejo:`가 아니면 즉시 돌아온다(AC-34). 짝 확인 → `defer`(3초 안) → 문 `click`(디스코드 출처 표시) → 본인만 보이는 후속 답 + [취소] 버튼(`hejo:<tag>:x:<answer_id>`).
- 의견: 의견 role 버튼은 `defer` 대신 모달을 바로 연다(모달은 1차 응답이어야 함). 모달 제출 → `click(text)`.
- 결과 고침: 기록장의 사장 답(`answer_to` 있음)·그 답의 `delete`·질문 상태 변화 → 그 질문의 디스코드 글을 다시 렌더해 고친다(HEJO-DISCORD-FOLLOW의 고침 경로와 정착 규칙을 그대로 쓴다). 버튼 답 사장 글은 발신 대기열에 넣지 않는다.
- 사장 확인은 문이 이미 읽는 짝 값만 쓴다(금고 새로 읽기·쓰기 없음).

### 4.7 기존 경로 판정

| 기존 경로 | 판정 | 이유 |
|---|---|---|
| 앱 `ReplyButtonPolicy`(standard·mail·contexts·allowed·script·pressable·symbol·split) | 문으로 옮기고 출시 경로에서 지움. `split`(할 일 머리 뒤 버튼 위치)은 갈래 그리기로 대체 | 두 번째 원본 |
| 앱 기본 승인·거절 `sendText` | 지움 → `click` | 질문 연결 없음(헷갈림 원인) |
| 앱 기본 확인 `model.confirm`(회원 상태 `confirm:` 쓰기) | 쓰기 지움, 읽기는 문 `assess`에 유지 | 답 기록으로 대체, 옛 값 존중 |
| HEJO-CARD-DONE 질문 카드 ✓ 띠·닫기 5초 대기·되돌리기 줄 | 지움 → 질문 줄 동그라미 + 파이 | 사장 결정(따로 줄 없음) |
| 체크리스트 보내기(`선택: …` 글) | 유지(모양만 공용 부품) | 이번 범위 밖, 직원 쪽 처리 그대로 |
| 디스코드 `선택: …` 글 줄, "hejo 앱에서 눌러 주세요" 줄 | 버튼으로 대체(custom_id가 너무 길 때만 남김) | |
| 답 클릭의 바로 전달 | 유지(사장 결정) + 취소 때 취소 알림 | 사장 결정: 먼저 보내고 되돌리기 |
| `FileChip` 답 단어 그리기, `NativeThreadCard.Button`·`BubbleActionButton`·`TodoDrawerButton` 모양 | `HejoButton`으로 대체(동작 유지) | 공용 부품 |

### 4.9 직원 쪽 공통 검사(team-kit)

- TASK-04 조사(`verdict.md` 2회차): 사장 답의 직원 쪽 소비 경로는 LLM 턴, `pre_gateway_dispatch` 사전 처리기(10곳, 바로 실행하거나 skip), 기록장 폴러다. 처리기 중 link_decisions·conflict_decisions는 취소 알림을 skip하고 안내 답을 보내며, 인용 글을 명령으로 해석했다.
- 변경: team-kit 공용 라이브러리에 `_hermes_retract`(`raw_message`의 키)를 알아보는 함수 하나를 둔다. **처리 함수 목록**은 운영 저장소 `hermes/` 전체에서 `grep -rn "pre_gateway_dispatch" hermes --include='*.py' --include='*.yaml' --exclude=config.yaml --exclude-dir=tests`로 찾은 등록 줄을, 실제 경로(realpath) 기준으로 중복을 뺀 **실제 함수** 단위로 적는다. 5판 시점 확인분: team-kit `__init__.py`의 `dispatcher.capture`·org_review·starter_plugins·report_review(`reviews.dispatch`)·`handler.dispatch`·opinion, `hermes_governance` app_results·proposal_decisions(`register()` 안 지역 `hook`이 부르는 공유 `dispatch`), `hermes_execution` link_decisions·conflict_decisions·video_job, team-delegation(선언·등록 확인), 프로필 플러그인 instagram-dm `_human_turn_notes`·`_approval_in_dm_thread`(hejo를 직접 다루고 사장 글을 rewrite함).
- **통과**의 뜻: 그 처리 함수의 첫 줄에서 `None`을 돌려주고 부수효과(상태 저장·결정 호출·안내 답·메모리에 이벤트 담기·rewrite)가 0이다. 모든 처리 함수가 이렇게 하므로 등록 순서와 무관하다. 지역 `hook`으로 여러 번 등록되는 경우 검사는 공유 함수 맨 앞에 한 번 둔다. 그 밖의 동작은 바꾸지 않는다.
- 폴러·즉시 실행 결정의 되돌리기는 하지 않는다(사장 결정: 큰 수정 대신 작은 수정).
- 반영 방향: 운영 저장소의 `hermes/`는 실행 원본 `~/.hermes`를 `./sync`로 **모은 사본**이다(운영 `AGENTS.md` "설정을 고칠 때"). 그래서 TASK-07은 확인용 worktree에서 후보를 만들고 시험·`./airport-check`까지만 한다. 실행 원본 교체는 TASK-06에서 선례(HEJO-REF-PHOTO handoff-task05 (1)~(8)) 절차로 한다: 실행본 파일별 sha256 = TASK-07 기준 → 후보 파일 교체(임시 파일 + 이름 바꾸기, **realpath 실제 파일에만** — 링크 경로에 하지 않는다) → `hermes-plugin-store --check`(실행 원본 `bin`) → 문 설치와 같은 재시작 1회 → 운영 저장소 main에서 `./sync` → `./airport-check` → `git commit --only <바뀐 미러 경로 + 운영 문서>`.

### 4.8 대안

- 취소 알림의 직원 쪽 처리(2026-11-28 사장 선택): (가) **team-kit 작은 수정 — 공통 검사로 자동 처리기가 알림을 건드리지 않음**(채택). (나) team-kit 안 고침, 고정 문구만 — 일부 스레드에서 안내 답·미도달(기각). (다) 처리기마다 되돌리기 — 10곳 이상 큰 작업(기각).
- 취소 방식: (가) **바로 전하고, 취소하면 답 기록을 지우고 직원에게 취소 알림** — 사장 선택(2026-11-27 "모두 먼저 보내기"). 직원이 5초 안에 이미 한 일(메일 발송·명령 실행 등)은 되돌리지 못하고 알림으로만 알린다는 한계를 사장에게 알린 뒤 고름. (나) 문이 6초 잡아 두었다 전함 — 1판 초안, 사장 선택으로 기각. (다) 일부만 잡아 둠(섞기) — 기각. (라) 앱이 5초 기다렸다 보냄 — 사장이 이미 기각.
- 질문 단위: 한 글 안의 여러 질문을 문이 쪼개기 — 직원 글 구조를 문이 추측해야 해 기각. team-kit의 `[[글 나누기]]`(이미 있음)로 한 글 = 한 질문.
- 의견·갈래 입력: `send`에 `answer_to` 허용 — 위조 방지 계약을 깨므로 기각. `click`에 `text`를 더함(질문의 실제 의견 버튼으로만 가능).
- 디스코드 사장 확인: Hermes 허용 목록 재사용 — 사장 결정은 "짝지은 사장만"이라 기각.
- 버튼 답 디스코드 사장 글: 따로 올림 — 질문 줄이 결과로 바뀌므로 중복이라 기각.

## 5. 운영 적용

### 5.1 대상
- 서버 문 공용 릴리스(현재 HEJO-DISCORD-FOLLOW 적용 결과)를 이 작업 운영 줄 커밋으로 교체.
- 실행 원본 `~/.hermes`의 team-kit·instagram-dm(그리고 목록에 든 그 밖의 처리 파일)을 TASK-07 후보 파일로 교체(4.9 반영 방향).
- 앱 0.2.11은 사장이 게시·설치(지금 방식).

### 5.2 재시작
- 문 설치 + 직원 쪽 실행본 교체를 묶어 재시작 1회. 사전 확인은 HEJO-DISCORD-FOLLOW TASK-03(유휴, 직전 시작 뒤 300초 초과, 링크 대상)과 HEJO-REF-PHOTO handoff-task05 (1)·31행(실행본 해시 = TASK-07 기준, 이 작업 밖 실행본 변경 0, `config.yaml`·plist 수정 시각이 현재 시작보다 앞섬)을 모두 따른다.

### 5.3 롤백
- 문: 이전 릴리스로 링크 → `hejo-install`. 직원 쪽: 교체 전 보관한 실행본 파일로 되돌림(파일별 sha256 = 적용 전, 새 파일과 그 `__pycache__` 삭제). 둘을 묶어 재시작 1회(추가 허가). 롤백 연습은 재시작 없이 0700 임시 사본에서 먼저 한다(선례 (2)). 매일 04:30 `./sync --commit`은 실행 원본을 모으므로 롤백 뒤에는 되돌린 상태가 모인다. 문이 답을 붙잡지 않으므로(4.4, 누를 때 바로 전달) 롤백 전에 비울 "미처리 답"이 없다. 재시작 순간에 들어온 누름의 결과는 셋 중 하나다: 기록 없음(앱 이력에 답 없음, 다시 누르면 됨), 기록·전달 끝남, 기록만 있고 전달 표시 없음(AC-14b "확인 못 했어요" + [다시 보내기]). 롤백한 옛 문은 `delivery` 필드·`redeliver`를 모르므로, 롤백 뒤 남은 `unknown` 답은 0.2.11 앱이 `delivery` 없음 = 표시 없음으로 그린다(위험 수용, 롤백 전 문 로그의 `undelivered` 개수를 ops-targets에 적는다). 옛 문은 새 선택 필드·`_meta.undo`를 무시한다. 롤백 뒤 `retract`·숨은 `std:comment`·기본 id 누름은 옛 문이 `invalid_frame`/`button_expired`로 거부하며, 앱은 그 답을 "답함"으로 둔 채 "지금은 취소할 수 없어요" 풍선을 보이고(AC-16b), 의견 글은 입력 줄에 남긴다. 디스코드 글의 버튼은 옛 문에서 누르면 "상호작용 실패"가 된다(기록 없음, 해 없음).
- 앱 0.2.11은 옛 문과 붙으면 `notices` 행에 `asksPreview`가 없으므로 지금 카드(질문 줄 없음)로 그리고, 앱은 행에 `asksPreview`·`asksWaiting`이 없으면 `asks`를 **부르지 않는다**("질문 N개 더" 줄·펼치기 없음, 모아서 보내기는 미리보기 없이 보이는 카드에서 쓰지 않음). 혹시 부른 `asks`가 `invalid_query`(옛 규격은 `kind`에 `asks`가 없어 400)·`unsupported_query`이면 화면 오류 없이 무시한다. 또 모양 값·기본 버튼이 없으므로 AC-05로 그리며, 기본 버튼이 오지 않은 질문은 버튼 없이 보인다(입력창으로 답). [위험 수용: 앱만 먼저 설치되는 짧은 기간]

## 6. 증거 수준(공통 5절)
- 로직(문 규칙·누름·취소·취소 알림·갈래·디스코드 상호작용 가짜): 2(자동 시험).
- 앱 화면(공용 부품·갈래·가운데 창·파이·모아 보내기): 2(앱 시험 + 스냅숏 픽셀 확인), 시안 대조 3(스냅숏을 시안과 나란히 계획 담당이 확인).
- 서버 적용: 3(AT-HB-40). 사장 관측: 4(AT-HB-41).
