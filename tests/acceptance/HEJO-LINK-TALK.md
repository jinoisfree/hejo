# HEJO-LINK-TALK 수락 시험 명세

명세: [spec.md](../../docs/changes/HEJO-LINK-TALK-20261129/spec.md). 구현 담당이 team-kit `tests/test_link_talk.py`(새)로 옮기며 기대값을 바꾸지 않는다. 모든 시험은 임시 `HERMES_HOME`, 임시 장부(sqlite), 가짜 `send`(받은 글을 목록에 모음)를 쓴다. 실제 장부·상태·기록장을 열지 않는다.

공통 준비: hejo 플랫폼 묶음 1개(numbered, certain 0), 항목 A(제목 "규동 점심 약속", calendar, 후보 0, waiting, `message_ts` 있음), 항목 B(제목 "마감테스트", 같은 조건). 장부에 A·B의 `common_work` 행, A는 `source_health` missing 2행·`common_work_events` 3행, B는 `source_health` ok 1행. 다른 업무 C 행 1개.

| 시험 | AC | 입력 | 기대값 |
|---|---|---|---|
| AT-LT-01 | AC-LT-01 | 사장 글 "규동 점심약속은 모든 기록을 삭제해라" | 보낸 글 2개(삭제 확인 질문 1 + 🟡 연결 결정 처리 답 1). 질문 글에 `업무 장부 기록 삭제 확인`, `[[버튼: 삭제 \| 취소]]`. 장부 행 수 전후 같음 |
| AT-LT-02 | AC-LT-02 | "마감테스트 연결하지 마" | B `declined`, A waiting, 장부 같음 |
| AT-LT-03 | AC-LT-03 | "규동 점심 약속이랑 마감테스트 다 지워", 이어서 "다 지워" | 둘 다 REQ-LT-03 안내, 상태·장부 쓰기 0 |
| AT-LT-04 | AC-LT-04 | 기존 link_decisions·button_policy·retract 시험 | 착수 커밋 기준 로그와 같은 결과 |
| AT-LT-05 | AC-LT-05 | AT-LT-01 뒤 질문 글의 `삭제` 버튼 | A의 `common_work`·`source_health`·`common_work_events` 0행, A `deleted`, `deleted_rows`에 지운 행 전부(행 수 일치), B·C 행 그대로, 🟢 답 1 |
| AT-LT-06 | AC-LT-06 | AT-LT-01 뒤 `취소` 버튼 | 장부 같음, A waiting, 원래 항목 질문(`원본 연결 확인`)이 다시 올라감 |
| AT-LT-07 | AC-LT-07 | "마감테스트 삭제" → `삭제` 버튼 | 지우지 않음, "원본이 연결돼 있어" 포함 답, 장부 같음 |
| AT-LT-08 | AC-LT-08 | AT-LT-01 뒤 장부 지우기 중 예외를 넣고 `삭제` | 장부 같음, A waiting, 🔴 답 1 |
| AT-LT-09 | AC-LT-09 | AT-LT-05 뒤 같은 `삭제` 버튼 다시 | "이미 지웠습니다", 장부 쓰기 0 |
| AT-LT-10 | AC-LT-10 | "너가검색해봐" | 안내 1개에 A·B의 항목 ID와 제목 모두, 상태·장부 쓰기 0 |
| AT-LT-11 | AC-LT-11 | 버튼 정책 판정 | `link_decisions`에서 `삭제 \| 취소` 허용, 다른 스크립트에서 기존 판정 |
| AT-LT-12 | NFR-LT-01 | AT-LT-01~10 실행 중 로그 | 제목·사장 글 본문 없음 |
| AT-LT-20 | 사장 관측 | 적용 뒤 실제 스레드에서 사장이 지시 → `삭제` | 그 업무만 장부에서 사라짐(ops-targets에 전후 행 수 기록) |
