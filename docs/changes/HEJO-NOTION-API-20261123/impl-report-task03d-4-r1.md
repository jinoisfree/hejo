# TASK-03D-4-R1 관측 증거 보완 보고

## 결과와 범위

[확인] 관측기 보완본과 가짜 공급자 시험을 제출한다. 최초 D4 runtime의 정체는 **미확정**이며 추측을 제외 규칙으로 넣지 않았다. 현재 runtime 조회0·서비스 제어0·실제 readiness0·apply/restore0이다. 과거 추가3서비스 각1주기와 gateway 정상1주기 소진 상태는 그대로다.

새 책임은 기존 정비 관측의 공통 수집뿐이다. 제품/본체/새 RPC/영구 장부를 만들지 않았다. [handoff의 R1](handoff.md), [원 D4 보고](impl-report-task03d-4.md)를 기준으로 원본을 보존하고 `logs/task03d-4-r1/process_observation.py`에 보완본을 작성했다. 수락/설계/verdict/tasks 원본은 수정하지 않았다.

## 변경 계약

1. 공통 수집기는 동일 uid·실행파일 후보를 관측한다. 기존 preflight/stopped의 이름 필터와 PID만 이용한 자기/ancestor 제외, 사라진 프로세스 예외 무시를 대신한다. 다른 uid/executable은 메타데이터로 구분하며 수집 실패는 성공으로 취급하지 않는다. psutil adapter는 지연 호출이고 이번에는 실행하지 않았다.
2. PID·생성시각·실행파일·부모 PID/생성시각·관측 시각 및 오류 단계(gone/accessDenied/reused/collectionError)를 수집한다. identity를 다시 확인하며 PID 재사용을 통과시키지 않는다. 원문 argv/env/payload·오류 메시지·사용자 파일 내용은 조회/저장하지 않는다. iterator 예외도 이전까지 모은 항목과 함께 기록한다.
3. private0700 디렉터리에 exclusive/no-follow 생성·0600·flush/fsync·바이트 확인으로 증거를 먼저 저장한 뒤 안전 판정을 한다. 저장 실패는 `EVIDENCE_WRITE_FAILED`이며 안전 판정 자체를 실행하지 않는다. 저장 매체 실패 시 raw 증거를 남길 수 없다는 한계는 명시적으로 실패로 반환하며 해시를 꾸미지 않는다. 같은 증거 파일을 덮어쓰지 않는다.
4. 자기/ancestor/HUB 제외에는 PID+생성시각+실행파일+부모 계보와 기존 분류 근거 해시가 모두 필요하다. caller는 기존 검토된 identity와 근거를 공급해야 하며 임의로 role/hash를 만들어 허용해서는 안 된다. preflight에서만 serviceFamily 역할을 허용하고 stopped에서는 해당 항목도 차단한다. 분류 근거의 의미를 새로 자동 추론하지 않는다.
5. 수집 중 발견한 unknown/gone/권한 거부를 후속 조회로 지우거나 성공으로 승격하지 않는다. 이전 proof 또는 저장 도중 나타난 proof는 `PREVIOUS_PROOF_PRESENT`로 거부하며 읽거나 삭제/덮어쓰지 않는다. 공개 반환은 고정 reason·개수·해시·readinessCreated=false뿐이다. private 저장 실패 시 blockedCount는 미판정(null)이다.

[한계/후속 연결] 이 제출본은 **관측 전용**이며 readiness writer를 의도적으로 포함하지 않는다. `OBSERVATION_CLEAR_NOT_READINESS`는 운영 적용 허가가 아니다. 이후 승인된 운영 인계에서 preflight와 stopped 모두 이 수집기를 사용하고, 해당 호출의 reason/hash를 확인한 뒤 기존 서비스/idle/lease/CAS/airport/data 조건을 별도로 결합해야 한다. 기존 D4 스크립트는 역사적 증거로만 보존했으며 그대로 재실행하는 경로를 승인하지 않는다. 이번에는 live 경로에 연결하거나 실제 readiness를 만들지 않았다. 기존 proof를 소비하는 적용 실행기의 계약을 변경하거나 우회하지 않았다.

## 가짜 공급자 검증

[확인] 최종17개 시험 모두 통과했다. fixture는 지정 worktree 비추적 임시 폴더에서만 생성/제거했다. 실제 adapter는 시험에서 호출 금지로 대체했다. 제품90/474·배포20 시험 및 운영 airport-check는 반복하지 않았다.

| 경계 | 독립 단언 |
|---|---|
| 신규 후보·첫 관측 뒤 transient gone | private identity/오류 단계 보존, 공급자1회 호출, 차단·proof 없음 |
| AccessDenied·iterator 중간 예외 | 고정 오류 범주와 부분 항목 보존, 예외 메시지 비노출 |
| 관측 중/기준과 다른 PID 생성시각 | 동일 PID를 제외하지 않고 차단 |
| self/ancestor/HUB·근거/부모/executable 불일치 | 완전 결합만 제외, 누락/불일치는 차단 |
| serviceFamily | preflight만 허용, stopped 차단 |
| 저장 실패·기존 증거·symlink | fail closed, 기존 바이트 보존, 안전 판정 미호출 |
| 이전 proof·저장 중 새 proof | 이전 proof 유지 및 거부, readiness 없음 |
| 저장→판정 순서 | 판정 진입 시 파일/identity 이미 존재, 저장 실패 시 판정 호출0 |

첫15시험 실행0 및 저장/판정 분리 후15시험 실행0은 attempt01/02로 보존했다. 최종17시험은 순서/실패 미판정 단언을 추가한 변경본이며 종료0이다. [명령/종료 코드](logs/task03d-4-r1/test-run.json), [최종 원문](logs/task03d-4-r1/tests.stderr.txt)을 참조한다. 자체 시험이며 독립 검토가 아니다.

## 변경본·보존 증거

- 추가파일: [관측기](logs/task03d-4-r1/process_observation.py), [시험](logs/task03d-4-r1/test_observation.py), [재적용 패치](logs/task03d-4-r1/observation.patch).
- 변경 전 역사적 스크립트 및 추가 파일 SHA-256: [change-hashes.json](logs/task03d-4-r1/change-hashes.json).
- 가짜 경로 patch dry-run/apply/reverse 각각 종료0, 적용 바이트 일치: [patch-check.json](logs/task03d-4-r1/patch-check.json).
- 과거 산출물784개·설치522파일(바이트/모드/mtime)·후보13파일·archive33파일 보존: [preservation-check.json](logs/task03d-4-r1/preservation-check.json).
- Git diff/status/rev-parse 각각 종료0, 변경 없음, HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`.

운영·실계정·비밀·설정/DB·외부 유입·본체·sync·커밋·푸시 변경 없음. 새 관측기의 실환경 조회 성공이나 재배포 가능 상태를 주장하지 않는다. 기존 연결/실제 Notion 읽기·독립 사용자 환경 검증은 별도 미완료다.

## 검토로 반환

V-HNA-D4-01의 실패 증거 누락을 관측기/가짜 시험 수준에서 보완했다. 계획 담당은 저장 전후 순서·필터 보수화·caller의 identity/basis 결합·과거 proof 거부를 검토하고 재개 인계에 이 관측 경로를 지정해야 한다. 추가 서비스 재제어 및 새 정상 적용 주기는 기존 승인 소진과 별도로 새 범위 판단/승인이 필요하다. 이번에는 요청하거나 소비하지 않았으며 미사용 실패복구 주기를 새 적용 재시도로 전용하지 않는다.
