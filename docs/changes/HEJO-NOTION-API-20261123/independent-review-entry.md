# 독립 검토 읽기 진입점

이 문서는 검토 안내이며 독립 판정이 아니다. 현재 대화는 구현 참여자다. 검토자 실행·배정은 하지 않았다. [현재 대상 대조](logs/independent-review-entry/checks.json).

## 원본과 읽는 순서

1. 이 저장소의 docs/ARCHITECTURE.md, 작업 spec.md·design.md·handoff.md, [배포 계약](distribution-plan.md)을 읽는다. 누적 문서의 옛 미실행 상태는 작성 시점 이력이며 [사용자 확인](user-confirmation.md)과 후속 보고를 대조한다. 정상 사용을 다시 변경하지 않는다.
2. [04A-R1](impl-report-task04a-r1.md) → [공개 입력 계획](public-input-plan.md) → [04B-R1](impl-report-task04b-r1.md) → [04C](impl-report-task04c.md)를 읽는다. 보고는 주장 목록이며 코드 검토를 대신하지 않는다.
3. 외부 개발 worktree의 실제20파일과 hejo 개발 worktree의5증거를 checks.json의 root/path/hash로 찾는다. 실제 로컬 worktree 경로는 기존 작업 인계에 있다. 외부 기준 cf79f4527949c88a9b74612872cf4c09a51441db, hejo 기준39f954c1bd3a50fd27d4f11a3b03774d0e74aa41이다. 아직 커밋되지 않은 변경본이므로 HEAD만으로 버전을 특정하지 않는다.
4. [Git 문서 후보 목록](git-document-scope.md)은 공개 반영 후보32파일과 제외 대상을 고정한다. 공개 후보가 아닌 로컬 설계/운영 이력도 필요하면 검토 원본으로 읽되 공개 복사를 허용하는 것은 아니다.

## 실제 코드와 수락 근거의 대응

| 검토 책임 | 실제 진입점 (외부 개발 worktree 기준) | 기대값·시험 근거 |
|---|---|---|
| 한정 수집·무쓰기·타 작업 보존 | sync: collect_code(228), 옵션 분기와 기존 전체 수집 호출자 | distribution-plan의DIST-01~03; tests/test_sync.py의code_collection(301), FIFO(383), staged_index(400); task04a-r1/tests.stdout의134시험; 기존task04a 변이 로그 |
| 신규 CLI·설치·영수증·실패 복구 | starter-manifest, starter-templates/hermes-connections.py, install_support.py의runtime_python(23),connection_launcher(165),code_payload(187),modern_main(357) | DIST-04~08; tests/test_make_starter.py, test_starter_runtime.py의fresh_distribution(240),fresh_install(266),충돌/rollback 시험 |
| 기존 연결·상위 범위·권한 | hermes/plugin-store/team-kit의__init__,app_connect/app_scope/app_setup/connection_checks,contracts,mac_apps catalog/discovery,notion api/operations | checks.json 실제13수집 파일; hejo evidence/accepted-tests의5파일; 기존03D-1-R1 수락/회귀 및04C 대표23시험 |
| 생성 전체와 실제 소비자 | 기존make-starter/starter-public와lib/hermes_facility/connections, hejo gate TeamKit 호출부 | task04b/build-result.json의401파일 재현/검사; task04b-r1/fixture-result.json의실제 두 홈 gate 성공; private 실행기 대역 범위 직접 확인 |

줄 번호는 이번 해시 기준의 탐색 도움이다. 전체 함수·기존 호출자·실패 반환을 읽어야 한다. .py.txt는 수락 증거 사본이며 그대로 실행되는 시험 경로가 아니다. 원래 격리 후보/실행기와 환경을 확인해야 한다.

## 실행기와 증거 한계

외부 개발 worktree의 .build/task04a-r1/integration.py 및 .build/task04b-r1/fixture_integration.py가 보고 해시와 일치한다. 정확한 해시·모드는 checks.json에 있다. 이번에는 실행하지 않았다. 후자는0600이며 audit hook,홈별 가짜 APP_ROOTS,정확한 시스템 버전 metadata 허용 경계를 포함한다. private 경로를 공개 코드에 복사하지 않는다.

04A-R1은 가짜 connections 모듈 통합이고04B-R1은 실제 connections 통합이다. fixture-result.json이 최종 성공이며 integration-result.json/fixture-attempt01.json은 앞선 실패다. 두 runtime 경로가 같은 Python을 사용하므로 독립 컴퓨터 증거가 아니다. 원본 private 실행기는 로컬에서 읽을 수 있으나 공개32파일만으로 재현 가능한 실행 묶음은 아니다. 재실행이 필요하면 먼저 기존 임시 홈/네트워크 차단/사용자 상태 접근 금지 경계를 확인한다. 운영 경로로 실행하지 않는다.

04C 최초 index 사전 해시는 영구 보존되지 않았다. 이후 staged0과 파일 해시 일치로 이를 소급 입증하지 않는다. 삭제된 증거가 아니라 처음 저장되지 않은 증거 공백이며 보고에 명시돼 있다.

## 최종 검토에 남은 것

- 구현/설계에 참여하지 않은 검토자의 실제 코드 검토, 필요한 수락 실행 및4.2 설계 적합성 별도 판정. 현재 준비 문서는 그 판정이 아니다.
- 기존 고정 패턴 검사 외 최종 공개 문서/코드의 개인정보 심사. 검사를 위해 금고나 실자격을 읽지 않는다.
- 공개 환경에서 재현 가능한 통합 fixture가 필요한지 판정. 필요하면 private 실행기에서 개인 경로 없는 최소 시험을 기존 시험 책임 안에 반영하고 재검증해야 한다. 해시만으로 충족 처리하지 않는다.
- hejo 최신 기준 포함 및 그 변경 영향 재검증, 최종 명세/판정 문서 선정. 일반 개발 이력과 공개 snapshot 이력을 임의 병합하지 않는다.
- 미래 하위 실제 발견, B 신규 연결과 별도 A 보존, 다른 사람의 독립 환경은 사용자 현재 정상 사용 확인과 별도 조건이다. 증거 확보 전 전체 완료하지 않는다.

이번 준비에서 새 제품 결함을 판정하거나 시험을 반복하지 않았다. 운영·서비스·공개 checkout·merge·커밋·푸시는 미실행이다. 검토 진입점 준비는 끝났으며 추가 준비 문서를 반복 생성할 필요는 없다.
