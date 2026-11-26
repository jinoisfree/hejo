# TASK-03D-4-R2 후보 필터 및 호출부 격리 통합 보고

## 결과

[확인] V-HNA-D4-02의 후보 필터 순서를 보완하고 새 preflight/stopped 호출부를 공통 관측기에 연결했다. 관련 가짜 시험34개 통과, R1 옛 관측기 변이에서 새 경계 단언 실패를 검출했다. 실제 runtime 조회·서비스 제어·실제 readiness·apply/restore는0회다. 최초 D4 runtime 정체는 미확정이다.

[범위] 기존 정비 관측 책임만 수정했다. 제품/본체/기존 고정 배포 실행기/manifest/archive·원 D4·R1·검토자 재현은 보존했다. [현재 인계](handoff.md)와 [검토자 재현](logs/review25/unrelated-process-repro.json)을 기준으로 하며 자체 시험을 독립 판정으로 표시하지 않는다.

## 실제 연결된 변경본

- [process_observation.py](logs/task03d-4-r2/process_observation.py): uid·identity·executable 및 재확인 후 후보만 부모를 조회한다. 동일 identity에서 안정적으로 다른 executable인 경우 부모 호출0이며, 이는 기존 동종 runtime 탐색 범위 밖이라는 뜻일 뿐 다른 runtime의 전역 안전성을 주장하지 않는다. uid/executable 자체 권한 거부·변화, 후보 부모 실패는 계속 차단한다. 후보 부모 조회 뒤 identity/executable도 다시 확인한다.
- 증거 저장 우선 계약은 유지했다. 분류는 저장한 JSON 바이트에서 다시 구성한 identity/근거를 사용한다. 원문 argv/env·payload를 수집하지 않는다. 공개 반환은 고정 reason·개수/해시·생성 여부이며 private 증거는0600이다.
- [maintenance_observation.py](logs/task03d-4-r2/maintenance_observation.py): `run('preflight', ...)`와 `run('stopped', ...)`가 실제로 `obs.observe`를 호출한다. reviewed 역할 입력의 basisRef로 근거 바이트를 읽고 인계된 basisSha256과 비교한 뒤 현재 PID/생성시각/executable/부모 identity를 대조하여 expected 목록을 생산한다. 단순 새 PID에 검토 role을 붙이지 않는다. identity 생산 실패도 최소 private 실패 증거로 남긴다.
- 관측 clear 뒤 private 증거 해시·phase·expected 문맥을 재검증한다. preflight는 officialIdle·lease0·동시 writer0·CAS 동일·airport 실제 성공/증거 해시·dataState 조건을 결합해 **preflight-context만** 저장한다. 이것만으로 readiness를 만들지 않는다.
- stopped는 위 조건에 더해 preflight 증거 해시/시각/동일 source·service·fingerprint 문맥, 서비스 정지/기존 프로세스 소멸을 결합한다. busy/concurrent 증거와 proof를 기존 deploy-scope readiness 형식으로 생성하며 새 processObservation 증거 참조를 추가한다. 마지막에 증거 및 gates를 재대조하고 proof를 exclusive 생성한다. 기존 proof는 시작 시와 관측 직후 거부하며 덮어쓰기/삭제하지 않는다.
- clear 아닌 결과·오류·증거 저장 실패는 readiness로 이어지지 않는다. 실패 기록마저 저장할 수 없으면 고정 실패 reason만 반환하고 생성 성공을 주장하지 않는다.

## 실물 경계와 시험 대역

새 caller는 실행 경로가 연결된 함수이며 서비스/실계정/CLI 실행 기능이 없다. psutil 공급자의 `processes()`는 실물 수집 adapter지만 이번에는 호출하지 않았다. caller의 `basis_bytes/current_identity/conditions/now`는 기존 승인 인계의 역할 증거·현재 identity·lease/정지/CAS/airport/data 계약을 공급하는 경계다. reviewed 목록은 기존 검토 기록에서 인계받는 입력이며 scanner가 역할을 만들어내는 두 번째 권한 원본이 아니다.

이번 통합시험은 이 모든 외부 경계를 Fake로 공급했다. 가짜 역할 근거→현재 identity→preflight→stopped→가짜 proof까지 새 caller를 통과하며 단순 관측기 시험으로 대신하지 않았다. 성공 proof는 **기존 고정 deploy-scope.py의 readiness 함수**에 가짜 context로 전달해 실제 형식/증거 검증을 통과했다. 실제 설치 경로 입력을 이 caller에 연결하거나 live readiness를 생성하지 않았다. 후속 운영 인계는 검토된 역할 근거 참조 및 현재 관측 생산자를 이 경계에 명시적으로 연결해야 하며 본 제출을 운영 실행 승인으로 해석해서는 안 된다.

## 시험 및 오류 처분

[최종 확인] `FIXTURE_ROOT=WORKTREE/.build/task03d-4-r2-local python3 -B -m unittest -v test_observation test_integration` 종료0,34개 통과. [실행 기록](logs/task03d-4-r2/test-run.json), [원문](logs/task03d-4-r2/tests.stderr.txt).

- R1 영향 회귀17개: transient·AccessDenied·PID재사용·부분 iterator 실패·private 저장 실패·이전 proof·근거 결합·증거 선저장.
- 통합/추가17개: 범위 밖 executable+parents 권한 거부에서 parents 호출0, 같은 executable 부모 실패 차단, executable 불안정/uid 권한 거부, 근거/identity 변경, unknown, clear+각 gate 실패, airport 실패, 오래된 증거, 해시 변조, 문맥 불일치, old proof 및 관측 직후 동시 proof, 저장 실패, 성공 proof의 고정 validator 통과. 하나의 gate 시험 안에서7개 조건을 각각 변조했다.
- 격리 R1 관측기 변이는 종료1이며 다른 executable 부모 조회 경계 단언이 실패했다. [변이 기록](logs/task03d-4-r2/old-code-mutation.json). 원본을 덮어쓰지 않았다.
- 편집 과정의 중복 블록 삽입으로 구문 검사 종료1이 있었고 시험 전 수정했다([편집 오류](logs/task03d-4-r2/edit-attempt01.json)). 최초32시험은 해시 변조 시험이 잘못된 인자(proof 경로)를 변조해1개 실패했다. 증거 경로로 수정하면서 관측 직후 proof 출현 검사도 추가하고 별도 시험을 작성했다. 최초 실패 로그는 attempt01로, 실제 원문은 비추적 private0600으로 보존했다. 기대값 완화 없이 최종34개 통과했다.

## 보존과 변경 식별

[해시](logs/task03d-4-r2/change-hashes.json)에 R1 before 및 새 관측기/caller/시험/패치 SHA-256을 고정했다. [패치](logs/task03d-4-r2/observation.patch)는 별도 빈 격리 폴더에 추가하는 형태이며 과거 증거에 적용하지 않는다.

[보존 감사](logs/task03d-4-r2/preservation-check.json) 종료0: 과거807산출물(검토자 재현 포함)·설치522파일 바이트/모드/mtime·후보13파일·archive33파일 보존. Git diff/status/rev-parse 각각 종료0이며 추적 변경 없고 HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`이다. 기존 제품90/474·배포20 시험과 운영 airport-check는 반복하지 않았다.

## 인계와 미완료

계획 담당의 새 caller/필터·실패 계약 검토가 필요하다. 실제 업무/Notion 연결·독립 사용자 환경·배포/Git 완료는 여전히 별도 미충족이다. 추가3서비스각1주기와 gateway 정상1주기는 소진됐다. 새 제어/적용 재시도에는 새로운 범위 승인이 필요하며 미사용 실패복구 주기를 재시도로 전용하지 않는다. 이번에 승인 요청/운영 조회/서비스 제어/실제 readiness/실계정/본체·제품·설정/DB·sync·커밋·푸시는 수행하지 않았다.
