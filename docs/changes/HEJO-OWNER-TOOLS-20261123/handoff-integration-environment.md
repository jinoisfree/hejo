# 통합 검증 실행 조건 보완

기준: 통합 HEAD 7359e3bbb3476434c871cdf216d084ffbe36e415. 이전 인계의 운영 무변경·가짜 HERMES_HOME·가짜 명부·외부 네트워크 금지·비밀 파일 금지·제품/시험 원문 보존을 유지한다. 이전 보고와 로그는 보존하고 새 logs/integration-environment/를 쓴다.

1. 실행기만 보완한다. 이번 실패는 자체 작성한 sandbox 정책의 Unix 소켓 및 시험용 임시 경로 누락이다. 제품에서 사용하는 정확한 socket/임시 경로를 읽어 fixture 내부 Unix bind/listen/connect와 해당 시험 전용 /tmp 경로만 허용한다. 광범위한 운영 홈 쓰기·외부 네트워크 허용으로 해결하지 않는다. 허용 fixture와 거부 대상(운영 홈 쓰기·외부 연결) probe를 모두 확인한 뒤 gate를 실행한다.
2. 서명은 기존 identity와 진짜 security/codesign만 쓴다. 먼저 읽기 전용 문맥 probe로 기존 서명 사용자 문맥과 가짜 업무 홈을 분리할 수 있는지 확인한다. 필요하면 시험 실행기에서 서명 도구의 사용자 문맥만 한정해 전달하되 실제 도구·인자·결과를 보존한다. 서명 우회·새 인증서/키체인 변경·가짜 성공·제품 스크립트 수정은 금지한다. 앱/fixture의 HERMES_HOME·설정·Downloads 격리와 보존 guard가 유지되는 근거를 먼저 남긴다. 안전한 문맥 분리가 안 되면 앱 실행을 중단하고 필요한 사용자 세션 조건만 보고한다.
3. 사전 probe 성공한 단계만 한 번 실행한다: 원문 gate/acceptance 및 gateway_delivery, 준비된 경우 원문 app/scripts/test.sh. GUI 비활성 실패를 skip으로 바꾸지 않는다. 같은 조건 실패를 반복하지 않는다. gate가 통과해도 앱 미도달이면 부분 완료로 구분한다. 과거 후보 집중 suite는 반복하지 않는다.
4. 외부 실행기와 하위 프로세스의 종료를 각각 회수해 로그로 남긴다. timeout/출력 유실은 별도 분류한다. 임시 환경만 정리하고 원본/패치/기존 준비물 보존 해시를 확인한다.
5. impl-report-integration-environment.md에 실제 결과와 남은 최소 조건을 보고한다. 제품 결함이면 수정하지 말고 근거를 보고한다. merge·새 제품 커밋·버전/public 생성·운영 적용·재시작·sync·publish·push는 이번 범위가 아니다.
