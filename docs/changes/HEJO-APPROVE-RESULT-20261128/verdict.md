# HEJO-APPROVE-RESULT 검증 판정

## 1회차 (2026-11-28) — TASK-01 부분 완료

- 대상: 운영 저장소 worktree `hermes-hejo-jino-approve-result-20261128`, 커밋 `0e75b258f62a4e3db65adbfffd37ab5fa17b1a68`(기준 `836dc77`), 바뀐 파일 3개(instagram-dm `__init__.py`·`watch.py`·`tests/test_approval_result.py` 새 파일). 보고에 없는 변경은 없다(`git diff --stat`으로 확인). 호스트 worktree(`role-workflow/60-e6b3f90f`)에 변경이 없는 것은 정상이다. 계획대로 코드는 운영 저장소 worktree에 있다.
- 구현자가 받은 설계: impl-report 1번이 **spec 3판**을 기준으로 적었다. 계획 담당이 인계 직전(커밋 `bf105e1`)에 spec 4판으로 올리면서 REQ-AR-05를 추가했는데, 이 부분은 구현되지 않았다.

### 직접 확인
- 시험: `runtests.sh hermes/profiles/black-cow/plugins/instagram-dm/tests` → 755 passed, EXIT=0. `test_approval_result.py`만 돌리면 68 passed, EXIT=0. 로그는 `/tmp/ar-verify-idm.log`, `/tmp/ar-verify-at.log`. 시험 전후 실제 기록장 스레드 수는 293 = 293이다.
- 원인 재현 `cause.log`를 읽었다. 게이트웨이는 도구 Python(패키지 없음)에 `PYTHONPATH`(본체 + 설치본 site-packages)를 붙여 돈다. 사전 처리기가 하위 프로그램의 `PYTHONPATH`를 본체 폴더 하나로 덮어썼다. 그래서 YAML을 불러오지 못해 명부가 비었고, 직원 홈이 `(no-customers-agent)`로 풀렸다(A). 패키지를 맞추면 실제 직원 홈이 나온다(B·C). 출력한 환경 값은 허용한 네 개뿐이다. 진단이 코드와 맞는다.
- 코드를 읽었다.
  - `_approval_command`: 기존 `PYTHONPATH`를 이어 붙이고 게이트웨이 `sys.path`의 site-packages를 더한다. 본체 폴더가 맨 앞이다. 홈 경로 인자 우회는 없다.
  - `_watch_approval_run`: 0.5초 `poll`, 시간 한도 없음, 종료 코드가 0이 아니면 `to_thread(outcome_unknown)`. 강한 참조 집합과 `finally`에서의 동일성 정리가 있다.
  - `Popen` 실패 → `start_failed` + `skip`.
  - `main` 맨 앞의 `_home_problem`(종료 3). 로그 폴더 `mkdir`보다 앞이다.
  - `_settle_approval`: 알림을 시도했다는 표지가 있으면 0, 스레드를 못 찾았으면 1, 찾은 뒤 예외면 직접 AC-08 알림을 올리고 0.
  - `refuse_button`에 `conversation_id` 인자가 생겼다.
  - stderr는 `logs/instagram-dm-approval.stderr.log`로 간다.
- 증거 수준: 2(대역 통합) + 원인 재현 3. TASK-01의 요구 수준에 도달했다. 실제 게이트웨이에서의 동작(AT-AR-20)은 TASK-02 몫이고 [미실행]이다.

### 설계 적합성(4.2)
- spec 3판 범위(REQ-AR-01~04, AC-01~12)는 설계대로 구현됐다. 칸·원본은 spec 0절 그대로이고, 새 칸·장부·필드는 없다. 시설 파일(`team_registry`)은 바꾸지 않았다. 원인이 시설에 있지 않았으므로 맞는 판단이다.
- **REQ-AR-05(AC-13~17, spec 4판 4.2b)는 미구현이다.** `_draft`·`_send`에 수신자 검사가 없다(`git diff`의 `__init__.py`에 `_draft`·`_reply_target`·`_session_source` 변경 0줄). AT-AR-14~18도 없다. 사장 결정(2026-11-28 "고객 스레드 초안은 그 스레드 고객에게만")이 걸린 부분이라 완료 조건에 포함된다.

### 지적
| # | 등급 | 내용 | 원인 분류 | 처분 |
|---|---|---|---|---|
| V1-01 | 차단 | REQ-AR-05 미구현(AC-13~17, AT-AR-14~18 없음) | 인계 불일치: 구현이 spec 3판 기준, 4판 추가분 누락 | 같은 worktree에서 보완 구현 |
| V1-02 | 사소 | `_after_approval_run`에 남긴 "감시자 없는 실행은 직접 poll" 갈래는 운영에서 닿지 않는다. 기존 시험 구성만을 위해 남은 경로이며, spec 4.5의 "직접 poll → 정리 기다림" 교체와 맞지 않는다 | 구현(덧대기) | 갈래를 지우고, 그 기존 시험들은 감시자를 거치도록 구성을 고친다(바꾼 곳에 AT-AR-08f 번호 주석, 기대값 의미 유지) |
| V1-03 | 정보 | `reject`·`show`의 "확인 못 함"·"시작 실패" 문구를 구현자가 정했다(impl-report 5번) | — | 수용. spec의 approve 문구와 뜻이 같고, 거절에 "보냈는지"를 쓰지 않은 판단이 맞다 |
| V1-04 | 정보 | 표지가 `_notice_tried`·`_approval_found` 둘이다 | — | 수용. "알림 시도함"과 "스레드 찾음"은 서로 다른 사실이라 spec 4.2의 뜻("시도함" 표지 하나)에 맞는다 |

### 판정
- TASK-01 **부분 완료**. V1-01·02를 보완한 뒤 재검토한다(재검토 범위는 REQ-AR-05 관련 코드·시험, `_after_approval_run`, 전체 시험 재실행). TASK-02는 그 뒤에 한다.
- verdict: path `docs/changes/HEJO-APPROVE-RESULT-20261128/verdict.md`, judgement 부분 완료, condition 교차 모델(구현 다른 모델, 검증 이 대화).

## 2회차 (2026-11-28) — TASK-01 완료 · 작업 전체 미완료(TASK-02 남음)

- 대상: 같은 worktree, 커밋 `db43cdc7c828768641b75a69ec6fe12a6a3b58d2`(부모 `0e75b258`). 바뀐 파일은 `__init__.py`, `tests/test_approval_result.py`, `tests/test_instagram_dm.py` 3개이고 `watch.py`는 바뀌지 않았다. 보고와 같다.

### 직접 확인
- instagram-dm 시험: 769 passed, EXIT=0(`/tmp/ar-verify2-idm.log`).
- team-kit 전체 시험(구현 담당이 돌린 실행의 끝을 직접 확인): 5607 passed, 10 failed, 6 skipped. 실패 목록은 기준 `baseline-teamkit.log`와 같다(diff 0). 이번 변경은 team-kit 파일을 건드리지 않았다.
- 실제 기록장 스레드 수: 293 → 293.
- 코드를 읽었다.
  - REQ-AR-05: `_session_row`가 source·chat_id·thread_id를 읽기 전용으로 가져온다. `_thread_recipients`는 승인 채널이 아니거나 고객 대화가 일치하지 않으면 `None`(검사 안 함)이고, 상태를 못 읽으면 예외를 낸다. `_recipient_problem`은 상태를 못 읽었을 때 보내기는 거부하고 초안은 경고 뒤 통과시킨다. `_draft`에서 `@_guarded`를 빼고 같은 `InstagramError` 처리를 함수 안에 두었다. `_send_checked`는 `_reply_target` 바로 뒤에서 검사한다.
  - V1-02: `_APPROVAL_WATCHED`와 직접 `poll` 갈래가 지워졌다. 이제 `_after_approval_run`은 `_APPROVAL_RUNS` 정리를 기다리기만 한다.
- 시험: AT-AR-14~18이 파일에 있다. AT-AR-14는 등록된 처리기를 거치고 hejo·slack 두 형식을 쓴다. 구현자 보고의 mutation 3개를 확인했다(수신자 검사 제거 → 실패).

### 설계와 달라진 점 판정
- (가) `_session_source`를 넓히지 않고 `_session_row`를 새로 두고 `_session_source`가 그것을 쓰게 했다. 기존 반환형을 지키는 방식이며 원본은 하나다. **수용**.
- (나) `_send` 검사 위치가 spec의 "피드 대기·`_recorded_draft`보다 앞"이 아니라 `_reply_target` 직후다. 수신자를 알아야 검사할 수 있으므로 spec의 문구가 틀렸다. 피드 대기 거부는 보내지 않고 끝나므로 안전에 영향이 없다. **수용**(spec 문구는 현재 명세 반영 때 고친다).
- (다) 고객 대화가 일치하지 않으면 검사하지 않는다. AC-14의 "고객 스레드가 아닌 세션"과 같은 처리다. **수용**.
- 상태를 못 읽었을 때의 `_send` 거부 문구는 구현자가 정했다. AC-16의 뜻(보내지 않음)에 맞으므로 **수용**한다.

### 설계 적합성(4.2)
- REQ-AR-01~05 모두 설계대로 구현됐다. 칸·원본은 spec 0절 그대로이고, 새 칸·장부·필드는 없다. 대체한 경로(DEVNULL stderr, 조기 종료 무알림, 직접 poll, `Popen` 실패 rewrite)는 같은 변경에서 지워졌다.

### 판정
- TASK-01 **완료**(증거 수준 2 + 원인 재현 3). 작업 전체는 **미완료**다. 남은 것은 TASK-02(서버 적용, AT-AR-20)와 사장 관측(AT-AR-21)이다.
- TASK-02 착수 주의: 운영 저장소 main은 기준 `836dc77` 뒤로 문서 커밋만 앞서 있다(구현 보고 기준 `bd34ee39`). TASK-02 ①에서 실행 원본 두 파일의 sha256이 기준값(`__init__.py` fbc8d88a…, `watch.py` 2fcf9a02…)과 같은지 확인한다.

## 3회차 (2026-11-28) — TASK-02 사전 확인에서 정당하게 멈춤 · 미완료

- 실행: ① 사전 확인(읽기)만 했다. ②~⑧, 서버·운영 저장소 변경은 0이다.
- 계획 담당 확인(읽기만):
  - 서버 `instagram-dm/__init__.py`의 sha256은 `8f4d2917462e…`이다. 이는 기준(`fbc8d88a…`)과 다르고 운영 저장소 main `43f0ee2a`(HEJO-BOOKING-UA)의 미러와 같다. 836dc77 이후 차이는 `BOOKING_USER_AGENT` 한 줄과 새 시험 `tests/test_booking_request.py`뿐이다. `watch.py`는 `2fcf9a02…`로 기준과 같다.
  - 후보 `db43cdc7`을 그대로 교체하면 다른 작업이 서버에 적용한 수정이 지워진다. 그래서 멈춘 것은 spec 5절 ①의 정해진 동작이다.
  - 구현 담당이 보고한 `git merge-tree`(HEAD 대 `43f0ee2a`)는 충돌이 없다. 바뀐 줄이 서로 겹치지 않는다(머리글 상수 495행 부근 대 승인 처리 2700행 이후·도구 처리기). 두 작업의 의도를 판단할 필요는 없다.
- 원인 분류: 기준 이동(다른 작업의 서버 적용). 구현 결함이나 설계 결함이 아니다.
- 판정: TASK-02 **미완료(보류)**. 보완 계획은 이렇다. (1) 운영 저장소 main `43f0ee2a`를 worktree 브랜치에 merge한다(rebase·force 금지). (2) instagram-dm·team-kit 전체 시험을 다시 돌린다. 새 시험 `test_booking_request.py`도 포함된다. (3) 후보 sha256을 다시 만든다. (4) 새 기준값(`__init__.py` 8f4d2917…, `watch.py` 2fcf9a02…)으로 TASK-02 ①~⑧을 다시 한다.
- verdict: path `docs/changes/HEJO-APPROVE-RESULT-20261128/verdict.md`, judgement 미완료, condition 교차 모델.

## 4회차 (2026-11-28) — TASK-02 완료 · 구현·서버 적용 완료(사장 관측·푸시 남음)

- 실행: 후보 브랜치에 운영 저장소 main `43f0ee2a`를 `--no-ff`로 merge했다(충돌 0, 병합 커밋 `458399e1`). 재시험 뒤 서버에 적용했다. 순서는 ①~⑧이고, 재시작 1회, 롤백 0회다. 운영 저장소 main 커밋은 `ffba5e3f`(미러 4파일 + `ops-targets.md`)다.
- 계획 담당 확인(읽기만):
  - 서버 `__init__.py`·`watch.py`의 sha256(`7e9690b931e3…`·`4a61236fcd71…`)이 운영 커밋 `ffba5e3f`과 후보 `458399e1`과 같다. 서버 파일에 `BOOKING_USER_AGENT`(다른 작업)이 남아 있다. `ffba5e3f`은 `43f0ee2a`을 조상으로 포함한다.
  - 게이트웨이 pid 19798은 23:03:11에 시작했다(교체 23:03:06 뒤). `gateway.error.log`의 새 줄은 매 재시작 나오는 텔레그램 비활성·재시작 알림 두 종류뿐이다.
  - AT-AR-20(`at-ar-20.log`): 하위 프로그램은 실패하던 바로 그 도구 Python으로 돌았다(PYTHONPATH 항목 3개). 종료 1이었고 stderr는 0줄이다. 실제 직원 홈 로그에 `approve: no thread for at-ar-20-…`가 1줄 남았다(23:03:47, 직접 확인). 자리 표시 폴더 로그는 4줄 그대로, `instagram-dm-sent.jsonl`은 958줄 그대로다. **원래 결함(자리 표시 홈)이 실제 환경에서 사라졌다.** 증거 수준 3이다.
  - 재시작 뒤 실제 사장 승인은 아직 없다(기록장 확인). AT-AR-21(사장 관측, 증거 4)은 다음 실제 승인 때 확인한다.
- 시험(구현 담당 실행, 로그 확인): 병합본 instagram-dm은 774 passed, 기준 대비 변경·누락 0이다. team-kit은 기준과 같다. 기록장은 293 → 293이다.
- 계획 담당 추가: 운영 저장소 `docs/흑우.md`에 동작·되돌리기를 기록했다(커밋 `d62c8180`, `git commit --only`, pre-commit airport-check 통과).

### 설계 적합성(4.2)
- spec 4판의 REQ-AR-01~05와 5절 적용 절차대로 했다. 원본은 실행 원본이고, 미러는 `./sync`로 맞췄다. 다른 작업의 미커밋 변경은 커밋에 넣지 않았다. 새 칸·두 번째 원본은 없다.

### 판정
- TASK-01·TASK-02 **완료**. 작업 전체 판정은 **완료**(구현·서버 적용 기준)다. 다만 최종은 아니다. 남은 것은 넷이다.
  1. 푸시 승인: 운영 저장소 `origin/main` `836dc77` → `d62c8180`(빨리감기).
  2. 사장 관측 AT-AR-21: 다음 실제 초안 승인·거절 때 그 스레드에 결과 글 하나가 보이는지 확인한다.
  3. 사장 결정 대기: 자리 표시 폴더 `profiles/(no-customers-agent)/` 삭제. 서버의 미전송 초안 3개(소급 전송 없음)는 사장이 처리한다.
  4. 보관 원본(`.build/approve-result/backup/`) 삭제는 AT-AR-21 뒤에 한다.
- verdict: path `docs/changes/HEJO-APPROVE-RESULT-20261128/verdict.md`, judgement 완료, condition 교차 모델.
