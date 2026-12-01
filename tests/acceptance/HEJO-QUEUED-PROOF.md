# HEJO-QUEUED-PROOF 수락 시험 명세

- 상태: 명세 확정(spec 3판, 계획 검증 1·2회차 반영) · 코드 미작성 · 미실행 · 독립 검토 대기(계획 검증)
- 기대값 출처: [spec.md](../../docs/changes/HEJO-QUEUED-PROOF-20261201/spec.md) 2절. 기대값은 현재 권한 경계(`current_owner_message`의 기존 검사)와 실패 기록(spec 1절)에서 정했다. 새 구현에서 가져오지 않았다.
- 코드 위치(구현 담당이 옮김): team-kit `tests/test_hejo_queued_proof.py`(새). 기대값을 바꾸지 않는다. 기존 시험의 `_HEJO_TURN` 고정값은 등록부 고정값으로 바꾸되 기대값은 그대로 둔다(AT-QP-09).
- 공통 조건:
  - 임시 `HERMES_HOME`, 가짜 문 클래스(Hermes `BasePlatformAdapter`를 상속하고 `on_processing_start`를 **클래스에서 덮어쓰지 않음**), 가짜 `owner_message`·`employee_message`(호출 기록), 가짜 `state.db`만 쓴다. 실제 기록장·Slack·hejo 글 보내기는 금지한다.
  - 문 이벤트 루프는 별도 스레드에서 돌고, 도구 호출은 다른 스레드에서 한다(실제처럼 `run_coroutine_threadsafe` 경로를 지나게).
  - "세션 환경을 X로 묶음"은 `gateway.session_context.set_session_vars`로 `platform=hejo, user_id=owner, profile, chat_id, thread_id, message_id=X`를 그 문맥에 설정하는 것이다. Hermes 대기 턴처럼 **처리 시작 훅을 부르지 않는다**.
  - 사장 글 A·B는 같은 프로필·방·스레드, 다른 msg_id다. B는 버튼 "승인"(`answer_to` 있음)이다.

| AT | AC | 입력 | 기대 |
|---|---|---|---|
| AT-QP-00 | (원인 기록) | 기준 커밋 team-kit을 가짜 문에 설치한 뒤 실제 `gateway.run_turn_followup_ack._followup_processing_hooks_apply(adapter, B)` | 거짓(대기 턴에 훅이 안 불림). 결과를 증거 로그에 남김. 합격 판정 대상 아님 |
| AT-QP-01 | AC-01 | `handle_message(A)`로 A 턴 시작(기본 경로가 인스턴스 훅을 부름) → 처리 중 `handle_message(B)`(대기) → A 턴 끝 → 세션 환경을 B로 묶음(훅 없음) → 도구 스레드에서 `current_owner_message(env)` | B의 원본(msg_id = B, `answer_to` = B의 값). 기준 커밋에서는 None(실패해야 함, 결과 기록) |
| AT-QP-01b | AC-01 | AT-QP-01 + 가짜 `state.db`에 B 사용자 행(`platform_message_id` = B) → `current_owner_message_in_session(home, session, env)` | `(B 원본, B 행 id)`. 행을 지우면 None |
| AT-QP-02 | AC-02 | A 턴 진행 중(세션 환경 = A) `handle_message(B)`가 대기에 들어간 **뒤** A 턴 문맥에서 `current_owner_message(env)` | A의 원본(msg_id = A) |
| AT-QP-02b | AC-02 | (TASK-01이 실제 기본 어댑터 바쁜 경로로 재현할 수 있을 때) 같은 순서를 실제 `_handle_message_while_active`(대기·`steer` 갈래 각각)로 | A의 원본. 실제 경로를 못 쓰면 이유를 증거에 적고 AT-QP-02로 대신 |
| AT-QP-03 | AC-03 | AT-QP-01 상태에서 하나씩 바꿈: (1) 환경 `PLATFORM`=slack (2) `USER_ID`≠owner (3) `HERMES_CRON_SESSION=1` (4a) `CHAT_ID` 빈 값 (4b) `PROFILE`·`THREAD_ID`·`MESSAGE_ID` 각각 빈 값 (5) `MESSAGE_ID`=등록 안 된 id (6) B와 같은 msg_id를 다른 프로필로 등록하고 환경 프로필은 B의 것과 다르게 (7) 다른 스레드 (8) B event `internal=True` (9) B event `user_id`≠owner로 들어온 글(등록 안 됨) (10) 문이 None (11) 문이 다른 msg_id (12) 문이 다른 chat_id (13) 다른 thread_id (14) 빈 글 (15) 문 질의 예외 (16) 문 질의 6초 지연 (17) 도구를 문 루프 스레드 안에서 부름 (18) 문 루프 닫힘 | 모두 None. 문에 원본을 물은 횟수가 (1)~(9)·(17)·(18)에서 0((4)는 4a·4b 모두) |
| AT-QP-04 | AC-04 | 대기 턴 B에서 `answered_employee_message(env)` | 가짜 `employee_message`가 `answer_to`(B)로 불리고 그 직원 글을 돌려줌 |
| AT-QP-04b | AC-04 | 대기 턴 B에서 `report_status._hejo_status(home, {"state": …}, session)`(가짜 `set_reply_state`) | B의 방·스레드로 상태 변경 1회. 환경 스레드를 다른 값으로 바꾸면 기존 오류 문구 '현재 hejo 요청과 보고 대화가 일치하지 않아.' 또는 연결 확인 실패 문구, 가짜 `set_reply_state` 0회 |
| AT-QP-04c | AC-04 | 대기 턴 B에서 `files._hejo_file_link`(임시 폴더 파일 하나, 가짜 `send_document`) | `send_document` 1회, 인자 `chat_id` = B의 `chat_id`, `metadata.thread_id` = B의 스레드, `metadata.hermes_profile` = B의 프로필(A의 스레드·다른 값이면 불합격). 환경 `THREAD_ID`(또는 `CHAT_ID`)를 B와 다르게 바꾸면 오류 결과, `send_document` 0회 |
| AT-QP-05 | AC-05 | 대기 턴 B에서 `learning.hejo_source(home, session, allow_approval=True)` | `message_id` = B 행 id, `platform_message_id` = B, `text` = "승인" |
| AT-QP-05b | AC-05 | 글 하나 턴(A만), 글 승인 턴(텍스트 "학습 1번 승인", `answer_to` 없음) | 기준 커밋과 같은 결과(기준 커밋에서 같은 시험을 돌린 로그와 비교) |
| AT-QP-06 | AC-06 | 저장소 검사 `grep -rn "_HEJO_TURN" <team-kit>`; `grep -n "on_processing_start\|on_processing_complete" lib/hermes_reply/plugin.py` | 둘 다 0줄 |
| AT-QP-06b | AC-06 | 등록부에 서로 다른 사장 글 257개 등록 → 첫 글로 환경 묶고 찾기; 마지막 글로 찾기; 같은 열쇠 재등록 뒤 찾기 | 첫 글 None, 마지막 글 찾음, 재등록은 새 event |
| AT-QP-06c | AC-06 | `internal=True` 글, `user_id`≠owner 글, `message_id` 없는 글, hejo가 아닌 source의 글을 `handle_message`로 넣음 | 등록부 크기 변화 0 |
| AT-QP-06d | AC-06 | `handle_message(B)`에서 가짜 Hermes 기본 처리기가 불릴 때 등록부에 B가 이미 있음 | 참 |
| AT-QP-07 | AC-07 | 대기 턴 B에서 `answered_employee_message`·`_hejo_file_link`·`_hejo_status` 각각: 확인 함수가 원본 질의를 마친 직후(가짜 `owner_message` 안의 훅) 등록부에서 B 항목을 (1) 지움 (2) 같은 열쇠에 다른 가짜 adapter를 가진 새 event로 바꿈 | 예외 없음. 동작(직원 글 질의·`send_document`·`set_reply_state`)은 확인 때의 adapter에서만 1회, 새 adapter 호출 0회 |
| AT-QP-07b | AC-07 | `grep -rn "current_hejo_turn" <team-kit>/lib` | `hermes_reply/plugin.py`(정의)와 `hermes_owner_chat.py` 안에서만 나옴. `files.py`·`report_status.py` 0 |
| AT-QP-08 | AC-08 | AT-QP-03의 각 실패를 사장 턴 조건에서 재생하고 로그를 잡음 | 사장 턴 실패마다 `hejo_owner_proof_failed reason=<코드>` 정확히 한 줄(코드는 spec 목록 중 하나, (4b)=`missing_field`, (5)~(7)=`no_binding`, (10)=`gate_none` 등). 줄에 A·B msg_id, 방·스레드 id, 프로필, 글 내용 문자열이 없음. (1)~(3)·(4a)(빈 `CHAT_ID`, `authenticated_owner` 거짓)와 정상 성공은 0줄. `current_owner_message_in_session` 행 없음 = `row_missing` 한 줄 |
| AT-QP-09 | AC-03·07 | team-kit 시험 전체(게이트웨이 Python) | 기준 커밋과 같은 통과 수 + 새 시험. 기존 시험 변경은 `_HEJO_TURN` 고정값 교체뿐이고 기대값 diff 0(diff를 증거로) |
| AT-QP-10 | AC-11 | 임시 홈, 전송 스위치 hejo, 가짜 보고 기록(`platform: hejo`, `channel: room:<가짜 uuid>`, `owner: owner`, `review_version: 2`, 학습 항목 2개, `thread_ts` = 가짜 스레드), 사장 원천 `{platform: hejo, user_id: owner, chat_id: room:<같은 uuid>, thread_id: 같은 스레드, text: "학습 1번 승인, 학습 2번 승인"}`로 `team_learn_review` 처리기(`learning_report.review`)를 `list`, 이어서 `keep items=[1,2], user_said="학습 1번 승인, 학습 2번 승인"`(원천 글 그대로 인용) 순서로. 음성 대조: 같은 상태에서 `user_said="학습 3번 승인"`(원천에 없는 문장) | 음성 대조는 기존 인용 오류("user_said must quote the current owner message exactly …")이고 보고 기록 바이트 그대로. 정상은 `list` 성공, `keep` 뒤 두 항목 검토 상태 = 유지(보고 기록 파일에서 확인), `update_status`가 hejo 갈래로 1회 시도, Slack 가짜 호출 0 |
| AT-QP-10b | AC-11 | 같은 입력으로 학습 스킬 확장이 꺼진 경로(`learning_report.review`의 직접 갈래) | 사장 판정 통과(이후 결과는 기준 커밋의 Slack 원천과 같은 갈래) |
| AT-QP-11 | AC-12 | AT-QP-10에서 하나씩: (1) 전송 스위치 slack (2) hejo 원천 `user_id`=다른 값 (3) Slack 원천 + Slack 허용 사용자 아닌 id (4) `owner_report_place` 거짓인 방 (5) 다른 스레드 | (1)~(4) "Reviews require the owner's report thread (DM or report room)." (5) "Use this tool inside the daily learning report thread." 보고 기록 바이트 그대로 |
| AT-QP-11b | AC-12 | Slack 원천 + Slack 허용 사용자 id + Slack 보고 기록 | 기준 커밋과 같은 결과(회귀) |
| AT-QP-12 | AC-13 | `grep -n "reports.owner(home)\|!= owner(home)" learning_review.py learning_report.py`, `report_review.find`의 인라인 `'owner' if native else base.owner(home)` 비교 | 사장 판정용 인라인 비교 0, 세 곳 모두 `learning.py` 함수 호출. `test_report_review.py`·`test_review55_hejo.py` 기대값 diff 0 |
| AT-QP-20 | AC-09 | (TASK-02, 서버) 교체·재시작 뒤 | `hermes-plugin-store --check` 종료 0, `gateway.log`에 모든 플랫폼 연결, 직원 `errors.log` 새 team-kit 예외 0, 게이트웨이 Python으로 실행 원본 `hermes_reply.plugin`·`hermes_owner_chat` 불러오기 성공 |
| AT-QP-21b | AC-11 | (사장 관측) 다음 hejo 학습 보고(고객 응대 직원이 아닌 직원)에서 "학습 N번 승인" 글 | 반영 답글, 직원 로그에 "Reviews require the owner's report thread" 0 |
| AT-QP-21 | AC-10 | (사장 관측) 다음 학습 보고에서 버튼 두 개를 몇 초 사이에 누름 | 두 누름 모두 처리, 직원 로그에 `Current owner message index is unavailable` 0, `hejo_owner_proof_failed` 0 |
