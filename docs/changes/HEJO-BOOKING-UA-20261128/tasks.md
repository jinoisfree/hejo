# HEJO-BOOKING-UA 작업

| TASK | 내용 | REQ/AC · 시험 | 선행 | worktree(로컬 경로는 `AGENTS.local.md`) | 상태 |
|---|---|---|---|---|---|
| TASK-01 | 후보: `__init__.py`에 `BOOKING_USER_AGENT` 상수 복원, 새 시험 `tests/test_booking_request.py`(AT-BA-01~03), 돌연변이 확인(AT-BA-03m), 기준·후보 시험 비교와 `./airport-check`(AT-BA-04), worktree 브랜치에 커밋, 후보 파일·sha256 | REQ-BA-01·02 · AT-BA-01~04 | 계획 승인 | 운영 저장소 HEAD(`bd34ee39`)에서 만든 새 worktree | 완료 |
| TASK-02 | 서버 적용: spec 5절 ①~⑦(사전 확인 → 보관 → 교체 → `hermes-plugin-store --check` → 재시작 1회 → AT-BA-05 → 운영 저장소 main `./sync`·`./airport-check`·`git commit --only`) | AC-05 · AT-BA-05 | TASK-01 자체 검증 통과 | TASK-01 worktree + 서버 | 완료 |
| 사장 | hejo에서 직원에게 예약 확인을 다시 시킴 | AC-06 · AT-BA-06 | TASK-02 | — | 대기 |
| 계획 담당 | 판정. 운영 저장소 `docs/흑우.md`에 남길 내용 없음 확인(동작 복원뿐). HEJO-APPROVE-RESULT tasks.md의 순서 메모 확인 | — | TASK-02 | — | 완료 |

병렬 갈래: 없음(TASK-01 → TASK-02 선행 하나).

TASK-01과 TASK-02는 같은 구현 담당이 이어서 한다. TASK-01을 끝내고 TASK-02로 넘어가기 전에 멈추지 않는다. 단, TASK-01 시험이 기준과 다르거나 사전 확인이 어긋나면 TASK-02를 하지 않고 `result`로 보고한다.

| TASK-03 | 보완(verdict 1회차 V-1, 사장 허가 2026-11-29): 서버 `<직원 홈>/plugins/instagram-dm/tests/test_booking_request.py`에 운영 저장소 main `43f0ee2a`의 같은 파일 복사(sha256 같음, 재시작 없음) → 운영 저장소 `./sync` → `git status`에 그 파일 변경 없음 확인 | REQ-BA-02 | verdict 1회차 | 서버 + 운영 저장소 main | 할 일 없음(서버 tests에 이미 같은 파일, verdict 2회차) |
