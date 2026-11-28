## 구현 인계: HEJO-APPROVE-RESULT TASK-01 / 승인 결과가 보이게(직원 쪽)

1. **받은 설계:** [handoff.md](handoff.md) 9절 TASK-01, [spec.md](spec.md) 3판, 수락 시험 `tests/acceptance/HEJO-APPROVE-RESULT.md`. base_commit = 운영 저장소 `836dc77e9d77059c8205d1bc84c8edaf0f8b9ef8`(서버 실행 원본과 sha256 일치를 이번에도 확인). 위험도 고위험, 증거 수준 2 + 원인 재현 3, 연합개발.
2. **구현자 판단 상태:** 구현 완료(검증 판정은 검증 역할). 멈춤 조건에 걸리지 않았다(원인이 본체·설치본·Python 선택 규칙·시설 파일에 없음).
3. **변경 후 구조:** 사전 처리기가 `_approval_command`로 하위 프로그램을 띄우고(stderr는 직원 로그 파일), 부모 확인 작업 하나가 `poll()`로 끝을 기다려 종료 ≠ 0이면 `outcome_unknown`으로 결과 알림을 올린다. `watch.py`의 `approve`·`reject`·`show`는 모든 갈래에서 `_approval_notice`(= `_result_notice` 한 번)를 부르고 종료 0, 알림을 시도하지 못하면 종료 ≠ 0이다. 자리 표시 홈이면 `main`이 종료 3으로 멈춘다. 칸 배치는 spec 0절 그대로이고 새 칸·장부·필드는 없다.
4. **더한 것 / 뺀 것** (모두 `hermes/profiles/black-cow/plugins/instagram-dm/`, 후보이며 서버 실행 원본 교체는 TASK-02):
   - `__init__.py`: `_approval_command`(PYTHONPATH를 덮어쓰지 않고 확장), `_approval_stderr`, `_watch_approval_run`·`_start_approval_watch`·`_APPROVAL_TASKS`·`_APPROVAL_WATCHED`, `_after_approval_run`(감시자가 있으면 정리를 기다림), 사전 처리기의 `Popen` 블록(실패 → 알림 + `skip`), `refuse_button`에 대화 id 전달. 지운 것: `Popen`의 `stderr=DEVNULL`, PYTHONPATH 덮어쓰기, `Popen` 실패 때의 `rewrite + APPROVAL_NOTE`.
   - `watch.py`: `_home_problem`(종료 3)·`_state_lock(timeout)`·`_approval_notice`·`_found`·`_gateway_notice`·`outcome_unknown`·`start_failed`·`refuse_button(…, conversation_id=None)`·`_settle_approval`(main의 승인 갈래)과 문구 상수. `approve`·`reject`·`show`를 spec 3절대로 고쳤다(초안 없음·옛 초안·바뀐 초안·거절·다시 보일 초안 없음 모두 알림 + 종료 0, `reject`·`show`·`approve`의 스레드 없음은 종료 1, 보낸 뒤 장부 정리 예외는 로그만).
   - 시험: `tests/test_approval_result.py` 새 파일(68개, 슬랙·hejo 둘 다).
   - 시설(`team_registry.py` 등) 변경 없음, `consumers.txt` 없음, 기존 시험 파일 변경 없음.
5. **설계와 달라진 점 / 판단한 것** (모두 계획 담당 확인 바람):
   - **원인 확정(cause.log):** 가정이던 홈 해석 실패 원인을 재현으로 확정했다. 게이트웨이는 도구 Python으로 돌고 의존 패키지는 `PYTHONPATH`(본체 폴더 + site-packages)로 얻는다. 사전 처리기가 하위 프로그램 환경에서 이 값을 본체 폴더 하나로 덮어써서 YAML 모듈을 못 불러 명부가 비고 `(no-customers-agent)`로 풀린다. 물려받은 `HERMES_TEAM_FILE`·`HERMES_OWNER_POLICY_FILE`은 게이트웨이 환경에 없어 원인이 아니다. 12:12에 시작된 이유(실행기 변경)는 [추정]이다.
   - **고친 방식:** 사전 처리기의 환경 구성만 고쳤다. 기존 `PYTHONPATH` 항목을 이어 붙이고, 환경에 없을 경우를 대비해 게이트웨이 `sys.path`의 `site-packages`를 더한다(본체 폴더가 맨 앞). `gateway_python.newest`·`hermes-run`·본체는 건드리지 않았다. 게이트웨이 `os.environ`의 런타임 값은 읽을 수 없어서(ps는 시작 시점 값만 보임) 실제 증명은 TASK-02의 AT-AR-20이다.
   - **`_after_approval_run`의 대비 경로:** 감시자가 등록된 실행은 정리를 기다리고 `poll`하지 않는다. 감시자 없이 `_APPROVAL_RUNS`에 직접 들어간 항목(기존 시험 `test_instagram_dm.py`의 두 시험)은 예전처럼 스스로 `poll`한다. 운영에서는 모든 실행에 감시자가 있어 이 갈래에 닿지 않는다. 이 갈래를 없애려면 기존 시험 세 개의 구성을 고쳐야 한다(AC-11이 허용한 AT 번호 주석 변경). 기존 시험을 그대로 통과시키려 남겼다. 지울지는 판정 담당이 정해 달라.
   - **spec에 문구가 없던 갈래:** `reject`의 "확인하지 못했어"는 "거절을 처리했는지 확인하지 못했어. 인스타그램 앱에서 `<고객>` 대화를 확인해 줘. 다시 보내지는 않아.", `reject`·`show`의 "시작하지 못했어"는 각각 "거절을 처리하지 못했어. 보내기 프로그램을 시작하지 못했어. 같은 초안 글에서 다시 거절해 줘."·"초안을 다시 보여 주지 못했어. 보내기 프로그램을 시작하지 못했어."로 정했다(approve는 spec 문구 그대로). 거절에 "보냈는지"를 쓰면 고객에게 나간 것으로 읽혀서다.
   - **초안 없음 구분:** 키가 등록 초안에 없을 때 다른 초안이 남아 있으면 "그 사이 초안이 바뀌었어"(옛·바뀐 초안), 초안이 하나도 없으면 "보낼 초안이 이미 없어"를 올린다(AC-06 해석).
   - 같은 승인이 두 번 전달되면 두 번째가 "보낼 초안이 이미 없어" 알림을 올린다(AC-06의 의도된 결과).
6. 6절 형태·임시 코드: 없음.
7. **변경 성격:** 의미 변경(실패를 알림으로 드러냄). 고객 전송 판정은 그대로다. 비교 증거: 기존 시험 기준 로그 대 후보 로그가 같고(`compare.py`, AT-AR-11), 모든 비전송 갈래에서 `_deliver` 0회(AT-AR-12).
8. **시험:** 보호 계약은 파일 안 AT 번호 주석으로 표시했다. 요약: 환경 확장·실제 하위 프로그램의 직원 홈 해석(01), 자리 표시 홈 종료 3·무쓰기(02·02a), 보냄·못 보냄 알림 하나(03·04), 장부 정리 예외 5종(03b), 거부 버튼 알림·실패 격리·슬랙 중복 없음(05~05c), 초안 없음·바뀜(06), 거절·다시 보이기(07), 예외 알림·종료 코드(08a·a2), 부모 확인(b~e), 한 곳 기다림·정리·두 번째 승인(f), 잠금 포기(g), 표시 재시도(09), stderr 로그(10), 무전송(12), 루프 비차단(13). **mutation:** `PYTHONPATH` 확장을 본체 폴더만으로 되돌리면 환경 시험이 실패하고, 부모 알림의 `to_thread`를 직접 호출로 바꾸면 잠금 비차단 시험이 실패했다(복원 확인). **한계:** 하위 프로그램을 패키지 없는 Python으로 띄워 원래 결함을 재현하는 시험은 시험 가드가 `sys.path`를 되돌려 넣어 불가능하다. 그 증거는 `cause.log`(A·B·C)와 TASK-02 AT-AR-20이다.
9. **실행한 검증** (로그: `.build/approve-result/`, worktree `../.worktrees/hermes-hejo-jino-approve-result-20261128`):
   - 원인 재현(증거 3, 읽기 전용): `cause.log`. 게이트웨이 pid의 환경 변수 이름 목록과 네 값만 출력, 실제 서버 Python으로 `team_file()`·`roster()` 키·`home_of_access`·`_WARNED` 출력. A(현재 방식) = 명부 비어 자리 표시 홈, B(대조) = 정상, C(PYTHONPATH 유지) = 정상.
   - 기준 시험: `baseline-idm.log` 687 통과, `baseline-teamkit.log` 5607 통과·10 실패·6 건너뜀(임시 HERMES_HOME에서의 환경 의존 실패: `test_hna*` 8, `test_live_soul` 2. 후보 변경과 무관).
   - 후보: instagram-dm 755 통과(= 687 + 신규 68, `compare.py`로 기준 목록과 변경 0). team-kit 전체: 5607 통과·10 실패·6 건너뜀으로 기준과 같고, 통과·실패 목록 변경 0(`compare-teamkit.log`). 둘 다 `compare-idm.log`·`compare-teamkit.log`에 기록.
   - `./airport-check`: 종료 0(`airport-check.log`), 스냅샷 모드 기준 대 후보 동일(boundary 80, 줄일 수 있음 33, `airport-check-snapshot.log`).
   - 실제 기록장: 시험 전후 스레드 수 292 = 292(`journal-before.txt`·`journal-after.txt`). 줄 수 1776 → 1787은 시험 시간대의 실제 hejo 사용으로 늘었고 시험 가드의 "live guard: 0 monitored paths changed"가 두 번 확인했다. 자리 표시 홈 폴더·실제 직원 로그는 그대로(로그 4줄)이며 실제 직원 홈에 `instagram-dm-approval.stderr.log`는 없다.
   - 하위 에이전트는 쓰지 않았다(직접 구현).
10. **미검증 범위·남은 위험:** (가) 서버 실제 게이트웨이에서 새 `PYTHONPATH`가 도구 Python 하위 프로세스에 통하는지는 TASK-02 AT-AR-20 전까지 [미실행]. (나) hejo 알림이 앱 섬·카드에서 어떻게 보이는지(문 변경 없음, 기존 결과 알림과 같다고 가정). (다) 게이트웨이 `os.environ["PYTHONPATH"]` 런타임 값은 확인하지 못했고, 코드는 `sys.path`의 site-packages로 이를 보완한다. (라) AC-09 남는 빈틈(재시작 겹침 0개·잠금 30초 초과 0개·신호 사망 2개)은 spec 그대로다.
11. 범위 밖 기술 부채: GAP-AR-01(다른 고객 초안, 계획상 범위 밖). team-kit 시험 기준에 이미 실패 10건이 있다(환경 의존).
12. **검증 역할이 봐 줬으면 하는 곳:** (가) `_after_approval_run`의 감시자 없는 대비 갈래를 둘지(5절). (나) `refuse_button`·`outcome_unknown`·`start_failed`가 같은 `_gateway_notice`를 쓰는 구조와 잠금 포기 의미(경고 로그, 알림 0개). (다) `_settle_approval`이 `_notice_tried`·`_approval_found` 전역으로 "알림 시도함·스레드 찾음"을 가르는 방식이 spec 4.2의 "프로세스 안 표지 하나"에 맞는지(표지가 둘). (라) 문구가 비어 있던 `reject`·`show` 갈래 문구.
13. **검토 대상 코드 상태:** 브랜치 `hermes-hejo-jino-approve-result-20261128`(운영 저장소 worktree `../.worktrees/hermes-hejo-jino-approve-result-20261128`), 커밋 `0e75b258f62a4e3db65adbfffd37ab5fa17b1a68`(base `836dc77`). 후보 패치·파일별 sha256: 같은 worktree `.build/approve-result/candidate/`(`candidate.patch`, `tests.patch`, `files/`, `SHA256.txt`).
    - sha256(`__init__.py`): 전 `fbc8d88a…bdca5`(= 서버 실행 원본) 후 `28a65729…a5`. `watch.py`: 전 `2fcf9a02…3bf1`(= 서버 실행 원본) 후 `4a61236f…b813`. 전체 값은 `SHA256.txt`.
    - TASK-02에서 사전 확인할 것: 서버 실행 원본 sha256이 위 "전" 값과 같을 것. 교체 대상은 `__init__.py`·`watch.py` 두 파일뿐이고 롤백도 두 파일이다.
    - 운영 저장소 main(`bd34ee39`)은 base 이후 문서만 바뀌어 두 파일에 변화가 없다. 운영 저장소 main에 얹는 일은 TASK-02 몫이다.

---

## 2회차 보완 (검증 1회차 판정 V1-01·V1-02) — 2026-11-28

1. **받은 설계:** [verdict.md](verdict.md) 1회차, [spec.md](spec.md) 4판 REQ-AR-05(AC-13~17)·4.2b, 수락 시험 AT-AR-14~18. 기준 커밋 `0e75b258f62a4e3db65adbfffd37ab5fa17b1a68`, 보완 커밋 `db43cdc7c828768641b75a69ec6fe12a6a3b58d2`(같은 브랜치 `hermes-hejo-jino-approve-result-20261128`, 시설·`watch.py` 변경 없음). 구현자 판단 상태: 구현 완료.
2. **V1-01 REQ-AR-05 (`__init__.py`):**
   - `_session_row(session_id)`: `state.db`를 읽기 전용으로 열어 source·chat_id·thread_id를 한 번에 읽는 함수 하나. `_session_source`는 이 함수의 `source`만 돌려주는 얇은 보기로 남겼다(피드 도구와 기존 시험이 문자열 반환형을 쓰고 있어 반환형을 넓히지 않았다).
   - `_thread_recipients(session_id)`: 세션 chat_id가 승인 채널이고 thread_id가 같은 플랫폼 고객 대화의 `ts`·`earlier`에 있으면 `{recipient_id: username}`. 그 밖은 `None`(검사 없음). 여러 대화에 걸치면 그 집합, 일치하는 대화가 없으면 `None`. 상태 파일·채널을 못 읽으면 `_ThreadStateUnreadable`.
   - `_recipient_problem`: 수신자가 집합 밖이면 AC-13 문구(여러 명이면 이름마다 백틱). 못 읽음이면 `_draft`는 경고 로그 한 줄 + 통과, `_send`는 거부("이 스레드의 고객을 확인하지 못해서 보내지 않았어. 잠시 뒤 다시 시도해 줘.").
   - `_draft`: `@_guarded`를 빼고 `session_id`를 받는 래퍼(`_draft_checked`)로 바꿨다(`_send`/`_send_checked`와 같은 모양). `InstagramError` → `ok:false` 처리는 래퍼 안에 있다. `_guarded` 자체는 그대로.
   - 검사 자리: `_draft_checked`·`_send_checked` 모두 `_reply_target` 직후, `_reply_target`의 일반 오류(길이·24시간 중복)보다 앞, `_record_draft`·승인 검사보다 앞.
3. **V1-02:** `_after_approval_run`의 "감시자 없는 실행 직접 poll" 갈래와 그 표시용 `_APPROVAL_WATCHED`를 지웠다. 이제 이 함수는 `_APPROVAL_RUNS` 항목이 사라지기를 기다리기만 한다(`poll` 호출처는 `_watch_approval_run` 하나). 이 갈래에 기대던 기존 시험 3개(`test_instagram_dm.py`의 `test_the_next_message_waits_for_the_send_the_approval_started`·`test_a_send_that_never_ends_stops_holding_the_message`·`test_the_next_message_also_waits_while_the_approval_is_still_being_checked`)는 구성만 고쳐 `_start_approval_watch`를 거치게 했고 AT-AR-08f 주석을 달았다. 두 번째 시험은 루프가 끝나면 감시자가 취소되며 항목이 지워지므로, "기다림을 그만둘 때 항목이 아직 남아 있음"을 루프 안에서 확인하도록 위치만 옮겼다(기대 의미 같음).
4. **설계와 달라진 점·판단:**
   - 인계 지시의 "피드 대기·`_recorded_draft`보다 앞"은 코드 순서상 `_reply_target`보다 앞이라 수신자를 알 수 없다. 그래서 "`_reply_target` 직후, `_record_draft`·승인 검사 앞"으로 구현했다(`_send`의 피드 대기 거부와 `_recorded_draft`의 "기록된 초안 없음" 거부는 어느 쪽이든 보내지 않는다).
   - `_session_source`는 반환형을 넓히지 않고 `_session_row`를 새로 두었다(위 2번). spec의 "함수 하나"는 읽기 함수 하나로 충족했다.
5. **시험:** `test_approval_result.py`에 14개 추가(총 82개, 슬랙·hejo 형식 각각 id 17자·36자). AT-AR-14(실제 `register`가 넘긴 `_draft` 처리기, `username`·`recipient_id` 둘 다), AT-AR-15(7가지 경우), AT-AR-16, AT-AR-17(1)(2), AT-AR-18(거부 → 맞는 고객 초안 → 버튼 → 실제 `bind_button_draft` → `--approve` 인자로 `_settle_approval` → A에게 1회, 알림 하나). **mutation 3개:** (가) `_draft` 수신자 검사 제거 → AT-AR-14·17(1)·18 포함 10개 실패, (나) `_send` 검사 제거 → AT-AR-16·17(2) 포함 4개 실패, (다) 상태 못 읽음 때 `_send` 거부 제거 → AT-AR-17(2) 2개 실패. 모두 복원 확인.
6. **실행한 검증** (로그 `.build/approve-result/`, 접두어 r2): instagram-dm 769 통과(= 기준 687 + 신규 82, `r2-compare-idm.log`로 기준 목록 변경/누락 0), team-kit 전체 5607 통과·10 실패·6 건너뜀으로 기준과 같고 통과·실패 목록 변경 0(`r2-compare-teamkit.log`). `./airport-check` 종료 0(`r2-airport-check.log`, 실제 홈 기준), 스냅샷 모드 종료 0·boundary 80·줄일 수 있음 33으로 기준과 동일(`r2-airport-snapshot.log`). 실제 기록장 스레드 수 전후 293 = 293, 줄 수 1795 = 1795(`journal-before-r2.txt`·`journal-after-r2.txt`). 라이브 가드 "0 monitored paths changed".
7. **미검증:** 실제 서버에서의 세션 id·`state.db` 컬럼 형식(시험은 `sessions(id, source, chat_id, thread_id)`를 가정, 실제 컬럼은 읽기 전용 스키마 조회로 `source`·`chat_id`·`thread_id`가 있음을 확인) 그리고 hejo 세션의 `chat_id`가 `_approval_channel`과 같은지는 기존 `_answered_since`가 같은 가정을 쓰므로 따랐으나 실환경 관측 [미실행].
8. **검증 역할이 봐 줬으면 하는 곳:** (가) `_thread_recipients`가 일치 대화가 없으면 `None`(검사 안 함)인 점(사전 처리기와 같은 조건), (나) `_send`의 검사 위치(위 4번), (다) 못 읽음 때 `_send` 거부 문구.
9. **검토 대상 코드 상태:** 커밋 `db43cdc7c828768641b75a69ec6fe12a6a3b58d2`. 후보 패치·sha256 갱신: `.build/approve-result/candidate/`. sha256: `__init__.py` 전 `fbc8d88a…bdca5`(= 서버 실행 원본) 후 `c12dd3bb…7ca5`(전체 값 `SHA256.txt`), `watch.py` 변경 없음(`4a61236f…b813`). 서버 적용 대상 두 파일은 그대로 `__init__.py`·`watch.py`다.

---

## 3회차 TASK-02 — 사전 확인에서 멈춤 (2026-11-28 22:58, 서버 변경 0)

1. **멈춘 이유(spec 5절 ① 불일치):** 서버 실행 원본 `~/.hermes/profiles/black-cow/plugins/instagram-dm/__init__.py`의 sha256이 기준 `fbc8d88a…`이 아니라 `8f4d2917462ebb6f8c88b2f2714339000c93897f902683ec565f23c362383153`이다. 운영 저장소 main(`43f0ee2a`, HEJO-BOOKING-UA 서버 적용 기록)의 미러와 같고, `836dc77`과의 차이는 `BOOKING_USER_AGENT = "…"` 한 줄(`BOOKING_ITEMS_URL` 바로 아래)뿐이다. 그 작업이 22:50경 게이트웨이를 재시작하며 적용했다. `watch.py`(`2fcf9a02…`)와 `team_registry.py`(`9a93aceb…`)는 기준과 같다.
2. **하지 않은 것:** ②~⑧ 전부. 롤백 연습·보관·교체·재시작·`./sync`·운영 main 커밋·`ops-targets.md` 수정 없음. 후보 `db43cdc7`을 그대로 넣으면 `BOOKING_USER_AGENT` 줄이 사라져 BOOKING-UA 수정이 되돌아간다.
3. **읽기로 확인한 ① 값:** 게이트웨이 pid 12291, 시작 22:50(현재 22:58, 300초 초과). 대기 초안 키 3개(`a2930408` 15:28·`e0f3f9e5` 19:59·`292f204a` 21:59), `instagram-dm-sent.jsonl` 958줄. 키 `292f204a`는 수신자가 현재 어느 고객 대화(스레드 상태)에도 없는 초안이다(21:59 잘못 만든 초안으로 추정, 지우거나 보내지 않음). `e0f3f9e5`는 스레드 `0c9fd17a…`(waa_summerbeer)에 보인 초안이다. 처리 중 턴 없음은 로그 시각만으로 보았고 마지막 `gateway.log` 활동은 22:52 디스코드 맞추기였다.
4. **제안:** 후보 브랜치에 `43f0ee2a`를 병합한다. `git merge-tree`로 충돌 없음(결과 트리 `1b28722…`)을 확인했다. 병합본의 `__init__.py` sha256이 새 후보가 되고 기준은 `8f4d2917…`이 된다. 병합 뒤 instagram-dm·team-kit 전체 시험, `./airport-check`(스냅샷 포함), 기록장 전후 수를 다시 보고 TASK-02를 이어간다. 병합 커밋과 새 기준은 계획 담당 승인 뒤에만 만든다.

---

## 4회차 병합과 TASK-02 서버 적용 — 2026-11-28 23:03

1. **병합:** 운영 main이 아직 `43f0ee2a`인 것을 확인하고 후보 브랜치에 `git merge --no-ff 43f0ee2a`를 했다(충돌 0). 병합 커밋 `458399e1da6c73262c26736ae731fd486df609a3`(부모 `db43cdc7`·`43f0ee2a`). `BOOKING_USER_AGENT` 줄이 살아 있음을 확인했다.
2. **병합본 시험:** instagram-dm 774 통과(= 기준 687 + 내 82 + main의 `test_booking_request.py` 5, 기준 목록 변경·누락 0, `r3-compare-idm.log`). team-kit 5607 통과·10 실패·6 건너뜀으로 기준과 같고 목록 변경 0(`r3-teamkit.log`, `r3-compare-teamkit.log`). 스냅샷 모드 `./airport-check` 종료 0(boundary 80, `r3-airport-snapshot.log`). 기록장 시험 전후 lines 1795·threads 293 동일. candidate/ 패치·sha256을 병합 커밋 기준으로 다시 만들었다(`SHA256.txt`: `__init__.py` 전(서버) `8f4d2917…` → 후 `7e9690b9…7482c`, `watch.py` `2fcf9a02…` → `4a61236f…b813`).
3. **서버 적용(spec 5절 ①~⑧, 결과 기록은 운영 저장소 `ops-targets.md`):**
   - ① 사전 확인 통과: 실행 원본 sha256 = 새 기준(`8f4d2917…`·`2fcf9a02…`), 게이트웨이 시작 22:50(12분 경과), 처리 중 턴 없음. 대기 초안 키 3개·`sent.jsonl` 958줄 기록. 잘못 만든 초안은 `292f204a`(21:59, 수신자가 어느 고객 대화에도 없음)로 읽기만 하고 그대로 뒀다.
   - ② 0700 임시 사본에서 롤백 연습(바이트 동일 복원), ③ 원본 보관(`.build/approve-result/backup/`, 0700, `SHA256.txt`), ④ 23:03:06 `__init__.py`·`watch.py`·`tests/test_instagram_dm.py`·`test_approval_result.py`·`test_booking_request.py`(main 시험이 sync로 지워지지 않게 복사)를 임시 파일 + 이름 바꾸기로 교체(644, sha256 = 후보), ⑤ `hermes-plugin-store --check` 종료 0.
   - ⑥ `hermes --profile default gateway restart` **1회**(23:03:09, 종료 0). 새 pid 19798, 시작 23:03:11 > 교체 23:03:06. 23:03:23~26 hejo·slack·photon·discord와 프로필 5개 연결, "Gateway running with 14 platform(s)". `gateway.error.log` 새 줄은 매 재시작의 같은 두 줄뿐. 롤백 0회.
   - ⑦ AT-AR-20 통과(`at-ar-20.log`): 실제 게이트웨이 환경(출력 안 함)과 그 도구 Python으로 실행 원본의 `_approval_command`를 써서 없는 대화 id에 `--approve` → 종료 1, 직원 홈 로그 `approve: no thread` 1줄(0→1), 자리 표시 폴더 로그 4줄 그대로, `sent.jsonl` 958줄 그대로, 기록장 새 글 0, 대기 초안 키 3개 그대로. 이것으로 [미검증]이던 "서버 도구 Python 하위 프로세스에서 새 `PYTHONPATH`가 통함"을 확인했다(child PYTHONPATH 항목 3개, 명부가 읽혀 올바른 홈으로 풀림).
   - ⑧ `./sync` 종료 0(수집 변경은 미러 4파일뿐), `./airport-check` 종료 0, 운영 저장소 main 커밋 `ffba5e3f64b720df9e4ee209f3a570ae9ed4b07f`(`git commit --only`, 5경로: 미러 4파일 + `docs/changes/HEJO-APPROVE-RESULT-20261128/ops-targets.md`. 다른 작업의 미커밋 변경 `MEMORY.md`·`rules.json` 등은 담지 않았다). 서버 5파일 sha256 = 미러 = 커밋 확인. 원격 `main`은 아직 `836dc77`(푸시 안 함).
4. **하지 않은 것:** 실제 고객 전송, 미전송 초안 재전송·삭제, 자리 표시 폴더 삭제, git push. 수신자 제한(REQ-AR-05)과 결과 알림(AT-AR-21)은 실제 초안 승인 때 사장 관측이 남아 있다.
5. **남은 정리:** 보관 원본(`.build/approve-result/backup/`)은 작업 판정 뒤 삭제. 운영 main `ffba5e3f`는 로컬 커밋이며 푸시는 사용자 승인 몫.
6. **메모:** 병합 커밋 `458399e1`은 운영 main에 직접 올라가지 않았다. main에는 같은 파일 내용을 `./sync`로 새로 커밋했다(미러 sha256 = 병합본).
