# HEJO 회원 상태 연결의 현재 계약

근간은 [ARCHITECTURE](../ARCHITECTURE.md)의 관제 화면·허브(회원 상태) 행이다. 적용 제품 커밋은 공개 이력 `8c0cbe6c93290e1e84a5071bf88318a3a9e69caf`이다(구현 `7ee6521`에 원격 `72ad59c`를 병합)(대역 허브·주입 시계 앱 시험으로 검증한 소스 기준이며, 앱 설치·원격 반영을 뜻하지 않는다). 근거는 [HEJO-STATE-RETRY 판정서](../../changes/HEJO-STATE-RETRY-20261203/verdict.md) 2회다.

## 시작 때 연결 (HEJO-STATE-RETRY)

- **REQ-SR-01:** 자동 로그인으로 시작하면 앱(`AppDelegate.syncMemberSettings`)이 회원 연결(출입증 준비 → 허브 `me` → `memberState.join`·`configure`)을 성공할 때까지 이어 간다.
  - 출입증이 아직 없으면 준비를 기다리는 것이지 실패가 아니다. 0.5초마다 다시 확인하며 실패 표시를 하지 않는다.
  - 허브가 `unreachable`이면 1, 2, 4, 8, 16, 30, 30…초 간격으로 다시 시도한다. 상한은 `MemberState.interval`이다. 첫 실패 때 섬에 `화면 상태를 맞추지 못했어요`를 띄운다.
  - 허브가 `rejected`이면 실패 표시만 하고 멈춘다.
  - 로그아웃·수동 로그인·앱 종료는 시작 재시도를 취소한다. 취소 뒤 늦게 도착한 `me` 성공은 계정·설정·회원 상태에 쓰지 않는다.
  - 연결 뒤 실패 표시는 첫 회원 상태 전체 조회를 받아들인 직후 지워진다.
- 연결 전에는 읽음 요청을 만들지 않는다(`HistoryCoordinator.read`의 회원 상태 확인 유지). 연결되면 방 들어가기 읽음(`enter`)이 기존 문 `read_plan` 규칙대로 나간다. 알림·질문 스레드는 [스레드 상태 명세](hejo-thread-status.md) REQ-AS-01대로 남는다.
- 새 저장 키·문 HTTP 필드·허브 엔드포인트는 없다.
