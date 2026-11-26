# HEJO-TIDY 구현 보고

## TASK-01

**판정은 푸시 보류다.** 새 공개 worktree `../.worktrees/hejo-tidy-public-20261126`에 두 후보를 통합했다. 검증 증거 경로는 이 worktree 기준 `.build/tidy/task01/`이다.

| 단계 | 첫 부모 | 둘째 부모 | 병합 커밋 |
|---|---|---|---|
| M1 · Discord 섹션 | `425d565` | `a6d5e9a` | `688964c9c91e3525939ef167ed9d777b5a8c3b52` |
| M2 · Telegram 제거 | M1 | `1ca2cbb` | `e381cd08a46a37f3cd3d0395a59d58cd42b332d1` |

M1은 자동 병합됐다. M2의 충돌 세 곳에서 Discord 레이아웃 요청을 문에 연결하고(`gate/server.py`), Discord 섹션 시험 등록을 유지하고(`app/Tests/TestMain.swift`), 제거된 Telegram 분기와 호출을 제외했다. `tests/acceptance/test_slack_move_gate.py`는 두 부모의 주석을 유지하고 합친 규격의 SHA-256으로 고정했다. 최초 자체 검사에서 새로 쓴 주석이 추적 소스 검사에 걸려 원래 두 주석을 복원하고 M2를 확정했다. 최초 검사 기록은 `initial/`에 있다.

### 수락 기준 충돌과 판단 요청

1. AT-DK-22(c)·23은 `test_discord.py`의 공개 기준판 바이트를 보존한다. AT-HTR은 같은 파일에서 등록 단언의 Telegram 항목과 AT-HD-34를 제거하도록 정한다. M2 파일은 Telegram 제거 후보와 바이트가 같다. `discord-test.patch`에 기준판 대비 차이 두 곳을 기록했다. 기준판을 그대로 복원하면 제거된 등록 및 시험 모듈에 의존한다.
2. AT-DK-54는 세 기능을 광고해야 하고 AT-HTR-20은 두 기능만 광고해야 한다. `app/Sources/GateClient.swift`는 후자의 계약대로 동작한다. 기존 `app/Tests/DiscordSectionsTests.swift` 104행은 세 기능을 요구하며, 같은 줄이 AT-HTR-02의 추적 소스 검사에도 걸린다.
3. 계획 담당에게 Telegram 제거 후 공개판의 AT-DK-22(c)·23 비교 대상을 명시하고, AT-DK-54의 기대 목록을 AT-HTR-20과 맞추도록 권고한다. Discord 단독 후보의 이전 기준을 유지해야 한다면 통합 줄 전용 기대값을 별도로 승인해야 한다. 이번 구현에서 수락 시험의 기대값을 변경하지 않았다.

### 자체 시험

시험은 임시 HERMES_HOME과 짧은 pytest 임시 경로에서 실행했다. `run-check.sh`가 개별 명령의 출력과 종료 코드를 같은 이름의 txt·exit에 기록한다. 기준선은 새 worktree 안의 별도 detached worktree다. 빌드는 고정 Sparkle 아카이브를 각 트리에서 검증했다.

| 시험 | 실제 결과 | 증거 |
|---|---|---|
| AT-TIDY-01 | 통과. 시작점과 두 후보가 M2의 조상, 각 종료 0 | `ancestors.txt` |
| AT-TIDY-02 | 지정 pytest 종료 1. 182 통과, AT-DK-22(c)·AT-HTR-02 실패. AT-HTR-04와 AT-SM-02 통과 | `required.xml`, `required.txt` |
| AT-TIDY-02a | 부분 통과. M1 추가, M2 제거, 최종 합성은 모두 예상 JSON과 일치. 최종 SHA-256 `966e53c37070dde9f8c671392e02ddce1898ccbe45bc5756c13d5ed3580a138d`. DK-22(a)(b) 통과 후 (c)에서 실패 | `schema.py`, `schema.txt`, `required.txt` |
| AT-TIDY-03 | 실패. 기준선 586개 중 585 통과·1 실패, M2 590개 중 587 통과·3 실패. 양쪽 오류·건너뜀 0. 노드 증감은 허용 범위. 기존 실패는 AT-HF-08[True]의 hermes_facility import, 신규 실패는 위 두 건 | `pytest-baseline.xml`, `pytest-after.xml`, `junit-comparison.json` |

| 추가 명령 | 기준선 종료 | M2 종료·결과 | 증거 파일(확장자 txt·exit) |
|---|---|---|---|
| `bash scripts/test.sh` | 1 | 1, 양쪽 모두 pytest 단계에서 종료 | `suite-baseline`, `suite-after` |
| `bash app/scripts/build.sh` | 0 | 0 | `build-baseline`, `build-after` |
| `bash app/scripts/test.sh` | 0 | 1, AT-DK-54에서 종료. 설정·Downloads 메타데이터 보존 확인 | `app-baseline`, `app-after` |
| `app-tests --discord-sections` 및 `--discord` | — | 순서대로 1(AT-DK-54), 0 | `dk-app`, `discord-app` |
| OWNER-PROFILE 단위·전송 및 네트워크 fixture | — | 각각 0 | `owner-unit`, `owner`, `network-fixture` |
| history transport 빌드·pytest | — | 각각 0, 45개 통과 | `history-build`, `history` |
| `-m gate.tests.gateway_delivery` | 0 | 0 | `gateway-baseline`, `gateway-after` |
| history baseline import 및 런타임 Python 개인값 검사 | — | 각각 0 | `history-import`, `private` |

대역 통합(증거 수준 2)에서 실패를 재현했다. 서버 쓰기·앱 설치·푸시 작업은 수행하지 않았다. 종료 시점에 `git ls-remote github refs/heads/main`이 시작점 `425d5650a1ab520ac9746c7f26a4a26299c80a48`을 반환했고 M2에 대한 조상 검사가 종료 0이었다(`remote.txt`, `ff.txt`). 이력상 fast-forward 가능하다. TASK-02는 수락 기준 조정과 재검증까지 보류한다.

## TASK-01b

공개 worktree `hejo-tidy-public-20261126`의 M2 위에 `39dbaea7d0c94aea294e9f52ba5ca1696df4591e`을 만들었다. 변경은 개발 main과 바이트가 같은 DISCORD-SECTIONS 수락 시험 7판 사본, AT-DK-22의 첫 기준판 후보 `1ca2cbb`, AT-DK-54의 기능 목록 단언이다. 제품 트리의 다른 파일은 M2와 같다. 원격 조회 결과는 시작점 `425d5650a1ab520ac9746c7f26a4a26299c80a48`이어서 추가 병합 없이 재검증했다.

증거는 공개 worktree의 `.build/tidy/task01b/`에 있다. `checks.sh`와 `run-check.sh`에 실행 명령·격리 환경을, 개별 txt·exit에 출력·종료 코드를 기록했다. 7판은 개발 원본 끝의 빈 줄도 유지했다. 기본 `git diff --cached --check`는 해당 빈 줄로 종료 2였고, 그 항목만 제외한 검사는 종료 0이었다.

| 확인 | 결과 | 증거 |
|---|---|---|
| 문서 일치·AT-TIDY-01 | cmp 및 원격 tip·두 후보 조상 검사 종료 0 | `cmp.exit`, `ancestors.txt` |
| AT-TIDY-02a | 최종 규격과 M2가 바이트 단위로 같음. TASK-01의 M1·M2·최종 합성 의미 비교와 AT-SM-02 해시 유지. 새 AT-DK-22(c)와 AT-HTR-04 통과 | `schema.exit`, `../task01/schema.txt`, `required.xml` |
| AT-TIDY-02 지정 pytest | 종료 1, 183 통과·1 실패. AT-HTR-02가 7판 사본의 36·55·61행을 검출 | `required.txt`, `required.xml` |
| AT-TIDY-03 | 전체 pytest 종료 1. 동일 원격 기준선의 기존 JUnit(586개 중 585 통과·1 실패)과 비교해 최종 590개 중 588 통과·2 실패. 기존 AT-HF-08[True]에 AT-HTR-02 한 건 추가. 노드 증감 허용 범위, 오류·건너뜀 0. 비교기 종료 1 | `pytest-after.xml`, `pytest-baseline.xml`, `junit-comparison.json` |
| 전체 실행기·별도 검사 | `bash scripts/test.sh` 종료 1(동일 두 pytest 실패). gateway_delivery, history baseline import, 런타임 Python 개인값 검사, 앱 빌드 각각 종료 0 | `suite.txt`, `gateway.exit`, `history-import.exit`, `private.exit`, `build.txt` |
| 앱 전체·지정 시험 | `bash app/scripts/test.sh`, Discord 섹션, OWNER-PROFILE 단위·전송, history transport 빌드·pytest 모두 종료 0. AT-DK-54 포함, history 45 통과. 지정 재실행 조건에 해당하는 실패 없음 | `app.txt`, `dk-app.txt`, `owner-unit.txt`, `owner.txt`, `history-build.txt`, `history.txt` |

**푸시 보류.** 7판 원본과 공개 사본을 같게 유지하는 요구와 AT-HTR-02의 추적 파일 검색 범위가 충돌한다. 36행은 시험 파일명, 55행은 이전 줄의 기능 목록, 61행은 수동 시험의 연결 이름이다(`residuals.txt`). 계획 담당이 원본 문서에서 세 표기의 역사적 의미를 보존하면서 검색 조건을 충족하도록 개정하거나, 근거를 갖춰 검사 적용 범위를 조정해야 한다. 원본 문서 개정을 권고한다. 최종 원격 재조회에서도 시작점이 같고 최종 후보로 fast-forward 가능했다(`remote-final.txt`). 원격 쓰기와 앱 설치 없이 자체 시험을 마쳤다.

## TASK-01b 보완 2

공개 후보 `a90dc1d4c767add55a3e7c41c5638430be854dec`는 `39dbaea7d0c94aea294e9f52ba5ca1696df4591e`의 단일 자식 커밋이다. 변경 파일은 `tests/acceptance/HEJO-DISCORD-SECTIONS.md` 하나이며 개발 main 8판과 `cmp`가 일치한다. 이전 검토에서 차단한 AT-HTR-02가 통과했다.

증거는 공개 worktree의 `.build/tidy/task01b2/`에 있다. 재실행 명령은 `checks.sh`, 명령별 종료 코드는 같은 이름의 exit 파일에 있다.

| 자체 시험 | 결과 | 증거 |
|---|---|---|
| AT-HTR-02 단독·AT-TIDY-02 필수 pytest | 각각 종료 0. 단독 1개, 필수 184개 통과 | `htr02.txt`, `required.xml` |
| AT-TIDY-03 전체 pytest | 종료 1. 590개 중 589 통과, 기준선과 같은 AT-HF-08[True] 1건 실패 | `pytest-after.xml` |
| 기준선 JUnit 비교 | 종료 0. 기준선 586개 중 585 통과·1 실패. 신규 실패·오류·건너뜀 0, 노드 증감 허용 범위 | `pytest-baseline.xml`, `junit-comparison.json` |
| 런타임 Python 개인값 검사 | 종료 0 | `private.txt`, `private.exit` |
| 앱 시험·빌드 | 문서 한 파일만 바뀌어 부모 커밋 결과 재사용. 앱 전체 시험·빌드 각각 종료 0 | `commit.txt`, `../task01b/app.txt`, `../task01b/build.txt` |
| 원격 확인 | 시작·종료 시 github/main 모두 `425d5650a1ab520ac9746c7f26a4a26299c80a48`. 해당 tip에서 후보로 조상 검사 종료 0. 추가 병합 없음 | `remote-start.txt`, `remote-final.txt`, `ff.txt` |

보완 2의 자체 시험 조건을 충족했다. 다음 단계는 계획 담당의 재검증과 사용자 푸시 승인이다.

## TASK-03

공개 기준본 `a90dc1d4c767add55a3e7c41c5638430be854dec`에서 시작했다. 후보 `878ce94fe228d274e6a33248e4e7d4a4d8e804d6`까지 네 커밋을 만들었다.

| 커밋 | 변경과 이유 |
|---|---|
| `8de1848` | history transport 하네스에 말풍선·섬 선택을 추가했다. 말풍선은 BubbleReveal의 대상과 대화 열기 동작을 확인하고 창을 여는 순서로 openFromBubble을 호출한다. 섬은 IslandModel이 만든 worker 동작을 ConversationView의 실제 island.onAction에 전달한다. 두 경우 같은 알림 key에 notice 1건·thread 0건, bell/thread 최대 seq, 카드 소실을 단언한다. |
| `5e18f50` | 다음 줄과 결합하는 경우에만 멘션 줄을 strip한다. 기존 판정과 300글자 제한을 유지하고 AT-AS-09·10의 공용 표에 공백 사례 둘을 추가했다. |
| `c888671` | 앱 시작 시 인스턴스 잠금을 얻고 사본 정리를 한 번 예약한다. 로그인 시작과 응용 프로그램 폴더 판정을 공유한다. 백그라운드에서 두 폴더의 바로 아래 앱 디렉터리를 읽고 본인·링크·실행 중 사본을 제외한다. 동일 ID이며 정수 빌드가 더 낮은 사본마다 trashItem을 호출하고 원래 경로·빌드·도착 경로 또는 오류를 stale-copies 로그에 남긴다. 앱 시험에는 임시 폴더·실행 목록·이동·기록 대역을 사용했다. |
| `878ce94` | 공개 AGENTS에 개발판의 설치 검증 백업 지침 한 줄을 그대로 반영했다. |

증거는 공개 worktree의 `.build/tidy/task03/`에 있다. before는 기준본, after는 후보 결과다. 실행기는 임시 HERMES_HOME을 썼다.

| 수락 시험 | 기준본 선실행 | 변경본 자체 시험 |
|---|---|---|
| AT-TIDY-04·04b·05~08·08b | 시험 추가 후 typecheck 종료 1. 기준본에 StaleCopies가 없어 실행 전 컴파일 실패(`before/stale-baseline.txt`). 최초 실행기의 중복 TestFailure 선언은 정정 후 다시 확인했다. | 주입 단위 시험 종료 0(`after/stale-pass.exit`). 양쪽 설치 위치, 제외 조건, 실패 후 다음 폴더 처리 및 사본별 결과 로그 확인. 시험 작성 중 임시 경로 별칭 표기 차이로 실패해 존재하는 부모 경로를 정규화해 비교했다. |
| AT-TIDY-09·10 | get-hejo 두 실행 줄 확인. 공개 지침 검색 종료 1(줄 없음). | 설치 스크립트·버전 파일 diff 없음, 두 open 경로·두 지침의 일치 확인(`after/static.exit`, 0). |
| AT-TIDY-11 | 기준 제품에 새 하네스만 적용해 bubble·island 모두 통과(`before/v3.txt`). | 실제 입력 장치 대신 대화 창과 선택 콜백을 사용하는 loopback 통합 시험(수준 2). |
| AT-TIDY-12·13 | AT-AS-09·10 표에서 새 AT-AS-09 공백 두 사례만 실패, 21 통과(`before/preview.txt`). | 23개 통과(`after/preview.txt`). |

### 전체 회귀와 검증 경계

- 기준본 pytest 590개 중 589 통과·1 실패, 후보 594개 중 593 통과·1 실패(각 종료 1). 실패 노드는 양쪽 모두 `test_at_hf_08[True]`의 hermes_facility import다. JUnit 비교기 종료 0. 기존 노드 누락·결과 변경 0, 추가한 공백 사례가 AT-AS-09와 AT-AS-10에서 각각 두 개씩 통과했다(`before/pytest.xml`, `after/pytest.xml`, `after/comparison.txt`).
- 후보의 런타임 Python 개인값 검사, 앱 빌드, 앱 전체 시험이 모두 종료 0이었다(`after/private.exit`, `after/build.txt`, `after/app.txt`). 후보 history transport 바이너리를 다시 빌드하고 전체 시험을 실행했다(`after/history-build.txt`, `after/history.txt`).
- 설정 파일·설치 스크립트·버전 변경은 없다. 앱 설치 및 실제 응용 프로그램 폴더 조작 없이 주입 시험으로 확인했다. 실제 휴지통 결과와 업데이트 후 실행 경로는 TASK-04의 M-01에서 확인할 항목이다.
- 기준본 앱 전체 시험은 첫 실행에서 AT89 행 애니메이션 단언으로 종료 1, 같은 기준본·실행기로 다시 실행해 종료 0이었다(`before/app.txt`, `before/app-retry.txt`). 후보는 첫 실행에서 통과했다. 후보 히스토리 전송 시험은 47개 통과·종료 0이었다.

## TASK-05

공개 커밋 `878ce94fe228d274e6a33248e4e7d4a4d8e804d6`의 추적 파일 954개에서 제외 593개를 뺀 361개를 감사했다. [코드 정리 감사](cleanup-audit.md)에 CU-01~13의 호출·동적 참조 근거, 영향과 칸별 갈래를 기록했다. 보조 목록·검색 및 비교 결과는 공개 worktree의 `.build/tidy/task05/`에 있다. 감사의 증거 수준은 1이며 공개 추적 파일 변경은 없다. 다음 단계는 계획 담당의 AT-TIDY-15 검토와 TASK-06 승인 목록 확정이다.

## TASK-06

기준 `878ce94fe228d274e6a33248e4e7d4a4d8e804d6`에서 승인 목록 CU-01~08을 세 커밋에 반영했다. 후보는 `4443ff2ef8558420496996d5cd0a49513f2a1996`이다.

| 갈래 | 커밋 | 변경 범위 |
|---|---|---|
| 관제 화면 제품 | `0718776` | CU-01~05의 미사용 Swift 메서드 6개와 전용 주석 삭제 |
| 관제 화면 시험 | `3f99c66` | CU-08의 두 로컬 PNG 캡처 함수를 TestMain.swift의 capturePetPNG로 통합. 기존 시험 안의 네 호출 위치·이름·저장 폴더 유지 |
| 탑승교 | `4443ff2` | CU-06의 미사용 import 이름 7개 제거. CU-07의 원본은 gate/context.py에 두고 history_queries에서 같은 이름으로 import |

증거는 공개 worktree의 `.build/tidy/task06/`에 있다. 기준본의 전체 pytest XML, 앱 빌드·시험, 개인값 검사와 history transport 결과는 동일 커밋을 검증한 `../task03/after/` 기록을 재사용했다. gateway_delivery는 이번 작업에서 기준본과 후보에 각각 실행했다. 시험 환경과 명령은 `run-check.sh`와 `regression.sh`에 있다.

| AT-TIDY-16 자체 시험 | 기준본 → 후보 결과 | 후보 증거 |
|---|---|---|
| 전체 pytest·JUnit 비교 | 둘 다 594개 중 593 통과·동일 AT-HF-08[True] 1 실패(hermes_facility import), 종료 1. 노드 추가·삭제·결과 변경 0, 비교기 종료 0 | `pytest.xml`, `comparison.txt` |
| 앱 빌드와 전체 앱 시험 | 각각 0 → 0, 후보 첫 실행 통과. app/scripts/test.sh 14행의 HEJO_PERF_TESTING·HEJO_LEGACY_REFERENCE 조건 빌드와 생성한 시험 실행 파일 검증도 통과 | `build.txt`, `app.txt` |
| CU-08 캡처 보존 | 기준 소스의 두 시험별 호출 순서·네 PNG 이름 일치. 후보 실행 중 기존 app/.build 경로에 네 파일이 PNG로 생성됨, 검사 종료 0 | `captures.py`, `captures.txt` |
| history transport·gateway_delivery | history 47 통과 → 47 통과, 종료 0. gateway 양쪽 종료 0. 후보의 서버·이력 모듈 import 및 thinking 함수 객체 동일성 검사 종료 0 | `history-build.txt`, `history.txt`, `baseline-gateway.txt`, `gateway.txt`, `imports.exit` |
| 개인값·규격 | 런타임 Python scan_private 0 → 0. git diff --exit-code 878ce94 HEAD -- schemas/ 종료 0 | `private.exit`, `schema.exit` |

공개 후보는 총 13파일에서 17줄 추가·54줄 삭제다. 종료 시 원격 main은 기준본을 유지했고 후보까지 fast-forward 가능했다(`ff.txt`). 다음 단계는 계획 담당의 검증과 푸시 3 사용자 승인이다.

## TASK-04

hejo 0.2.9(빌드 11)의 버전 커밋 R은 `2dea766cbdbd5e179a6269aabbfefc750036b219`이다. 시작 원격 main과 R의 부모는 모두 `4443ff2ef8558420496996d5cd0a49513f2a1996`이다. `git diff --name-only R^ R`의 변경은 앱 Info.plist와 test_ship.py의 버전 단언 두 파일이다. 증거는 공개 worktree의 `.build/tidy/task04/`에 있다.

| 명령 | 결과 | 증거 |
|---|---|---|
| `bash scripts/test.sh` (pytest JUnit 출력) | 종료 1. 594개 중 593 통과, 기존 AT-HF-08[True] 한 건 실패 | `suite.txt`, `suite.xml` |
| `python3 compare.py` | 종료 0. 기준 커밋의 JUnit과 노드 목록·결과 동일 | `comparison.txt`, `../task06/pytest.xml` |
| 격리 Python `-m pytest -q tests/acceptance/test_ship.py` | 종료 0, 17 통과 | `ship-test.txt` |
| 런타임 Python `scripts/scan_private.py` | 종료 0 | `private.exit` |
| `bash app/scripts/test.sh` | 종료 0 | `app.txt`, `app.exit` |
| `git update-ref refs/heads/public R 570c611f11fb531a8a98eff9823348ea5c0d9f37` | 종료 0. 로컬 public은 R | `after-tests.sh`, `public-after.txt` |
| 깨끗한 트리의 `bash app/scripts/build.sh` | 종료 0. BuildInfo tree는 R 트리 `476659198b522b1b931ade2a1232c071ce2212e6`, dirty=false. 배포용 Google 설정의 존재만 확인 | `build.log`, `build-info.json` |
| `install/hejo-ship prepare --output .build/ship-0.2.9` | 종료 0. 아카이브 재개봉 검사와 Sparkle 서명·검증 성공 | `prepare.exit` |
| `codesign --verify --deep --strict app/.build/hejo.app`, `python3 verify.py` | 종료 0. 산출물 정확히 2개, 준비 명세와 실제 ZIP의 크기·SHA-256 일치 | `at-tidy-14.txt`, `at-tidy-14.exit` |

준비 명세는 공개 worktree의 `.build/ship-0.2.9/prepared.json`이다. commit `2dea766cbdbd5e179a6269aabbfefc750036b219`, version `0.2.9`, build `11`, archive `hejo-0.2.9-arm64.zip`, 크기 6,839,174바이트, SHA-256 `69ab96c7628443e265514f1f59799e89cb0a1a080ebced383ad2faf9429c0186`. 원격 재조회와 조상 검사를 마쳤다. R 독립 검증과 푸시 4 화면 승인, 사용자 게시, AT-TIDY-14b 및 M-01 실물 확인이 남았다.
