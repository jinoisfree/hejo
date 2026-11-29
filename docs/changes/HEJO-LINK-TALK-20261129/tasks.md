# HEJO-LINK-TALK 작업

| TASK | 내용 | REQ/AC | 시험 | 선행 | 상태 |
|---|---|---|---|---|---|
| TASK-01 | 운영 저장소 worktree에서 후보 구현: (1) 장부 밖 `common_id` 소비자 조사 (2) `link_decisions.py`·`common_work_links.py`·`button_policy.py` 변경 (3) 시험 `tests/test_link_talk.py` | REQ-LT-01~04, NFR-LT-01 | AT-LT-01~12 | 없음 | 대기 |
| TASK-02 | 서버 실행 원본 교체·재시작 1회·`./sync`·운영 저장소 main 커밋 | 같음 | AT-LT-04 재실행, 적용 확인 | TASK-01 | 대기 |
| 사장 관측 | 실제 스레드에서 지시·`삭제` | REQ-LT-02 | AT-LT-20 | TASK-02 | 대기 |

병렬 갈래: 없음(갈래 3개 미만, TASK-01 → TASK-02 선행).
