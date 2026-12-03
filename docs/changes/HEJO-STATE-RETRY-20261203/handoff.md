# [설계 인계: HEJO-STATE-RETRY TASK-01 / 앱 시작 때 회원 상태 연결 재시도]

0. **기준**: base_commit = 공개 `github/main` `8d1c09e734568d3592b8bece3dd8135cbd5e55d7`(착수 때 `git fetch github` 뒤 tip이 다르면 tip 전체 해시를 impl-report에 적고, design 1절 흐름(`AppDelegate.swift`의 `syncMemberSettings`·`applyMemberSettings`·`onSignedIn`·`signOut`, `HistoryCoordinator.read` 검사)이 그대로인지 확인. 다르면 멈추고 보고) / spec 3판·design 3판·수락 시험 3판(계획 검증 1회 반영 [plan-review.md](plan-review.md), 구현 검증 1회 V-1·V-2 반영 [verdict.md](verdict.md)) / 2026-12-03 / 승인: 사장 결정 D-01 / 운영 모드: 연합개발.
1. **공식 문서**: [spec.md](spec.md), [design.md](design.md), [tasks.md](tasks.md), 수락 시험 `tests/acceptance/HEJO-STATE-RETRY.md`, `docs/ARCHITECTURE.md`(관제 화면·허브 행). 관련 현재 명세: `docs/spec/current/hejo-thread-status.md`(REQ-AS-01, 바꾸지 않음).
2. **요구와 수락 기준**: REQ-SR-01 AC-01~07, NFR-SR-01. 핵심: 자동 로그인 시작에서 출입증이 늦거나 허브가 `unreachable`이면 간격을 늘리며(상한 30초) 성공까지 다시 시도하고, 첫 실패에 기존 섬 실패 문구를 띄운다. `rejected`는 다시 시도하지 않는다. 로그아웃·수동 로그인·종료가 재시도를 취소한다.
3. **유지할 계약**: 허브 HTTP(`/v1/me`, `/v1/me/state`), 회원 상태 키 형식과 병합 규칙, 문 `read_plan` 규칙(알림·질문 스레드는 `enter`로 읽지 않음), `HistoryCoordinator.read`의 `hasFetched` 검사, `MemberState` 수신 루프의 1.5초 재시도, 수동 로그인 흐름, `LocalStore` 설정 형식.
4. **책임·흐름**: 시작 때 회원 연결은 `AppDelegate.syncMemberSettings` 하나가 성공까지 맡고, 성공하면 지금처럼 `applyMemberSettings` → `memberState.join`·`configure`. 재시도 작업은 하나만 있고 로그아웃·`onSignedIn`·종료에서 취소된다.
5. **기존 경로 판정**: design 4절. 10초 대기 후 한 번 시도는 교체(남기지 않음). 나머지는 유지, `onSignedIn`·`signOut`·종료에 취소만 더함.
6. **위험도·증거**: 일반(design 5절). 필요한 증거 수준 2(가짜 허브 응답·주입 시계로 실제 앱 코드 경로) + 1(빌드). 실물(수준 4)은 설치 범위 밖이라 완료 조건이 아니다. 롤백: 커밋 되돌림.
7. **변경 성격**: 의미 변경(작음, 연결 실패 뒤 다시 시도·실패 표시). 비교: AT-SR-07(정상 시작은 요청 수가 지금과 같음)을 착수 커밋과 변경 뒤 모두에서 확인할 수 있으면 둘 다 기록.
8. **수락 시험**: AT-SR-01~08(`tests/acceptance/HEJO-STATE-RETRY.md`). 기대값 출처: spec 4절·`MemberState.interval`·기존 실패 문구. 상태: 명세 완료 / 코드 미작성(구현 담당이 `app/Tests`에 작성, 기대값은 바꾸지 않음) / 미실행 / 계약7 계획 검증 1회 BLOCKED → 2판 보완(plan-review.md). 핵심 보완: AT-SR-01 간격 수열 정확 관측, AT-SR-03 알림·질문 혼합 방, AT-SR-06 요청 중 취소와 늦은 성공 응답 버림.
9. **작업 범위·순서**
   1. 공개 worktree를 만든다: `../.worktrees/hejo-state-retry-public-20261203`, 브랜치 `hejo-state-retry-public-20261203`, 시작 = 착수 때 `github/main` tip. 증거는 그 worktree의 `.build/state-retry/`(커밋하지 않음).
   2. 시험 먼저: AT-SR-01~07을 앱 시험으로 쓰고 착수 커밋에서 돌려 결과(실패 예상 항목 포함)를 `.build/state-retry/before.log`에 남긴다. 시험이 `AppDelegate`를 직접 부를 수 없으면 design 2절대로 재시도 판단을 작은 형식으로 빼는 것을 제품 변경 쪽에서 하고, 착수 커밋 실행은 "대상 없음"으로 기록한다.
   3. 앱 변경: `app/Sources/AppDelegate.swift`(필요하면 `app/Sources/` 안 새 작은 파일 하나 또는 `MemberState.swift`). 앱 시험 등록이 필요하면 `app/scripts/test.sh`의 기존 목록에만 추가.
   4. 회귀: `bash app/scripts/build.sh`, `bash scripts/test.sh`(Hermes 시험 venv + 실행 workspace `PYTHONPATH` 필요), `python3 scripts/scan_private.py`(Hermes 실행 venv python). 실패가 있으면 착수 커밋과 비교해 새 실패가 없음을 보인다.
   5. 공개 worktree에 제품+시험을 커밋(`git commit --only <자기 경로>`). 커밋 전 `github/main`이 바뀌었으면 그 위로 다시 올리고 AT-SR를 다시 돌린다. `impl-report.md`는 planner checkout의 이 폴더에 쓴다(자기 파일만).
   - 금지: `gate/`·`hub/`·`schemas/`·`install/` 변경, 회원 상태 키·`read_plan` 규칙·알림/질문 판정 변경, 가운데 창(할 일 서랍) 변경, 새 저장 키·설정 필드, planner checkout·개발 `main`의 제품 코드 수정, 실제 허브·게이트웨이 중지·재시작, `~/.hermes` 설정·비밀 파일, `~/.hejo-hub` 자료 수정, 앱 설치·교체, git push, 수락 시험 기대값 변경.
   - 선행: 없음.
   - 병렬 갈래: 없음(갈래 3개 미만: 앱 한 함수와 그 시험).
10. **가정·미확정**: [가정] 시험에서 `HubClient.me`·출입증 준비·시계를 주입할 수 있다(지금은 `AppDelegate` 안에 직접 있음). 주입 자리를 만들려면 관제 화면 칸 안의 작은 형식으로 빼는 것까지 범위 안이다. 이것으로도 시험할 수 없으면 멈추고 보고한다. [가정] 연결 성공 뒤 자동 `enter`는 회원 상태 변경 알림 → `inputsChanged` → refresh 끝에서 나간다(AT-SR-03으로 확인). 나가지 않으면 그 사실을 보고하고 멈춘다(읽음 경로 변경은 범위 밖).
11. **사용자 확인**: D-01을 2026-12-03 질문으로 받음. 사전 위임 없음.

## 인계 전 점검
- base_commit은 위 0절, 착수 tip 재확인 포함. design 1절은 `8d1c09e` 기준으로 확인.
- G1: 요구·범위·제외·사장 결정. G2: 현황 근거(로그·코드 줄)·단일 책임·경로 판정. G3: AC↔AT 연결, 사전 검토 생략 이유. G4: 위험 일반, REQ→AC→AT→TASK 연결, 기준 커밋.

## 재작업 인계 (구현 검증 1회 뒤, 2026-12-03)

- 기준: 같은 공개 worktree·브랜치, 현재 커밋 `8186fa6317c250dd43f2107e9f9e2879ed8a2da3` 위에 이어서 커밋한다. 착수 때 `github/main`이 `8d1c09e`에서 바뀌었으면 그 위로 다시 올리고 AT-SR 전체를 다시 돌린다.
- 할 일: [verdict.md](verdict.md) 8절 재작업 (1)~(3). 바뀐 요구는 spec 3판 AC-02·04·07, 설계는 design 3판 2절의 "시도 규칙"·"실패 표시 지우기", 시험은 수락 시험 3판 AT-SR-02·04·07이다.
- 바꿀 수 있는 곳: `app/Sources/AppDelegate.swift`, `app/Sources/MemberState.swift`(첫 전체 조회 수락 직후 `onFailure(false)` 한 곳), `app/Tests/MemberSettingsRetryTests.swift`, `app/Tests/test_member_settings_retry.py`. 금지 범위는 위 9절 그대로다.
- 회귀: AT-SR-01~08, `bash app/scripts/build.sh`, `bash app/scripts/test.sh`, `scan_private.py`. 문 전체 회귀는 문 코드가 바뀌지 않으면 1회차 비교를 다시 쓸 수 있다.
- 보고: impl-report.md에 "재작업 1" 절을 더한다. V-1·V-2마다 고친 곳과 다시 돌린 검증을 적는다.
