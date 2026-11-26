# [설계 인계: HEJO-AUTOLOAD TASK-03·04 / 후속 시험 보완과 실제 설정 변경 조사]

0. **기준**: base_commit 공개판 `df46dbefa5f26544ec20f3a861a4b16870b4b93f`(`github/main`, 2026-11-26 원격 tip과 같음을 읽기로 확인) / 작성 2026-11-26 / 승인: 사용자 "이거도 진행하자"(2026-11-26) / 운영 모드: 교차 모델
1. **공식 문서**: [verdict.md](verdict.md) 7차 V-13, 1·2차 V-2, [tasks.md](tasks.md) TASK-03·04, 수락 시험 [HEJO-AUTOLOAD](../../../tests/acceptance/HEJO-AUTOLOAD.md) AT-ALD-13·26.

## TASK-03 — `root-only` 시험의 간헐 실패(V-13)

2. **요구와 완료 조건**
   - [확인] `app/Tests/HistoryAutoloadHarness.swift`의 `root-only`는 `ConversationView`를 만든 직후부터 요청 수를 센다. 실패한 실행에서 선택 스레드 원문 조회가 2번 나갔고, 그 사이에 다른 스레드(방의 최신 스레드)의 선택 갱신이 끼었다(검증 담당 로그 `acceptance-v10.log`). 5a4b3f7에서 4번 중 2번 실패.
   - [가정] 화면 생성 때 방의 최신 스레드가 선택되면서 진행 중이던 원문 조회가 취소되고, 새 선택에서 다시 요청된다. 먼저 이 가정을 요청 기록과 코드로 확인한다. 틀리면(같은 상태에서 실제로 중복 요청이 나가면) 제품 결함이므로 고치지 말고 멈추고 보고한다.
   - 고칠 것: 시험이 선택·갱신이 가라앉은 뒤(선택 고정, 조정자 한가, 갱신 중 아님)의 요청 기록을 기준으로 세게 한다. AT-ALD-13·26의 기대값(원문 조회 1건, 이전 쪽 커서 요청 0건)은 그대로다.
   - 완료 조건: `root-only` 단독 20회 연속 통과. 변형 점검 1건: 제품에서 원문 중복 방지 조건(예: `needsLoad`의 원문 상주 확인)을 빼면 시험이 실패함을 보이고 되돌린다.
3. **범위**: `app/Tests/HistoryAutoloadHarness.swift`(필요하면 `app/Tests/HistoryAutoloadFixture.py`). 제품 코드 변경 없음.

## TASK-04 — 앱 시험이 실제 hejo 설정 폴더를 바꿈(V-2)

2. **요구와 완료 조건**
   - [확인] `app/scripts/test.sh`는 시작과 끝에 `app/Tests/settings_guard.py`로 실제 `~/Library/Application Support/hejo` 폴더 전체와 `~/Library/Preferences/app-tests.plist`의 메타데이터(lstat)만 비교한다. 기준판과 후보 모두 끝에서 `Real settings metadata changed`로 종료 1이다(구현 담당 `final-settings-diff.log`, `v9-complete-app.log`).
   - [확인] 2026-11-26 09:17에 설치된 hejo 앱 프로세스는 없었고, 그 폴더와 `hejo-local.json`의 수정 시각은 23:55:34였다(전날 밤 앱 시험 시간대). 90초 동안 변화 없음. 따라서 바꾸는 주체는 실행 중인 설치 앱이 아니라 시험일 가능성이 높다.
   - [확인] 실제 폴더를 기본값으로 쓰는 코드: `AppIdentity.support`(`app/Sources/LocalStore.swift` 4-11행), `LocalStore.init(directory:)` 기본값(84행), `HookBridge`(46행 `events`), `Monitor`(22행 `events`), `AppDelegate`(45-46행). 이 기본값을 쓰는 시험 후보: `PetWindowTests`, `WorkMonitorTests`, `DashboardTests`, `Task17Tests`, `CalendarTests`, `ThreeTapLatencyHarness`, `PetPositionManual`, 그리고 `Tests/test_hooks.py`.
   - 할 일: (가) 시험 단계마다 위 두 경로의 lstat 메타데이터만 기록해 어느 단계가 바꾸는지 좁힌다. 파일 내용은 열지 않는다. (나) 그 단계에서 실제 폴더를 쓰는 코드 경로를 찾는다. (다) 시험이 임시 폴더를 쓰도록 고친다. 방법은 시험 쪽에서 기존 주입 지점(`directory:`, `eventRoot:`, `destination:`)을 넘기는 것을 먼저 쓰고, 제품 기본값을 바꿔야 하면 멈추고 보고한다.
   - 실제 폴더 보호: 조사 전에 실제 폴더를 0700 임시 폴더로 통째 복사(`ditto`)해 두고 내용은 열지 않는다. 끝나면 실제 폴더를 되돌리지 말고(사장 앱이 쓰는 값일 수 있음) 복사본 경로만 보고한다. 복사본은 사장 확인 뒤 지운다.
   - 완료 조건: 고친 커밋에서 `bash app/scripts/test.sh`의 끝 검사가 `ACTUAL_SETTINGS_METADATA_UNCHANGED`를 출력한다. 앞선 시험이 기존 임시 사용자 폴더 문제(네트워크 fixture의 자격 증명 저장 상태)로 먼저 멈추면, 그 사실을 적고 나머지 단계를 분리 실행해 각 단계 전후 메타데이터가 같음을 보인다.
3. **범위**: `app/Tests/`. 제품 코드는 원인이 시험 전용 진입점에 있을 때만, 그리고 동작이 바뀌지 않는 주입 인자 추가에 한한다(그 밖이면 멈추고 보고).

## 공통

4. **유지할 계약**: 수락 시험 기대값, 실제 설정 보호 검사(`settings_guard.py`)의 대상과 엄격도(완화 금지), 문(gate)·schemas·install 무변경.
5. **위험도**: TASK-03 경미(시험만), TASK-04 일반(사장 실제 앱 폴더 관련). 필요한 증거 수준 3.
6. **작업 위치**: `github/main` `df46dbe`에서 새 worktree를 만든다. 경로·브랜치는 추적하지 않는 `AGENTS.local.md`의 HEJO-AUTOLOAD 후속 줄을 따른다. 한 브랜치에 TASK-03, TASK-04를 각각 다른 커밋으로 올린다(push 금지). 작업 문서(`impl-report.md`의 "후속 TASK-03·04" 절)는 계획 폴더에 쓴다.
7. **실행할 검사**: TASK-03 완료 조건, TASK-04 완료 조건, `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py`(69개), `bash scripts/test.sh`(기준과 실패 목록 비교), `python scripts/scan_private.py`. 실제 설정·비밀 파일 내용은 열지 않는다.
8. **병렬 갈래**: 없음(갈래 2개, 3개 미만).
