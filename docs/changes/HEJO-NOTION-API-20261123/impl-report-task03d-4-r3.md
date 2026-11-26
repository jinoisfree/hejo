# TASK-03D-4-R3 실제 입력 공급자 연결 보고

## 결과

**부분 완료.** 실제 입력 adapter와 별도 observe/preflight/stopped 진입점을 구현했고 가짜 영향/통합 시험47개가 통과했다. 허용된 실제 읽기1회는 self-ancestry 수집 단계에서 종료1이었다. 서비스·제품 쓰기/실제 readiness는0회이며 자동 재조회하지 않았다. 최종 보완본은 실환경 미검증이다. [재시도 준비안](retry-plan.md)에 명령·해시·수동 조건·새 한도 제안과 잔여 순서/복구 검토 경계를 적었다. 승인만 남은 완료 상태로 주장하지 않는다.

## 실물 생산자 연결

[adapter](logs/task03d-4-r3/runtime_adapter.py)의 LiveBackend는 비어 있는 callback이 아니다.

| 기존 계약 | 실제 생산자 |
|---|---|
| runtime/idle | read_runtime_status + stale/live + 공식 owner home identify→status→identify; PID/start/home/protocol/answering_pid 결합 |
| lease | 기존 running_turns의 active lease COUNT 읽기 |
| 서비스 metadata | launchctl list/print-disabled 및 기존 plist/canonical/stat 대조; 정의·disabled 변경 거부 |
| 고정 소스/CAS | 핀 검증 후 기존 deploy-scope.validate/inspect, 기존 manifest/core/링크/archive 검사 |
| 역할 근거 | R1 source-roles 및 R2 source-maintenance 고정 해시와 현재 제품 진입점 코드 대조; 현재 서비스 소속/entry를 기존 역할에 결합 |
| expected identity/basis | 현재 self/ancestor, 기존 HUB identity/entry/6코드, 승인 gateway runtime/부모 chain, 세 서비스에서 기존 entry와 일치하는 runtime만 선택; scanner 전체 허용 금지 |
| airport | 명시 preflight에서만 기존 ./airport-check 원문 실행/0600 보존, stopped는300초 이내 원문 해시 사용 |
| stopped | preflight family PID+생성시각의 소멸, 서비스 등록 부재, 현재 lease/CAS 재검증; 단순 정지 flag 주입 없음 |
| data | 명시 data-state 입력을 기본 unknown으로 두고 실제 확인 없는 승격 금지 |

관측 모드와 readiness 모드는 분리했다. observe 분기에는 caller.run/airport/readiness writer 호출이 없으며 시험에서 금지 mock으로 확인했다. preflight/stopped는 수락된 maintenance_observation.run에 연결돼 있다. 서비스 제어/apply/restore 실행 기능은 adapter에 없다. private 경로/identity는 지정 worktree의 비추적 `.build/task03d-4-r3-local/`에만 보존했다. 비밀·argv 원문/env/payload를 저장하지 않았다.

## 실제1회 읽기 결과 및 한계

[실행 기록](logs/task03d-4-r3/observe-run.json): 실제 adapter 종료1, stderr 비어 있음. 서비스 정의/코드 검사 뒤 self-ancestry 단계의 collectionError를 private0600에 저장했다. [저장 증거 분류](logs/task03d-4-r3/observation-classification.json)를 남겼다. 이 시점에는 전체 snapshot·공식 runtime/lease·전 프로세스 관측이 완성되지 않았으므로 정상 idle 또는 신규 importer 존재를 주장할 수 없다. airport는 필요 단계에 도달하지 않았고 observe 모드에서 실행하지 않았다.

최초 실행 버전은 예외 종류를 collectionError로 일반화해 정확한 예외 종류가 누락됐다. 자체 코드 점검과 가짜 계보에서 PID0 커널 경계값을 양수 process identity로 다루면 실패함을 확인했다. 최종본은 부모 목록의 PID0 경계값만 제외하고 예외 종류를 private 오류 증거에 추가한다. 양수 PID의 AccessDenied/identity 불안정은 그대로 실패다. **실제 이번 실패가 PID0 때문인지는 확정하지 않는다.** 원 D4 runtime 정체에도 소급하지 않는다. 실제 실행 버전2파일은 observed-version으로 별도 보존했으며, 최종 보완본은 live 재실행하지 않았다.

## 시험과 변경 식별

최종 `python3 -B -m unittest -v test_adapter test_observation test_integration` 종료0,47개 통과. 새 adapter13시험과 부모 계보 처리 영향의 기존34시험을 실행했다. [실행](logs/task03d-4-r3/test-run.json), [원문](logs/task03d-4-r3/tests.stderr.txt).

새 시험은 official runtime 입력 형식/누락/identity 불일치, AccessDenied/gone, 오래된 session/변경된 역할, service identity 교체, 관측의 caller/airport 미도달, 실제 Provider→caller의 가짜 preflight/stopped proof, PID0 부모 경계다. 실물 psutil/service/소켓 호출은 가짜 공급자로 대체했다. 기존34개는 관측기 부모 처리 변경 영향 때문에 반복했으며 제품90/474·배포20 전체 시험은 반복하지 않았다. adapter 수정 전12시험 통과 기록은 attempt01/02에 보존했다.

[change-hashes.json](logs/task03d-4-r3/change-hashes.json)은 실제 관측 버전과 최종 버전을 구분한다. 수락된 maintenance_observation.py는 무변경이다. [보존 검사](logs/task03d-4-r3/preservation-check.json) 종료0: 과거830산출물·설치522파일 바이트/모드/mtime·후보13파일·archive33파일 보존. Git diff/status/head 각각 종료0, 추적 변경 없음, HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`.

## 반환 사항

최종 실제 입력 연결의 live 성공은 미검증이다. 재시도 계획의 preflight/airport 시점과 기존 중단 순서, restore readiness 생산 연결에 대한 명시적 검토가 남는다. 원래 절차를 조용히 바꾸거나 현장 inline 보완으로 완료라고 주장하지 않았다. 최종본 검토와 이 잔여 경계 처분 후 새 유지보수 승인 범위를 판단해야 한다.

소진된 추가3서비스각1·gateway정상1 승인 및 미사용 실패복구 주기를 재시도에 사용하지 않았다. 이번 서비스 제어/실제 stopped/readiness/apply/restore/제품·본체·실계정·자격·설정DB·외부 유입·sync·커밋·푸시는0회다. 실제 연결/읽기·다른 사람의 환경·전체 배포/Git 완료는 별도 미완료다.

패치 감사 최초 실행은 AssertionError로 종료1이었다. JSON 끝 개행 정규화 후 패치를 다시 생성했고 가짜 경로 dry-run/apply/reverse 및 바이트 대조는 모두 통과했다. [최종 패치 검사](logs/task03d-4-r3/patch-check.json), artifact-audit-attempt01.json에 구분해 기록했다. 제품 코드는 변경하지 않았다.
