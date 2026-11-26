# TASK-03D-3 — 이식성 사전 점검·적용 전 유지보수 창 차단

**이식성 소스 점검에서 제품 결함을 발견하지 못했으나, 승인된 운영 적용은 실행하지 않았다.** 대상 gateway 계보 밖에서 동일 Python 실행 환경을 사용하는5개 프로세스를 관측했다. 공식 process identity 기록은1개를 serve로 식별하고4개는 일치 기록이 없었다. 이들의 source importer/겹침 여부가 미확인이라 [준비서](scope-deployment-plan.md)의 적용 전 조건을 충족하지 못했다. 다른 작업을 중지하거나 unknown을0으로 채우지 않았다. [종료 상태](logs/task03d-3/deployment-not-executed.json)는 blocked_before_service_stop이다.

## 받은 범위·현재 변경본

[handoff](handoff.md)의 TASK-03D-3, [단계별 승인](staged-validation-review.md), [이식성 완료 조건](portability-acceptance.md)을 따랐다. 사용자 승인은 고정8파일·기존 서비스 정상1/실제 실패 복구 추가 최대1주기에 유효하며 다시 묻지 않았다. 내부 등록 직접 관측 unavailable만으로 차단/자동 rollback하는 과거 조건은 적용하지 않았다. 실제 차단은 **다른 importer/동시 작업 없음의 미확인**이다.

지정 worktree/브랜치와 HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`은 유지한다. 고정 제품 패치 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`, 실행기 `910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673`, manifest `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`를 직접 대조했다. 기존 archive를 validate하고 설치8대상의 BASELINE·0644·applyBlockers 빈 목록을 확인했다. prepare/패치 재적용/제품 시험은 하지 않았다.

제품 코드·서비스 정의·본체·공유 수집 사본은 무변경이다. 추가한 것은 이 보고와 logs/task03d-3/의 읽기 관측·감사 도구/증거다. 실제 개인 경로·원문 process/service 증거와 준비 주소는 지정 worktree의 비추적 `.build/task03d-3-local/`에만 둔다. 이 로컬 주소 파일은 제품 설정 원본이나 다른 사용자에게 전달할 산출물이 아니다.

## 이식성 사전 점검

[점검](logs/task03d-3/portability-check.json)은 후보 제품8파일과 catalog/discovery/app_catalog/app_registry 및 기존 가짜 홈 시험3파일, 총15개 파일의 해시와 점검 범위를 기록한다. 실제 API/자격 파일을 열거나 연결을 실행하지 않고 코드 흐름만 대조했다.

- catalog.remote_app은 `local_install_required=false` 메타데이터에서 원격 후보를 생성하고 discovery는 설치/기존 grant와 독립적으로 후보를 발견한다. Notion 데스크톱 설치나 현재 A 연결이 신규 후보의 전제는 아니다.
- app_connect.run은 전달받은 root/profile에서 profile_home을 계산한다. grant 없이 신규 connect 준비가 가능하며 change·실제 도구 집행·범위 확인은 유지한다. profile/home을 특정 운영자의 값으로 바꾸는 상수는 확인되지 않았다.
- credentials의 명시 제출 값은 해당 CLI의 candidate_values를 거쳐 선택한 home에서 판정한다. 빈 독립 설치는 자기 자격을 요구하며 다른 직원 A의 자격을 자동 복사하지 않는다. 후보 token reader는 요청된 profile home의 자료를 읽는 코드다. **운영 자격 파일을 실제로 읽은 것이 아니다.**
- setup은 현재 토큰의 API 응답에서 page/DB ID와 제목/관계를 만들고 사용자의 선택을 받아 저장한다. scope는 전달받은 home에서 해당 설치의 명부/grant/저장 선택을 읽는다. 특정 실제 workspace/page ID를 초기값으로 주입하는 변경을 발견하지 못했다.
- 지정 개인 홈/절대 경로 패턴과 현재 운영자 이름의 literal 점검은0건이다. 이는 위 경로의 제한적 코드 점검이며 전체 저장소/모든 사용자 환경의 이식성 증명이 아니다.

기존 hna_connections fixture는 임시 HERMES_HOME과 가짜 worker-a/worker-b, 가짜 자기 자격으로 catalog→setup→connect→gate·선택/취소/A 보존을 검증한다. test_hna/test_hna_r1은 가짜 HTTP/clock과 등록 소비자 경계를 다룬다. 기존90/474 결과는 이 후보의 격리 근거로 재사용했으며 실행하지 않았다. 가짜 홈이 바뀌는 성공을 **독립 사용자의 다른 실제 컴퓨터/자기 계정 연결 성공**으로 표시하지 않는다. 지원되는 같은 macOS 설치를 대상으로 하며 Windows/Linux 지원을 주장하지 않는다. 실제 연결/읽기 AT-HNA-06/10과 추가 독립 환경 완료 조건은 미실행이다.

## 실제 운영 관측과 차단 근거

| 관측 | 실제 결과·한계 |
| --- | --- |
| 실행기 validate/inspect | 각각 종료0. archive 무결성, 설치 BASELINE, 대상 모드0644, applyBlockers 없음. 수집 현재 entry18개는 읽기 결과이며 source-only 자기 복구의 전역 차단으로 사용하지 않았다 |
| 공식 runtime·lease 읽기 | 수정한 probe 종료0. SQL은 공식 running_turns의 COUNT만 수행했다. leaseReadable=true·runningTurnCount0·fresh/live·activeAgents0·derived activeWork=false·gatewayState=running. identify→status→identify의 PID/start/home 및 answering_pid가 결합됨.6개 served profile 관측 |
| 독립 runtime 관측 | 종료1. 같은 실행 환경의 gateway 계보 안1개, 밖5개, 읽기 거부0. argv/환경변수 없이 executable·PID/생성 시각·부모 계보만 대조.5개가 모두 team-kit을 import했다는 증거는 아니며, 무관한 프로세스라고 단정할 수도 없음 |
| 공식 process identity 대조 | 조사 명령 종료0.5개 중1개는 같은 PID/생성 시각의 serve 기록,4개는 일치 기록 없음. read-only JSON 해석만 했고 corrupt ledger quarantine API는 호출하지 않음. 이 명령의0은 유지보수 조건 충족이 아님 |
| 서비스 identity | 종료0. launchctl list의 argv/env 없는 표와 runtime 부모 계보에서 기존 승인 대상 서비스1개가 일치. 기존 plist는 regular file이고 metadata가 준비본과 같음. plist 내용은 읽지 않음 |
| 동시성/실제 readiness | 다른 importer 부재 미확인이므로 최종 overlap=false/writers0/busy 증거를 만들지 않음. 실제 APPLY_READINESS 없음 |

원문/최소 반환은 [runtime](logs/task03d-3/runtime-before.json), [process](logs/task03d-3/processes-before.json), [process 기록 대조](logs/task03d-3/process-classification.json), [서비스](logs/task03d-3/service-before.json) 및 각각의 run.json에 있다. 공개 로그는 개인 profile·PID 원문·경로·argv를 내보내지 않는다. 사전 관측을 나중 실행의 fresh readiness로 재사용하지 않는다.

첫 runtime probe는 active_work가 boolean false여야 한다고 잘못 가정해 종료1이었다. 실제 공식 생산자는 이 필드를 draining일 때만 목록으로 쓰며 빈 값은 없앤다(CORE gateway/run.py:4033~4040, status.py:1263~1268). 기존 승인 busy helper도 bool(state.get('active_work'))를 사용한다. [계약 근거](logs/task03d-3/operating-contract-evidence.json)와 [교정 설명](logs/task03d-3/runtime-contract-note.json)을 기록하고 attempt01을 보존했다. 수정 probe는 그 기존 boolean 의미에 정상 running/degraded 상태·restart 요청 없음·필드 형태·fresh identity·실제 lease0/active0 조건을 함께 요구한다. 이를 실제 busy 해소나 기준 완화로 쓰지 않았고, 어느 probe도 운영 readiness로 제출하지 않았다.

## 적용·복구·보존 결과

운영 코드 쓰기0, bootout/bootstrap/kickstart0, 정상 주기0, 복구 주기0, 앱 재시작0이다. 서비스는 중단하지 않았다. 적용 전 차단이므로 사후 후보 해시·새 기동/채널 복귀·사후 airport-check·공식 apps 보존 관측은 **미실행**이며 기존 결과로 대신하지 않는다. airport-check도 적용 전 gate를 통과하지 못해 실행하지 않았다. 실제 실패 rollback이 필요한 운영 변경은 발생하지 않았다.

실제 내부 등록은 unavailable로 유지하지만 그것이 이번 미실행 사유는 아니다. 사용자 승인으로 대체된 직접 등록 게이트를 되살리지 않았다. 본체 확장/임시 RPC/추가 진단도 시작하지 않았다. 다른 작업/독립 프로세스를 kill·park하거나 서비스 전체를 재시작하지 않았다.

설치 코드·관련 host 계약·대상8파일·링크·기존 여섯/제목/현재 archive와 후보·과거 산출물은 [최종 감사](logs/task03d-3/evidence-check.json)에서 대조한다. 자격/grant/scope·publication DB를 변경하지 않았고 사용자 선택값의 초기화/축소/확대·자격 복사를 하지 않았다. 운영 설정/자격/DB를 임시 fixture에 복사하지 않았다. lease COUNT 외 사용자 대화/DB 원문을 조회하지 않았다. 공유 수집 사본의 현재 상태는 inspect-before 시점과 비교하며 수정·sync하지 않는다.

## 다른 사용자에게 전달할 경로와 미완료

전달할 제품은 이번 운영 주소 JSON이 아니라 **개인값이 없는 호환 team-kit/공유 라이브러리·catalog/연결 CLI와 hejo 연결 화면의 배포 산출물**이다. 새 설치에는 이전 v1의 app_catalog.json/catalog.py/discovery.py 변경도 필요하다.8파일 delta만 임의의 옛 설치에 적용하는 방법을 독립 사용자 설치 절차로 제시하지 않는다. title 변경은 현재 app_setup 후보에 포함되지만 다른 baseline 의존성과 함께 버전을 맞춰야 한다.

hejo README의 앱/문 설치 경로와 docs/ARCHITECTURE의 조립 층·선택적 team-kit 경계를 확인했다. 이 저장소의 앱 설치 명령이 현재 비추적 team-kit 후보를 자동으로 배포한다고 볼 근거는 없다. 운영 저장소의 기존 공개 생성 경로에 맞춰 제품 소스/manifest/의존성·표준 설치 절차·개인값 검사 결과를 별도 수집/검증하고 공개 변경본·배포본에 반영해야 한다. 이 단계에서 생성기·sync·커밋·푸시·새 배포를 실행하지 않았다. 현재 worktree HEAD가 깨끗하다는 것은 위 제품 변경의 Git/공개 반영이 완료됐다는 뜻이 아니다.

독립 사용자는 자신의 지원 macOS 공항 설치/명부에서 기존 직원을 선택하고 자기 Notion API 자격과 상위 page/DB를 정상 연결 흐름으로 생성해야 한다. 현재 운영자의 경로/명부/자격/선택/로컬 archive를 전달하지 않는다. 다른 컴퓨터에 접속·설치하거나 다른 사람의 자격을 요청하지 않았다. 이 Mac의 적용 자체도 미실행이며, 향후 적용해도 다른 사용자 환경 연결의 완료 조건을 대신할 수 없다.

## 검증·남은 판단

[검증 실행 기록](logs/task03d-3/evidence-run.json), [문서 검사](logs/task03d-3/document-check.json)에 실제 결과를 기록한다. 증거 감사 첫 실행은 종료 후 작성될 자기 evidence-run 링크를 미리 검사해 종료1이었다. 다음 시도도 이전 실패 run의 원문 traceback 경로를 검사해 종료1이었다. 각 실패 원문은 로컬에 보존하고 공개용은 논리 경로로 치환한 뒤 최종 run을 새로 생성하도록 정리했다. 출력 예약 경로의 검사 문맥만 수정했고 두 실패 기록은 보존했다([기록](logs/task03d-3/evidence-run-attempt01.json)). 공개 traceback은 개인 경로를 논리 TASK로 바꾸고 원문은 비추적 로컬에 보존했다. 제품/운영 실패를 뜻하지 않는다. 새로운 제품 시험/변이·기존 전체 시험을 실행하지 않았다. 이번 증거는 제한된 이식성 소스 점검과 실제 운영 **사전 관측**이며, 수준3 적용 성공/실제 기능 성공을 주장하지 않는다. 자체 보고를 최종 독립 검토로 표시하지 않는다.

계획 담당에게 반환할 사항은5개 독립 runtime의 소속/importer 영향과 안전한 유지보수 창이다. 실행 환경이 같다는 사실만으로 제거하거나 무관하다고 분류하지 않는다. 관측 가능한 근거로 그 조건이 해소되면 **같은 승인 범위는 유지**하며 새 readiness·service identity·원문 검사부터 다시 확보할 수 있다. 이전 idle 관측을 재사용하거나 승인된 서비스 외 작업을 중지하는 권한을 추정하지 않는다. 운영 적용·실제 B 연결/읽기·독립 사용자 배포/실사용·수집/Git 반영은 미완료다.
