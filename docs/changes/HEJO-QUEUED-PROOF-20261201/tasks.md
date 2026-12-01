# HEJO-QUEUED-PROOF 작업

| TASK | 내용 | REQ/AC · 시험 | 선행 | worktree(로컬 경로는 `AGENTS.local.md`) | 상태 |
|---|---|---|---|---|---|
| TASK-01 | 기준 커밋에서 두 실패 모양 재현(spec 3.4) → 후보: `hermes_reply/plugin.py` 글 id 등록부·`current_hejo_turn` 찾기 교체·인스턴스 훅 감싸개 제거, `hermes_owner_chat.py` 확인 함수가 묶음을 돌려줌(소비처 세 곳 재조회 제거, AC-07)·실패 진단 줄, 학습 검토 사장 판정 함수 하나로 통합(`learning.py`, 호출처 `learning_review.py`·`learning_report.py`·`report_review.py`), 시험(새 파일 + 기존 고정값 교체), `./airport-check`, 후보 패치·파일별 sha256 | REQ-QP-01~03·05 · AT-QP-00~12 | 계획 검증 통과·사장 승인 | 운영 저장소 HEAD(`666c1c62`)에서 만든 새 worktree | 대기 |
| TASK-02 | 서버 적용: spec 4절 ①~⑧(사전 확인 → 롤백 연습 → 보관 → 교체 → `hermes-plugin-store --check` → 재시작 1회 → AT-QP-20 → 운영 저장소 main `./sync`·`./airport-check`·`git commit --only`) | REQ-QP-04 · AT-QP-20 | TASK-01 판정 완료 | TASK-01 worktree + 서버 | 대기 |
| 사장 | 다음 학습 보고에서 버튼 두 개 연달아 누르기, 다른 직원 학습 보고에서 "학습 N번 승인" 글 | AC-10·11 · AT-QP-21·21b | TASK-02 | — | 대기 |
| 계획 담당 | 판정 뒤 hejo 현재 명세 영향 확인(문 계약 변경 없음), 운영 저장소 `docs/학습과-알림.md`의 버튼 승인 설명 영향 확인 | — | 판정 | — | 대기 |

병렬 갈래: 없음(갈래 3개 미만: TASK-01 후보를 TASK-02가 그대로 적용하는 선행 관계 하나).
