# TASK-03D-7 직접 실행 — 부분 완료

사용자의 직접 개발 지정과 추가3서비스 각1주기 승인을 받아 현재 대화에서 실행했다. 검증은 자체 점검이며 독립 검증으로 표시하지 않는다. 제품 후보/고정 실행기는 기존 수락본이다.

## 실행 결과

- archive validate 종료0, R6 고정 해시 일치. 별도 구현 대화 idle 확인.
- fresh capture 종료0. MAIL→BRIDGE→ADMIN stop 각각0, gateway 실행 상태의 airport 단계 종료0.
- gateway stop 종료0. apply-ready는 PROCESS_OBSERVATION_BLOCKED 종료1. readiness 생성0·apply0·restore0. 설치8파일은 BASELINE이다.
- gateway→ADMIN→BRIDGE→MAIL bootstrap 각각0. 최초 runtime starting 관측은 종료1, 후속 running·idle·9 connected 관측 종료0. 마지막 서비스 확인에서 복귀 PID가 238초 이상 유지됐다. 제품 업무 성공으로 확대하지 않는다.
- 복귀 후 원문 airport-check 및 공식 apps 각각 종료0. Git diff/status/head 각각0, 추적 변경 없음, HEAD39f954c1bd3a50fd27d4f11a3b03774d0e74aa41.

실제 코드 변경은 없으며 D6 실행 기록 스크립트3개와 runner의 기록 경로만 D7으로 분리했다. 운영 자격/scope·본체·sync·커밋·푸시는 변경하지 않았다. [실행/복귀 및 기준 확인](logs/task03d-7/final-check.json).

## 차단 원인 확인

최종 정지 단계에 기대 목록 밖 runtime1개가 새로 생겼다. 저장 PID/생성 시점과 launchd 원문3건을 결합해 60초 주기 FEED 작업임을 확인했다. 원문은 private0600이며 [공개 근거](logs/task03d-7/cause.json)에 해시만 둔다. 후속 제한 조회에서 종료됐지만 과거 차단을 통과로 바꾸지 않았다. D6의 Codex 계보와 다른 원인이며 D6/D4 정체로 소급하지 않는다.

feed_runner→watch helper→공유 라이브러리 및 Hermes child 실행 경로가 있어 무관 Python으로 제외할 근거가 없다. 실제 해당 순간에 Notion 코드를 import했다고 주장하지 않는다. launcher는 같은 설치 runtime으로 exec한다. 현재 유지보수 계획은 정적 서비스3개만 포함하고, 같은 runtime을 정기적으로 새로 실행하는 작업 생산자를 빠뜨렸다. **설계 오류: 유지보수 대상 산정 누락**으로 분류한다. 제품 Notion 후보 결함이라는 증거는 없다.

launchd metadata에서 60/120/300초 주기 작업6종을 추가 식별했다. [목록](logs/task03d-7/scheduled-source-summary.json). 기존6개를 중지하지 않았고 계정/업무 자료를 열지 않았다. 다음 조치는 [확장 유지보수안](maintenance-window.md)이며 새 중단 범위 승인 전 실행하지 않는다. 기존 정상 gateway1 및 추가3서비스각1은 이번에 사용했으며 복구용 미사용 주기를 새 정상 시도로 전용하지 않는다.

상위 DB 표시·실제 명시 선택/읽기·미래 하위 발견·독립 사용자 환경·Git 반영은 미완료다. 무변경 제품90/474 및 관측66시험은 반복하지 않았다.
