# TASK-01 구현 인계: 현재 Notion 신규 연결 실패의 격리 재현

## 판단·범위

[확인] 배정된 **제품 무변경 재현은 완료, 제품 후보 구현은 보류**다. 받은 설계는 [handoff.md](handoff.md), spec/design v1, 연합개발·고위험·초기 필요 증거 수준 2다. 이번 증거도 외부 HTTP와 설치 탐색을 대역으로 한 수준 2이며 독립 검토나 실제 연결 성공 판정이 아니다. TASK-02는 착수하지 않았다.

검토 대상 hejo는 `role-workflow/19-c704553b`, 기준 HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`이다. 운영 수집 HEAD `cf79f4527949c88a9b74612872cf4c09a51441db`만으로 복원하지 않았으며, 설치된 현재 소스의 18번 후보 11개가 [preflight의 candidate](../HEJO-OWNER-TOOLS-20261123/logs/notion-deployment/preflight.json)와 모두 일치한 것을 확인한 다음 코드만 복사했다. 파일별 SHA-256과 전체 543개 복사 파일은 [run.json](logs/task01/run.json)에 있다.

## 원인과 관측

[확인] 설계의 원인 설명과 현재 코드·격리 결과가 일치한다. API 자격이 잘못됐는지 검사하기 **전**에 설치/기존 grant 전제로 새 진입이 차단된다. 18번의 기존 연결 전용 경계가 새 요구에 부족한 것이며, 18번 코드 미적용으로 분류할 근거는 없다.

| 경계 | 실제 코드 위치(team-kit 기준) | 실행 관측 |
|---|---|---|
| 기능 원본 | `lib/hermes_packs/mac_apps/app_catalog.json:81`, `catalog.py:38` | Notion은 이미 `local_install_required=false`. `remote_app`은 이 조건을 확인한다. |
| 최초 후보 | `lib/hermes_packs/mac_apps/discovery.py:138` | 설치 scan과 Obsidian 서비스로 시작. 뒤의 원격 보완은 기존 grant에만 적용된다. 미설치 A는 한 번 보이고 미연결 B는 0개다. |
| 관제 문서·행동 | `gate/connection_manager.py:187`, `:240` | 후보가 없는 B에는 항목·연결 행동도 없다. 요청을 위조해 보내도 `invalid_action`. 설치 대조군은 한 항목과 연결 행동을 제공한다. |
| 직접 연결 | `lib/hermes_facility/app_connect.py:531` | 미설치의 원격 fallback은 기존 grant가 있어야 한다. B는 자격 없음/유효/무효/네트워크 오류의 네 경우 모두 `APP_MISSING`, HTTP 0회다. |
| 설치 대조군 | `app_setup.py:120`, `:185`, 실제 CLI → app_connect | 각각 `VALUES_REQUIRED`, `CHOOSE_SCOPE`, `TOKEN_INVALID`, `NETWORK`. 유효 자격에서도 선택값은 빈 목록이고 B grant는 0개다. |

원시 익명 결과는 [stdout.jsonl](logs/task01/stdout.jsonl), 마지막 실행 stderr는 [stderr.log](logs/task01/stderr.log)다. `TARGET_FAIL` 5개는 새 요구의 기대값 불충족을 명시한 것이다. 재현 실행 종료 0은 관측·격리 검사 성공을 뜻하며 수락 시험 전체 통과를 뜻하지 않는다.

## 수락 기준별 도달 범위

| 시험 | 현재 결과와 증거 범위 |
|---|---|
| AT-HNA-01 | 미설치 목표 실패(후보 0). 설치 대조군 후보·관제 항목 1개. 조회·초기 진입에서 A 보존, B grant 생성 0. |
| AT-HNA-02 | 미설치 네 자격 조건 모두 목표 실패(`APP_MISSING`). 설치 대조군은 기존 준비/오류 경로 도달. 제품 콜백을 성공 대역으로 교체하지 않았다. |
| AT-HNA-03 | B 시작·오류 시 A의 전체 로컬 파일(가짜 자격·config·미완료 journal 포함), 공유 명부의 A 항목, 공유 금고의 A 슬롯, 루트 config 불변. B의 자격 파일도 불변. 기존 A의 설정 폼을 받고 제출 없이 버렸을 때도 불변. **미설치 신규 B의 staging 이후 취소·선택 확정·트랜잭션·되돌리기는 미도달**이다. |
| AT-HNA-04 | 실제 gate 인증 함수가 알 수 없는 기기를 `unknown`으로 거부. 재확인 없는 요청은 `reauth_required`. B의 설정 위조는 관제에서 `invalid_action`, 설치된 B의 직접 change는 `INVALID_ARGUMENTS`. 위조 values도 거부. 미연결 B 도구 미등록, stale handler는 `APP_NOT_CONNECTED`. 기존 연결에서 빈 범위 `APP_SCOPE_REQUIRED`(조회 0), 범위 밖 `APP_OUT_OF_SCOPE`(조상 메타데이터 1회, 본문 조회 0). 소켓 전체 인증 흐름과 신규 B 연결 후 경계는 미실행. |
| AT-HNA-05 | 미설치 로컬 필수/알 수 없는 앱은 `APP_MISSING`. 미설치 A 설정은 같은 A 자격으로 `CHOOSE_SCOPE`, 저장된 선택 유지. 기존 미완료 journal은 `resume`, change는 `CONNECTION_IN_PROGRESS`, journal 바이트 불변. 설치 Notion 중복 없음. |
| AT-HNA-06 | 미실행. 실제 직원·계정·페이지·운영 환경을 사용하지 않았다. |

## 변경·대역·재사용

더한 것은 이 보고와 `logs/task01/{launch.py,harness.py,run.json,stdout.jsonl,stderr.log,check-evidence.py,evidence-check.json}`, 초기 시도 기록뿐이다. tasks의 TASK-01 상태 칸만 보고 링크로 갱신했다. 제품 코드·수락 기준·수락 시험·기존 18번 증거는 변경/삭제하지 않았다. 설계 차이와 범위 밖 제품 정리는 없다.

기존 하네스에서 clean environment, 임시 홈, 코드 전용 snapshot, Python audit guard, 가짜 A/B, 실제 gate → CLI 호출 연결, HTTP 대역 구조를 재사용했다. 이번에는 관련 없는 LLM 학습·진단 dispatcher 전체를 실행하지 않았다. 설치 탐색(`discovery.scan`), HTTP(`urllib.request.build_opener`), admin 읽기 transport, 프로세스 CLI transport만 격리 대역이다. CLI transport는 실제 parser/run_command를 호출한다. discovery/document/perform/app_connect/credentials/scopes/registry/scope 집행 함수는 원본 그대로다. 이 코드는 `logs/`의 재현 도구이며 제품 경로로 설치하지 않는다. fixture는 실행 후 제거된다.

초기 하네스 시도도 삭제하지 않았다. `attempt01/`은 aiohttp import의 시스템 MIME 파일 읽기를 guard가 차단해 종료 1. 이후 하네스에서 Python 기본 MIME 표만 쓰도록 외부 환경을 제한했다. `attempt02/`~`attempt04/`는 core 버전 표시 import가 시도한 로컬 git subprocess가 차단되어 종료 1이었다. 마지막 실행은 정확히 그 호출 출처만 예상된 **거부**로 기록한다. 프로세스 허용이나 제품 콜백 대체를 추가하지 않았다. 네트워크·프로세스·fixture 밖 읽기/쓰기의 능동 probe를 모두 거부했으며 예상 밖 차단은 0이었다. 운영 비밀 파일은 열지 않았다.

Mutation check는 제품/임시 후보 수정 금지 배정이므로 미실행이다. 대신 설치 유/무 대조군으로 같은 실제 준비 경로의 도달 차이를 관측했고, guard 자체는 금지 동작을 직접 시도해 확인했다. 기존 역사적 APP_MISSING 기대값을 지우거나 완화하지 않았다.

## 검증 기록

| 명령 | 실제 결과 | 대상·로그 |
|---|---|---|
| `python3 -B logs/task01/launch.py RUNTIME CORE INSTALLED_KIT COLLECTION WORKTREE` | 최종 launcher/child 종료 0. 재현 오류 0, 새 목표 실패 5. Python 3.14.7. | 위 HEAD + 현재 후보 11개·543개 snapshot의 실제 SHA-256. [run.json](logs/task01/run.json), [stdout.jsonl](logs/task01/stdout.jsonl) |
| `python3 -B logs/task01/check-evidence.py WORKTREE` | 종료 0. 증거 해시·실패/미도달 분리·산출물 문법·신규 산출물 개인값 패턴 검사 통과. | [evidence-check.json](logs/task01/evidence-check.json) |
| 전체 빌드·전체 제품 시험·`airport-check`·운영 연결·재시작·sync·커밋·푸시 | 미실행(이번 배정 범위 밖) | 없음 |

소스 복사본과 설치 후보 11개 및 복사에 쓰인 원본 모두 실행 전후 동일했다. 구현 worktree의 추적/미추적 변경은 없고, 기록은 인계에서 지정한 계획 담당 문서 폴더에만 남겼다. 실제 경로는 대화 인계에 제공하며 공개 문서에 개인 절대 경로를 넣지 않는다.

## 다음 설계 검토에 필요한 판단

[제안] 수정 책임은 설계대로 catalog → discovery → app_connect다. `catalog.py`의 기존 remote_app 설명은 기존 연결 전용 전제를 정리할 필요가 있고, `discovery.py`는 `local_install_required=false`인 기능을 기존 설치 후보와 connection_key로 합쳐 직원별 grant 상태를 계산해야 한다. `app_connect.py`는 신규 connect의 설치 fallback과 change의 기존 grant 권한 검사를 분리해야 한다. `app_catalog.json`에는 Notion 기능 선언이 이미 있으므로 새 Notion 허용표를 만들 이유는 없다. gate/UI의 소비 불일치는 관측하지 않았다.

grant 전제 제거는 **후보 발견·신규 connect 준비에만** 한정해야 한다. `change`의 grant+설정 step 검사(`app_connect.py:549`), 실제 사용자 자격·페이지 제출, 기존 staging/transaction/undo, 라이브 grant 검사·scope 집행은 보존해야 한다. `route=tool` 전체를 원격으로 열거나 후보 조회만으로 명부·금고·자격을 생성하면 안 된다. B 선택값을 A에서 가져와서는 안 된다.

검토자는 `TARGET_FAIL`와 재현 성공의 구별, 원격 후보 중복 제거 조건, 신규 B의 미도달 항목, 인증의 함수 수준 증거 한계, 예상 core 버전 probe 거부 처리를 특히 확인해 달라. G3 독립 검토 뒤에만 TASK-02를 별도 인계해야 한다. 실사용 성공·운영 적용·앱 전체 릴리즈·18번의 수집 보존 문제는 이 보고로 해결됐다고 판단하지 않는다.
