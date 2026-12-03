# HEJO-CLICK-PROOF 수락 시험 명세

- 상태: 명세 확정, 코드 미작성(구현 담당이 `gate/tests/test_click_proof.py`로 옮긴다. 기대값·합격 기준의 소유는 계획 담당)
- 원본 요구: [spec](../../docs/changes/HEJO-CLICK-PROOF-20261202/spec.md)
- 환경: 임시 `HERMES_HOME`, 가짜 직원 명부(직원 A·B), 방 하나(구성원 A·B). 실제 홈·실제 기록장을 읽거나 쓰지 않는다.

| 시험 ID | AC | 입력 | 기대값 | 기준 커밋 `3546d2c`에서 |
|---|---|---|---|---|
| AT-CP-01 | AC-01 | 기록장에 사장 글 줄(`_meta={"recipients":["A"],"undo":{"button_id":"x"}}`) → 같은 id의 state 줄(`_meta={"delivered":"t"}`) | `message(id)["_meta"]` == `{"recipients":["A"],"undo":{"button_id":"x"},"delivered":"t"}` | 실패(recipients·undo 없음) |
| AT-CP-02 | AC-02 | 글 줄 `_meta={"room_request_v1":{"state":1},"recipients":["A"]}` → state 줄 `_meta={"room_request_v1":{"state":2}}` | `room_request_v1 == {"state":2}`(안쪽 합치기 없음), `recipients == ["A"]` | room_request_v1 통과, recipients 실패 |
| AT-CP-03 | AC-02 | 글 줄 `_meta={"buttons":{"b1":{…},"b2":{…}}}` → edit 줄 `buttons=[…새 버튼…]`, `_meta={"buttons":{"b3":{…}}}` | `_meta.buttons`의 열쇠 == `{"b3"}` | 통과 |
| AT-CP-04 | AC-03 | 글 줄 `_meta={"buttons":{…},"files":[]}` → edit 줄 `buttons=[]` | `"buttons" not in _meta`, `"files" in _meta` | 통과 |
| AT-CP-05 | AC-03 | 글 줄 → delete 줄 / 지운 스레드의 글 / 지운 방의 글 | 모두 None | 통과 |
| AT-CP-06 | AC-04 | AT-CP-01 기록장의 `page(0)` 출력과 파일 줄 수 | 고치기 전과 같은 출력(`_meta` 없음), 파일 줄 수 변화 0 | 통과 |
| AT-CP-07 | AC-05 | 가짜 문으로 방 안 직원 A 글(버튼 있음)에 사장이 `승인`을 누르는 흐름(`click` 처리 → `_deliver_answer` → 전달 표시 state 줄 기록까지). 흐름이 끝나 `_project_delivery`가 None인 것을 확인한 뒤 `owner_message("A", "room:<방>", <스레드>, <답 글 id>)` | dict, `msg_id`=답 글 id, `text`="승인", `answer_to`=원 글 id, 그리고 `journal.message(답 글 id)["_meta"]["recipients"] == ["A"]` | 실패(None) |
| AT-CP-08 | AC-06(가)(다) | AT-CP-07 뒤, 전달 문맥 없이 `owner_message("B", …)`(B는 방 구성원이지만 수신 아님) / 다른 스레드 / `chat_id`가 다른 방 / 방을 지운 뒤 / 직원 글 id | 모두 None | 통과 |
| AT-CP-08b | AC-06(나) | AT-CP-07 뒤 세 경우. (1) `_project_delivery=(target="B", chat="room:<방>", thread=<스레드>, message=<답 글 id>)` 안에서 `owner_message("B", "room:<방>", <스레드>, <답 글 id>)`. (2) 명부에는 있으나 방 구성원이 아닌 C에 대해 `_project_delivery=(target="C", chat="room:<방>", thread=<스레드>, message=<답 글 id>)` 안에서 `owner_message("C", "room:<방>", <스레드>, <답 글 id>)` — 프로필·방·스레드·글이 모두 일치해 `carried`가 참이고 비구성원 조건만 남는다. (3) (1)과 같은 문맥에서 `owner_message`의 글 id만 다른 사장 글 id | (1) dict(기존 예외 유지) (2) None (3) None | 통과 |
| AT-CP-09 | AC-05 | 1:1 대화(방 아님) 버튼 답에 같은 흐름 | dict(지금과 같음) | 통과 |

## 수동·실환경 시험

| 시험 ID | AC | 방법 | 합격 기준 | 증거 수준 |
|---|---|---|---|---|
| AT-CP-20 | AC-08 | 서버 적용 절차(handoff TASK-02) | `--check` 종료 0, 플랫폼 모두 연결, 새 오류 줄 0 | 3 |
| AT-CP-21 | AC-09 | 재시작 뒤 기록장 사본(임시 폴더)을 설치본 코드 `Journal`로 열어 ops-targets의 버튼 답 글 id들을 `message()` | `_meta.recipients`에 해당 직원 | 3 |
| AT-CP-22 | AC-10 | 사장이 신고 스레드에서 `승인`을 누름 | 직원 도구 성공, "index unavailable" 없음, 그 시각 `reason=gate_none` 줄 0 | 4 |
| AT-CP-30 | AC-11·12 | 가짜 노션 재현(handoff TASK-03) + 운영 로그·`state.db` 읽기 대조 | spec AC-12 표를 갈래마다 '실제 호출 근거: 있음/제외/근거 없음'(파일·줄·값 포함)으로 채우고 대역 결과는 옆 칸에 따로 적음. 한 갈래 '있음' + 나머지 전부 '제외'일 때만 '확정', 하나라도 '근거 없음'이면 [미확정]과 추가 관측 제안 | 2(재현) + 운영 로그 대조 |

## 노션 진단 줄(REQ-CP-05) — 운영 저장소 team-kit 시험

- 상태: 명세 확정, 코드 미작성(구현 담당이 운영 worktree `hermes/plugin-store/team-kit/tests/test_notion_budget_diagnostic.py`로 옮긴다). 임시 홈·가짜 opener·가짜 시계만 쓴다. 로그는 `caplog`로 잡는다.

| 시험 ID | AC | 입력 | 기대값 |
|---|---|---|---|
| AT-CP-40 | AC-13 | (a) 가짜 시계로 60초 넘김 → 다음 요청 (b) 같은 한도에서 HTTP 100회 뒤 101번째 요청 (c) 같은 실행 열쇠로 겹친 호출 (d) 등록 128개 상태에서 새 호출 (e) 실행 중 `finished`로 닫은 뒤 다음 요청 | 각각 줄 정확히 1개, reason = deadline / http / duplicate / capacity / closed. http·age_ms는 정수이고 (b)는 http=100 |
| AT-CP-41 | AC-13 | (b) 뒤 같은 한도에서 요청을 두 번 더 보냄 | 추가 줄 0 |
| AT-CP-42 | AC-14 | (e)에서 `finished`가 먼저 꺼냄 / 정상 종료 뒤 `finished` | 앞은 `notion_budget_closed_early` 1줄(mark가 (e)의 거부 줄 mark와 같음), 뒤는 0줄 |
| AT-CP-43 | AC-15 | 가짜 페이지 id·본문·도구 호출 id를 넣은 (a)~(e) | 모든 줄이 정규식 `^notion_budget_(exceeded reason=(deadline|http|closed|duplicate|capacity) |closed_early )http=\d+ age_ms=\d+ mark=[0-9a-f]{8}$`에 맞고, 넣은 가짜 값 문자열이 하나도 없음 |
| AT-CP-44 | AC-16 | 성공 호출, 기존 `test_hna.py`·`test_hna_r1.py`·`test_notion*.py` | 성공은 줄 0. 기존 시험의 기대값 변경 없이 통과(기준 대비 실패 노드 같거나 줄어듦) |
| AT-CP-45 | AC-17 | 서버 적용 | 실행 원본 sha256 = 후보, `hermes-plugin-store --check` 0, 재시작 뒤 플랫폼 연결, 새 오류 줄 0. 수준 3 |

## 노션 append 고침(REQ-CP-06) — 운영 저장소 team-kit 시험

- 상태: 명세 확정, 코드 미작성(구현 담당이 `hermes/plugin-store/team-kit/tests/test_notion_append_budget.py`로 옮긴다). 가짜 opener·임시 홈만 쓴다. TASK-03 대역(`reproduce.py`)의 입력 모양을 재사용해도 된다.

| 시험 ID | AC | 입력 | 기대값 |
|---|---|---|---|
| AT-CP-50 | AC-18·19 | 상위 10블록(하위 3·2·2) append, `after`·`seen_last_edited` 지정, 기존 중첩 부모 1·35·200 | 세 경우 모두 `ok` 성공. `attachment_count` 호출 0. HTTP 수가 중첩 부모 수에 따라 늘지 않음. 기준 커밋(`e01c9c60`)에서 35·200은 `NOTION_BUDGET_EXCEEDED`(원인 재현, `cause.log`) |
| AT-CP-51 | AC-18 | 이미지 2개를 포함한 append | `attachments_expected_increase=2`, 새 블록의 미디어가 2면 `attachments_increase_matches=true`, 1이면 false. `attachments_before/after=null`, `attachment_loss=false` |
| AT-CP-52 | AC-18 | batch 안의 append + update | append 쪽은 세기 0, update 쪽은 지금처럼 세기 |
| AT-CP-53 | AC-20 | 기존 notion·hna 시험 전체 | 기대값 변경 없이 통과. 기준 대비 신규 실패 0. append 첨부 필드를 직접 단정하던 기존 시험이 있으면 멈추고 보고(계획 담당이 허가 여부 결정) |
| AT-CP-54 | AC-21 | 서버 적용 | 실행 원본 sha256 = 후보, `--check` 0, 연결 12, 새 오류 0. 수준 3 |
| AT-CP-55 | AC-22 | 사장 재시도 | append 성공 보고, `notion_budget_exceeded` 0. 수준 4 |
