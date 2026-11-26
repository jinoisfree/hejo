# TASK-02 구현 인계: 설치 없이 새 Notion API 연결 준비

## 판단과 받은 설계

[확인] **격리 후보 구현·자체 시험 완료**다. [현재 handoff의 TASK-02](handoff.md)를 수행했다. 연합개발·고위험, 필요/도달 증거는 모두 수준 2다. 사용자 검토 승인으로 V-HNA-01 착수 차단이 해제된 범위이며 최종 독립 검토 완료를 뜻하지 않는다. 실제 운영 연결(AT-HNA-06), 적용, 재시작, 커밋·푸시는 미실행이다.

hejo 기준은 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`, 구현 브랜치는 `role-workflow/19-c704553b`다. TASK-01의 관련 원본 543개를 현재 파일과 비교해 변경 0을 확인했다. 설치된 18번 후보 11개 해시도 이전 preflight와 일치한다. 현재 운영 수집 HEAD `cf79f4527949c88a9b74612872cf4c09a51441db`만으로 후보를 구성하지 않았다. TASK-01 재현을 다시 실행하지 않았다.

## 변경 책임과 재적용 산출물

제품 변경은 구현 worktree 아래 임시 코드 사본에만 작성했다. 공식 산출물은 이 보고와 [logs/task02/](logs/task02/)다. 기존 TASK-01·18번 보고/시험/로그, 운영 설치본·공유 수집 사본·hejo gate/UI는 수정하지 않았다. tasks의 TASK-02 상태 칸만 검토 대기로 갱신했다.

| 후보 파일(team-kit 기준) | 변경과 이유 |
|---|---|
| `lib/hermes_packs/mac_apps/catalog.py` | remote_app의 기존 연결 전용 설명을 제거했다. 기능 원본은 계속 `local_install_required=false`이며 grant를 만들지 않는다. 가상 후보는 기존 `service` 분류를 사용해 실제 설치 앱 목록과 구분하고, 표시 이름도 같은 catalog에서 가져온다. |
| `lib/hermes_packs/mac_apps/app_catalog.json` | 기존 Notion 항목에 표시 이름 `Notion`만 추가했다. 기존 설치 비필수 선언은 그대로 사용한다. |
| `lib/hermes_packs/mac_apps/discovery.py` | 설치 후보·기존 Obsidian 서비스·catalog API 후보를 connection_key로 한 번 합치고 직원별 grant로 연결/연결 가능 상태를 계산한다. 기존 grant 전용 remote 보완 분기를 제거했다. 남은 미설치 grant 처리는 로컬 필수/미등록 앱용이다. |
| `lib/hermes_facility/app_connect.py` | 신규 connect도 remote_app 메타데이터를 사용할 수 있게 했다. change의 기존 grant+setting step 검사와 실제 제출·저장·권한 경로는 유지했다. |

재적용 원본은 [candidate.patch](logs/task02/candidate.patch), 전후 SHA-256 원본은 [candidate-hashes.json](logs/task02/candidate-hashes.json)이다. 패치 SHA-256은 `2b3c15c2100bee0e67ca158d3f3754a3904f97414b8977ef68b6ecdbd0557fb7`이다. [build-candidate.py](logs/task02/build-candidate.py)는 기존 문맥이 정확히 한 번 있어야 임시 사본을 수정한다. 실제 patch 도구의 dry-run·정방향 적용·역방향 복원 후 파일 해시가 모두 맞았다([patch-check.json](logs/task02/patch-check.json)). 운영에 바로 적용하라는 지시는 아니다.

## 기대값과 실행 결과

TASK-01의 실패 관측을 재사용하지 않고 새 요구를 성공 단언으로 옮겼다. `TARGET_FAIL`·skip·xfail 없이 후보 하네스가 통과했다. 시험 명세와 수락 기준은 변경하지 않았다.

| 수락 시험 | 이번 후보에서 실제 확인한 것 |
|---|---|
| AT-HNA-01 | Notion 설치 유/무 모두 직원별 후보·관제 항목·connect 행동 한 번. API 미설치는 거부 사유가 아니다. 기존 A 설정을 유지하며 목록/문서 조회의 전체 저장 바이트가 불변, B grant 0. |
| AT-HNA-02 | 설치 유/무 × 자격 없음/유효/무효/네트워크 오류: 실제 gate → parser/run_command → app_connect → credentials/scopes가 `VALUES_REQUIRED`/`CHOOSE_SCOPE`/`TOKEN_INVALID`/`NETWORK`에 도달했다. 페이지는 자동 선택되지 않는다. 저장 자격뿐 아니라 새로 제출한 무효 자격·네트워크 오류와 그 입력 취소도 확인했다. |
| AT-HNA-03 | B가 명시 제출한 자격의 staging, 입력 없이 재개, 입력 취소, 명시 페이지 선택 후 실제 transaction 저장, 대기 중 재개, 실제 undo를 설치 유/무로 실행했다. A의 전체 로컬 파일(자격·config·미완료 journal)과 공유 명부/금고의 A 슬롯이 불변이다. staging 뒤 새로 추가한 무관한 공유 슬롯도 취소·확정·undo에서 보존된다. B 자격은 직접 제출한 B 값이며 A에서 복사하지 않는다. |
| AT-HNA-04 | grant 전 후보 표시만으로 도구 미등록. 위조 change/values/scope 거부. 실제 GateServer.authenticate의 미등록 기기 거부, 재확인 없는 행동 거부. 명시 선택·transaction 뒤 B 도구 등록 및 선택 범위 집행, A 페이지에 대한 본문 접근 거부. undo 뒤 이미 등록된 handler도 `APP_NOT_CONNECTED`. 기존 빈 범위 거부와 범위 밖 거부 유지. |
| AT-HNA-05 | 설치 필수/알 수 없는 앱의 `APP_MISSING`, 기존 A의 자격·페이지 설정 접근, 기존 미완료 입력의 resume/변경 거부·journal 보존, 설치/가상 후보 중복 없음. 관련 기존 구현 시험 97개 통과. |
| AT-HNA-06 | 미실행. 실제 계정·직원·API·운영 적용은 후속 단계다. |

신규 B의 실제 transaction은 `committed=true`와 선택 grant/범위 저장까지 확인했다. 신규 도구 활성화에 필요한 재시작 경계는 **`RESTART_REQUIRED`로 남겼다**. 같은 요청 재개가 다시 transaction하지 않고 journal을 보존하는 것도 확인했다. 재시작을 성공 대역으로 넘기거나 실제 gateway를 실행하지 않았다. 연결 저장 후 권한 검사는 같은 fixture의 실제 AppContext/라이브 grant/scope 경로를 직접 호출한 수준 2이며 재시작 후 운영 도구 성공이 아니다. 실제 인증 함수 거부는 확인했으나 소켓 종단 간 인증/실제 AppKit 조작은 미실행이다.

## 자체 시험·대역과 증거

| 명령(로컬 경로는 매개변수) | 실제 종료 코드·결과 | 증거 |
|---|---|---|
| `python3 -B logs/task02/launch.py RUNTIME CORE INSTALLED_KIT COLLECTION WORKTREE acceptance` | 0, PASS 22(격리 probe/요약 포함), 오류 0, 미실행 1(AT-HNA-06) | [acceptance-run.json](logs/task02/acceptance-run.json), [stdout](logs/task02/acceptance-stdout.log), [stderr](logs/task02/acceptance-stderr.log) |
| 같은 명령의 `regressions` 모드 | 0, 8개 시험 파일·97 passed, 격리 위반 0 | [regressions-run.json](logs/task02/regressions-run.json), [stdout](logs/task02/regressions-stdout.log) |
| 같은 명령의 `mutation-grant` 모드 | 1, B change 위조 거부 단언 실패 1개 | [mutation-grant-run.json](logs/task02/mutation-grant-run.json), [stdout](logs/task02/mutation-grant-stdout.log) |
| 같은 명령의 `mutation-candidate` 모드 | 1, 신규 연결을 다시 막자 단언 실패 10개 | [mutation-candidate-run.json](logs/task02/mutation-candidate-run.json), [stdout](logs/task02/mutation-candidate-stdout.log) |
| 같은 명령의 `mutation-scope` 모드 | 1, 범위 검사를 제거하자 단언 실패 3개 | [mutation-scope-run.json](logs/task02/mutation-scope-run.json), [stdout](logs/task02/mutation-scope-stdout.log) |
| `python3 -B logs/task02/verify-patch.py INSTALLED_KIT WORKTREE` | 0, patch dry-run/apply/reverse 및 후보 Python/JSON 구문 확인 | [patch-check.json](logs/task02/patch-check.json) |
| `python3 -B logs/task02/check-evidence.py WORKTREE` | 0, 실행 증거/해시·신규 공개 산출물 패턴 검사·worktree 무변경 확인 | [evidence-check.json](logs/task02/evidence-check.json) |

각 실행은 Python 3.14.7, 임시 HOME/HERMES_HOME, 가짜 명부·자격·HTTP, 코드 전용 snapshot 560개를 사용했다. 기존 owner/설정/DB/자격/원래 시험의 owner fixture는 복사하지 않았다. 설치 탐색·HTTP·admin transport·CLI 프로세스 transport만 대역이다. CLI transport는 실제 stdin/parser/dispatcher를 실행한다. registry/setup/staging/transaction/undo/scope와 gate document/perform은 후보 또는 기존 실제 함수다. transaction용 manifest/플러그인 topology는 가짜 홈에서 구성한다. 하위 에이전트는 쓰지 않았다.

Python audit guard가 fixture 밖 운영 읽기/쓰기·네트워크·프로세스를 거부한다. guard 자체를 금지 동작 probe로 검사했다. core 버전 import의 로컬 git 시도는 TASK-01과 같은 출처에서 거부된 것으로 기록하며 실행 허용하지 않는다. 예상 밖 거부와 실제 외부 송신은 0이다. 회귀 시험의 기존 고장 주입·설치/네트워크 대역은 원래 시험대로 유지했다.

변이 세 개는 각각 별도 임시 사본에만 적용했다. 실행 snapshot 해시가 모드별로 남고 fixture가 제거된다. 재적용 패치에는 변이가 들어 있지 않다. 모든 실행에서 복사 원본·설치 후보·보조 코드 manifest가 전후 동일했다. 신규 source 수명은 시험 종료까지이며 제품에 설치하지 않는다.

## 회귀 시험 조정과 초기 실패 처분

[regressions.py](logs/task02/regressions.py)는 관련 catalog/connect/registry/scope/unicode/setup/manifests/connections_apps 시험을 실행한다. 신규 서비스가 생기는 두 구현 시험의 정확한 목록 literal만 새 계약에 맞췄다. legacy Notion grant가 있는 직원은 연결 가능 목록에 추가하지 않았다. 수정은 임시 사본에만 있고 [regression-adjustments.patch](logs/task02/regression-adjustments.patch)와 전후 해시가 남는다. 수락 시험이나 역사적 18번 미연결 거부 시험은 수정하지 않았다.

초기 실패는 삭제하지 않고 `logs/task02/attempt01/`, `regressions-attempt01~03/`에 보존했다. 첫 후보 하네스는 YAML을 JSON으로 읽은 fixture 오류와 연결 행동 기록까지 조회 불변 비교에 넣은 오류로 종료 1이었다. YAML parser를 쓰고 조회/문서의 바이트 불변과 명시 connect의 보호 슬롯 검사를 각각 해당 경계에서 확인하도록 바로잡았다.

회귀 첫 시도는 코드 전용 snapshot에 없는 설치 facade를 pytest가 플러그인 package 초기화 때 요구해 97 setup 오류였다. 제품 초기화를 대체하지 않고 시험 collection을 별도 suite로 옮겼다. 다음 시도는 새 서비스 목록 literal·정적 검사에 필요한 JS 소스 누락으로 3 failed/94 passed, 그다음은 Swift 소스 누락으로 1 failed/96 passed였다. 코드 사본에 JS/Swift 원본을 포함하고 새 서비스의 정확한 기대 목록을 반영한 최종 실행은 97 passed다. 원래 owner fixture를 사용하거나 운영 경로를 허용해 통과시키지 않았다.

`prior-candidate/`는 API 가상 항목을 실제 설치 목록과 나누기 전의 중간 후보와 당시 증거다. 최종 후보는 기존 service 분류를 사용한다. 최종 검토는 최상위 candidate.patch와 acceptance/regressions 증거를 기준으로 해야 한다.

## 설계 차이·남은 위험·다음 검토

승인 설계에서 목표/책임/저장 형식의 변경은 없다. catalog 표시 이름 보완과 가상 항목의 기존 service 분류는 같은 catalog 책임에서 처리했다. discovery의 기존 remote-only 분기는 단일 후보 흐름으로 통합·제거했다. 새 저장소·허용표·창·제품 wrapper·전환 flag는 만들지 않았다. 회귀 suite 복제와 하네스의 transport 대역은 격리 시험 경계이며 제품 경로가 아니다.

검토자는 **신규 connect 준비의 grant 전제 제거와 change의 grant 유지가 분리돼 있는지**, 가상/설치 후보가 connection_key로 합쳐지는지, transaction 전후 보호 슬롯 비교 및 세 변이의 검출 근거를 확인해 달라. V-HNA-02 중 격리 구현·자체 시험의 증거를 이번에 제공하며 최종 처분은 검증 담당의 판단이다. 운영 적용·실제 사용자 선택/읽기·최종 독립 검토는 여전히 남아 있다. 운영 복구 기준은 18번 적용 상태다.

운영 `airport-check`, 전체 hejo 빌드·전체 제품 시험은 미실행이다. 이번 후보는 운영/수집 파일을 바꾸지 않는 별도 team-kit 사본이며, 운영 홈을 읽는 검사나 앱 전체 릴리즈를 이 후보 시험에 연결하지 않았다. 운영 적용 전의 구체 점검·복구·재시작 횟수는 후속 인계에서 확정해야 한다. 새로운 범위 밖 기술 부채 수정은 없다. 커밋·푸시 대상으로 제안하지 않는다.
