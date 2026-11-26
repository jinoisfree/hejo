# TASK-03D-6-R1 — 저장된 비기대 runtime 조사

판정: 배정된 한 건의 저장 증거 대조 완료. 개발 제어 계보까지 좁혔으나 원 명령·책임 세션·제품 import 여부는 미확정이다. 운영 재시도 조건 해소로 판정하지 않는다.

## 확인 결과

- airport의 비기대 candidate는 한 건이다. capture 이후 생성돼 airport 관측 약 19.34초 전에 존재했다. 후보 생성은 BRIDGE stop 명령 시작 약 5.67초 뒤, ADMIN stop 명령 시작 약 4.35초 전이다. 이는 명령 시작 시각의 관계이며 stop 완료 시각이나 원인 일치를 뜻하지 않는다.
- 직접 부모 두 항목도 capture에는 없다. 그 다음 조상은 capture에서 otherExecutable로 관측됐고 review34에서 Codex와 Paseo Helper 계보로 확인됐다. 후보와 모든 저장 부모 identity는 airport의 서비스/관측 기대 identity와 불일치한다.
- 공식 spawn-ledger에서 후보 및 저장 부모의 PID+생성시각에 대응하는 기록은 0건이었다. 기록 부재는 비제품 프로세스라는 증명이 아니다.
- 현재 구현 역할의 공식 agent metadata에는 세션 연결 정보가 있지만 관측된 Codex PID+생성시각을 결합할 필드가 없다. 따라서 이 작업 helper인지 다른 개발 작업인지 확정할 수 없다. 관련 없는 세션이나 대화 본문을 탐색하지 않았다.
- review34가 허용된 제한 조회 1회를 이미 수행했다. 후보와 직접 부모 둘은 gone, Codex 조상은 동일 identity였다. 이번 실행자는 추가 현재 process 조회를 하지 않았다. 종료 후의 상태로 과거 차단을 성공 처리하지 않았다.

## 역할 및 인과 한계

증거는 ‘Codex/Paseo 개발 제어 계보에서 생성된 child’라는 발생 경로를 지지한다. ‘이번 실행자의 안전한 helper’, ‘다른 작업’, ‘독립 제품 importer/업무 생산자’ 중 하나로 확정할 원 명령 기록은 확보하지 못했다. 특히 같은 Python executable이나 종료 사실만으로 무관함을 판정하지 않는다. 실제 import 모듈과 당시 요청은 미확정이다. 기존 D4/R3의 실패 정체로 소급하지 않는다.

## 최소 후속 조치

1. 새 운영 중단 전에 호스트 담당자가 private identity와 생성 시각을 기준으로 해당 Codex 프로세스의 세션 소유자 및 그 시점의 tool 실행 메타데이터를 결합해야 한다. 필요한 값은 부모 PID/생성시각, 실행 시작 시각, 세션 식별 결합, 명령의 실행 파일·진입 모듈과 작업 폴더뿐이다. 전체 대화·인수·inline payload·환경·자격은 필요하지 않다.
2. 현재 공개 agent metadata와 공식 spawn 기록만으로 이 결합은 불가능했다. 해당 기록이 보존되지 않았다면 과거 원 명령은 미확정으로 유지한다. 새 scanner나 자동 허용 규칙으로 보완하지 않는다.
3. 발생자가 다른 개발 작업이면 그 담당자와 공유 설치 소스를 import/수정하는 작업의 일시 배출·신규 실행 자제 시간을 합의한다. 이번 helper라면 그 명령의 읽기/쓰기 및 import 경계를 먼저 검토한다. 현재 증거로 MAIL 예약이나 BRIDGE 업무 생산을 원인으로 지목하거나 유입 설정을 바꾸지 않는다.
4. 위 조정과 새 범위 승인이 있기 전 동일 서비스 중단을 반복하지 않는다. D6 추가 3서비스 각 1주기는 소진, gateway 정상/실패복구는 각각 0회다. 남은 gateway 한도는 추가 서비스 재중단 승인이 아니다.

## 실행·검증·보존

[저장 증거 감사](logs/task03d-6-r1/saved-evidence-audit.json)는 종료 0. 저장 airport/capture, review34 및 review33 근거 해시와 상대 시점을 기록했다. [감사 코드](logs/task03d-6-r1/audit.py)는 기존 산출물을 읽고 새 보고 자료만 쓴다. 원 identity/공식 spawn 대조 결과는 지정 worktree의 비추적 `.build/task03d-6-r1-local/identity-evidence.json`에 0600으로 보존했다.

[Git 확인](logs/task03d-6-r1/git-check.json): diff/status/rev-parse 모두 종료 0, diff/status 비어 있음, HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`.

제품·본체·자격·scope·기존 후보/archive 변경 없음. 전체 scan, 추가 현재 조회, 서비스 제어, readiness/apply/restore, sync, 커밋·푸시 없음. 설치 BASELINE은 review33의 저장 근거이며 이번 조사에서 새 운영 검사를 실행했다고 주장하지 않는다. 상위 DB 후보 적용·실제 연결/읽기·독립 사용자 환경·Git 반영은 여전히 미완료다.
