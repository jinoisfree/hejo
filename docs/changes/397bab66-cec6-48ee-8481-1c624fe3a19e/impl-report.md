# HEJO-ROOM-SERVER-LINE 구현 보고

작업 ID `397bab66-cec6-48ee-8481-1c624fe3a19e` · 인계서 `handoff-s0.md` 5판 · 구현·자체 시험 담당 보고. 제품 코드·시험·기존 브랜치·패치는 바꾸지 않았다. 경로는 저장소 상대 경로와 자리표시자(`<S0 산출물>`·`<HOME>`·`<릴리스 폴더>`·`<서버 기준 worktree>`·`<공개 기준 worktree>`)만 쓴다.

## S0 · 서버 쪽 차이 목록과 시험 기준선

### S0.0 결론 한눈에

| AC | 결과 | 한 줄 |
|---|---|---|
| 00a 차이 목록 | 표 작성(214행). 기대 파일 집합과 일치 | ①41파일·②15파일·③패치 4종×6파일 모두 표에 있음. 덩어리 누락 0(스크립트 대조). 분류 (가)107 (나)44 (다)61 (라)2. 패치 SHA 4종 일치 |
| 00b 시험 처분 | 표 작성(28파일) | 이식 17·폐기 8·공개 대체 2·(라)보존 1. 개별 판단 쟁점은 S0.8 |
| 00c 설치 4파일 판 | 독립 기대값 3건 모두 일치 | 제안 판 = 64a20c7(검사기 하나만 갈림). SHA-256 표 있음 |
| 00d 시험 기준선 | E_GD 차이 0 · E_PUB 차이 0 · H_OPS 차이 0 | 완전성 등식·수집 오류 0·결과 없음 0·`.exit` 기록 모두 성립. XML 대조 불일치 0 |
| 00e 시간 제약 | 목록 25노드(서버 17·공개 25) 실행 전 확정 | 2초 이상 목록 밖 노드는 "분류 누락 후보"로 보고(서버 전체 8·GD 7·공개 8, S0.6) |
| 00f 공개 기준 | 표·보고에 개인값·절대 경로 0(자체 검사) | `scan_private` 신규 0 확인은 S0.7 |

판정은 계획 담당이 한다. 이 보고서는 수락을 선언하지 않고 증거와 차이를 적는다.

### S0.1 환경과 격리

- worktree: 서버 기준 `<서버 기준 worktree>` = detached `73f31ef5c9382ef3498767f92cecf248656fd412`, 공개 기준 `<공개 기준 worktree>` = detached `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`. 둘 다 새로 만들었고 시작·종료 때 `git status --porcelain` 0건(종료 때도 0건 확인). 기존 worktree는 쓰지 않았다.
- 실행기: 각 worktree의 `<S0 산출물>/run.sh`(새로 작성, 참조 `run-gd.sh` 미사용). `HERMES_HOME`·`TMPDIR`·pytest `--basetemp`는 실행마다 `mktemp -d <짧은 임시 루트>/hjs0.XXXXXX`로 만들고 자기가 만든 것만 지움(실행 뒤 `<짧은 임시 루트>/hjs0.*` 0개 확인). 경로 길이 16자(AF_UNIX 한도 안), `<S0 산출물>/*.env.used`에 기록.
- 환경: Hermes 시험 venv의 Python 3.14.7, pytest 9.1.1, 플러그인 anyio 4.14.2·asyncio 1.3.0(strict, 기본 loop scope function). venv·`PYTHONPATH` 실제 값은 `<S0 산출물>/env.resolved`(추적 안 함)에만 있다. 참조 `env.sh`는 source하지 않고 값만 옮겼다.
- 결과 원본: 실행기의 pytest 플러그인(`<S0 산출물>/s0_report.py`, 시험 파일 아님)이 `pytest_runtest_logreport`마다 JSONL 한 줄(nodeid·when·outcome·wasxfail 유무·longrepr 끝줄)을 쓰고, `pytest_collectreport` 실패·수집·`--deselect` 노드도 기록한다. 노드별 최종 유형은 인계서 규칙(setup·teardown failed → error, call passed+wasxfail → xpassed, skipped+wasxfail → xfailed, 나머지는 call 결과)으로 `<S0 산출물>/analyze.py`가 계산했다. junit XML과 노드마다 대조해 `<이름>.xml-diff`에 남겼다.
- GD 시험 입력 격리: 참조 운영 클론 전체를 `cp -a`(`.git`·추적 안 하는 파일 포함)로 실행마다 새 `mktemp -d` 아래에 복사하고 `HEJO_TEAM_KIT_LIB`를 사본 안 `hermes/plugin-store/team-kit/lib`로 줬다(서버 GD 8파일·서버 전체·공개 전체 3번 모두 같은 방식). 사전 확인(`<S0 산출물>/*.gd-input-check.txt`)은 세 번 모두 통과했다:
  - 사본 HEAD = `5fc52892650f064b6c699181bee941e25bc350c9`
  - `git status --porcelain` = 추적하지 않는 `hermes/bin/hermes-room-request` 한 줄
  - 사본에서 `legacy.team.commit`(`8bf1ef46d12aae051b61e07d6632a08a6bb95831`)의 `git cat-file -e` 성공, 서버 기준 worktree에서 `legacy.hejo.commit`(`a3df84e48fae8b36c27a572a5ee36247cc46acf3`) 성공
  - `hermes/bin/{hermes-plugin-store,hermes-skill-assemble,hermes-soul-assemble,hermes-room-request}` 존재
  - 원본·사본 파일 목록 SHA-256 동일(`37612610b1531734e381b2982af0e0d6a2d57a87e57035b57ac0ad02d774e747`)
  - 실행 뒤 원본 클론의 같은 SHA와 `git status`가 실행 전과 같음(세 번 모두). 원본 무변경.
  - 참고: 클론의 `.git`은 `objects/info/alternates`로 운영 저장소 객체 저장소를 읽기 전용으로 참조한다(`cp -a`가 그대로 복사). 시험은 이 객체를 읽기만 하며(`git archive`·`cat-file`) 원본 SHA·status는 변하지 않았다.
- 실행 명령(재현): `<서버/공개 기준 worktree>/<S0 산출물>/drive.sh <ops|public> <이름> <pytest 대상...>` → `prep_clone.sh`(사본·사전 확인) → `run.sh run`(`python -m pytest <대상> --deselect …(timebound.txt) -p no:cacheprovider -p s0_report -o asyncio_default_fixture_loop_scope=function --junitxml=<이름>.xml --durations=0 -v --basetemp=<임시>`). 실제 명령은 `<이름>.cmd`, 종료 코드는 `<이름>.exit`, 로그는 `<이름>.log`.

### S0.2 AC-RSL-00a 차이 목록

**기대 집합 대조(독립 재현, `git diff --numstat`)**: ① `git diff a609eb3 c0fda0d -- gate install schemas tests | awk '$2>0'` = 41파일(gate/ 15: `__init__`·`adapter`·`command`·`connection_manager`·`connection_runtime`·`connections`·`discord`·`history_queries`·`journal`·`local`·`rooms`·`server`, 시험 `conftest`·`history_transport_app`·`test_owner_query`; 서버만 가진 시험 2; install/ 4; schemas 1; tests/acceptance 문서 3·시험 16) — 인계서 기대값과 일치. ② `git diff --numstat 73f31ef a609eb3` = 15파일 일치. ③ pr12 패치 4종 각 6파일. 표의 파일 집합이 세 비교 모두 기대 집합과 같음을 `<S0 산출물>/table/check_cover.py`로 확인했다(누락 0, 기대 밖 0).

**덩어리 완전성**: ①은 삭제가 있는 덩어리 132개 전부(전체 303개 중), ②는 15파일 전체 덩어리, ③은 패치별 26덩어리(rooms 5·journal 3·adapter 2·server 7·schema 7·시험 1)가 표의 덩어리 번호에 들어 있다. 덩어리 번호는 `git diff -U0`의 파일별 1부터 순서다(③은 `@@` 순서).

**패치 SHA-256**(`impl-report.md` PR-6·12 표와 대조): `pr12-ops-deployed` f1aeb2ad21e36162…, `pr12-ops-local` 420abec1e0aad239…, `pr12-public-main` 07f9f1adec9f538a…, `pr12-public` 5502110aca6094a4… — 4종 모두 기록과 같음. 4종은 파일 6개·덩어리 26개·변경 줄이 같고, `adapter.py`·`server.py`의 `@@` 줄 번호만 다르며 `server.py` 덩어리 5의 끝쪽 문맥만 두 갈래다.

**분류 개수**

| 표 | 비교 | 행 | (가) | (나) | (다) | (라) |
|---|---|---|---|---|---|---|
| G1 | ① gate 핵심 6파일 | 45 | 15 | 29 | 1 | 0 |
| G2 | ① 서버·연결·스키마·문 시험 | 33 | 18 | 6 | 9 | 0 |
| G3 | ① install·수락 시험·문서 | 61 | 9 | 5 | 47 | 0 |
| G4 | ② 73f31ef→a609eb3 | 45 | 42 | 0 | 3 | 0 |
| G5 | ③ pr12 패치 4종 | 30 | 23 | 4 | 1 | 2 |
| 합계 |  | 214 | 107 | 44 | 61 | 2 |

**서버 전용으로 이식이 필요한 것(다) 요약**
- Google 개인 계정 연결·해제: `gate/connection_manager.py`(`PUBLIC_KEYS`의 `disconnect_mode`, `perform`의 `oauth_poll`·`account_cancel`·`oauth_cancel` 세션, `forget_account` 검사, `execute`의 `team:google-personal` 분기), `gate/connection_runtime.py`(`account_status`·`account_cancel` 세션·`--disconnect-mode forget_account` 인자). 공개에는 없다(G2-011~018, G4-016).
- 사장 글 조회의 첨부 목록 `files`(`owner_message`): 공개에는 이 키가 어디에도 없다(G1-033, G2-029·032·033). 원본 커밋 8f6315c. 이식하면 공개 `gate/tests/test_owner_query.py` 기대값도 같이 고쳐야 한다.
- install 계열: Google 호환 검사기·지원 선언·`hejo-install`의 Google 쪽 +179줄·`hejo-release` +10줄 전부(G3-001~016). 공개 install에는 관련 문자열이 0건.
- 서버 전용 시험: GD 시험 9개 파일(280노드), `test_conn_manage.py`의 해제 인자 시험, `HEJO-GOOGLE-DISCONNECT.md` 문서(G3-017~061).
- 후보 a609eb3의 GD 시험 입력 갱신 두 가지(G4-044: `test_google_bundle.py` 72행 `roles`→`access`, G4-045: `test_google_legacy.py` `ps` 관측 대역 8줄)와 pr12 호환 시험 파일 전체(G5-028).
- (라) 2행(G5-018·019): `gate/server.py` `project`가 live `room` 프레임에 `revision`을 주입하는 pr12 패치 동작. 공개 c0fda0d에는 이 주입이 없고(welcome에만 `revision`), 의도적 제거를 입증하는 문서·커밋도 못 찾았다. 보존 원본 = `pr12-ops-local.patch`·`pr12-public-main.patch`(G5-019) 및 `pr12-ops-deployed.patch`·`pr12-public.patch`(G5-018), SHA는 위와 같다.
- 개인값이 보여 이식 대상에서 뺀 행: 0건("개인값 포함" 표시 0).

**(가) 중 시험 노드 근거가 없거나 약한 행**: 분류 (가)의 정의는 "공개 위치 + 공개 시험 노드"인데, 아래 16행은 코드는 공개 위치를 열어 같은 동작임을 확인했으나 그 분기를 직접 치는 공개 시험 노드를 찾지 못했다(행의 근거·비고 열에 사유 기록): G1-036, G1-041, G1-045, G3-031, G4-002, G4-005, G4-006, G4-009, G4-011, G4-013, G4-015, G4-017, G4-018, G4-019, G4-036, G5-016. 계획 담당이 (가)로 받아들일지 (라)로 내릴지 판단해 달라. 본 보고는 (가)로 두었다.

#### 표 ①-1 · gate 핵심 6파일(`__init__`·`adapter`·`command`·`journal`·`rooms`·`local`) 서버 후보(a609eb3)에만 있는 것

| 행ID | 파일 | 덩어리 | 행(함수·절) | 서버 쪽 동작 | 분류 | 근거(공개 위치·시험 노드·결정·이식 위치) | 비고 |
|---|---|---|---|---|---|---|---|
| G1-001 | gate/__init__.py | 1,2,3 | create_adapter | A는 `return HejoAdapter(config)` 한 줄. C는 HERMES_HOME 아래 bin의 방 카탈로그·방 요청 실행 파일 래퍼(RoomCatalogProcess, RoomRequestService)를 만들어 HejoAdapter에 주입(import os·get_hermes_home는 그 준비용 추가). | (나) | rw-public-design.md C-10(팩토리: 공개 register() 유지, create_adapter에 방 카탈로그·요청 서비스 주입) 및 커밋 beef4b2(방 작업실 통합 3). 공개 gate/__init__.py:3,10-31. 확인 시험: gate/tests/test_room_catalog_v1.py::test_factory_runs_v1_codec_and_projects_only_valid_items, tests/acceptance/test_telegram_remove.py::test_at_htr_01_registration | A의 동작(config만으로 어댑터 생성)은 사라지지 않는다. 생성자 주입 인자 기본값이 None(gate/adapter.py:64)이라 HejoAdapter(config)도 그대로 가능. 서버 전용 동작 없음 |
| G1-002 | gate/command.py | 1,2,3 | 모듈 문서·OutputTooLarge | A는 읽기 명령(deadlines·shelf) 전용 규칙 문서와 `class OutputTooLarge(Exception)`. C는 문서를 모든 명령 공용으로 바꾸고 signal import를 더하며 `OutputLimitExceeded(ValueError)`를 정의하고 `OutputTooLarge = OutputLimitExceeded` 별칭을 둔다. | (나) | rw-public-design.md C-6(공개 gate/command.py에 방 요구를 합친다, 두 번째 원본 금지)와 커밋 e9fb244(command.py 합침). 공개 gate/command.py:1-16(OutputLimitExceeded :12, 별칭 :16). 호출처 gate/deadlines.py:187, gate/shelf.py:140이 `except command.OutputTooLarge`를 그대로 쓴다 | 별칭이라 기존 except 절이 계속 동작. 상위 클래스만 Exception에서 ValueError로 바뀜(shelf.py:140 앞뒤 except 순서에 영향 없음 확인) |
| G1-003 | gate/command.py | 4,5,6,7,8,9 | run 본문 → capture 본문(spawn·읽기·정리) | A: run이 asyncio.create_subprocess_exec로 stdin DEVNULL·stdout PIPE·stderr DEVNULL로 띄우고 65536바이트씩 읽다 limit 초과 시 OutputTooLarge, 끝나면 wait. 취소·시간 초과 시 _reap로 정리. C: 같은 제한을 capture()가 프로토콜(_Output)로 구현하고 새 세션(start_new_session)으로 띄워 프로세스 그룹 전체를 정리한다. 입력 바이트·자식 소켓·exchange 인자가 더해졌다. | (나) | rw-public-design.md C-6와 커밋 e9fb244. 공개 gate/command.py:19-42(_Output), 44-64(_signal_group·_reap), 66-114(capture). 확인 시험: tests/acceptance/test_deadlines.py::test_at_td_12_continuous_stdout_is_reaped, tests/acceptance/test_shelf.py::test_at_sv_10_over_a_socket, gate/tests/test_room_shelf.py::test_shelf_reaps_only_its_processes_with_inherited_stdout[timeout] | A의 출력 상한 판정(누적이 limit 초과면 실패)·시간 제한·취소 때 자식 정리는 C에 모두 있고 더 엄격(그룹 SIGTERM→0.2초 뒤 SIGKILL). 서버 전용 동작 없음 |
| G1-004 | gate/command.py | 10 | _reap 삭제·run 래퍼 | A의 _reap(자식 terminate 후 파이프를 비우며 기다림, 0.2초 뒤 kill)을 삭제하고 run을 capture 호출 한 줄로 바꾼다. run의 시그니처(executable, arguments, home, timeout, limit)와 환경(HERMES_HOME, HERMES_DISABLE_LAZY_INSTALLS=1, PYTHONDONTWRITEBYTECODE=1)은 같다. | (가) | 공개 gate/command.py:117-123(run), 52-64(_reap가 프로세스 그룹 종료로 대체). run의 환경·시그니처가 A와 같다. 시험: tests/acceptance/test_deadlines.py::test_at_td_12[print("x"*600*1024)-invalid_response], tests/acceptance/test_shelf.py::test_at_sv_12_command_failures[import time;time.sleep(21)-timeout] | 자리를 옮겨 대체한 리팩터. 같은 함수명 _reap은 공개에서 transport·프로세스 그룹 기반(gate/command.py:52)으로 재작성 |
| G1-005 | gate/journal.py | 1,2,3,4 | import bisect·mkstemp·room_policy, atomic_write·fsync_directory | C가 bisect_right, mkstemp, room_policy(ROOM_POLICY_META 등) import와 module 함수 atomic_write·fsync_directory(임시 파일 쓰기→fsync→교체)를 더한다. A에는 대응하는 동작이 없다(추가만). | (나) | 에이전트 관리 기록장 정리: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열", 커밋 8e583a5(최신 공개 기준에 에이전트 관리 기능 통합). 방 정책 메타: 커밋 beef4b2와 rw-public-design.md C-5(기록장 메타 키 추가). 공개 gate/journal.py:3,11,14,20-40(atomic_write 20-31, fsync_directory 34-40) | 추가만 있는 덩어리. A 쪽 삭제 없음 |
| G1-006 | gate/journal.py | 5,6,8 | Journal.__init__·_recover·_index(room_delete): room_revisions·room_policies·room_delegations·has_compact_rooms | C가 방 개정 번호·정책·위임·1인 방 존재 여부 상태를 만들고 다시 읽을 때 초기화하며 방 삭제 때 지운다. A는 rooms와 deleted_rooms만 관리. | (나) | rw-public-design.md C-5, 에이전트 관리 방 개정 협상(HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열"), 커밋 8e583a5·beef4b2. 공개 gate/journal.py:59-62,119-122,148-152. 확인 시험: gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle, gate/tests/test_room_policy.py::test_room_policy_reopens_original_and_policy_records_in_one_journal | 추가만 있는 덩어리 |
| G1-007 | gate/journal.py | 7 | Journal._index (room 행 재생) | A는 room 행마다 `self.rooms[row["room"]["id"]] = row["room"]` 한 줄. C는 같은 대입(room = row["room"]; self.rooms[room["id"]] = room)을 유지하고 개정 번호(seq), 1인 방 여부, 방 정책·위임 메타 복호를 더한다. | (가) | 공개 gate/journal.py:131-143(`self.rooms[room["id"]] = room`은 :133). 시험: gate/tests/test_rooms.py::test_at70_room_lifecycle_broadcast_compatibility_and_seq, gate/tests/test_rooms.py::test_at70_delete_failure_cleanup_restart_and_late_output, gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen | A 동작은 그대로이고 확장(메타가 없으면 추가 단계는 건너뜀) |
| G1-008 | gate/journal.py | 9 | Journal.agent_cleanup_plan·clean_agent_rows | C가 에이전트 영구 삭제 때 기록장 행을 지우고 첨부 목록을 계산하는 메서드를 더한다. A에는 없다(추가만). | (나) | 에이전트 삭제: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열", 커밋 8e583a5. 공개 gate/journal.py:156-201(agent_cleanup_plan 156-173, clean_agent_rows 175-201). 시험: gate/tests/test_agent_deletion.py::test_permanent_deletion_recovers_second_month_and_preserves_shared_files, gate/tests/test_agent_history.py::test_permanent_cleanup_invalidates_live_history_query_and_old_content | 추가만 있는 덩어리 |
| G1-009 | gate/journal.py | 10,11,12 | Journal.has_live_thread·_room_delegations·append 검증 | C가 살아 있는 스레드 판정, 방 위임 메타 복호, 방 행 기록 전 정책·위임 검증을 더한다. A에는 없다(추가만). | (나) | rw-public-design.md C-5와 커밋 beef4b2(방 요청 흐름·방 정책). 공개 gate/journal.py:204-209,238-244,252-259. 시험: gate/tests/test_room_management.py::test_malformed_delegation_rule_is_refused_before_journal_append, gate/tests/test_room_policy.py::test_room_permission_requires_matching_approval_and_replays_revoke | 추가만 있는 덩어리 |
| G1-010 | gate/journal.py | 13 | Journal.page | A: records 전체에서 seq > since인 행을 골라 limit개까지 재생. C: bisect_right로 since 다음 위치를 찾아 limit개를 자른다. 기록장이 seq 오름차순이라 결과가 같다. | (가) | 공개 gate/journal.py:298-300(page). seq 엄격 증가는 gate/journal.py:112-115(`row["seq"] <= previous`이면 journal_seq_order 오류)로 보장. 시험: tests/acceptance/test_gate_foundation.py::test_at_hf_32(1203행을 세 쪽으로 나눠 since 이어 받기), gate/tests/test_agent_deletion.py::test_large_deletions_page_hub_and_offline_replay, gate/tests/test_progress.py::test_stop_closes_only_employee_thread_once_and_accepts_late_edit(journal.page(0) 직접 확인) | 성능만 바꾼 리팩터(커밋 8e583a5) |
| G1-011 | gate/rooms.py | 1 | ROOM_MEMBERSHIP·ROOM_DESCRIPTION_PRESERVE 상수 | C가 기능 협상 이름 상수 두 개를 더한다. A에는 없다(추가만). | (나) | rw-public-design.md C-1(판 표시를 기능 협상 room_description_preserve로)와 에이전트 관리 방 개정 협상(room_membership). 공개 gate/rooms.py:10-12. 시험: gate/tests/test_rooms.py::test_welcome_names_the_role_preserving_save_by_feature_not_by_version | 추가만 있는 덩어리 |
| G1-012 | gate/rooms.py | 2,3,4 | room_save_record: 시그니처·구성원 수·대표 검증 | A: members<2이거나 중복이거나 대표가 구성원이 아니면 invalid_room. C: 기본(membership=False)에서는 구성원 2명 미만·대표 불일치를 똑같이 invalid_room으로 막고, 방 개정 협상(membership) 쓰기에서만 1명 이상을 허용하며 기존 대표가 빠지면 남은 구성원 중 첫 사람으로 승계한다. 구성원 0명은 협상 여부와 관계없이 invalid_room. | (나) | 에이전트 관리 방 개정 협상: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열"; rw-public-design.md C-2(일반 방 편집에서 구성원 0명 저장은 invalid_room). 공개 gate/rooms.py:42-56, 커밋 8e583a5·7b79d4e. 시험: gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle, gate/tests/test_rooms.py::test_at70_invalid_room_and_picture_existence | 협상이 꺼진 기본 경로(room_membership_writes 기본 False, gate/server.py:150)에서는 A와 같은 검증. 단 방 개정 협상 쓰기가 켜지면 1인 방이 새로 허용됨(앱·구앱 호환은 server.py 담당 행) |
| G1-013 | gate/rooms.py | 5 | room_save_record: description 기본값 | A: 요청에 description이 없으면 빈 문자열로 덮어씀(방 역할 지워짐). C: 없으면 기존 방의 description을 보존. 대표·보관·사진 처리는 같다(lead 변수만 승계 반영). | (나) | rw-public-design.md C-1(방 역할을 생략해도 보존되는 판을 기능 협상 room_description_preserve로 알림)과 커밋 7b79d4e(일반 방 편집은 마지막 구성원을 막고 방 역할을 보존한다). 공개 gate/rooms.py:53-58. 시험: gate/tests/test_rooms.py::test_rw04_saved_room_role_is_scoped_to_each_actual_delivery, gate/tests/test_rooms.py::test_rw03_local_single_room_closes_legacy_peers_and_preserves_role | 동작 변경(의도적). 빈 문자열을 명시해 보내면 지워진다는 시험이 있다(test_rooms.py:276) |
| G1-014 | gate/rooms.py | 6,8 | room_command: 협상·개정 충돌·1인 방 처리 | C가 room_command에 방 개정 협상 검사(update_required·room_writes_disabled·room_conflict), 빈 방 보관 해제 거부, 1인 방 첫 기록 전 구앱 연결 닫기를 더한다. A에는 없다(추가만). | (나) | 에이전트 관리 방 개정 협상: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열"(PR-6·12: 쓰기를 켜고 첫 1인 방을 만들면 구앱 연결이 갱신 안내와 함께 종료). 공개 gate/rooms.py:71-96, 커밋 8e583a5. 시험: gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle, gate/tests/test_rooms.py::test_rw03_local_single_room_closes_legacy_peers_and_preserves_role | 추가만 있는 덩어리 |
| G1-015 | gate/rooms.py | 7 | room_command: room_save_record 호출 | A: room_save_record(frame, identifier, existing). C: 같은 호출에 membership 협상 결과를 키워드로 넘긴다. | (가) | 공개 gate/rooms.py:86(호출). 협상이 꺼진 기본값에서 A와 같은 호출 결과. 시험: gate/tests/test_rooms.py::test_at70_room_lifecycle_broadcast_compatibility_and_seq |  |
| G1-016 | gate/local.py | 1,3 | LocalIngress.patch: 방 요청 메시지 편집 거절 | C가 방 요청 흐름이 쓴 메시지를 로컬 편집으로 일반 질문으로 바꾸지 못하게 message_not_found로 거절한다(import 포함). A에는 없다(추가만). | (나) | rw-public-design.md 2절 U1(local.py)과 커밋 c83841e(방 요청 질문 보호). 공개 gate/local.py:15,226-230. 시험: gate/tests/test_room_request_guards.py::test_a_local_patch_of_a_room_request_prompt_is_refused_and_changes_nothing[body0] | 추가만 있는 덩어리 |
| G1-017 | gate/local.py | 2 | LocalIngress.start: web.Application 구성 | A: `web.Application(middlewares=[errors], client_max_size=...)`. C: 같은 errors·client_max_size를 유지하고 cleanup_barrier 미들웨어(에이전트 정리 중 history_locked면 503 journal_write_failed)를 더한다. | (가) | 공개 gate/local.py:76-81(errors, client_max_size 유지는 :81). 시험: tests/acceptance/test_slack_move_gate.py::test_at_sm_08_dedup_restart_limits_and_deleted_original, tests/acceptance/test_slack_move_gate.py::test_at_sm_02_edit_state_buttons_images_delete | A 동작은 그대로. 추가 미들웨어는 에이전트 삭제(커밋 8e583a5, HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열")용이며 history_locked를 로컬 경로에서 직접 확인하는 공개 시험은 찾지 못함 |
| G1-018 | gate/local.py | 4 | LocalIngress.delete: _delivery_scope 값 | A: `_delivery_scope.set((employee, chat, thread))`. C: 네 번째 값(원 메시지 ID, 로컬 삭제는 None)을 더한 4값. | (나) | rw-public-design.md C-4(_delivery_scope를 4개 값으로 통일, 설정 지점 local.py:242를 맞춘다). 공개 gate/local.py:248, 읽는 쪽 gate/adapter.py:590(scope[:3]). 시험: tests/acceptance/test_slack_move_gate.py::test_at_sm_02_edit_state_buttons_images_delete | 읽는 쪽이 앞 3값만 쓰므로 3값 설정(공개 시험 test_slack_move_gate.py:97)도 계속 동작 |
| G1-019 | gate/local.py | 5,6 | LocalIngress.room: 협상·1인 방 | A: room_save_record(data, uuid4). C: membership=room_membership_writes를 넘기고 1인 방 첫 기록 전 구앱 연결을 닫는다. | (나) | 에이전트 관리 방 개정 협상: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열"; rw-public-design.md C-2. 공개 gate/local.py:282,296-297, 커밋 8e583a5·7b79d4e. 시험: gate/tests/test_rooms.py::test_rw03_local_single_room_closes_legacy_peers_and_preserves_role | 협상이 꺼진 기본값에서는 A와 같은 호출 |
| G1-020 | gate/adapter.py | 1,26,27,28 | HejoAdapter.click (+ nullcontext import) | A: 질문 잠금 안에서 원글·정책 투영 확인, 버튼 찾기, 의견·확인 검사, project_referral 결정, 5초 취소 창 기록, 답 전달. C: 같은 단계를 모두 유지하되 client_msg_id(질문별 의견)가 있으면 files.lock 안에서 중복 키·대화 인용을 처리하고, 방 요청 흐름이 쓴 메시지는 room_requests.click으로 보낸다. 투영 없음 오류는 server.error 대신 FrameError(button_expired)지만 _reply_errors가 같은 오류 프레임으로 바꾼다. | (가) | 공개 gate/adapter.py:865-966(click), :7(nullcontext), :849-862(_reply_errors가 FrameError를 server.error로). 시험: tests/acceptance/test_buttons.py::test_at_hb_03_04_07_defaults_and_targeted_click, tests/acceptance/test_buttons.py::test_at_hb_08_09_10_11b_undo[3-False], tests/acceptance/test_buttons.py::test_at_hb_11_concurrent_and_repeat, gate/tests/test_question_opinion.py::test_opinion_rejects_expired_target_and_foreign_button | A 동작(일반 클릭)은 client_msg_id 없는 경로로 보존. 사소한 차이(공개 쪽 변경): 원글은 있으나 투영이 없고 동시에 발신자 미승인(_question_error=unauthorized)일 때 A는 button_expired, C는 질문 오류(unauthorized)를 먼저 낸다. 나머지 오류 코드·순서는 같다. 질문별 의견은 공개 커밋 a81a13d, 방 요청은 beef4b2 |
| G1-021 | gate/adapter.py | 2 | import: context.thinking | A는 `thinking`을 import하지만 adapter.py 안에서 쓰지 않는다. C는 import에서 뺀다. | (나) | 공개 커밋 4443ff2("Reuse the gate thinking predicate and remove unused imports")가 같은 줄을 뺐다. 공개 gate/adapter.py:25(thinking 없음, adapter.py 안에 thinking 사용 0건) | A 쪽에서도 이 이름의 사용처가 adapter.py에 없음을 grep으로 확인(import 한 줄뿐) |
| G1-022 | gate/adapter.py | 3 | import: 방 요청 흐름·정책·승인·제안 모듈 | C가 room_management, room_request_flow, room_request_approvals, room_request_proposal import를 더한다. A에는 없다(추가만). | (나) | rw-public-design.md 2절 U1(신규 gate 모듈과 adapter.py 연결)과 커밋 beef4b2. 공개 gate/adapter.py:27-31 | 추가만 있는 덩어리 |
| G1-023 | gate/adapter.py | 4 | class RoomReadOnly | C가 구성원 0명 방에 쓰려 할 때 쓰는 예외 RoomReadOnly를 더한다. A에는 없다(추가만). | (나) | 에이전트 관리 0명 보관 방: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열"(빈 보관 방에서의 송신·분기 차단). 공개 gate/adapter.py:54-57, 커밋 8e583a5. 시험: gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(:200 room_read_only) | 추가만 있는 덩어리 |
| G1-024 | gate/adapter.py | 5,6 | HejoAdapter.__init__ | A: __init__(self, config). C: room_request_service·room_catalog·workshop_originals 키워드 주입과 room_requests(RoomRequestFlow)·_room_request_recovery 필드를 더한다. | (나) | rw-public-design.md C-10(create_adapter에 주입)와 커밋 beef4b2. 공개 gate/adapter.py:64,83-86. 시험: gate/tests/test_extensions.py::test_forwarder_rebind_and_image_and_missing_hub(HejoAdapter(gate.config) 단독 호출 유지) | 기본값 None이라 A식 호출이 그대로 동작 |
| G1-025 | gate/adapter.py | 7 | HejoAdapter.employees | A: roster.employees(multiplex 여부) 결과를 그대로 반환. C: 에이전트 관리 서비스가 있고 게이트웨이가 served_profile_names를 줄 때만 서비스 중인 직원으로 거르고, 삭제 정리 중(blocked)인 직원을 뺀다. 서비스·정리 장치가 없으면 A와 같은 목록. | (가) | 공개 gate/adapter.py:88-98. 시험: gate/tests/test_agent_management.py::test_public_agent_management_reports_missing_service(서비스 없음에서 welcome employees 비어 있지 않음), tests/acceptance/test_gate_foundation.py::test_at_hf_08[True] | A 동작은 기본 경로로 보존, 걸러 내기는 에이전트 관리(커밋 8e583a5)가 더함 |
| G1-026 | gate/adapter.py | 8 | HejoAdapter.connect: 시작 첨부 정리 | A는 FileStore 생성 직후 `self.files.cleanup()`으로 고아 첨부를 시작할 때 정리. C는 이 줄을 빼고, 같은 정리를 _finish_thread_deletions 끝(files.cleanup)에서 에이전트 삭제 복구 뒤에 한다. | (가) | 공개 gate/adapter.py:149-166(connect: agent_deletion.recover() 뒤 _finish_thread_deletions()), :295-302(_finish_thread_deletions의 files.cleanup()), gate/rooms.py:112(cleanup_rooms도 files.cleanup). 시험: gate/tests/test_extensions.py::test_orphan_cleanup_preserves_registered_and_recent_pending, gate/tests/test_threads.py::test_at75_failed_attachment_cleanup_retried_at_restart | 자리를 옮겨 호출 순서만 바뀐 리팩터(삭제 복구가 정리보다 먼저). 정기 정리 작업(_cleanup_files)은 C에도 그대로(adapter.py:203-207) |
| G1-027 | gate/adapter.py | 9,10,11,12 | HejoAdapter.connect: 시작 단계 추가 | C가 시작 때 files.agent_blocked 연결·agent_deletion.recover(), 방 요청 워크숍 선택 복구(recover_workshop_choices), 삭제 대기 복구 작업(recover_pending), 방 요청 서비스가 있으면 복구·시작을 더한다. A에는 없다(추가만). | (나) | 에이전트 삭제 복구: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열", 커밋 8e583a5. 방 요청 시작 훅: rw-public-design.md C-10(시작·종료 훅은 공개 순서 사이에 넣는다), 커밋 beef4b2. 공개 gate/adapter.py:162-171,185-187. 시험: gate/tests/test_agent_deletion.py::test_approved_deletion_recovers_without_requesting_device[stopping], gate/tests/test_room_request_service.py::test_lost_response_recovers_same_key_after_factory_restart[run_original-tool] | 추가만 있는 덩어리 |
| G1-028 | gate/adapter.py | 13 | HejoAdapter.disconnect | C가 종료 때 방 요청 복구 작업을 취소하고 room_requests.stop()을 부른다. A에는 없다(추가만). | (나) | rw-public-design.md C-10(시작·종료 훅). 공개 gate/adapter.py:216-221, 커밋 beef4b2. 시험: gate/tests/test_room_request_process.py::test_sigkill_after_durable_execution_replays_one_report | 추가만 있는 덩어리 |
| G1-029 | gate/adapter.py | 14,15 | HejoAdapter._record: 삭제 정리·0명 방 차단 | C가 기록 전에 에이전트 삭제 정리 중이거나 퇴직한 직원이면 agent_retired, 0명 방이면 RoomReadOnly, 방 구성원이 아닌 직원의 글이면 room_member_required로 거절한다. A에는 없다(추가만). | (나) | 에이전트 관리: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열", 커밋 8e583a5. 공개 gate/adapter.py:247-259. 시험: gate/tests/test_agent_deletion.py::test_protected_and_unsupported_deletions_write_nothing, gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle | 추가만 있는 덩어리 |
| G1-030 | gate/adapter.py | 16,17 | HejoAdapter.thread_delete·thread_branch: 삭제 정리·0명 방 차단 | C가 스레드 삭제·분기 때 agent_retired와 room_read_only 오류를 더한다. A에는 없다(추가만). | (나) | 에이전트 관리: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열"(빈 보관 방에서의 송신·분기 차단). 공개 gate/adapter.py:313-320,349-356, 커밋 8e583a5. 시험: gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle, gate/tests/test_agent_deletion.py::test_preserved_deletion_resumes_after_quiescence | 추가만 있는 덩어리 |
| G1-031 | gate/adapter.py | 18 | HejoAdapter.delete_message: _delivery_scope 읽기 | A: `owner, scoped_chat, scoped_thread = scope`(3값). C: `scope[:3]`로 앞 3값만 읽는다(로컬 삭제는 원 메시지 없이 주소·스레드만 준다). | (나) | rw-public-design.md C-4(_delivery_scope 4개 값, 공개 읽기 지점 :569를 맞춘다). 공개 gate/adapter.py:585-591. 시험: tests/acceptance/test_slack_move_gate.py::test_at_sm_02_edit_state_buttons_images_delete, gate/tests/test_progress.py::test_forwarder_stop_and_delete_are_scoped_to_owner_chat | 3값·4값 설정 모두 읽는다 |
| G1-032 | gate/adapter.py | 19 | HejoAdapter._deferred_edit: 예외 처리 | A: `except (ThreadDeleted, RoomDeleted): pass`. C: 같은 예외에 RoomReadOnly를 더한다. | (가) | 공개 gate/adapter.py:641(`except (ThreadDeleted, RoomDeleted, RoomReadOnly)`). 시험: gate/tests/test_rooms.py::test_at70_delete_failure_cleanup_restart_and_late_output, gate/tests/test_threads.py::test_at75_delete_commit_failure_redaction_reconnect_and_late_output | A 동작 보존·확장 |
| G1-033 | gate/adapter.py | 20,21,22 | HejoAdapter.owner_message: 첨부 목록(files) 반환 | 서버 후보(O·A)는 사장 글 조회 결과에 기록된 첨부 목록 `files`(각 항목 path·mime·name)를 넣는다: `metadata = message.get("_meta", {})`를 두고 방 수신자 검사에도 쓰며, 반환 dict 끝에 `"files": [{key: entry[key] for key in ("path", "mime", "name")} for entry in metadata.get("files", [])]`. C는 이 키가 없고 반환이 msg_id·text·chat_id·thread_id·answer_to·ts까지다. | (다) | 이식할 공개 위치: gate/adapter.py:HejoAdapter.owner_message(c0fda0d의 :652-675, 반환 dict :674-675). 원본 판: O 73f31ef gate/adapter.py:584 부근, A a609eb3 gate/adapter.py:607,613,619-621(서버 커밋 8f6315c, 8f6315c는 73f31ef의 조상). 이식 뒤 확인 시험: 서버 판 gate/tests/test_owner_query_attachments.py(A 바이트, 2노드; 공개 노드 목록에 없음)와 공개 gate/tests/test_owner_query.py::test_owner_message_reads_original_and_rejects_foreign_deleted_and_employee 의 기대값에 `files=[]`을 더하는 서버 판 수정(8f6315c) | 공개 어디에도 대응 동작이 없다(grep: 공개 gate/adapter.py·시험에 owner_message의 files 없음). 같은 반환 모양을 쓰는 공개 시험 gate/tests/test_owner_query.py의 다른 노드(test_room_owner_query_requires_actual_recipients_and_forwarder_identity, test_receive_exposes_same_message_id_in_real_gateway_context)도 이식 뒤 함께 돌릴 것. 서버 전용 시험 test_reference_photo_integration.py와의 관계는 시험 처분 행 담당. 개인값 없음(시험은 alpha·beta 가짜 명부) |
| G1-034 | gate/adapter.py | 23 | HejoAdapter.set_reply_state: 예외 처리 | A: `except (ThreadDeleted, RoomDeleted): pass`. C: RoomReadOnly를 더한다. | (가) | 공개 gate/adapter.py:761. 시험: gate/tests/test_threads.py::test_at75_delete_commit_failure_redaction_reconnect_and_late_output, tests/acceptance/test_buttons.py::test_at_hb_13_branch | A 동작 보존·확장 |
| G1-035 | gate/adapter.py | 24 | HejoAdapter.deliver_project: _delivery_scope 설정 | A: `_delivery_scope.set((target, chat, thread))`. C: 원 메시지 ID(msg)를 넷째 값으로 더한다. | (나) | rw-public-design.md C-4(공개 설정 지점 adapter.py:807을 4값으로). 공개 gate/adapter.py:826(`_delivery_scope.set((target, chat, thread, msg))`). 공개·서버(A) 어느 쪽 시험에도 deliver_project를 직접 부르는 노드가 없다(플러그인이 부르는 입구). 같은 scope를 읽는 쪽은 gate/adapter.py:590(scope[:3])과 owner_message의 _project_delivery 비교(:663-666) |  |
| G1-036 | gate/adapter.py | 25 | HejoAdapter._reply_errors: 예외 처리 | A: `except (ThreadDeleted, RoomDeleted)`는 button_expired 오류. C: RoomReadOnly를 더한다. | (가) | 공개 gate/adapter.py:849-862(except (ThreadDeleted, RoomDeleted, RoomReadOnly) → button_expired는 :857-858). 시험(함수 실행·오류 프레임 확인): tests/acceptance/test_buttons.py::test_tk1_02_delivery_failure_receipts[membership], tests/acceptance/test_buttons.py::test_at_hb_06_invalid_targets, gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(:200 room_read_only) | 시험 근거 약함: 삭제된 스레드·방에서 클릭했을 때 이 except 분기만 직접 치는 공개 노드는 찾지 못함. 코드는 A의 두 예외를 그대로 포함하고 RoomReadOnly만 더함 |
| G1-037 | gate/adapter.py | 29,30,31 | HejoAdapter._deliver_answer | A: 답 전달 때 reply 핸들러 실패 시 일반 이벤트로 보내고 delivered가 아니면 button_expired. C: 같은 동작에 질문별 의견(keyed_opinion)이면 원 질문 인용을 앞에 붙이고 실패 시 delivery_failed로 알리며, request_id를 받는다. | (가) | 공개 gate/adapter.py:969-1021. 시험: tests/acceptance/test_buttons.py::test_at_hb_05_05b_comment[labels0], gate/tests/test_question_opinion.py::test_opinion_keeps_exact_parent_and_employee_context[default], gate/tests/test_question_opinion.py::test_unconfirmed_opinion_retries_without_claiming_delivery[delivery-failed] | keyed_opinion이 없으면 A와 같은 분기. 질문별 의견은 공개 커밋 a81a13d |
| G1-038 | gate/adapter.py | 32 | HejoAdapter click_ack 보내기 (_ack_click) | A: _deliver_answer 끝에서 click_ack 프레임을 직접 보냄. C: 같은 프레임을 _ack_click로 옮겨 만들고 request_id가 있으면 id를 단다. 같은 자리에 _owner_message_by_client_key도 더한다. | (가) | 공개 gate/adapter.py:1021-1033(_ack_click, _owner_message_by_client_key). 시험: tests/acceptance/test_buttons.py::test_at_hb_08_09_10_11b_undo[6.1-True], gate/tests/test_question_opinion.py::test_lost_opinion_ack_reuses_answer_and_rejects_changed_input | 자리만 옮긴 리팩터 |
| G1-039 | gate/adapter.py | 33 | HejoAdapter 새 메서드(current_delivery 등) | C가 방 요청 흐름용 메서드(current_delivery, offer_room_request, propose_room_request, room_turn_finished, wake_room_request, deliver_start, delegated_room_policy)를 더한다. A에는 없다(추가만). | (나) | rw-public-design.md C-4(_delivery_scope 4값 사용)과 2절 U1, 커밋 beef4b2·c83841e. 공개 gate/adapter.py:1094-1188. 시험: gate/tests/test_room_request_v2.py(노드 80개), gate/tests/test_room_management.py::test_owner_prompt_registers_and_revokes_authenticated_management_authority | 추가만 있는 덩어리 |
| G1-040 | gate/adapter.py | 34 | HejoAdapter.receive: 0명 방 오류 | C가 구성원 0명 방이면 room_read_only 오류를 더한다. A에는 없다(추가만). | (나) | 에이전트 관리: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열". 공개 gate/adapter.py:1202-1204. 시험: gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle | 추가만 있는 덩어리 |
| G1-041 | gate/adapter.py | 35 | HejoAdapter.receive: client_msg_id 중복 판정 | A: 같은 client_msg_id의 사장 글이 있으면 그 글을 다시 보내고 True. C: 같은 조회(_owner_message_by_client_key)를 하되 질문별 의견 답이면 client_msg_id_conflict 오류. | (가) | 공개 gate/adapter.py:1215-1223(질문별 의견이 아닌 행은 :1222-1223에서 기존 행을 그대로 다시 보냄), :1030-1033(_owner_message_by_client_key). 시험(같은 키 경로): gate/tests/test_question_opinion.py::test_lost_opinion_ack_reuses_answer_and_rejects_changed_input, gate/tests/test_question_opinion.py::test_opinion_key_is_atomic_across_questions | 시험 근거 약함: 일반 글을 같은 client_msg_id로 다시 보냈을 때 기존 행을 되돌려 주는 분기를 직접 확인하는 공개 노드는 찾지 못함(Discord 수신은 gate/discord.py:540에서 먼저 걸러 이 분기에 닿지 않음). 코드는 A와 같음(질문별 의견 키만 conflict로 갈림) |
| G1-042 | gate/adapter.py | 36,37,40 | HejoAdapter.receive: 방 역할·삭제 직원 차단·방 요청 진행 표시 | C가 receive에 방 역할(room_role) 읽기, 삭제 정리 중 직원·방 구성원이 아닌 대상 건너뛰기, 방 요청 흐름의 turn_started·observe_delivery·turn_ended 호출을 더한다. A에는 없다(추가만). | (나) | rw-public-design.md C-4(전달 문맥에 [방 역할]), 에이전트 관리(HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열"), 커밋 beef4b2·c83841e·83c8a8c. 공개 gate/adapter.py:1228,1262-1267,1293-1311. 시험: gate/tests/test_room_button_turns.py::test_a_button_answer_does_not_start_a_request_discovery_but_an_owner_message_does, gate/tests/test_room_request_guards.py::test_a_delivery_that_fails_does_not_hold_the_thread_for_the_safety_limit | 추가만 있는 덩어리 |
| G1-043 | gate/adapter.py | 38,39 | HejoAdapter.receive.deliver: 채널 문맥·_delivery_scope | A: `channel_context=restored`(복원 대화만)와 `_delivery_scope.set((target, chat, thread))`. C: [방 역할] 다음에 복원 대화를 합친 channel_context(방 역할이 비면 A와 같은 restored)와 원 메시지 ID를 더한 4값 scope. | (나) | rw-public-design.md C-4(전달 문맥은 [방 역할]과 prior_context의 복원 대화를 합친다, 역할 먼저; _delivery_scope 4값). 공개 gate/adapter.py:1288-1299. 시험: gate/tests/test_rooms.py::test_rw04_saved_room_role_is_scoped_to_each_actual_delivery, gate/tests/test_rooms.py::test_at71_five_missed_lines_and_actual_delivery_bounds | 방 역할이 없는 방·DM에서는 A와 같은 channel_context |
| G1-044 | gate/adapter.py | 41 | HejoAdapter.send_typing: 0명 방 | C가 구성원 0명 방이면 입력 중 표시를 보내지 않는다. A에는 없다(추가만). | (나) | 에이전트 관리: HEJO-AGENT-MANAGEMENT-20261129 design.md(방 절: 활성 방은 구성원 1명 이상, 마지막 한 명이 빠지면 0명 보관 방, 구앱 쓰기 차단)와 impl-report.md "PR-6·12 디스코드 계열". 공개 gate/adapter.py:1323-1325. 시험: gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle | 추가만 있는 덩어리 |
| G1-045 | gate/adapter.py | 42 | HejoAdapter.stop_typing: 예외 처리 | A: `except (ThreadDeleted, RoomDeleted): continue`. C: RoomReadOnly를 더한다. | (가) | 공개 gate/adapter.py:1346-1358(stop_typing, except는 :1358). 시험(stop_typing 실행): gate/tests/test_progress.py::test_stop_closes_only_employee_thread_once_and_accepts_late_edit, gate/tests/test_progress.py::test_stop_typing_keeps_other_active_thread_running[primary] | 시험 근거 약함: 삭제된 스레드·방의 _finish_streams가 던지는 예외를 이 except가 삼키는 분기를 직접 치는 공개 노드는 찾지 못함. 코드는 A의 두 예외를 그대로 포함하고 RoomReadOnly만 더함 |

#### 표 ①-2 · 서버·연결·스키마·문 시험(`server`·`connection_manager`·`connection_runtime`·`connections`·`discord`·`history_queries`·wire 스키마·gate 시험 5개)

| 행ID | 파일 | 덩어리 | 행(함수·절) | 서버 쪽 동작 | 분류 | 근거(공개 위치·시험 노드·결정·이식 위치) | 비고 |
|---|---|---|---|---|---|---|---|
| G2-001 | gate/server.py | 10 | GateServer.close(종료 때 연결 닫기) | A:193 종료 때 connections 집합만 닫는다. | (가) | 공개 gate/server.py:214 connections \| welcoming을 닫는다(connections 닫기는 그대로, welcome 전송 중인 연결을 더 닫음). 시험 gate/tests/test_agent_history.py::test_history_welcome_buffers_latest_roster_and_contiguous_rows(welcome 전송을 붙잡아 welcoming 상태를 만들고 끝날 때 문을 닫음) | 상위집합이라 서버 쪽 동작 손실 없음. 종료 때 닫기만 직접 단언하는 공개 시험은 없음(fixture 정리 경로로만 걸림) |
| G2-002 | gate/server.py | 11,12 | GateServer.http_auth(HTTP 인증) | A:223,230 http_auth(request)가 authenticate(token)을 부른다. | (가) | 공개 gate/server.py:244-257 http_auth(request, *, fresh=False): Bearer 검사·주소 검사·AuthRejected→401 흐름 그대로, fresh 인자 전달과 정리 중(history_locked) 503만 더함. 시험 gate/tests/test_history_transport.py::test_authenticated_context_query_and_disconnected_session, gate/tests/test_agent_deletion.py::test_permanent_deletion_recovers_second_month_and_preserves_shared_files | fresh 기본값 False라 서버 쪽 호출은 같은 동작. 공개가 더한 503은 AGENT-MANAGEMENT 정리 잠금 |
| G2-003 | gate/server.py | 14 | GateServer.history_query(세션 찾기) | A:264 connections 중 history 세션 토큰이 같고 닫히지 않은 연결을 찾는다. | (가) | 공개 gate/server.py:572 같은 조건에 welcome 전송 중(welcoming) 연결 제외만 더함. 시험 gate/tests/test_history_transport.py::test_authenticated_context_query_and_disconnected_session, gate/tests/test_agent_history.py::test_permanent_cleanup_invalidates_live_history_query_and_old_content(세션 없음→409 session_expired) | 상위집합 |
| G2-004 | gate/server.py | 16 | GateServer.history_query(응답 직전 세션 재확인) | A:285 응답 직전에 conn이 connections에 없거나 ws가 닫혔으면 session_expired. | (가) | 공개 gate/server.py:595 같은 검사에 conn.history is not session(연결의 기록 세션이 바뀐 경우)만 더함. 시험 gate/tests/test_agent_history.py::test_permanent_cleanup_invalidates_live_history_query_and_old_content(409 session_expired 단언 :93,:112) | 상위집합 |
| G2-005 | gate/server.py | 18,19 | GateServer.picture 처리(owner·employee 사진 변경 뒤 명부 알림) | A:556 사진 변경 뒤 roster_frame(ref, profile)을 broadcast한다. | (가) | 공개 gate/server.py:868 publish_roster(ref)로 자리 이동. :919-922 publish_roster가 같은 roster_frame(ref, owner.profile(home))을 broadcast하고 디스코드가 있으면 request_sync()만 더함. 시험 gate/tests/test_owner_profile.py::test_at_op_08_09_roster_notifications_and_requested_snapshot, gate/tests/test_pictures.py::test_employee_http_and_two_device_broadcast | 리팩터(자리 옮김)+디스코드 동기화 추가. 19번 덩어리(+76)에는 manage_agent 등 공개 추가분이 같이 있어 이 행은 publish_roster 부분만 다룸 |
| G2-006 | gate/server.py | 22,23 | GateServer.websocket(welcome 조립: Connection 생성·welcome 필드·방 목록·history 세션) | A:747-760 features=set(hello.features)로 Connection을 만들고 welcome에 device_id·gate_version·employees·head_seq·owner를 넣고 rooms 기능이면 rooms, 신규 연결이면 token, history-v1이면 HistorySession을 만들어 welcome.history를 채운다. | (가) | 공개 gate/server.py:1148-1197 같은 필드를 같은 조건으로 조립(employees·head_seq·owner·rooms·token·history session/through)하고 _publish_lock 안에서 한 번에 등록. 공개가 question_opinion·rooms[].revision·features·cleanup_*·update_required를 더함. 시험 gate/tests/test_history_transport.py::test_history_starts_at_head_then_live_and_old_mode_still_replays, gate/tests/test_owner_profile.py::test_at_op_07_09_welcome_and_old_frame, gate/tests/test_agent_management.py::test_agent_and_question_features_share_history_welcome, gate/tests/test_rooms.py::test_welcome_names_the_role_preserving_save_by_feature_not_by_version | 리팩터+상위집합. 22번 덩어리(+7 features 변수와 update_required 검사)는 추가만. 구앱(rooms 기능 없음)에 compact 방이 있으면 update_required로 막는 것은 공개 신규 동작(서버 쪽에는 없음) |
| G2-007 | gate/server.py | 24,25 | GateServer.websocket(welcome 전송·등록 순서) | A:762-765 history 연결은 welcome을 enqueue→replaying=False→connections.add→await sent. 구 모드는 conn.send(welcome) 뒤 since 검사→connections.add→sync. | (가) | 공개 gate/server.py:1200 두 모드 공통으로 conn.send(welcome) 먼저. history 연결은 1196에서 락 안에 connections.add, 1213-1226에서 welcoming 해제→대기 행(conn.queue)·최신 roster를 순서대로 enqueue→replaying=False→gather. 구 모드는 1228-1236 since 검사→connections.add→sync. 시험 gate/tests/test_agent_history.py::test_history_welcome_buffers_latest_roster_and_contiguous_rows(welcome 다음 roster, 그다음 seq 연속 행), gate/tests/test_history_transport.py::test_history_starts_at_head_then_live_and_old_mode_still_replays | 순서 보장(welcome 먼저, 그 뒤 연속 행)은 같음. 재구성(자리 옮김) |
| G2-008 | gate/server.py | 26,27 | GateServer.websocket(수신 루프 시작·cleanup since) | A:773 수신 루프는 CLOSE/CLOSED/ERROR 메시지에서만 끝난다. | (가) | 공개 gate/server.py:1237 같은 종료 조건에 conn not in self.connections(정리 중 연결 끊김)를 더함. :1229-1230 정리 세대가 바뀌면 since=0(추가만). 시험 gate/tests/test_agent_deletion.py::test_large_deletions_page_hub_and_offline_replay, gate/tests/test_boundaries.py::test_hello_deadline | 상위집합. 26번 덩어리는 추가만 |
| G2-009 | gate/server.py | 1-9,13,15,17,20,21,28,29,30 | (선택·추가만) 공개가 더한 import·방 권한 미리보기·에이전트 관리·정리 흐름 | 서버 쪽 동작 없음(삭제 없는 덩어리). | (가) | 삭제가 없는 덩어리라 선택 사항. 공개가 더한 것이고 서버 쪽 동작을 대체하지 않음 | 대표 행 없이 덩어리 번호만 기록(확인함). 상세 근거는 위 행과 HEJO-AGENT-MANAGEMENT 문서 |
| G2-010 | gate/connection_manager.py | 1,2 | import asyncio/re/time(모듈 머리) | A:2,7,8 asyncio·re·time import. | (가) | 공개 gate/connection_manager.py:1-8은 asyncio·re·time import가 없다. A에서 asyncio·re는 코드가 쓰지 않는 import(ast 확인), time은 Google 세션 만료(time.monotonic)에만 쓰인다. 시험 tests/acceptance/test_conn_manage.py::test_cm20_settings_and_actions | import 정리뿐 동작 없음. time은 아래 Google 행을 이식할 때 같이 되돌려야 함 |
| G2-011 | gate/connection_manager.py | 3 | PUBLIC_KEYS(공개 응답 허용 키) | A:18 허용 키 목록 맨 앞에 disconnect_mode가 있다(앱이 Google 개인 삭제 뜻을 알 수 있게 하는 키). | (다) | 이식 위치 gate/connection_manager.py:15 PUBLIC_KEYS에 disconnect_mode 추가. 이식 뒤 확인 시험: 서버 기준에서 가져올 tests/acceptance/test_google_disconnect.py::test_t18_capability_survives_public_projection | 원본 판 A(a609eb3) gate/connection_manager.py:18, 설치본 O(73f31ef)에도 있음. 공개에는 google·disconnect_mode 문자열이 없다(공개 저장소 전체 검색) |
| G2-012 | gate/connection_manager.py | 4,5,6,7,8 | Connections.perform(oauth_poll·account_cancel·oauth_cancel: Google 개인 로그인 확인·취소) | A:246-276 세션이 dict(device,profile,connection=google-personal,job,expires,question)면 장치·프로필·연결이 같을 때만 허용. account_cancel/oauth_cancel은 세션을 지우고 team account_cancel(job)을 부른 뒤 라벨만 감사 기록. oauth_poll은 account_status(job)로 확인하고 15분 만료(TIMEOUT)·pending·done·오류와 프로젝트 질문 재검사(project_recheck)를 돌려준다. 다른 장치·프로필은 UNKNOWN_JOB. | (다) | 이식 위치 gate/connection_manager.py Connections.perform의 oauth 분기(공개 :243-266). 공개 분기는 verb {oauth_poll,oauth_cancel}과 튜플 세션만 알고(employee-account는 :247-264) account_cancel 동사와 dict 세션(Google)이 없다. dict 세션 분기를 튜플 분기 앞에 되살리고 verb 집합에 account_cancel을 더한다. 이식 뒤 확인 시험: 서버 기준에서 가져올 tests/acceptance/test_google_disconnect.py(::test_t06_poll_and_cancel_are_bound_to_originating_device, ::test_t06_cancel_without_session_does_not_bypass_reauth, ::test_t06_cross_profile_cannot_read_job, ::test_t06_active_cancel_is_one_use_and_audits_only_public_labels, ::test_t06_new_connect_and_disconnect_invalidate_prior_gate_capabilities)와 공개 기존 employee-account 시험(tests/acceptance/test_conn_manage.py::test_cm25_account_restart_resume_does_not_toggle_twice 등) 회귀 | 원본 판 A(a609eb3) gate/connection_manager.py:246-276(question·project_recheck 필드는 A의 5e867a8에서 더해짐, 설치본 O는 구형). A 판 바이트를 쓴다. 공개 employee-account 세션은 session=uuid 문자열 키의 튜플이라 두 세션 형식이 공존해야 함. 공개 Connections.__init__은 project 인자를 이미 가진다(:47,:53) |
| G2-013 | gate/connection_manager.py | 9 | Connections.perform(Google 개인 삭제 뜻 검사) | A:285-286 connection이 team:google-personal이고 동작이 account_disconnect인데 values.disconnect_mode가 forget_account가 아니면 UPDATE_REQUIRED로 거절(구앱·잘못된 값이 계정을 지우지 못하게 함). | (다) | 이식 위치 gate/connection_manager.py Connections.perform의 reauth 검사 바로 뒤(공개 :270~ values 검사 다음). 이식 뒤 확인 시험: tests/acceptance/test_google_disconnect.py::test_t18_old_or_invalid_client_cannot_delete(3건), ::test_t18_explicit_meaning_and_reauthentication_both_required | 원본 판 A(a609eb3) :285-286, 설치본 O에도 있음. 공개에는 이 거절이 없어 공개 기준에서는 구앱이 Google 개인 삭제를 뜻 없이 부를 수 있다 |
| G2-014 | gate/connection_manager.py | 10,11,12 | Connections.execute(team:google-personal 연결·삭제·oauth_connect) | A:340-363 team:google-personal의 account_connect·account_disconnect·oauth_connect를 처리. 삭제는 forget_account 뜻을 다시 검사하고 options로 team에 넘긴다. 연결은 project_question을 검증하고(PROJECT_REQUEST_CHANGED) team account_connect가 pending이면 job(128자 이내)을 dict 세션으로 저장(15분)한 뒤 session_id·verification_url·poll_interval·expires_in·안내문을 돌려준다. 같은 프로필·연결의 이전 세션은 지운다. | (다) | 이식 위치 gate/connection_manager.py Connections.execute의 team 분기 맨 앞(공개 :326-339에는 verified_by==employee_binding인 account_connect 분기만 있고 Google 개인 분기가 없다). 이식 뒤 확인 시험: 서버 기준에서 가져올 tests/acceptance/test_google_disconnect.py 전체(11노드 중 ::test_t18_real_team_transport_forwards_fixed_deletion_and_job_flags 포함)와 tests/acceptance/test_conn_manage.py::test_cm25_google_disconnect_requires_explicit_forget_before_cli(5건) | 원본 판 A(a609eb3) :340-363. 공개 test_conn_manage.py::test_cm24_25_actual_cli_arguments는 Google 개인 account_disconnect를 모드 없이 부르는 옛 기대라 이식할 때 서버 기준의 개정판으로 바꿔야 함(tests/acceptance/HEJO-GOOGLE-DISCONNECT.md 47줄 기획 승인). 이 시험 개정은 gate/tests/test_connections.py 등 공개 시험과 충돌하는지 S1에서 확인 |
| G2-015 | gate/connection_runtime.py | 1 | import datetime timezone | A:3 from datetime import datetime, timezone. | (가) | 공개 gate/connection_runtime.py:3 datetime만 import. A에서 timezone은 코드가 쓰지 않는 import(ast 확인). 시험 tests/acceptance/test_conn_manage.py::test_cm20_settings_and_actions | 동작 없음 |
| G2-016 | gate/connection_runtime.py | 4,5 | TeamKit.run(reconnect_start·account_* 연결 이름 허용) | A:158,161 reconnect_*는 connection이 personal·company일 때만, account_*는 google·google-personal·google-company·x·instagram일 때만 실행한다(고정 이름 집합). | (나) | 공개 gate/connection_runtime.py:141-146(valid_connection_name 모양 검사)·:167-168 reconnect_*·:170-176 account_*는 모양이 맞는 이름이면 team-kit에 넘기고 모르는 이름은 team-kit이 거절. 결정 문서 docs/changes/HEJO-ARCH-FIT-20261128/spec.md 43줄(REQ-HAF-04 문은 연결 이름 목록을 갖지 않는다)·design.md 13줄·verdict.md 36줄. 시험 gate/tests/test_connection_names.py::test_haf04_ac01_well_formed_names_pass_through_to_team_kit, ::test_haf04_ac01_reconnect_uses_the_same_shape_check, ::test_haf04_ac04_existing_names_keep_their_argument_arrays, ::test_haf04_ac04_gate_has_no_fixed_connection_name_set | A의 허용 이름(google-personal 포함)은 모두 공개 모양 검사를 통과(상위집합). verdict.md 68줄: REQ-HAF-04는 운영 문에 아직 없다고 기록됨(서버 줄 이식은 별도 작업) |
| G2-017 | gate/connection_runtime.py | 6,7 | TeamKit.run(account_status·account_cancel의 session 검증) | A:163-165 options를 dict로 만들고 account_status·account_cancel은 connection이 google-personal이고 options.session이 128자 이하 비어 있지 않은 문자열일 때만 --session으로 넘긴다. | (다) | 이식 위치 gate/connection_runtime.py TeamKit.run account_* 분기(공개 :171-176). 공개는 모든 연결에서 session이 valid_connection_name(소문자·숫자·하이픈 64자 이내)일 때만 통과시켜 실제 Google job id가 이 모양이 아니면 invalid_action이 된다. 이식 뒤 확인 시험: tests/acceptance/test_google_disconnect.py::test_t18_real_team_transport_forwards_fixed_deletion_and_job_flags(서버 기준에서 가져옴)와 공개 gate/tests/test_connection_names.py 전체 회귀 | 원본 판 A(a609eb3) :163-167. 시험 대역 job id는 모양을 통과하지만 실제 Google job id 형식은 이 표에서 확인하지 못함: S1이 실제 형식 확인 또는 session 검사를 Google 개인에 한해 A 규칙(128자 이하 문자열)으로 되돌릴지 정해야 함 |
| G2-018 | gate/connection_runtime.py | 8 | TeamKit.run(google-personal account_disconnect 고정 모드 인자) | A:167-170 google-personal의 account_disconnect는 options.disconnect_mode가 forget_account가 아니면 ConnectionFailure(UPDATE_REQUIRED), 맞으면 --disconnect-mode forget_account 인자를 붙여 team-kit CLI를 부른다. | (다) | 이식 위치 gate/connection_runtime.py TeamKit.run account_* 분기(공개 :171-176에는 모드 인자·검사가 없다). 이식 뒤 확인 시험: tests/acceptance/test_conn_manage.py::test_cm25_google_disconnect_requires_explicit_forget_before_cli(5건, 서버 기준에서 가져옴), tests/acceptance/test_google_disconnect.py::test_t18_real_team_transport_forwards_fixed_deletion_and_job_flags | 원본 판 A(a609eb3) :167-170. 공개 test_cm24_25_actual_cli_arguments는 Google 개인 삭제에 모드 인자가 없는 옛 기대(개정 필요, 위 행 참고) |
| G2-019 | gate/connection_runtime.py | 2,3 | (선택·추가만) re import·valid_connection_name 정의 | 서버 쪽 동작 없음(공개가 더함). | (가) | 공개 gate/connection_runtime.py:7,:141-146 | 삭제 없는 덩어리, 선택 기록 |
| G2-020 | gate/connections.py | 1,2 | import os, urllib.parse.quote | A:7,10 os·quote import. | (가) | 공개 gate/connections.py는 두 import가 없다. A에서 os·quote는 코드가 쓰지 않는 import(ast 확인). 시험 gate/tests/test_connections.py::test_d9_partial_is_visible_and_undo_survives | 동작 없음 |
| G2-021 | gate/discord.py | 1 | Discord 버튼 답 실패 안내(delivery unknown) | A:498 "답은 기록됐지만 직원에게 갔는지 확인하지 못했어요…" | (나) | 공개 gate/discord.py:498 "직원"→"에이전트"로 표시 용어만 바꿈. 근거 문서 docs/changes/HEJO-AGENT-MANAGEMENT-20261129/impl-report.md 10줄(TASK-AM-04 용어 변경)·373줄(디스코드 변경은 표시 용어 한 줄), 공개 커밋 8e583a5. 확인 시험 tests/acceptance/test_discord_buttons.py::test_at_hb_27b_unknown_delivery(공개는 새 문구, 서버 기준 시험은 옛 문구를 단언) | 서버 기준 tests/acceptance/test_discord_buttons.py:353의 옛 문구 단언은 이식하지 않음(공개 문구를 따름) |
| G2-022 | gate/history_queries.py | 1,2 | thinking() 정의 위치 | A:18-21 history_queries.py 안에 thinking(text)(첫 줄이 "생각 중…" 꼴인지)를 정의해 쓴다. | (가) | 공개 gate/history_queries.py:10 from .context import thinking로 자리 옮김. gate/context.py:16-17 thinking은 같은 정규식(첫 줄이 [◐◓◑◒🤔 공백]*생각 중(…\|..)?만)을 fullmatch로 검사. 서버 기준 gate/context.py:16-17 도 같은 정의. 시험 gate/tests/test_history_queries.py::test_sidebar_preserves_hidden_and_thinking_difference, ::test_activity_preserves_last_employee_and_finalized_thinking | 리팩터(자리만 옮김). 정규식은 search+$와 fullmatch로 표기만 다르고 입력(첫 줄)에 대해 같은 판정 |
| G2-023 | gate/history_queries.py | 3,4 | HistoryQueries 요약의 알림 notice 미리보기(preview) | A:336-337,350 notice 미리보기는 본문의 첫 비어 있지 않은 줄(line이 빈 문자열이 아닌 첫 줄)을 300 글자 묶음으로 자른다. | (나) | 공개 gate/history_queries.py:332-340,353은 첫 줄이 멘션(@…)만이면 다음 내용 줄을 " · "로 이어 붙이고, 공백뿐인 줄은 건너뛴다. 근거 docs/changes/HEJO-ALERT-SEEN-20261125/spec.md 33줄(D-02)·63줄(REQ-AS-02)과 tests/acceptance/HEJO-ALERT-SEEN.md AT-AS-09·10, 공개 커밋 b1fc6c4. 시험 gate/tests/test_history_queries.py::test_alert_seen_notice_preview_at_as_09, ::test_alert_seen_other_previews_at_as_10, ::test_alert_seen_island_preview_caps_the_original_first_line_at_as_10 | 서버 후보(A)에는 HEJO-ALERT-SEEN 전체가 없다(앱 시험·gate/tests/test_alert_seen 없음). 멘션 없는 본문에는 두 규칙이 같은 미리보기를 낸다 |
| G2-024 | schemas/hejo-wire-v1.json | 3,4,5 | $defs/owner_profile(사장 이름·사진) | A:405-413 name(string\|null, 1~20자)·avatar(string\|null)를 필수로 두는 객체. 한 줄 표기. | (가) | 공개 schemas/hejo-wire-v1.json:418-440 같은 정의를 펼친 줄바꿈 표기로 다시 씀. JSON을 읽어 A와 공개의 owner_profile을 비교하면 값이 같다(별도 확인). 시험 gate/tests/test_owner_profile.py::test_at_op_07_09_welcome_and_old_frame(welcome.owner를 serverFrame 스키마로 검증) | 표기 차이뿐. 정의 단위 의미 비교(JSON 로드 후 A와 공개 비교)에서 A에 있고 공개에 없는 정의·속성은 room 계열 3건 외에 없음 |
| G2-025 | schemas/hejo-wire-v1.json | 11,12,13,14 | $defs/room_data(방 레코드: members·lead) | A:1447-1451 방 레코드의 members는 2명 이상(minItems 2), lead는 문자열 필수. | (나) | 공개 schemas/hejo-wire-v1.json:1518-1575 members minItems 제거, lead를 string\|null, revision 추가, 구성원 0명이면 lead null·archived true, 아니면 lead 문자열(if/then/else). 근거 docs/changes/HEJO-AGENT-MANAGEMENT-20261129/design.md 7줄(활성 방 1명 이상, 마지막 한 명이 빠지면 0명 보관 방)·impl-report.md 55줄·verdict.md 7·31줄, rw-public-design C-2(구성원 0명 저장은 일반 방 편집에서 거부, 에이전트 관리 경로에서만 0명)·C-8(공개 wire 그대로). 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle, ::test_staged_room_reader_replays_empty_archive_and_refuses_reopen, gate/tests/test_boundaries.py::test_schema_contract | 서버 후보 A는 2명 미만 방을 스키마에서 거절하지만 공개는 1명 방을 허용(기능 협상된 클라이언트만 쓰기) |
| G2-026 | schemas/hejo-wire-v1.json | 15,16,17 | $defs/room_save(방 저장 요청) | A:1518-1522 members는 2명 이상, lead는 문자열 필수. | (나) | 공개 schemas/hejo-wire-v1.json:1595-1640 members minItems 제거, lead string\|null, expected_revision 추가. 근거는 위 room_data 행과 같음(AGENT-MANAGEMENT design.md 7줄·impl-report.md 55줄, rw-public-design C-2). 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle, ::test_rw03_local_single_room_closes_legacy_peers_and_preserves_role | 일반 방 저장에서 0명 거부는 문 코드(gate/rooms.py)가 맡고 스키마는 허용 |
| G2-027 | schemas/hejo-wire-v1.json | 1,2,6,7,8,9,10,18,19,20 | (선택·추가만) top-level oneOf·hello·welcome·click·clientFrame·serverFrame·room_archive·room_delete·신규 정의 | 서버 쪽 동작 없음(삭제 없는 덩어리). | (가) | 공개가 agent_manage·cleanup_*·question_opinion·expected_revision·click.client_msg_id 등을 더함. JSON 의미 비교에서 A의 어떤 속성도 사라지지 않음 | 삭제 없는 덩어리, 선택 기록 |
| G2-028 | gate/tests/conftest.py | 1 | conftest import 줄 | A:1 support에서 airport·registered·gate·runner·client를 가져온다. | (가) | 공개 gate/tests/conftest.py:1 같은 다섯 fixture에 pytest_sessionfinish(--basetemp 정리 hook, gate/tests/support.py:12)를 더 가져옴. 시험 gate/tests/test_owner_query.py::test_owner_message_reads_original_and_rejects_foreign_deleted_and_employee(같은 fixture 사용) | 상위집합. A 쪽 support에는 이 hook이 없음 |
| G2-029 | gate/tests/test_owner_query.py | 1 | test_owner_message_reads_original_and_rejects_foreign_deleted_and_employee 기대값(files) | A:19 기대 dict에 files=[](사장 글 조회가 등록된 첨부 목록 files를 포함). | (다) | 이식 위치 gate/adapter.py:HejoAdapter.owner_message 반환 dict(공개 :674-675는 files 키가 없음)에 metadata.files의 path·mime·name 목록을 더하고(원본 A gate/adapter.py:607,618-621), 이 시험 기대값에 files=[]를 되돌린다. 이식 뒤 확인 시험: gate/tests/test_owner_query.py::test_owner_message_reads_original_and_rejects_foreign_deleted_and_employee(수정판), ::test_room_owner_query_requires_actual_recipients_and_forwarder_identity, ::test_receive_exposes_same_message_id_in_real_gateway_context | 원본 판 A(a609eb3) gate/tests/test_owner_query.py:19(설치본 O 동일), 서버 커밋 8f6315c. 공개 쪽 시험은 files 없는 dict와 같다고 단언하므로 공개 owner_message에 files를 더하면 공개 시험이 깨짐 → 이식과 시험 수정이 한 묶음 |
| G2-030 | gate/tests/history_transport_app.py | 2,3,4,5,6,7 | test_controller_restores_evicted_body_without_resetting_cursor(복원 요청 수·단계 순서 단언) | A:600-619 view·view-long·view-cycle·view-root·view-root-owner에서 복원 요청 수를 고정값(1·2·6)으로, 단계 순서를 휠→복원 완료→둘째 휠→안정으로 단언. | (나) | 공개 gate/tests/history_transport_app.py:604-625 복원 요청을 앱 하네스가 기록한 "보이는 영역에 새로 들어온 비워진 글" 사건 수(RESTORE_VISIBLE)와 비교하고, 복원 완료 단계는 첫 휠 앞에 와도 되게 완화. 근거 tests/acceptance/HEJO-AUTOLOAD.md 53-62줄("기존 회귀 시험의 기대값 변경" 표)·AT-ALD-21, 공개 커밋 db8a224(REQ-ALD-05 보이면 복원). 확인 시험: 공개에서 pytest로 직접 실행하는 gate/tests/history_transport_app.py::test_controller_restores_evicted_body_without_resetting_cursor (이 파일은 test_ 접두 파일이 아니라 수집 목록에 없음) | 서버 후보(A)에는 HEJO-AUTOLOAD 앱 변경(app/Tests/HistoryAutoloadHarness.swift 등)이 없어 이 단언은 앱 판이 정해지는 S1에서 같이 결정. 수집 목록에 노드가 없어 노드 ID 대조는 하지 못함 |
| G2-031 | gate/tests/history_transport_app.py | 1,8 | (선택·추가만) datetime·json import, test_alert_seen | 서버 쪽 동작 없음(공개가 더함). | (가) | 공개 gate/tests/history_transport_app.py:3-4,726-892(HEJO-ALERT-SEEN 앱 시험) | 삭제 없는 덩어리, 선택 기록 |
| G2-032 | gate/tests/test_owner_query_attachments.py | 1(전체 86줄 삭제) | 파일 전체: 사장 글 조회가 등록 첨부를 같은 전달 범위로 돌려주는지 시험 | A에만 있는 시험 2개. test_owner_query_projects_registered_attachments(사진·PDF 두 첨부를 올려 owner_message가 path·mime·name 복사본을 돌려주고 다른 프로필·방·삭제 뒤에는 None). test_room_attachment_query_forwards_only_for_recipients(방 글의 첨부는 받는 사람과 포워더에게만). | (다) | 이식 위치 gate/adapter.py:HejoAdapter.owner_message(위 test_owner_query.py 행과 같은 코드)와 시험 파일을 원본 판 A(a609eb3) gate/tests/test_owner_query_attachments.py 바이트 그대로 가져온다. 이식 뒤 확인 시험: gate/tests/test_owner_query_attachments.py::test_owner_query_projects_registered_attachments, ::test_room_attachment_query_forwards_only_for_recipients (이식 뒤 새 노드) | OPS 수집 목록 gate/tests/test_owner_query_attachments.py::test_owner_query_projects_registered_attachments, ::test_room_attachment_query_forwards_only_for_recipients 2노드는 공개 수집 목록에 대응 노드가 없음(공개에는 owner_message 첨부 시험 없음; gate/tests/test_owner_query.py 3노드는 첨부 없는 기대). 서버 커밋 8f6315c. 개인값 없음(가짜 값만) |
| G2-033 | gate/tests/test_reference_photo_integration.py | 1(전체 72줄 삭제) | 파일 전체: 사장 방 첨부가 CCTV 참고 사진으로 저장되는 통합 시험 | A에만 있는 시험 1개. test_owner_room_attachment_is_saved_as_cctv_reference(실제 hejo 문의 기록장이 현재 턴의 첨부를 team-kit CCTV 참고 도구(hermes_packs.cctv.reference)에 넘겨 참고 사진 폴더에 같은 바이트로 저장되는지). HEJO_TEAM_KIT_LIB가 없으면 건너뜀. | (다) | 이식 위치는 위 owner_message files 이식(gate/adapter.py:HejoAdapter.owner_message)과 같은 묶음이며 이 시험은 그 이식의 통합 확인. 시험 파일은 원본 판 A(a609eb3) 바이트 그대로 가져온다(test_owner_query_attachments.py의 PNG를 import하므로 두 파일을 같이). 이식 뒤 확인 시험: gate/tests/test_reference_photo_integration.py::test_owner_room_attachment_is_saved_as_cctv_reference (HEJO_TEAM_KIT_LIB 있는 환경에서 실행) | OPS 수집 목록 gate/tests/test_reference_photo_integration.py::test_owner_room_attachment_is_saved_as_cctv_reference 1노드는 공개 수집 목록에 대응 노드가 없음. 서버 커밋 f7fdc1a. 개인값 없음(가짜 값만) |

#### 표 ①-3 · install 4파일·수락 시험·수락 문서

| 행ID | 파일 | 덩어리 | 행(함수·절) | 서버 쪽 동작 | 분류 | 근거(공개 위치·시험 노드·결정·이식 위치) | 비고 |
|---|---|---|---|---|---|---|---|
| G3-001 | install/hejo-install | 1,2 | 상단 import·Google 지원 선언 부트스트랩 | types import 추가. 패키지의 google-connection-support.json을 심볼릭 링크 거절·O_NOFOLLOW·중복 키 거절로 읽고 schema/component=hejo/disconnect_mode=forget_account/versions(정수 1 포함)를 확인한 뒤, 같은 폴더 check_google_compat.py 바이트를 읽어 모듈 check_google_compat로 직접 실행(exec)한다. 검사기를 실행하기 전에 지원 선언을 먼저 인증한다. 원본 install/hejo-install:15,20-46. | 다 | 공개 C에는 해당 동작 없음(공개 install/hejo-install 전체에 check_google_compat·google-connection-support·compatibility 문자열 0건 확인). 이식 위치: install/hejo-install 상단, import admin_support(공개 :18) 바로 뒤와 import(공개 :14) 자리. 이식 뒤 확인: tests/acceptance/test_google_deployment.py::test_v7_candidate_support_checked_before_checker_execution(4노드), test_t14_installed_checker_resolution_never_falls_back(9노드), test_google_legacy.py::test_corrupt_support_cannot_admit_a_secret_file (서버 기준에서 가져올 시험 파일). | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. 검사기·선언 파일(install/check_google_compat.py, install/google-connection-support.json)을 함께 이식해야 한다. |
| G3-002 | install/hejo-install | 3 | check_restore_targets·restore(compatibility) | restore 시작에서 Google 호환 사전검사(check_google_compat.preflight)를 만들고 check_restore_targets로 영수증의 모든 링크 복원 대상(이전 링크)을 먼저 검사한다. 전환(transition) 데이터가 있는 공항에서는 이전 링크가 없거나(제거) 옛 코드를 가리키면 GOOGLE_COMPAT_REMOVAL_DENIED 등으로 어떤 설정·링크도 복원하기 전에 거절한다. 원본 :627-649(+restore 시그니처 compatibility=None). | 다 | 공개 install/hejo-install:599 `restore(home, receipt, *, uninstall=False, force=False)`는 사전검사 없이 곧바로 remove_home_channels로 진행(공개 :599-601). 이식 위치: 같은 함수 restore와 그 앞에 check_restore_targets 추가. 이식 뒤 확인: tests/acceptance/test_google_deployment.py::test_t14_installer_rollback_denies_before_receipt_upgrade, test_v7_recovery_exception_denies_unsafe_states(32노드); 회귀: 공개 tests/acceptance/test_install.py::test_at_hf_28_uninstall_restores_both_profiles_including_comments. | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. |
| G3-003 | install/hejo-install | 4 | update_code_links(코드 링크 갱신) | 설치됨 상태에서 새 패키지(gate 폴더)로 plugins/hejo와 프로필 링크를 갱신한다. 대상마다 영수증과 일치하는지(CODE_LINK_OWNER_CHANGED) 확인하고 현재 정책으로 호환 검사, 프로필 먼저 root 링크 마지막으로 하나씩 원자 교체하며 영수증을 매번 저장, 실패하면 갱신 전에 잡아 둔 정책으로 이전 링크를 되돌리고 영수증도 복원한다. 원본 :728-764. | 다 | 공개에 링크 갱신 함수 없음(공개 install/hejo-install의 run은 :678에서 upgrade_home_channels(:561)만 호출, 링크는 공용 폴더를 덮어써서 유지). 이식 위치: install/hejo-install의 upgrade_home_channels(공개 :561) 뒤, run 앞(공개 :646-678 사이). 이식 뒤 확인: tests/acceptance/test_google_deployment.py::test_v7_release_a_to_b_updates_root_profile_links_and_receipt, test_v7_release_update_failure_restores_compatible_links_receipt. | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. hejo-release가 기존 비어 있지 않은 출력 폴더를 거절하는 변경(G3-010)과 한 묶음으로만 의미가 있다. |
| G3-004 | install/hejo-install | 4 | upgrade_legacy(--upgrade-legacy 최초 전환) | 옛 설치 코드에서 현재 패키지로의 최초 전환. 옛 설치기를 부르지 않고 owner 설정도 건드리지 않으며, LegacyUpgrade로 전체 입력(링크·영수증·팀 코드)을 고정하고 deployment_guard 잠금 안에서 영수증에 upgrading-legacy 표식을 먼저 남긴 뒤 링크를 하나씩 바꾼다. 실패하면 링크와 원래 영수증만 되돌리고, 전환 기록이 생겼으면 복구를 거절(LEGACY_RECOVERY_REQUIRED). 성공 시 'LEGACY_UPGRADED' 출력(게이트웨이·워커 재시작 없음). 원본 :766-830. | 다 | 공개에 해당 동작 없음. 이식 위치: install/hejo-install의 run 앞(공개 :678). 이식 뒤 확인: tests/acceptance/test_google_legacy.py(64노드: test_legacy_refuses_before_any_code_write, test_each_write_failure_restores_only_links_and_receipt, test_explicit_released_cli_then_actual_full_bundle), test_google_legacy_disconnect.py(64노드). | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. 이 함수가 쓰는 check_google_compat.LegacyUpgrade·legacy_stopped(G3-015)와 같이 이식한다. |
| G3-005 | install/hejo-install | 4 | run → run(잠금·사전검사)+run_locked(본문) 분리 | run이 check_google_compat.preflight(home, package)로 호환 판정을 만들고 deployment_guard 잠금 안에서 revalidate한 뒤 run_locked에 위임한다. run_locked는 uninstall이면 영수증 기반 check_restore_targets를 먼저 호출한다. --upgrade-legacy면 upgrade_legacy로 분기. 본문 로직은 공개 run과 같다(함수 이름·인자만 변경). 원본 :832-846, run_locked :842-. | 다 | 공개 install/hejo-install:678 `run(...)`(단일 함수, 잠금·사전검사 없음). 이식 위치: 같은 함수를 run+run_locked로 쪼개고 공개 본문 변경분(공개 :678-808)은 run_locked 안에 유지. 이식 뒤 확인: tests/acceptance/test_google_deployment.py::test_t14_first_install_with_transition_and_no_receipt_refused, test_v7_existing_vault_writer_lock_excludes_parallel_installer; 회귀: 공개 tests/acceptance/test_install.py::test_at_hf_27_install_twice_and_check. | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. |
| G3-006 | install/hejo-install | 5,6 | run_locked 제거 순서(restore 먼저, admin 제거 나중) | uninstall에서 restore(... compatibility)를 admin_support.remove보다 먼저 부른다(주석: 모든 옛 링크를 관리·설정 변경 전에 사전검사). 공개는 admin_support.remove를 먼저, restore를 나중에 부른다. 원본 :897-899. | 다 | 공개 install/hejo-install:729-730은 admin 제거 후 restore 순서. 서버 순서가 Google 사전검사를 설정 변경 앞에 두므로 이식 때 서버 순서를 유지한다. 이식 위치: 같은 줄(run_locked의 uninstall 분기). 이식 뒤 확인: tests/acceptance/test_google_deployment.py::test_t14_installer_rollback_denies_before_receipt_upgrade, 회귀로 공개 tests/acceptance/test_install.py::test_at_hf_28_uninstall_restores_both_profiles_including_comments, test_at_hf_72_owner_change_check_and_forced_uninstall. | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. 순서가 바뀌는 점이 공개 install 시험에 영향을 주는지 S1에서 위 회귀 노드로 확인해야 한다(실행은 하지 않았다). |
| G3-007 | install/hejo-install | 7 | run_locked 설치됨 분기의 update_code_links 호출 | 영수증 상태가 installed이면 upgrade_home_channels 전에 update_code_links(home, receipt, compatibility)로 코드 링크를 먼저 새 패키지로 맞춘다. 원본 :908. | 다 | 공개 install/hejo-install:738-739는 곧바로 upgrade_home_channels. 이식 위치: 같은 분기 한 줄 추가. 이식 뒤 확인: test_google_deployment.py::test_v7_release_a_to_b_updates_root_profile_links_and_receipt. | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. |
| G3-008 | install/hejo-install | 8 | run_locked 실패 경로 restore(compatibility) | 설치 실패 정리에서 restore(home, receipt, compatibility=compatibility)로 같은 호환 판정을 넘긴다. 원본 :931. | 다 | 공개 install/hejo-install:761 `restore(home, receipt)`. 이식 위치: 같은 줄. 이식 뒤 확인: test_google_deployment.py::test_v7_recovered_installer_resumes_without_erasing_receipt; 회귀: 공개 tests/acceptance/test_install.py::test_at_hf_39_config_write_failure_rolls_back_after_link[1-False]. | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. |
| G3-009 | install/hejo-install | 9,10,11 | main: --upgrade-legacy 모드와 run 인자 | --upgrade-legacy를 --check/--uninstall과 같은 배타 모드로 추가, --hub/--port와 함께 쓰면 parser.error, run(..., upgrade_legacy_mode=args.upgrade_legacy)로 전달. 원본 :981,988-989,998-999. | 다 | 공개 install/hejo-install:810(모드 정의), :816(parser 검사), :825(run 호출). 이식 위치: 같은 세 줄. 이식 뒤 확인: tests/acceptance/test_google_legacy.py::test_explicit_released_cli_then_actual_full_bundle, test_explicit_legacy_does_not_reclassify_other_receipt_states(3노드). | 원본 O(73f31ef)·A(a609eb3)·D(64a20c7) 세 판 바이트 동일(해시 c2c5bc37). 개인값 없음. |
| G3-010 | install/hejo-release | 1 | 기존 비어 있지 않은 출력 폴더 거절 | 출력 폴더가 이미 있고 비어 있지 않으면 'RELEASE_REFUSED existing shared output; prepare a new release directory'를 stderr에 내고 종료 1. 이유: 제자리 덮어쓰기로는 연결된 모든 구성원 홈을 검사했다고 증명할 수 없어 불변 릴리스 폴더를 새로 만든 뒤 hejo-install로 링크를 바꾼다. 원본 :8-13(거절 6줄)과 python 변수·검사 호출 2줄 포함 :8-15. | 다 | 공개 install/hejo-release:7-8은 곧바로 mkdir -p 후 rsync --delete로 같은 폴더를 덮어씀(공개 README.md:59가 같은 폴더로 복사하는 흐름을 설명). 이식 위치: install/hejo-release, target 계산(공개 :7) 직후. 이식 뒤 확인: tests/acceptance/test_google_deployment.py::test_t14_release_refuses_unenumerated_existing_output. | 원본 O·A·D 세 판 바이트 동일(해시 17dd2997). 개인값 없음. 공개 문서(README.md:59)의 덮어쓰기 흐름과 달라지므로 서버 줄에서만 의도한 변경이다. 운영 이행 때 새 릴리스 폴더 이름 규칙(예: 판별 접미사 폴더)이 필요하다. |
| G3-011 | install/hejo-release | 1,4 | release 전후 --validate-build 호출 | python 변수(HEJO_PYTHON 또는 python3)로 소스 폴더에서 `-I -B install/check_google_compat.py --component hejo --target <소스> --validate-build`를 복사 전에, 대상 폴더에서 같은 검사를 chmod 뒤에 한 번 더 실행한다. 지원 선언·검사기 파일이 없거나 형식이 틀리면 릴리스가 실패한다. 원본 :14-15(python 변수와 소스 검사 호출), :23(대상 검사 호출). | 다 | 공개 install/hejo-release:7-15에 검사 호출 없음. 이식 위치: install/hejo-release의 mkdir 앞(소스 검사)과 chmod 755 줄 뒤(대상 검사, 공개 :15). 이식 뒤 확인: tests/acceptance/test_google_release.py::test_t14_release_missing_required_file_fails(2노드), test_t14_released_install_without_source_or_scripts(2노드). | 원본 O·A·D 세 판 바이트 동일(해시 17dd2997). 개인값 없음. |
| G3-012 | install/hejo-release | 2,3 | 비밀 설정 파일 제외 방식 | rsync에 --exclude '/config/*secret*'를 줘 비밀 이름 파일을 전송 자체에서 제외한다(복사본을 만들지 않는다). 공개는 복사한 뒤 rm -f "$target/config/"*secret*로 지운다. 결과(릴리스에 비밀 파일 없음)는 같으나 서버 쪽은 전송 중에도 대상에 만들지 않는다. 원본 :17 / 공개 :9,13. | 다 | 공개 install/hejo-release:9(rsync 줄, 제외 없음), :13(rm -f 후처리). 서버 쪽 강화는 Google 배포 시험이 요구한다. 이식 위치: install/hejo-release의 rsync 줄과 rm 줄. 이식 뒤 확인: tests/acceptance/test_google_deployment.py::test_t14_release_does_not_open_secret_config. | 원본 O·A·D 세 판 바이트 동일(해시 17dd2997). 개인값 없음. [판단 필요] rm 후처리를 남길지 지울지(둘 다 두면 중복이나 해롭지 않음)는 S1에서 정한다. |
| G3-013 | install/check_google_compat.py | 1 | 정책 판독·사전검사·배포 보호(파일 통째 삭제 중 핵심 정책) | 단일 호환 정책 파일. CompatibilityError, regular_bytes(심볼릭 링크·비정상 파일 거절), json_value(중복 키 거절), transition_version(공항 금고 yaml에서 google_connections 전환 기록 판독: 없음/null/손상/모르는 버전 구분), check_component·check_target, installed_path, profile_homes, preflight, Checker, deployment_guard(잠금), main(--home/--target/--component/--validate-build/--bundle/--kit-only). 구버전·검사기 없음·판독 오류는 모두 GOOGLE_COMPAT_DENIED로 거절. 원본 :21-132, 237-297, 554-768. | 다 | 공개에 대응 파일 없음(공개 install/ 폴더에 check_google_compat.py 없음). 이식 위치: install/check_google_compat.py(같은 경로, D 판 990줄 바이트로). 이식 뒤 확인: tests/acceptance/test_google_release.py(5노드), test_google_deployment.py(74노드: test_t14_installed_checker_resolution_never_falls_back, test_t14_yaml_cannot_hide_transition, test_v7_recovery_exception_denies_unsafe_states). | 원본 O·A는 768줄·같은 바이트(해시 9813d592), 이식 원본 판 D는 990줄(+229 -7, 해시 e327a826): 키트 5↔6 승인 전이, 일반 갱신 판정, --bundle-transition/--deploy-bundle 추가. 개인값 없음. 공개 C에는 파일이 없다(0 768). 이식 원본은 D 판을 제안(AC-RSL-00c). 단 A 판 대비 D의 바뀐 부분은 test_room_bundle_* 시험이 짝이다(이 비교 범위 밖). |
| G3-014 | install/check_google_compat.py | 1 | 키트 묶음 검증(validate_build·kit_identity·bundle_declaration·verify_bundle) | team-kit 묶음(다섯 시설 파일: hermes-plugin-store, hermes-skill-assemble, hermes-team-kit-deploy, team-delegation plugin.yaml, 직원 Google 스킬 문서)의 모드·SHA-256·키트 해시를 선언과 대조하고, 배포 대상이 symlink·경로 탈출·소스 외부 링크면 거절. D 판은 여섯째 hermes-room-request와 5↔6 승인 전이(TRANSITION_PREDECESSOR/CANDIDATE)를 더한다. 원본 :134-235. | 다 | 공개에 대응 없음. 이식 위치: install/check_google_compat.py(위 행과 같은 파일). 이식 뒤 확인: tests/acceptance/test_google_bundle.py(39노드: test_bundle_denies_before_writing 12, test_every_file_or_overlay_failure_restores_whole_previous_unit 9, test_bundle_path_allowlist_and_link_boundaries 4), test_google_bundle_absence.py(2노드). | 원본 O·A는 768줄·같은 바이트(해시 9813d592), 이식 원본 판 D는 990줄(+229 -7, 해시 e327a826): 키트 5↔6 승인 전이, 일반 갱신 판정, --bundle-transition/--deploy-bundle 추가. 개인값 없음. 공개 C에는 파일이 없다(0 768). 묶음 시험은 참조 키트 트리(HEJO_TEAM_KIT_LIB)가 있어야 돈다. |
| G3-015 | install/check_google_compat.py | 1 | legacy 최초 전환(hejo_identity·legacy_stopped·LegacyUpgrade) | 도입 전 설치(고정 커밋·SHA 지문의 옛 hejo 코드)를 식별하고, 워커·게이트웨이 정지 조건, 영수증·링크·프로필 목록 변동(CAS), 전환·전용 자격·진행 중 인증 흔적 없음을 검사한 뒤에만 최초 전환을 허용(LegacyUpgrade). google_journals·inactive_google_job·no_google_residue·recovery_receipt로 중단 흔적과 만료(600초 경계)를 판정. owner·자격 내용은 읽지도 백업하지도 않는다. 원본 :299-552, 554-657. | 다 | 공개에 대응 없음. 이식 위치: install/check_google_compat.py. 이식 뒤 확인: tests/acceptance/test_google_legacy.py(64노드), test_google_legacy_disconnect.py(64노드), test_google_legacy_disconnect_edges.py(12노드), test_google_legacy_disconnect_mutations.py(9노드). | 원본 O·A는 768줄·같은 바이트(해시 9813d592), 이식 원본 판 D는 990줄(+229 -7, 해시 e327a826): 키트 5↔6 승인 전이, 일반 갱신 판정, --bundle-transition/--deploy-bundle 추가. 개인값 없음. 공개 C에는 파일이 없다(0 768). |
| G3-016 | install/google-connection-support.json | 1 | 지원 선언 파일(통째 삭제) | schema google-connection-support/1, component hejo, versions [1], disconnect_mode forget_account, legacy(version 1: 옛 hejo 코드의 커밋·SHA-256, 옛 team-kit 커밋·키트 SHA-256·시설 파일 5종 SHA/모드). 검사기와 hejo-install 부트스트랩이 읽는 유일한 지원 선언. 원본 :1-35(35줄). | 다 | 공개에 파일 없음(공개 install/ 폴더). 이식 위치: install/google-connection-support.json(같은 경로, O·A·D 동일 바이트 해시 7191caed). 이식 뒤 확인: tests/acceptance/test_google_release.py::test_t14_released_install_without_source_or_scripts(2노드), test_t14_team_support_cannot_borrow_hejo_declaration. | 개인값 항목(이름·계정·이메일·주소·절대 경로·토큰)은 없다. 다만 비공개 운영 저장소의 커밋 해시와 파일 해시가 들어 있어 공개 저장소에 그대로 둘 수 있는지 scan_private로 확인하고 계획 담당이 판단해야 한다 [판단 필요]. |
| G3-017 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 머리말·공통 fixture(1-7줄) | 문서 판(7판)·기대값 원본·위험도(고위험)·공통 fixture(임시 HERMES_HOME, 직원 alpha·beta, 가짜 개인 계정 A/B, 회사 계정 C, 공용 개인 자격, 실제 네트워크 차단). | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. |
| G3-018 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 표 GD-T01~T08(해제·연결·작업 소유) | 해제 후 계정 표시 사라짐·재시작에도 부활 0, 해제 취소 시 불변, 계정 선택 인증, 인증 실패 유형별 미연결 유지, 작업 소유자·state·PKCE 검증, 늦게 온 작업 쓰기 금지, 직원 전환 시 다른 직원 불변. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. |
| G3-019 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 표 GD-T09~T13(소비자·장부·동시성) | 전환 직원의 메일·캘린더·Workspace worker가 새 계정만 쓰고 옛 계정은 0, 승인·undo는 계정 변경으로 거절, 자격 교체 중 프로세스 종료 복구, 동시 연결·갱신·해제 경합, 항목 없음/손상 시 공용 fallback 0. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. |
| G3-020 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 표 GD-T14(배포·설치·롤백 사전 검사) | install/check_google_compat.py를 통과하는 모든 배포 진입점(hejo-install 설치/갱신/restore, hermes-team-kit-deploy apply/rollback, hermes-plugin-store migrate/restore-copies/실패 복구)에서 전환 데이터가 있으면 구버전·능력 메타데이터 없음·검사 오류를 거절하고 교체·재시작 0을 관측. 실제 hejo-release로 만든 두 임시 배포본에 검사기·지원 선언이 들어가고 scripts/가 없는지 확인. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. GD-T14는 서버 줄 설치·배포 시험(test_google_release/deployment/bundle/legacy*)의 기대값 원본이다. |
| G3-021 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 표 GD-T15~T20(보안·회귀·앱·실계정·도구) | 경로 탈출·권한 0600/0700·비밀 문자열 노출 0, 기존 연결 회귀 0, 실제 AppKit 해제→재연결, 앱·서버 능력(capability) 조합, 실계정 선택(T19는 운영 인계 승인 하의 수동 시험), 옛 google_api 직접 경로 차단. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. T19는 실계정 수동 확인 행이라 자동 시험 노드가 없다. |
| G3-022 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 핵심 결함 주입·기존 기대 대체 문단 | T03·T07·T09·T10에 결함을 주입해 시험이 잡는지 확인하는 절차, 기존 HEJO-CONN-MANAGE AT-CM-09/10/14·M4의 Google 개인 보존 기대를 이 작업 범위만 대체한다는 선언. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. |
| G3-023 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 6판 GD-T20 보완 | 공식 도구 4개·명령 24개를 실제 register/팩 선택/역할/소유자 대화/승인 middleware로 호출, 미선택 팩·미허용 역할·비소유자·명령 변조는 API 호출 0·파일 변경 0, upload/download 경로 탈출 거절. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. |
| G3-024 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 7판 GD-T14 보완(복구 예외) | failed/uninstalled 상태의 재시도·--force 정리 예외와 그 거절 조건(전환 기록·잔존 자격·미복구 링크·영수증 손상·검사기 누락·symlink·동시 전환), 실제 release A→B 설치 링크·영수증 갱신, team overlay 신규/삭제 반영·실패 복구. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. |
| G3-025 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 왕복 5 — 기존 전송 시험 의미 변경 처분 | test_conn_manage.py::test_cm24_25_actual_cli_arguments의 Google 개인 account_disconnect 기대를 options.disconnect_mode=forget_account와 argv 끝 --disconnect-mode forget_account로 대체, 누락·틀린 값은 UPDATE_REQUIRED·CLI 실행 0 별도 사례. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. tests/acceptance/test_conn_manage.py 행(덩어리 1·3)과 짝이다. |
| G3-026 | tests/acceptance/HEJO-GOOGLE-DISCONNECT.md | 1 | 9판 GD-T14 최초 전환 보완 | 검토된 도입 전 코드 식별·영수증/링크 일치·전환/전용자격/활성 job/중단 흔적 없음·잠금·정지 조건이 모두 참일 때만 legacy 최초 전환을 허용, 불명확 기준·드리프트·동시 변경·부분 실패는 거절·복구. | 다 | 이식 위치: tests/acceptance/HEJO-GOOGLE-DISCONNECT.md(같은 경로). 이식 뒤 확인: 대응 시험 파일 tests/acceptance/test_google_*.py(서버 기준에서 가져옴, 아래 파일 행 참조). 공개 근거 없음(공개 tests/acceptance 목록에 이 문서 없음). | 서버 줄에만 있는 문서(공개 tests/acceptance에 같은 이름 없음). 개인값 없음(가짜 계정만 서술). 문서 머리말이 가리키는 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/ 설계 문서도 함께 가야 링크가 산다. test_google_legacy*.py 시험의 기대값 원본이다. |
| G3-027 | tests/acceptance/HEJO-SLACK-MOVE.md | 1 | AT-SM-02 행(wire 해시 이력 문장) | 서버 문장은 wire 전체 파일 해시 고정 이력을 ...HEJO-TELEGRAM-REMOVE에서 고정 해시를 e582bbdf…로 갱신 으로 끝낸다. 공개 문장은 HEJO-OWNER-PROFILE의 선택 필드 추가와 TELEGRAM-REMOVE의 제거를 함께 적고 d72ed5d1…로 갱신한다(더 새 이력). | 나 | 공개 tests/acceptance/HEJO-SLACK-MOVE.md:14. 서버 쪽 문장은 이식하지 않는다: 공개는 AGENT-MANAGEMENT 판정서 V-1에 따라 AT-SM-02를 wire 전체 해시가 아니라 전송 정의 부분 지문으로 바꿨다(docs/changes/HEJO-AGENT-MANAGEMENT-20261129/verdict.md의 'AT-SM-02 기준'절과 V-1, impl-report.md 53행·615행). 확인 시험: tests/acceptance/test_slack_move_gate.py::test_at_sm_02_edit_state_buttons_images_delete. | 공개 문서 행 문장은 V-1 이전 전체 해시(d72ed5d1…)를 그대로 적어 공개 시험과 문장이 어긋난다(공개 쪽 문서 부채, S1이 고칠 대상 아님). |
| G3-028 | tests/acceptance/HEJO-TELEGRAM-REMOVE.md | 1 | 제목 줄(판 번호) | 서버는 '3판(계획 검증 2회차 반영)', 공개는 '5판(검증 10회 …, 검증 5회 …)'으로 더 새 판. | 가 | 공개 tests/acceptance/HEJO-TELEGRAM-REMOVE.md:1(5판 제목). 서버 문장이 공개 문장의 앞선 판이다. 확인 시험: tests/acceptance/test_telegram_remove.py::test_at_htr_04_schema_only_removes_legacy_definitions 등 같은 파일 노드. | 문서 문장만의 차이. 이식 대상 없음. |
| G3-029 | tests/acceptance/HEJO-TELEGRAM-REMOVE.md | 2 | AT-HTR-04 행 | 서버: 규격 파일에서 telegram 정의 0과, 공개 main c22e677(운영판 7617b0d) 판과 비교해 바뀐 것은 텔레그램 정의 6종과 참조 줄 제거뿐인 상시 비교. 공개: 상시 검사는 부재 확인만, 비교는 통합 때 한 번 증거로 기록(5판, 검증 10회). | 가 | 공개 tests/acceptance/HEJO-TELEGRAM-REMOVE.md:15. 시험 본문은 두 판 모두 부재 검사이고 공개 노드 tests/acceptance/test_telegram_remove.py::test_at_htr_04_schema_only_removes_legacy_definitions가 확인한다(덩어리 3의 주석 한 줄 차이 외 본문 동일). | 공개가 기대 문장을 더 정확하게 고친 쪽이다. |
| G3-030 | tests/acceptance/HEJO-TELEGRAM-REMOVE.md | 3 | AT-HTR-40 행(서버 관측) | 서버: gateway_state.json platforms에 telegram 없음. 공개: 현재 게이트웨이가 쓴 항목만 없어야 하고 이전 게이트웨이가 남긴 항목(writer_pid≠현재 pid, state≠connected)은 허용(검증 5회 실측 반영). | 가 | 공개 tests/acceptance/HEJO-TELEGRAM-REMOVE.md:56. 서버 관측 절차(운영 확인) 행이라 자동 시험 노드는 없다. | 서버 쪽 문장은 3판의 낡은 기대. 이식 대상 없음. |
| G3-031 | tests/acceptance/HEJO-TELEGRAM-REMOVE.md | 4 | AT-HTR-42 행(서버 관측) | 서버: 재시작 뒤 로그에 새 ERROR/Traceback 0. 공개: Traceback 0, 새 ERROR는 기준 구간에 이미 있던 종류만 허용(검증 5회 실측: 기존 반복 오류는 판정 대상 아님). | 가 | 공개 tests/acceptance/HEJO-TELEGRAM-REMOVE.md:58. 자동 시험 노드 없음(서버 관측 행). | 서버 쪽 문장은 3판의 낡은 기대. 이식 대상 없음. |
| G3-032 | tests/acceptance/conftest.py | 1 | import 줄(pytest_sessionfinish) | 서버 conftest는 airport·registered·gate·runner·client만 가져온다. 공개는 pytest_sessionfinish도 가져와 명시 --basetemp가 시스템 임시 폴더 아래면 실행 끝에 지운다. | 가 | 공개 tests/acceptance/conftest.py:1과 gate/tests/support.py:12 `pytest_sessionfinish`(공개 커밋 2366051 'Remove explicit pytest basetemp under the temp dir after each run'). 서버 쪽에는 대응 동작이 없고 공개가 더한 것이다(서버 동작을 대체하지 않음). | 수집 훅이라 전용 시험 노드가 없다(어떤 공개 acceptance 노드를 --basetemp와 함께 돌려도 정리 여부로 확인). |
| G3-033 | tests/acceptance/test_conn_manage.py | 1 | test_cm24_25_actual_cli_arguments (Google 개인 해제 인자) | Google 개인 account_disconnect를 options disconnect_mode=forget_account와 함께 부르면 실제 CLI 인자 끝에 --disconnect-mode forget_account가 붙고 stdin은 비어 있음을 확인. account_connect/undo는 인자 그대로. (공개 시험은 세 동작 모두 인자 변화 없음을 확인) | 다 | 공개 gate/connection_runtime.py:169-170은 account_* 인자를 [account, 동작, --profile, --connection, --json]로만 만들고 disconnect_mode 문자열은 공개 gate·app 전체에 0건. 이식 위치: gate/connection_runtime.py 해당 분기(공개 :169-175; 원본 A gate/connection_runtime.py:169-170)와 gate/connection_manager.py(원본 A :18,285,341,351). 이식 뒤 확인: 서버 기준에서 가져올 tests/acceptance/test_conn_manage.py::test_cm24_25_actual_cli_arguments와 tests/acceptance/test_google_disconnect.py(11노드). | 공개 분기는 연결 이름을 valid_connection_name으로 일반화했으므로 이식은 공개 분기를 유지한 채 google-personal 해제에만 모드를 더해야 한다. 공개 노드 test_cm24_25_actual_cli_arguments는 이식 뒤 이 시험으로 대체된다. |
| G3-034 | tests/acceptance/test_conn_manage.py | 2 | test_cm24_25_actual_cli_arguments (다른 연결 이름의 해제 인자) | google·google-company·x·instagram 연결의 account_disconnect는 --disconnect-mode 없이 일반 인자만 만든다는 확인(개인 외 서비스 인자 불변). | 다 | 공개 gate/connection_runtime.py:169-170은 같은 이름에 일반 인자를 만들어 동작은 이미 같지만 이를 확인하는 공개 시험 노드가 없다(공개 수집 목록의 test_cm24_25_actual_cli_arguments는 google-personal만 확인). 서버 시험을 그대로 가져온다. 이식 위치: tests/acceptance/test_conn_manage.py 같은 함수. | 덩어리 1과 같은 이식 묶음. |
| G3-035 | tests/acceptance/test_conn_manage.py | 3 | test_cm25_google_disconnect_requires_explicit_forget_before_cli | options가 None·{}·preserve·빈 문자열·True면 account_disconnect가 CLI를 실행하기 전에 ConnectionFailure UPDATE_REQUIRED로 거절하고 가짜 CLI 실행 표식이 없음을 확인(5개 매개변수 노드). | 다 | 공개에 해당 동작·시험 없음(공개 수집 목록에 test_cm25_google_disconnect_* 노드 없음). 이식 위치: gate/connection_runtime.py 분기(위 행)와 같은 시험 파일. 이식 뒤 확인: tests/acceptance/test_conn_manage.py::test_cm25_google_disconnect_requires_explicit_forget_before_cli[None],[options1]~[options4](서버 수집 목록 5노드). |  |
| G3-036 | tests/acceptance/test_discord_buttons.py | 1 | test_at_hb_27b_unknown_delivery (안내 문구) | 전달 확인 불명 때 디스코드 임시 안내가 '직원에게'로 되어 있다. 공개는 '에이전트에게'. | 나 | 공개 gate/discord.py:498 '답은 기록됐지만 에이전트에게 갔는지…'(공개 커밋 8e583a5 '최신 공개 기준에 에이전트 관리 기능 통합'이 바꿈). 결정 문서: docs/changes/HEJO-AGENT-MANAGEMENT-20261129/spec.md REQ-AM-05(사용자 용어는 에이전트), brainstorm.md:23(사용자 결정), impl-report.md:373('디스코드 변경은 표시 용어 한 줄'). 확인 노드: tests/acceptance/test_discord_buttons.py::test_at_hb_27b_unknown_delivery(공개). | 서버 쪽 '직원에게' 문구는 이식하지 않는다. gate/discord.py 덩어리와 한 쌍. |
| G3-037 | tests/acceptance/test_discord_sections.py | 1 | test_at_haf_03_layout_copy_is_restored_from_the_app_report (공개가 더한 시험) | 서버에는 없음. 공개는 layout.json 사본이 지워져도 앱의 다음 보고가 같은 내용·권한 0600으로 되살리고 같은 배치면 다시 쓰지 않음을 확인. | 가 | 공개 tests/acceptance/test_discord_sections.py:314-329, 노드 tests/acceptance/test_discord_sections.py::test_at_haf_03_layout_copy_is_restored_from_the_app_report. HEJO-ARCH-FIT REQ-HAF-03 공개 기능 추가분. | 추가만 있는 덩어리. 서버 동작을 대체하지 않는다. 서버 기준에는 이 시험이 없다. |
| G3-038 | tests/acceptance/test_discord_sections.py | 2 | test_at_dk_22_discord_schema_structure (기준 커밋 후보) | 스키마 기준을 찾는 후보 커밋 목록이 (BASE, adf54d76…) 둘이다. 공개는 앞에 공개 커밋 1ca2cbbf…를 더한 셋이다(HEAD의 조상인 첫 후보를 기준으로 사용). | 가 | 공개 tests/acceptance/test_discord_sections.py:601, 노드 tests/acceptance/test_discord_sections.py::test_at_dk_22_discord_schema_structure. 서버 후보 둘은 공개 목록에 그대로 남아 있어 상위집합이다. | git merge-base --is-ancestor로 찾으므로 서버 줄 후보 브랜치가 공개 tip 위에 만들어져야(1ca2cbbf가 조상이어야) 통과한다. |
| G3-039 | tests/acceptance/test_ship.py | 1 | test_at84_fixed_sdk_pin_and_install_same_tag (앱 버전 고정값) | 앱 Info.plist 버전이 0.2.7 빌드 9인지 확인. 공개는 0.2.13 빌드 15. | 나 | 공개 tests/acceptance/test_ship.py:218와 공개 app/Resources/Info.plist:18,20(0.2.13/15). 공개 릴리스 커밋이 앱 버전을 올렸다(git log -- app/Resources/Info.plist: 4366112 'HEJO-SHELF-VIEW TASK-04: …(0.2.13, 빌드 15)', 이전 d8336b4 '앱 0.2.12(빌드 14)'). 확인 노드: tests/acceptance/test_ship.py::test_at84_fixed_sdk_pin_and_install_same_tag. | 서버 후보 a609eb3의 Info.plist는 0.2.7 빌드 9. 공개 위에 이식하면 plist가 공개 값이라 이 시험도 공개 값을 따른다. |
| G3-040 | tests/acceptance/test_slack_move_gate.py | 1 | import json | 서버 시험에는 없던 json import 추가(공개 시험이 정의를 JSON으로 읽기 위해 필요). | 나 | 공개 tests/acceptance/test_slack_move_gate.py:4(덩어리 2의 부분 지문 계산이 쓴다). 결정: docs/changes/HEJO-AGENT-MANAGEMENT-20261129/verdict.md V-1과 'AT-SM-02 기준'절. |  |
| G3-041 | tests/acceptance/test_slack_move_gate.py | 2 | test_at_sm_02_edit_state_buttons_images_delete (wire 해시 단언) | 서버는 hejo-wire-v1.json 전체 바이트 SHA-256(f3473f4f…)을 고정하고 변경 이력 주석 11줄을 둔다. 공개는 전송 정의 15개(employee·button·file·thread·send·message·edit·delete·typing·state·click·hookMetadata·thread_delete·thread_branch·checklist)만 골라 만든 부분 지문(c174093d…)을 고정한다. RECORD_TYPES 단언은 같다. | 나 | 공개 tests/acceptance/test_slack_move_gate.py:59-63. 결정 문서: docs/changes/HEJO-AGENT-MANAGEMENT-20261129/verdict.md V-1 '전체 파일 바이트 고정이 승인된 방 계약 변경까지 막는다 → 기준판 부분 해시로 교체'와 'AT-SM-02 기준'절, impl-report.md:20(충돌 보고)·53·615. 공개 커밋 8e583a5. 확인 노드: tests/acceptance/test_slack_move_gate.py::test_at_sm_02_edit_state_buttons_images_delete(공개). | 서버의 전체 파일 해시 단언은 이식하지 않는다(공개 규격에는 방 정의가 더해져 서버 해시와 어차피 다르다). |
| G3-042 | tests/acceptance/test_telegram_remove.py | 1,2 | test_at_htr_02_tracked_sources (제외 목록) | 서버는 추적 파일 검사에서 docs/ARCHITECTURE.md와 docs/spec/current/를 텔레그램 단어 검사에서 제외한다. 공개는 이 둘의 제외를 없애 docs/changes/ 외 모든 추적 파일을 검사한다(더 엄격). | 가 | 공개 tests/acceptance/test_telegram_remove.py:35-37, 노드 tests/acceptance/test_telegram_remove.py::test_at_htr_02_tracked_sources. 서버 제외 목록은 공개의 부분집합이라 공개 검사가 서버 검사를 포함한다. | 공개 위에서 이식한 서버 문서(docs/ARCHITECTURE.md·spec/current)에 telegram 단어가 들어가면 공개 시험이 실패한다. 이식 문서를 쓸 때 주의. |
| G3-043 | tests/acceptance/test_telegram_remove.py | 3 | test_at_htr_04_schema_only_removes_legacy_definitions (주석 한 줄) | 서버 시험 본문 첫 줄에 'AT-HTR-04 / HEJO-BUTTONS: 새 와이어 정의로 …' 주석이 있고 공개는 그 주석 줄이 없다. 본문 단언은 같다. | 가 | 공개 tests/acceptance/test_telegram_remove.py:152-153, 노드 tests/acceptance/test_telegram_remove.py::test_at_htr_04_schema_only_removes_legacy_definitions. 주석만의 차이. |  |
| G3-044 | tests/acceptance/test_google_bundle.py | 1 | 파일 통째 삭제 (379줄) | 키트 묶음(팀 시설 5파일) 배포 apply/rollback 전체를 가짜 홈에서 시험: 거절 시 쓰기 0, 파일·overlay 쓰기 실패 시 이전 묶음 전체 복원, 경로 허용 목록·링크 경계, owner 선택·권한 보존. | 다 | 공개 C에 이 파일 없음(0 379)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_bundle.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 39노드). | 개인값 없음. D 판은 atomic_write 대역의 **kwargs 수정(ea3a703)과 보내는 키 이름 roles를 가지며, A 판은 키 이름 access와 O에 없는 입력 갱신을 가진다(O→A 1줄, A→D 7줄 차이). 이식 원본 판을 계획 담당이 정해야 한다 [판단 필요]. |
| G3-045 | tests/acceptance/test_google_bundle.py | 1 | 시험 함수 요약 (서버 수집 39노드) | 서버 수집 노드 39개: test_bundle_denies_before_writing ×12; test_every_file_or_overlay_failure_restores_whole_previous_unit ×9; test_bundle_path_allowlist_and_link_boundaries ×4; test_kit_only_current_or_candidate_bundle_is_refused ×2; test_each_kit_rename_failure_restores_whole_unit ×2; test_applied_bundle_actual_registration_uses_installed_manifest_and_code ×2; test_bundle_apply_then_whole_rollback_preserves_selection_and_grants ×1; test_concurrent_owner_selection_change_aborts_without_reverting_owner ×1; 그 밖 함수 노드 6개 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_bundle.py 노드 39개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |
| G3-046 | tests/acceptance/test_google_bundle_absence.py | 1 | 파일 통째 삭제 (32줄) | 처음 없던 동반 파일이 배포로 만들어지고 실패 시 없던 상태로 복원되는지 시험(실패 주입 유무 2노드). | 다 | 공개 C에 이 파일 없음(0 32)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_bundle_absence.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 2노드). | 개인값 없음. D 판은 atomic_write 대역에 **kwargs를 넘기는 수정(2줄)이 있다. A·O 판 차이는 이 수정뿐. |
| G3-047 | tests/acceptance/test_google_bundle_absence.py | 1 | 시험 함수 요약 (서버 수집 2노드) | 서버 수집 노드 2개: test_initially_absent_companions_are_created_or_restored_absent ×2 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_bundle_absence.py 노드 2개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |
| G3-048 | tests/acceptance/test_google_deployment.py | 1 | 파일 통째 삭제 (414줄) | 설치·갱신·롤백 진입점(hejo-install, team-kit deploy apply/rollback, plugin-store migrate/restore-copies)이 검사기를 통해 구버전·검사기 없음·symlink·동시 전환을 거절하는지, failed/uninstalled 복구 예외 조건, release A→B 링크·영수증 갱신을 가짜 홈으로 시험. | 다 | 공개 C에 이 파일 없음(0 414)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_deployment.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 74노드). | 개인값 없음. O·A·D 세 판 바이트 동일. HEJO_TEAM_KIT_LIB(참조 키트 클론 전체)가 있어야 돈다. |
| G3-049 | tests/acceptance/test_google_deployment.py | 1 | 시험 함수 요약 (서버 수집 74노드) | 서버 수집 노드 74개: test_v7_recovery_exception_denies_unsafe_states ×32; test_t14_installed_checker_resolution_never_falls_back ×9; test_t14_yaml_cannot_hide_transition ×6; test_v7_team_overlay_add_remove_and_failure_restore ×4; test_v7_candidate_support_checked_before_checker_execution ×4; 그 밖 함수 노드 19개 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_deployment.py 노드 74개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |
| G3-050 | tests/acceptance/test_google_disconnect.py | 1 | 파일 통째 삭제 (159줄) | gate.connection_manager.Connections를 가짜 team/admin으로 돌려 Google 개인 해제는 disconnect_mode=forget_account와 재인증이 모두 있어야만 CLI로 가고 아니면 UPDATE_REQUIRED, oauth_poll·account_cancel이 시작한 기기·프로필에만 묶이고 한 번만 쓰이며 감사 기록에 작업 id가 없음을 확인. | 다 | 공개 C에 이 파일 없음(0 159)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_disconnect.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 11노드). | 개인값 없음. O·A에 있고 D(64a20c7)에는 없다(A→D 0 159). 이식 원본은 A 또는 O. 공개 gate/connection_manager.py:243-262에 employee-account 방식의 oauth_poll/oauth_cancel이 이미 있어 T06 계열은 이식 전에도 통과할 수 있으나 확인하지 못했다. T18 계열(disconnect_mode)은 공개에 동작이 없다. gate 쪽 이식 행과 한 묶음. |
| G3-051 | tests/acceptance/test_google_disconnect.py | 1 | 시험 함수 요약 (서버 수집 11노드) | 서버 수집 노드 11개: test_t18_old_or_invalid_client_cannot_delete ×3; test_t18_real_team_transport_forwards_fixed_deletion_and_job_flags ×1; test_t18_explicit_meaning_and_reauthentication_both_required ×1; test_t18_capability_survives_public_projection ×1; test_t06_poll_and_cancel_are_bound_to_originating_device ×1; test_t06_cross_profile_cannot_read_job ×1; test_t06_active_cancel_is_one_use_and_audits_only_public_labels ×1; 그 밖 함수 노드 2개 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_disconnect.py 노드 11개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |
| G3-052 | tests/acceptance/test_google_legacy.py | 1 | 파일 통째 삭제 (375줄) | 도입 전 설치에서 현재 패키지로의 최초 전환(--upgrade-legacy): 어떤 코드 쓰기 전에 불명확 입력을 거절, 쓰기 실패 시 링크·영수증만 복구, 입력 변동(CAS)·고아 설치 흔적 거절, 자격·owner 파일은 백업하지 않음. | 다 | 공개 C에 이 파일 없음(0 375)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_legacy.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 64노드). | 개인값 없음. A 판에는 O에 없는 워커 관측 대역(ps 출력 가짜, 8줄)이 있고 D 판에는 없다(A→D 0 8). 이식 원본 판 선택 필요 [판단 필요]. 키트 클론의 git 기록에서 legacy.team.commit을 꺼내므로 HEJO_TEAM_KIT_LIB 클론 전체가 필요. |
| G3-053 | tests/acceptance/test_google_legacy.py | 1 | 시험 함수 요약 (서버 수집 64노드) | 서버 수집 노드 64개: test_legacy_refuses_before_any_code_write ×18; test_each_write_failure_restores_only_links_and_receipt ×16; test_orphan_install_artifacts_and_facility_root_mode_are_rejected ×6; test_cas_rejects_changed_complete_input_set ×6; test_unknown_or_unsafe_legacy_inputs_remain_closed ×5; test_explicit_legacy_does_not_reclassify_other_receipt_states ×3; 그 밖 함수 노드 10개 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_legacy.py 노드 64개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |
| G3-054 | tests/acceptance/test_google_legacy_disconnect.py | 1 | 파일 통째 삭제 (182줄) | 해제 진행 중이던 legacy 공항의 완료 처리: 모호·변경 입력은 쓰기 0으로 거절, 완료 트랜잭션은 쓰기 전 CAS와 실패 복구, 만료된 생산자의 실제 릴리스 전환·묶음 적용은 입력 불변. | 다 | 공개 C에 이 파일 없음(0 182)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_legacy_disconnect.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 64노드). | 개인값 없음. O·A·D 세 판 바이트 동일. |
| G3-055 | tests/acceptance/test_google_legacy_disconnect.py | 1 | 시험 함수 요약 (서버 수집 64노드) | 서버 수집 노드 64개: test_legacy_completion_refuses_ambiguous_or_changed_inputs_without_writes ×35; test_completed_transaction_cas_before_write_and_failure_restore ×16; test_common_first_and_recovery_keep_rejecting_legacy_applied ×8; test_expired_producer_actual_release_upgrade_bundle_leaves_inputs_unchanged ×4; 그 밖 함수 노드 1개 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_legacy_disconnect.py 노드 64개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |
| G3-056 | tests/acceptance/test_google_legacy_disconnect_edges.py | 1 | 파일 통째 삭제 (55줄) | 만료 시각 경계(599.999초 불허/600초 허용)·알 수 없는 시계 값은 만료 증거가 아님·파일 모드 변경은 트랜잭션 차단. | 다 | 공개 C에 이 파일 없음(0 55)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_legacy_disconnect_edges.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 12노드). | 개인값 없음. O·A·D 세 판 바이트 동일. |
| G3-057 | tests/acceptance/test_google_legacy_disconnect_edges.py | 1 | 시험 함수 요약 (서버 수집 12노드) | 서버 수집 노드 12개: test_unknown_clock_is_not_expiry_evidence ×6; test_file_mode_change_blocks_legacy_transaction ×2; test_expiry_uses_original_six_hundred_second_boundary ×2; 그 밖 함수 노드 2개 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_legacy_disconnect_edges.py 노드 12개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |
| G3-058 | tests/acceptance/test_google_legacy_disconnect_mutations.py | 1 | 파일 통째 삭제 (39줄) | 검사기 의미 규칙을 하나씩 변조(변이)해 시험이 잡는지 확인하는 9개 변이 시험. | 다 | 공개 C에 이 파일 없음(0 39)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_legacy_disconnect_mutations.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 9노드). | 개인값 없음. O·A·D 세 판 바이트 동일. |
| G3-059 | tests/acceptance/test_google_legacy_disconnect_mutations.py | 1 | 시험 함수 요약 (서버 수집 9노드) | 서버 수집 노드 9개: test_semantic_rejection_detects_isolated_mutant ×9 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_legacy_disconnect_mutations.py 노드 9개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |
| G3-060 | tests/acceptance/test_google_release.py | 1 | 파일 통째 삭제 (112줄) | 실제 hejo-release 출력(소스·scripts 없이)으로 설치가 되는지, 검사기·지원 선언 파일이 없으면 릴리스 실패, team-kit 지원 선언이 hejo 선언을 빌려 쓸 수 없음. | 다 | 공개 C에 이 파일 없음(0 112)·공개 수집 목록의 이 파일 노드 0개. 이식 위치: tests/acceptance/test_google_release.py(같은 경로, 서버 기준에서 가져옴; 의존: install/check_google_compat.py 등 위 install 행의 이식과 HEJO_TEAM_KIT_LIB). 이식 뒤 확인: 이 파일 전 노드(서버 수집 5노드). | 개인값 없음. O·A·D 세 판 바이트 동일. 이 파일의 package 고정물이 gate·hub·schemas·install을 격리 복사하므로 공개 위 후보에서도 같은 4폴더가 있어야 한다. |
| G3-061 | tests/acceptance/test_google_release.py | 1 | 시험 함수 요약 (서버 수집 5노드) | 서버 수집 노드 5개: test_t14_released_install_without_source_or_scripts ×2; test_t14_release_missing_required_file_fails ×2; test_t14_team_support_cannot_borrow_hejo_declaration ×1 | 다 | 근거 노드: 서버 기준 수집 목록(ops-collect)의 test_google_release.py 노드 5개(공개 수집 목록 0개). 이식 뒤 모두 통과해야 한다. |  |

#### 표 ② · 73f31ef → a609eb3(후보가 설치본에 더하거나 뺀 동작, 15파일 전체)

| 행ID | 파일 | 덩어리 | 행(함수·절) | 서버 쪽 동작 | 분류 | 근거(공개 위치·시험 노드·결정·이식 위치) | 비고 |
|---|---|---|---|---|---|---|---|
| G4-001 | gate/adapter.py | 1,2 | import hashlib · _project_delivery ContextVar | 프로젝트 인계 전달 상태를 담는 ContextVar와 범위 해시용 hashlib 추가 | 가 | gate/adapter.py:3,40 (같은 import·ContextVar 존재). 확인 시험: gate/tests/test_owner_query.py::test_receive_exposes_same_message_id_in_real_gateway_context (project_scope가 hashlib 사용) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-002 | gate/adapter.py | 3 | _forward(인계 전달 중 송신 위임) | 인계 전달 중인 대상 프로필·대화이면 send/send_typing/stop_typing을 thread_id·hermes_profile 메타로 주 문에 위임하고 그 밖 메서드는 project_transport_unsupported 반환 | 가 | gate/adapter.py:126-134 (같은 분기·같은 메타). 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-003 | gate/adapter.py | 4,6,8 | _button_policy_metadata와 send/edit 적용 | 메타 hejo_button_policy_version이 정수 1이 아니면 invalid_frame, 맞으면 내부 메타 button_policy_version으로 저장(send의 _buttons 뒤, edit의 검증 뒤) | 가 | gate/adapter.py:401-407(함수), 461(send), 515-518(edit, 오류는 SendResult 실패로 반환). 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] ; gate/tests/test_guide_buttons.py::test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-004 | gate/adapter.py | 7,9 | edit 분할 시 정책 상속 | edit이 여러 조각으로 갈라질 때 이전 글에 명시 버전이 있으면 조각 메타에 버전 상속, 조각마다 _button_policy_metadata로 기록 | 가 | gate/adapter.py:494-497(상속), 573(조각 기록). 확인 시험: gate/tests/test_guide_split_policy.py::test_version_inherited_by_supported_split_and_local_patch | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-005 | gate/adapter.py | 5,6 | send 인계 답변 머리말 · _project_referral 메타 | 비방 대화의 인계 전달 중 송신 본문에 '이름 · 인계 답변' 머리말을 한 번만 붙임, 메타 _project_referral을 내부 메타 project_referral로 저장 | 가 | gate/adapter.py:425-429(머리말), 462-463(project_referral 저장). 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-006 | gate/adapter.py | 10,11,12 | owner_message(인계 전달 읽기 허용) | 인계 전달 중 (대상,대화,스레드,글) 일치(carried)이면 수신자 목록 밖이어도 방 구성원이면, 비방은 담당자 불일치여도 읽기 허용 | 가 | gate/adapter.py:664-672. 비인계 경로 불변 확인: gate/tests/test_owner_query.py::test_owner_message_reads_original_and_rejects_foreign_deleted_and_employee ; gate/tests/test_owner_query.py::test_room_owner_query_requires_actual_recipients_and_forwarder_identity. 인계 읽기 자체는 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름); 공개는 files 메타 항목 변수(metadata) 없이 message.get('_meta')를 직접 읽어 같은 조건을 만든다(O의 files 반환은 ①의 별도 행) |
| G4-007 | gate/adapter.py | 13 | register_click_handler 종류 | 클릭 핸들러 종류에 project_referral·project_connection 추가 | 가 | gate/adapter.py:765 | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-008 | gate/adapter.py | 14 | project_scope | 서버 홈 경로의 SHA-256으로 'hejo:' 범위 식별자 생성 | 가 | gate/adapter.py:769-773. 확인 시험: gate/tests/test_owner_query.py::test_receive_exposes_same_message_id_in_real_gateway_context (source.scope_id == gate.project_scope(), 'hejo:' 접두어) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-009 | gate/adapter.py | 14 | project_recipient · project_connection_question · recheck_project_connection · deliver_project | 인계 대상 검증(범위·발신자 권한·대상 직원·방 구성원), 연결 질문 묶기(원 직원 글·미답·보류 결정·제안 수신 가능), 연결 뒤 재검사 핸들러 호출, 원문을 대상 직원 세션에 인계 전달(바쁨·첨부·답변 글이면 거부) | 가 | gate/adapter.py:775-832. 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름); deliver_project의 _delivery_scope 값은 A가 (대상,대화,스레드) 3값, 공개는 (대상,대화,스레드,글) 4값(C-방 작업실 규약, 공개 adapter.py:826). 같은 동작이며 값 길이만 다름 |
| G4-010 | gate/adapter.py | 15,16,17 | click 처리(정책 반영 조회·의견 버튼·보류 결정) | 클릭 대상을 include_policy=True로 읽고, 명시 버튼 글이면 std:comment 기본 버튼 보충을 끄며, 보류 결정 글은 보류 지원 연결이 아니거나 confirm 역할 버튼이면 button_expired | 가 | gate/adapter.py:910(resolve include_policy), 914(std:comment 보충 조건), 916-917(보류 결정 차단). 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] (std:comment가 명시 글에서 button_expired, 구 글에서는 승인 클릭 정상) ; gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름); 공개는 클릭 흐름이 방 요청·질문별 의견(client_key) 때문에 들여쓰기·순서가 재구성되었으나 위 세 판정과 순서(조회→std:comment→보류 차단)는 같음 |
| G4-011 | gate/adapter.py | 18,19,20 | click 처리(직원 인계 제안 승인·거절) | 승인·거절 버튼이 인계 제안에 붙어 있으면 project_referral 핸들러 호출(앱 소스·핸들러 없음·보류 미지원이면 button_expired), 결과가 accepted가 아니면 안내 글 송신 후 dispatch_failed, 승인은 되돌리기 유예 없이(undo_until=지금) 기록, 직원 전달 대신 delivered 상태 기록과 undo_seconds=0 click_ack | 가 | gate/adapter.py:935-947(핸들러 호출·실패 처리), 948(undo_until), 960-964(delivered 기록·click_ack). 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름); 공개는 질문별 의견 구조 안으로 들어갔으나 동작 동일 |
| G4-012 | gate/adapter.py | 21 | _deliver_answer 보류 표지 | 보류 결정 글의 답이면 reply 클릭 핸들러 입력에 defer_decision=True를 실어 보냄 | 가 | gate/adapter.py:975-977. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (보류 결정 답이 직원에게 전달됨: events 확인·승인) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-013 | gate/adapter.py | 22 | retract/redeliver 차단 | 인계 제안 글의 답은 되돌리기·재전달을 already_sent/retract_expired로 거부, 보류 결정 글은 보류 미지원 연결에서 retract_expired | 가 | gate/adapter.py:1051-1057. 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-014 | gate/adapter.py | 23 | build_source(수신 근원) | 수신 근원에 scope_id=project_scope() 부여(세션 환경 HERMES_SESSION_SCOPE_ID가 됨) | 가 | gate/adapter.py:1269. 확인 시험: gate/tests/test_owner_query.py::test_receive_exposes_same_message_id_in_real_gateway_context | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-015 | gate/connection_manager.py | 1,2 | Connections.__init__(project 인자) | 생성자에 project=None 인자를 받아 self.project에 보관 | 가 | gate/connection_manager.py:47,53. 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴); 공개 gate/server.py:160이 project=adapter로 넘김 | c9d9b61과 같은 변경 |
| G4-016 | gate/connection_manager.py | 3,4,5 | perform: 구글 개인 연결 세션 분기(oauth_poll·취소·시간 초과) | 구글 개인 연결(dict 세션 owned['job'])에서 oauth_cancel을 account_cancel 별칭으로 추가 허용, 취소는 세션을 먼저 제거하고 account_cancel 실행·감사 기록(action=account_cancel), 상태 확인은 세션 동일성(is not owned)·만료(TIMEOUT)·pending·done 순으로 판정해 status/reason 반환, 비-dict 세션 거부 조건을 oauth_poll 전용으로 재배치 | 다 | 이식 위치: 공개 c0fda0d gate/connection_manager.py:perform(공개 243-264행의 employee-account 분기 옆). 공개 C에는 구글 개인 연결 전용 dict 세션 경로(team:google-personal)가 없다(공개 gate/에 google-personal·disconnect_mode 없음, grep 확인). 원본 판: a609eb3 gate/connection_manager.py:246-272 (설치본 73f31ef 같은 파일 246-258의 구글 경로를 수정한 것). 이식 뒤 확인할 시험: 서버 기준의 tests/acceptance/test_google_disconnect.py(test_t06_poll_and_cancel_are_bound_to_originating_device·test_t06_cancel_without_session_does_not_bypass_reauth·test_t06_cross_profile_cannot_read_job·test_t06_active_cancel_is_one_use_and_audits_only_public_labels·test_t06_new_connect_and_disconnect_invalidate_prior_gate_capabilities)와 공개 gate/tests/test_connections.py 전체 | 구글 연결 줄(비교 ① 삭제쪽의 73f31ef 구글 분기)과 한 덩어리로 이식해야 한다. 설치본 73f31ef 판 대비 달라진 동작: 만료 판정이 pending이 아닐 때도 TIMEOUT 오류로 우선하고, 취소는 세션 제거 후 실행, 상태 확인 중 세션이 바뀌면 UNKNOWN_JOB. 개인값 없음 |
| G4-017 | gate/connection_manager.py | 5,6,7 | perform/execute: 연결 질문(project_question) 결합과 연결 뒤 재검사 | account_connect에 project_question이 오면 project.project_connection_question으로 묶어 없으면 PROJECT_REQUEST_CHANGED 거부, 인계 제안이 없으면 질문 해제, 세션에 question 보관, 연결 완료 시 project.recheck_project_connection 결과를 project_recheck·instruction으로 반환 | 가 | 동작은 공개 gate/connection_manager.py:326-338(project_question 결합·PROJECT_REQUEST_CHANGED·질문 해제·세션 5-튜플에 question 보관)과 245-264(완료 뒤 recheck_project_connection 호출, project_recheck·instruction 반환)에 있음. 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴) | 공개의 자리는 employee_binding으로 검증된 연결의 account_connect 분기다. A의 같은 의미 코드는 google-personal 전용 분기 안에 있으므로, 구글 연결 분기를 이식하는 행(앞 행, 분류 다)에 이 질문 결합·재검사 호출이 함께 실려야 한다. 구글 개인 연결이 공개의 employee_binding 분기를 타는지는 키트 판 의존이라 확인하지 못함 |
| G4-018 | gate/discord.py | 1 | 체크 목록 상호작용의 카드 조회 | 체크 목록 버튼 눌림에서 카드를 history.present(mid, defer_ready=False)로 읽어 보류 결정이면 버튼·답을 숨김 | 가 | gate/discord.py:390. 보류 지원 숨김을 직접 확인하는 공개 시험 노드 없음. 같은 경로의 회귀 확인: tests/acceptance/test_discord_checklist.py::test_at_lt_23_two_ticks_then_write_puts_the_apps_sentence_in_the_thread ; tests/acceptance/test_discord_checklist.py::test_at_lt_24_a_double_press_writes_one_answer | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-019 | gate/discord.py | 2,3 | question_display(디스코드 카드 표시) | 질문 표시에서 include_policy=True로 읽고, 보류 결정 글이면 디스코드에 대기 카드를 만들지 않음(빈 문자열·뷰 없음) | 가 | gate/discord.py:1013,1027. 보류 결정 분기를 직접 확인하는 공개 시험 노드 없음. 같은 경로의 회귀 확인: tests/acceptance/test_discord_buttons.py::test_at_hb_27b_reconcile_fetches_only_waiting_card ; tests/acceptance/test_discord_buttons.py::test_at_hb_27b_general_reply_updates_question_once | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-020 | gate/history.py | 1,2,8 | import reply_rules · _button_changes · defer_frames · button_change() | 기본 버튼 변경 저장소를 모든 정책 변경 저장소(_button_changes)로 일반화하고 보류 프레임 집합(defer_frames)과 button_change 조회 추가 | 가 | gate/history.py:15,32-33,117-118 (이 파일은 A와 바이트 동일). 확인 시험: gate/tests/test_guide_buttons.py::test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery ; gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] | c9d9b61과 같은 변경 |
| G4-021 | gate/history.py | 3 | 메시지 색인(버전·최종 결정 영수증·보류 표지) | 메시지 행에서 button_policy_version을 읽고, 승인·거절 undo 라벨이면 final_decision_receipt, 보류 결정이면 defer_decision·defer_frames, 명시 버튼 글이 버튼 없음·closed이면 빈 버튼 변경 기록 | 가 | gate/history.py:66-77. 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] ; gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] | 파일 바이트 동일 |
| G4-022 | gate/history.py | 4,5,6,7 | 수정·상태 프레임 색인 | 수정·상태 프레임에서도 메타 버전을 추적해 명시 버튼 글이면 question_buttons로 버튼 변경 기록, 보류 결정 표지 갱신, 기존 기본 버튼 보충은 standard()/[]로 기록 | 가 | gate/history.py:86-109. 확인 시험: gate/tests/test_guide_buttons.py::test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery (edit·state 프레임의 buttons == []) ; gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] | 파일 바이트 동일 |
| G4-023 | gate/history.py | 9,10,11 | resolve(include_policy) | resolve에 include_policy 인자를 추가하고 보류 결정 표지를 계산하며 기본 호출에서는 정책 내부 키(button_policy_version·defer_decision·final_decision_receipt)를 제거 | 가 | gate/history.py:155-173. 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] (질의 행에 button_policy_version 키가 없음) ; gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] | 파일 바이트 동일 |
| G4-024 | gate/history.py | 12 | present(defer_ready) | 보류 미지원 연결에는 보류 결정 글의 버튼·답을 비우고 내부 키를 제거해 보여 줌 | 가 | gate/history.py:176-185. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (구 연결의 items[0].buttons == []·waitingButtonIDs 비어 있음) | 파일 바이트 동일 |
| G4-025 | gate/history.py | 13,14,15,16,17 | HistorySession(defer_ready 협상과 표시) | 세션이 defer_ready를 가지고 컨텍스트 설치 시 갱신, 보류 지원이 없는 세션의 컨텍스트 교체는 거부, 메시지·상태 조회는 present로 읽음 | 가 | gate/history.py:261,275,285,348,387. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] | 파일 바이트 동일 |
| G4-026 | gate/history.py | 18,19 | HistoryContext(deferReady·defer: 키) | 컨텍스트 문서의 deferReady를 읽고, 보류 지원이 아니면 defer: 키를 invalid_query로 거부하며 값은 '1' 또는 None만 허용 | 가 | gate/history.py:498,508. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (구 세션의 deferReady 컨텍스트가 400) | 파일 바이트 동일 |
| G4-027 | gate/history_queries.py | 1,2,3 | has_default_buttons · question_buttons | 명시 버튼 글에는 기본 버튼을 보충하지 않고, closed이면 빈 버튼, 보류 결정이면 confirm 역할 버튼 id에 'defer:' 접두어 | 가 | gate/history_queries.py:64-77 (줄번호는 공개가 thinking 정의를 context로 옮겨 3줄 위). 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] ; gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (마지막 버튼 id가 defer:로 시작) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-028 | gate/history_queries.py | 4,5,6 | answer_positions | 보류 결정 글의 답 위치는 최종 결정 영수증(승인·거절) 답만 인정하고 그 전에는 None | 가 | gate/history_queries.py:85-99. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (보류 중 items[0].answer is None, 승인 뒤 finalDecision True) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-029 | gate/history_queries.py | 7,8 | thread_fields | 명시 버튼 글은 버튼이 없고 답·체크리스트도 없으면 질문으로 보지 않고 버튼 표시 필드를 []로 고정 | 가 | gate/history_queries.py:134-136,145-146. 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] (ordinary 글 buttons == []) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-030 | gate/history_queries.py | 9 | held_by_member · actionable | 보류 결정이면 'defer:'+id 값 1을, 일반 글이면 'confirm:'+id 값 존재를 회원 보류로 판정, 보류 결정은 보류 지원 컨텍스트에서만 실행 가능 | 가 | gate/history_queries.py:174-181. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (confirm 패치만으로는 waiting 유지, defer 패치 뒤 waiting 비어 있음) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-031 | gate/history_queries.py | 10,11,12,13,14,15 | assess(대기 판정) | 대기 질문 후보에 명시 버튼 글 포함, 보류 판정을 held_by_member·actionable로 교체, 명시 버튼 글은 체크리스트가 없으면 pendingID를 waiting에서 제외 | 가 | gate/history_queries.py:187,205,222,235,240-245. 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] (waitingButtonIDs == [legacy 글]) ; gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-032 | gate/history_queries.py | 16,17,18,19,20 | HistoryQueries(정책 포함 조회·보류 판정) | 정책 포함 조회로 답·상태·알림 후보를 읽고, 보류 중이거나 실행 불가인 글은 확인됨으로 취급, 보류 결정 글은 답이 생기면 목록에서 제외 | 가 | gate/history_queries.py:285-286,295,311-314,344,412-413. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-033 | gate/local.py | 1,2 | 로컬 입구(POST 필드·PATCH 메타) | POST 본문의 button_policy_version을 hejo_button_policy_version 메타로 전달, PATCH는 text·buttons·button_policy_version 중 하나만 와도 _hejo_local 메타와 함께 edit_message를 호출 | 가 | gate/local.py:174(POST 필드 목록), 231-233(PATCH 메타). 확인 시험: gate/tests/test_guide_split_policy.py::test_version_inherited_by_supported_split_and_local_patch (PATCH 뒤 메시지 행 전부 button_policy_version==1) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-034 | gate/reply_rules.py | 1 | EXPLICIT_BUTTONS_VERSION · HISTORY_DEFER · explicit_buttons_only · defer_decision | 명시 버튼 버전 상수 1, 보류 협상 문자열, 버전 확인 함수, 표준 라벨(승인·거절·의견·확인) 전부 reply 종류이면 보류 결정으로 판정하는 함수 추가 | 가 | gate/reply_rules.py:31-46 (A와 바이트 동일). 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] ; gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] ; gate/tests/test_guide_buttons.py::test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery | 파일 전체가 A와 같음. 후보가 만든 이 파일은 공개에 같은 이름·같은 내용으로 있음 |
| G4-035 | gate/server.py | 1,2,4,5 | import reply_rules · Connection.defer_ready · X-Hejo-History-Defer 헤더 · deferReady 협상 | 연결의 defer_ready(이력 세션이 보류 지원이고 history-defer-v1 기능 협상됨), 컨텍스트 응답 헤더에 협상 문자열, deferReady 요청인데 기능 미협상이면 invalid_query | 가 | gate/server.py:16,93-95,548,583. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (기능 없는 연결의 deferReady 컨텍스트가 400) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-036 | gate/server.py | 3 | GateServer 연결 관리자에 project 전달 | Connections(home, employees, project=adapter)로 관리자를 만들어 연결 뒤 재검사가 어댑터를 부를 수 있게 함 | 가 | gate/server.py:160. 공개 시험 노드 없음(공개 gate 시험이 이 동작을 직접 확인하지 않음; 공개 수락 문서 tests/acceptance/HEJO-GUIDE-BUTTONS.md AT-GB-05~08·11이 키트·앱 쪽 시험을 가리킴) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-037 | gate/server.py | 6,7 | 메시지 상태 조회(finalDecision)·메시지 조회 present | 보류 지원 컨텍스트에서 상태 조회에 finalDecision(답 역할이 승인·거절)을 싣고, 메시지 조회는 present로 읽음 | 가 | gate/server.py:661-665,678. 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (states['items'][0]['finalDecision'] is True) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-038 | gate/server.py | 8,9,10 | project(프레임 투사: 버튼 변경 반영·보류 프레임 비움) | message·edit·state 프레임의 버튼을 history.button_change로 덮고, 없을 때만 기존 question_buttons/styled 경로, 보류 프레임은 보류 미지원 연결에 buttons=[]로 보냄 | 가 | gate/server.py:1020-1033. 확인 시험: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] ; gate/tests/test_guide_buttons.py::test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery (replay 프레임 buttons) ; gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (구 연결 hidden['buttons'] == []) | 공개 c9d9b61(가이드북 버튼과 승인 후 직원 인계 통합)이 같은 변경을 같은 파일에 넣은 커밋이며 A의 이 파일 변경 줄 집합과 일치(adapter만 O의 files 메타 변수 차이로 한 줄 문맥만 다름) |
| G4-039 | gate/tests/test_guide_buttons.py | 1 | 새 파일(시험 3노드) | 명시 버전이 기본 버튼 보충을 끄고 구 글 클릭은 보존, 재생 중 버전 승급·복구 시 프레임 일관성 | 가 | gate/tests/test_guide_buttons.py 전체(80줄, A와 바이트 동일). 공개 노드: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None]·[asked] ; gate/tests/test_guide_buttons.py::test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery | 공개에 같은 이름·같은 내용으로 있음(공개 C-GUIDE-BUTTONS 851d87f 계열 통합 c9d9b61 소속) |
| G4-040 | gate/tests/test_guide_split_policy.py | 1 | 새 파일(시험 1노드) | 분할 edit과 로컬 PATCH가 명시 버전을 상속하는지 | 가 | gate/tests/test_guide_split_policy.py 전체(30줄, A와 바이트 동일). 공개 노드: gate/tests/test_guide_split_policy.py::test_version_inherited_by_supported_split_and_local_patch | 공개에 같은 이름·같은 내용으로 있음 |
| G4-041 | gate/tests/test_owner_query.py | 1 | test_receive_exposes_same_message_id_in_real_gateway_context | HERMES_SESSION_SCOPE_ID 기대값을 빈 문자열에서 source.scope_id == gate.project_scope()·'hejo:' 접두어로 변경 | 가 | gate/tests/test_owner_query.py:76-77 (같은 두 단언). 공개 노드: gate/tests/test_owner_query.py::test_receive_exposes_same_message_id_in_real_gateway_context | 공개 파일은 A 판과 다른 줄(files 인자)이 따로 있으나 이 덩어리와 무관 |
| G4-042 | schemas/hejo-history-v1.json | 1,2,3 | 이력 계약 스키마 | 컨텍스트에 deferReady 불리언, 키 패턴에 defer: 추가, 메시지 상태 응답에 finalDecision 불리언 | 가 | schemas/hejo-history-v1.json (A와 바이트 동일). 확인 시험: gate/tests/test_defer_contract.py::test_gate_negotiation_legacy_confirm_and_final_receipts[\uc2b9\uc778]·[\uac70\uc808] (스키마 검증을 거치는 컨텍스트·상태 응답) | 파일 바이트 동일 |
| G4-043 | schemas/hejo-local-v1.json | 1,2 | 로컬 계약 스키마 | post·patch 본문에 button_policy_version(정수, const 1) 추가 | 가 | schemas/hejo-local-v1.json (A와 바이트 동일). 확인 시험: gate/tests/test_guide_split_policy.py::test_version_inherited_by_supported_split_and_local_patch (로컬 PATCH가 스키마 통과 후 처리) | 파일 바이트 동일 |
| G4-044 | tests/acceptance/test_google_bundle.py | 1 | bundle 고정 장치(명부 입력) | 소유자 명부 owner/team.yaml의 가짜 에이전트 값을 {'roles': ['personal'], 'apps': []}에서 {'access': ['personal'], 'apps': []}로 바꿈(72행, 1줄). 키트의 현재 명부 키 이름 access에 맞춘 시험 입력 갱신 | 다 | 이식 위치: 공개 c0fda0d에는 이 파일이 없다(공개 tests/acceptance/에 test_google_* 없음, 공개 수집 목록에도 없음). 구글 줄을 이식할 때 서버 기준의 tests/acceptance/test_google_bundle.py를 가져오되 72행은 a609eb3 판의 'access'를 쓴다. 이식 뒤 확인할 시험: 서버 기준 수집의 tests/acceptance/test_google_bundle.py 전 노드(39개, 예: test_bundle_apply_then_whole_rollback_preserves_selection_and_grants) | D(64a20c7)·ea3a703의 같은 파일에는 이 72행 변경이 없다(git show로 확인: 72행이 'roles' 그대로). D·ea3a703이 이 파일에 한 변경은 다른 3곳(182·282·325행 근처의 atomic_write 대역 fail/concurrent가 **kwargs를 받아 원본에 넘김, 6줄 바꿈)이며 A의 72행과 겹치지 않아 둘을 함께 적용할 수 있다. 개인값 없음 |
| G4-045 | tests/acceptance/test_google_legacy.py | 1 | test_each_write_failure_restores_only_links_and_receipt(point 1-8 × after_write 두 값) | 정책 모듈의 subprocess.run을 감싸 ['ps','-axo','pid=,command='] 호출에만 'pid 999999 /usr/bin/true' 한 줄(유휴 작업자 관찰)을 돌려주고 그 밖 호출은 원래 함수로 넘김(8줄 추가). 호스트 실제 프로세스 목록에 의존하지 않도록 한 시험 입력 갱신 | 다 | 이식 위치: 공개 c0fda0d에는 이 파일이 없다. 구글 줄 이식 때 서버 기준의 tests/acceptance/test_google_legacy.py에 이 8줄(a609eb3 판 176-183행)을 더해 가져온다. 이식 뒤 확인할 시험: tests/acceptance/test_google_legacy.py::test_each_write_failure_restores_only_links_and_receipt[False-1] 등 16노드(서버 기준 수집 목록) | D(64a20c7)·ea3a703의 같은 파일은 설치본 73f31ef 판과 바이트 동일(git show 대조: 변경 없음)이라 이 8줄이 없다. 이 파일의 'roles': [] 명부 값(56행)은 A에서도 바뀌지 않았다. 개인값 없음 |

#### 표 ③ · pr12 패치 4종(ops-deployed·ops-local·public-main·public)의 덩어리

| 행ID | 파일 | 덩어리 | 행(함수·절) | 서버 쪽 동작 | 분류 | 근거(공개 위치·시험 노드·결정·이식 위치) | 비고 |
|---|---|---|---|---|---|---|---|
| G5-001 | gate/rooms.py | 패치 4종 공통 덩어리 1 (ops-deployed 1, ops-local 1, public-main 1, public 1) | ROOM_MEMBERSHIP 상수 | rooms.py 맨 위에 ROOM_MEMBERSHIP='room_membership' 기능 이름 상수를 둔다 | (가) | gate/rooms.py:10 같은 상수. 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle | 패치 4종 SHA-256이 impl-report PR-6·12 표와 같다(ops-deployed f1aeb2ad…, ops-local 420abec1…, public-main 07f9f1ad…, public 5502110a…). 기준 커밋: ops-deployed=73f31ef, ops-local=a609eb3, public-main=851d87f, public=4166e6c. 4종 모두 6파일 26덩어리이고 변경(+/-) 줄이 같다. rooms.py·journal.py·schemas·시험 파일은 @@ 헤더까지 바이트 동일, adapter.py·server.py는 @@ 줄 번호(오프셋)만 4종이 다르고 변경 줄은 같다. 이 패치들은 diff --git 헤더가 없어 hunks.py --patch가 빈 출력이라 덩어리 번호는 패치 파일 안 같은 파일 구간의 @@ 순서(1부터)로 직접 셌다. 시험 파일 경로는 패치 안에서 tests/acceptance/test_room_discord_compatibility.py(지시문의 gate/tests/가 아님). 공개 C에는 gate/tests/·tests/acceptance/ 어느 쪽에도 같은 이름 파일이 없다(cat-file 확인). |
| G5-002 | gate/rooms.py | 패치 4종 공통 덩어리 2 (ops-deployed 2, ops-local 2, public-main 2, public 2) | room_save_record 구성원 검증·대표 승계 | membership 쓰기에서 1명 방을 허용(구성원 2명 미만 거부는 membership 아닐 때만), 대표가 빠지면 기존 순서에서 남은 첫 구성원이 대표가 됨, 구성원 중복·미등록 직원 거부 | (가) | gate/rooms.py:42-52(lead 승계 :49-50, 2명 미만 거부 :51-52). 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(대표 beta 승계 단언, 쓰기 꺼짐일 때 1명 방 invalid_room), gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen | 같은 동작이며 C는 0명 거부 줄이 앞에 더해졌다(G5-003 참조) |
| G5-003 | gate/rooms.py | 패치 4종 공통 덩어리 2 (ops-deployed 2, ops-local 2, public-main 2, public 2) | room_save_record 0명 저장 | membership+기존 방이면 members=[]·lead=None 저장을 허용하고 archived=True로 기록, 기존 방이 이미 0명이면 거부 | (나) | docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/rw-public-design.md C-2(일반 방 편집의 0명 저장은 invalid_room, 0명 방은 에이전트 관리 해고·삭제 경로에서만 생김)와 공개 커밋 7b79d4e(방 작업실 통합 2). 공개 C gate/rooms.py:46 `not members`면 invalid_room, gate/agent_deletion.py:224-227이 0명 보관을 만듦. 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle (members=[] invalid_room 단언), gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen | 사용자 결정으로 일반 편집의 0명 저장을 막았으므로 이식하지 않는다. impl-report V-2의 `마지막 구성원을 제외하면 대표 없는 보관 방`은 C에서 에이전트 관리 경로가 대신한다 |
| G5-004 | gate/rooms.py | 패치 4종 공통 덩어리 2 (ops-deployed 2, ops-local 2, public-main 2, public 2) | room_save_record 역할(description) 기본값 | description을 생략하면 빈 문자열로 저장(frame.get('description','')) | (나) | rw-public-design.md C-1(생략해도 저장된 방 역할 보존, welcome features에 room_description_preserve)과 공개 커밋 7b79d4e. 공개 C gate/rooms.py:54 `frame.get('description', existing description)`. 시험 gate/tests/test_rooms.py::test_welcome_names_the_role_preserving_save_by_feature_not_by_version, gate/tests/test_rooms.py::test_rw03_local_single_room_closes_legacy_peers_and_preserves_role | 패치 쪽 한 줄은 서버 구판 동작이고 C가 의도적으로 보존 방식으로 바꿈. 이식하지 않는다 |
| G5-005 | gate/rooms.py | 패치 4종 공통 덩어리 3 (ops-deployed 3, ops-local 3, public-main 3, public 3) | room_command 쓰기 협상·개정 충돌 검사 | 쓰기가 켜져 있으면 room_membership 미협상 연결은 update_required, 빈 방 보관 해제는 invalid_room, 미협상 연결의 expected_revision·1명 미만 기존 방 쓰기는 room_writes_disabled, 협상 연결의 기존 방 쓰기는 expected_revision이 마지막 방 기록 seq와 다르면 room_conflict | (가) | gate/rooms.py:71-83. 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(update_required, room_conflict 단언, room_writes_disabled), gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen(빈 방 보관 해제 invalid_room) | 줄 단위로 동일 |
| G5-006 | gate/rooms.py | 패치 4종 공통 덩어리 3 (ops-deployed 3, ops-local 3, public-main 3, public 3) | room_command room_save_record 호출 | room_save_record에 membership=membership을 넘김 | (가) | gate/rooms.py:86. 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle |  |
| G5-007 | gate/rooms.py | 패치 4종 공통 덩어리 4 (ops-deployed 4, ops-local 4, public-main 4, public 4) | room_command 1명 이하 방 저장 전 구앱 닫기 | 1명 이하 방 레코드를 처음 저장하기 전(has_compact_rooms 거짓) close_legacy_room_peers를 호출해 기존 연결을 닫음 | (가) | gate/rooms.py:95-96. 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(welcome 대기 중인 구앱도 update_required 뒤 종료), gate/tests/test_rooms.py::test_rw03_local_single_room_closes_legacy_peers_and_preserves_role |  |
| G5-008 | gate/rooms.py | 패치 4종 공통 덩어리 5 (ops-deployed 5, ops-local 5, public-main 5, public 5) | room_command 지역 변수 이름 discord→bridge | 디스코드 브리지 지역 변수 이름만 바꿈(동작 같음) | (가) | gate/rooms.py:62,108-109가 같은 변수를 discord 이름 그대로 쓰며 동작(저장 뒤 discord.recorded(saved))이 같다. 시험 tests/acceptance/test_discord.py::test_at_hd_14_room_lifecycle | 이름 바꿈만이며 이식 불필요 |
| G5-009 | gate/journal.py | 패치 4종 공통 덩어리 1 (ops-deployed 1, ops-local 1, public-main 1, public 1) | HejoJournal.__init__ | room_revisions={}와 has_compact_rooms=False 필드 추가 | (가) | gate/journal.py:59,62. 시험 gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen | C는 room_policies·room_delegations 필드가 더 있음 |
| G5-010 | gate/journal.py | 패치 4종 공통 덩어리 2 (ops-deployed 2, ops-local 2, public-main 2, public 2) | HejoJournal 복구 초기화 | 저널 재생 전 room_revisions·has_compact_rooms를 초기화 | (가) | gate/journal.py:119,122. 시험 gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen |  |
| G5-011 | gate/journal.py | 패치 4종 공통 덩어리 3 (ops-deployed 3, ops-local 3, public-main 3, public 3) | HejoJournal._index 방 개정·1명 방 표지 | room 레코드는 room_revisions[id]=seq, 1명 미만 방이 있으면 has_compact_rooms 참, room_delete는 개정 제거 | (가) | gate/journal.py:133-136,148. 시험 gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen(welcome rooms[].revision=2), gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle |  |
| G5-012 | gate/adapter.py | 패치 4종 공통 덩어리 1 (ops-deployed 1, ops-local 1, public-main 1, public 1); 변경 줄 동일, @@ 줄 번호는 ops-deployed·public 289/289, ops-local·public-main 299/299 | thread_branch 0명 방 차단 | 스레드 분기 전 방이 있고 구성원이 없으면 room_read_only 오류 | (가) | gate/adapter.py:353-354(thread_deleted 검사 앞에 같은 분기). 이 줄을 직접 확인하는 공개 시험 노드는 찾지 못함(0명 방 분기 요청 시험 없음) | 코드는 같고 시험 근거는 없음. 이식 뒤 패치의 시험 파일로 보강할 수 있으나 방 쓰기 시험에 분기 단언은 없다 |
| G5-013 | gate/adapter.py | 패치 4종 공통 덩어리 2 (ops-deployed 2, ops-local 2, public-main 2, public 2); 변경 줄 동일, @@ 줄 번호는 ops-deployed 861/864, ops-local 989/992, public-main 986/989, public 858/861 | receive 방 송신 0명 방 차단 | 방 송신 검증에서 방이 있고 구성원이 없으면 room_read_only, 그 다음에 member_required | (가) | gate/adapter.py:1203-1206. 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(0명 방 송신 시 room_read_only) | C는 같은 사유로 :256-257(RoomReadOnly), :317-318(thread_delete)에도 차단을 둔다 |
| G5-014 | gate/server.py | 패치 4종 공통 덩어리 1 (ops-deployed 1, ops-local 1, public-main 1, public 1); @@ 줄 번호(오프셋)만 4종이 다르고 변경 줄은 같다 | import ROOM_MEMBERSHIP | server.py가 rooms의 ROOM_MEMBERSHIP을 가져옴 | (가) | gate/server.py:35(ROOM_DESCRIPTION_PRESERVE와 함께). 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle |  |
| G5-015 | gate/server.py | 패치 4종 공통 덩어리 2 (ops-deployed 2, ops-local 2, public-main 2, public 2); @@ 줄 번호(오프셋)만 4종이 다르고 변경 줄은 같다 | Server.__init__ room_membership_writes | extra.room_membership_writes가 참일 때만 구성원 쓰기 켬(기본 꺼짐) | (가) | gate/server.py:150. 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(꺼진 채 시작해 켠 뒤 재접속) |  |
| G5-016 | gate/server.py | 패치 4종 공통 덩어리 3 (ops-deployed 3, ops-local 3, public-main 3, public 3); @@ 줄 번호(오프셋)만 4종이 다르고 변경 줄은 같다 | picture 방 사진 변경 0명·1명 방 차단 | 방 사진 쓰기에서 구성원이 없거나(쓰기 꺼짐이면 1명도) HTTP 409 room_read_only | (가) | gate/server.py:820-821 같은 조건·응답. 이 줄을 확인하는 공개 시험 노드는 찾지 못함(room_read_only 사진 단언은 공개 시험에 없음) | 코드 동일, 시험 근거 없음 |
| G5-017 | gate/server.py | 패치 4종 공통 덩어리 4 (ops-deployed 4, ops-local 4, public-main 4, public 4); @@ 줄 번호(오프셋)만 4종이 다르고 변경 줄은 같다 | room_membership_peer·close_legacy_room_peers | rooms·room_membership을 모두 협상한 연결만 새 형식 대상, 아니면 update_required 뒤 1008로 닫음(발행 줄 안에서 호출) | (가) | gate/server.py:976-993. 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle, gate/tests/test_rooms.py::test_rw03_local_single_room_closes_legacy_peers_and_preserves_role | C는 welcome 대기 중인 연결(self.welcoming)도 닫는 대상에 포함해 더 넓음 |
| G5-018 | gate/server.py | 공통(ops-deployed 5, public 5; 본문 동일, 끝쪽 문맥만 ops-local·public-main과 다름) | project 방 레코드에 revision 주입(구판 문맥) | membership 연결에 나가는 live room 프레임에 room.revision=seq를 넣음. 이 덩어리의 문맥은 question_buttons만 쓰는 구판 project 본문 | (라) | 공개 C gate/server.py:1016-1035 project에는 이 주입이 없고 live room 프레임은 revision 없이 나감(welcome 쪽만 :1165-1168에서 revision을 붙임). 앱은 seq를 개정으로 씀: app/Sources/ConversationModel.swift:815 `room.revision=seq`, gate/README.md:35 `welcome.rooms[].revision 또는 최신 room 기록의 seq`, impl-report V-2 `welcome의 revision 및 방 기록 seq가 같은 원본`. 공개 시험 gate/tests/test_rooms.py:80,215가 welcome만 revision을 단언 | 의도적 제거를 증명하는 결정 문서·공개 커밋을 찾지 못함(이 주입은 에이전트 관리 공개 브랜치에도 없고 PR-12 패치에만 있음). 보존할 원본: pr12-ops-deployed.patch(f1aeb2ad…)·pr12-public.patch(5502110a…), role-workflow/75-cb08223a 브랜치의 .build/agent-management/round8/. 패치 시험 파일의 created['room']['revision']==created['seq'] 단언이 C에서 실패함. 앱이 seq를 쓰므로 소비자 영향은 없는 것으로 보이나 와이어 스키마상 revision은 선택 항목 |
| G5-019 | gate/server.py | 공통(ops-local 5, public-main 5; 본문 동일, 끝쪽 문맥이 button_change 투영 분기) | project 방 레코드에 revision 주입(현행 문맥) | 위와 같은 revision 주입이며 문맥만 C와 같은 button_change 투영 분기 | (라) | 공개 C gate/server.py:1016-1035 project에는 이 주입이 없다(G5-018과 같은 판단). 같은 근거: ConversationModel.swift:815, gate/README.md:35, impl-report V-2 | G5-018과 변경 줄이 같고 문맥만 다름. 보존할 원본: pr12-ops-local.patch(420abec1…)·pr12-public-main.patch(07f9f1ad…). 판단 결과는 G5-018과 같이 정해야 함 |
| G5-020 | gate/server.py | 패치 4종 공통 덩어리 6 (ops-deployed 6, ops-local 6, public-main 6, public 6); @@ 줄 번호(오프셋)만 4종이 다르고 변경 줄은 같다 | sync 중 연결 끊김 조기 반환 | sync 페이지 전송 루프에서 conn이 connections에 없으면 반환(닫힌 구앱에 계속 보내지 않음) | (가) | gate/server.py:1041(`history_locked or conn not in self.connections`). 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(구앱 닫힘 확인) | C는 history_locked 조건이 더 붙음 |
| G5-021 | gate/server.py | 패치 4종 공통 덩어리 7 (ops-deployed 7, ops-local 7, public-main 7, public 7); @@ 줄 번호(오프셋)만 4종이 다르고 변경 줄은 같다 | hello 처리 welcome 조립(발행 줄 안 원자 처리) | 발행 줄 안에서 room_peer 판정, 1명 방이 저장된 뒤 구앱은 welcome 없이 update_required, 협상 연결은 rooms에 revision을 붙여 welcome, features는 쓰기 켜짐일 때만 room_membership, history-v1 세션을 같은 구간에서 고정, 수신 루프에서 닫힌 연결 중단 | (가) | gate/server.py:1150-1202(welcome 조립), :1198-1199(update_required), :1121-1122(has_compact_rooms 사전 거절), :1237(수신 루프 종료). 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle, gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen(welcome rooms revision), gate/tests/test_history_transport.py::test_history_starts_at_head_then_live_and_old_mode_still_replays | 자리만 옮긴 확장판: C는 welcoming 집합과 에이전트 정리 협상이 더해짐 |
| G5-022 | gate/server.py | 패치 4종 공통 덩어리 7 (ops-deployed 7, ops-local 7, public-main 7, public 7); @@ 줄 번호(오프셋)만 4종이 다르고 변경 줄은 같다 | welcome features 목록 | 협상 연결의 welcome.features를 쓰기 켜짐이면 [room_membership], 아니면 []로 보냄 | (나) | rw-public-design.md C-1(기능 협상) + 공개 커밋 7b79d4e. 공개 C gate/server.py:1169-1175는 rooms를 광고한 연결에 room_description_preserve도 넣음. 시험 gate/tests/test_rooms.py::test_welcome_names_the_role_preserving_save_by_feature_not_by_version, gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(features 단언이 [room_description_preserve]·[room_membership, room_description_preserve]) | 패치 시험 파일의 features==[] 단언은 C에서 달라진다(G5-029에 정리) |
| G5-023 | schemas/hejo-wire-v1.json | 패치 4종 공통 덩어리 1 (ops-deployed 1, ops-local 1, public-main 1, public 1) | welcome 정의 features | welcome에 features 속성($ref hello.features) 추가 | (가) | schemas/hejo-wire-v1.json:528-530. 시험 gate/tests/test_boundaries.py::test_schema_contract, gate/tests/test_boundaries.py::test_room_reader_accepts_staged_room_states |  |
| G5-024 | schemas/hejo-wire-v1.json | 패치 4종 공통 덩어리 2·3 (ops-deployed 2·3, ops-local 2·3, public-main 2·3, public 2·3) | room 정의 members minItems 제거·lead null 허용·revision | room 프레임의 members minItems 2를 제거하고 lead를 string\|null로 하고 revision 정수 속성을 추가 | (가) | schemas/hejo-wire-v1.json:1513-1520(members, minItems 없음), :1521-1526(lead string\|null), :1537-1540(revision). 시험 gate/tests/test_boundaries.py::test_room_reader_accepts_staged_room_states |  |
| G5-025 | schemas/hejo-wire-v1.json | 패치 4종 공통 덩어리 4 (ops-deployed 4, ops-local 4, public-main 4, public 4) | room 정의 0명 방 조건 | members가 0개면 lead는 null이고 archived는 true, 아니면 lead는 string(if/then/else) | (가) | schemas/hejo-wire-v1.json:1551-1574. 시험 gate/tests/test_boundaries.py::test_room_reader_accepts_staged_room_states(empty room 허용, archived=false·lead 있음 거부) | C가 일반 편집의 0명 저장을 막아도 에이전트 관리 경로가 만든 0명 방은 읽어야 해서 스키마는 유지 |
| G5-026 | schemas/hejo-wire-v1.json | 패치 4종 공통 덩어리 5 (ops-deployed 5, ops-local 5, public-main 5, public 5) | room_save 요청 정의 | room_save의 members minItems 제거, lead를 string\|null로, expected_revision(정수>=1) 추가 | (가) | schemas/hejo-wire-v1.json:1614-1632. 시험 gate/tests/test_boundaries.py::test_room_reader_accepts_staged_room_states, gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(expected_revision 사용) |  |
| G5-027 | schemas/hejo-wire-v1.json | 패치 4종 공통 덩어리 6·7 (ops-deployed 6·7, ops-local 6·7, public-main 6·7, public 6·7) | room_archive·room_delete 요청 expected_revision | room_archive와 room_delete에 expected_revision(정수>=1) 속성 추가 | (가) | schemas/hejo-wire-v1.json:1658(room_archive), :1683(room_delete). 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle | room_archive·room_delete의 개정 충돌 검사는 gate/rooms.py:81-83이 같은 분기로 처리(이 두 요청에 대한 독립 시험 노드는 찾지 못함) |
| G5-028 | tests/acceptance/test_room_discord_compatibility.py | 패치 4종 공통 덩어리 1 (ops-deployed 1, ops-local 1, public-main 1, public 1); 새 파일 136줄 | test_pr12_reader_first_then_room_writes_and_disabled_recovery 전체 | 실제 웹 전송 계층과 디스코드 브리지(대역)를 쓰는 한 개의 시험: 읽기판 먼저, 쓰기 켠 뒤 1인·0인 방 전환, 구앱 종료, 디스코드 웹후크 이름 변경·첨부·보관 분류 이동·게시물 수 보존, 쓰기를 끄고 재시작해도 읽기·이력·첨부 보존 | (다) | 이식 위치: tests/acceptance/test_room_discord_compatibility.py(공개 C에 없음). 원본: pr12-public-main.patch의 같은 새 파일 덩어리(SHA 07f9f1ad…), 패치와 같은 이름의 loose 사본은 role-workflow/75-cb08223a의 .build/agent-management/round8/. 이식 뒤 확인: 같은 파일 자체와 공개 노드 tests/acceptance/test_discord_sections.py::test_at_dk_09_archive_roundtrip, tests/acceptance/test_discord_sections.py::test_at_dk_30_full_archive, tests/acceptance/test_discord.py::test_at_hd_14_room_lifecycle, gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle | C에는 방 쓰기와 디스코드 보관·웹후크를 한 시험으로 잇는 노드가 없다. 시험이 쓰는 import(gate.tests.test_history_transport.context, tests/acceptance/test_discord.py·test_discord_sections.py의 fixture)는 C에 있음. 이식 때 G5-029의 단언 수정이 필요하다. 시험은 이식 단계에서 실제로 실행해 확인해야 함(이번 읽기 전용 분류에서는 실행하지 않음). 디스코드 소스는 패치가 건드리지 않았으므로 C의 디스코드 동작이 이 시험을 통과하는지는 이식 뒤에 확인 |
| G5-029 | tests/acceptance/test_room_discord_compatibility.py | 패치 4종 공통 덩어리 1 (ops-deployed 1, ops-local 1, public-main 1, public 1); 단언 일부 | 시험 단언 중 C-1·C-2·revision으로 달라지는 부분 | features==[]·==['room_membership'] 단언(C는 room_description_preserve가 더해짐), 쓰기 켠 뒤 members=[] room_save 성공과 archived 확인(C는 invalid_room), 라이브 room 프레임의 revision==seq(C에는 없음) | (나) | rw-public-design.md C-1·C-2, 공개 커밋 7b79d4e, 공개 시험 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle·gate/tests/test_rooms.py::test_welcome_names_the_role_preserving_save_by_feature_not_by_version가 같은 자리의 C 기대값(features 목록, invalid_room)을 이미 단언. revision 단언은 G5-018·019(라)와 같은 쟁점 | 이식할 때 0명 방은 room_save가 아니라 저널에 직접 보관 레코드를 추가하거나 에이전트 해고 경로(gate/agent_deletion.py:224-227)로 만들어 시험의 나머지 단계(보관 분류 이동, 재시작 뒤 읽기)를 이어간다. revision 단언은 seq 비교로 바꾸거나 G5-018 판단을 따른다 |
| G5-030 | tests/acceptance/test_room_discord_compatibility.py | 패치 4종 공통 덩어리 1 (ops-deployed 1, ops-local 1, public-main 1, public 1); 디스코드 보관 분류 단언 | 0명 방 보관 시 포럼은 유지하고 hejo 보관 분류로 이동 | 방이 보관되면 디스코드 포럼 채널은 삭제하지 않고 'hejo 보관' 분류로 옮기고 게시물·전송 매핑 파일은 그대로 | (가) | gate/discord.py:1795-1799(보관된 방 채널을 ARCHIVE_CATEGORY로 이동, 이름 'hejo 보관'), :591(보관 방은 현역 방 집합에서 제외). 시험 tests/acceptance/test_discord_sections.py::test_at_dk_09_archive_roundtrip, tests/acceptance/test_discord_sections.py::test_at_dk_30_full_archive | 이 한 동작은 C에 이미 있고 시험도 있다. 웹후크 이름 변경 후 새 글 이름 반영·기존 글 보존·첨부 보존은 C에 같은 시험 노드가 없어 G5-028의 이식 시험으로 확인 |

### S0.3 AC-RSL-00b 시험 처분

| 파일 | 구분(1=①, 2=②, 3=③, 4=64a20c7 묶음) | 서버 쪽 판의 시험 요약 | 처분 | 근거 | 비고 |
|---|---|---|---|---|---|
| gate/tests/conftest.py | 1 | O·A 동일(1줄): support의 fixture 5개(airport, registered, gate, runner, client)를 가져오는 줄. 시험 함수 0. | 폐기 | 공개 c0fda0d의 같은 파일은 같은 줄에 pytest_sessionfinish 하나를 더 가져오는 상위집합이다(A→C 삭제 1줄은 이 한 줄의 교체). 정의는 공개 gate/tests/support.py:12. 공개 커밋 2366051(Remove explicit pytest basetemp under the temp dir after each run). 서버 쪽에만 있는 내용 없음. | 서버 줄로 되돌리지 않는다. 시험 함수가 없어 대응 노드 ID 없음. |
| gate/tests/history_transport_app.py | 1 | O·A 동일: 앱 하네스(Swift) 연결 시험 20함수(test_swift_*·test_controller_*·test_attachment_* 등). 이름이 test_*.py가 아니라 서버·공개 수집 목록(--collect-only 기본)에 노드 0. 삭제된 줄은 test_controller_restores_evicted_body_without_resetting_cursor의 복원 요청 수 단언(view 2·view-long 2·view-cycle 6, none 외 fixture)과 단계 순서 단언(휠 → 복원 완료 → 둘째 휠 → 위치 안정). | 폐기 | 공개가 계약을 바꿨다: tests/acceptance/HEJO-AUTOLOAD.md 「기존 회귀 시험의 기대값 변경」 절과 AT-ALD-21(REQ-ALD-05: 휠 입력이 있어야 복원 → 보이면 복원). 공개 앱 app/Tests/HistoryTransportHarness.swift:421의 RESTORE_VISIBLE 기록과 gate/tests/history_transport_app.py의 Counter 대조·마일스톤 순서로 교체. 공개 커밋 db8a224(Automatically load conversation history as it enters view). 서버 판의 숫자는 구 계약(휠 필요)이라 공개 앱 위에서 틀린다. | 공개는 같은 파일에 test_alert_seen(15 매개변수 조합) 추가(커밋 43b7e9d·8de1848). 이 파일은 기본 수집에 없다(공개 기록에서 pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py로 직접 지정해 실행). S1 시험 짝에 넣을지는 S1이 정한다. |
| gate/tests/test_owner_query.py | 1,2 | O: 3함수(3노드). O→A: test_receive_exposes_same_message_id_in_real_gateway_context의 HERMES_SESSION_SCOPE_ID 단언을 빈 문자열에서 project_scope()와 source.scope_id로, 'hejo:' 접두 단언 1줄 추가(+2줄). A→C 삭제: test_owner_message_reads_original_and_rejects_foreign_deleted_and_employee의 기대 dict에서 files=[] 한 줄. | 이식(a609eb3 바이트, 이유: 일부) | (1) scope_id 두 줄(O→A)은 공개 c0fda0d gate/tests/test_owner_query.py:76-77이 이미 같다(A와의 차이는 files=[] 한 줄뿐). 공개 노드 3개 동일: gate/tests/test_owner_query.py::test_owner_message_reads_original_and_rejects_foreign_deleted_and_employee, ::test_room_owner_query_requires_actual_recipients_and_forwarder_identity, ::test_receive_exposes_same_message_id_in_real_gateway_context. (2) files=[]는 owner_message가 첨부 목록 files를 돌려주는 서버 전용 동작과 짝이다: 공개 gate/adapter.py:674-675는 files 키가 없다. 설계 docs/changes/HEJO-REF-PHOTO-20261126/spec.md AC-02(files == [])와 verdict.md(공개 문과 운영 문 patch-id 같음). 공개 줄 커밋 a05c456, 운영 줄 8f6315c(patch-id 14cf07b2… 동일). | 이식은 test_owner_query_attachments.py·adapter owner_message 이식과 한 묶음이다. 첨부 이식 없이 이 한 줄만 넣으면 공개 시험이 깨진다. 첨부 이식을 하지 않기로 하면 이 파일은 공개 판 그대로(처분 변경). |
| gate/tests/test_owner_query_attachments.py | 1 | O=A 동일 blob(bd3ef88): 2함수(2노드). test_owner_query_projects_registered_attachments(등록된 첨부 2개가 files [{path,mime,name}]로 투영, 복사본 변경 무영향, 타 직원·타 스레드·삭제·직원 글은 None), test_room_attachment_query_forwards_only_for_recipients(방 글: 받는 직원만 files를 받고 forwarder 직원도 같은 결과). 공개 c0fda0d 수집 목록에 이 파일 노드 0. | 이식(73f31ef=a609eb3 동일 바이트, 이유: 서버 전용 동작의 유일한 시험이고 두 판이 같다) | 공개 gate/adapter.py:652-675 owner_message는 files를 돌려주지 않는다(서버 a609eb3 gate/adapter.py:595-621은 돌려줌). 공개에 대체 시험 없음. 결정 문서가 서버 전용을 요구: docs/changes/HEJO-REF-PHOTO-20261126/spec.md 설계표(공개 main + 운영 줄 둘 다) 및 verdict.md(AC-01~03 통과, 공개 문 a05c456과 운영 문 8f6315c의 patch-id 동일). 공개 줄 커밋 a05c456은 공개 main(c0fda0d)의 조상이 아니라 로컬 가지 hejo-ref-photo-public-20261126에만 있다. 의존 gate/tests/extension_support.py는 공개에도 같은 blob(b1eb571). | 공개 반영 때 같은 시험 파일을 a05c456에서 가져와도 blob이 같다(bd3ef88). 방 시험은 공개의 room_save 협상(features=[rooms])과 충돌하지 않는지 S1에서 실행 확인 필요(S0은 실행하지 않음). |
| gate/tests/test_reference_photo_integration.py | 1 | O=A 동일 blob(655458f): 1함수(1노드) test_owner_room_attachment_is_saved_as_cctv_reference. 고객 응대 방에서 사진을 붙인 사장 글 → 실제 gateway 컨텍스트 → 키트의 cctv reference 도구가 문 owner_message 첨부로 참고 사진을 저장하고 바이트가 원본과 같음. HEJO_TEAM_KIT_LIB가 없으면 skip. | 이식(73f31ef=a609eb3 동일 바이트, 이유: 서버 전용 동작의 통합 시험, 두 판 같음) | 공개 c0fda0d에 대응 파일·노드 없음. docs/changes/HEJO-REF-PHOTO-20261126/verdict.md(운영 문 AT-RP-14: HEJO_TEAM_KIT_LIB 지정 실행 1개 통과)와 spec.md 설계표. 커밋 f7fdc1a(운영 문과 CCTV 참고 사진 저장의 통합 시험 추가). test_owner_query_attachments.py의 PNG를 가져다 쓰므로 그 파일과 함께 이식. | 키트 쪽(hermes_packs.cctv·hermes_reply.plugin)이 있어야 돌고 없으면 skip이다. 키트 v6 트리·5fc52892+CLI 트리에서 skip 여부와 통과 여부를 S1이 따로 기록할 것. |
| tests/acceptance/conftest.py | 1 | O·A 동일(1줄): gate/tests/support의 fixture 5개를 가져오는 줄. 시험 함수 0. | 폐기 | gate/tests/conftest.py와 같은 이유: 공개 c0fda0d의 같은 파일은 같은 줄에 pytest_sessionfinish를 더 가져오는 상위집합(공개 gate/tests/support.py:12, 커밋 2366051). | 서버 전용 내용 없음. |
| tests/acceptance/test_conn_manage.py | 1 | A: 14함수(28노드; 공개 23노드). 삭제는 세 덩어리: (a) test_cm24_25_actual_cli_arguments의 google-personal account_disconnect가 options disconnect_mode=forget_account일 때 인자 끝에 --disconnect-mode forget_account를 붙이고 stdin이 빈 문자열이라는 단언, (b) 같은 함수의 고정 이름 4개(google·google-company·x·instagram) account_disconnect 인자 단언, (c) test_cm25_google_disconnect_requires_explicit_forget_before_cli(매개변수 5: None·{}·preserve·''·True)로 forget이 아니면 UPDATE_REQUIRED이고 CLI를 아예 실행하지 않음. | 이식(a609eb3 바이트의 (a)(c) 두 덩어리만; (b)는 공개 대체) | 서버 전용 Google 개인 계정 삭제 계약이다. 서버 a609eb3 gate/connection_runtime.py:160-170의 disconnect_mode 검사와 짝(공개 gate/connection_runtime.py:170-172에는 없음). 승인 근거 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/design.md(disconnect_mode: forget_account), tests/acceptance/HEJO-GOOGLE-DISCONNECT.md 47줄(기존 test_cm24_25 기대만 바꿈). (b)는 공개 HEJO-ARCH-FIT REQ-HAF-04(docs/changes/HEJO-ARCH-FIT-20261128/spec.md AC-04, impl-report HAF-04)로 대체: gate/tests/test_connection_names.py::test_haf04_ac04_existing_names_keep_their_argument_arrays[google] 등 7개 이름. 공개 노드: tests/acceptance/test_conn_manage.py::test_cm24_25_actual_cli_arguments. | 충돌 주의: 공개 test_haf04_ac04_existing_names_keep_their_argument_arrays[google-personal](account_disconnect를 옵션 없이 호출해 평범한 인자 기대)와 test_haf04_ac04_gate_has_no_fixed_connection_name_set(connection_runtime.py에 'google-personal' 문자열 금지)가 서버 동작(옵션 없으면 UPDATE_REQUIRED, 고정 이름 집합)과 부딪힌다. S1 설계가 풀 쟁점이며 이 처분은 시험 바이트만 정한다. |
| tests/acceptance/test_discord_buttons.py | 1 | A: 14함수(15노드, 공개 15노드 같음). 삭제는 test_at_hb_27b_unknown_delivery의 안내 문구 1줄: '직원에게 갔는지 확인하지 못했어요'. | 폐기 | 공개가 사용자 표시 용어를 바꿨다: docs/changes/HEJO-AGENT-MANAGEMENT-20261129/spec.md 11줄 REQ-AM-05(사용자 용어는 에이전트). 공개 gate/discord.py:498이 '에이전트에게 갔는지'이고 공개 시험이 같은 문구를 단언한다. 공개 노드 tests/acceptance/test_discord_buttons.py::test_at_hb_27b_unknown_delivery. 커밋 8e583a5. | 서버 문구는 되살리지 않는다(되살리면 공개 gate/discord.py와 맞지 않음). |
| tests/acceptance/test_discord_sections.py | 1 | A: 27함수(33노드; 공개 34노드). 삭제는 test_at_dk_22_discord_schema_structure의 기준 커밋 후보 튜플(BASE, adf54d76…) 1줄. 공개는 앞에 1ca2cbbf…를 더한 튜플. | 폐기 | 공개 c0fda0d 같은 시험이 후보 목록의 상위집합이다(1ca2cbbf…는 c0fda0d의 조상, 커밋 39dbaea Align Discord section checks with the Telegram-free public line). 노드 이름 집합: 서버 33개가 공개 34개에 모두 있고 공개만 test_at_haf_03_layout_copy_is_restored_from_the_app_report 추가(HEJO-ARCH-FIT, 커밋 2a732f0). 공개 노드 tests/acceptance/test_discord_sections.py::test_at_dk_22_discord_schema_structure. |  |
| tests/acceptance/test_google_bundle.py | 1,2,4 | O 3331dd5 / A ad4ea7f / D d27758c(ea3a703 반영), 모두 14함수·39노드(공개 0노드). 묶음 배포 전이·실패 복구·부재 동반파일·동시 선택 변경 중단 시험. O→A: team.yaml 가짜 명부 키 roles→access 1줄(bundle fixture). O→D: 대역 함수 3곳(fail 2·concurrent 1)이 atomic_write(path, data) 대신 (path, data, **kwargs)를 받고 원본에 넘김(6줄 변경). | 이식(64a20c7+ea3a703 바이트 d27758c, 이유: S2 수락 기준이 이 바이트로 측정됨. a609eb3의 access 1줄은 합성 여부 판정 필요) | docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/verdict.md V-1: ea3a703은 운영 v6 atomic_write(path, data, *, mode=None)와 대역 모양 불일치(TypeError) 10건을 고친 수락 시험 수정이며 서버 줄에 v6 배포기를 옮길 때 같은 수정이 필요하다고 명시(52줄), AC-V1-08: 두 환경에서 참조 실행 실패 12건과 같아야 함(41줄). 공개 대응 노드 없음(공개 c0fda0d 수집 목록의 이 파일 노드 0). a609eb3의 roles→access 변경 근거: docs/changes/HEJO-GUIDE-BUTTONS-20261129/verdict.md V-5(92줄: 구 roles 명부로 6노드 실패, access 명부에서는 통과), 키트 쪽 docs/changes/HEJO-EQUIP-20261126/spec-stage2.md AC-12. | 판단 필요(계획 담당): 어느 커밋에도 access와 **kwargs를 둘 다 가진 판이 없다. a609eb3은 kwargs가 없고 64a20c7은 roles다. S0 기준선 서버 GD 실행 로그에 '이 명부의 legacy roles key present; access disabled'로 실패한 노드가 있다(test_applied_bundle_actual_registration_uses_installed_manifest_and_code[False]·[True]). access를 얹으면 S2의 참조 실패 12건 집합이 줄 수 있어 기대 집합 변경이 따른다. S1은 두 키트 환경에서 측정해 정한다. 참조 12건 중 이 파일 7노드. 개인값 없음. |
| tests/acceptance/test_google_bundle_absence.py | 1,4 | O=A 76600cb, D c398b2b(ea3a703 반영): 1함수·2노드(공개 0). 처음 없던 동반파일이 실패 때 부재로 복원되는지. O→D: 대역 failed가 (path, data, **kwargs) 수용(4줄 변경). | 이식(64a20c7+ea3a703 바이트 c398b2b, 이유: 운영 v6 배포기의 mode 키워드 인자 때문) | docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/verdict.md V-1 52줄(대역 4곳 = bundle 3 + absence 1, 서버 줄에 v6 배포기를 옮길 때 같은 수정 필요), 커밋 ea3a703. A는 O와 같은 바이트라 kwargs 수정이 없다. 공개 대응 노드 없음. | test_google_bundle.py의 fixture를 가져다 쓴다(함께 이식). |
| tests/acceptance/test_google_deployment.py | 1,4 | O=A=D 동일 blob(9888535): 19함수·74노드(공개 0). 지원 선언·운영 갱신기 경로·배포 정책 경계. | 이식(73f31ef=a609eb3=64a20c7 동일 바이트, 이유: 세 판이 같음) | git rev-parse로 세 판의 blob 일치 확인. 공개 c0fda0d에 파일·노드 없음. 설계 docs/changes/397bab66-cec6-48ee-8481-1c624fe3a19e/design.md 3절 S1(GD 시험을 넣는다). 서버 기준 GD 단독 실행에서 이 파일 노드는 전부 passed. | install/check_google_compat.py·google-connection-support.json·hejo-install 판(AC-RSL-00c)에 의존한다. 같은 판의 설치 4파일과 함께 가야 한다. |
| tests/acceptance/test_google_disconnect.py | 1 | O=A 동일 blob(83ee784): 9함수·11노드(공개 0). GD 대상 8파일 밖. 문 connection_manager의 Google 개인 계정 삭제 경계: forget_account 명시 필요(T18), 공개 투영, poll·cancel이 시작한 장치·프로필에 묶임(T06), 새 연결·삭제가 이전 권한을 무효화, 실제 team 전달이 고정 삭제 플래그 전달. D(64a20c7)에는 이 파일이 없다. | 이식(73f31ef=a609eb3 동일 바이트 83ee784, 이유: D에 없고 두 판이 같음) | 공개 c0fda0d 수집 목록에 노드 0. 공개 gate/connection_manager.py:243-265는 일반 oauth_poll·oauth_cancel(account_cancel 호출)이고 google-personal·forget_account 처리가 없다(서버 a609eb3 gate/connection_manager.py:246-285·341-351이 가짐). 설계 docs/changes/397bab66-cec6-48ee-8481-1c624fe3a19e/design.md 1절 '서버에만 있는 것: connection_manager의 oauth_poll·account_cancel(Google 개인)'. 승인 근거 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/design.md. 참조 실행(gd-tests-ref73f31ef5)에서 11노드 passed(handoff-s0 4번 절). | GD 8파일 밖이라 E_GD 기대에 들어가지 않는다. 문 코드 이식(connection_manager·connection_runtime)과 같이 가야 하며 test_conn_manage.py의 충돌 주의(HAF-04)와 같은 쟁점이다. |
| tests/acceptance/test_google_legacy.py | 1,2,4 | O=D 1cc07f8: 16함수·64노드(공개 0). A 1e45a39: O에 8줄 추가(+8). 옛 hejo·옛 team-kit을 git archive로 풀어 명시 첫 검증기 업그레이드. O→A: test_each_write_failure_restores_only_links_and_receipt에서 ps -axo pid=,command= 호출만 결정적 가짜 출력(worker 없음)으로 대체하는 observe_idle_workers 대역 추가. | 이식(a609eb3 바이트 1e45a39, 이유: O 판에 ps 관측 대역 8줄만 더한 최신 의도 판) | docs/changes/HEJO-GUIDE-BUTTONS-20261129/verdict.md V-5(92·102줄): 롤백 시험 두 노드에서 호스트 프로세스 관측 오류가 결함 주입보다 먼저 났고, 지정된 프로세스 목록 조회만 대체하며 실제 관측 실패·실행 중 차단 검사는 유지한다. impl-report 493줄(운영 문 Google 회귀 280건). 이 8줄은 참조 실패 12건(legacy 1노드 test_explicit_released_cli_then_actual_full_bundle)과 다른 노드(롤백 16노드, 참조에서 passed)만 바꾼다. 공개 대응 노드 없음. | 64a20c7은 O와 같은 바이트(대체 판). 이 시험은 설치 4파일의 legacy 선언에 적힌 옛 hejo 커밋(a3df84e…)을 저장소에서 git archive하는데, 그 커밋은 73f31ef·a609eb3·64a20c7·c0fda0d 어느 것의 조상도 아니고 가지 hejo-telegram-comments-groups에만 있다. S1 worktree가 같은 객체 저장소여야 하고 그 가지를 지우면 안 된다. 참조 실패 1노드는 이 파일. |
| tests/acceptance/test_google_legacy_disconnect.py | 1,4 | O=A=D 동일 blob(52bbaef): 5함수·64노드(공개 0). 만료된 생산자·옛 경로에서 실제 배포기가 입력을 건드리지 않는 경계. | 이식(73f31ef=a609eb3=64a20c7 동일 바이트, 이유: 세 판이 같음) | blob 일치 확인. 공개 노드 0. 설계 design.md 3절 S1. 서버 기준 GD 단독 실행에서 이 파일 4노드가 failed(test_expired_producer_actual_release_upgrade_bundle_leaves_inputs_unchanged[alpha-False·alpha-True·default-False·default-True], 오류 TEAM_KIT_DEPLOY_DENIED)이며 참조 실패 12건에 포함. | 참조 실패 12건 중 4노드(키트 환경 의존). 시험 바이트는 고치지 않는다(V-1 verdict 41줄). |
| tests/acceptance/test_google_legacy_disconnect_edges.py | 1,4 | O=A=D 동일 blob(57b8312): 5함수·12노드(공개 0). legacy_disconnect의 경계 보충. | 이식(73f31ef=a609eb3=64a20c7 동일 바이트, 이유: 세 판이 같음) | blob 일치 확인. 공개 노드 0. 설계 design.md 3절 S1. 서버 기준 GD 단독 실행에서 전부 passed. | test_google_legacy·test_google_legacy_disconnect를 가져다 쓴다(함께 이식). |
| tests/acceptance/test_google_legacy_disconnect_mutations.py | 1,4 | O=A=D 동일 blob(7add036): 1함수·9노드(공개 0). 배포기 변조 시도에 대한 변이 시험. | 이식(73f31ef=a609eb3=64a20c7 동일 바이트, 이유: 세 판이 같음) | blob 일치 확인. 공개 노드 0. 설계 design.md 3절 S1. 서버 기준 GD 단독 실행에서 전부 passed. | install/check_google_compat.py를 직접 읽는다. test_google_legacy_disconnect를 가져다 쓴다. |
| tests/acceptance/test_google_release.py | 1,4 | O=A=D 동일 blob(293fe7f): 3함수·5노드(공개 0). hejo-release 출력의 Google 선언·설정 동봉 검증(package·release·install 공용 fixture도 제공). | 이식(73f31ef=a609eb3=64a20c7 동일 바이트, 이유: 세 판이 같음, 다른 GD·방 묶음 시험이 이 파일의 fixture를 가져다 씀) | blob 일치 확인. 공개 노드 0. 설계 design.md 3절 S1. 서버 기준 GD 단독 실행에서 전부 passed. 공개에도 config/google-oauth.json이 있어 이 시험이 읽는 설정 파일은 공개와 같다. | room_bundle_harness.py가 이 파일의 release·install을 import한다. |
| tests/acceptance/test_ship.py | 1 | A: 10함수(17노드, 공개 17노드 같음). 삭제는 test_at84_fixed_sdk_pin_and_install_same_tag의 앱 버전 고정 단언 1줄: CFBundleShortVersionString=='0.2.7'·CFBundleVersion=='9'. | 폐기 | 이 단언은 같은 트리의 app/Resources/Info.plist 값이다. 공개 c0fda0d는 0.2.13/15이고 공개 시험이 그 값을 단언한다. 공개 커밋 4366112(HEJO-SHELF-VIEW TASK-04 앱 0.2.13 빌드 15). 공개 노드 tests/acceptance/test_ship.py::test_at84_fixed_sdk_pin_and_install_same_tag. | S1은 공개 앱 트리를 쓰므로 서버 앱의 0.2.7을 되살리지 않는다. |
| tests/acceptance/test_slack_move_gate.py | 1 | A: 16함수(18노드, 공개 18노드 같음). 삭제는 test_at_sm_02_edit_state_buttons_images_delete의 wire 스키마 전체 파일 SHA-256 고정(f3473f4f…) 단언과 변천 주석 12줄. | 폐기 | 공개가 전체 지문을 전송 정의 15개의 부분 지문(c174093d…)으로 바꿨다: docs/changes/HEJO-AGENT-MANAGEMENT-20261129/impl-report.md 615줄('AT-SM-02는 최신 tip의 전송 정의 부분 지문 …과 기존 동작을 함께 검증'). 공개 커밋 8e583a5. 공개 노드 tests/acceptance/test_slack_move_gate.py::test_at_sm_02_edit_state_buttons_images_delete. | 서버 전체 지문은 pr12 패치(wire 정의 추가)나 공개 스키마 위에서 항상 틀린다. |
| tests/acceptance/test_telegram_remove.py | 1 | A: 9함수(10노드, 공개 10노드 같음). 삭제는 test_at_htr_02_tracked_sources의 제외 목록에서 docs/ARCHITECTURE.md와 docs/spec/current/ 두 항목, test_at_htr_04의 변천 주석 1줄. | 폐기 | 공개는 제외를 줄여 추적 파일 전체(docs/changes/ 밖)에서 telegram 문자열을 검사한다: 공개 커밋 1ca2cbb(Complete Discord-only public release cleanup), 774c361. 공개 노드 tests/acceptance/test_telegram_remove.py::test_at_htr_02_tracked_sources, ::test_at_htr_04_schema_only_removes_legacy_definitions. | S1이 옮기는 문서(docs/spec/current/google-connections.md 등)와 코드에 telegram 문자열이 없어야 공개 판이 통과한다. 64a20c7의 google-connections.md는 telegram 0건 확인. |
| gate/tests/test_guide_buttons.py | 2 | A f24b633: 2함수·3노드(O에는 없음, +80줄). test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None·asked], test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery. | 공개 대체 시험 있음(노드 ID 3개) | 공개 c0fda0d의 같은 파일은 a609eb3과 같은 blob(f24b633). 공개 수집 목록 노드: gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[None], gate/tests/test_guide_buttons.py::test_explicit_version_suppresses_defaults_and_preserves_legacy_click[asked], gate/tests/test_guide_buttons.py::test_replay_version_upgrade_keeps_prior_frames_and_survives_recovery. 근거 docs/changes/HEJO-GUIDE-BUTTONS-20261129/verdict.md(공개 851d87f 이식분이 운영 문 후보 a609eb3과 같은 시험). | D(64a20c7)에는 없다. |
| gate/tests/test_guide_split_policy.py | 2 | A ecf42d2: 1함수·1노드(O에는 없음, +30줄). test_version_inherited_by_supported_split_and_local_patch. | 공개 대체 시험 있음(노드 ID 1개) | 공개 c0fda0d의 같은 파일은 a609eb3과 같은 blob(ecf42d2). 공개 수집 목록 노드: gate/tests/test_guide_split_policy.py::test_version_inherited_by_supported_split_and_local_patch. 근거 docs/changes/HEJO-GUIDE-BUTTONS-20261129/verdict.md. | D(64a20c7)에는 없다. |
| tests/acceptance/test_room_discord_compatibility.py | 3 | pr12 패치 4종(ops-deployed·ops-local·public-main·public) 모두 이 파일을 새로 만든다(/dev/null→새 파일, 136줄). 네 패치에서 이 파일의 내용은 바이트 동일(추출본 SHA-256 앞 12자리 b8f0b1087a05). 1함수·1노드: test_pr12_reader_first_then_room_writes_and_disabled_recovery. 디스코드 브리지 대역 위에서 (1) 읽기 협상만 한 연결의 1인 방 쓰기 거부(invalid_room) (2) 쓰기 켠 뒤 1인 방 생성과 구앱 update_required (3) 기존 글 이름 보존·표시 이름 변경 후 새 글만 새 이름 (4) 1→0명 때 같은 포럼이 보관 분류로 이동하고 삭제·재작성 0건, 전송 맵 불변 (5) 게이트 재시작으로 쓰기 끄고 이력·첨부 바이트 읽기 유지, room_writes_disabled. A·O·D·C 어디에도 이 파일 없음. | (라) 보존(이유: 공개 시험이 이 시험의 일부 경계를 이미 덮지만 같은 조합의 단일 시험이 없고, 바이트를 그대로 옮기면 공개 협상 값 때문에 틀린다; 보존할 원본: pr12-ops-local.patch(SHA-256 420abec1…)와 pr12-public-main.patch(07f9f1ad…), 같은 내용의 pr12-ops-deployed.patch(f1aeb2ad…)·pr12-public.patch(5502110a…)) | 일부 대체: 공개 노드 gate/tests/test_rooms.py::test_negotiated_room_membership_lifecycle(읽기 협상·1인 방 쓰기 거부·구앱 update_required·1→0 보관 읽기전용·쓰기 끈 재시작 뒤 이력과 첨부 바이트·room_writes_disabled), gate/tests/test_rooms.py::test_staged_room_reader_replays_empty_archive_and_refuses_reopen, tests/acceptance/test_discord.py::test_at_hd_14_room_lifecycle(방 생명주기와 hejo 보관 이동), tests/acceptance/test_discord_sections.py::test_at_dk_09_archive_roundtrip, tests/acceptance/test_discord_sections.py::test_at_dk_12_name_order. 바이트 불일치: 공개 gate/server.py:1169-1174는 rooms 협상 연결의 welcome.features에 room_description_preserve를 항상 더해, 이 시험의 read_welcome['features']==[]와 live_welcome['features']==['room_membership'] 단언이 공개 위에서 틀린다(공개 test_rooms.py는 ['room_description_preserve']·['room_membership','room_description_preserve']로 단언). 결정 문서 docs/changes/HEJO-AGENT-MANAGEMENT-20261129/impl-report.md 「PR-6·12 디스코드 계열」(패치는 방 호환 하한을 여는 독립 후보, 어느 기준에도 정식 커밋 안 함). | 공개에 없는 부분: 쓰기 협상과 디스코드 브리지(포럼 보관 이동, 웹후크 이름 보존, 전송 맵 불변)를 한 시험에서 함께 보는 조합. S1이 이 조합을 새 시험으로 옮길지 정한다. 그때까지 네 패치 원본을 지우지 않는다. 개인값 없음. |
| tests/acceptance/room_bundle_harness.py | 4 | D 78c6d49(271줄, 시험 함수 0, 서버 쪽 O·A에는 없음). 방 요청 묶음 전이(V-1) 시험의 격리 공항 도우미: 환경 변수 HEJO_V1_PREDECESSOR_TAR·HEJO_V1_CANDIDATE_TAR가 가리키는 보관 파일(없으면 skip)을 임시 HERMES_HOME에 풀어 가짜 명부로 공항을 짓고, 후보를 봉인·검증단계·실패 주입·보존 비교를 수행. | 이식(64a20c7 바이트, 이유: 유일한 판, 방 묶음 전이 시험 3개의 공용 도우미) | docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/verdict.md V-1(9·60줄: 방 묶음 시험 22→27 통과)과 docs/changes/397bab66-cec6-48ee-8481-1c624fe3a19e/design.md 3절 S1('V-1 검증기·방 묶음 시험·GD **kwargs 수정을 넣는다'). 공개 c0fda0d에 없음. | test_google_release.py의 release·install을 import한다. 개인 경로·값은 코드에 없고 환경 변수로만 받는다(머리 주석). S2에서 두 보관 파일 입력을 준비해야 시험이 skip되지 않는다. |
| tests/acceptance/test_room_bundle_transition.py | 4 | D 848f729(237줄): 11함수(매개변수 포함 노드 수는 D에서 미측정, verdict.md V-1 기록상 세 파일 합계 27 통과). V-1 공식 묶음 전이 검증기: 고정 전이 5→6·6→5의 정확한 identity, CLI 전이 확인 읽기 전용, 후보 변조 거부와 배포기 미실행, 후보의 자기 선언 봉인 불가, 홈 이탈·미승인 방향 거부, 계정 버전 가드 유지, 검사기가 설치된 정책이 아니면 거부, 5구성원 identity=방 CLI 부재, 릴리스 게이트·스키마가 소스 투영과 같음. | 이식(64a20c7 바이트, 이유: 유일한 판) | docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/verdict.md V-1(AC-V1-01~06, 9·60줄). 설계 docs/changes/397bab66-cec6-48ee-8481-1c624fe3a19e/design.md 3절 S1. 공개 c0fda0d에 없음. 대상 코드 install/check_google_compat.py의 64a20c7 판(AC-RSL-00c 제안 판). | room_bundle_harness.py가 필요하다(환경 보관 파일 없으면 skip). ea3a703과 무관(방 묶음 시험은 atomic_write 대역을 쓰지 않음). |
| tests/acceptance/test_room_bundle_preservation.py | 4 | D e3c588b(95줄): 3함수. AT-V1-07: 보호 항목 종류 전부 존재, 승격·역전환·실패 복구 트랜잭션이 사장의 방 자료(명부 등)를 건드리지 않음, 배포기가 명부를 다시 쓰면 비교가 잡아냄. | 이식(64a20c7 바이트, 이유: 유일한 판) | docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/verdict.md V-1(AT-V1-07, 9·60줄). 설계 design.md 3절 S1. 공개 c0fda0d에 없음. | room_bundle_harness.py가 필요하다. 사장 칸(명부·지시서)은 임시 가짜 홈에서만 다룬다. |
| tests/acceptance/test_room_bundle_general_update.py | 4 | D a99d0b4(143줄): 5함수. V-1 AC-V1-01 일반 갱신 분기: CLI 없음→없음 갱신은 기존 GD 일반 검증으로 판정, 있음→있음 갱신 뒤 고정 역전환은 거부, CLI 자기 추가·고정 후보가 아닌 상태에서의 CLI 제거 거부, 고정 구 선언은 일반 갱신 원본이 아님. | 이식(64a20c7 바이트, 이유: 유일한 판, 일반 갱신 분기 커밋 e881b70·71f0a7b와 짝) | docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/verdict.md V-1 D-1 해소(32·51줄, 일반 갱신 갈래)와 27 통과(60줄). 설계 design.md 3절 S1. 공개 c0fda0d에 없음. | room_bundle_harness.py가 필요하다. |

처분 개수: {'폐기': 8, '이식': 17, '공개 대체 시험 있음': 2, '': 1}. 합 28파일. GD 대상 8파일(release·bundle·bundle_absence·deployment·legacy·legacy_disconnect·legacy_disconnect_edges·legacy_disconnect_mutations)과 8파일 밖의 `test_google_disconnect.py`(9함수·11노드, 73f31ef=a609eb3 바이트, 64a20c7에는 없음)를 구별해 처분했다.

### S0.4 AC-RSL-00c 설치 4파일 판 선택

판: O = 73f31ef(서버 설치본), A = a609eb3(미설치 후보, O 위 2커밋), D = 64a20c7(개발 줄기, V-1), C = c0fda0d(공개). 대상 4파일은 `install/` 아래.

##### 1. 독립 기대값 대조 결과

`git diff --numstat`을 직접 실행한 실측이다. 기대값과 모두 일치했다(차이 없음, 중단 사유 없음).

| 비교 | 기대 | 실측 | 판정 |
|---|---|---|---|
| O → D (`-- install`) | `check_google_compat.py 229 7` 한 줄만 | `229 7 install/check_google_compat.py` 한 줄만 | 일치 |
| O → A (`-- install`) | 출력 없음 | 출력 없음 | 일치 |
| D → C (`-- install`) | check_google_compat.py `0 990`, google-connection-support.json `0 35`, hejo-install `5 179`, hejo-release `2 10` | 같은 네 줄 | 일치 |

참고 실측(기대값 밖): A → D 도 `229 7 check_google_compat.py` 한 줄만(O와 A가 설치 4파일에서 바이트 동일하므로). O → C, A → C 는 check_google_compat.py `0 768`, google-connection-support.json `0 35`, hejo-install `5 179`, hejo-release `2 10`(검사기가 768줄 판이라 D → C의 990과 다름).

##### 2. 파일 × 판 SHA-256 와 줄 수

| 파일 | O (73f31ef) | A (a609eb3) | D (64a20c7) | C (c0fda0d 공개) |
|---|---|---|---|---|
| install/check_google_compat.py | 9813d5922227666b11556defb58086ef2ba263d25f6e8e8012e16a651dce076e (768줄) | 9813d5922227666b11556defb58086ef2ba263d25f6e8e8012e16a651dce076e (768줄) | e327a82632cd86504a5b06c366a53399ac57c95604b974f2e651bae6b842b651 (990줄) | 없음 |
| install/google-connection-support.json | 7191caedc406e20a354d8fa95b62679d6ec9f7e1d5df0ed5e1d69aa6442d229d (35줄) | 7191caedc406e20a354d8fa95b62679d6ec9f7e1d5df0ed5e1d69aa6442d229d (35줄) | 7191caedc406e20a354d8fa95b62679d6ec9f7e1d5df0ed5e1d69aa6442d229d (35줄) | 없음 |
| install/hejo-install | c2c5bc37888a80a6df44c3ed0e9f23b91c341adadf5c82c9f6ec66028cc8c606 (1014줄) | c2c5bc37888a80a6df44c3ed0e9f23b91c341adadf5c82c9f6ec66028cc8c606 (1014줄) | c2c5bc37888a80a6df44c3ed0e9f23b91c341adadf5c82c9f6ec66028cc8c606 (1014줄) | 2c7ce6e3e55b92c1916c9bc6ece3b18662709405989d6254c7bb88f85cb8bc4f (840줄) |
| install/hejo-release | 17dd29971380c5d20161cf8d1d6b93b8ea2586f12067e9b21d773a8947cfd8ee (24줄) | 17dd29971380c5d20161cf8d1d6b93b8ea2586f12067e9b21d773a8947cfd8ee (24줄) | 17dd29971380c5d20161cf8d1d6b93b8ea2586f12067e9b21d773a8947cfd8ee (24줄) | 8dea837d83c389f67ea656c5eed93b28ad4faeff66f1369c340a24d713badfa1 (16줄) |

요약: 네 파일 모두 O = A(바이트 동일). D는 check_google_compat.py만 O와 다르고 나머지 세 파일은 O·A와 같다. 공개 C는 검사기·지원 선언 파일이 없고, hejo-install·hejo-release는 Google 쪽이 빠진 판이다.

##### 3. 판 사이 차이 요약

| 비교 | 파일 | 늘고 줄어든 줄(+ −) | 의미 |
|---|---|---|---|
| O → A | 네 파일 전부 | 0 0 | 설치 4파일은 같다. A의 두 커밋은 가이드북 표시·보류 기능 이식과 Google 배포 회귀 시험 입력 갱신이라 설치 4파일을 건드리지 않는다. |
| O → D | check_google_compat.py | +229 −7 | V-1 검증기. 키트 시설 묶음을 5파일에서 6파일(여섯째 `bin/hermes-room-request`)로 넓히고, 5↔6 승인 전이(고정된 이전·후보 키트 해시 쌍, `TRANSITIONS`), `verify_bundle_transition`, CLI 유무가 그대로인 일반 갱신 판정(`_general_update`), 검증 후 배포 진입점(`deploy_verified_bundle`, `--bundle-transition`·`--deploy-bundle` 옵션), `subprocess` 오류도 GOOGLE_COMPAT_DENIED로 처리. 정책을 한 파일에 고정하는 원칙은 유지(후보 선언이나 후보 배포기가 스스로 승인하지 못함). |
| O → D | google-connection-support.json, hejo-install, hejo-release | 0 0 | 같다. |
| D → C | check_google_compat.py | +0 −990 | 공개에는 파일이 없다(검사기 전체 삭제). |
| D → C | google-connection-support.json | +0 −35 | 공개에는 파일이 없다(지원 선언 삭제). |
| D → C | hejo-install | +5 −179 | 공개에는 Google 호환 부트스트랩(지원 선언 인증·검사기 exec), restore 사전검사, 코드 링크 갱신(`update_code_links`), `--upgrade-legacy` 최초 전환, run/run_locked 분리·잠금이 없다. 공개가 더한 5줄은 이 삭제 자리에서 단순해진 줄(`restore` 시그니처·`run` 시그니처·uninstall에서 admin 제거를 restore보다 먼저 부르는 순서·restore 호출 인자·run 호출 인자)이다. |
| D → C | hejo-release | +2 −10 | 공개에는 비어 있지 않은 출력 폴더 거절, 소스·대상 `--validate-build` 호출, rsync의 `--exclude '/config/*secret*'`가 없고 대신 복사 뒤 `rm -f config/*secret*`를 쓴다(공개가 더한 2줄). |

hejo-install의 Google 쪽 179줄과 hejo-release 10줄은 공개 install과 대조한 결과 전부 서버 전용이다. 공개 `install/hejo-install`·`install/hejo-release`에는 `check_google_compat`·`google-connection-support`·`compatibility`·`upgrade_legacy` 문자열이 0건이다. 덩어리별(동작 단위) 분류는 `g3.tsv`의 G3-001~G3-012에 있다.

##### 4. 판 선택 제안

제안: D(64a20c7)를 이식 원본으로 쓴다. 이유는 다음과 같다.

1. 세 파일(google-connection-support.json, hejo-install, hejo-release)은 O·A·D가 바이트 동일이라 어느 판을 골라도 같다. 갈리는 것은 check_google_compat.py 하나뿐이다.
2. O·A의 검사기(768줄)는 키트 묶음을 5파일로만 안다. D는 그 위에 여섯째 파일(방 요청 CLI)과 승인된 5↔6 전이를 더해, 공개 tip에 방 작업실이 들어가 키트가 6파일이 되는 상황을 판정할 수 있는 유일한 판이다. 설계 문서의 결정(V-1 검증기를 넣는다)과도 같다.
3. D에는 O·A의 모든 기능이 그대로 있다(O → D는 추가 229줄·삭제 7줄뿐이며 삭제 7줄은 BUNDLE_PATHS 정의 3줄, 묶음 검증 줄 2줄, main의 분기·except 줄 2줄이 6파일 확장과 새 옵션으로 바뀐 것이다). 호환 판정 의미가 줄어든 곳은 보이지 않았다.

주의(판단은 계획 담당):
- 검사기·선언 파일은 D 판 바이트 그대로 가져가야 한다(SHA-256: 검사기 e327a826…, 선언 7191caed…, hejo-install c2c5bc37…, hejo-release 17dd2997…).
- 시험 파일은 판이 갈린다. test_google_bundle*.py는 D가 `atomic_write` 대역의 `**kwargs` 수정(ea3a703)과 `roles` 키를 가지고, A는 `access` 키를 가진다. test_google_legacy.py는 A에 워커 관측 대역(8줄)이 있고 D에는 없다. test_google_disconnect.py(11노드)는 O·A에 있고 D에는 없다. 시험 이식 원본 판은 파일별로 정해야 한다(자세한 근거는 g3.tsv의 해당 시험 파일 행 비고).
- 지원 선언 JSON에는 비공개 운영 저장소의 커밋 해시와 파일 해시가 들어 있다(이름·계정·경로·토큰은 없음). 공개 저장소에 둘 수 있는지 scan_private 확인이 필요하다.


### S0.5 AC-RSL-00d 시험 기준선

결과 유형 분류: passed / failed / error / skipped / xfailed / xpassed / 수집 오류 / 미실행(시간 제약) / 결과 없음. 노드별 결과표는 `<S0 산출물>/<이름>.results.tsv`(JSONL에서 계산), 비통과는 `<이름>.nonpass.tsv`.

| 실행 | 대상 | 수집(--collect-only) | 결과 있는 노드 | 유형별 | 시간 제약 제외 | 완전성 등식 | 수집 오류·결과 없음 | 종료 코드 | XML 대조 |
|---|---|---|---|---|---|---|---|---|---|
| ops-gd(서버 73f31ef, GD 8파일) | 8파일 | 269 | 269 | passed 257 · failed 12 | 0 | 269 + 0 = 269 성립 | 0·0 | 1 (`.exit` 있음) | 불일치 0, XML에만 있음 0 |
| ops-full(서버 73f31ef 전체) | `gate/tests tests/acceptance` | 1017 | 1000 | passed 984 · failed 16 | 17 | 1000 + 17 = 1017 성립 | 0·0 | 1 (`.exit` 있음) | 불일치 0, XML에만 있음 0 |
| public-full(공개 c0fda0d 전체) | `gate/tests tests/acceptance` | 1226 | 1201 | passed 1197 · failed 4 | 25 | 1201 + 25 = 1226 성립 | 0·0 | 1 (`.exit` 있음) | 불일치 0, XML에만 있음 0 |

단계 ① `--collect-only` 노드 집합 = 실행기가 기록한 collected ∪ deselected 집합(세 실행 모두 True). xpassed·error·skipped·xfailed는 세 실행 모두 0건이다(public-full에는 pytest 보고 "62 subtests passed"가 있고 실패 subtest는 없음). XML 대조에서 "XPASS가 XML에서 통과로 보이는 것"만 설명된 불일치인데 XPASS 자체가 없어 설명된 불일치도 0이다.

**E_GD**(서버 기준의 GD 8파일 단독 실행): 참조 로그에서 대상 8파일 노드만 추려 냈다 — 참조 로그는 280노드(9파일)이고 8파일 밖 `test_google_disconnect.py` 11노드(전부 passed)를 거르면 269노드(passed 257·failed 12), 시간 제약 노드를 양쪽에서 빼도 같다(GD 8파일 안에는 시간 제약 노드가 없다). 추출 결과는 `<S0 산출물>/e_gd.expected`(비통과 12쌍)·`e_gd.expected.all`(269쌍). 12쌍의 구성은 인계서 기록과 같다: `test_google_bundle` 7(`test_bundle_apply_then_whole_rollback_preserves_selection_and_grants`, `test_bundle_denies_before_writing[skill-edit]`, `test_every_file_or_overlay_failure_restores_whole_previous_unit` 2, `test_applied_bundle_actual_registration_uses_installed_manifest_and_code` 2, `test_process_death_after_kit_switch_is_detected_on_rerun`), `test_google_legacy` 1(`test_explicit_released_cli_then_actual_full_bundle`), `test_google_legacy_disconnect` 4(`…upgrade_bundle_leaves_inputs_unchanged` 4).

- **수락 ① 실측 (노드, 유형) 집합 = 기대 집합**: `diff <(e_gd.expected 비통과 12쌍) <(ops-gd.nonpass.tsv)` 차이 0. 269노드 전체 (노드, 유형) 비교도 차이 0.
- ② 완전성 등식 성립, ③ 수집 오류 0·결과 없음 0, ④ `.exit` 기록 있음(`ops-gd.exit` = 1, 실패 12건 때문).

**E_PUB**(공개 c0fda0d 전체): 기대 4노드(모두 failed)와 실측 비통과 집합이 노드·유형까지 같다(`<S0 산출물>/e_pub.expected`, 차이 0):
- `gate/tests/test_delivery_parity.py::test_native_labels_outcome_and_repeat_are_idempotent`
- `gate/tests/test_gateway_progress.py::test_real_gateway_progress`
- `tests/acceptance/test_gate_delivery.py::test_at_hf_22`
- `tests/acceptance/test_slack_move_gate.py::test_at_sm_10_11_12_actual_gateway_scheduler`
완전성 등식·수집 오류 0·결과 없음 0·`public-full.exit` = 1 기록 모두 성립. 기대 밖의 failed·error·xpassed 0건.

**H_OPS**(서버 기준 73f31ef 전체, 가설 기대값 = E_GD ∪ E_PUB 네 노드): 실측 비통과 16쌍과 H_OPS(12 + 4)가 노드·유형까지 같다. 차이 쌍 0개. 따라서 노드별 원인 조사 대상이 없다. 참고로 서버 기준 전체 실행 안의 GD 8파일 결과는 GD 단독 실행과 같은 12쌍이다(GD 단독 실행과의 차이 0, 환경 차이로 인한 추가 실패 없음, 서버 전용 코드가 만든 추가 실패 없음). 이 첫 측정은 S0이 수락·반려하지 않고 B_OPS 확정은 계획 담당이 한다. 격리 확인(사전 확인 통과·원본 SHA 전후 동일)과 완전성 ②~④는 성립했다.

재실행 이력: 세 기준 모두 한 번씩만 실행했다(재실행 없음).


### S0.6 AC-RSL-00e 시간 제약 목록

목록은 실행 전에 확정해 `<S0 산출물>/timebound.txt`(노드 목록, 서버·공개 두 worktree에 같은 파일)와 `timebound-spec.tsv`(근거)에 남겼고, 실행기가 `--deselect`로 뺐다. 같은 이름의 노드는 두 기준에서 같이 뺐다(서버 기준에는 서버에 있는 17노드만, 공개 기준에는 25노드). [미실행·시간 제약]으로 기록한다. 판정 기준은 인계서 ⑴ 단언이 만료·시간 초과·경과 시각·타임스탬프 변화를 실제 시계로 확인 / ⑵ 시험·고정 장치·대역 CLI에 1초 이상 실제 `sleep` / ⑶ 멈춘 자식 프로세스를 실제 시간 초과로 끊음이다. 1초 미만의 정착용 `asyncio.sleep`(이벤트 루프 양보)만 있는 시험은 실행했다.

| 노드(제외) | 기준 | 판정 근거(줄 번호는 공개 기준; 서버 기준은 정의 줄 참고) | 실제 대기 | 존재하는 기준 | 정의 줄(서버 / 공개) |
|---|---|---|---|---|---|
| gate/tests/test_connections.py::test_team_timeout_child_terminated_and_reflection_not_audited | ⑶ | gate/tests/test_connections.py:262-268 (자식 time.sleep(10)을 asyncio.wait_for 0.05초로 끊음) | <1s | ops+public | 257 / 257 |
| gate/tests/test_boundaries.py::test_hello_deadline | ⑴ | gate/tests/test_boundaries.py:261-270 (실제 5초 hello 시간 초과 수신, receive timeout=7) | ~5s | ops+public | 234 / 261 |
| tests/acceptance/test_deadline_close.py::test_at_dc_14_failures[log("pids",str(os.getpid())); time.sleep(30)-command_failed] | ⑶ | tests/acceptance/test_deadline_close.py:124-127 (자식 sleep(30)을 close_timeout=1로 끊음) | ~1s | ops+public | 125 / 125 |
| tests/acceptance/test_deadline_close.py::test_at_dc_15_other_frames_and_disconnect | ⑵ | tests/acceptance/test_deadline_close.py:146-156 (대역 CLI time.sleep(2)) | ~2s | ops+public | 144 / 144 |
| tests/acceptance/test_deadline_close.py::test_at_dc_16b_time_budget | ⑵⑴ | tests/acceptance/test_deadline_close.py:162-172 (time.sleep(1.5), close_wait=1·close_timeout=2, asyncio.sleep(3)) | ~3s | ops+public | 162 / 162 |
| tests/acceptance/test_deadline_close.py::test_at_dc_16c_read_after_close_is_fresh | ⑵ | tests/acceptance/test_deadline_close.py:178-190 (대역 CLI time.sleep(1)) | ~1s | ops+public | 178 / 178 |
| tests/acceptance/test_deadline_close.py::test_at_dc_16_closes_never_overlap | ⑵⑴ | tests/acceptance/test_deadline_close.py:207-220 (time.sleep(1) 두 구간의 실제 시각 time.time()으로 겹침 판정) | ~2s | ops+public | 207 / 207 |
| tests/acceptance/test_shelf.py::test_at_sv_12_command_failures[import time;time.sleep(21)-timeout] | ⑶ | tests/acceptance/test_shelf.py:102-108 (자식 sleep(21)을 Shelf timeout=.3으로 끊음) | ~0.3s | ops+public | 106 / 106 |
| tests/acceptance/test_shelf.py::test_at_sv_13_overlapping_requests_share_one_run_and_survive_a_closed_connection | ⑵ | tests/acceptance/test_shelf.py:43-47,161 (fake delay=1 → time.sleep(1)) | ~1s | ops+public | 160 / 160 |
| tests/acceptance/test_deadlines.py::test_at_td_12[import time;time.sleep(20)-command_failed] | ⑶ | tests/acceptance/test_deadlines.py:82-85 (자식 sleep(20)을 Deadlines timeout=.2로 끊음) | ~0.2s | ops+public | 83 / 83 |
| tests/acceptance/test_deadlines.py::test_at_td_14 | ⑵ | tests/acceptance/test_deadlines.py:98-100 (fake delay=1) | ~1s | ops+public | 99 / 99 |
| tests/acceptance/test_deadlines.py::test_at_td_18_disconnect | ⑵ | tests/acceptance/test_deadlines.py:110-112 (fake delay=2) | ~2s | ops+public | 111 / 111 |
| tests/acceptance/test_deadlines.py::test_at_td_18_timeout | ⑶ | tests/acceptance/test_deadlines.py:126-129 (fake delay=30 SIGTERM 무시, Deadlines timeout=1) | ~1s+ | ops+public | 127 / 127 |
| tests/acceptance/test_deadlines.py::test_at_td_19 | ⑶ | tests/acceptance/test_deadlines.py:137-140 (fake delay=30 SIGTERM 무시) | 실측 전 미확정 | ops+public | 138 / 138 |
| tests/acceptance/test_discord.py::test_at_hd_43_typing_throttled_to_post_failure_nonblocking | ⑴⑵ | tests/acceptance/test_discord.py:809-813 (실제 asyncio.sleep(9)로 typing 제한 간격 경과를 기다림) | 9s | ops+public | 809 / 809 |
| tests/acceptance/test_discord.py::test_settlement_real_clock_default | ⑴⑵ | tests/acceptance/test_discord.py:896-906 (실제 2초 정착 경계, asyncio.sleep(1.8), 경과 2.0<=elapsed<4.0 단언) | ~2s | ops+public | 897 / 897 |
| tests/acceptance/test_state_wait.py::test_at93_wait_timeout_capability_and_shutdown | ⑴ | tests/acceptance/test_state_wait.py:35-40 (state_wait_seconds=0.06이 실제로 지나 빈 응답이 오는지 확인) | ~0.06s | ops+public | 34 / 34 |
| gate/tests/test_room_request_v2.py::test_a_start_approved_before_the_time_was_recorded_gets_it_once_and_keeps_it | ⑴⑵ | gate/tests/test_room_request_v2.py:1157 (asyncio.sleep(1.1)로 시각 변화를 기다림, 인계서 예시) | ~1.7s | public | - / 1138 |
| gate/tests/test_room_catalog_v1.py::test_shelf_deadlines_reap_child_and_helper[capture-timeout] | ⑶ | gate/tests/test_room_catalog_v1.py:229-233 (child_limit=1, 시간 초과 모드로 자식·도우미(sleep 20)를 끊음) | ~1s | public | - / 229 |
| gate/tests/test_room_catalog_v1.py::test_shelf_deadlines_reap_child_and_helper[http-timeout] | ⑶ | gate/tests/test_room_catalog_v1.py:229-233 (child_limit=10 중 HTTP 쪽 취소, 도우미 sleep(20)) | 실측 전 미확정 | public | - / 229 |
| gate/tests/test_room_shelf.py::test_shelf_process_uses_authenticated_scope_and_reaps_children[timeout-503] | ⑶ | gate/tests/test_room_shelf.py:190-207 (scenario=timeout, 자식이 SIGTERM을 무시하고 멈춤, timeout=1) | ~1s | public | - / 195 |
| gate/tests/test_room_shelf.py::test_shelf_process_uses_authenticated_scope_and_reaps_children[cancel-None] | ⑶ | gate/tests/test_room_shelf.py:190-207 (cancel은 timeout=4로 멈춘 자식을 정리) | ~4s | public | - / 195 |
| gate/tests/test_room_shelf.py::test_shelf_reaps_only_its_processes_with_inherited_stdout[timeout] | ⑵⑶ | gate/tests/test_room_shelf.py:258-276 (fixture --hold-stdout time.sleep(4), 별도 sleep(20) 프로세스, timeout=1/4.5) | ~1~4.5s | public | - / 260 |
| gate/tests/test_room_shelf.py::test_shelf_reaps_only_its_processes_with_inherited_stdout[disconnect] | ⑵⑶ | gate/tests/test_room_shelf.py:258-276 (fixture --hold-stdout time.sleep(4), 별도 sleep(20) 프로세스, timeout=1/4.5) | ~1~4.5s | public | - / 260 |
| gate/tests/test_room_request_service.py::test_failed_exchange_closes_both_ends_and_a_retry_uses_a_new_pair[timeout] | ⑶ | gate/tests/test_room_request_service.py:147-153 (hold-discover 자식을 flow.service.timeout=1로 끊음) | ~1s | public | - / 148 |

- 서버 기준에서 실제로 제외된 노드 17개, 공개 기준에서 25개(`deselected`와 목록 대조 일치, 목록 밖 deselected 0). 두 기준에서 줄 번호가 다른 `test_hello_deadline`(서버 234, 공개 261)은 본문이 같다.
- 판정이 "실제 대기 <1초"인 항목(`test_team_timeout_child_terminated…` 0.05초 절단, `test_at_sv_12…[…sleep(21)…]` 0.3초, `test_at_td_12[…sleep(20)…]` 0.2초, `test_at93_wait_timeout…` 0.06초)은 인계서 ⑴·⑶을 문면대로 적용해 목록에 넣었다. 대기가 짧아 실행해도 되는지는 계획 담당이 정한다(목록에서 빼려면 `timebound-spec.tsv`에서 그 줄을 지우고 `make_timebound.py`로 다시 만든 뒤 해당 기준만 다시 돌리면 된다).
- `test_at_td_19`·`test_shelf_deadlines_reap_child_and_helper[http-timeout]`는 정적으로 멈춘 자식(sleep 30·20)을 끊는 구조(⑶)여서 실행 전에 넣었다. 실제 대기 시간은 실행하지 않아 측정하지 못했다.

**분류 누락 후보(`--durations=0`에서 2초 이상 걸린 목록 밖 노드)** — 서버 GD 단독 7·서버 전체 8·공개 전체 8. 전체 항목은 `<S0 산출물>/<이름>.durations-2s.tsv`.

| 노드(실제 실행됨) | 걸린 시간 | 실행 | 판단(자체 점검, 계획 담당 확정 필요) |
|---|---|---|---|
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[shared/secretary-skills/employee-google-workspace/SKILL.md] | 2.85s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[profiles/alpha/plugins/team-kit/plugin.yaml] | 2.84s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[bin/hermes-plugin-store] | 2.74s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[plugin-store/links.json] | 2.71s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[bin/hermes-skill-assemble] | 2.69s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[plugin-store/links.json] | 2.66s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[plugin-store/team-delegation/plugin.yaml] | 2.55s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[profiles/alpha/plugins/team-kit/plugin.yaml] | 2.51s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[bin/hermes-team-kit-deploy] | 2.48s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[shared/secretary-skills/employee-google-workspace/SKILL.md] | 2.45s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[plugin-store/team-delegation/plugin.yaml] | 2.45s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[bin/hermes-plugin-store] | 2.43s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[bin/hermes-team-kit-deploy] | 2.33s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_every_file_or_overlay_failure_restores_whole_previous_unit[bin/hermes-skill-assemble] | 2.3s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| tests/acceptance/test_google_bundle.py::test_unconverted_predecessor_without_support_keeps_legacy_contract | 2.02s | 서버(GD 단독·전체) | 시험 파일에 `sleep`·시간 비교 없음(`test_google_bundle.py`). 파일 복사·`git`·자식 프로세스 작업의 CPU·I/O 시간으로 판단. 시간 제약 아님(후보) |
| gate/tests/test_room_request_v2.py::test_an_unbound_start_that_expires_is_told_within_thirty_one_seconds | 6.71s | 공개 전체 | 가짜 `Clock`을 `run_for_idle`로 121초 진행(루프마다 `asyncio.sleep(0.02)`) — 실제 대기는 정착용 0.02초 반복의 누적. 가짜 시계 사용(시간 제약 아님 후보) |
| gate/tests/test_room_request_v2.py::test_waiting_for_a_guidebook_read_is_quiet_sparse_and_ends_with_one_report | 5.36s | 공개 전체 | 가짜 `Clock`을 `run_for`로 100초 진행(루프마다 `asyncio.sleep(0.02)`). 가짜 시계 사용(후보) |
| gate/tests/test_agent_deletion.py::test_large_deletions_page_hub_and_offline_replay | 3.05s | 공개 전체 | 큰 삭제 목록 생성·허브 재생(CPU·I/O). `sleep` 없음. 시간 제약 아님(후보) |
| gate/tests/test_room_request_v2.py::test_a_start_approved_in_a_busy_thread_waits_for_the_turn_to_end_then_comes_once | 2.35s | 공개 전체 | `frozen` 가짜 시계 + `run_for`. 가짜 시계 사용(후보) |
| gate/tests/test_room_button_turns.py::test_a_button_answer_turn_that_never_ends_stops_holding_the_start_after_600_seconds | 2.14s | 공개 전체 | `frozen` 가짜 시계로 600초 진행. 가짜 시계 사용(후보) |
| gate/tests/test_room_request_v2.py::test_a_turn_that_never_ends_stops_blocking_the_start_after_the_limit | 2.09s | 공개 전체 | `frozen` 가짜 시계로 `TURN_LIMIT`까지 진행. 가짜 시계 사용(후보) |
| gate/tests/test_room_button_turns.py::test_a_start_approved_while_a_button_answer_turn_runs_is_held_then_comes_once | 2.09s | 공개 전체 | `frozen` 가짜 시계 + `run_for`. 가짜 시계 사용(후보) |
| gate/tests/test_room_request_v2.py::test_the_start_approval_time_is_stored_once_and_kept_everywhere | 2.06s | 공개 전체 | `frozen`+`run_for_idle`, 실제 `datetime.now`는 경계 비교용(대기 없음). 가짜 시계 사용(후보) |

세 실행 모두 목록 밖 2초 이상 항목은 위가 전부이고, 실제 시간을 기다리는 `sleep`(1초 이상)은 이 노드들에서 발견하지 못했다. 가짜 시계 시험이 "시간 제약" 목록으로 옮겨야 하는지(루프 반복의 누적 실시간)는 S1 설계가 가짜 시계 전환 범위와 함께 정한다.


### S0.7 AC-RSL-00f 공개 기준

- 표·요약에서 사람 이름·직원 id·계정·이메일·주소·절대 경로·토큰을 쓰지 않았다(분류 담당 6명의 표와 이 보고서를 절대 경로·이메일 형태 검사, 0건). 개인값이 보인 (다)·(라) 행은 없었다("개인값 포함" 0).
- `install/google-connection-support.json`에는 비공개 운영 저장소의 커밋 해시와 파일 해시가 들어 있다(이름·계정·경로·토큰은 아님). 공개 줄에 둘 수 있는지는 이식 때 `scan_private`로 확인해야 한다(S1).
- `scan_private`(Hermes 런타임 venv의 Python): 보고서 커밋 전(243줄)과 커밋 `8ebe0ac` 뒤(243줄)의 출력을 정렬해 `diff`한 결과 차이 0, 신규 발견 0(종료 코드는 기존 발견 때문에 전후 모두 1). 원본은 `<S0 산출물>/scan-before.txt`·`scan-after.txt`.

### S0.8 계획 담당 판단이 필요한 쟁점과 확인하지 못한 것

1. **`test_google_bundle.py` 판**: 어느 커밋에도 `access` 키(a609eb3)와 `atomic_write` 대역 `**kwargs` 수정(ea3a703)이 함께 있는 판이 없다. 표 처분은 64a20c7+ea3a703 바이트다(S2 수락 기준 측정 판). a609eb3의 `access` 1줄을 합치면 `…registration_uses_installed_manifest_and_code[True|False]` 참조 실패(`legacy roles key present`)의 성격이 바뀔 수 있다. 두 변경은 줄 위치가 달라 합칠 수는 있다(G4-044).
2. **Google 개인 삭제 계약 대 공개 HAF-04**: 서버 계약(옵션 없이 호출하면 `UPDATE_REQUIRED`, `forget_account` 필수)이 공개의 `test_haf04_ac04_existing_names_keep_their_argument_arrays[google-personal]`·`test_haf04_ac04_gate_has_no_fixed_connection_name_set`와 부딪힌다. 공개 `test_cm24_25_actual_cli_arguments`는 모드 인자 없는 옛 기대다. 시험 바이트 처분만 정했고 코드 풀이는 S1 설계 몫이다.
3. **첨부 이식 묶음**: `owner_message`의 `files` 이식(G1-033)은 `test_owner_query.py` 기대값 수정, 서버 전용 시험 2개(`test_owner_query_attachments.py`·`test_reference_photo_integration.py`) 이식과 한 묶음이다. 근거 커밋 a05c456은 공개 main의 조상이 아니라 로컬 가지에만 있다. 서버 전용 시험 3노드에는 공개 대응 노드가 없다.
4. **`test_google_legacy.py` 판**: a609eb3 바이트(1e45a39)를 처분으로 정했다(`ps` 관측 대역 8줄, 참조 실패 12건과 다른 노드만 바꿈). D(64a20c7)에는 이 8줄이 없다. `legacy.hejo.commit`(`a3df84e4…`)은 후보 어느 것의 조상도 아니고 가지 `hejo-telegram-comments-groups`에만 있어서 S1 worktree는 같은 객체 저장소여야 한다.
5. **`hejo-install` uninstall 순서**(서버: restore 먼저, 공개: admin 제거 먼저): 서버 쪽으로 바꾸면 공개 `test_install.py::test_at_hf_28_*`·`test_at_hf_72_*`에 영향이 있는지 이식 단계에서 확인해야 한다(G3-006).
6. **방 묶음 시험 노드 수**: 64a20c7의 방 묶음 시험 노드 수는 S0이 측정하지 않았다(함수 수만 표에 있음, 합계 27 통과는 V-1 판정 기록). `history_transport_app.py`는 `test_` 파일이 아니라 수집 노드가 없다.
7. **이식 대상이 아닌 (나)**: 공개가 의도적으로 대체한 44행(근거 문서 표시)과 (가) 107행은 이식하지 않는다. 계획 담당은 8절 ⓑ에 따라 (가) 무작위 5개와 (나)·(다)·(라) 전부를 열어 확인한다. 자체 점검으로 (가) 5행을 무작위로 골라 공개 위치를 열어 보았고(G3-043·G2-005·G4-009·G4-043·G1-025) 위치와 동작이 맞았다. 단 G4-009는 시험 노드 없음 행이다.
8. 시험 파일은 읽기 전용으로만 다뤘고 어떤 시험도 고치지 않았다. 실시간 대기 시험은 목록 밖에서 실행하지 않았다(실제 대기 시험은 `--deselect`로 제외, 가짜 시계 시험은 실행).

### S0.9 산출물 위치

`<서버 기준 worktree>/<S0 산출물>/`: 실행기(`run.sh`·`drive.sh`·`prep_clone.sh`·`s0_report.py`·`analyze.py`), `env.resolved`, `timebound.txt`·`timebound-spec.tsv`, 서버 기준 결과 `ops-gd.*`·`ops-full.*`·`ops-collect.*`, `e_gd.expected`(+`.all`)·`e_pub.expected`·`ops-full.hops.expected`, 분류 표 원본 `table/g1~g5.tsv`·`ac00b.tsv`·`ac00c.md`·`check_cover.py`. `<공개 기준 worktree>/<S0 산출물>/`: `public-full.*`·`public-collect.*`. 모두 `.build/`(추적 안 함).

## S1 · 공개 tip 위 서버 전용 층 이식

작업 ID `397bab66-cec6-48ee-8481-1c624fe3a19e` · 인계서 `handoff-s1.md` 1판 · 구현·자체 시험 담당 보고. 경로는 자리표시자(`<S1 worktree>`·`<S1 산출물>`·`<S0 산출물>`·`<참조 운영 클론>`)만 쓴다. 수락은 계획 담당이 판정한다.

### S1.0 결과 한눈에

| AC | 결과 | 한 줄 |
|---|---|---|
| 01a 설치 4파일 | 충족 | `git diff --quiet 64a20c7 HEAD -- <4파일>` 종료 0, blob 4개가 64a20c7과 같음 |
| 01b 시험·문서 이식 | 충족 | 16파일 blob이 지정 판과 모두 같음(S1.2 표) |
| 01c 첨부 `files` | 충족 | 시험 3파일 6노드 통과 |
| 01d 해제 선언·작업 손잡이 | 충족 | 수락 시험 2파일 SHA 대조 후 그대로 넣음, 계약 1~7 구현, 21+23노드 통과 |
| 01e 회귀 | 충족 | 비통과 16쌍이 B_OPS와 노드·유형까지 같음(차이 0), 1546수집 = 1521 + 25, skipped 0 |
| 01f 정적·공개 | 충족 | `scan_private` 출력이 c0fda0d와 정렬 diff 0, `git grep google-personal`(gate, 시험 제외) 0줄, 보고서 절대 경로 0 |
| 결함 주입 2건 | 실행·복구 | 선언 검사 제거 → 8노드 실패, `files` 제거 → 4노드 실패, 둘 다 되돌려 50 passed |

### S1.1 worktree와 커밋

- `<S1 worktree>` = 이 저장소의 새 worktree, 브랜치 `hejo-server-line-20261202`, 시작 `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`(배정 worktree는 쓰지 않음). 시작 때 `git status` 0건. 최종 HEAD = `393c5d091485b17ce2bc84e44ba3b00111debb74`, 종료 때 `git status` 0건. 푸시하지 않았다.
- 커밋(묶음별, `git commit --only`):

| 커밋 | 내용 |
|---|---|
| `50ae444` S1-1 | 설치 4파일 64a20c7 바이트 |
| `3fc925d` S1-2 | GD 시험 7(64a20c7)·`test_google_legacy.py`(a609eb3)·`HEJO-GOOGLE-DISCONNECT.md`(73f31ef) |
| `c7bc73d` S1-3 | 방 묶음 시험 4파일(64a20c7) |
| `e5f5dc2` S1-4 | `owner_message` `files` 코드와 시험 3파일(a609eb3) |
| `393c5d0` S1-5 | 해제 선언 집행·작업 손잡이 코드, 수락 시험 2파일 |

- 제품 코드 변경은 `gate/adapter.py`(+5 −2), `gate/connection_manager.py`, `gate/connection_runtime.py`(+6)뿐이다(`git diff --stat c0fda0d HEAD -- gate` 6파일 +205 −14, 나머지는 시험 파일). `app/`·`docs/spec/current`·wire·history·local 스키마는 바꾸지 않았다(`git diff c0fda0d HEAD --stat -- app docs/spec` 0줄).
- 커밋 하나씩 시험 통과 확인은 S1-4(첨부 6 passed)와 S1-5(수락 시험 포함 61 passed)에서 따로 했고, S1-1~3은 전체 회귀(HEAD)에서 한꺼번에 확인했다. S1-2 시점에는 해제 선언 코드가 없어 GD 시험 12쌍이 이미 B_OPS 12쌍과 같은 형태로 실패한다.

### S1.2 이식 blob 대조(AC-01a·01b)

`git rev-parse HEAD:<파일>` = `git rev-parse <판>:<파일>` 앞 7자리로 대조했고 모두 같았다.

| 파일 | 판 | blob |
|---|---|---|
| `install/check_google_compat.py` | 64a20c7 | 8c1268d |
| `install/google-connection-support.json` | 64a20c7 | d394893 |
| `install/hejo-install` | 64a20c7 | 1f3fd34 |
| `install/hejo-release` | 64a20c7 | 9e734a8 |
| `tests/acceptance/test_google_release.py` | 64a20c7 | 293fe7f |
| `tests/acceptance/test_google_deployment.py` | 64a20c7 | 9888535 |
| `tests/acceptance/test_google_legacy_disconnect.py` | 64a20c7 | 52bbaef |
| `tests/acceptance/test_google_legacy_disconnect_edges.py` | 64a20c7 | 57b8312 |
| `tests/acceptance/test_google_legacy_disconnect_mutations.py` | 64a20c7 | 7add036 |
| `tests/acceptance/test_google_bundle.py` | 64a20c7 | d27758c |
| `tests/acceptance/test_google_bundle_absence.py` | 64a20c7 | c398b2b |
| `tests/acceptance/test_google_legacy.py` | a609eb3 | 1e45a39 |
| `tests/acceptance/room_bundle_harness.py` | 64a20c7 | 78c6d49 |
| `tests/acceptance/test_room_bundle_transition.py` | 64a20c7 | 848f729 |
| `tests/acceptance/test_room_bundle_preservation.py` | 64a20c7 | e3c588b |
| `tests/acceptance/test_room_bundle_general_update.py` | 64a20c7 | a99d0b4 |
| `tests/acceptance/HEJO-GOOGLE-DISCONNECT.md` | 73f31ef | 1315ea7 |
| `gate/tests/test_owner_query_attachments.py` | a609eb3 | bd3ef88 |
| `gate/tests/test_reference_photo_integration.py` | a609eb3 | 655458f |
| `gate/tests/test_owner_query.py` | a609eb3 | f15a265 |

수락 시험 2파일은 계획 담당 폴더 `s1-tests/`에서 복사한 뒤 SHA-256을 대조했다: `test_google_disconnect.py` = `4914874881968ac8be9aa153cdb1189672d13ae57d285d9eaa5b761fea1a2bab`, `test_conn_manage.py` = `19121509a930622acfd209c2aec5acfb3fec907416bf1b0669092f9bb3f0cd5c`(HEAD 파일에서 다시 계산해 같음). 이식·수락 시험 바이트는 고치지 않았다.

### S1.3 구현 요약(AC-01c·01d)

- 첨부(01c): `HejoAdapter.owner_message`가 `_meta`를 한 번 읽어 `files=[{path,mime,name}]` 복사본을 돌려준다. 권한·방 수신자·전달자 판정 줄은 그대로다(a609eb3과 같은 결과).
- 해제 선언(01d 계약 1~3, `connection_manager.py`·`connection_runtime.py`):
  1. `PUBLIC_KEYS`에 `disconnect_mode` 추가(문서 투영에 그대로 나감).
  2. `kind=='team'`의 `account_disconnect`에서 대상 행이 `disconnect_mode`를 선언하면 `values.disconnect_mode`가 같은 문자열이 아닐 때 키트를 부르지 않고 `refused/UPDATE_REQUIRED`. 재인증 검사는 앞에 그대로 있고, 선언이 없는 행은 공개 동작 그대로(옵션을 넘기지 않음).
  3. `TeamKit.run('account_disconnect', options={'disconnect_mode': m})`은 `m`이 `[a-z][a-z_]{0,31}`일 때만 `--disconnect-mode m`을 붙이고, 모양이 틀리면 CLI 실행 전에 `ConnectionFailure('invalid_action')`.
- 작업 손잡이(계약 4~7): `verified_by=='employee_binding'` 행의 `account_connect`가 pending이면 문이 uuid 손잡이를 발급하고 `sessions[손잡이] = (기기, 프로필, 'employee-account', 질문, 연결 이름, 키트 작업 id, 만료)`로 보관한다. 응답의 `session_id`는 손잡이로 바뀌어 키트 작업 id는 응답·감사에 나가지 않는다. `oauth_poll`·`oauth_cancel`·`account_cancel`은 기기·프로필이 같을 때만 키트를 부르고, 취소는 손잡이를 먼저 지워 1회용이며 `action=account_cancel`과 `team:<이름>` 라벨만 감사에 남긴다. 만료(`clock() >= 발급 시각 + 900`)는 `{'status':'error','reason':'TIMEOUT'}` 뒤 폐기, 모르는 손잡이는 `UNKNOWN_JOB`. 같은 프로필·연결의 새 `account_connect`·`account_disconnect`는 이전 손잡이를 모두 지운다(선언 검사를 통과한 해제만). 시계는 `Connections(..., clock=time.monotonic)`로 주입한다.
- 문 코드에 연결 이름 목록·`google-personal` 문자열이 없다(`git grep -n "google-personal" HEAD -- gate ':!gate/tests'` 0줄).
- 판단 한 가지: 취소·조회 모두 만료를 먼저 보므로 만료된 손잡이로 취소해도 키트를 부르지 않고 TIMEOUT을 준다(계약 5의 "만료된 손잡이" 문구를 취소에도 적용).

### S1.4 AC-RSL-01e 회귀(격리 실행기)

- 실행기는 S0과 같은 방식이다(`<S1 산출물>`의 `run.sh`·`prep_clone.sh`·`s0_report.py`·`analyze.py`를 S0 판에서 복사, `drive.sh`와 `env.resolved`는 S1용으로 조정: 임시 폴더 `mktemp -d <짧은 임시 루트>/hjs0.XXXXXX`(경로 16자), 참조 운영 클론 `cp -a` 사본, 시간 제약 목록 `timebound.txt` = S0과 같은 25노드, `HEJO_V1_PREDECESSOR_TAR`·`HEJO_V1_CANDIDATE_TAR`). 사전 확인(`full.gd-input-check.txt`)은 통과했다: 사본 HEAD `5fc52892…`, status는 `hermes/bin/hermes-room-request` 한 줄, 원본·사본 파일 목록 SHA 같음(`37612610…`), 실행 뒤 원본 SHA·status 불변, 보관 파일 SHA-256 앞 20자 `9a994e5df9974770b5ed`·`6b5de6410f5b4a18f36e` 일치.
- 대상: `pytest gate/tests tests/acceptance`(시간 제약 25노드만 `--deselect`), 로그 `full.log`, 결과 JSONL `full.report.jsonl`, 종료 코드 `full.exit` = 1(실패 16건 때문).

| 항목 | 값 |
|---|---|
| 수집(`--collect-only`, 단계 ①) | 1546 |
| 결과 있는 노드 | 1521 (passed 1505 · failed 16) |
| 시간 제약 제외 | 25(목록과 일치, 목록 밖 deselected 0) |
| 완전성 등식 | 1521 + 25 = 1546 성립, collect-only 집합 = 실행기 collected ∪ deselected |
| 결과 없음·수집 오류 | 0·0 |
| error·xpassed·skipped·xfailed | 0·0·0·0 |
| junit XML 대조 | 불일치 0, XML에만 있음 0 |

- **기대 집합 대조**: S0 `ops-full.nonpass.tsv`(B_OPS 16쌍)와 이 실행의 `full.nonpass.tsv`를 정렬해 `diff` → 차이 0. 16쌍 = GD 12(`test_google_bundle` 7·`test_google_legacy` 1·`test_google_legacy_disconnect` 4) + E_PUB 4(`test_native_labels_outcome_and_repeat_are_idempotent`, `test_real_gateway_progress`, `test_at_hf_22`, `test_at_sm_10_11_12_actual_gateway_scheduler`). 그 밖의 모든 노드는 passed다.
- **이식 시험 파일별 노드 수**(`full.results.tsv`):

| 파일 | 노드 | passed | failed | skipped |
|---|---|---|---|---|
| `test_google_release.py` | 5 | 5 | 0 | 0 |
| `test_google_deployment.py` | 74 | 74 | 0 | 0 |
| `test_google_legacy.py` | 64 | 63 | 1 | 0 |
| `test_google_legacy_disconnect.py` | 64 | 60 | 4 | 0 |
| `test_google_legacy_disconnect_edges.py` | 12 | 12 | 0 | 0 |
| `test_google_legacy_disconnect_mutations.py` | 9 | 9 | 0 | 0 |
| `test_google_bundle.py` | 39 | 32 | 7 | 0 |
| `test_google_bundle_absence.py` | 2 | 2 | 0 | 0 |
| `test_google_disconnect.py`(수락, 새 판) | 21 | 21 | 0 | 0 |
| `test_room_bundle_transition.py` | 19 | 19 | 0 | 0 |
| `test_room_bundle_preservation.py` | 3 | 3 | 0 | 0 |
| `test_room_bundle_general_update.py` | 5 | 5 | 0 | 0 |
| `test_owner_query.py` | 3 | 3 | 0 | 0 |
| `test_owner_query_attachments.py` | 2 | 2 | 0 | 0 |
| `test_reference_photo_integration.py` | 1 | 1 | 0 | 0 |
| `test_conn_manage.py`(수락, 새 판) | 23 | 23 | 0 | 0 |

  방 묶음 시험은 3파일 합계 27노드(`room_bundle_harness.py`는 도우미라 수집 노드 없음)이고 모두 passed로 V-1 기록(27 통과)과 같다. 방 묶음·`test_reference_photo_integration.py` 모두 skipped가 아니다(입력 정상).
- 회귀 근거 확인: `test_install.py::test_at_hf_28_uninstall_restores_both_profiles_including_comments`와 `test_at_hf_72_*` 전부(33노드, 합 34노드) passed → 서버 uninstall 순서 유지가 공개 install 시험을 깨지 않는다.
- `--durations=0`에서 2초 이상 걸린 목록 밖 노드 20건(`full.durations-2s.tsv`): 판정은 S0과 같다. 가짜 시계 시험(`test_room_request_v2`·`test_room_button_turns` 6건), `test_google_bundle` 파일 작업 7건·`test_room_bundle_*` 서브프로세스 작업 6건(모두 `sleep`·시간 비교 없음 `grep` 확인)과 `test_large_deletions_page_hub_and_offline_replay` 1건. 실제 시간을 기다리는 `sleep`(1초 이상)은 발견하지 못했다(S0.6과 같은 후보 판정, 계획 담당 확정 필요).

### S1.5 결함 주입 2건(실행 뒤 되돌림)

| 주입 | 대상 시험 | 결과 | 되돌림 |
|---|---|---|---|
| ① `connection_manager.py` 선언 검사(`UPDATE_REQUIRED` 반환 두 줄) 삭제 | `test_google_disconnect.py`+`test_conn_manage.py` | 8 failed 36 passed. 실패 노드 = `test_t18_old_or_invalid_client_cannot_delete` 8개(`values0~3`×2 연결)가 해제를 키트로 보냄 | 백업으로 복구, `git status` 0건 |
| ② `adapter.py` `owner_message`의 `files` 제거 | `test_owner_query.py`·`..._attachments.py`·`test_reference_photo_integration.py` | 4 failed 2 passed. 실패 = `test_owner_message_reads_original_and_rejects_foreign_deleted_and_employee`, 첨부 시험 2, `test_owner_message_..cctv_reference` | 백업으로 복구 |

복구 뒤 같은 5파일 재실행: 50 passed(`post.log`). 커밋에는 주입이 들어가지 않았다(`git status` 0건, HEAD = `393c5d0`).

### S1.6 AC-RSL-01f 정적·공개 기준

- `scan_private`(Hermes 런타임 venv의 Python): c0fda0d 공개 기준 worktree(출력 180줄)와 S1 HEAD(180줄)의 정렬 diff 0, 신규 발견 0(원본 `<S1 산출물>/scan-c0fda0d.txt`·`scan-s1.txt`).
- `git grep -n "google-personal" HEAD -- gate ':!gate/tests'` 0줄. 이 보고서와 코드 주석에 사람 이름·계정·이메일·절대 경로는 없다(시험은 `example.invalid`·가짜 홈만 씀).
- `install/google-connection-support.json`은 64a20c7 바이트 그대로이며 운영 저장소 커밋·파일 해시를 담는다(S0.7과 같은 사실). `scan_private` 신규 0이므로 막지 않았지만 공개 줄에 둘지는 S2·공개 후속에서 확인한다.

### S1.7 계획 담당이 볼 것·남은 일

1. 해제 선언은 앱이 `disconnect_mode`를 보내지 않는 한 Google 해제가 `UPDATE_REQUIRED`다(현 서버와 동일). 앱 지원은 공개 후속(인계서 10절).
2. 취소를 만료 뒤에 부르면 키트를 부르지 않고 TIMEOUT을 주는 해석을 썼다(S1.3 마지막 항목). 다르게 정하면 `connection_manager.py`의 만료 검사 위치만 바꾸면 된다.
3. `test_google_bundle.py`의 `access` 1줄, pr12 패치 4종과 a609eb3은 건드리지 않았다(S2 결정·설치 끝까지 보존).
4. 푸시는 하지 않았다. 후보 브랜치 `hejo-server-line-20261202` HEAD `393c5d091485b17ce2bc84e44ba3b00111debb74`(c0fda0d 위 5커밋)는 S2 격리 설치 검증과 독립 검토의 입력이다.

## S2 · 격리 설치 검증 — 02a에서 멈춤

작업 ID `397bab66-cec6-48ee-8481-1c624fe3a19e` · 인계서 `handoff-s2.md` 1판 · 구현·자체 시험 담당 보고. 경로는 자리표시자(`<S1 worktree>`·`<S2 산출물>`·`<운영 저장소>`·`<HOME>`·`<공용 릴리스 폴더>`)만 쓴다.

### S2.0 결론

**AC-RSL-02a-2 멈춤 조건이 걸렸다.** 환경 B(운영 저장소 `ec449e95`)의 키트 identity가 후보의 `TRANSITION_CANDIDATE['kit_sha256']`와 다르다. 인계서 2절 02a("하나라도 어긋나면 이후 단계를 하지 않고 멈춰서 보고")와 10절 첫 미확정 항목에 따라 02b(전체 회귀)·02c(access 변형)·02d(격리 설치 E1~E5)는 하지 않았다. 후보 브랜치·제품 코드·시험은 바꾸지 않았고 커밋도 만들지 않았다(`<S1 worktree>` `git status` 0건, HEAD `393c5d091485b17ce2bc84e44ba3b00111debb74` 그대로).

| 02a 항목 | 결과 |
|---|---|
| 1 환경 B 클론 | HEAD `ec449e95cb9bb2fb2601142c5d6c99f9c63d297a`, `git status --porcelain` 0건 — 통과 |
| 2 환경 B 키트 identity | `d0a2e9c7067e237a877235f98ee76de74f637730b50c2777ee9a2591e6651f34` ≠ `TRANSITION_CANDIDATE` `aa605348321444da5f38af13718c527ebb7e940ba3ce4229cb52bdea2589cfa3` — **어긋남(멈춤)** |
| 3 환경 A 키트 identity | `028a2ac04978f6e5085d6fb2b439ef1235acd34bd2c85afd407844546e41526e` = `TRANSITION_PREDECESSOR` — 같음(정보) |
| 4 실제 서버 키트(읽기 전용 사본) | 키트 identity `0e511f5e6a98cc0bc60a5977a7b6d2decdba0066a3c33dd94f516f81c89fd236`: 선행판·후보판 어느 쪽과도 **다름**(설치 계획 차단 정보, S2.2) |

원본 출력은 `<S2 산출물>/precheck.txt`, 원인 조사는 `<S2 산출물>/diag.py` 실행 결과다.

### S2.1 환경 B가 어긋난 원인(읽기 전용 조사)

- 환경 B 키트의 번들 6파일(`bin/hermes-plugin-store`·`hermes-skill-assemble`·`hermes-team-kit-deploy`·`hermes-room-request`, `plugin-store/team-delegation/plugin.yaml`, `shared/secretary-skills/employee-google-workspace/SKILL.md`)은 후보 `TRANSITION_CANDIDATE['files']`와 **모두 같다**(sha256·mode). 어긋나는 것은 키트 폴더 전체의 identity뿐이다.
- 이전 판정이 인용한 "검증된 운영 키트 SHA `d0a2e9c7…`"은 다른 정의가 아니라 **같은 `kit_identity` 정의의 값**이다. 즉 V-1 이후 이미 고정 전이 후보값 `aa605348…`과 다른 키트가 운영 저장소에 있었다.
- 방 묶음 시험 입력 `candidate-source-v6.tar`의 키트 identity는 `aa605348…`(후보 고정값과 같음), `predecessor-5fc52892.tar`는 `028a2ac0…`(선행 고정값과 같음)이다. 환경 B(`ec449e95`)와 보관 후보 키트의 차이는 키트 폴더 안 7개 경로뿐이다.
  `__init__.py`, `plugin.yaml`, `lib/hermes_facility/room_request_effects.py`, `room_request_gateway.py`, `room_request_tools.py`, `room_request_transport.py`, `workshop.py`
- 운영 저장소 `2789c13f`(`ec449e95`의 부모)의 키트도 `3a641375…`로 둘 다와 다르다. 두 커밋 모두 보관 후보 키트와 7개 경로가 다르지만 어느 경로가 다른지는 서로 다르다(`2789c13f`는 `config_assembly.py`·`google_deployment.py`도 다름). 즉 운영 키트는 V-1 후보 키트 이후에도 계속 바뀌었다.
- 운영 저장소는 읽기만 했다(`git clone --shared`는 임시 폴더에만 씀, 운영 저장소 `git status`·HEAD 전후 동일).

### S2.2 정보 보고: 실제 서버 키트(02a-4)

- 서버 루트 홈의 `BUNDLE_PATHS` 6개 중 5개만 있다(`bin/hermes-room-request` 없음). 이 5개는 `TRANSITION_PREDECESSOR['files']`와 sha256·mode가 모두 같다(6번째 `None`도 일치).
- 그러나 서버의 `plugin-store/team-kit` 폴더 전체(시설 코드, 비밀 이름 파일 0개 확인 뒤 읽기 전용 사본)의 identity `0e511f5e…`는 `028a2ac0…`(선행)과도 `aa605348…`(후보)와도 다르다. 번들 6파일은 선행판인데 키트 폴더의 나머지가 다르다는 뜻이다.
- 따라서 지금 서버에 고정 전이 5→6을 그대로 적용하면 검사기가 `GOOGLE_BUNDLE_KIT_MISMATCH` 계열로 거절할 가능성이 크다. 이 판단은 격리 설치 E3로 확인하지 못했다(멈춤). **서버 설치 계획 차단 정보**로 보고한다.
- 서버 키트 폴더가 선행판과 어느 파일에서 다른지는 이 단계에서 조사하지 않았다(읽기 전용 사본은 삭제함). 필요하면 후속 조사 범위다.

### S2.3 실제 서버·저장소 무변경 확인

- 실제 서버 읽기 전용 관찰(`<S2 산출물>/real_snapshot.sh`, 실행 전후): 문 링크 `<공용 릴리스 폴더>/73f31ef5c938-link-talk/hejo/gate`, `<HOME>/config.yaml` 수정 시각·크기, 공용 릴리스 폴더 목록 해시(14개), 폴더 수정 시각이 전후 완전히 같다(`real-before.txt` = `real-after.txt`).
- 서버에서 복사한 것은 키트 번들 6경로 중 있는 5개와 `plugin-store/team-kit` 폴더(시설 코드)뿐이며 임시 폴더에만 두고 실행 뒤 삭제했다. 비밀 파일(`.env`·`auth.json`·토큰)은 열지 않았다. `/tmp/hjs0.*` 임시 폴더 0개.
- 실시간 대기·푸시·운영 저장소 쓰기·`app/`·`docs/spec/current` 변경 없음.

### S2.4 계획 담당이 정할 것(설계 결정)

인계서 10절이 예고한 "검사기의 고정 전이를 갱신할지, 운영 키트를 맞출지"가 실제로 필요해졌다.

1. **고정 전이 후보값을 운영 키트 `ec449e95`의 identity(`d0a2e9c7…`)와 6파일 값으로 갱신**: 번들 6파일은 이미 같으므로 `TRANSITION_CANDIDATE['kit_sha256']` 한 값(과 방 묶음 시험 입력 `candidate-source-v6.tar`)만 바꾸면 된다. 방 묶음 시험 입력 tar 교체 또는 갱신된 키트로 재작성이 따른다. 후보의 이식 시험(`test_room_bundle_*`)은 tar와 literal `CANDIDATE_KIT = 'aa605348…'`을 쓰므로 둘 다 갱신 대상이다(이식 시험 바이트 고정 약속과 충돌하므로 계획 담당 승인 필요).
2. **운영 키트를 `aa605348…`에 맞춤**: 운영 저장소의 키트가 계속 바뀌고 있어 맞추면 최신 기능을 되돌려야 한다. 운영 저장소 쓰기는 이 단위 금지다.
3. **서버 키트 폴더가 선행판과 다른 이유 조사**(S2.2): 전이 5→6의 출발점이 서버 현실과 맞는지가 먼저다. 설치 계획이 막힌다면 이 조사가 선행돼야 한다.

위 어느 쪽을 택해도 S2 02b~02d는 결정 뒤 다시 시작해야 한다. 지금까지 만든 S2 실행기 준비물은 `<S2 산출물>`에 있다(`env.resolved`·`run.sh`·`prep_clone.sh`·`drive.sh`·`analyze.py`는 S1에서 복사, `precheck.py`·`diag.py`·`real_snapshot.sh`는 새로 작성).

### S2.5 2판(A안) 수행: S2-A 구현 중 수락 시험 1건의 고정 장치 결함으로 멈춤

인계서 `handoff-s2.md` 2판(키트 전환 검증 A안)을 받아 `<S1 worktree>`(후보 `393c5d0`) 위에서 AC-RSL-02A를 먼저 했다. **방 묶음 4파일 30노드 가운데 29개가 통과하고 1개가 실패했다.** 실패 원인이 검증기가 아니라 수락 시험의 고정 장치(fixture)여서, 인계서가 요구한 "4파일 모두 통과 → 1커밋"을 채우지 못해 **커밋하지 않고 멈춘다**(수락 시험 바이트 수정은 금지). 02b~02d는 시작하지 않았다.

**S2-A 구현(`install/check_google_compat.py`, 커밋 안 함, 작업 트리에만 있음. 패치본 `<S2 산출물>/s2a-validator.patch`)**
- P1 `TRANSITION_PREDECESSOR`·`TRANSITION_CANDIDATE`는 `files`(6경로)만 가진다. `kit_sha256`과 `PREDECESSOR_EMBEDDED_DECLARATION_SHA256`을 없앴다.
- P2 `_members_match`: 루트의 6경로(없음 포함, 모양·바이트·모드) 지문이 고정 `files`와 정확히 같을 때만 일치. 키트 폴더 지문은 보지 않는다(루트 안전 검사는 유지).
- P3 `transition_versions`: 대상이 후보면 `verify_bundle(source)` 기본 경로(자기 봉인)가 통과하고 선언 `files` = 고정 후보여야 하며 선언의 `predecessor`는 보지 않는다. 대상이 선행이면 선언을 `schema`·`component=team-kit`·`disconnect_mode=forget_account`·비어 있지 않은 양의 정수 `versions`로 형식만 검사한다.
- P4 반환 identity는 `{'kit_sha256': 관측한 키트 지문, 'files': 고정 files}`(`_observed_identity`), 키 이름·모양 유지.
- P5 `deploy_verified_bundle`의 배포기 선택은 방향(`after['files']`가 후보 상태면 원본의 배포기, 아니면 설치된 배포기). 출력 `BUNDLE_TRANSITION_VERIFIED … before=<관측> after=<관측>`.
- P6 일반 갱신 경로와 "CLI 추가·제거는 고정 전이로만" 규칙은 그대로.
- 개정 시험 3파일은 `s2-tests`에서 SHA-256 대조 후 그대로 `tests/acceptance/`에 넣었다(`204b0c66…`·`d7712ab0…`·`c7c9feef…`). 이것도 커밋하지 않았다.

**방 묶음 4파일 실행(S1과 같은 격리 실행기, 환경 A, 보관 입력)**: `room_bundle_harness.py`(도우미)+`test_room_bundle_transition.py`+`test_room_bundle_preservation.py`+`test_room_bundle_general_update.py` = 30노드, **29 passed, 1 failed**. 새 요구 5개(`rollback_source_declaration`·`resealed_candidate`·`policy_pins_only`·`still_available` 등)는 통과했다. 실패 1개: `test_room_bundle_transition.py::test_server_like_home_with_kit_drift_promotes_and_reverses`.

**실패 원인(검증기가 아님)**
- 이 시험은 서버가 키트가 바뀐 상태를 흉내 내려고 홈의 `plugin-store/team-kit/server-drift.txt`(키트 폴더 **최상위** 파일)를 만든다. 승인된 5→6 전이는 검증을 통과해 후보 배포기까지 실행되지만(`BUNDLE_TRANSITION_VERIFIED … BUNDLE_DEPLOYER_START after`), 후보 키트의 `plugin_store.check`가 "overlay entries differ"류의 `ValueError`로 배포를 거절한다(`BUNDLE_DEPLOYER_EXIT 1`, `TEAM_KIT_DEPLOY_DENIED ValueError`). 프로필 쪽 덮어쓰기 폴더(`profiles/*/plugins/team-kit`)는 키트 폴더 최상위 항목 이름과 같아야 하는데, 시험이 최상위에 새 파일을 몰래 더해 이 일치가 깨졌다. 실제 서버처럼 키트가 정식 배포로 바뀌면 이 덮어쓰기 목록도 같이 바뀌므로 현실 상황이 아니다.
- 확인(읽기 전용 증거): 같은 시험 본문을 작업 트리의 임시 사본(`test_scratch_drift.py`, 추적 안 함, 확인 뒤 삭제)에서 **드리프트 파일을 `plugin-store/team-kit/lib/` 아래로만 옮겨** 실행하면 `server_like_home`·`resealed_candidate`·`policy_pins_only_the_six_members`·`rollback_source_declaration` 4개가 **모두 통과**한다(4 passed). 따라서 검증기 구현은 시험이 의도한 동작(키트 폴더가 고정값과 달라도 6경로만 같으면 승격·복귀)을 만족한다.
- 제안 수정(계획 담당 작성 시험을 바꾸는 것이므로 내가 하지 않았다): `s2-tests/test_room_bundle_transition.py`의 드리프트 파일 경로를 `plugin-store/team-kit/server-drift.txt`에서 `plugin-store/team-kit/lib/server-drift.txt`로. 이 한 줄만 바꾸면 방 묶음 30노드가 모두 통과한다.

**결함 주입(인계서 지정: P2를 키트 폴더 지문 비교로 되돌림)**: 위 임시 사본(드리프트를 `lib/`에 둔 판)으로 실행했다. `_members_match`가 고정된 키트 지문(`028a2ac0…`·`aa605348…`)도 요구하게 되돌리자 `test_server_like_home_with_kit_drift_promotes_and_reverses`가 실패했다(1 failed). 복구 뒤 검증기는 `s2a-validator.patch`와 같다. 원래 시험 파일은 위 결함과 무관하게 이미 실패하므로 이 주입은 원본 시험으로는 변별할 수 없다.

**02a(2판 기준) 사전 확인 — 후보 `393c5d0`+작업 트리 검증기로 선행 실행(정보)**: `<S2 산출물>/precheck.txt`
- 1 환경 B 클론 HEAD `ec449e95cb9bb2fb2601142c5d6c99f9c63d297a`, `git status` 0건 — 통과.
- 2 환경 B 6경로 파일 지문 = 수정된 `TRANSITION_CANDIDATE['files']` 같음. `verify_bundle(환경 B)` 기본 경로(자기 봉인) 통과(선언 `kit_sha256` = 관측 `d0a2e9c7067e237a877235f98ee76de74f637730b50c2777ee9a2591e6651f34`). 판정 통과.
- 3 환경 A 키트 관측 지문 `028a2ac0…`. 6번째 파일(CLI)이 있어서 6경로가 선행 고정과 정확히 같지는 않고, 나머지 5경로는 선행 고정과 같다(환경 A = 참조 클론에 CLI를 더한 판이라는 기존 설명과 같음, 정보).
- 4 실제 서버: 번들 5파일 존재·CLI 없음. 6경로 파일 지문이 고정 **선행**과 같다(판정). 서버 키트 폴더 관측 지문 `0e511f5e6a98cc0bc60a5977a7b6d2decdba0066a3c33dd94f516f81c89fd236`(기록만), 서버 키트 선언 `kit_sha256` 앞 8자 `ff85bdbb`. 설치 계획 차단 정보 없음(A안이 6경로만 고정하므로).
- 운영 저장소·실제 서버 무변경(운영 저장소 `git status`·HEAD 전후 동일, 서버는 읽기 전용 사본만).

**현재 상태**: `<S1 worktree>` HEAD `393c5d0` 그대로, 작업 트리에 미커밋 변경 4파일(검증기 + 개정 시험 3). 푸시·서버 변경 없음. 계획 담당이 시험 한 줄 경로를 고치거나(위 제안) 다른 방식을 정하면, 같은 작업 트리에서 방 묶음 4파일 전부 통과 확인 → 결함 주입(수정판 시험 기준) → 1커밋 → 02b~02d로 이어간다.

### S2.6 정식 방 묶음, P2 결함 주입 및 지정 범위 커밋

계획 원본과 실행 사본의 시험 3파일을 바이트 단위로 대조했다. 갱신된 전이 시험 SHA-256은 `9387bc9464b6ddcf5d3a38265b542ad462bfc3786ad17d17ce7e77dd2d3cedc7`이다. 방 묶음 4파일의 기존 정식 실행 `review-s2-rb3.log`에서 30건 통과와 종료 0을 확인했다. 같은 시험 본문으로 P2의 키트 전체 지문 제한을 임시 사본에 복구하면 `test_server_like_home_with_kit_drift_promotes_and_reverses`가 `GOOGLE_BUNDLE_TRANSITION_UNAPPROVED`로 실패한다. `v3-s2-p2-mutant.log`와 `.exit`값은 1건 실패, 종료 1이다. 격리 사본을 정리했고 원본 검증기의 지문과 작업본을 보존했다.

서버 브랜치 `hejo-server-line-20261202`에서 검증기와 시험 3파일만 `git commit --only`로 커밋했다. 커밋은 `4c9a1efe111a60cbca7525a5892a98a9caa9fadc`, 부모는 `393c5d091485b17ce2bc84e44ba3b00111debb74`이다. 작업 트리는 깨끗했다. 시험 환경 Python과 가짜 명부·금고로 커밋 전후 정적 검사 결과를 대조해 새 발견 0건을 확인했다. 처음 시스템 Python으로 호출한 정적 검사기는 종료 2였고, 동일 시험 환경에서 다시 검사했다.

02a는 해당 커밋으로 재확인했다(`v3-s2-precheck.txt`). 환경 B `ec449e95cb9bb2fb2601142c5d6c99f9c63d297a`의 깨끗한 공유 클론에서 고정 6경로와 자체 봉인이 모두 맞았다. 관측 키트 SHA-256은 `d0a2e9c7067e237a877235f98ee76de74f637730b50c2777ee9a2591e6651f34`다. 환경 A는 선행 키트에 CLI가 추가된 참조본이라 6경로 전체 비교에서 선행판과 다르다. 실제 서버는 승인된 6경로의 읽기 전용 사본만 확인했고 고정 선행판과 일치했다.

### S2.7 공식 격리 설치와 제거 경계

`install_e2e.py`는 이전 게이트 `73f31ef5c9382ef3498767f92cecf248656fd412`와 후보를 아카이브한 뒤 공식 `hejo-release`로 각각 포장했다. 격리 홈의 실제 설치·전이 진입점을 사용했으며 설치기의 Tailscale 조회만 대역으로 바꿨다. 준비 과정에서 기존 시험의 가짜 프로필 설정을 같은 값의 블록 YAML로 만들고, 이전 설치 영수증을 만든 후 가짜 Google 연결 상태를 추가해 이미 전환된 서버를 재현했다.

| 단계 | 종료와 관측 |
|---|---|
| E1 기존 문 설치·검사 | 0. 링크·설치 영수증에서 이전 게이트 커밋 일치 |
| E2 후보 문 갱신·검사 | 0. 링크·영수증의 릴리스 변경, 모든 홈 설정 바이트 보존 |
| E3 승인 키트 5→6·검사 | 0. 고정 6경로 및 환경 B 키트 지문 일치 |
| E4 키트 먼저 6→5, 이전 문 복원·검사 | 모두 0. CLI 부재 복원, 링크·영수증이 이전 릴리스를 가리킴 |
| E5 전환된 홈에서 후보 문 재설치 후 제거 | 재설치 0, 제거 1. `GOOGLE_COMPAT_REMOVAL_DENIED`, 전체 격리 홈 지문 동일 |
| E5 Google 전환 기록 없는 별도 격리 홈 | E1~E5 모두 0. 문 연결 해제, 설치 전 설정 바이트 복원, 제거 영수증 남음 |

E1~E4의 사장 칸 지문은 변하지 않았다. 제거가 거부된 전환 홈에는 가짜 Google 연결 프로필이 들어 있으며 기존 설치기의 호환 정책은 설치 전 문 링크가 없던 이 홈의 제거를 막는다. 이 결과는 02d가 같은 전환 홈에서 성공적 제거를 요구하는 조건과 어긋난다. 제거 정책과 전환 기록을 유지한 채 별도 비전환 홈에서 성공 경로를 검증했다. 계획 담당이 두 조건의 수락 여부를 결정해야 한다. 실제 서버 링크·루트 설정 메타데이터·공용 릴리스 목록의 전후 비교는 두 실행에서 각각 일치했다. 실행 로그는 `v3-s2-install-e2e.log`와 `v3-s2-install-unconverted.log`에 있으며 새 스크립트는 만료 대기를 만들지 않는다.

### S2.8 02b 전체 회귀와 02c 변형 판정

후보 `4c9a1efe111a60cbca7525a5892a98a9caa9fadc`에서 S1의 격리 러너와 25개 시간 제약 목록으로 `pytest gate/tests tests/acceptance`를 환경 A·B에서 각각 실행했다. 두 환경 모두 수집 1,549건 = 결과 1,524건 + 계획 제외 25건이다. 각각 1,508건 통과·16건 실패로 pytest 종료 1이다. 두 비통과 `(노드, 유형)` 목록이 모두 S1의 `B_OPS`와 바이트 단위로 같다. 수집 오류·결과 누락과 방 묶음·사진 시험의 건너뜀은 0이다. `v3-s2-full-{a,b}.cmd`·`.exit`·`.summary.txt`·`.nonpass.tsv`, `v3-s2-audit.log`에 기록했다. 환경 B의 기준선 가설과 실측이 일치한다.

02c 승인 변형의 SHA-256 `5c1025cf036b1cf7e93d0e7121af33d38502a92a06ff2afb623618b1e5806e67`을 확인하고 후보의 임시 공유 클론에 바이트 그대로 넣었다. 두 환경 모두 `test_google_bundle.py`가 원판 비통과 7건에서 변형 비통과 1건으로 줄었으며 새 비통과는 없다. 변형은 각각 38건 통과·1건 실패로 종료 1이다. 감소한 6건 중 원판 실패 문구에 `roles`가 없는 건은 기본 적용·복원 1건과 파일·오버레이 복구 2건이다. 사전 조건 ①·②는 충족했고 ③은 충족하지 않아 변형을 채택하지 않았다. 후보 커밋에는 변형 파일이 없으며 현 커밋의 A·B 회귀 증거가 적용된다. 각 명령·종료값·원판 오류 문자열 대조는 `v3-s2-access-{a,b}.*`와 `v3-s2-access-verdict.log`에 있다.

### S2.9 독립 검토 인계 및 실제 적용 조건

판단 상태는 부분 완료다. 02A, 02a, 02b, 02c, 격리 E1~E4와 02e를 확인했다. E5의 전환 홈 거부와 비전환 홈 성공을 기존 호환 계약에 맞게 수락 문서에 분리할지 계획 담당의 판정이 필요하다. 후보·검증 증거·E5 불일치는 S2 독립 검토에 함께 넘긴다. 도달한 증거는 공식 격리 설치와 노드별 실제 시험 결과다. 실제 서버 적용·라이브 턴 확인·앱 릴리스는 별도의 운영 승인 이후 단계다.

서버 설치 인계의 검증 조합은 후보 gate `4c9a1efe111a60cbca7525a5892a98a9caa9fadc`와 운영 키트 커밋 `ec449e95cb9bb2fb2601142c5d6c99f9c63d297a`(SHA-256 `d0a2e9c7067e237a877235f98ee76de74f637730b50c2777ee9a2591e6651f34`)이다. 실제 적용 승인 전에 현재 서버 링크와 이전 gate `73f31ef5c9382ef3498767f92cecf248656fd412`, 현재 설치 영수증, 서버에서 관측한 키트와 6경로의 복원점을 명시한다. 격리 검증의 복원 순서는 신판 검증기로 키트를 먼저 6→5로 되돌린 뒤 이전 릴리스를 다시 설치하고 `--check`로 링크·영수증·CLI 부재를 확인하는 순서다. 실제 서버에서 키트 폴더는 참조 선행본과 다르므로 승인 뒤 확보한 해당 서버의 정확한 복원본을 쓰고, 승인 전 복원점 유효성을 확인한다. 서버 검증 후 실제 턴 두 번 승인·읽기·원 스레드 보고 1건·회수를 확인하고 기존 앱 릴리스 절차로 넘긴다.

산출물은 S2 디렉터리의 `v3-s2-evidence.sha256`에 고정했다. 독립 검토 질문 Q1~Q6은 기존 인계서와 같다. 문·키트·앱의 운영 쓰기와 푸시는 수행하지 않았다.

### S2.10 E5 두 조건의 정식 단언과 재검증

원 작업 판정서의 설계 보완에 따라 02d E5를 전환 홈과 비전환 홈으로 구분했다. 후보는 `4c9a1efe111a60cbca7525a5892a98a9caa9fadc`, 운영 키트는 `ec449e95cb9bb2fb2601142c5d6c99f9c63d297a`다. 검증기는 기존 제품 그대로다. 격리 시험 드라이버는 실제 설치 영수증의 이전 링크 부재와 루트·두 프로필 문 링크를 제거 전에 확인한다. 전환 홈은 정확한 거부 코드를 포함한 실제 제거 종료 1과 루트 모드·하위 항목의 바이트·모드·링크를 포함한 전체 홈 상태 일치를 각각 단언한다. 비전환 홈은 실제 제거 종료 0, 문 링크 3개 해제, 설치 전 설정 바이트 전체 복원, 제거 영수증 상태, 명부·금고·공방·기기·짝 기록 등 사장 칸 보존을 각각 단언한다.

`install_e2e.py --e5-only`와 `install_e2e.py --e5-only --unconverted-control`만 실행했다. 이전 문 설치는 E5의 상태를 만드는 준비 단계이며 E2~E4의 검증은 반복하지 않았다. 각 드라이버는 종료 0이었다. 전환 홈의 제거는 종료 1, `GOOGLE_COMPAT_REMOVAL_DENIED`, 전체 홈 SHA-256 `5d14018360a2839eb7fff0ee36e8f6976b9657c255122ea1f8d12f09e4630c32` 불변이었다. 비전환 홈의 제거는 종료 0이며 문 링크 3개 해제, 설정·영수증·사장 칸 보존을 확인했다. 두 실행 모두 실제 서버의 문 링크·루트 설정 메타데이터·공용 릴리스 목록이 전후 일치했다.

산출물 `v3-s2-evidence.sha256`에 갱신 드라이버와 E5 두 사례의 명령·종료값·로그·서버 메타데이터 비교 자료를 고정했다. 기존 S2 결과와 함께 `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976..4c9a1efe111a60cbca7525a5892a98a9caa9fadc`를 비참여 검토자의 Q1~Q6에 인계한다. 독립 판정 이후 운영 적용 승인 및 앱 릴리스 절차를 이어간다.

### S2.11 독립 검토 Q2·Q5 보완

서버 수정 커밋은 `9047ebce794461bd7ef40fbb17fd6f1cf674a053`이고 부모는 `4c9a1efe111a60cbca7525a5892a98a9caa9fadc`다. 운영 키트 `ec449e95cb9bb2fb2601142c5d6c99f9c63d297a`와 이전 문 `73f31ef5c9382ef3498767f92cecf248656fd412`를 유지한다.

**Q2 손잡이 등록·무효화.** `gate/connection_manager.py`는 프로필·연결별 계정 요청 순서를 최신 문서 조회 전에 기록한다. 새 요청의 동작·매개변수가 확인됐을 때 이전 손잡이를 무효화하고 마지막 수락 순서를 갱신한다. 이전 요청이 문서 조회를 늦게 마치면 키트에 전달하지 않는다. 키트가 이전 연결 결과를 늦게 반환하면 문 손잡이를 등록하거나 키트 작업 ID를 반환하지 않는다. 승인된 연결 해제도 동일한 경계에서 이전 등록을 무효화한다. 같은 키의 진행 중 요청이 모두 끝나면 순서 정보를 정리한다. 다른 연결은 별도로 유지된다.

수정 전 순서 제어 시험 네 건은 모두 실패했다(`v3-s2-q2-before.log`, pytest 종료 1). 최종 회귀는 `test_google_disconnect.py`, `gate/tests/test_connections.py`, `test_conn_manage.py`를 실행해 66건 통과, 계획 제외 1건, pytest 종료 0이었다(`v3-s2-q2-fixed.{cmd,log,exit}`). 수정 후 다섯 순서 시험은 늦은 연결 응답, 늦은 문서 조회, 늦은 해제를 다룬다. 중간 실행에서 일반 연결 동작의 기존 실행 함수 대역에 새 인자를 전달해 격리 시험이 대기한 문제는 해당 계정 동작에만 인자를 전달하도록 바로잡았다. 전체 A·B 회귀는 이전 설치 변경의 증거로 유지하며 여기서는 변경 경로를 재검증했다.

**Q5 중단·재개.** `handoff-s2.md` 02d E4에 복원본·릴리스·문 링크·영수증의 사전 대조, 중단 상태 식별, 재개 조건과 완료 검사를 적었다. 격리 드라이버 `install_e2e.py --rollback-resume --gate-commit 9047ebce794461bd7ef40fbb17fd6f1cf674a053`는 승인 동반물 6개는 같고 키트 내용은 달라진 선행 홈을 만들었다. 원래 키트와 선언을 독립 목록으로 고정한 복원본을 만들고, 복원본 변조와 키트 복원 전 재개를 각각 종료 1로 거부하며 홈 지문이 같음을 확인했다. 키트 복원은 종료 0이었고 별도 복원 프로세스는 문 설치 직전 종료 73으로 중단했다. 후보 문 링크와 후보 영수증, 복원된 선행 키트를 검증한 새 프로세스는 이전 문 설치만 재개했다. 재개와 공식 `--check`는 종료 0, 세 문 링크와 영수증은 이전 릴리스와 일치했다. 키트 지문과 6경로는 복원본과 일치했고 CLI는 없었으며 사장 칸과 설정 바이트를 보존했다. 전체 드라이버 종료 0과 실제 서버 관측값의 전후 일치는 `v3-s2-q5.{cmd,log,exit,real-before,real-after}`에 있다. 실제 서버 쓰기와 만료 대기는 없었다.

S2 이전 증거의 드라이버는 `install_e2e-before-q5.py`에 원래 SHA-256으로 보존했다. 갱신 목록 `v3-s2-evidence.sha256`에서 이전 자료와 이번 보완을 확인한다. 후보 수락과 운영 적용은 비참여 `gpt-6.1-terra` high의 Q2·Q5 변경 범위 재판정 및 기존 운영 승인 이후에 진행한다.

## APP · hejo 0.2.14 공개 통합 후보(가운데 창 두 작업 + 버전)

작업 ID `397bab66-cec6-48ee-8481-1c624fe3a19e` · 인계서 `handoff-app.md` 2판 · 구현·자체 시험 담당 보고. 경로는 자리표시자(`<릴리스 작업본>`·`<S0 산출물>`)만 쓴다. **멈춰야 하는 결과가 하나 있다: 앱 시험 `AT-SV-27`·`AT-PF-18`이 버전 0.2.13/15를 하드코딩하고 있어 P 그대로는 AC-04d가 실패한다(APP.4).** 푸시·`publish`는 하지 않았다.

### APP.0 결과 한눈에

| AC | 결과 |
|---|---|
| 04a 이식 | 충족(충돌 1덩어리 정리, 제품 줄 추가 없음, 시험 파일 이름 충돌 1건은 별도 파일로 처리 — APP.1) |
| 04b 버전·단언 | `Info.plist` 0.2.14/16, `test_ship.py` 218행 변경 완료. **앱 Swift 시험 2곳의 버전 단언은 범위 밖이라 두지 않았다 → AC-04d 앱 시험 실패(APP.4)** |
| 04c 공개 문서 | 충족(`HEJO-DRAWER-CARD.md` 신규, `hejo-thread-status.md`에 해당 절만 추가) |
| 04d 회귀 | pytest 충족(E_PUB 4쌍 차이 0), 빌드 종료 0, `scan_private` 차이 0, **앱 시험은 P 그대로는 실패, 두 단언만 바꾼 임시 작업 트리에서 전부 통과(종료 0)** |
| 04e 스냅샷·서명 | P·`prepare` 종료 0(아래 값). 앱 시험 단언을 고치면 P와 ZIP이 바뀌므로 다시 만들어야 한다 |

### APP.1 이식(AC-04a)

- `refs/heads/public`: `f85f2056cbfd05a9d964cb71bcac4a73810e9436` → `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`(`git update-ref`, 이전 값을 지정해 옮김). 이전 값 기록: `f85f205…`.
- `<릴리스 작업본>`: `git worktree add -b hejo-release-0.2.14-src … c0fda0d`. 커밋(묶음별):

| 커밋 | 내용 |
|---|---|
| `29818c2` | 737adde cherry-pick(가운데 창 카드 높이·선택 테두리) |
| `685e559` | 96a54d1 cherry-pick(세로 막대·"━ n개 남음" 정렬) |
| `b4937da` | edb7b1c의 시험 쪽 추가분(연속 승인 높이) |
| `99fe913` | 앱 버전 0.2.14/16, `test_ship.py` 단언 |
| `e722e1c` | `HEJO-DRAWER-CARD.md`, 현재 명세 절 |

- 충돌 정리 덩어리(전부): ① 737adde cherry-pick의 `app/scripts/test.sh` — c0fda0d의 `HistoryTransport`·`HistoryQuestionOpinionFixture` 블록과 737adde의 `--drawer-card` 블록이 같은 자리에서 충돌했다. **c0fda0d 블록을 그대로 두고 737adde 블록을 그 뒤에 이어 붙였다**(양쪽 모두 보존). 96a54d1은 충돌 없이 적용됐다.
- **`TodoDrawerView.swift` 차이 보고**: `git diff 96a54d1 HEAD -- app/Sources/TodoDrawerView.swift`는 c0fda0d 쪽 변경만 담는다(역사 갱신 표시 `refreshMark`·`setHistoryUpdating` 제거 3곳, 의견 편집 시 `commentFocus`·`onCancel` 추가). 737adde·96a54d1 쪽 줄은 그대로 있다. edb7b1c의 제품 변경 3곳(`stack=TodoDrawerList()`, "자연 높이만" 줄, `TodoDrawerList`의 `isFlipped`)은 이식 결과에 이미 모두 들어 있어(`grep`으로 확인) 737adde 판이 edb7b1c의 높이 수정을 담는다. edb7b1c가 더 담은 제품 줄은 없다 → 멈춤 조건에 해당하지 않는다.
- **시험 쪽 추가분 처리(인계서 문구와 다른 점)**: edb7b1c의 `DrawerCardTests.swift`는 737adde의 같은 이름 파일과 **다른 구현**(200줄 대 549줄, 둘 다 진입 함수 이름이 `drawerCardTests`)이라 한 파일에 합칠 수 없었다. 그래서 edb7b1c 쪽을 `app/Tests/DrawerApprovalHeightTests.swift`로 두고 진입 함수만 `drawerApprovalHeightTests`로 바꿨다(이름 변경 한 곳 외 바이트 동일). `TestMain.swift`는 `args.count == 5 && args[1] == "--drawer-card"`를 이 함수에 연결(기존 `args.count == 3` 분기는 737adde의 `drawerCardTests`로 유지), `result_done_fixture.py`는 edb7b1c 패치를 그대로 적용(`drawer-card` 모드·`drawer_notices`), `test.sh`는 `result_done_fixture.py … drawer-card` 한 줄을 맨 끝에 추가했다. 이것은 인계서가 말한 "DrawerCardTests.swift의 연속 승인 사례" 합치기를 이름 충돌 때문에 별도 파일로 바꾼 것이다.

### APP.2 버전·문서(AC-04b·04c)

- `app/Resources/Info.plist`: `CFBundleShortVersionString` 0.2.13 → 0.2.14, `CFBundleVersion` 15 → 16. `tests/acceptance/test_ship.py` 218행: `'0.2.14'`·`'16'`.
- `tests/acceptance/HEJO-DRAWER-CARD.md`: 계획 담당 폴더 main 작업 트리의 판(AT-DW-01 연속 승인 행 포함)을 공개 후보에 새로 넣었다(공개에는 없던 파일).
- `docs/spec/current/hejo-thread-status.md`: 계획 담당 판에서 "가운데 창 카드 높이·선택·막대 (HEJO-DRAWER-CARD)" 절만 뽑아 공개 판에 더했다(7줄 + 빈 줄). 계획 담당 판은 공개의 `질문별 의견 (HEJO-QUESTION-OPINION)` 절이 없는 뒤처진 판이라 통째로 덮지 않고 공개 판에 그 절만 끼웠다. 위치는 `가이드북 단계의 결정 요청` 뒤, `질문별 의견` 앞. 삭제된 줄 0.
- 두 파일 모두 `scan_private` 신규 0, 절대 경로·이메일 패턴 0.

### APP.3 스냅샷 P(AC-04e)

- `install/hejo-publish`(`HEJO_PYTHON`=Hermes 시험 venv, 개인값 검사 통과) → **P = `f686dc385a5fd96fe2b87933fb2c46c57db4641b`**, 부모 `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976` 하나, 트리 `427313fd2f1cf5eb2d8e2da859ee4c4f9a680f35`(작업 브랜치 HEAD `e722e1c`의 트리와 같음), 메시지 `hejo 0.2.14`, 작성자는 noreply. `refs/heads/public` = P. `git checkout --detach P` 뒤 `git status --untracked-files=all` 0건.
- `git merge-base --is-ancestor github/main P` 성공(`github/main` = `c0fda0d…`, 빨리 감기).
- 푸시 대상(승인은 화면에서): `{repository: <릴리스 작업본>, remote: github, branch: main, commit: f686dc385a5fd96fe2b87933fb2c46c57db4641b}`.
- **`install/hejo-ship prepare`(P, 깨끗한 트리에서 `build.sh` 다시 빌드 뒤 실행)**: 종료 0(`<릴리스 작업본>/.build/ship-0.2.14/prepared.json`). `BuildInfo.json` = `{"dirty": false, "tree": "427313fd…"}`.

  | 항목 | 값 |
  |---|---|
  | 버전·빌드 | 0.2.14 / 16 |
  | ZIP | `hejo-0.2.14-arm64.zip`, 7,300,279바이트 |
  | SHA-256 | `4874fccd2984c6bea51c02977e9871f6ebd4e3b61173f68a7c758584ef2e1363` |
  | 서명 | `BuFq4ZyucyZ7Pf2Wh8LABkRw12Gr1B84avLV8BDOls995cSSRcpb3R8lsDA7HxgtEjBCQ34Cbq9N68DWV+ekCw==` |
  | 공개 키 | `a829ivqwkswdmv9OZ9oGMIq1D4jV6aRRT9BSCGgG9WA=` |
  | `prepared.json` commit·tree | `f686dc38…`·`427313fd…` |

  appcast는 `prepare`가 만들지 않는다(`publish` 단계). 서명 인증서는 이 Mac의 기존 인증서(`HEJO_SIGNING_IDENTITY`로 지정)를 썼다.
- 이 ZIP·`prepared.json`은 **APP.4의 단언 수정 여부에 따라 대체될 수 있다.** 단언을 고치면 P가 바뀌어 위 값은 무효가 된다(다시 `public`을 `c0fda0d`로 되돌려 새 P를 만들어야 함).

### APP.4 회귀(AC-04d)와 멈춤 사유

도구: S0 격리 실행기를 `<릴리스 작업본>/.build/app-reg/`에 복사(참조 운영 클론 `cp -a` 사본, 시간 제약 25노드 deselect). **환경 주의**: S0·S1 때 쓰던 Hermes 실행 환경 폴더가 바뀌어(설치 식별자 아래 환경 id 교체, 이전 `8369aa54…`는 없어졌고 현재 `6914a154…`) 처음 실행에서 `hermes_cli`를 못 찾았다. 새 환경의 `workspace`를 `PYTHONPATH`로 바꿔 다시 했다(읽기 전용 사용).

- **pytest `gate/tests tests/acceptance`(P)**: 수집 1226 = 결과 1201(passed 1197, failed 4) + 시간 제약 25. 완전성 등식 성립, 수집 오류·결과 없음 0, XML 불일치 0, 종료 1(실패 4건 때문). **비통과 (노드, 유형) 집합이 E_PUB 4쌍과 정확히 같다**(차이 0): `test_native_labels_outcome_and_repeat_are_idempotent`, `test_real_gateway_progress`, `test_at_hf_22`, `test_at_sm_10_11_12_actual_gateway_scheduler`. 사전 확인·원본 클론 지문 전후 동일.
- **`bash app/scripts/build.sh` 종료 0**(서명 `AIpet Local Development`, Sparkle은 0.2.13 작업본의 고정 지문 압축 파일을 복사해 오프라인 검증).
- **`scan_private`**: c0fda0d와 P 출력(각 180줄) 정렬 diff 0.
- **`bash app/scripts/test.sh`(P 그대로) → 종료 1, 앱 시험 `APP_TEST_FAILED assertion("AT-SV-27 version 0.2.13 build 15")`**. 원인: `app/Tests/ShelfTests.swift:215`와 `app/Tests/PictureCropTests.swift:176`이 `CFBundleShortVersionString == "0.2.13"`·`CFBundleVersion == "15"`를 단언한다. 0.2.13 릴리스(`4366112`)도 이 두 파일을 같은 릴리스에서 바꿔 두었다. 이 단언 두 줄은 인계서 AC-04b가 말한 `test_ship.py` 218행과 같은 종류(앱 버전 단언)지만 인계서 목록에 없고 "범위 밖의 제품·시험 변경 금지"라 **수정하지 않고 멈췄다.**
- 그 뒤 **두 줄만 `"0.2.14"`·`"16"`으로 바꾼 임시 작업 트리**(패치 `<릴리스 작업본>/.build/app-reg/scratch-version-tests.patch`, 커밋하지 않고 작업 트리를 `git checkout`으로 되돌림)에서 `test.sh`를 끝까지 돌렸다: **종료 0, `AT-DW SUMMARY 13/13 PASS`, `AT-DW-01 (연속 승인) PASS`**(edb7b1c 시험, `result_done_fixture.py drawer-card`), `AT-DW-03` 등 포함 `APP_TEST_OK`. `--wait-jitter`도 통과(종료 0이라 기존 환경 실패 1건 허용은 필요하지 않았다). 이 실행에는 시험 환경 두 가지를 맞췄다: ① 임시 폴더를 짧은 경로(`/tmp/hjs0.*`, 소켓 경로 한도)와 `PYTEST_ADDOPTS=--basetemp` 짧은 경로로 지정하지 않으면 `owner_profile_transport_app.py`의 4개가 `adapter.connect()` 실패로 죽는다(S0에서 이미 기록된 긴 임시 경로 문제와 같다. 제품 결함 아님). ② 같은 이유로 처음 두 시도(긴 임시 경로)는 이 환경 실패로 종료 1이었다(`app-test-2-longtmp.log`·`app-test-3-shorttmp.log`).
- 화면 시험 중 `AT-DW-08`·`AT-DW-14`의 픽셀·정렬 기준 비교는 기준 폴더(`HEJO_DW_BASELINE_DIR`·`HEJO_DW_RAIL_BASELINE_DIR`)가 없어 "pixel comparison skipped"로 넘어갔다([미실행]: 기준 영상이 이 작업본에 없음. 같은 항목의 단언 자체는 PASS).

### APP.5 계획 담당이 정할 것

1. **앱 시험 버전 단언 2줄(`ShelfTests.swift:215`, `PictureCropTests.swift:176`)을 이 릴리스의 범위로 넣을지.** 넣으면 지금 P·ZIP·서명이 바뀐다. 절차: 작업 브랜치에 한 커밋 더 → `refs/heads/public`을 `c0fda0d`로 되돌림 → `hejo-publish` → 새 P → `build.sh` → `test.sh`(짧은 임시 경로) → `prepare`. 두 줄 외 변경은 없고, 위 임시 실행으로 전체 통과를 이미 확인했다. 넣지 않으면 AC-04d 앱 시험 실패는 해소되지 않는다.
2. 서버 작업본의 같은 이름 후보(S2.13의 `app-release-source/`, ZIP `hejo-0.2.14-arm64.zip`)와 이 P는 서로 다른 후보다(이 P는 가운데 창 두 작업을 포함). 어느 쪽을 `publish`할지는 인계서대로 이 P 쪽이지만, 다른 세션의 앱 시험 결과가 어떻게 버전 단언을 통과했는지는 이 대화에서 확인하지 않았다.
3. `DrawerApprovalHeightTests.swift` 별도 파일 처리(APP.1)가 마음에 들지 않으면 edb7b1c의 연속 승인 사례를 737adde의 `DWRig`로 옮겨 쓰는 설계가 필요하다(내가 하지 않았다).

### APP.6 무변경 확인

푸시·`hejo-ship publish`·`b7e3b904` 푸시 없음. 서버·`<HOME>`·공용 릴리스·게이트웨이 변경 없음. 다른 세션의 증거·미커밋 문서(같은 `impl-report.md`에 있던 다른 세션의 미커밋 S2.12·S2.13 절 포함)는 건드리지 않았다. 이 보고서 절만 커밋했다. `/tmp/hjs0.*` 임시 폴더 0개.

### APP.7 3판(AC-04f): 앱 시험 버전 단언 반영과 새 P′

`handoff-app.md` 3판 7절대로 앱 시험 버전 단언을 고치고 공개 후보를 다시 만들었다. 푸시·`hejo-ship publish`는 하지 않았다. 경로는 자리표시자(`<릴리스 작업본>`)만 쓴다.

- **커밋 `b01c5c7`**(`hejo-release-0.2.14-src`, 한 커밋): `app/Tests/ShelfTests.swift:215`, `app/Tests/PictureCropTests.swift:176`의 `"0.2.13"`·`"15"` 단언과 메시지를 `0.2.14`·`16`으로, `PictureCropTests.swift:174` 주석을 `0.2.14 (build 16, AT-SV-27)`로 바꿨다(3줄 변경, 그 밖의 변경 없음). 확인: `grep -rn "0\.2\.13" app/Tests` 0건.
- **`refs/heads/public` 되돌림**: `git update-ref refs/heads/public c0fda0d46f90d7e5654302b4a7e88c1e96d4c976 f686dc385a5fd96fe2b87933fb2c46c57db4641b` 종료 0(이전 P `f686dc385a5fd96fe2b87933fb2c46c57db4641b`).
- **새 P′ = `3eb97e1d7f3980b4394d034ebd287a610376fd9c`**(`install/hejo-publish`, 메시지 `hejo 0.2.14`, 작성자 noreply)
  - 부모: `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976` 하나
  - 트리: `921c6893727ae9f4862eec540acd577cb3fd84f5` = 작업 브랜치 HEAD(`b01c5c7`)의 트리와 같음
  - `refs/heads/public` = P′, `git checkout --detach P′` 뒤 `git status --untracked-files=all` 0건
  - `git merge-base --is-ancestor github/main P′` 성공(`github/main` = `c0fda0d…`, 빨리 감기)
- **이전 P와의 차이**: `git diff --stat f686dc3 P′` = `app/Tests/PictureCropTests.swift | 4 ++--`, `app/Tests/ShelfTests.swift | 2 +-`, 파일 2개·3줄 추가·3줄 삭제뿐이다. 그러므로 pytest 전체는 다시 돌리지 않았다(APP.4의 P 결과 승계: E_PUB 4쌍 차이 0).
- **P′ 회귀**(로그 `<릴리스 작업본>/.build/ship-logs-0.2.14/`):
  - `build.sh` 종료 0(`build.exit`, `build.log`)
  - `scan_private` 종료 0, 출력 180줄이 c0fda0d(S1 산출물 `scan-c0fda0d.txt`)와 정렬 diff 0(`scan-P2.txt`)
  - `test.sh`(`TMPDIR`=`/tmp/hjs0.*` 짧은 임시 경로, `PYTEST_ADDOPTS=--basetemp=<짧은 임시>`, Hermes 환경 `6914a154…`) **종료 0**(`test.exit`, `test.log`): `AT-DW SUMMARY 13/13 PASS`, `AT-DW-01 (연속 승인) PASS`, 마지막 `APP_TEST_OK`. `AT-DW-08`·`AT-DW-14`의 기준 영상 비교는 기준 폴더가 없어 건너뜀(APP.4와 같은 [미실행], 단언은 PASS). 임시 폴더 `/tmp/hjs0.*` 0개.
  - 이 실행은 임시 작업 트리 없이 P′ 그대로다(`git status` 0건).
- **`hejo-ship prepare`**: 기존 `.build/ship-0.2.14`는 `.build/ship-0.2.14-f686dc3`로, 기존 로그 폴더는 `.build/ship-logs-0.2.14-f686dc3`로 이름을 바꿔 보존했다. P′ 깨끗한 트리(`status-before-prepare.txt` 0줄)에서 `build.sh` 직후 `hejo-ship prepare --output .build/ship-0.2.14` **종료 0**(`prepare.log`, `prepare.exit`). `BuildInfo.json` = `{"dirty": false, "tree": "921c6893…"}`.

  | 항목 | 값 |
  |---|---|
  | `prepared.json` commit·tree | `3eb97e1d7f3980b4394d034ebd287a610376fd9c`·`921c6893727ae9f4862eec540acd577cb3fd84f5` |
  | 버전·빌드 | 0.2.14 / 16 |
  | ZIP | `hejo-0.2.14-arm64.zip`, 7,300,289바이트 |
  | SHA-256 | `fff4a438d305c4bb7ab069c1061f00e47e4ccf45a8f87063f0f24be098950b3d` |
  | 서명 | `4s5ZAycJbk7JEDu6gPfPVU3EoMP+fO+IGSVeV1SSRwmT9t7LLhRDvH2bckTWn0lqPyDOoj3DebQ5LbmCMWWOCg==` |
  | 공개 키 | `a829ivqwkswdmv9OZ9oGMIq1D4jV6aRRT9BSCGgG9WA=` |

  appcast는 `publish` 단계에서 만들어진다. 이전 P의 ZIP(`4874fccd…`)과 서명은 대체됐다(보존 폴더에 남음).
- **푸시대상(승인은 화면에서)**: `{repository: <릴리스 작업본>(이 저장소의 worktree `hejo-release-0.2.14`, 브랜치 `hejo-release-0.2.14-src` 아님: 공개 후보 ref `refs/heads/public`), remote: github, branch: main, commit: 3eb97e1d7f3980b4394d034ebd287a610376fd9c}`. 대상 커밋이 이미 원격에 있는지: `github/main` = `c0fda0d…`, P′의 조상이므로 아직 반영되지 않았다.
- **무변경**: 푸시·`publish`·`b7e3b904` 푸시·서버·`<HOME>`·다른 세션 증거 없음. 같은 파일의 다른 세션 미커밋 절은 건드리지 않았다.

## W1 · hejo 0.2.15 공개 후보(구글 해제 의미 전송 외 5건 + 버전)

작성: 구현 담당 · 2026-12-02 · 인계 `handoff-w1.md` 1판 · 작업본 `<W1 작업본>`(브랜치 `hejo-followups-public-20261202`, 시작 `3eb97e1`) · 산출물 `<W1 작업본>/.build/w1/`(추적 안 함)

### W1.1 결과 요약

| AC | 커밋 | 결과 |
|---|---|---|
| a 구글 해제 의미 전송 | `6fb8ed0` | 행이 선언한 `disconnect_mode`(아는 값 `forget_account`)를 확인 문구·프레임 `values`·`reauth:true`로 보낸다. 모르는 값은 프레임 0개와 "앱을 최신 판으로 업데이트한 뒤 해제할 수 있어요." 선언이 없으면 문구·프레임 바이트 그대로(`values` 키 없음). 행 id를 고정하지 않는다. Swift 시험(실제 `perform("account_disconnect")` 경로)과 루프백 시험 통과 |
| b 붙여넣은 방 사진 자르기 창 | `0f14d46` | `RoomSettingsActions`가 `PictureCropDialog.choose(image:)`를 쓴다. 취소 0건 업로드, 확인은 고른 자르기의 PNG를 `changePicture(kind:"room")` 1회. 공개 명세 `hejo-room-workspace.md` 문장 수정 |
| c 방 요청 쓰기를 기록 경로로 | `cfa83a0` | 쓰기 2곳을 어댑터의 쓰기 본문으로 보낸다(W1.3). 기록 잠금 중 0건·반쪽 상태 없음·시작 전달 없음·턴 표지 정리, 디스코드 미러 적용, 디스코드 클릭은 `button_expired` 유지 |
| d CLI 부재 시 미실행 | `149c6c5` | `RoomRequestService._run`이 호출마다 `isfile`+`os.access(X_OK)`를 확인한다. 기억하지 않는다. 없으면 프로세스 0개, 나중에 설치하면 재시작 없이 다음 글부터 1회 |
| e 첫 message 행 색인 | `76e6cd1` | `Journal.first_message(msg_id)`(메모리 색인). 클릭 훅과 로컬 PATCH가 사용. 고침·삭제·다른 방·중복 행이 섞인 기록장에서 모든 id가 선형 탐색과 같은 행 |
| f 버전 0.2.15(17) | `11804e5` | `Info.plist`, `test_ship.py:218`, `ShelfTests.swift:215`, `PictureCropTests.swift:174·176` |

### W1.2 AC-W1-a 세부

- 변경: `ConnectionModels.swift`(`disconnect_mode` 필드, `knownDisconnectModes`), `ConnectionsWindow.swift`(`perform`). 확인 문구는 `"\(직원 이름)의 \(행 이름) 계정 연결·이메일·전용 인증 정보를 지웁니다. 다른 직원과 회사 연결은 유지합니다. 다음 연결에서 계정을 다시 선택해 주세요."`. `app_disconnect`·`account_disconnect` 두 동사에 같은 규칙을 적용했다.
- Swift 시험(`disconnectModeTests`, `AC-W1-a PASS`): 선언 알려짐 → 문구 전체·`values == {"disconnect_mode":"forget_account"}`·`reauth true`·확인 1·재인증 1; 모르는 값 → 프레임·확인·재인증 0, 알림; 선언 없음 → 이전 문구, 프레임 키가 `v,type,profile,connection,action,reauth`뿐; 확인 취소 → 프레임 0.
- 루프백 시험 `app/Tests/disconnect_mode_loopback.py`: 앱이 실제로 만든 프레임(`app-tests --disconnect-mode-frames <경로>`가 쓴 JSON)을 클라이언트 프레임 규격으로 검증한 뒤 임시 홈의 가짜 키트(`bin/hermes-connections`)를 둔 문으로 처리한다.
  - 공개 문(이 저장소): 선언 프레임 `done`(키트 인자에 의미 인자 없음), 구판 프레임 `done`. 공개 문이 새 프레임을 거절하지 않는다(멈춤 조건 미발생).
  - 서버 줄 문(`9047ebc`, `HEJO_SERVER_LINE_GATE`로 경로 지정): 선언 프레임 `done`이고 키트 인자에 `--disconnect-mode forget_account`, 0.2.14 프레임(값 없음)은 `UPDATE_REQUIRED`이고 키트 호출 0.
  - `app/scripts/test.sh` 끝에 연결했다. 공개 문 검사는 항상, 서버 줄 검사는 `HEJO_SERVER_LINE_GATE`가 있을 때만 돈다.
- 참고: 공개 문의 `public()`은 `disconnect_mode`를 앱에 투영하지 않는다(`PUBLIC_KEYS`에 없음). 그래서 공개 문만 쓰는 공항에서는 앱이 선언을 못 보고 구판 프레임을 보낸다. 서버 줄 문(투영 포함)과 짝일 때만 새 프레임이 나간다. 이 비대칭은 "서버 층은 공개에서 제외" 결정의 결과이며 이 작업에서 고치지 않았다.

### W1.3 AC-W1-c: 방 요청 흐름이 기록장에 쓰는 곳(목록)과 방식

`gate/room_request_flow.py`에서 기록장에 직접 쓰던 곳은 정확히 2곳이었다(`journal.append` + `server.broadcast`).

| 곳 | 하는 일 | 전 | 후 |
|---|---|---|---|
| `_write` (436행 부근) | 요청의 질문·보고 message, 상태 state | `journal.append`+`broadcast` | `adapter.record_held` |
| `_close_workshop_choice` (551행 부근) | 공방 선택 질문 닫기 state | 같음 | `adapter.record_held` |

- 두 곳의 호출자는 모두 `adapter._publish_lock`을 잡은 채 "확인 뒤 쓰기"를 한다(`_live`·`_latest`·`_unchanged` 확인과 쓰기가 한 덩어리). `_record`는 같은 잠금을 다시 잡는 비재진입 `asyncio.Lock`이라 그대로 부르면 교착한다. 그래서 `_record`의 본문을 `_write_record`로 떼어 `_record`(잠금 + 본문 + 잠금 밖 디스코드 통지)와 새 `record_held`(잠금을 이미 가진 호출자용: 본문 + 디스코드 통지)가 같은 본문을 쓰게 했다. 본문이 하나라 두 경로가 갈라질 수 없다. 인계서의 "`_record`로"를 이 형태로 해석했다(판단 1).
- 본문이 해 주는 일: 기록 잠금·직원 정리 중 거부(`agent_retired`), 삭제된 방·스레드 거부, 읽기 전용 방·방 구성원 확인, 프레임 크기 검사, 기록, 전송, 디스코드 통지.
- `seq`·메타 계약: 기록 인자는 이전과 같다(`journal.append(dict(frame, v=1), internal)`, 흐름 프레임은 이미 `v:1`이고 키 순서도 같다). 멈춤 조건에 해당하는 변화가 없었다. 방 시험 313건 통과(`test_room*.py`·`test_rooms.py`)이고 인계서가 지목한 3파일(guards·button_turns·routes) 45건도 통과.
- 기존 시험이 `gate.room_requests._write`를 잠금 없이 직접 부른다(상태 준비용). 그래서 `record_held`에 "잠금이 잡혀 있는가" 단언을 두지 않았다. 운영 코드의 모든 호출은 잠금 안이다.
- 새 시험 `gate/tests/test_room_request_record_path.py` 4건:
  1. 기록 잠금(직원 정리의 history 단계) 중 시작 보류가 풀려도 기록 전·후 기록장 동일, 시작 전달 0, `start_delivery` 표지 없음, `_turns`·`_held` 비어 있음.
  2. 같은 잠금에서 `_write`(message·state)와 `_close_workshop_choice` 세 호출이 모두 `HejoJournalError`, 기록장 동일.
  3. 디스코드 대역(`recorded`만 가진 객체): 흐름 질문(승인·거절 단추)이 다른 직원 글과 같은 종류의 행으로 같은 방·스레드에 통지되고, 승인 뒤 닫힘 state와 다음 질문도 통지된다.
  4. 디스코드 출처 클릭과 앱의 키 붙은 클릭 모두 `button_expired`, 기록장·요청 상태 불변.
- 디스코드 쪽 영향: 흐름 질문이 이제 디스코드 글 묶음에도 나타나지만 단추 클릭은 승인이 되지 않는다(4번 시험). 두 승인은 앱에서만 한다.

### W1.4 AC-W1-d·e 세부

- d: 확인 위치는 서비스의 `_run`이다(협상·발견·조회·실행 모두 지나간다). 없을 때 `OSError("workshop CLI is not installed")`로 이전의 실행 실패(`OSError`)와 같은 처리 경로를 탄다. **기존 시험 한 건의 기대값이 바뀌었다**: `test_room_request_service.py::test_factory_holds_with_no_installed_workshop`은 "CLI가 없어도 version 질의를 띄운다"를 기대했는데, 이제 "띄우지 않는다(`capture` 0회)"로 바꿨다(인계서 AC-W1-d가 곧 이 동작을 바꾸는 요구). 새 시험 `test_room_request_cli_presence.py`: 사장 글 3건 실행 0, 실행 권한 없는 파일도 없는 것으로 취급, 설치 뒤 다음 글 1회(협상).
- e: 색인은 `Journal._index`와 같은 지점(읽을 때 전체 재구성, 쓸 때 한 행 추가)에서 만들고 메모리에만 있다. `records`에 다른 경로로 행이 들어가면 개수가 어긋나 다시 만든다. 시험 `test_journal_first_message_index.py` 2건: 모든 id(미기록 id 포함)에서 선형 탐색과 같은 객체, 중복 message 행은 첫 행, 고침·삭제·state 행은 답이 되지 않음, 다시 읽은 기록장도 같음.

### W1.5 회귀(P = `686f7effc672a66e973abc81c17533834675f48a`)

- P: 부모 `3eb97e1d7f3980b4394d034ebd287a610376fd9c` 하나, 트리 `96369325421e6a4d28191332cd1900737810447d`(= 브랜치 HEAD `11804e5`의 트리), 메시지 `hejo 0.2.15`, 작성자 noreply. `refs/heads/public` = P, 작업본 detached = P, 작업 트리 변경 0건. `git ls-remote github refs/heads/main` = `3eb97e1…`이고 `merge-base --is-ancestor github/main P` 성공(빨리 감기). `git diff --stat 3eb97e1 P`: 23파일 +666 −84.
- **pytest `gate/tests tests/acceptance`**(S0 격리 실행기·시간 제약 25노드): 수집 1233 = 결과 1208(passed 1204, failed 4) + 제외 25. 완전성 등식 성립, 수집 오류·결과 없음 0, XML 불일치 0, 종료 1(실패 4건 때문). 비통과 (노드, 유형)이 E_PUB 4쌍(`test_native_labels_outcome_and_repeat_are_idempotent`, `test_real_gateway_progress`, `test_at_hf_22`, `test_at_sm_10_11_12_actual_gateway_scheduler`)과 정확히 같다(S0 `e_pub.expected`와 APP.4 결과 둘 다 diff 0). 새 시험 3파일 7노드 모두 통과. 수집은 APP.4의 1226에서 +7.
- `build.sh` 종료 0. `scan_private` 종료 0, 3eb97e1(APP.7의 P′) 출력 180줄과 정렬 diff 0.
- `test.sh`(짧은 `TMPDIR`·`--basetemp`, `HEJO_SERVER_LINE_GATE`=서버 줄 작업본) 종료 0: `AT-DW SUMMARY 13/13 PASS`, `AT-DW-01 (연속 승인) PASS`, `AC-W1-a PASS`, 루프백 공개·서버 줄 모두 PASS, `APP_TEST_OK`. 방 fixture(`rooms_fixture.py`) `ROOMS_GATE_APP_FIXTURE_PASS 14`는 b 커밋 때 따로도 확인했다.
- 결함 주입(되돌린 뒤 작업 트리 변경 0건 확인):

| 주입 | 새 시험 결과 |
|---|---|
| a: 선언값을 프레임에서 뺀다 | Swift `AC-W1-a declared meaning crosses the wire once with reauth` 실패(종료 1), 프레임 덤프 미생성 |
| c: 흐름 쓰기를 `3eb97e1` 판(직접 `journal.append`)으로 되돌린다 | 기록 경로 시험 4건 중 3건 실패(잠금 2건·디스코드 미러 1건), 디스코드 클릭 시험 1건은 원래 동작이라 통과 |
| d: 실행 파일 확인을 뺀다 | `test_room_request_cli_presence` 1건과 고친 기존 시험 1건 실패 |

### W1.6 `hejo-ship prepare`

`install/hejo-ship prepare --output <W1 작업본>/.build/ship-0.2.15` 종료 0(P detached, 작업 트리 깨끗, 서명 신원 `AIpet Local Development`). `BuildInfo` `dirty:false`, 트리 `96369325…`. ZIP 안 `hejo.app`은 버전 0.2.15·빌드 17이고 `codesign --verify --strict` 통과.

| 항목 | 값 |
|---|---|
| ZIP | `hejo-0.2.15-arm64.zip` · 7,300,516바이트 |
| SHA-256 | `4523693ccccb427764a0abd78c70aba79115283c7f84c4235e2ddf0e7d69ac82` |
| 서명(Sparkle) | `FDiCFUqnRgONL7TjkOyFsldxZnXX0OGEddfETnC8aPtj9Sv5Z3xM1UZKUSwWWklFQcnc/SzLOo7ZIWhuMyIPCA==` |
| 공개 키 | `a829ivqwkswdmv9OZ9oGMIq1D4jV6aRRT9BSCGgG9WA=` |

appcast는 `publish` 단계에서 만들어진다. 로그는 `<W1 작업본>/.build/w1/`(`pfull.*`, `logs/`)에 있다.

### W1.7 판단 요청·참고

1. `_record` 경유의 형태(W1.3): `record_held`. 잠금을 호출자가 가져야 하는 흐름의 구조상 `_record` 자체 호출은 불가능했다.
2. b: 자르기 창의 "넣기/취소"가 확인을 겸하므로 기존 붙여넣기 미리보기 확인 대화상자(`RoomDialogs.confirmPastedPicture`)를 없앴다. 그 대화상자가 방 이름을 보여 주던 안전 문구는 사라졌다(자르기 창 제목은 "사진 자르기"). 기존 시험은 `PictureCropDialog.present` 주입으로 옮겼다.
3. d가 기존 시험 한 건의 기대값을 바꿨다(W1.4).
4. a의 비대칭(W1.2 참고)은 W2에서 서버 층을 다시 얹을 때 확인하면 된다.
5. 푸시·`publish`·서버·`<HOME>`·서버 줄 브랜치·다른 세션 증거 변경 없음. `b7e3b904`와 0.2.14 증거도 건드리지 않았다.

- **푸시대상(승인은 화면에서)**: `{repository: <W1 작업본>(공개 후보 ref `refs/heads/public`), remote: github, branch: main, commit: 686f7effc672a66e973abc81c17533834675f48a}`. 이 커밋은 아직 원격에 없다(읽기 명령으로 확인).

## W2a · 서버 문을 0.2.15 공개판 위로 다시 얹기(서버 쓰기 없음)

작성: 구현 담당 · 2026-12-02 · 인계 `handoff-w2.md` 1판 W2a · 작업본 `<W2 작업본>`(브랜치 `hejo-server-line-20261202-w2`, 시작 `686f7ef`) · 산출물 `<W2 작업본>/.build/w2/`(추적 안 함). W2b(실제 서버 적용)는 하지 않았다.

### W2a.1 후보 S′

- **S′ = `97646a8108f9e36604132745643334529fcc4af6`**, 트리 `b1db8e1fabb638783c3a2d7c41f4afcd65ee5472`, 부모 줄은 `686f7ef` 위 8커밋. 작업본 변경 0건.
- 서버 층 7커밋을 순서대로 `cherry-pick -x` 했고 **충돌은 0건**이다(정리한 덩어리 없음). `gate/adapter.py`(W1-c의 `_write_record`·`record_held` 와 S1-4의 `owner_message` `files`)와 `gate/connection_manager.py`도 자동으로 합쳐졌고, 합친 뒤 시험이 두 변경을 함께 검증한다(W2a.3).

| 새 커밋 | 원본 |
|---|---|
| `4b54e9b` | `50ae444` 설치 4파일 |
| `81f7930` | `3fc925d` GD 시험·수락 문서 |
| `a7768f7` | `c7bc73d` 방 묶음 시험 4개 |
| `33d3f44` | `e5f5dc2` 첨부 `files` + 시험 3 |
| `8249882` | `393c5d0` 해제 선언 집행·작업 손잡이 |
| `73022e8` | `4c9a1ef` 고정 지문을 동반물로 한정 |
| `1772a53` | `9047ebc` 최신 계정 요청에만 손잡이 발급 권한 |
| **`97646a8`** | **8번째, 새 커밋: `app/scripts/test.sh` 한 곳(아래 판단 1)** |

### W2a.2 AC-W2a-1 차이 대조

- `git diff 9047ebc S′ -- gate install`과 `git diff c0fda0d 686f7ef -- gate install`: 변경 파일 9개(`gate/adapter.py`·`journal.py`·`local.py`·`room_request_flow.py`·`room_request_service.py`와 새 시험 4)가 이름·상태까지 같고, `index`·`@@` 줄을 뺀 패치 본문이 **바이트 단위로 같다**(`cmp` 차이 0, 파일 `.build/w2/logs/diff-9047ebc-S.patch`·`diff-c0fda0d-686f7ef.patch`). 서버 층 내용은 유지되고 W1만 더해졌다는 증명이다.
- 저장소 전체로 보면 `9047ebc..S′`와 `c0fda0d..686f7ef`가 같은 29파일이다(이름·상태 차이 0). 줄 수는 S′ 쪽이 `app/scripts/test.sh`의 모드 선택 3줄 만큼 다르다(+1547/−98 대 +1545/−98). 7커밋만(`1772a53`)이면 +1545/−98로 완전히 같다.

### W2a.3 AC-W2a-2 회귀(S′, 최종 커밋에서 실행)

- **pytest `gate/tests tests/acceptance`**(S1과 같은 격리 실행기·참조 운영 클론 사본·시간 제약 25노드): 수집 1561 = 결과 1536(passed 1520, failed 16) + 제외 25. 완전성 등식 성립, 수집 오류·결과 없음 0, XML 불일치 0, 종료 1(실패 16건 때문). **비통과 (노드, 유형) 16쌍이 B_OPS(S0 `ops-full.nonpass.tsv`)와 정렬 diff 0**이다(E_GD 12 + E_PUB 4). 수집 1561 = W1 공개 1233 + 서버 층 328.
- 7커밋 상태(`1772a53`)에서도 같은 실행을 했고 비통과 집합이 최종 실행과 같다(`run1/`). test.sh 한 줄만 바뀐 뒤에 최종 커밋에서 전부 다시 돌렸다.
- W1 새 시험 `test_room_request_record_path` 4·`test_room_request_cli_presence` 1·`test_journal_first_message_index` 2, S1 수락 시험 `test_google_disconnect` 26노드·`test_conn_manage` 23노드: 비통과 0.
- `build.sh` 종료 0. `scan_private` 종료 0, **9047ebc(깨끗한 detached 체크아웃)의 출력 180줄과 정렬 diff 0**.
- `bash app/scripts/test.sh`(`HEJO_SERVER_LINE_GATE=<W2 작업본>`, 짧은 `TMPDIR`·`--basetemp`) **종료 0**: `AT-DW SUMMARY 13/13 PASS`, `AC-W1-a PASS`, `AC-W1-a LOOPBACK PASS server-line`(작업본 자체 판정과 `HEJO_SERVER_LINE_GATE` 판정 두 번: 선언 프레임 `done`+키트 인자 `--disconnect-mode forget_account`, 0.2.14 프레임 `UPDATE_REQUIRED`·키트 호출 0).

### W2a.4 AC-W2a-3 격리 설치

드라이버 `.build/w2/w2a_install_e2e.py`는 S2의 `install_e2e.py`(수정하지 않음)에서 파생한 새 파일이다. 같은 부분: 포장(`release`)·설치기 격리·`owner_snapshot`·`whole_home`·`check_installed`·`harness.build_airport`. 바뀐 부분과 이유: (1) 이전 문 = `9047ebc`, 후보 = S′(환경값); (2) 원본의 E1~E5(73f31ef→후보 키트 전이, 제거 단계)를 빼고, 서버의 실제 상태(키트 `ec449e95` 6 + 문 9047ebce)를 만든 뒤 `갱신 → --check → 일반 갱신 분기 → 되돌리기 → --check`로 대체(키트 전이가 없는 이번 시나리오이기 때문); (3) 실제 서버 읽기 전용 관측(`real_snapshot.sh`)을 시작·고정 뒤·갱신 뒤·끝에 찍고, 공식 포장 목록의 SHA-256을 기록하도록 더했다.

격리 홈은 짧은 임시 루트(`/tmp/hjs0.*`) 아래 루트 홈 + 두 프로필 + 가짜 명부이고, 키트 `ec449e95` 6(운영 저장소를 `clone --shared`로 읽기만)을 설치된 9047ebce 배포기로 얹어 만들었다.

| 단계 | 결과 |
|---|---|
| 상태 확인 | 키트 지문 `d0a2e9c7067e237a877235f98ee76de74f637730b50c2777ee9a2591e6651f34`, 동반물 6경로(`bin/hermes-room-request` 포함), 문 9047ebce `--check` 종료 0 |
| 검증기 분기 | S′ 검증기가 설치된 키트 대 키트 원본을 **`general`(일반 갱신 분기)** 로 판정(키트 전이 없음) |
| 갱신 | S′ 공식 `hejo-release` → `hejo-install --home` 종료 0 → `--check` 종료 0. 문 링크 3개(루트·두 프로필)와 영수증이 S′ 릴리스를 가리킴 |
| 갱신 후 불변 | 키트 지문·6경로·CLI 모드, 설정 바이트, 사장 칸 지문(`9ce88629…`) 모두 같음 |
| 되돌리기 | 9047ebce 릴리스 `hejo-install --home` 종료 0 → `--check` 종료 0. 링크 3개와 영수증이 9047ebce로 복귀, 갱신 전 전체 홈 대비 **차이 0**(링크 목록·키트·설정·사장 칸) |
| 실제 서버 관측 | 시작 = 설치 직후 = 갱신 뒤 = 끝이 모두 같다(`link=…/9047ebce7944-room-s2/hejo/gate`, `config_mtime=1795745558 31294`, `releases=d02a2dfe0428e769 count=15`, 공용 릴리스 폴더 mtime `1796176156`) |
| 결과 | 종료 0, `W2A_E2E_OK` |

- 참고 진단(수락 단계 아님): 같은 키트를 이미 그 상태인 홈에 다시 `apply`하면 S′ 검증기도 9047ebce 검증기도 `GOOGLE_COMPAT_DENIED`(종료 1)로 거절한다. 두 쪽이 같아서 S′가 만든 변화가 아니다. 일반 갱신 분기 자체는 `_transition`이 `general`을 돌려주는 것으로 확인했다.
- 공식 포장 목록(격리): 9047ebce 76항목 목록 SHA-256 `0c5303e43cac39de8ea6dd87404bd8ac9301b8bbfb9c756674c42a2ec4e10bc7`, S′ 76항목 `d695e41bfe94ee7ad93b8d304334efef8407d355e666dce24c6ce0ae962884f0`(각 항목 = 상대 경로·종류·모드·해시, `logs/release-list-prior.tsv`·`release-list-candidate.tsv`).

### W2a.5 산출물(AC-W2a-4)

- S′ 전체 해시 `97646a8108f9e36604132745643334529fcc4af6`(7커밋 판 `1772a534dcbce562525a314903b68ae2d162118b`).
- 로그: `<W2 작업본>/.build/w2/logs/`(`e2e.log`·`e2e.exit`, `build.*`, `scan-S.txt`·`scan-9047ebc.txt`, `test.log`·`test.exit`, `full.*`(pytest 요약·비통과), 두 패치, 드라이버 사본, `release-list-*.tsv`). 7커밋 판 실행은 `.build/w2/run1/`. pytest 원자료는 `.build/w2/full.*`·`p-collect.*`.
- **`w2a-evidence.sha256`**(`.build/w2/logs/`, 26개 파일): 파일 자체의 SHA-256 `de35e3d923819e1ef56f5cbbfb344bd7becca245e170716aa5c66b65bbd4b6c0`.
- `/tmp`의 이전 S0·S1 임시 파일(`hjs0_*`)은 지웠고 `hjs0.*` 폴더는 남지 않았다. 기존 브랜치 `hejo-server-line-20261202`는 `9047ebc` 그대로다.

### W2a.6 판단 요청

1. **8번째 커밋 `97646a8`**: W1의 `app/scripts/test.sh`는 "이 트리의 문이 공개 문"이라고 가정하고 루프백을 `public` 모드로 돌린다. 서버 층을 얹은 트리의 문은 선언을 집행하므로 이 가정이 맞지 않아 첫 실행이 `public gate: disconnects without a meaning argument`에서 실패했다(이식 충돌이 아니라 W1 시험 분기의 전제). 문 코드·설치 파일은 건드리지 않고 `test.sh`가 `gate/connection_runtime.py`의 `--disconnect-mode` 유무로 모드를 고르게 했다(서버 층이 있으면 `server-line`, 없으면 `public`). W2b가 7커밋 판 `1772a53`을 쓰려면 이 한 줄이 없어서 `test.sh`가 실패하므로 S′(`97646a8`)를 대상으로 삼는 것을 권한다.
2. 공개 문 비대칭(W1.2)은 S′에서 해소된다: 문이 선언을 앱에 투영하고(`PUBLIC_KEYS`) 집행하므로 앱 0.2.15가 보내는 새 프레임이 `forget_account`로 키트까지 간다(루프백 시험).
3. 금지 사항 준수: 실제 서버·`<HOME>`·공용 릴리스 폴더 쓰기, 게이트웨이 조작, 푸시, 운영 키트·운영 저장소 쓰기, 실시간 대기는 없었다. 서버 쪽 접근은 `real_snapshot.sh`의 읽기뿐이다.

## W2b · 실제 서버 문 교체(9047ebce → S′ 97646a8, 키트 불변)

작성: 구현 담당 · 2026-12-02(KST 17:30 전후) · 승인: `handoff-w2.md` 5절(사용자 "승인", `23faf7d`). 범위 안에서만 실행했다: 서비스 `ai.hermes.gateway` 한 개, 문 `9047ebce…` → `97646a8108f9e36604132745643334529fcc4af6`, 키트 `d0a2e9c7…` 불변, 롤백 = `9047ebce7944-room-s2` 재설치. 키트 단계(5단계)는 생략했다. 푸시·운영 키트·운영 저장소 변경·실제 Slack·고객 메시지·비밀 파일 열람·실시간 대기는 없었다. 경로는 자리표시자(`<W2 작업본>`·`<HOME>`)만 쓴다.

### W2b.1 결과: 적용 성공, 롤백 사용 안 함

| 항목 | 값 |
|---|---|
| 새 공용 릴리스 | `<공용 릴리스 폴더>/97646a8108f9-room-w2/hejo`(꼬리표 `room-w2`, 폴더·루트 모드 `0755`) |
| `RELEASE` | `97646a8108f9e36604132745643334529fcc4af6`(= S′ = 작업본 HEAD, 깨끗한 트리) |
| 릴리스 목록 대조 | 공용 릴리스의 76항목 목록 SHA-256 `d695e41bfe94ee7ad93b8d304334efef8407d355e666dce24c6ce0ae962884f0` = W2a 격리 목록과 바이트 같음. 항목 인벤토리(75, 개인값 파일 0) SHA-256 `8c6e8f901edc714ec44147e1b2c2ba0405cfdf30498b15c4b928e7173b16c302` = 설치 직전 로컬 후보와 같음 |
| 설치·검사 | 공식 `hejo-release` 종료 0, `hejo-install --home <HOME>` 종료 0, `--check` 종료 0(스크립트 안과 설치 뒤 독립 실행 둘 다) |
| 문 링크 6개 | 루트와 프로필 5개(black-cow·dark-jarvis·jang-chen·raccoon-dude·tiny-hippo) 모두 새 릴리스의 `gate`를 가리킨다. 영수증 `installed`, 모드 `0600`, 링크 6개 `applied`·이전 링크 없음, 새 영수증 SHA-256 `d8c038c1f64de4cc59613b21a0c3df8056b829ceb60a4fd46fa37514717161dc` |
| 키트 | 설치 전·후 지문 `d0a2e9c7067e237a877235f98ee76de74f637730b50c2777ee9a2591e6651f34`, 동반물 6경로(모드·SHA-256)와 `bin/hermes-room-request` 모드 `0755` 불변. 선언·인벤토리 SHA-256도 같다 |
| 사장 칸·설정 | 사장 칸(`owner/`)·기록장(`shared/hejo/journal`)·`devices`·`pairing` 계열은 파일을 열지 않고 크기·수정 시각·모드만 대조해 불변. 설치 관여 `config.yaml`들 불변. 루트 `config.yaml`의 수정 시각·크기 `1795745558 31294` 전후 동일 |
| 서비스 | `launchctl bootout` → 이전 프로세스 종료 확인 → `launchctl bootstrap`(원래 LaunchAgent 설정). **서비스 PID 49012 → 82374**, **런타임 PID 49121 → 82472**(새 서비스의 자식, 이전 PID와 다름). 프로필 6개(default 포함) 모두 hejo `connected`, `active_agents` 0 |

### W2b.2 순서와 안전장치

1. 읽기 전용 관측(`observe_w2b.py`): 문 링크 6개가 `9047ebce7944-room-s2`를 가리킴, 영수증, 키트 지문·6경로·모드, 현재 릴리스 인벤토리 SHA-256 `7bdcd209…`(S2.12에서 적용한 값과 같음), 서비스 `running`, 런타임 PID가 서비스 프로세스 트리에 속함, `active_agents 0`·`active_work` 없음. 공식 `hejo-release`로 만든 로컬 후보를 W2a 격리 목록과 대조해 일치.
2. 적용 스크립트의 사전 점검을 드라이런(서비스·서버 쓰기 없음)으로 한 번 통과시킨 뒤 실제 실행. 실제 실행도 처음에 같은 대조를 다시 하고(다르면 멈춘다), 유휴(`active_agents 0`)를 확인한 직후 `bootout`.
3. 정지 확인 뒤 백업 `<HOME 사용자 폴더>/Library/Application Support/hejo-backups/room-s2-97646a8108f9`(모드 `0700`, 내부 파일 `0600`)에 보관: 키트 복원본(`kit/`, 검증기로 키트 지문·6경로 재검증), 문 링크 원래 대상(`link-targets.json`), 영수증과 설치 관여 설정(`state/`, 내용 출력 없음), 복원 매니페스트(`restore-manifest.json`).
4. 공식 포장 → 설치 → `--check` → 링크·영수증·설정·키트·사장 칸 단언 → 서비스 재등록·귀속 확인. 실패했다면 키트를 건드리지 않고 `9047ebce` 릴리스의 `hejo-install --home`과 `--check`로 복원하는 경로를 스크립트에 넣어 두었으나 쓰지 않았다.
5. 템플릿(S2.12의 `apply_ops.py`)과 다른 점: 키트 전이·배포 단계 삭제, 키트 불변 단언 추가, 사장 칸 지문을 내용 해시가 아닌 크기·수정 시각·모드만으로(파일을 열지 않기 위해), 사전 점검만 하는 드라이런 스위치 추가.

### W2b.3 실물 확인(handoff-w2.md 2절의 1~3)

1. **구글 행 해제 의미 투영: 확인함(읽기만, 해제는 누르지 않음).** 설치된 새 문 코드를 실제 `<HOME>`과 실제 키트의 읽기 명령(`status`)으로 돌려 연결 문서를 만들어 보니 `dark-jarvis`의 `team:google-personal` 행이 `disconnect_mode = forget_account`와 동작 `account_connect`·`account_disconnect`를 투영한다(다른 행은 선언 없음). 구판 문의 `UPDATE_REQUIRED` 원인이 되던 값 부재의 반대쪽이다. 앱 0.2.15 화면에서 직접 보지는 않았다(GUI와 사장 자격이 필요해 [미실행]). 앱의 전송은 루프백 시험(W1·W2a)으로 확인했다. 실제 계정 해제는 하지 않았다. 사용자가 원할 때 직접 한다.
2. **방 요청 디스코드 미러·디스코드 클릭 미승인: [미실행].** 디스코드는 켜져 있고(`enabled: true`, 새 서비스에서 `Connected as Hejo#0133`) 짝지어져 있다. 그러나 이 확인에는 실제 방 스레드에서 직원이 방 요청 질문을 새로 만들어야 하고(실제 직원 턴과 실제 디스코드 게시가 생긴다), 이번에 승인된 범위는 문 교체이며 지정된 시험 스레드가 없다. 재시작 뒤 만들어진 방 요청 질문도 아직 없다. 같은 동작은 격리 시험으로 확인돼 있다(기록 경로·미러 통지·디스코드 클릭 `button_expired`, `test_room_request_record_path.py`). 실물 확인은 사용자가 지정한 방에서 하면 된다.
3. **독립 검토 6(대기열 넷째 값): [미실행].** 진행 중인 턴 뒤에 쌓인 사장 글이 필요한데 재시작 뒤 그런 상황이 없었다(`active_agents 0`). 관측 기회가 생길 때 확인한다.

### W2b.4 서비스 로그

재시작 뒤 `gateway.log`의 오류는 0건. `gateway.error.log`의 `hejo_primary_unavailable` 3줄(17:31, 크론 작업 `da3ea4d475f9`가 방으로 보내다 대표 어댑터를 못 찾음)은 어제 15시부터 오늘 10·11·13·15·16시에도 같은 빈도로 나온 기존 패턴이다(이번 교체로 생긴 것이 아님). 17:30:07 근처의 같은 문구는 `bootout` 중 종료 시점의 것이다. 로그 본문은 열람하지 않고 줄 수와 식별자 없는 구절만 확인했다.

### W2b.5 산출물

- 스크립트·로그: `<W2 작업본>/.build/w2/ops/`(`observe_w2b.py`, `apply_w2b.py`, `listing_compare.py`, `observations.json`, `apply.log`·`apply.exit`(종료 0), `apply-logs/`(각 단계 로그와 단계 JSON), 두 릴리스 인벤토리, `candidate-release-listing.tsv`, `real-after.txt`).
- **`w2b-evidence.sha256`**(20개 파일): 파일 자체의 SHA-256 `c6a36698f4f7cfaf418d321166cadfc6fd787163be246536ed5f4e2b421ed5f8`.
- 백업(복원점): `room-s2-97646a8108f9`(위 위치). 이전 릴리스 `9047ebce7944-room-s2`와 그 백업 `room-s2-9047ebce`는 그대로 보존. 공용 릴리스 폴더는 16개(새 폴더 1개 추가)이다.
- 롤백 방법(필요할 때): 서비스를 같은 방식으로 `bootout`한 뒤 `<공용 릴리스 폴더>/9047ebce7944-room-s2/hejo/install/hejo-install --home <HOME>`과 `--check`, 서비스 `bootstrap`. 키트는 건드리지 않는다.

## W4 · 방 선반 사장 보기·직접 고정(hejo 0.2.16 공개 후보 + 서버 줄 후보)

작성: 구현 담당 · 2026-12-02 · 인계 `handoff-w4.md` 1판 · 작업본 `<W4 작업본>`(브랜치 `hejo-shelf-pins-public-20261202`, 시작 `686f7ef`), 서버 줄 작업본 `<W4 서버 줄 작업본>`(브랜치 `hejo-server-line-20261202-w4`) · 산출물 각 작업본의 `.build/w4/`·`.build/w4s/`(추적 안 함). 푸시·`publish`·실제 서버·`<HOME>`·공용 릴리스·게이트웨이·운영 키트·운영 저장소 변경은 없었다. 운영 계약(`05a-catalog-handoff.md` §3, `w3-room-shelf.md` §3)은 읽기만 했고 운영 후보 `6b0e81b1`의 키트 코드는 읽지 않았다(계약 문서대로 구현).

### W4.1 결과 한눈에

| AC | 커밋 | 결과 |
|---|---|---|
| a 사장 보기 조회 | `43181b4` | `RoomCatalogProcess`가 호출마다 socketpair를 만들고 자식 끝만 상속, `HEJO_ROOM_CATALOG_AUTHORITY_FD`, stdin 바이트 일치 확인 뒤 증명 `{"version":1,"purpose":"room_catalog_owner","call_id":<uuid4>,"room","profile","thread"}`를 보내고 `SHUT_WR`. 방 요청 CLI와 같은 공유 함수 `command.exchange_authority`(복사 아님). CLI가 없거나 실행 권한이 없으면 프로세스를 띄우지 않고 501(호출마다 확인) |
| b 고정·해제 | `a5860b0` | `PUT`·`DELETE …/shelf/{employee}/pins`, GET 항목에 `pinned`. 고정은 방 기록 행의 내부 메타에만 저장 |
| c 방 글에 붙이기 | `3dd76d4` | 수신 직원별 `[방 선반]`(종류·이름만), 고정이 없으면 조회 0 |
| d 앱 | `d795b8e` | 항목마다 "고정"·"고정 해제" 단추, `pinned` 없으면 단추 0, 실패하면 상태 그대로 |
| e 버전·가짜 CLI | `b8cdb70`, `fa67231` | 0.2.16(빌드 18) 4곳, 가짜 CLI의 자체 시험이 채널 계약을 지킨다 |

### W4.2 설계 결정과 계약 대조

- **저장 위치**: 고정은 `room` 기록 행의 `_meta["room_shelf_pins"]`(전체 목록)에만 둔다. 방 프레임(`room` 객체)에는 필드를 더하지 않아 통신 규격(`hejo-wire-v1.json`)과 그 해시 시험이 바뀌지 않는다. 기록장 레코드 종류는 늘지 않았다. 저널이 `room_policies`처럼 방 단위 색인(`room_shelf_pins`)을 읽을 때 만들고, 메타가 없는 다음 방 기록(이름·역할·구성원 편집, 보관·복원, 정책 저장)은 색인을 건드리지 않으므로 "생략하면 보존"이 구조적으로 성립한다. 방 삭제 때 색인이 지워진다. 재시작(저널 다시 읽기)에서 같은 색인이 만들어진다. 항목 ≤100개, id ≤200자, 중복 거부.
- **PUT**: 인증(fresh) → 본문 검사(정확히 `{kind,id}`, 1 KiB) → 그 직원의 사장 보기를 다시 조회해 목록에 있는 (kind,id)만 허용(없으면 403) → 파일 잠금·`_publish_lock` 안에서 다시 인증·방·구성원·살아 있는 스레드 확인 → 같은 상태면 쓰기 0(204) → 아니면 `adapter.record_held`(W1의 방 기록 경로)로 `room` 행을 쓰고 방송한다. 쓰기 실패는 503이고 seq는 그대로다. DELETE는 조회 없이 같은 인증·범위·잠금 안 확인 뒤 정확한 키만 제거한다(원본이 회수됐어도 제거 가능, 항목 정보를 돌려주지 않음). 오류 매핑: 400 입력, 401 인증, 403 범위·보이지 않는 항목, 501 CLI 없음(PUT만 조회하므로), 503 조회 장애·쓰기 실패.
- **GET**: 모든 항목에 `pinned: bool`(키는 (kind,id)이고 직원·스레드는 키에 넣지 않음). `schemas/hejo-room-http-v1.json`에 두 경로(`roomShelfPin`·`roomShelfUnpin`), `shelfPinRequest`, `pinned`(필수)를 선언했고 경로 목록 시험이 선언과 실제 경로를 대조한다.
- **`[방 선반]`**: 방 글 전달(`deliver`)의 `channel_context`를 `[방 역할]` 다음 `[방 선반]` 다음 복원 대화 순으로 만든다. 수신 직원마다 사장 보기를 조회해 방 고정과의 교집합만 쓴다(표시 순서는 사장 보기 순서). 조회 실패·CLI 부재·5초 초과는 줄만 생략하고 전달은 계속한다. 시작 전달(`deliver_start`)에도 같은 줄을 붙였다(전용 시험은 없음: 판단 7).
- **목적 고정**: 문은 항상 `room_catalog_owner`만 보낸다(턴 보기 `room_catalog`는 구현하지 않음). 가짜 CLI는 다른 purpose를 요구하면 종료 1·`ROOM_CATALOG_CONTEXT_UNAVAILABLE`로 거절하고 문은 이를 503으로 돌려주며 다른 보기로 재시도하지 않는다.

### W4.3 새 시험과 바뀐 기존 시험

새 시험(모두 통과): `test_room_catalog_authority.py` 5(증명 모양·call_id 호출마다 새 값·소켓 정리·결함 3종 503·CLI 부재·후설치), `test_room_shelf_pins.py` 8(pinned 표시, PUT 1행·반복 무기록, 보이는 항목만, 잘못된 입력·인증·범위, 제공자 장애 501/503, 회수 뒤 해제, 동시 요청 직렬화, 다른 기기의 방 편집·보관·복원·재시작 보존·방 삭제), `test_room_shelf_context.py` 3(A에게만 보임·B 제외, 역할 다음 줄·회수 뒤 사라짐, 조회 실패·CLI 부재 시 줄만 생략), 앱 `room_shelf_pins_fixture.py`+`roomShelfPinsNetwork`(실제 AppKit 단추와 실제 문: PUT 1행·거절 시 무기록·DELETE 1행, `pinned` 없으면 단추 0).

바뀐 기존 시험(기대값이 설계상 바뀐 것): 항목 모양에 `pinned:false`(`test_room_catalog_v1`·`test_room_shelf`·`test_room_shelf_shared_originals`·`test_room_http_schema`, 규격 시험에 pin 경로·`shelfPinRequest` 추가); CLI가 없을 때 프로세스를 띄우지 않음(`test_room_catalog_v1`); 가짜 카탈로그 자식(`room_catalog_fixture.py`, 인라인 자식)과 가짜 CLI 자체 시험(`test_room_catalog_fixture.py`)이 증명 채널을 실제로 읽고 검사; 앱 `RoomShelfSettingsTests`의 "고정 확인되지 않음" 단언을 단추 단언으로. 방 선반 화면 문구의 "구성원"을 "에이전트"로 바꿨다(메뉴 이름 "방 선반"은 그대로). 현재 명세 `hejo-room-workspace.md`의 방 선반 절을 갱신했다.

결함 주입(되돌린 뒤 변경 0건): ① 증명·채널 없이 CLI 호출 → 카탈로그 시험 11건 실패, ② PUT에서 보이는 항목 확인 제거 → 고정 시험 2건 실패(6건 통과), ③ `[방 선반]`에서 고정과의 교집합 제거 → 전달 시험 2건 실패(1건 통과). 증명을 안 보내는·틀리게 보내는 자식(silent·wrong-bytes·turn-view)은 정식 시험이 503을 확인한다.

### W4.4 공개 후보 P(AC-W4-e)

- **P = `3546d2c793a6d51b4a495eacf5e406d88342e979`**, 부모 `686f7effc672a66e973abc81c17533834675f48a` 하나, 트리 `06fd2bb80b8926c31b67abfef9c21631273a78a9`(= 브랜치 HEAD `fa67231`의 트리), 메시지 `hejo 0.2.16`, 작성자 noreply. `refs/heads/public` = P, 작업본 detached = P, 변경 0건. `git ls-remote github refs/heads/main` = `686f7ef…`이고 `merge-base --is-ancestor github/main P` 성공(빨리 감기). `git diff --stat 686f7ef P`: 30파일 +975 −83.
- **첫 P(`7a0f1c3`)는 폐기했다**: pytest에서 `test_room_catalog_fixture.py` 3건(가짜 CLI를 채널 없이 직접 부르는 자체 시험)이 더 실패해, 시험을 `fa67231`로 고치고 `refs/heads/public`을 `686f7ef`로 되돌린 뒤(이전 값 지정) 다시 만들었다. 첫 실행 산출물은 `.build/w4/run1-7a0f1c3/`에 보존.
- **pytest `gate/tests tests/acceptance`**(격리 실행기·25노드 제외): 수집 1249 = 결과 1224(passed 1220, failed 4) + 25, 완전성 등식 성립, 수집 오류·결과 없음·XML 불일치 0. 비통과 4쌍이 S0 `e_pub.expected`와 diff 0(E_PUB). 새 시험 노드 전부 통과.
- `build.sh` 0. `scan_private` 0, W1의 686f7ef 출력 180줄과 정렬 diff 0. `test.sh`(짧은 `TMPDIR`·`--basetemp`, `HEJO_SERVER_LINE_GATE`=W2 서버 줄 작업본) 종료 0: `AT-DW SUMMARY 13/13 PASS`, `ROOM_SHELF_PINS_APPKIT_PASS`, `ROOM_SHELF_PINS_LOOPBACK_PASS put=1 refused=1 delete=1 journal_rows=2`, `AC-W1-a LOOPBACK PASS public`·`server-line`.
- **`hejo-ship prepare --output <W4 작업본>/.build/ship-0.2.16`** 종료 0. `BuildInfo` `dirty:false`·트리 `06fd2bb8…`, ZIP 안 `hejo.app` 0.2.16/18, `codesign --verify --strict` 통과.

| 항목 | 값 |
|---|---|
| ZIP | `hejo-0.2.16-arm64.zip` · 7,303,562바이트 |
| SHA-256 | `685f4c1a141c0b5144270172b230b9be6990b509a2e229f27cb19c7682135c07` |
| 서명(Sparkle) | `yVAb0xlAzad1oiCOghlKxh+qw96FpahKlUnpQ1ZTlbaZafIJgRJnw9ljajRR66NdJd6Od0muwMQrZnGh8KmOCA==` |
| 공개 키 | `a829ivqwkswdmv9OZ9oGMIq1D4jV6aRRT9BSCGgG9WA=` |

증거: `<W4 작업본>/.build/w4/logs/`(22개 파일), `w4-evidence.sha256`의 SHA-256 `ae97ecc177247a4b55ae511e992021c8225068b38c1d59af5e1a8a7ea5178cbb`.

### W4.5 서버 줄 후보 S4(AC-W4-f)

- **S4 = `a307916eaad3dc7799ed4f9859dfe94de57713c4`**, 트리 `d3f7aeb9d2ca9a466fcefd536da21f9d829dc731`. P 위에 W2 서버 줄의 8커밋(`686f7ef..97646a8`)을 `cherry-pick -x`했고 **충돌 0건**(`5fa020c`·`4a192d2`·`62fe719`·`f24f381`·`ace07d4`·`221ddeb`·`535bcbd`·`a307916`; `test.sh`의 두 변경도 자동 병합).
- **차이 대조**: `git diff 97646a8 S4 -- gate install`과 `git diff 686f7ef P -- gate install`은 `index`·`@@`를 뺀 본문이 바이트 단위로 같고(`cmp` 차이 0), 저장소 전체로도 30파일의 이름·상태가 같다(+975 −83 동일). S′ 위에 W4만 더해졌다는 증명이다.
- **pytest**: 수집 1577 = 결과 1552(passed 1536, failed 16) + 25. **비통과 16쌍이 B_OPS와 정렬 diff 0**. W1·W4 새 시험, `test_google_disconnect` 26, `test_conn_manage` 23 비통과 0. `build.sh` 0, `scan_private` 0(9047ebc 출력과도, W2 S′ 출력과도 정렬 diff 0).
- **`test.sh`**(`HEJO_SERVER_LINE_GATE`=S4 작업본) 최종 **종료 0**: `AT-DW SUMMARY 13/13 PASS`, `ROOM_SHELF_PINS_LOOPBACK_PASS`, `AC-W1-a LOOPBACK PASS server-line`. 정직한 기록: 첫 실행은 `agent_management_fixture.py`의 앱 단언("the result explains when offline caches will be cleaned")에서 종료 1이었다. 같은 시험을 S4에서 단독으로 두 번 돌리면 모두 통과했고 공개 후보 P의 같은 시험도 통과했으며, 변경과 무관한 타이밍 흔들림으로 판단한다(재현 안 됨). 둘째 실행은 `HEJO_SERVER_LINE_GATE`에 `app` 폴더를 잘못 넘긴 내 실수로 실패했고, 셋째가 종료 0이다. 세 로그를 모두 보존(`test-first-failed.log`·`test-second-badenv.log`·`test.log`).
- **격리 설치 E2E**(W2a 드라이버의 파생본 `w4_install_e2e.py`, 이전 문 = 97646a8, 후보 = S4): 종료 0 `W2A_E2E_OK`. 키트 `ec449e95`(지문 `d0a2e9c7…`)를 얹은 격리 홈에서 검증기 분기 `general`, S4 설치·`--check` 종료 0, 되돌리기(97646a8)·`--check` 종료 0, 되돌린 뒤 전체 홈 차이 0, 키트·설정·사장 칸 불변, 실제 서버 관측값(문 링크 `…97646a8108f9-room-w2/hejo/gate`, `config_mtime 1795745558 31294`, 릴리스 폴더 16개 `b6dd872b…`·mtime `1796200209`) 시작·중간·끝 동일. 포장 목록: 97646a8 76항목 `d695e41b…`(W2a와 같은 값), S4 77항목 `d23cb2d4fe459f52296bb6e19c5b8a4b375656acf742cf027e78382eefcfa58b`(새 파일 `gate/room_pins.py`). 같은 키트를 다시 `apply`하면 거절(`GOOGLE_COMPAT_DENIED`)되는 것은 W2a와 같은 기존 동작이다.
- 증거: `<W4 서버 줄 작업본>/.build/w4s/logs/`(25개 파일), `w4s-evidence.sha256`의 SHA-256 `628fea7dad334895b3f649438256fa78756352fd623ca8bcd1cd8c1efc8ba5ee`. 기존 브랜치 `hejo-server-line-20261202`(`9047ebc`)와 `hejo-server-line-20261202-w2`(`97646a8`)는 그대로다. `/tmp/hjs0.*` 0개.

### W4.6 판단 요청·남은 것

1. **저장 위치**: 인계서의 "방 기록의 선택 필드 `shelf_pins`"를 방 프레임 필드가 아니라 방 기록 행의 내부 메타로 구현했다(통신 규격 해시 유지). 방 프레임에 노출하는 편이 낫다면 규격·해시 시험을 함께 바꿔야 한다.
2. **PUT과 DELETE의 501**: DELETE는 조회가 없어 CLI가 없어도 성공(204)한다. PUT은 CLI가 없으면 501이다.
3. **고정 상한** 100개, id 200자는 내가 정했다(초과는 400).
4. **방 프레임 방송**: 고정·해제도 `room` 기록 행을 쓰므로 다른 기기에 방 프레임(내용 불변, 리비전만 증가)이 방송되고 디스코드 동기화 요청이 일어난다.
5. **붙여넣기 대화상자 삭제(W1)·"에이전트" 용어**: 선반 화면의 라벨·안내를 "에이전트"로 맞췄다.
6. **실제 키트와의 결합 시험은 하지 않았다**(인계서: 두 후보가 나온 뒤 계획 담당이 따로 지시). 가짜 CLI는 05A §3 계약(채널·증명·오류 매핑)을 따른다. 키트가 증명 채널 없이 호출될 때의 동작 같은 키트 쪽 차이는 결합 시험에서 드러난다.
7. `deliver_start`의 `[방 선반]` 줄은 구현했지만 전용 시험이 없다(시작 전달을 일으키는 흐름이 무거워 `deliver`와 같은 도우미를 쓴다는 점으로 갈음).
8. 턴 보기(`room_catalog`)는 구현하지 않았다.

- **푸시대상(승인은 화면에서)**: `{repository: <W4 작업본>(공개 후보 ref `refs/heads/public`), remote: github, branch: main, commit: 3546d2c793a6d51b4a495eacf5e406d88342e979}`. 이 커밋은 아직 원격에 없다(읽기 명령으로 확인). 서버 줄 후보 S4는 로컬 전용이며 푸시 대상이 아니다.

## W5 · 서버 문 S4 + 운영 키트 e8bb5780 실제 설치

작성: 구현 담당 · 2026-12-02(KST 22:44 전후) · 승인: `handoff-w5.md`(계획 담당이 사용자 전권 위임으로 승인). 범위 안에서만 실행했다: 서비스 `ai.hermes.gateway` 한 개, 문 `97646a8…` → S4 `a307916eaad3dc7799ed4f9859dfe94de57713c4`, 키트 `d0a2e9c7…` → `e8bb5780…`(키트 SHA `7c91f4ff…`, 6→6 일반 갱신). 푸시·`publish`·운영 저장소 쓰기·비밀 파일 열람·실제 Slack·고객 메시지·실제 방 고정 쓰기는 없었다. 경로는 자리표시자(`<HOME>`·`<공용 릴리스 폴더>`·`<W5 산출물>`=S4 작업본의 `.build/w5/ops/`)만 쓴다.

### W5.1 결과: 적용 성공, 복원 사용 안 함

| 항목 | 값 |
|---|---|
| 새 공용 릴리스 | `<공용 릴리스 폴더>/a307916eaad3-room-w5/hejo`(모드 `0755`), `RELEASE` = S4 |
| 릴리스 목록 | 77항목, 목록 SHA-256 `d23cb2d4fe459f52296bb6e19c5b8a4b375656acf742cf027e78382eefcfa58b` = W4 후보 목록 = 운영 결합 검증의 `s4-release-list.tsv`와 같음 |
| 설치·검사 | 공식 `hejo-release`·`hejo-install --home <HOME>` 종료 0, `--check` 종료 0(스크립트 안 2회, 설치 뒤 독립 실행 1회) |
| 문 링크 6개 | 루트와 프로필 5개 모두 새 릴리스 `gate`를 가리킴. 영수증 `installed` `0600`, 새 영수증 SHA-256 `48b7a087aaab3c133cc25fbfa33396f7c1d51559dfddc4bdc40e7b4377b750ba`(이전 `d8c038c1…`) |
| 키트 | 지문 `d0a2e9c7…` → `7c91f4ff02fe0f9a51cc435222db598170a2533c874816e023efb487c845d798`, 6경로 모두 번들 선언과 일치, `bin/hermes-room-request` 모드 `0755`. 배포기 `bin/hermes-team-kit-deploy` SHA-256 `34a4e323…`(고정 후보와 다른 유일한 파일이며 운영 결합 검증이 이미 기록) |
| 별도 카탈로그 CLI | `<HOME>/bin/hermes-room-catalog` 새로 설치, 모드 `0755`, SHA-256 `41cac7ff144da0002cfe997ca24b21d35c5aa2595b2c6c7e0ae8bebf71fdb3a7`(설치 전에는 없었음) |
| 사장 칸·설정 | 사장 칸·기록장·기기·짝짓기 파일은 열지 않고 크기·수정 시각·모드만 대조해 불변. 설치 관여 `config.yaml`들 불변, 루트 `config.yaml` 수정 시각·크기 `1795745558 31294` 전후 동일 |
| 서비스 | `bootout`(`active_agents 0` 확인 직후) → 이전 프로세스 종료 확인 → 원래 plist로 `bootstrap`. **서비스 PID 82374 → 63389**, **런타임 PID 82472 → 63601**, 프로필 6개 모두 hejo `connected`, `active_agents 0` |
| 공용 릴리스 폴더 | 16 → 17개, 이전 릴리스(`97646a8108f9-room-w2`, `9047ebce7944-room-s2` 등) 보존 |

### W5.2 순서와 안전장치

1. **사전 대조**(읽기 전용 관측기 `observe_w5.py`, 설치 직전 스크립트가 다시 대조): 문 링크 6개 = `97646a8108f9-room-w2`, 현재 릴리스 인벤토리 SHA-256 = W2b가 설치한 `8c6e8f90…`, 영수증 `d8c038c1…`, 키트 `d0a2e9c7…`·6경로 지문·모드, 카탈로그 CLI 부재, 서비스 `running`·런타임 신선·`active_agents 0`·`active_work` 없음. 새 키트 번들은 운영 커밋 `e8bb5780c38f8ca9f5e5bdc1688b2de4335b5b38`에서 `git archive`로 직접 만들었고(커밋 ID 확인) 운영 결합 검증의 `team-bundle`과 `diff -r` 차이 0, 키트 SHA `7c91f4ff…`, S4 검증기 판정 `_transition` = `general`. 로컬에서 공식 `hejo-release`로 만든 후보 목록이 77항목 `d23cb2d4…`와 같음을 먼저 확인했다.
2. **리허설**: 실제 서버 전에 격리 홈(키트 `ec449e95` + 문 97646a8)에서 같은 순서를 돌렸다 — S4 설치 → `--bundle-transition`(general) → 설치된 배포기로 일반 갱신 → 카탈로그 CLI 복사 → `--check` → 백업 키트를 같은 배포기로 되돌리고 카탈로그 CLI 제거 → 97646a8 재설치. 전부 종료 0이고 복원 뒤 전체 홈이 갱신 전과 차이 0(`W5_REHEARSAL_OK`, 실제 서버 관측값 전후 동일). 복원 절차를 쓰지 않았어도 쓸 수 있음을 확인한 것이다.
3. **적용**(`apply_w5.py`, W2b 스크립트의 파생본: 키트 단계 추가, 실패 시 키트 복원 분기 추가, 사장 칸은 열지 않고 stat만): 사전 점검만 하는 드라이런 통과 → 실제 실행: `bootout` → 정지 확인 → 백업 → 공식 포장 → 인벤토리 대조 → 문 설치 → `--check` → 키트 `--bundle-transition`(general) → 설치된 배포기로 일반 갱신(`hermes-team-kit-deploy apply --root <HOME> --bundle <번들>`) → 카탈로그 CLI 복사·지문 대조 → `--check` → 링크·영수증·설정·키트·사장 칸 단언 → `bootstrap`·귀속 확인. 각 단계 종료 0.
4. **백업** `<사용자 폴더>/Library/Application Support/hejo-backups/room-w5-a307916eaad3`(모드 `0700`, 내용 `0600`): 현재 키트 폴더 전체와 동반물 6(`kit/`, 권한·링크 보존, 설치 전 지문 `d0a2e9c7…`로 검증), 문 링크 원래 대상, 영수증, 설치 관여 설정, 복원 매니페스트. 내용은 출력하지 않았다.

### W5.3 실물 확인(읽기만)

1. **인증된 사장 보기 GET 200: [미실행].** 기기 토큰은 `devices.json`에 해시로만 저장돼 있고 평문은 앱의 키체인에만 있다. 이 접속을 하려면 새 기기를 만들어 사장 기기 파일에 쓰거나(사장 데이터 변경), 앱 화면을 자동 조작해야 한다. 둘 다 이번 승인 범위(읽기 GET, 사장 데이터 불변, 비밀 파일 열람 금지) 밖이라 하지 않았다. 사장이 앱 0.2.15 이상으로 메뉴 막대 설정 "작업실"의 "방 선반"을 열어 확인하면 같은 GET이 실행된다(새 문은 `pinned`를 보내고 구판 앱은 무시한다).
2. **대체 증거**(읽기 전용):
   - 새 문이 서비스 중임을 인증 없는 요청으로 확인했다: `GET …/shelf/{employee}`·`PUT …/pins`·`DELETE …/pins` 모두 `401`(경로 있음, 인증 강제), 없는 경로는 `404`. 임의 값 요청이라 사장 데이터에는 닿지 않는다.
   - 설치된 새 문 코드로 실제 `<HOME>`·실제 키트의 읽기 명령(`status`)을 돌려 연결 문서를 만들면 `dark-jarvis`의 `team:google-personal` 행이 `disconnect_mode = forget_account`를 계속 투영한다.
   - 카탈로그 CLI는 게이트웨이 부모의 커널 신원을 요구하므로 문 밖에서 부르는 직접 호출은 의도적으로 하지 않았다(운영 결합 검증의 정의와 같다).
   - 격리 환경의 같은 조합(S4 + e8bb5780 키트 + 카탈로그 CLI)은 운영 결합 검증이 인증 GET 200·빈 결과·403·503·고정을 이미 확인했다(`05a-s4/joint.log`). 이번 설치는 그 조합과 같은 지문들(릴리스 목록 `d23cb2d4…`, 키트 `7c91f4ff…`, 카탈로그 CLI `41cac7ff…`)이다.
3. **고정 PUT·DELETE**: 실제 방에서 하지 않았다(지시대로).
4. **게이트웨이 로그**: 재시작(22:44:29) 뒤 `gateway.log`·`gateway.error.log` 오류·Traceback 0줄. 프로필 6개 `hejo connected`, 디스코드 연결 유지. 로그 본문은 열람하지 않고 줄 수와 식별자 없는 구절만 확인했다.

### W5.4 산출물

- 스크립트·로그: `<W5 산출물>`(`observe_w5.py`, `apply_w5.py`, `observations.json`, `apply.log`·`apply.exit`(종료 0), `apply-logs/`(단계 로그·단계 JSON), 두 릴리스 인벤토리, `real-after.txt`, `new-receipt.sha256`, 리허설 `rehearsal.log`·`w5_rehearsal.py`), 번들 `bundle-src/`. **`w5-evidence.sha256`**(25개): SHA-256 `c2c9ef413d35fa82562c79468958b2e19f899aaec1ec036140456f054feeca59`.
- 복원점: 백업 `room-w5-a307916eaad3`(위치 위). 복원 방법: 서비스 `bootout` → 현재(새) 설치된 배포기로 백업의 키트를 일반 갱신(`hermes-team-kit-deploy apply --root <HOME> --bundle <백업>/kit`) → `<HOME>/bin/hermes-room-catalog` 삭제 → `d0a2e9c7…` 확인 → `<공용 릴리스 폴더>/97646a8108f9-room-w2/hejo/install/hejo-install --home <HOME>`·`--check` → `bootstrap`. 이 순서를 격리 홈에서 리허설로 확인했다.
- `/tmp/hjs0.*` 임시 폴더 0개, S4 작업본 변경 0건. 기존 브랜치·다른 세션 증거 변경 없음.

## W6 · 서버 Mac 앱 0.2.16 교체와 실물 관측

작성: 구현 담당 · 2026-12-02(KST 22:50~23:00) · 인계 `handoff-w6.md` 1판 AC-W6-a~c. 서버 문·키트 변경, 게이트웨이 재시작, 푸시, 비밀 파일·키체인 열람, 실제 Slack·고객 메시지, 실제 방 고정 쓰기, 새 방 요청 만들기는 없었다. 경로는 자리표시자(`<사용자 폴더>`·`<W4 작업본>`)만 쓴다. 증거: `<W4 작업본>/.build/w6/`(`observations.txt`, `appcast-v0.2.16.xml`, `w6-evidence.sha256`의 SHA-256 `aa260f85078a864e998ad1f266568bea3e087e96cf1042ec356634f375397ba3`).

### W6.1 AC-W6-a 앱 교체: 성공, 되돌림 사용 안 함

- 게시 확인: `git ls-remote github` `main`·`v0.2.16` 모두 `3546d2c…`, GitHub 릴리스 `v0.2.16`은 초안 아님·최신, 자산 `hejo-0.2.16-arm64.zip`(7,303,562바이트)과 `appcast.xml`.
- **받은 ZIP의 SHA-256 = `685f4c1a141c0b5144270172b230b9be6990b509a2e229f27cb19c7682135c07`** (prepared.json과 일치). 압축을 푼 앱: 버전 0.2.16·빌드 18, `BuildInfo` `dirty:false` 트리 `06fd2bb8…`, `codesign --verify --strict` 통과.
- **Sparkle 서명**: `prepared.json`의 서명을 공개 키 `a829ivqw…`로 Ed25519 직접 검증해 통과(앱의 `SUPublicEDKey`도 같은 값, appcast의 `edSignature`·길이도 일치). 인계서가 지정한 `sign_update --verify`는 서명 키를 키체인에서 읽는 도구라 키체인 열람 금지에 따라 쓰지 않았다(공개 키 검증으로 대체).
- 설치된 앱과 새 앱의 지정 요구(designated requirement)가 같다(같은 인증서 잎). 그래서 기존 앱이 키체인에 저장한 자격에 계속 접근한다.
- 교체: 설치 전 `/Applications/hejo.app`은 0.2.13(빌드 15), 실행 1개. AppleScript `quit`로 정상 종료(프로세스 사라짐 확인) → 옛 앱을 `<사용자 폴더>/Library/Application Support/hejo-backups/hejo-0.2.13-before-0.2.16-20261202-225327.app`로 이동 → 새 앱을 `ditto`로 설치·`codesign --verify --strict` 통과 → `open`.
- 실행 뒤: 버전 0.2.16/18, **프로세스 1개**(PID 85606), 상태 아이콘 메뉴에 "hejo 0.2.16 (빌드 18)", **문 연결**: 앱 프로세스의 `127.0.0.1:47820`(서버 문) ESTABLISHED 1건. 게이트웨이 로그의 접속 줄은 남지 않는 구조라(문이 접속 줄을 기록하지 않음) 소켓으로 확인했다. 실행 뒤 `gateway.log`·`gateway.error.log` 오류 0줄.
- **백업 앱은 보존 중**이다(계획 담당 판정 뒤 삭제). 되돌릴 때: 앱 종료 → `/Applications/hejo.app` 삭제 → 백업 앱을 같은 이름으로 이동.

### W6.2 AC-W6-b 방 선반 실물 확인(접근성 권한 이미 있음)

접근성 권한(`UI elements enabled = true`)이 이미 있었고 권한 요청 창은 뜨지 않았다(설정 중에 보인 두 번째 창은 앱 자체의 알림 카드였다). 읽기 전용 조작만 했다: 상태 아이콘 → "설정…" → "작업실" 탭 → "방 선반" 구분 → 방 선택 → 스레드 선택. 방·직원 제목, 항목 이름은 기록하지 않았다.

- 방 5개 중 스레드가 있는 방은 1개였다. 그 방에서 스레드 하나를 고르자 **표에 43행**이 나타났다. 상태 문구는 비었다(오류·빈 결과 안내가 없음). 화면의 항목은 인증된 사장 보기 GET이 200으로 돌려준 목록을 그린 것이다(앱은 오류·비어 있음에서 각각 다른 안내 문구를 보인다).
- **고정 단추 43개가 보인다**(모두 "고정" = 아직 고정된 것 없음). 문이 `pinned`를 보냈다는 뜻이다. **고정 단추는 누르지 않았다.**
- **"문 쪽 기록에서 응답 코드 확인"은 할 수 없다**: 문은 GET 접근 기록을 남기지 않고 GET은 기록장에 쓰지 않는다(`seq` 불변). 서버 쪽 기록 대신 앱 화면(43행·단추 43개·오류 문구 없음)과 로그 오류 0줄로 갈음했다. W5에서 [미실행]이던 "인증된 사장 보기 GET 200, 항목 1개 이상"이 이 화면 관측으로 충족된다(앱 0.2.16이 기존 기기 자격으로 직접 호출).
- 조작 뒤 설정 창을 닫았고 앱은 정상(프로세스 1개).

### W6.3 AC-W6-c 수동 관측: [미실행·발생 없음]

- W5 재시작(22:44 KST) 뒤 기록장(`seq` 2793이 마지막, 마지막 행 시각 21:12 KST)에 **새 행이 0건**이다. W2b 재시작(17:30) 뒤로 넓혀도 방 요청 흐름 행은 0건(일반 메시지 26건뿐)이다.
- 따라서 **방 요청 디스코드 미러**와 **디스코드 클릭 미승인**은 관측할 질문이 없다. 디스코드 보낸 기록 파일(`sent.jsonl`)의 마지막 쓰기도 21:12 KST로 재시작 뒤 쓰기 0건이다. 두 항목 모두 [미실행·발생 없음]이다. 격리 시험(`test_room_request_record_path.py`)이 같은 동작을 확인해 두었다.
- **독립 검토 6**(대기열에 들어간 사장 글의 방 요청 범위 넷째 값=스레드): 재시작 뒤 사장 글 자체가 없어 [미실행·발생 없음]이다.
- 새 요청을 일부러 만들지 않았다.

### W6.4 남은 것

- 교체 앱 백업 `hejo-0.2.13-before-0.2.16-20261202-225327.app`은 계획 담당 판정 뒤 삭제한다.
- 방 요청 미러·독립 검토 6은 실제 방 요청 질문이나 대기열 사장 글이 생겼을 때 읽기만으로 확인할 수 있다(기록장 `room_request_v1` 행 수와 `sent.jsonl` 시각).
