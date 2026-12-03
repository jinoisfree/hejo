# HEJO-STATE-RETRY 작업

| TASK | 내용 | REQ/AC | 시험 | 선행 | 상태 |
|---|---|---|---|---|---|
| TASK-01 | 공개 worktree에서 앱 시작 회원 연결 재시도(design 2절), 앱 시험 AT-SR-01~08 | REQ-SR-01 AC-01~07, NFR-SR-01 | `tests/acceptance/HEJO-STATE-RETRY.md` | 없음 | 검증 완료(verdict 2회), 현재 명세 반영, 공개 푸시 대기 |

- 사전 별도 검토: 사장이 계약7 계획 검증을 켬. 1회 BLOCKED(3건 모두 수용, [plan-review.md](plan-review.md)). 원래 판단(생략 가능) 이유 — 일반 위험, 바뀌는 곳이 앱 한 함수와 그 호출 3곳, 저장 형식·문·허브 변경 없음, 원인은 로그와 코드로 확인됨(spec 1절).
- 범위 밖으로 남긴 것: 앱 릴리스·설치(별도 릴리스 작업). 설치 때 확인 항목 — 서버 Mac 재시작 뒤 허브 로그에 `GET /v1/me`·`GET /v1/me/state`가 다시 나타나고, 방에 들어가면 안 읽음이 사라진다.
- 결정: D-01(spec 5절).
