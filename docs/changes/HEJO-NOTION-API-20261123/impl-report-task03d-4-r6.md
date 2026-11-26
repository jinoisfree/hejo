# TASK-03D-4-R6 구현·자체 시험 보고

## 결과

공통 collector/Provider/LiveBackend에 제한적 zombie 상태 확인을 연결했다. 영향 시험66개 및 최종본 실제 observe1회가 통과했다. 결과는 **OBSERVATION_CLEAR_NOT_READINESS**이며 실제 운영 readiness 생성·서비스 제어·적용 성공이 아니다. 준비본 검토로 반환한다.

## 변경과 계약

[패치](logs/task03d-4-r6/observation.patch), [고정 코드/시험 해시](logs/task03d-4-r6/frozen-hashes.json).

정확한 ZombieProcess가 발생한 뒤 양수 PID+생성시각을 이미 확보했고 기대 PID가 아닌 항목만 해당한다. collector가 audit를 만들고 Provider→LiveBackend→공통 observe_zombie 책임으로 새 Process handle을 가져온다. identityBefore가 원본과 같아야 status를 읽고, STATUS_ZOMBIE일 때만 identityAfter를 다시 읽는다. 세 조건이 모두 일치한 경우만 error를 initialError로 보존하며 terminatedZombie로 기록한다. 확인은 항목당1절차이며 전체 scan 재시도나 폴링이 아니다.

기대 self/ancestor/HUB/service, identity 미확보/재사용, running/sleeping, AccessDenied, 상태 확인 중 NoSuchProcess, 불안정은 계속 차단한다. zombie 확인에서 소멸해도 NoSuchProcess 부재 확인으로 전환하지 않는다. 부모 종료를 살아 있는 child 허용 근거로 쓰지 않는다. 기존 lsof/코드 안정성·CAS·lease·서비스 정지 계약은 그대로다.

원 예외의 고정 종류 및 before/status/after·단계·횟수만 기존 private0600 증거에 추가했다. 원 메시지·argv/env는 저장하지 않는다. kill/reap·부모 서비스 제어는 구현/실행하지 않았다. 새 일반 감시 장부나 본체 변경이 없다.

## 시험

[실제 명령/결과](logs/task03d-4-r6/test-run.json), [원문](logs/task03d-4-r6/tests.stderr), [새 시험](logs/task03d-4-r6/test_zombie.py). 종료0·66개 통과. R5의55개와 새11개이며 제품90/474 전체 시험은 반복하지 않았다. R4의 실제 LiveBackend 가짜 OS/API apply/restore 고정 validator 연결 및 observe proof 미생성도 영향 범위에서 통과했다.

새11개는 안정된 zombie, running/sleeping, 전후 identity 재사용, identity 미확보, AccessDenied, 상태 확인 중 소멸, 기대4역할, 살아 있는 child importer, 저장 실패다. 실제 LiveBackend.observe_zombie와 Provider 전달을 가짜 psutil Process/status로 실행한다. 기존 일괄 Zombie 차단 시험은 확인 공급자가 없는 입력으로 계속 차단되며 기대값을 완화하지 않았다. 새 설계 계약에 따라 충분한 확인 증거가 있는 경우만 별도 성공 시험을 추가했다.

## 실제 읽기1회

[명령/종료 코드](logs/task03d-4-r6/observe-run.json), [분류 및 별도 동시성 요약](logs/task03d-4-r6/classification.json). 최종 코드 고정 후 observe 종료0.795행: kernelSentinel1·otherUid425·otherExecutable360·terminatedZombie2·candidate7, 오류0. zombie 확인2절차, NoSuchProcess 부재 확인0회. 실제 raw는 지정 worktree `.build/task03d-4-r6-local/observe-once/`0600에 보존했다. 재관측하지 않았다.

공통 process 증거를 소비한 live concurrent에도 도달했다. lsof 종료1·stderr 없음·열린 write descriptor0, 코드615파일 전후 안정성 true, worktree clean, overlap false다. lsof 종료1은 단독 성공 근거가 아니며 기존 생산자의 stderr/exit 범위·process 증거·코드 안정성·Git 상태 조건과 함께 평가됐다. 공식 runtime idle true·lease0도 확인했다. 이 점시점 관측을 미래 유지보수 창의 안전 보장으로 재사용하지 않는다.

airport·실제 capture/stopped/readiness·apply/restore·서비스 제어는 실행하지 않았다. 기존 R5 Zombie 두 항목과 이번 항목을 동일 identity라고 소급 단정하지 않으며 최초 D4/R3 원인은 미확정으로 남긴다.

## 보존·다음 단계

[재시도 준비안](retry-plan.md)에 새 해시와 관측 결과를 반영했고 기존 적용/복귀 명령·실제 실패 시 한정 복구/수동 종료 조건을 유지했다. [이전 준비서](logs/task03d-4-r6/retry-plan-before.md)와 R5 증거는 보존했다. 새 gateway정상1/실제실패복구추가1 및 추가3서비스각1은 아직 미승인 제안이며 사용하지 않았다. 다음은 계획 담당의 준비본 검토와 별도 사용자 승인 판단이다.

기존 상위 DB 선택 제품8파일 후보·manifest/archive/실행기는 변경하지 않았다. A 연결·자격·scope, 본체·설정DB·실계정/API·sync·커밋·푸시는 변경/실행하지 않았다. 상위 DB 표시·명시 선택·미래 하위 발견/읽기·다른 사용자 환경 성공·Git 반영은 별도 미완료이며 전체 하위 선택을 우회책으로 요구하지 않는다. 자체 시험을 최종 독립 검토로 표시하지 않는다.
