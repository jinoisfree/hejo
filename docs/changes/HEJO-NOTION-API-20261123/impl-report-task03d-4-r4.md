# TASK-03D-4-R4 구현·자체 시험 보고

## 결과와 범위

동시성 관측 및 단계/한정 복구 연결을 새 adapter에 구현했고 가짜 OS/API25시험을 통과했다. 실제 observe1회는 차단됐다. **준비 보완 부분 완료·검토 반환**이며 새 운영 제어 승인을 요청할 완료 상태로 주장하지 않는다. 제품·Hermes 본체·설정/DB·자격·서비스·기존 archive는 변경하지 않았다. 실제 readiness/apply/restore와 airport, 재시작·sync·커밋·푸시는0회다.

## 변경과 설계 적합성

수정본은 [runtime_adapter.py](logs/task03d-4-r4/runtime_adapter.py), [패치](logs/task03d-4-r4/adapter.patch), [고정 해시](logs/task03d-4-r4/frozen-hashes.json)다. 관측기와 기존 caller의 evidence/identity helper는 그대로다. 새 장부·권한 원본·본체 RPC를 추가하지 않았다. 기존 caller.run은 호출하지 않고 좁은 단계 연결을 adapter가 소유한다.

V-HNA-D4-03: inspect 기반 writers/overlap 상수를 제거했다. 기존 task03b의 lsof access descriptor·전후 코드 안정성·worktree 상태 방식과 공통 process evidence hash/문맥/차단 개수를 결합한다. fresh 조건 검사에서 각 근거를 소비하며 unknown은 거부한다. 공통 scan과 열린 파일 관측은 점시점·동종 runtime 범위의 증거이며 모든 미래 쓰기 부재 보장이 아니다. CAS와 유지보수 창은 계속 필요하다.

V-HNA-D4-04: capture(모두 실행)→추가3서비스 부재/기존 gateway 유지 airport→stopped fresh process/lease/concurrent/CAS→고정 validator 순서를 연결했다. restore-airport는 새 gateway identity/idle와 추가3서비스 부재·실제 nonzero 검사 원문, restore-ready는 새 정지 문맥을 요구한다. 후보/known mixed 복구 proof는 허용하고 외부 해시·모드 변경은 보존/거부한다. data unknown, 추가서비스 복귀, 등록 unavailable, 만료 근거로 복구하지 않는다.

자동 복구는 새 공식 idle와 실패 checker를 얻을 수 있는 경로에 한정한다. 기동 불능/적용 실행 실패처럼 이 근거가 없는 상태는 수동 종료한다. [재시도 준비안](retry-plan.md)에 정확한 명령과 수동 처분을 적었다. 더 넓은 기동 실패 복구는 완료 주장하지 않는다.

## 실제 시험과 대역

[시험 명령/결과](logs/task03d-4-r4/test-run.json), [최종 원문](logs/task03d-4-r4/tests-final.stderr), [시험 코드](logs/task03d-4-r4/test_live.py). 최종 종료0·25개 통과. LiveBackend.snapshot/runtime/lease/services/concurrent 및 Provider.conditions를 그대로 실행하고 OS 프로세스/launchctl/lsof·공식 API·배포 inspect 입력만 가짜로 공급했다. 고정 deploy-scope.readiness 함수는 실제 파일에서 불러 apply와 restore proof를 검사했다. 실제 배포 execute/replace는 호출하지 않았다.

writer/unknown+동일 해시, PID0 부모와 양수 부모 오류, 새 importer·lease busy·metadata/identity 교체·TTL/순서/airport 실패, candidate/known mixed 복구·외부 해시/모드·DBunknown·복귀한 추가서비스·proof tamper를 검증했다. 정상 적용 proof 뒤 새 gateway identity를 통한 복구도 포함한다. sourceinspect 자체는 가짜 데이터이므로 실제 설치 CAS 성공 증거는 아니다.

첫 실행 종료1(19개 중8개 실패)은 fixture에 core/collection 입력이 없어 실제 airport 경계에 도달하지 못한 시험 구성 오류였다. 이를 채운 재실행19개 및 추가 경계 포함25개가 각각 종료0이다. 기대값을 완화하지 않았다. 과거 제품90/474 및 배포20 전체 시험은 반복하지 않았다.

## 한 번의 실환경 읽기와 잔여

[observe 기록](logs/task03d-4-r4/observe-run.json), [분류](logs/task03d-4-r4/observation-classification.json). 최종 고정본의 실제 종료1, PROCESS_OBSERVATION_BLOCKED. 원문은 worktree 비추적 `.build/task03d-4-r4-local/observe-once/`0600에 있다. 768행 중7후보의 기대 identity는 일치했고 수집 오류3건이 차단됐다. PID0 identity 단계 collectionError1, executable 조회 gone2다. 역할·공식 idle/lease 입력은 수집됐지만 common scan에서 종료되어 live concurrent는 미도달이다. PID0 오류는 부모 PID0 제외와 별개인 열거 경계이며 이 코드 버전에서 남아 있다. final 코드 수정·재조회는 하지 않았다.

기존 collector는 오류를 kind로 정규화해 원 예외 클래스 이름을 행에 보관하지 않는다. 따라서 PID0 행의 실제 예외 클래스는 확정하지 않고 code branch에 따른 추론과 구별한다. adapter 실패는 Refused와 단계/audit를 별도 저장했다. 이 기록 한계와 열거 PID0 처분은 후속 검토 대상이다. gone은 안전하게 차단한 실제 transient 관측이며 재조회로 성공 전환하지 않았다. 최초 D4/R3 실패 원인으로 소급하지 않는다.

## 보존·남은 작업

[보존 검사](logs/task03d-4-r4/preservation-check.json)에 설치 코드·후보·archive·기존 산출물·Git 결과를 남긴다. retry-plan 이전 원문은 [보존본](logs/task03d-4-r4/retry-plan-before.md)에 있다. 사용자 승인 주기는 소진 상태이며 새 gateway 정상1/실제실패복구추가1, 추가3서비스각1은 제안일 뿐이다. 실제 연결/읽기·다른 사용자 컴퓨터/계정 검증·배포/Git 반영과 최종 독립 검토는 미완료다. 자체 시험을 독립 검토로 표시하지 않는다.

보존 감사 최종 종료0: 설치522·후보13·archive33·과거865산출물 일치, 패치 dry-run/apply/reverse 각각0, Git diff/status 비어 있음. 감사기 첫2회 종료1은 자체 정규식 및 결과 파일 생성 전 링크 검사 오류였으며 기록을 보존했다. 최종 문서23파일·로컬 링크15개 검사 통과. 관측/실행 코드에는 변경이 없다.
