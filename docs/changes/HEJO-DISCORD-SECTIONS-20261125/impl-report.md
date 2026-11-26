# 구현 인계 — HEJO-DISCORD-SECTIONS TASK-01~03

## 결과

**부분 구현.** 공개판 앱과 문 변경을 커밋했고, 운영판에 같은 문·규격·시험 blob 5개를 적용했다. 운영판 지정 시험 241개는 통과했다. 승인된 운영 설치를 한 번 실행했으나 재시작 후 플랫폼 재연결 조건을 충족하지 못해 직전 릴리스로 복구했다. M1은 미충족이다.

3판 [인계서](handoff.md)의 고위험 작업을 구현·자체 시험 역할에서 직접 수행했다. TASK-01·02의 요구 증거 수준은 2, TASK-03의 요구는 수준 3과 M1이다. 공개 푸시, 사용자 앱 설치와 릴리스, 사장 휴대폰 M2~M3 및 운영 로그 M4는 후속 범위다.

## 변경과 책임

- 앱의 `SidebarLayout`이 기존 회원 상태와 방 목록에서 보낼 배치를 계산한다. 연결별 `DiscordState`가 회원 상태가 준비된 뒤 결과가 달라졌을 때만 보내며, 이전 문의 오류 답을 받아도 화면 상태를 유지한다.
- 통신 규격은 `discord_layout` 정의와 끝 참조 2개를 추가했다. `gate/server.py`는 기존 기능 구분과 인증을 거친 프레임을 문으로 분배한다.
- 문은 받은 배치를 `layout.json`에 사본으로 저장한다. 기존 단일 분류 동기화를 한 가지 목적지 계산으로 교체했다. 분류와 포럼을 실제 자식 수에 맞게 배치하며, 디스코드 캐시에 아직 반영되지 않은 성공 응답은 같은 동기화에서 반영한다. 순서 변경은 문이 관리하는 ID만 Discord 일괄 위치 호출에 넘긴다.
- 속도 제한은 변경 호출 하나에서 처리한다. 각 재시도 직전에 같은 짝인지 확인한다. 만료되지 않은 이전 짝 재예약이 새 짝의 첫 실패를 막는 경계가 보여 짝별로 재예약을 교체하도록 후속 커밋과 회귀 시험을 추가했다. 수락 기준과 기존 시험 기대값은 유지했다.
- 사본이 없는 운영 재시작에서 배치 순서 변경을 하지 않는다. 새 배치가 도착하지 않으면 기존 분류를 사용한다. 이전 문과의 대응표 호환성은 AT-DK-27로 확인했다.

## 커밋과 검토 위치

| 줄 | 기준 | 구현 상태 |
|---|---|---|
| 공개 | `c22e6774604398f84351d69dd926ba3510d31aa2` | `27bea059411bcf8b55681a8320437d5f0d6cd165` 문·규격, `38f4ca0fe95d71714a8ae38f79a942359b134a80` 앱, 최종 `e497ce1a7a51291ff8c71fb720ba15e8fff00a8d` 재예약 |
| 운영 후보 | `7617b0d76dd3f21765e27d9a7f87e3454afdbac1` | `97b8d4009e833efa4ebc2228174e23231d31bf00` 공개 이식, 최종 `438b711495ae1874e3420eb188856b41b434b9e5` 재예약 이식 |
| 현재 운영 | 직전 릴리스 | `7617b0d76dd3f21765e27d9a7f87e3454afdbac1` |

worktree와 브랜치 이름은 공개 `hejo-discord-sections-public-20261125`, 운영 `hejo-discord-sections-ops-20261125`다. 운영 후보에 앱과 안내 문서를 넣지 않았다. 최종 후보의 일치 blob은 `.build/discord-sections/ops-final-blobs.log`에 있다.

## 운영 적용과 롤백

앱 갱신 전 `layout.json`이 없는 상태를 확인했다. 호스트의 discord.py 2.7.1을 읽어 예외, 응답 본문, 자식 캐시, 편집 결과와 위치 명령을 확인했다. 설치 사전 확인에서 기존 링크 6개, 게이트웨이 유휴, 기존 플랫폼 연결 및 운영 허브 PID를 확인했다. Q2 조립·가져오기를 확인한 뒤 승인된 설치기를 루트 홈에 1회 실행했다. 구성 해시 0건 변경, 금고·관리자 파일 해시 보존 및 새 RELEASE·링크 6개를 확인했다.

Q2 기동에서 Discord는 연결됐고 hejo와 텔레그램은 확인 제한 시간 내에 복구되지 않았다. 새 게이트웨이 오류 로그의 디스크 공간 부족 관련 줄은 9개였다. 실행기는 `PLATFORMS_NOT_RECONNECTED`로 적용을 종료하고 직전 릴리스의 설치기를 루트 홈에 1회 실행했다. 복구 후 운영 링크·RELEASE·영수증·보호 해시는 직전 릴리스 기준과 일치했다. Discord·hejo·텔레그램 재연결, 허브 PID 불변, 기록 조회 200 및 `history-v1`, 새 오류·트레이스백 0을 확인했다. 뒤이은 Discord 동기화에서 채널 12개의 대응 ID는 같았고 채널 경고는 0건이었다. 복구 뒤 `layout.json`은 없었다. Q2에 대해서는 M1의 설치 전후 바이트 조건까지 판정할 단계에 이르지 못했다.

| 확인 | 실제 결과 | 증거 |
|---|---|---|
| 운영 `pytest` 인계 9(3) 경로 5종 | Q2 종료 0, 241 통과 | `Q-volume-pytest.log` |
| 운영 `check_google_compat.py --component hejo --target <Q2 트리> --validate-build` | Q2 종료 0 | `Q-volume-google-validate.log` |
| 운영 `scripts/scan_private.py` | Q2 종료 0 | `Q-volume-scan-private.log` |
| 설치 전 `operation.py preflight` 및 `stage` | Q2 각각 종료 0 | `operation-Q2-preflight.log`, `operation-Q2-stage.log` |
| `operation.py apply` 및 9(5) 롤백 확인 | 적용 명령 종료 1, 설치기와 복구 설치기 각각 종료 0, 롤백 검증 완료 | `operation-Q2-apply.log`, `operation.jsonl`, `final.json`, `gateway-log-summary-rollback.json` |
| 게이트웨이 오류 로그 디스크 공간 부족 집계 | 기동 시 9줄 | `operation-disk-error-counts.json` |

표의 증거 경로는 계획 작업 폴더의 `.build/discord-sections/` 기준이다. 운영 후보는 한 번만 전환했다. 다시 전환하려면 시스템 볼륨 상황과 운영 재시작 조건을 확인한 뒤 후속 지시가 필요하다.

## 공개판 자체 검증

최종 공개 커밋 `e497ce1a7a51291ff8c71fb720ba15e8fff00a8d`에 대해 아래 증거를 남겼다. 운영 실행 환경과 동일한 시험 의존성을 쓰고 시험용 홈과 명부를 사용했다. 앱 시험은 실제 앱 설치 없이 로컬 빌드에서 실행했다.

| 명령 | 실제 결과 | 증거 |
|---|---|---|
| `pytest tests/acceptance/test_discord.py tests/acceptance/test_telegram.py tests/acceptance/test_slack_move_gate.py tests/acceptance/test_discord_sections.py` | 종료 0, 138 통과 | `public-quiet-pytest.log` |
| `python scripts/scan_private.py` | 종료 0 | `public-quiet-scan-private.log` |
| `app/.build/app-tests --discord-sections` | 종료 0, AT-DK-50~54 | `app-discord-sections.log` |
| `app/.build/app-tests --discord`, `--telegram` | 각각 종료 0, 기존 시험 유지 | `app-discord.log`, `app-telegram.log` |
| `python -m gate.tests.gateway_delivery` | 종료 0, 대역 공항 게이트웨이 기동·전송·종료 | `public-direct-gateway-gateway.log` |
| `python3 mutation-driver.py` | 종료 0, 다섯 변이가 각 대상 시험에서 종료 1을 일으키고 원복 확인 | `mutations-final-summary.log`, `mutation-*-pytest.log` |

AT-DK-01~15는 프레임 검증, 사본의 생성·보존, 분류 생명 주기, 이름 순서, 사용자 채널과 용량 보존을 검증한다. AT-DK-16~20은 두 예외 형태의 재시도와 실패 처리, 예약 중 발신을 검증한다. AT-DK-21~23은 개인정보 로그 가림, 규격의 추가 전용 변경, 기존 시험 보존을 확인한다. AT-DK-24~30은 꽉 찬 분류의 교환, 포화된 기본·보관 분류, 이전 문 호환성, 대기 중 새 짝과 발신을 검증한다. AT-DK-50~54는 실제 앱 연결 분배와 회원 상태를 대역 문·허브에 물려 보고 게이트, 중복 억제, 재연결과 옛 문 오류를 확인한다.

변이 시험은 새 짝 확인, 가득 찬 분류의 임시 이동, 보관 분류 용량 확인, 새 짝의 재예약 교체, 속도 제한 재시도 횟수를 각각 제거했다. 기존 디스코드·텔레그램 문 및 앱 시험을 수정하지 않았다. AT-SM-02의 해시와 근거 주석만 갱신했다.

독립 검증에서는 캐시 반영이 지연될 때 이동 순서와 실제 분류 자식 수가 일치하는지, 짝 바뀜이 일어난 시점과 재예약이 겹치더라도 이전 표지 쓰기가 차단되는지, 채널 대응표가 이전 버전에서 정상 사용되는지 중점 확인하면 된다.

## 중단 후 운영 재관찰

23:48 롤백 확인은 그때의 실행 상태를 기록한 것이다. 다음 날 00:01 재개 직후 직전 RELEASE와 링크는 유지됐지만 hejo·텔레그램이 끊겼고 로컬 기록 API 연결이 실패했다. 00:02 새 게이트웨이 프로세스에서 세 플랫폼 및 로컬 HTTP 200을 다시 확인했다. 00:03에는 같은 RELEASE에서 hejo·텔레그램 연결과 로컬 기록 API가 다시 끊겼다. 00:04 상태 파일에는 다시 다른 게이트웨이 PID가 기록됐다. 재개 이후 확인은 읽기 전용으로 진행했다. 본 작업의 설치 및 롤백 허가 범위에서 두 절차를 각각 한 번 실행했으므로, 반복되는 플랫폼 단절 원인 판단과 추가 운영 조작은 별도 후속 범위다. 상태 관찰은 `resume-service-observation.json`과 이후 확인 기록을 참고한다.

## 전체 시험 및 기준판 비교

| 명령·변경본 | 실제 결과 | 증거 |
|---|---|---|
| `bash scripts/test.sh` 기준판 `c22e677` | 종료 1, 548 통과·1 실패 | `resumed-base-all-full.log` |
| `bash scripts/test.sh` 공개판 `e497ce1` | 종료 1, 581 통과·1 실패. 기준판과 실패 테스트 이름 일치 | `resumed-public-all-full.log`, `resumed-gate-failure-comparison.json` |
| `bash app/scripts/build.sh` 공개판 `e497ce1` | 종료 0, `BUILD_OK`, 서명 검사 통과 | `resumed-public-build-build.log` |
| `bash app/scripts/test.sh` 공개판 `e497ce1` | 종료 1. AT-DK-50~54 통과 뒤 AT-CS-02의 `26/close-input` 실패, 종료 시 실제 설정 메타데이터 검사 실패. Downloads 검사 통과 | `public-volume-app-app.log` |
| `app/.build/app-tests --connection-stuck` 공개판 `e497ce1` | 종료 0, AT-CS-01~04 통과 | `resumed-public-cs02.log` |

전체 Python 시험은 두 체크아웃 모두 같은 Hermes 세대와 짧은 시험용 임시 경로에서 재실행했다. 공통 실패는 `gate/tests/test_delivery_parity.py::test_native_labels_outcome_and_repeat_are_idempotent`의 한국어 승인 버튼 현지화 기대값이다. 두 전체 스크립트는 Python 실패에서 종료됐다. 별도 실행한 게이트웨이 전송, 앱 빌드 및 앱 시험 결과는 각각의 증거를 사용한다. 앞선 실행 일부는 시스템 볼륨 부족이나 대화 중단으로 끝났고 `/Volumes` 시험 경로에서는 기존 개인값 시험이 합성 심볼릭 링크의 절대 대상을 검출했다. 최종 비교는 이 경로 차이를 제거한 뒤의 결과다.

기준판 `c22e677`의 별도 `bash app/scripts/test.sh`도 종료 1이었다. 같은 AT-CS-02 입력 검사에서 실패했으며 기준판 단계는 `0/cancel`, 공개판 단계는 `26/close-input`이었다. 기준판의 설정과 Downloads 메타데이터 검사는 통과했다. 공개판에서만 관찰된 설정 메타데이터 실패는 원인을 확인하지 못했다. 앱 증거는 `resumed-baseline-reference-app-app.log`와 위 표를 대조한다.

00:09 마지막 읽기 전용 관찰에서 직전 RELEASE `7617b0d`가 유지됐고 세 플랫폼이 모두 연결됐으며 로컬 기록 API는 HTTP 200·`history-v1`이었다. `layout.json`도 없었다. 중간 단절은 그대로 기록하며 운영 안정화와 M1을 미완료로 남긴다. 증거는 `resume-final-service-observation.json`이다.

## 2차 보완 — 2026-11-26

**앱 보완 완료, 운영 전환 보류.** 판정 1차 V-01과 사용자 결정 D-06을 적용했다. 펫 홈으로 지정한 실제 단체방도 `zone()`을 따라 섹션에 넣는다. 섹션 지정이 없으면 첫 섹션에 들어간다. 가상 홈 행과 보관된 방은 계속 제외한다. `SidebarLayout.swift`에서 `homeChannelID` 인자를 제거했고 `ConversationController.swift` 호출과 `DiscordSectionsTests.swift`를 갱신했다. 4판 AT-DK-50의 첫 섹션은 `[H, P]`이며, AT-DK-52에서 H만 이동하면 P는 첫 섹션에 남는다.

공개 브랜치 최종 커밋은 `41e6765e811654eb146cd0a49c57306a6ea709c1`이다. 운영 후보 `438b711495ae1874e3420eb188856b41b434b9e5` 및 문·규격을 유지했다. 공개 푸시와 앱 릴리스는 이번 범위 밖이다.

| 명령 | 실제 결과 | 증거 |
|---|---|---|
| `bash app/scripts/build.sh` | 최종 공개 커밋 종료 0, 서명 검사 통과 | `round2/app-build.log` |
| `xcrun swiftc … Tests/*.swift`, `codesign` | 같은 커밋에서 시험 실행 파일 재생성·서명, 각각 종료 0 | `round2/app-test-compile.log`, `round2/app-test-sign.log` |
| `app/.build/app-tests --discord-sections`, `--discord`, `--telegram` | 각각 종료 0 | `round2/discord-sections.log`, `round2/discord.log`, `round2/telegram.log` |
| `python3 -B round2/operation.py preflight` | 종료 1, `SERVICE_PLIST_CHANGED`. 홈·릴리스 볼륨 모두 91,094,093,824바이트 여유, 최근 1시간 Errno 28 0건, 기존 RELEASE `7617b0d`, 첫 유휴 검사 통과 | `round2/operation-preflight.log`, `round2/operation.jsonl`, `round2/runtime-selection.json` |
| 기존 조립본 읽기 전용 대조 시도 | 종료 1, 후속 유휴 확인 당시 진행 중 턴 3건. 조립본 재대조와 import까지 진행하지 않았다 | `round2/staged-read-only.log` |

운영 게이트웨이 서비스의 라벨·실행 파일·로드된 plist 경로는 같았다. 이전 검토본 대비 PATH와 오사스크립트 실행 인자가 달라졌고 메일 신호 서비스 정의에는 차이가 없었다. 기존 절차는 운영 서비스 정의 변경 시 정지하므로 현행 게이트웨이 시작 정의를 검토 기준으로 갱신할 판단을 인계한다. 이번 차수에 서비스 내림·설치·롤백은 실행하지 않았다. 설치 후 빈 공간과 M1은 미실행이다. 최종 상태 조회에서 직전 릴리스의 hejo·Discord·텔레그램은 모두 연결됐다. 다음 운영 시도 전 실제 유휴 여부를 다시 확인해야 한다.

## 3차 재이식과 공개 통합 — 2026-11-26

텔레그램 제거 운영판 `adf54d76c967707078f19c7dab09d8a50f44d489` 위에 후보 `b79f5c66187cfdf5f5ba9030d75c2d369930dab2`를 만들었다. 운영 worktree와 브랜치는 `hejo-discord-sections-ops2-20261126`이다. `gate/discord.py`와 `tests/acceptance/test_discord_sections.py`는 공개 `41e6765`와 같은 blob이다. `gate/server.py`에는 Discord 분배 타입 한 개만 추가했다. 운영 규격에 공개판과 같은 정의 한 개와 두 union 끝 참조만 추가했다. 운영 기준 JSON에서 기존 부분은 같으며 AT-SM-02 해시 한 줄과 근거 주석을 갱신했다. 기존 운영 후보 `438b711`의 설치는 시도하지 않았다.

공개 브랜치에는 `github/main`의 `7540da13639b1094774195ea6815b3d0d4cdf826`를 충돌 없이 병합했다. `1bb44ed9b170096f856986557e1d67da1ddf2f3b`의 부모 중 하나가 해당 원격 tip임을 확인했다. 기존 공개 변경과 최신 공개 이력을 보존했다.

### 운영 검증 차단

- **AT-HTR-02**는 새 시험에서 기존 공개판 비교 대상으로 열거한 `test_telegram.py` 문자열 한 건을 검출했다. 운영 제품 경로에 텔레그램 파일을 추가하지 않았다.
- **AT-HTR-04**는 승인된 Discord 정의와 참조 세 곳의 추가로 실패했다. 이 시험의 대상은 규격 전체이며, 텔레그램 정의만 제거한 과거 결과와 정확히 같아야 통과한다.
- **AT-DK-22**는 공개 기준 `c22e677`를 사용한다. 운영 후보의 기준에는 텔레그램 제거가 반영돼 있으므로 Discord 추가를 걷어낸 뒤의 규격은 공개 기준과 다르다.
- 운영 기준 `adf54d7`에서 AT-HTR-02·04는 통과했다. 운영 후보의 텔레그램 제거 시험이나 Discord 시험 기대값은 수정하지 않았다. 적용 사전 확인과 유휴 대기, 서비스 제어, 조립·설치, 롤백 및 M1은 미실행이다. 현재 운영 릴리스 링크는 `adf54d7`이다.
- 시작 정의의 읽기 전용 대조에서는 현재 게이트웨이 plist의 수정 시각이 텔레그램 제거 v7의 성공한 bootstrap보다 앞선 것을 확인했다. v7은 동일 경로의 서비스로 재기동했다. v7 당시 plist 해시는 증거에 없어 이번 운영 기준으로 확정하지 않았다. 세부 증거는 `round3/service-definition-history.json`이다.

| 검증 | 실제 결과 | 증거 |
|---|---|---|
| 운영 기준 `adf54d7` AT-HTR-02·04 | 종료 0, 2 통과 | `round3/ops-baseline-pytest.log` |
| 운영 후보 `b79f5c6` 지정 pytest | 종료 1, 106 통과·위 3 실패. 운영 트리에 댓글 전용 시험 파일 없음 | `round3/ops-pytest.log` |
| 운영 후보 Google 호환성 검증, 개인값 검사 | 각각 종료 0 | `round3/ops-google-validate.log`, `round3/ops-scan-private.log` |
| 운영 후보 기준 JSON 대조와 공개 blob 2개 비교 | 추가 범위와 동일 blob 확인 | `round3/ops-schema-additive.log`, `round3/ops-public-blobs.log` |
| 공개 최종 `1bb44ed` 지정 pytest 4개, 개인값 검사 | 각각 종료 0, pytest 138 통과 | `round3/public-pytest.log`, `round3/public-scan-private.log` |

운영 시험을 함께 만족시키려면 텔레그램 제거의 보존 검사와 운영용 Discord 추가 검사에서 사용할 기준과 허용 범위를 계획 담당이 정해야 한다. 기대값이 정해지면 운영 후보를 다시 검증하고 적용 직전 조건을 확인한다.

공개 최종 `1bb44ed`에서 `bash app/scripts/build.sh`, 앱 시험 바이너리 컴파일·서명, `app/.build/app-tests --discord-sections`·`--discord`·`--telegram`은 각각 종료 0이었다. AT-DK-50~54, AT-HD-50~53, AT-HT-50~52 통과를 확인했다. 로그는 `round3/app-build.log`, `round3/app-test-compile.log`, `round3/app-test-sign.log`와 `round3/discord-sections.log`·`discord.log`·`telegram.log`다. 최종 원격 tip 포함 여부와 두 worktree가 깨끗함을 다시 확인했다.

## 4차 수락 시험 보완과 운영 적용 — 2026-11-26

공개 최종은 `65ad120c865dc955850ec992e7b6918ef64499e9`, 운영 최종은 `7a5ef64b19555282a878dc9516be5007cb06ee26`이다. 양쪽의 AT-DK-22는 5판대로 HEAD의 조상을 정해 규격을 비교하고 `test_discord.py` 바이트를 확인한다. `test_discord_sections.py`는 양쪽 같은 blob이다. 운영 AT-HTR-04는 비교 전 `discord_layout` 정의 하나와 두 목록 끝 참조만 처리한다. 앱·문·규격 파일은 3차 최종에서 같고 공개 앱 빌드 및 시험 증거는 3차 결과를 사용했다.

| 검증 | 실제 결과 | 증거 |
|---|---|---|
| 공개 지정 pytest 4개, 개인값 검사 | 각각 종료 0, pytest 138 통과 | `round4/public-pytest.log`, `round4/public-scan-private.log` |
| 운영 지정 pytest, Google 호환성 검증, 개인값 검사 | 각각 종료 0, pytest 109 통과 | `round4/ops-pytest.log`, `round4/ops-google-validate.log`, `round4/ops-scan-private.log` |
| `python3 -B operation.py preflight`, `stage`, `apply` | 각각 종료 0, 운영 전환 1회 | `round4/operation-preflight.log`, `round4/operation-stage.log`, `round4/operation-apply.log`, `round4/operation.jsonl` |

설치 직전은 직전 RELEASE `adf54d7`, 진행 중 턴 0, 최근 1시간 Errno 28 0건이었다. 현행 게이트웨이와 메일 신호 plist SHA-256은 3차 기록과 일치했다. 새 조립본의 대상 파일 50개를 후보 트리와 대조하고 실행 런타임에서 가져오기와 요구 조건 검사를 확인했다. 메일 신호 → 게이트웨이 순으로 내렸고 새 릴리스 설치기를 루트 홈에 한 번 실행했다. 구성 해시 변경 0건, 금고 및 관리 파일 해시 유지, 링크·영수증 전환 일치였다. 게이트웨이 → 메일 신호 순으로 올렸다. 디스크 여유는 정지 직전 87,930,085,376바이트, 설치 직후 87,923,957,760바이트, 재연결 후 87,719,632,896바이트였다.

**M1 통과.** 링크 6개와 RELEASE가 새 운영 커밋이다. 재시작 뒤 hejo·Discord 연결, 로컬 기록 API HTTP 200·`history-v1`, 허브 PID 유지, 새 ERROR·Traceback 0건을 확인했다. `layout.json`은 없었고 `channels.json` 바이트는 설치 전후 같았다. 적용 명령 종료 뒤 읽기 전용 재확인에서도 같은 결과였다. 운영 릴리스는 `7a5ef64b1955-discord-sections`이며 롤백은 미실행이다. 증거는 `round4/final.json`, `round4/gateway-log-summary-new.json`, `round4/postcheck.json`이다.

교차 검토와 공개·앱 릴리스, 실물 M2~M4는 후속이다.

## 5차 공개 재통합과 6판 검증 — 2026-11-26

공개 브랜치 `hejo-discord-sections-public-20261125`에서 원격 `github/main`의 `f8d91c5082c3fda36ee8223b6adf900348b3909e`를 병합했다. 병합 커밋은 `5df810abf920af1e9fa113b888d2f234ca97414b`, 6판 반영 후 공개 최종은 `a6d5e9a16aa7beb1f7ebb6ad149bb093879dcae9`다. 마지막 원격 조회 및 조상 확인으로 fast-forward 조건을 확인했다.

유일한 충돌은 AT-SM-02 해시였다. OWNER-PROFILE과 Discord 배치의 기존 근거 주석을 두고, 병합한 규격의 실제 SHA-256 `d8eeb1045d4650f8d1383fcfc0568537f3ebdd320a182ee3a10fcdbf3ceb119c`를 사용했다. 병합 파일에서 `discord_layout` 정의 1개와 루트·클라이언트 참조 2개를 걷어낸 JSON이 원격 부모 규격과 같았다. 공개판의 기존 디스코드·텔레그램 시험 파일은 기준판과 바이트가 같다.

AT-DK-22는 6판대로 `41e6765`의 Discord 정의를 Python 리터럴로 확인한다. 참조는 루트와 클라이언트에 각각 1개, 서버에 0개를 확인한다. 줄 기준판은 기존 디스코드 시험의 바이트 비교에 사용한다. 같은 시험 blob을 운영 `hejo-discord-sections-ops2-20261126`의 `d0336c80c240f2a31dc7572aa240fd5bc31f0082`에 반영했다. 운영 제품 코드와 규격은 설치된 `7a5ef64`와 같고 그 릴리스가 유지되고 있다.

| 검증 | 실제 결과 | 증거 |
|---|---|---|
| 공개 `a6d5e9a` 지정 pytest 4개, 개인값 검사 | 각각 종료 0, pytest 138 통과 | `round5/public-pytest.log`, `round5/public-scan-private.log` |
| 운영 `d0336c8` 지정 pytest | 종료 0, 109 통과 | `round5/ops-pytest.log` |
| 공개 `bash app/scripts/build.sh`, 앱 시험 바이너리 컴파일·서명 | 각각 종료 0 | `round5/app-build.log`, `round5/app-test-compile.log`, `round5/app-test-sign.log` |
| 공개 `app/.build/app-tests --discord-sections`·`--discord`·`--telegram` | 각각 종료 0 | `round5/discord-sections.log`, `round5/discord.log`, `round5/telegram.log` |
| 병합 규격 JSON 및 해시, 시험 blob, 원격 tip 확인 | 모두 일치. 두 worktree 깨끗함 | `round5/schema-merge-check.log`, `round5/shared-test-blob.log`, `round5/public-remote-main-final.log` |

다음 단계는 이 공개 커밋의 교차 검토와 화면에서의 푸시 승인이다. 앱 릴리스와 M2~M4는 그 뒤에 진행한다.
