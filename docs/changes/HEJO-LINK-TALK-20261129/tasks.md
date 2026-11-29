# HEJO-LINK-TALK 작업 (spec 4판)

| TASK | 내용 | REQ/AC | 시험 | 선행 | 상태 |
|---|---|---|---|---|---|
| TASK-00 | 계획 독립 검토(읽기만): spec 3판·수락 시험을 코드(team-kit, 공개 `github/main` 문·앱, 운영 문 줄 `392c23f`)와 대조. 빠진 저장소, 순서·실패·이어 하기, 원본 삭제의 승인 전달 인자, 체크 목록 답 문장(앱 `ThreadTools.answer`·team-kit `reply_buttons`)과 제출 이름 처리, 디스코드 Select로 제출 때 선택을 읽는 방법(discord.py 버전), 운영 정책 파일 엄격 모드 여부 → `plan-review.md` | 전체 | — | 없음 | 완료(`2014dd5`, verdict 1회차) |
| TASK-01 | team-kit 후보(운영 저장소 worktree): 저장소별 refs/remove/restore(M-1·M-2 포함), 장부 메서드, 조정자(순서 a→c→b→d→e), link_decisions 체크 목록 흐름, button_policy+reply_buttons 스크립트 소유 체크 목록, 원본 삭제(D4-4), 되살리기 명령, 시험 | REQ-LT-01~06, 2a절, NFR | AT-LT-01~19·13b~d | TASK-00 반영(spec 4판) | 완료(`0d4995ef`·`8e7a6593`, verdict 2회차) |
| TASK-02 | hejo 문 후보: 공개 `github/main`(`f85f205`) worktree에서 `gate/discord.py` 체크 목록 Select(방법 A)+`작성`·`건너뛰기` 구현·시험, 같은 변경을 운영 문 줄(`392c23f`) worktree에 이식·시험 | REQ-LT-07 | AT-LT-22~25(두 줄 각각) | TASK-00 반영 | 완료(공개 `40ca6cc`, 운영 줄 `73f31ef`, verdict 2회차) |
| TASK-03 | 서버 적용: 운영 문 줄 새 릴리스 + team-kit 실행 원본 교체, 재시작 1회, 읽기 전용 찾기 확인, `./sync`, 운영 저장소 main 커밋 | 전체 | AT-LT-04·25 재실행, AT-LT-21 | TASK-01·02 | 대기 |
| TASK-04 | 공개 `github/main` 반영(공개 worktree tip, 푸시 승인은 플러그인) | REQ-LT-07 | AT-LT-25 | TASK-02 | 대기 |
| 사장 관측 | 실제 스레드(앱 또는 디스코드)에서 지시·체크·`작성` | REQ-LT-02·03·07 | AT-LT-30 | TASK-03 | 대기 |

병렬 갈래: 없음(갈래 3개 미만: TASK-01(team-kit)과 TASK-02(hejo 문)는 파일이 겹치지 않아 동시에 할 수 있으나 2갈래뿐, TASK-03이 둘 다 선행으로 씀).
