# HEJO-APPROVE-RESULT 작업

| TASK | 내용 | REQ/AC · 시험 | 선행 | worktree(로컬 경로는 `AGENTS.local.md`) | 상태 |
|---|---|---|---|---|---|
| TASK-01 | 원인 재현(실제 서버 Python·환경, 홈 해석만, 읽기 전용) → 후보: 하위 프로그램 실행 환경(또는 시설 해석) 고침, `watch.py` 자리 표시 차단·모든 갈래 결과 알림·`outcome_unknown`·`refuse_button` 결과 알림, 사전 처리기 부모 확인·stderr 로그, 초안·보내기 도구 수신자 검사(REQ-AR-05), 시험, `./airport-check`, 후보 패치·파일별 sha256 | REQ-AR-01~05 · AT-AR-01~18 | 독립 검토 통과 | 운영 저장소 HEAD(`836dc77`)에서 만든 새 worktree | 대기 |
| TASK-02 | 서버 적용: 사전 확인 → 롤백 연습 → 원본 보관 → 후보 교체 → `hermes-plugin-store --check` → 재시작 1회 → AT-AR-20 → 운영 저장소 main `./sync`·`./airport-check`·`git commit --only` | AC-01·12 · AT-AR-20 | TASK-01 판정 완료 | TASK-01 worktree + 서버 | 대기 |
| 사장 | 다음 실제 초안 승인 때 결과 알림 확인. 오늘 안 나간 초안 처리(아래) | AT-AR-21 | TASK-02 | — | 대기 |
| 계획 담당 | 판정 뒤 운영 저장소 `docs/흑우.md`(승인 결과 알림)·hejo 현재 명세 영향 없음 확인 | — | 판정 | — | 대기 |

병렬 갈래: 없음(갈래 3개 미만: TASK-01 후보를 TASK-02가 그대로 적용하는 선행 관계 하나).

사장 몫(코드 밖): 2026-11-28 12:12 이후 승인했는데 나가지 않은 초안이 서버에 그대로 남아 있다(대상은 운영 저장소 `ops-targets.md`). 이 작업은 소급해서 보내지 않는다. 고객에게 답이 필요하면 고친 뒤 그 스레드에서 새로 승인하거나 인스타그램 앱에서 직접 답한다.

순서 메모(2026-11-28, HEJO-BOOKING-UA): 같은 `__init__.py`의 예약 조회 고장(지워진 머리글 상수)을 고치는 [HEJO-BOOKING-UA](../HEJO-BOOKING-UA-20261128/tasks.md)가 먼저 서버에 들어갈 수 있다. 들어갔다면 TASK-02 사전 확인의 `__init__.py` "전" sha256은 그 작업이 남긴 값(운영 저장소 `docs/changes/HEJO-BOOKING-UA-20261128/ops-targets.md` 적용 결과)이다. 후보 `0e75b258`은 그 작업의 운영 저장소 main 커밋 위로 cherry-pick한 뒤 적용한다. 두 변경은 줄이 겹치지 않는다(500줄 근처 대 2700줄 이후).
