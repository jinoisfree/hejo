# HEJO-QUEUED-PROOF 계획 검증 기록

## 1회차 (2026-12-01) — BLOCKED
- 검토: 계약7 계획 검증 담당(읽기 전용, 계획 담당과 다른 모델). 대상 planHash `d36d43e5c15f5559b5dda288a04ccf547a00edfb7d92cc15e1b8dd6f0f859588`(spec 2판).
- 처리 결과: 4건 모두 수용. spec 3판·수락 시험·handoff·tasks를 고쳤다.

| # | 등급 | 지적 | 처리 | 이유·반영 위치 |
|---|---|---|---|---|
| QP-01 | 차단 | 원본 확인 뒤 동작 전에 등록부를 다시 찾는다. 그 사이 축출·같은 열쇠 교체가 일어나면 예외가 나거나 다른 묶음을 쓸 수 있다 | 수용 | 실행 원본 `lib/hermes_owner_chat.py` `answered_employee_message`가 `current_owner_message(env)` 뒤에 `current_hejo_turn()`을 다시 부른다(91행). `files._hejo_file_link`도 확인 뒤 다시 부른다(1136행). `report_status._hejo_status`는 반대로 묶음을 먼저 잡고 확인에서 다시 찾는다. 지금(ContextVar)은 턴 안에서 값이 안 바뀌어 문제가 없었다. 하지만 등록부로 바꾸면 축출(256)·재등록 사이에 생길 수 있다. 반영: AC-07을 "한 번 찾고 그 묶음만 씀"으로 바꿨다(확인 함수가 `(adapter, event, loop, message)`를 함께 돌려주고, 소비처 세 곳은 그 묶음만 쓴다. `current_hejo_turn()`은 `hermes_owner_chat` 안에서만 부른다). spec 3.6에 판정 행을 더했다. 시험은 AT-QP-07(확인 직후 항목 삭제·교체 → 예외 0, 새 adapter 호출 0)과 AT-QP-07b(grep)로 바꿨다 |
| QP-02 | 차단 | 빈 `CHAT_ID`면 `authenticated_owner`가 거짓인데, AT-QP-08이 `missing_field` 경고를 요구한다 | 수용 | `authenticated_owner`의 hejo 조건은 `user == 'owner' and bool(env('HERMES_SESSION_CHAT_ID'))`다. 그래서 빈 `CHAT_ID`는 사장 턴이 아니고, AC-08대로면 줄이 0이어야 한다. 반영: AC-08에 빈 `CHAT_ID` 제외를 적고 `missing_field`를 `PROFILE`·`THREAD_ID`·`MESSAGE_ID`로 한정했다. AT-QP-03 (4)를 (4a) `CHAT_ID`·(4b) 나머지로 나누고, AT-QP-08에서 (4a)는 0줄, (4b)는 `missing_field`로 정했다 |
| QP-03 | 차단 | 파일 링크 시험이 환경 불일치 때 전송 0회를 관측하지 않아 AC-04를 검증할 수 없다 | 수용 | AC-04에 "불일치면 문으로 보내는 동작 0회"를 더했다. AT-QP-04c에 `THREAD_ID`(또는 `CHAT_ID`) 불일치 → 오류·`send_document` 0회를 더하고, AT-QP-04b에도 `set_reply_state` 0회를 더했다 |
| QP-04 | 차단 | 일부 파일만 교체된 뒤 오류가 나거나 재시작 전 `--check`가 실패할 때의 복원·해시·권한 확인·중단 조건이 없다 | 수용 | spec 4절 ④에 파일별 교체 직후 sha256 = 후보·권한 = 교체 전 확인을 더했다. "재시작 전 중단(부분 교체 복원)" 절을 새로 뒀다: 교체·해시·권한·`--check` 실패면 재시작하지 않고, 모두 보관본으로 되돌린 뒤 기준 해시·권한·`--check` 0을 확인하고 멈춘다. 복원 확인도 실패하면 재시작하지 않고 사장에게 알린다. 재시작 뒤 롤백에도 해시·권한·`--check` 확인을 더했다. handoff 6항을 맞췄다 |

## 2회차 (2026-12-01) — BLOCKED
- 대상 planHash `0afc37dd6d0dff79ca6032669ec58738d662768105f69c69a59a031aa2889378`(spec 3판). 1회차 QP-01·02·04는 다시 지적되지 않았다.
- 처리 결과: 2건 모두 수용, 수락 시험만 고쳤다(spec·설계 변경 없음).

| # | 등급 | 지적 | 처리 | 이유·반영 위치 |
|---|---|---|---|---|
| QP-03(재) | 차단 | 정상 호출에서 `metadata.thread_id`가 B의 스레드인지 보지 않으면, 잘못된 스레드로 보내도 통과한다 | 수용 | 실행 원본 `files._hejo_file_link`는 `send_document(source.chat_id, …, metadata={'hermes_profile': source.profile, 'thread_id': source.thread_id})`로 보낸다(1146행). 같은 방 안의 다른 스레드(A)로 가도 `chat_id`만 보면 통과하므로 거짓 통과가 맞다. 반영: AT-QP-04c 정상 기대를 "`send_document` 1회, `chat_id`·`metadata.thread_id`·`metadata.hermes_profile` 모두 B 값"으로 바꿨다 |
| QP-05 | 차단 | AT-QP-10의 `keep` 성공 입력에 원천 글과 `user_said`가 없어, 기존 인용 검사를 지나는지 확인할 수 없다 | 수용 | `learning_review.review`는 `keep`에서 `learning.validate_quote(src, args.get('user_said', ''))`를 부른다. `validate_quote`는 `user_said`가 원천 글(또는 followups) 안에 그대로 있어야 통과한다(`learning.py` 423행 근처). 입력을 정하지 않으면 맞게 구현해도 실패하거나, 시험이 인용 검사를 건너뛰게 만들 수 있다. 반영: AT-QP-10 원천 `text` = "학습 1번 승인, 학습 2번 승인", `keep`의 `user_said` = 같은 문장으로 정했다. 음성 대조(원천에 없는 인용 → 기존 인용 오류, 보고 기록 바이트 그대로)를 더하고, 상태 변경은 보고 기록 파일에서 확인하게 했다 |

남은 것: 3회차 검증.
