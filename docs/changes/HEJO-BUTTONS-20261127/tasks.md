# HEJO-BUTTONS 작업

착수 조건: **HEJO-DISCORD-FOLLOW가 판정 완료(공개 결과가 `github/main`에 반영되고 운영 문에 설치됨)된 뒤** 시작한다. 두 작업이 `gate/discord.py`·`gate/adapter.py`를 함께 고치고, 이 작업의 디스코드 결과 고침(AC-31)은 그 작업의 고침 경로를 쓴다. 그 전에는 TASK-04(완료)와 TASK-07(직원 쪽 공통 검사, 계획 재검증 뒤)만 할 수 있다.

| TASK | 내용 | REQ/AC · 시험 | 선행 | worktree(로컬 경로는 `AGENTS.local.md`) | 상태 |
|---|---|---|---|---|---|
| TASK-01 | 공개 문: `gate/reply_rules.py`(새), 기본 4개·모양 값, `click` 의견·`retract`·취소 알림, 갈래·`asks` 계산, 안내판 두 개, 문 시험 | REQ-HB-01~03 문 부분, 04·05 계산 · AT-HB-01~16 | DISCORD-FOLLOW 판정 완료 | 공개 `hejo-buttons-public-20261127` (시작 그때의 `github/main`) | 완료(1ecbc94, verdict 9회차) |
| TASK-02 | 공개 디스코드 문: 버튼 줄, `on_interaction`, 사장 확인, 모달, 결과 고침, 시험 | REQ-HB-08 · AT-HB-20~27 | TASK-01 | 같은 공개 worktree | 완료(c39ebb5, verdict 12회차) |
| TASK-03 | 공개 앱: `HejoButton`, 대화창 갈래·버튼·입력창 갈래, 가운데 창 질문 줄·파이·모아 보내기, 다른 자리 교체, `ReplyButtonPolicy` 출시 경로 삭제, 0.2.11/빌드 13, 스냅숏 | REQ-HB-01 AC-04·05, 02~07 앱 부분 · AT-HB-30~39 | TASK-01 | 같은 공개 worktree | 완료(6b03e8d, verdict 14회차) |
| TASK-04 | team-kit 호환 확인(코드 변경 없음): 기본 버튼 누름·의견(`comment:true`)을 받는 처리기들이 지금과 같은 결과를 내는지, 취소 알림(`_hermes_retract`, `[답 취소]` 글)이 처리기에서 해 없이 직원에게 일반 글로 가는지, Hermes 본체의 "작업 중 새 글" 기본 동작(읽기만)을 가짜 이벤트·코드 읽기로 확인 | spec 1절 [가정] · 보고서 | 없음 | 운영 저장소 읽기 + 그 worktree `.build/buttons/`(운영 저장소 HEAD에서 만든 확인용 worktree, 경로는 `AGENTS.local.md`) | 완료(조사, [verdict.md](verdict.md) 2회차) |
| TASK-07 | 직원 쪽 후보(운영 저장소 확인용 worktree): `_hermes_retract` 공통 검사 + 운영 저장소 `hermes/` 전체의 모든 `pre_gateway_dispatch` 처리 함수(spec 4.9 목록, instagram-dm 포함) 맨 앞 통과, 시험, `./airport-check`, 후보 패치·파일별 sha256 산출(실행 원본 교체·`./sync`·운영 저장소 main 커밋은 TASK-06) | spec 4.4 3·4.9 · AT-HB-42 | 계획 재검증 통과(FOLLOW와 무관, 바로 가능) | 운영 저장소 HEAD에서 만든 새 worktree(경로 `AGENTS.local.md`) | 완료(후보 커밋 b2ebd21, 실행 원본 반영은 TASK-06) |
| TASK-05 | 운영 문 줄: TASK-01·02의 `gate/`·`schemas/` 변경과 문·디스코드 시험을 옮김(앱 제외, 사장 이름표 한 줄 유지) | REQ-HB-09 AC-36 · AT-HB-40(앞부분) | TASK-01·02, TASK-04 완료, TASK-07, DISCORD-FOLLOW 운영 설치 | 운영 `hejo-buttons-ops-20261127` (시작 = 서버에 설치된 DISCORD-FOLLOW 운영 커밋) | 완료(d97e47d, verdict 16회차) |
| TASK-06 | 서버 적용: 사전 확인 → 롤백 연습(임시 사본) → 문 릴리스·설치 + 실행 원본 직원 쪽 파일 교체(TASK-07 후보) → 재시작 1회(함께) → AT-HB-40 → 운영 저장소 main `./sync`·`./airport-check`·`git commit --only` | AC-37 · AT-HB-40·42 | TASK-05, TASK-07 | 운영 worktree + 서버 | 완료(운영 문 d97e47d 설치·직원 c202d54·운영 커밋 836dc77, verdict 18회차) |
| 사장 | 앱 0.2.11 게시·설치, 실물 관측 | AC-38 · AT-HB-41 | TASK-03·06 | — | 대기 |
| 계획 담당 | 판정 뒤 현재 명세 반영: ARCHITECTURE(버튼 규칙 원본 = 문), `docs/spec/current` 버튼·갈래·디스코드 누름 | — | 판정 | — | 대기 |

병렬 갈래: 없음(갈래 3개 미만: TASK-02·03은 같은 공개 worktree에서 TASK-01 뒤 차례로, TASK-04(완료)·TASK-07은 운영 저장소의 독립 갈래 하나, TASK-05·06은 그 뒤 차례로).
