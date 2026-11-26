# HEJO-TELEGRAM-REMOVE 검증 판정

## 1회 (2026-11-25) — TASK-01·02: 미완료 (보류, 환경 원인)

- 검증 조건: 교차 모델(계획·검증 Claude, 구현 Codex). 대상: [impl-report.md](impl-report.md), 두 worktree `hejo-telegram-remove-public-20261125`(기준 `c22e677`)·`hejo-telegram-remove-ops-20261125`(기준 `7617b0d`).
- 직접 확인:
  - 두 worktree 추적 파일 변경 0(`git status --short` 빈 출력). P·Q 커밋 없음. 플러그인 수집 증거("변경 파일 없음")와 일치. 개발 main 작업 폴더 `gate/` 5개 경로도 그대로(되돌리기 미실행, 보고와 일치).
  - 기준선 증거 파일이 `.build/telegram-remove/`에 있음(baseline-*.txt, pytest-baseline-*.xml, exit-codes.txt).
  - `df -h`: 시스템 데이터 볼륨(`/System/Volumes/Data`, TMPDIR·홈·`~/.hermes`가 있는 곳) 여유 233 MiB(100%). 작업 볼륨 `/Volumes/ServerData`는 여유 772 GiB. 이어서 검증 셸이 임시 파일을 만들지 못해(ENOSPC) 더 이상의 명령 실행이 불가능했다.
- 설계 적합성(4.2): 판정 대상 변경 없음. 설계·수락 시험 결함은 관측되지 않았다. 구현 담당이 AT-HTR-32 (c1)·(a)의 "기준선이 깨지면 고치기 전에 멈춤" 조건을 지켜 멈춘 것은 인계서대로다.
- 원인 분류(10-planning 7절): **환경·외부 시스템 차이** — 시스템 디스크 가득 참. 운영판 기준선 pytest errors 413, 앱 빌드·시험의 `No space left on device`는 이 원인으로 설명된다.
- 열린 항목(디스크 해소 뒤 확인): 공개판 필수 시험 `test_at_hd_46_follow_once_per_post_and_retry_after_failure`가 기준선에서 상태 프레임 1건 초과로 반복 실패. 디스크 압박에 의한 타이밍 문제인지 기존 경쟁 조건인지 미확정. 여유 공간 확보 뒤 기준선에서 다시 실패하면 계획 담당이 원인(시험 오류 / 구현 오류)을 판단하고, 이 작업 범위 밖의 기존 결함이면 사용자 결정으로 올린다. 공개판 `test_at_hf_08[True]`(선택 모듈 `hermes_facility` 없음)는 (a) 목록 밖 기존 실패로 (c3) 허용 대상.
- 위험: 같은 볼륨에 운영 Hermes 홈(`~/.hermes`: 기록장·세션 DB·로그)이 있어 운영 게이트웨이 쓰기 실패 위험이 있다. 에이전트는 사용자 확인 없이 파일을 지우지 않는다.
- 다음: 사용자가 시스템 디스크 여유 공간을 확보(권장 최소 20 GiB — 앱 빌드·전체 시험·임시 파일 여유, 근거: 이번 실패 시점 TMPDIR 사용량 3.8 GiB와 Swift 빌드 중간 파일) → 구현 담당이 인계서 9(0) 기준선부터 다시 실행(기존 worktree 재사용, 기준선 재측정).

## 2회 (2026-11-26) — TASK-01·02: 완료

1. 판정: **완료**(TASK-01 공개판·TASK-02 운영판 범위). TASK-03(서버 적용)·TASK-04(공개 푸시·현재 명세 반영·새 앱 배포)는 남아 있다.
2. 검증 조건: 교차 모델(계획·검증 Claude, 구현 Codex), 별도 대화. 검토한 코드 상태:
   - 공개판 P `774c36169b03a58114a0908e363e74904a8101ba`(부모 `c22e677` = `github/main` tip, ls-remote 확인), worktree `hejo-telegram-remove-public-20261125`, 37개 경로.
   - 운영판 Q `adf54d76c967707078f19c7dab09d8a50f44d489`(부모 `7617b0d`), worktree `hejo-telegram-remove-ops-20261125`, 37개 경로.
   - 두 worktree 모두 `git status --short` 빈 출력. 플러그인 수집 증거의 "변경 없음"은 호스트 배정 worktree(`role-workflow/45-ed2e4abe`)를 본 것이고, 인계서가 지정한 작업 worktree는 위 둘이라 불일치가 아니다.
3. 설계 적합성(4.2): 적합. 문 등록은 discord와 hejo만 남고(AT-HTR-01), 옛 앱의 텔레그램 프레임은 서버의 기존 `unexpected_frame` 경로(ref 일치)로 처리되며 연결이 유지된다(AT-HTR-05·06). 앱은 `welcome`마다 discord 조회 1건을 유지한다(`GateClient.swift`, `network_fixture.py`·`history_baseline.py` 단언, AT-HTR-22). 텔레그램 저장 위치는 읽기·쓰기·생성 0(AT-HTR-03, 감사 훅). 안내판은 정의 6종과 참조만 빠졌다(AT-HTR-04, 기준판 JSON에서 그 키만 뺀 것과 같음). 설계 2절의 유지 항목(`gate/buttons.py` `platform.telegram.*` 번역 키)은 그대로다. 운영판에서만 지운 `expected_lead`/`room_lead_changed` 입장 검사는 생산자가 `telegram_comments.py`뿐(Q 이전 트리 검색)이라 댓글 기능과 함께 지우는 것이 맞다. 설계와 달라진 점 없음.
4. 직접 확인한 것:
   - diff 정독: `gate/{__init__,adapter,server,rooms}.py`, 앱 `GateClient`·`AppDelegate`·`PetSettingsWindow`·`DiscordTests`·`HistoryBaseline`, `network_fixture.py`, `history_baseline.py`, `test_discord.py`, `HEJO-DISCORD.md`(디스코드 개정 표 각 행과 일치), `test_slack_move_gate.py`, 새 `test_telegram_remove.py`.
   - 수락 시험 원본 무변경: 두 worktree의 `tests/acceptance/HEJO-TELEGRAM-REMOVE.md`가 개발 main HEAD와 같다. `test_discord.py`는 251행과 `test_at_hd_34_*` 삭제뿐이며 두 판이 바이트 동일하다. AT-HD-37 기대 문구는 기존 시험 597행과 일치한다.
   - 남은 `telegram` 검색: 설계상 유지되는 번역 키와 TASK-04 대상(`docs/ARCHITECTURE.md`, 공개판 `docs/spec/current/hejo-discord.md`)만 남았다.
   - AT-HTR-32 (a) 직접 실행(두 판, 구현 담당과 같은 시험 환경): `test_telegram_remove.py`+`test_discord.py`+`test_slack_move_gate.py`+`test_delivery_parity.py` 각 판 100 passed, 종료 0. `-m gate.tests.gateway_delivery` 종료 0. `import gate.tests.history_baseline` 종료 0.
   - (b) 런타임 venv `scripts/scan_private.py` 두 판 종료 0.
   - (c) 구현 담당의 기준선·변경 후 JUnit을 직접 다시 비교: errors·skipped 0. 빠진 노드는 `test_telegram`·`test_telegram_comments`(운영판)·`test_at_hd_34_both_windows_reflect_only_other_ingress`뿐이고, 추가는 `test_telegram_remove`뿐이다. 남은 실패는 공개판 `test_gate_foundation::test_at_hf_08[True]`, 운영판 `test_google_bundle::test_process_death_after_kit_switch_is_detected_on_rerun` 각 1건이며 둘 다 기준선 실패 집합에 있고 (a) 목록 밖이다 → (c1)~(c4) 충족.
   - 앱(AT-HTR-20~22, AT-HD-50~53): 공개판 `build.sh` 종료 0. `test.sh`는 1회차에서 AT89(행 페이드 애니메이션)로 종료 1, 2회차 종료 0, `AT-HD-50~53 PASS`. `network_fixture.py` 종료 0, `AT-HTR-22 PASS`. 운영판은 `build.sh` 종료 0이고 `AT-HD-50~53 PASS`이지만, `test.sh`가 두 번 모두 `AT-UC-32 four word-only judgment buttons without image`로 종료 1이었다(구현 담당 재실행은 종료 0). 그래서 운영판 기준판 `7617b0d`를 임시 worktree에서 두 번 돌렸고 1회 종료 0, 1회 같은 AT-UC-32로 종료 1이었다 → 이번 변경의 회귀가 아니라 원래 있던 불안정한 시험이다. 임시 worktree는 지웠다.
   - (d) 운영판 Google 호환 검사·임시 조립 증거(`after-google-compat.txt`, `after-release*.txt`): 조립본에 `telegram*.py`와 `app/`이 없음을 확인하는 명령이 종료 0.
   - REQ-08: 개발 main `git status --short -- gate/` 빈 출력.
   - 증거 수준: 두 판 1(빌드)·2(대역 통합), 운영판 조립 3. 인계서가 요구한 수준에 도달했다. 실제 서버 실행(4)은 TASK-03 범위다.
   - 검증 로그: 개발 main `.build/telegram-remove-verify/`(기준판 재현 `base-app1·2.txt`, 운영판 `ops-app3.txt`). 이전 실행 로그 일부는 검증 중 `/tmp`가 정리되면서 사라졌고, 위 결과는 실행 당시의 출력이다.
5. 지적:
   - 차단: 없음.
   - 비차단: 없음.
   - 기술 부채: TD-1 앱 UI 시험 AT-UC-32(운영판·기준판 모두)와 AT89(공개판)가 가끔 실패한다. 이번 변경과 무관하며 기록만 한다. 따로 고칠 때는 해당 UI 시험의 레이아웃 대기 조건을 보면 된다.
6. 기획설계로 넘긴 것: 없음.
7. 미검증 범위와 남은 위험:
   - AT-HTR-02를 제외 없이 다시 실행하는 일은 TASK-04에서 ARCHITECTURE·현재 명세를 갱신한 뒤에 한다.
   - 임시 조립본의 `RELEASE`는 Q가 아니라 기준 커밋을 표시한다(커밋 전에 조립). TASK-03에서는 Q로 새 불변 릴리스를 조립한다.
   - 서버 적용(AT-HTR-40~45, M1·M2)은 아직 실행하지 않았다.
8. 미완료 원인: 해당 없음.
9. 현재 명세 반영 요청(TASK-04, 계획 담당): 공개판 `docs/ARCHITECTURE.md` 40·45·60행의 텔레그램 항목, `docs/spec/current/hejo-discord.md` REQ-HD-08(`hello.features` = `rooms`·`discord`, 텔레그램 구역 문구 삭제)을 반영한다. 반영 뒤 AT-HTR-02를 제외 없이 실행하고 공개 푸시를 진행한다.

## 3회 (2026-11-26) — TASK-03: 미완료 (리허설에서 멈춤, 설계 오류)

1. 판정: **미완료**. 운영 변경 0. 리허설 AT-HTR-43이 첫 명령에서 멈췄고, 인계서 9(0)대로 운영 단계에 들어가지 않았다.
2. 검증 조건: 교차 모델. 대상: [impl-report.md](impl-report.md) 3회, 인계서 [handoff-task03.md](handoff-task03.md) 1판, 증거 `.build/telegram-remove/task03/rehearsal*.json`(0700/0600). 코드 변경 없음(플러그인 수집 "변경 없음"과 일치).
3. 설계 적합성(4.2): **결함**. 1판이 리허설 명령을 `HERMES_HOME=<임시> hermes config …`로 정했는데, 이 Hermes 설치에서는 그 형식이 동작하지 않는다.
   - Hermes 실행기는 PM 스토어 Python으로 뜬다. 의존성 환경은 `<HERMES_HOME>/installs/<키>`에서 찾는다(`pm/environments.py` `dependency_home_root`·`activate_dependencies`). 임시 루트에는 그 환경이 없어 `_require_own_dependencies`가 "no dependency environment is committed for this install"로 거부한다.
   - 구현 오류가 아니다. 구현 담당이 멈춘 것은 인계서대로다.
4. 직접 확인한 것(검증 담당이 임시 홈 `/tmp/htr-rh.*`(0700)에서 실행한 뒤 삭제):
   - `hermes --print-runtime-command`가 돌려주는 스크립트를 실행 환경 venv Python(`environments/aad19c97…/venv/bin/python -I -c`)으로 실행했다.
   - 결과: get(키 없음) 종료 1 "Config key not set" → set false 종료 0 → get "false" 종료 0 → unset 종료 0 → get 종료 1. 첫 실행 때 의존성이 임시 루트 안(`installs/`·`cache/uv`)에만 준비됐다.
   - 실행 뒤 `find ~/.hermes -maxdepth 3 -newermt '-4 minutes'`(logs·sessions·shared 제외) 결과가 비어 있음 → 운영 홈 쓰기 0.
   - 운영 홈 기본 명령 `hermes config …`는 기존 환경을 그대로 쓰므로 이 문제가 없다.
5. 지적: V3-01(차단, 보낼 곳: 기획설계) — 인계서 9(0) 리허설 명령 형식. **처분: 수정** — 인계서 2판에서 위 실행 형식, 기대 출력, 운영 홈 쓰기 0 확인을 넣었다.
   추가 보완(설계): `hermes config set`이 config.yaml을 다시 쓰면 형식이 바뀌어 unset만으로는 바이트가 원래대로 돌아오지 않을 수 있다. 그래서 (4)에 config.yaml 바이트 복사를 넣고, [롤백]에 해시가 다르면 복사본으로 복원하는 단계를 넣었다.
6. 기획설계로 넘긴 것: V3-01(수정 완료, 2판).
7. 미검증 범위: 9(1)~(9) 전부, AT-HTR-40~42, M1.
8. 원인 분류(10-planning 7절): **설계 오류**(인계서 명령 형식이 실제 Hermes PM 실행 경로와 맞지 않음). 완료까지 남은 조건: 2판으로 리허설을 처음부터 통과한 뒤 9(1)~(9)를 실행하고, 확인 항목 통과와 사장 M1을 받는다.

## 4회 (2026-11-26) — TASK-03 리허설: AT-HTR-43 통과 판정, 운영 단계 미착수

1. 판정: **미완료**(운영 단계 9(1)~(9) 미실행). 다만 AT-HTR-43 리허설은 **통과**로 판정한다.
2. 검증 조건: 교차 모델. 대상: impl-report 4회, 인계서 2판, 증거 `.build/telegram-remove/task03/rehearsal-v2*.json`. 코드 변경 없음.
3. 설계 적합성(4.2): **결함 V4-01**(보낼 곳: 기획설계). 2판이 운영 홈 무쓰기를 `find ~/.hermes -maxdepth 3 -newermt`(logs·sessions·shared 제외) 0건으로 판정하게 했는데, 운영 게이트웨이·cron이 이 범위를 계속 쓴다. 그래서 리허설이 쓴 것과 구분할 수 없는 기준이었다.
4. 직접 확인한 것:
   - 증거 파일의 기능 결과: get/set/get/unset/get 종료 1/0/0/0/1, 키 응답이 키 없음 → false → 키 없음. 백업·삭제·복원 뒤 목록·sha256·권한이 최초와 같고 config.yaml도 같다.
   - 리허설 구간(증거 파일 시각 08:37~08:44) 전후에 ~/.hermes에서 바뀐 경로는 state.db(-wal), profiles/*/state·runtime·cron·memories, cron/ticker_*, cache/*catalog*, channel_directory.json, spawn-ledger.json 등이었다. 모두 돌고 있는 게이트웨이·cron이 쓰는 경로다.
   - hermes 명령이 쓸 수 있는 경로는 바뀌지 않았다: config.yaml mtime 2026-11-22, installs/ 아래 08:30 이후 변경 0건(`find -newermt`), selected.json 2026-11-03, hejo/telegram.json 2026-11-24. shared/hejo/telegram/은 08:11이 마지막(리허설 전, 운영 문의 정상 쓰기).
   - 따라서 리허설의 운영 홈 쓰기 0으로 본다.
5. 지적: V4-01 차단 → **처분: 수정**(인계서 3판 — 판정 대상을 위 경로로 한정하고 AT-HTR-43 통과를 기록, 9(1)부터 진행). 구현 지적 없음. 구현 담당이 기준을 충족 못 했다고 멈춘 것은 맞는 행동이었다.
6. 관찰(9(1) 관련): 08:40~08:43 사이 state.db·sessions 쓰기가 있었다 → 그때 대화가 오가고 있었다. 9(1) 유휴 확인이 그대로 적용된다(유휴 아니면 멈춤).
7. 원인 분류: **설계 오류**(무쓰기 판정 기준). 완료까지 남은 조건: 9(1)~(9), AT-HTR-40~42, M1.

## 5회 (2026-11-26) — TASK-03 운영 적용 시도 → 롤백: 미완료 (설계 오류 — 서버 수락 기준)

1. 판정: **미완료**. 운영은 7617b0d로 되돌아가 있다(롤백 검증 AT-HTR-44 통과). 구현 담당이 판정 기준대로 멈추고 되돌린 것은 인계서대로다.
2. 검증 조건: 교차 모델. 대상: impl-report 5회, 인계서 3판, 증거 `.build/telegram-remove/task03/*-v5*`. 코드 변경 없음.
3. 설계 적합성(4.2): **결함 2건.** Q 자체는 기대대로 동작했다(디스코드·hejo·Slack·photon 연결, capabilities 200, 텔레그램 연결 0, Hermes 비활성 경고 1회). 실패로 판정된 두 기준이 실제 서버 동작과 맞지 않았다.
   - V5-01 AT-HTR-40 "`telegram` 없음": Hermes `gateway/status.py`는 이전 파일을 읽어 고치고, 최상위(`:` 없는) 플랫폼 키를 지우지 않는다. 그래서 끈 플랫폼은 이전 게이트웨이의 `writer_pid`와 `disconnected` 상태로 영구히 남는다. 실측(검증 담당이 `gateway_state.json` 구조 확인): 플랫폼마다 `writer_pid` 기록이 있음.
   - V5-02 AT-HTR-42 "새 ERROR 0": Q 구간 ERROR 3건은 `hejo_primary_unavailable` 2건과 그에 따른 cron 전달 실패 1건이다. 검증 담당이 `gateway.error.log` 이력을 집계한 결과, 이 오류는 7617b0d와 그 이전 운영에서 2026-11-23부터 거의 매시간 1~6건 반복된다(오늘 07시에도 1건). 그중 08:51:35 건은 롤백 내림 시각과 같다. 이번 변경이 만든 오류가 아니다.
4. 직접 확인한 것: 위 로그 구간 추출(offset 기준), 과거 시간대별 집계, Hermes status 병합 코드, 현재 설치 링크 = 7617b0d, `gateway_state.json` 모든 플랫폼이 현재 pid 38140으로 connected, 백업 폴더 `telegram-remove-20261125` 존재. 롤백 때 unset만으로는 config.yaml 바이트가 원래와 달랐고, 3판에서 넣은 바이트 복사본으로 복원됐다(그 보완이 실제로 필요했음).
5. 지적과 처분:
   - V5-01·V5-02(차단, 기획설계) → **수정**:
     - 수락 시험 4판: AT-HTR-40은 현재 pid가 쓴 telegram 항목만 금지한다. AT-HTR-42는 재시작 전 24시간 기준 종류 밖의 새 ERROR 0, Traceback 0으로 바꿨다.
     - 인계서 4판: 기준 구간 기록 (0'), 5회 릴리스 재사용, 새 백업 폴더 `telegram-remove-20261126`, 두 서비스를 다 올린 뒤 확인.
   - 개발 main의 수락 시험 원본만 고쳤다. 서버 확인 행은 코드 시험이 아니어서 P·Q의 md 사본은 TASK-04 문서 갱신 때 맞춘다.
   - 기술 부채 TD-2(이번 작업 범위 밖, 기존 결함): 프로필 hejo가 대표 hejo로 전달하지 못하는 `hejo_primary_unavailable`가 운영에서 시간마다 발생한다. cron 전달이 독립 실행으로 바뀌고 시스템 알림도 실패한다. 별도 작업 후보로 사용자에게 보고한다.
6. 원인 분류: **설계 오류**(서버 수락 기준이 Hermes 상태 파일 동작과 기존 오류 수준을 반영하지 않음). 완료까지 남은 조건: 인계서 4판으로 9(1)~(9)를 통과하고 사장 M1을 받는다.

## 6회 (2026-11-26) — TASK-03 재적용 전 멈춤: 미완료 (설계 오류 — 조립본 대조 기준)

1. 판정: **미완료**. 운영 변경 0(운영 = 7617b0d, 링크 6개·영수증 일치). 9(1) 사전 확인은 통과했다.
2. 검증 조건: 교차 모델. 대상: impl-report 6회, 인계서 4판, 증거 `preflight-v6.json`·`release-integrity-v6.json`·`release-evidence-v6.json`.
3. 설계 적합성(4.2): **결함 V6-01**(기획설계). 4판 9(2)는 "release-v5 기록의 목록 sha256"과 대조하라고 했는데, 그 기록은 5회 증거에 없다. 계획 담당이 증거를 확인하지 않고 쓴 기준이다. 구현 담당이 대조할 수 없다며 멈춘 것은 맞다.
4. 직접 확인한 것: 조립본 `adf54d76c967-telegram-remove/hejo`에서 .pyc가 아닌 파일 51개 = Q 기대 목록 51개이고 바이트가 일치한다(구현 담당 대조, 기대·관측 manifest `bec08d5c…` 동일). 추가 21개는 모두 `.pyc`(검증 담당 find 확인). .pyc가 아닌 파일 중 RELEASE보다 나중에 바뀐 것은 0개다. 현재 운영 7617b0d 릴리스에도 .pyc가 23개 있어, 실행 캐시가 생기는 것은 정상이다. RELEASE = Q, telegram*.py 0개, 조립본 import 종료 0.
5. 지적: V6-01(차단) → **수정**: 인계서 5판에서 대조 기준을 "Q 기대 파일 바이트 일치 + 추가는 .pyc만"으로 바꾸고, 9(2) 통과를 기록했다. 구현 지적 없음.
6. 원인 분류: **설계 오류**. 남은 조건: 인계서 5판 (0')부터 (9)까지 통과, 사장 M1.

## 7회 (2026-11-26) — TASK-03 운영 적용: 자동 확인 통과, 사장 M1 대기 (부분 완료)

1. 판정: **부분 완료**. AT-HTR-40·41·42는 통과했다. 남은 것은 실물 확인 M1(사장)뿐이다. 원인 분류: 미완료 원인 없음 — 남은 조건이 사장 확인이다.
2. 검증 조건: 교차 모델. 대상: impl-report 7회, 인계서 5판, 증거 `preflight-v7.json`·`error-baseline-v7.json`·`operation-v7.jsonl`·`final-v7.json`·`postcheck-v7.json`.
3. 설계 적합성(4.2): 적합. 서버 문은 Q로 돌고, Hermes 텔레그램은 꺼졌고, hejo 텔레그램 자료는 백업된 뒤 원래 위치에서 사라졌다. 순서(끄기 → 설치 → 삭제 → 올림)는 design 4절대로다.
4. 검증 담당이 직접 확인한 것(읽기만):
   - 설치 링크 6개 모두 `adf54d76c967-telegram-remove/hejo/gate`, 조립본 RELEASE = `adf54d76c967707078f19c7dab09d8a50f44d489`.
   - `hermes config get platforms.telegram.enabled` = `false`.
   - `~/.hermes/hejo/telegram.json`과 `~/.hermes/shared/hejo/telegram`이 없다(재시작 뒤 다시 생기지 않음). 백업 폴더 `telegram-remove-20261125`·`-20261126`이 모두 0700으로 있다.
   - `gateway_state.json`: 현재 pid 44612가 slack·photon·hejo·discord·프로필 hejo 5개를 connected로 썼다. telegram은 이전 pid의 disconnected 항목 하나뿐이다 → AT-HTR-40(4판) 충족.
   - 로그(기준 offset 이후): 유일한 ERROR는 09:01:16 `hejo_primary_unavailable` 1건이다. 이전 게이트웨이(7617b0d)를 내리는 중에 났고(09:01:17 telegram disconnected보다 앞), 기준 구간에 있던 종류(TD-2)다. 새 게이트웨이 시작(09:01:34) 뒤에는 ERROR·Traceback 0, 텔레그램 줄은 Hermes "explicitly disabled" 경고 1줄뿐, 디스코드 연결 줄이 있다 → AT-HTR-42 충족.
   - capabilities HTTP 200·history-v1, 허브 PID 불변, 백업 해시 일치는 증거 파일 기준이다(재현하지 않음).
5. 지적: 없음. 기술 부채 TD-2(기존 `hejo_primary_unavailable`)는 그대로 남아 있다.
6. 남은 조건: 사장 M1(디스코드 방 채널에 직원 앞 글 1개 → hejo 앱과 디스코드에 답). M1이 통과하면 TASK-03 완료, 이어서 TASK-04(공개 문서 갱신·AT-HTR-02 제외 없이·P 푸시 승인·새 앱 배포·M2·백업 두 폴더 삭제 AT-HTR-45).

## 8회 (2026-11-26) — TASK-03 완료

- 사장 M1 통과(2026-11-26, "둘 다 잘 보인다": 디스코드 방 채널 글에 대한 직원 답이 hejo 앱과 디스코드에 모두 보임). 7회의 AT-HTR-40~42 통과와 합쳐 **TASK-03 완료**(교차 모델, 증거 수준 3·4).
- 다음: TASK-04a([handoff-task04.md](handoff-task04.md)) — P에 github/main `df46dbe` 합치기(검증 담당 merge-tree 확인: 충돌 없음), 공개 문서 정리, AT-HTR-02 제외 없이 실행, 푸시 후보. 이어서 TASK-04b(새 앱 배포·M2·백업 두 폴더 삭제).

## 9회 (2026-11-26) — TASK-04a 공개판 통합·문서: 완료, 푸시 승인 대기

1. 판정: **완료**(TASK-04a). 푸시 후보 = `886ec5c4b7cf3d1f81a01754ab6822bf97335f09`(공개 worktree `hejo-telegram-remove-public-20261125`, 원격 github main 대상). 남은 것: 사장 푸시 승인, TASK-04b(새 앱 배포·M2·백업 두 폴더 삭제).
2. 검증 조건: 교차 모델. 대상: impl-report 8회, 인계서 handoff-task04.md, 증거 worktree `.build/telegram-remove/task04/`.
3. 설계 적합성(4.2): 적합. 공개 문서가 제거 뒤 계약을 말한다(ARCHITECTURE 금고·창고 행, 문 설명, 디스코드 "두 번째 문"; 현재 명세 REQ-HD-07·08). AT-HTR-02가 문서 제외 없이 통과한다.
4. 직접 확인한 것:
   - merge `5a8daa3`의 트리 `7f0a26eb…`가 `git merge-tree --write-tree 774c361 7540da1` 결과와 같다 → 손으로 고친 것 없는 자동 병합.
   - `886ec5c`는 문서 4경로만 바꿨고, 문장은 인계서와 같다. 수락 시험 md는 개발 main 현재본과 바이트가 같다(cmp). `test_telegram_remove.py`는 제외 목록만 바뀌었다.
   - `git ls-remote github refs/heads/main` = `7540da1`, `merge-base --is-ancestor github/main HEAD` 0 → fast-forward 푸시 가능. 작업 트리 깨끗.
   - 필수 pytest 4파일 100 passed(AT-HTR-02 제외 없이 포함), scan_private 종료 0(검증 담당 실행).
   - 증거 대조: 전체 pytest 기준선(7540da1) 549 → 후보 520, 실패는 양쪽 `test_at_hf_08[True]` 1건, 새 실패·오류·건너뜀 0. 앱 build 0, `test.sh` 첫 실행 0(APP_TEST_FAILED 0), AT-HD-50~53·AT-HTR-22 PASS, 자동 불러오기 시험 종료 0.
   - 서버 확인(읽기): 현재 운영은 HEJO-DISCORD-SECTIONS가 Q 위에 다시 만든 `7a5ef64`이다. Q는 그 조상이고(`merge-base --is-ancestor` 0), 텔레그램 자료 두 경로는 없다 → 이번 작업의 서버 결과가 유지된다.
5. 지적: 없음.
6. 남은 위험: HEJO-DISCORD-SECTIONS 공개 푸시도 대기 중이다. 그쪽이 먼저 푸시되면 이 후보는 다시 merge하고 시험해야 한다(같은 안내판 파일·AT-HTR-04 기준 영향).
7. 현재 명세 반영: 공개판 `docs/spec/current/hejo-discord.md`·ARCHITECTURE는 이 커밋으로 반영된다.

## 10회 (2026-11-26) — 푸시 전 재확인: 후보 886ec5c가 원격보다 뒤짐, 재병합 필요

- `git ls-remote github refs/heads/main` = `f8d91c5…`. 9회 이후 HEJO-OWNER-PROFILE 등 8커밋이 푸시돼, 886ec5c는 fast-forward가 아니다(`merge-base --is-ancestor github/main 886ec5c` 1). 푸시 승인 요청을 거둔다.
- `git merge-tree 886ec5c github/main`: 충돌 4개(AppDelegate.swift, ARCHITECTURE.md, gate/telegram.py 수정/삭제, test_slack_move_gate.py 해시). github/main이 새로 들인 텔레그램 흔적: 사장 프로필의 텔레그램 거울 표기(gate/telegram.py), 시험 `test_at_op_10_14_telegram_…`, 설정 문구 "텔레그램·디스코드에도", 현재 명세 owner-profile 표.
- 두 작업의 의도는 충돌하지 않는다. 사장 결정("텔레그램 모두 삭제")에 따라 사장 프로필의 텔레그램 쪽은 함께 사라지고, AC-05(이름 바꿔도 이전 글 유지)는 디스코드로 옮겨 검사한다.
- 설계 수정: 수락 시험 HEJO-TELEGRAM-REMOVE 5판(AT-HTR-04 상시 검사는 부재만, 비교는 통합 때 한 번 — 고정 기준 비교가 뒤따른 규격 추가마다 실패하는 결함), HEJO-OWNER-PROFILE AT-OP-10·14 개정. 인계: handoff-task04.md 2판 추가(TASK-04a-2).
- 원인 분류: **환경·외부 요인**(같은 원격에 다른 작업이 먼저 푸시함). AT-HTR-04 개정은 설계 오류.

## 11회 (2026-11-26) — TASK-04a-2 재병합: 부분 완료 (정리 커밋 남음)

1. 판정: **부분 완료**. 병합과 정리 내용은 맞다. 정리 변경 7경로가 아직 커밋되지 않았다.
2. 대상: merge `a2959d51e328baa444fd84bdb6d53b506b8899ec`(886ec5c + github/main f8d91c5) + 미커밋 정리 7경로(PetSettingsWindow.swift, OwnerProfileTests.swift, hejo-owner-profile.md, test_owner_profile.py, HEJO-OWNER-PROFILE.md, HEJO-TELEGRAM-REMOVE.md, test_telegram_remove.py).
3. 설계 적합성(4.2): 적합. 충돌 해결이 인계서 규칙과 같다.
   - gate/telegram.py 삭제 유지.
   - AppDelegate는 telegramSection 줄만 빠지고 ownerProfile.refresh는 유지.
   - ARCHITECTURE 공용 창고 행에 사장 프로필 구절이 있고 텔레그램 구절은 없다.
   - AT-SM-02 해시 `d72ed5d1…` = 합친 규격 sha256(검증 담당 shasum). 통합 비교 증거 schema-merge-check.json(기준 f8d91c5, 텔레그램 6종만 빠짐).
   - AT-OP-14는 디스코드로 옮겼고, 기대값은 수락 시험 문장(대응표 앞부분 바이트 불변·덧붙기만, 표기 사장 → 길동)과 같다.
4. 직접 확인한 것:
   - 앱 `test.sh` 첫 재실행(검증 담당 기본 환경)은 사장 프로필 전송 시험의 `adapter.connect()` 실패로 종료 1이었다. 구현 담당 실행기(`task04b-merge/run-check.sh`: 짧은 /tmp HERMES_HOME·basetemp, lazy install 끔 등)로 다시 돌리자 **종료 0**이었다. 그 안에서 AT-CS-02가 통과했고, AT-HD-50~53·AT-HTR-22·AT-OP-20~36(23·35 포함)도 PASS였다. → 구현 담당의 AT-CS-02 실패(26/close-input, 확인 창 키 입력)는 GUI 창 순서에 따라 흔들리는 시험으로 판단한다(TD-1에 추가). 검증 담당 첫 실패는 시험 환경 차이다.
   - 로그: 개발 main `.build/telegram-remove-verify/v11/`. 원격 `github/main` 여전히 f8d91c5, 작업 트리 변경 7경로(시험한 트리와 같음).
5. 지적: 없음. 기술 부채 TD-1에 AT-CS-02를 더한다.
6. 남은 조건: 정리 7경로 커밋, 자동 불러오기 시험 실행 결과(구현 담당 미실행), 최종 해시 보고 → 검증 → 푸시 승인.

## 12회 (2026-11-26) — 정리 커밋 1ca2cbb 확인, 원격이 또 앞서 재병합 필요

- 정리 커밋 `1ca2cbbf25ddf8da0697e03175fb25292dabf701`(부모 a2959d5)은 11회에 검증한 7경로와 같다(플러그인 변경 통계 7파일, 구현 담당 diff 지문 대조 0). 자동 불러오기 시험(69건)·HistoryTransport(일반·--legacy)·OwnerProfileTransport(4건)는 종료 0(증거 cleanup-*).
- 원격 `github/main` = `425d5650a1ab520ac9746c7f26a4a26299c80a48`(HEJO-ALERT-SEEN 4커밋, f8d91c5 위). 후보와 갈라져 fast-forward가 아니다.
- 검증 담당 merge-tree(1ca2cbb, 425d565): 충돌 0, 합친 트리 `b56d3911`. 그 트리에 텔레그램 흔적 0(docs/changes·제외 파일·번역 키 빼고), 규격 파일 변경 없음 → AT-SM-02 해시·AT-HTR-04 영향 없음.
- 판정: **부분 완료**. 원인: 환경·외부 요인(다른 작업의 선푸시). 다음: 425d565(실행 때 최신 tip)를 merge하고 축소 시험 묶음을 돌린 뒤, 검증하자마자 푸시 승인을 요청한다.

## 13회 (2026-11-26) — TASK-04a 최종 후보 1fa08c6: 완료, 푸시 승인 대기

1. 판정: **완료**(TASK-04a). 푸시 후보 `1fa08c624828a6184156d602a8ca647b78d9dbfa`(부모 1ca2cbb·425d565), 공개 worktree `hejo-telegram-remove-public-20261125`, 대상 github main.
2. 직접 확인한 것:
   - 트리 `b56d3911…` = 12회 검증 담당 merge-tree 결과와 같다(손댄 것 없는 자동 병합). 작업 트리 깨끗.
   - `git ls-remote github refs/heads/main` = 425d565, `merge-base --is-ancestor github/main HEAD` 0 → fast-forward.
   - 필수 pytest 5파일(검증 담당, run-check 환경) 117건 중 1건 실패: `test_at_hd_08_private_values_only_in_authorized_sinks`. 같은 시험을 5번 다시 돌리니 모두 통과했다. 실패한 단언은 메시지 외 프레임 JSON에 `'dc-'` 같은 부분 문자열이 없어야 한다는 것이다. 무작위 UUID 조각이 `…dc-`로 끝나면 우연히 걸리는 HEJO-DISCORD 기존 시험의 불안정성으로 판단한다(이 작업은 그 줄을 바꾸지 않았다) → TD-3.
   - 구현 담당 증거: required-pytest.xml 117건 실패 0, full-pytest.xml 557건 중 실패는 기존 `test_at_hf_08[True]` 1건뿐, app build/test·scan_private 종료 0, AT-HTR-22 PASS.
3. 설계 적합성: 11·12회와 같다. 이번 병합(HEJO-ALERT-SEEN)은 텔레그램·규격과 무관하다.
4. 지적: 없음. 기술 부채: TD-1(불안정 UI 시험 AT89·AT-UC-32·AT-CS-02), TD-2(hejo_primary_unavailable), TD-3(AT-HD-08 부분 문자열 우연 일치).
5. 남은 것: 사장 푸시 승인 → ls-remote 확인 → TASK-04b(새 앱 배포·M2·백업 두 폴더 삭제).
