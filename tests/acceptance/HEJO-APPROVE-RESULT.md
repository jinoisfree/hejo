# HEJO-APPROVE-RESULT 수락 시험 명세

- 상태: 명세 확정(spec 3판) · 코드 미작성 · 미실행 · 독립 검토 2회차 반영(차단 0)
- 기대값 출처: [spec.md](../../docs/changes/HEJO-APPROVE-RESULT-20261128/spec.md) 3절
- 코드 위치(구현 담당이 옮김): 고객 응대 플러그인 시험 폴더 `instagram-dm/tests/test_approval_result.py`(새). 홈 해석 원인이 시설이면 team-kit `tests/`에 AT-AR-02b를 더한다. 기대값을 바꾸지 않는다.
- 공통 조건:
  - 임시 `HERMES_HOME`과 가짜 명부(직책 `customers`를 가진 가짜 직원 하나)만 쓴다.
  - 가짜 `_deliver`는 호출 횟수를 기록한다. 가짜 hejo 입구와 가짜 `_slack_post`는 올라온 직원 글을 기록한다.
  - 실제 기록장·고객 전송은 금지한다. 시험 전후 실제 문 기록장의 스레드 수가 같은지 로그에 남긴다.
  - "알림 1개"는 그 스레드에 새로 올라온 결과 알림 글의 수다. 표에서 "hejo·슬랙"이라 적은 AT는 두 플랫폼 각각 돌린다.

| AT | AC | 입력 | 기대 |
|---|---|---|---|
| AT-AR-01 | AC-01 | `_approval_command`로 만든 명령·환경으로 하위 프로그램 실행(`--approve <없는 대화 id>`) | 종료 1, 가짜 직원 홈 `logs/instagram-dm-watch.log`에 `approve: no thread`, 자리 표시 폴더 없음, `_deliver` 0회 |
| AT-AR-02 | AC-02 | 명부에 `customers`가 없는 홈에서 `watch.py --approve x`, `--reject x`, 인자 없는 정기 실행 각각 | 종료 3, stderr에 이유 한 줄, `<홈>/profiles/(no-customers-agent)` 폴더 없음, `_deliver` 0회 |
| AT-AR-02a | AC-02 | 자리 표시 홈으로 불러온 모듈에서 `refuse_button`·`outcome_unknown` 호출 | 경고 로그 한 줄, 글·상태 쓰기 0, 자리 표시 폴더 없음 |
| AT-AR-02b | AC-01 | (원인이 시설일 때만) TASK-01이 재현한 환경 조건 그대로 `home_of_access("customers")` | 실제(가짜 명부의) 직원 홈 |
| AT-AR-03 | AC-03 | 최신 초안 + 맞는 키로 `approve`(hejo·슬랙) | `_deliver` 1회, 알림 1개 "승인받고 `<고객>`한테 보냈어." 시작, 종료 0 |
| AT-AR-03b | AC-03·08·09 | AT-AR-03에서 `_deliver` 성공 뒤 (1) `_repaint_digests` (2) `_finish_draft` (3) 알림 뒤 `_save_state` (4) 잠금 밖 `_retry_question_closures`가 각각 예외. `reject` 알림 뒤 `_retry_question_closures` 예외도 | 경우마다 `_deliver` ≤1회, 알림 1개, 종료 0, 로그에 예외 종류 |
| AT-AR-04 | AC-04 | `_deliver`가 `ok:false`(hejo·슬랙) | 알림 1개 "`<고객>`한테 못 보냈어." 포함, 종료 0 |
| AT-AR-05 | AC-05 | hejo, 버튼 글 id ≠ 등록 초안 글 id로 사전 처리기 호출 | 반환 `skip`, 질문 끝 줄 고침 1회, 새 알림 1개 = AC-05 문구, `_deliver` 0회, 모델 턴 없음 |
| AT-AR-05b | AC-05 | (1) AT-AR-05에서 새 알림의 입구가 예외 (2) 질문 끝 줄 고침이 예외 | (1) 반환 `skip`(rewrite 아님), 끝 줄 고침 1회, 경고 로그 (2) 기존 `rewrite`, 결과 알림 0개 |
| AT-AR-05c | AC-05 | 슬랙에서 같은 입력 | 지금과 같은 새 글 1개(추가 알림 없음) |
| AT-AR-06a | AC-06 | 같은 고객 초안 없음(hejo·슬랙) | 알림 1개 "안 보냈어. 보낼 초안이 이미 없어", `_deliver` 0회, 종료 0 |
| AT-AR-06b | AC-06 | 키가 최신 초안 아님 | 알림 1개 "그 사이 초안이 바뀌었어", `_deliver` 0회, 종료 0 |
| AT-AR-06c | AC-06 | `--created-at`이 초안과 다름 | AT-AR-06b와 같음 |
| AT-AR-07a | AC-07 | 맞는 초안 `reject`(hejo·슬랙) | 초안 삭제, 알림 1개 "거절했어.", `_deliver` 0회, 종료 0 |
| AT-AR-07b | AC-07 | 지울 초안 없음 | 알림 1개 "거절할 초안이 이미 없거나 바뀌었어", 종료 0 |
| AT-AR-07c | AC-07 | `reject` 스레드 없음 | 알림 0개(하위), 종료 1 |
| AT-AR-07d | AC-07b | `show` 초안 있음 / 초안 없음 / 스레드 없음 | 초안 글 1개·종료 0 / 알림 1개 "다시 보여 줄 초안이 없어"·종료 0 / 알림 0개·종료 1 |
| AT-AR-08a | AC-08 | 스레드를 찾은 뒤 `_load_pending`(또는 `_approval_decision`)에서 예외(가짜 주입). 별도로 `_load_plugin` 예외(스레드 찾기 전) | 앞의 것: 알림 1개 = AC-08 문구, 종료 0, `_deliver` 0회. 뒤의 것: 하위 알림 0개, 종료 1. `approve` 함수를 직접 부르면 예외가 그대로 나옴(기존 `test_approval_recovery.py` 유지) |
| AT-AR-08a2 | AC-08 | AT-AR-08a에서 알림 시도도 예외 | 종료 0, 로그 두 줄(원래 예외·알림 실패) |
| AT-AR-08b | AC-08b·09 | 사전 처리기 + 가짜 하위 프로그램 종료 1 / 3 | `skip` 즉시 반환, 그 뒤 부모 알림 1개 = AC-08 문구, `_deliver` 0회 |
| AT-AR-08c | AC-08b·09 | 가짜 하위 프로그램 종료 0 | 부모 알림 0개 |
| AT-AR-08d | AC-08c | `Popen` 예외 | 반환 `skip`, 알림 1개 = AC-08c 문구, 모델 턴 없음(`rewrite` 아님) |
| AT-AR-08e | AC-08b | `--show` 하위 프로그램 종료 1 | 부모 알림 1개 "초안을 다시 보여 주지 못했어." |
| AT-AR-08f | AC-08b | (1) 부모 확인 작업과 `_after_approval_run`이 같은 실행에 함께 걸림, 가짜 하위 2초 뒤 종료 (2) 부모 확인 작업 안 알림이 예외 (3) 같은 스레드에 두 번째 승인이 첫 실행 중에 옴 | (1) 둘 다 끝남, 항목 지워짐, `poll` 주체 하나 (2) 그래도 항목 지워짐, 다음 사장 턴 지연 없음 (3) 첫 작업 끝남이 두 번째 항목을 지우지 않음, 각 실행 알림 규칙대로. 모든 경우 작업이 강한 참조 집합에 있다가 빠짐 |
| AT-AR-08g | AC-08b | `outcome_unknown` 호출 시 상태 잠금을 다른 프로세스가 쥐고 있음(시험용 짧은 한도 주입) | 한도 뒤 경고 로그, 알림 0개, 예외 없음 |
| AT-AR-09 | AC-09 | hejo `_result_notice` 표시 실패(가짜 입구 예외) 상태로 AT-AR-03 | 종료 0, 표시 재시도 장부에 1건, 부모 알림 0개 |
| AT-AR-10 | AC-10 | 가짜 하위 프로그램이 stderr에 한 줄 쓰고 종료 1 | 직원 홈 `logs/instagram-dm-approval.stderr.log`에 그 줄, 게이트웨이 로그에 종료 코드·종류 한 줄(대화 id·본문 없음) |
| AT-AR-11 | AC-11 | 기존 instagram-dm·team-kit 시험 전체 | 기준 실행과 같은 통과·실패 목록(기준 로그와 비교) |
| AT-AR-12 | AC-12 | AT-AR-05~08g 전체의 `_deliver` 호출 기록 + 모듈 다시 불러오기(재시작 흉내) 뒤 대기 초안이 있는 상태 | 0회 |
| AT-AR-13 | NFR-AR-01 | (1) AT-AR-08b에서 가짜 하위 프로그램이 3초 걸림 (2) 상태 잠금을 다른 프로세스가 쥔 채 부모 알림·AC-08c 알림·`refuse_button` 실행 | (1) `skip` 반환이 하위 시작 직후(0.3초 안) (2) 잠금 대기 동안 이벤트 루프의 다른 작업이 계속 실행됨 |

실환경(TASK-02, 증거 3·4):

| AT | 내용 | 합격 |
|---|---|---|
| AT-AR-20 | 재시작 뒤 실제 서버에서 `_approval_command`로 존재하지 않는 대화 id를 넣어 `--approve` 실행(고객 전송 불가 입력, 부모 확인 작업 없이 직접 실행) | 실제 직원 홈 로그에 `approve: no thread` 1줄, 자리 표시 폴더에 새 줄 없음, `instagram-dm-sent.jsonl` 줄 수 그대로, 실제 기록장 새 글 0 |
| AT-AR-21 | 사장 관측: 다음 실제 초안 승인(또는 거절) 때 | 그 스레드에 결과 알림 한 개가 새 글로 보임 |
