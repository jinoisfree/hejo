# TASK-03D-4-R5 구현·자체 시험 보고

## 결과

공통 관측기의 PID0 열거 및 한정 종료 확인을 보완했다. 영향 시험55개 통과. 최종본 서비스 중단 없는 observe1회는 PROCESS_OBSERVATION_BLOCKED로 종료했다. PID0 문제는 이 관측에서 해소됐으며 남은 차단은 **ZombieProcess2건**이다. 계약대로 종료 확인을 시도하지 않았고 코드 변경·재관측 없이 반환한다. 성공한 운영 readiness 또는 배포 완료로 표시하지 않는다.

## 변경

[패치](logs/task03d-4-r5/observation.patch), [고정 해시](logs/task03d-4-r5/frozen-hashes.json).

정확히 int인 PID0만 kernelSentinel로 기록하고 uid/identity/executable 접근을 생략한다. bool/문자열/음수 및 양수 identity 오류는 계속 차단한다. 부모 PID0 제외와 열거 PID0 처리는 별개다.

양수 PID와 생성시각을 이미 확보했고 기대 self/ancestor/HUB/service 목록에 없는 항목의 정확한 NoSuchProcess에만 confirm_absent를 한 번 호출한다. 해당 PID가 없다는 확인만 exitedDuringObservation으로 기록한다. 존재·재사용·권한 오류·Zombie·기대 항목 소멸은 차단한다. LiveBackend와 Provider의 실제 연결을 추가했으며 psutil ZombieProcess가 NoSuchProcess의 하위형인 경우도 부재 성공으로 처리하지 않는다. 원 예외는 고정 exceptionKind와 단계만 저장하고 메시지·argv/env는 저장하지 않는다. 기존 오류 행 및 최소 identity는0600 증거에 남긴다.

종료 확인은 해당 PID의 점시점 사실이며 자식·다른 importer·writer 부재를 대신하지 않는다. 공통 scan 밖의 우회 필터나 전체 scan 재시도는 없다. 기존 concurrent·CAS·TTL·고정 apply/restore validator 경계를 유지했다.

## 검증과 실제 관측

[시험 기록](logs/task03d-4-r5/test-run.json), [최종 원문](logs/task03d-4-r5/tests-final.stderr). 최초54개 및 최종55개 모두 종료0. 변경 공통 관측기 기존17시험, R4 실제 LiveBackend 가짜 OS/API 통합25시험, 신규 종료 경계13시험이다. 새 importer/저장 실패·관측 proof 미생성·apply/restore 고정 validator 연결을 포함한다. 실제 제품 전체 시험은 반복하지 않았다.

[실제 명령/종료](logs/task03d-4-r5/observe-run.json), [분류](logs/task03d-4-r5/classification.json). 최종 고정본 observe 종료1,818행: kernelSentinel1·otherUid448·otherExecutable360·candidate7·오류2. 오류는 executable 단계 ZombieProcess2이며 종료 확인 호출0회다. 기대7후보 외에 새로운 허용을 추가하지 않았다. process 증거는 worktree 비추적 `.build/task03d-4-r5-local/observe-once/`에0600으로 보존했다. scan에서 종료돼 live concurrent에는 미도달이며 airport/readiness는 실행하지 않았다. 저장 증거 외 추가 프로세스 조회를 하지 않았다.

Zombie를 무시하는 정책 변경은 이번 계약 밖이다. 준비본 검토 시 이 안전한 차단의 운영 처분을 판단해야 하며 임의 종료·자동 재시도는 하지 않는다. 과거 D4/R3 원인은 미확정이다. R4의 gone2를 이번 Zombie2와 동일 프로세스/동일 원인이라고 소급하지 않는다.

## 보존과 인계

[재시도 준비안](retry-plan.md)은 새 관측기/adapter 해시·명령·실제 차단을 반영했다. 이전 준비서는 [보존본](logs/task03d-4-r5/retry-plan-before.md)에 있다. 새 gateway정상1/실제실패복구추가1 및 MAIL/BRIDGE/ADMIN각1은 미승인 제안이며 소진된 승인이나 미사용 복구 주기를 전용하지 않는다.

기존 상위 DB 선택 제품 후보·manifest/archive·고정 배포 실행기는 변경하지 않았다. 기존 A 연결/자격/scope, 설정DB, Hermes 본체, 실제 서비스 제어/readiness/apply/restore·sync·커밋·푸시는 변경/실행하지 않았다. 사용자에게 상위 후보 표시 전 전체 하위 선택이나 scope 저장을 요구하지 않는다. 실제 DB 선택·미래 하위 읽기·독립 사용자 환경·Git 반영은 미완료다. 자체 시험을 최종 독립 검토로 표시하지 않는다.
