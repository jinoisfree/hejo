# HEJO-DISCORD-SECTIONS 작업

요구·결정: [spec.md](spec.md). 설계: [design.md](design.md). 시험: [HEJO-DISCORD-SECTIONS.md](../../../tests/acceptance/HEJO-DISCORD-SECTIONS.md). 인계: [handoff.md](handoff.md).

| 작업 | 연결 | 범위 | 선행 | 위험·증거 | 상태 |
|---|---|---|---|---|---|
| TASK-01 문·규격(공개 줄) | REQ-DK-02~06·08, AT-DK-01~30 | `gate/discord.py`, `gate/server.py`(분배 한 줄), `schemas/hejo-wire-v1.json`(정의 추가), `tests/acceptance/test_discord_sections.py`(새), `tests/acceptance/test_slack_move_gate.py`(AT-SM-02 해시 한 줄), `docs/discord-setup.md`(분류 설명) | 없음 | 고위험 · 2 | 검증 완료(verdict 4차) |
| TASK-02 앱 배치 보고(공개 줄) | REQ-DK-01, AT-DK-50~54 | `app/Sources/SidebarLayout.swift`(계산 함수), `app/Sources/DiscordState.swift`(보내기·중복 억제·오류 처리), 연결 배선(`ConversationController.swift` 또는 `GateClient.swift`), `app/Tests/` | TASK-01(규격) | 고위험 · 2 | 검증 완료(verdict 4차) |
| TASK-03 운영판 이식·운영 적용 | REQ-DK-02~06, M1 | 운영판 worktree에 TASK-01의 문·규격·시험 파일을 같은 blob으로 적용, 릴리스·루트 설치 1회 | TASK-01 | 고위험 · 3(설치), M1 | 검증 완료 — 운영 7a5ef64 설치·M1 통과(verdict 4차) |
| TASK-04 앱 릴리스 준비 | REQ-DK-07 선행 | HEJO-RELEASE 방식의 버전 커밋·`install/hejo-ship prepare`. 게시는 사용자 | TASK-01·02 계획 담당 검증, 공개 푸시 | 일반 · 1 | 대기 |
| TASK-05 실물 확인 | REQ-DK-07, M2~M4 | 사장 휴대폰 확인, 구현 담당 로그 확인 | TASK-03·04, 사장 앱 갱신 | 일반 · 4 | 대기 |
| TASK-06 현재 명세 반영 | — | `docs/spec/current/hejo-discord.md`, ARCHITECTURE 공용 창고 행(`layout.json`) | 검증 완료 | 경미 | 대기(계획 담당) |

병렬 갈래: 없음(갈래 3개 미만: TASK-02·03이 TASK-01 규격·문 변경에 의존하고, 남은 갈래는 TASK-02·03 두 개뿐).

## 동시 작업 주의

- HEJO-AUTOLOAD(공개 앱 `ConversationModel.swift`·`ConversationView.swift`·`NativeThreadList.swift` 등)와 HEJO-WAIT-JITTER가 공개 줄 앱을 고친다. TASK-02는 그 파일들을 고치지 않는다. 시작 때 `github/main`이 기준(`c22e677`)에서 움직였으면 새 tip에서 시작하고 기준을 보고한다.
- 앱 버전 번호(TASK-04)는 그때의 `github/main` 다음 번호다. 다른 작업의 릴리스와 겹치면 멈추고 보고한다.
- HEJO-TELEGRAM-REMOVE TASK-03(2026-11-26 허가)이 운영 문을 운영판 Q `adf54d7`(7617b0d 위, 텔레그램 제거)로 바꾼다. 이 작업의 운영 릴리스 `438b711495ae-discord-sections`는 7617b0d 위라 텔레그램 코드를 다시 가져온다 → TASK-03을 다시 할 때는 운영판 변경을 Q(또는 그 뒤 운영 RELEASE) 위로 옮겨 새 릴리스를 만든다. 시작 때 운영 RELEASE를 확인한다.
