# HEJO-TELEGRAM-REMOVE 작업과 상태 — 3판

| 작업 | 연결 | 범위 | 선행 | 위험·증거 | 상태 |
|---|---|---|---|---|---|
| TASK-01 | REQ-HTR-01~05·08 / AT-HTR-01~08·20~22·30~32, HEJO-DISCORD 개정 | 공개판 제거: worktree `hejo-telegram-remove-public-20261125`(기준 `github/main` `c22e677`)에서 문·안내판·앱·시험·evidence·`gate/README.md`의 텔레그램 제거, 디스코드 시험 개정, 새 수락 시험 코드. 개발 main 작업 폴더의 커밋 안 된 텔레그램 댓글 코드 5개 경로 되돌리기(REQ-08) | 없음 | 일반 · 수준 1(빌드)·2(대역) | 검증 완료(verdict 2회, P `774c361`) |
| TASK-02 | REQ-HTR-06 (+ 01~05를 운영판에서) | 운영판 제거: worktree `hejo-telegram-remove-ops-20261125`(기준 `7617b0d`)에 TASK-01과 같은 제거 + 운영판 전용(`telegram_comments.py`·그 시험·`gate/README.md` 공용 댓글 절·`README.md` 설치 단계·`google_connection_fixture.py`) 제거. 임시 위치 릴리스 조립·Google 호환 검사. 운영 쓰기 없음 | TASK-01 커밋(같은 변경을 옮김) | 일반 · 수준 2, 조립 3 | 검증 완료(verdict 2회, Q `adf54d7`) |
| TASK-03 | REQ-HTR-07 / AT-HTR-40~44, M1 | 서버 적용(design 4절): 임시 홈 리허설(AT-HTR-43), 새 불변 릴리스, 내림, 자료 백업, Hermes 텔레그램 끄기, 설치 전환, 원본 삭제, 올림, 확인, M1. 백업은 남김 | TASK-01·02 검증 완료, 사장 허가 | 고위험 · 수준 3·4 | 완료(verdict 7회 + 사장 M1 통과 2026-11-26, 운영 = Q) |
| TASK-04 | REQ-HTR-07.AC-02·03(M2, AT-HTR-45), 현재 명세 반영 | 공개 푸시(사장 화면 승인), 공개판 `docs/ARCHITECTURE.md`(사장 금고·공용 창고 행, 60행 텔레그램 문단)·`docs/spec/current/hejo-discord.md` REQ-HD-08 갱신(계획 담당), 새 앱 배포(기존 배포 절차 확인 뒤), AT-HTR-02 제외 없이 재실행, M1·M2 통과 뒤 서버 백업 삭제 | TASK-01 검증 완료 | 일반 · 수준 1·4 | TASK-04a 인계([handoff-task04.md](handoff-task04.md): merge·문서·시험·푸시 후보), TASK-04b(앱 배포·M2·백업 삭제) 대기 |

병렬 갈래: 없음(갈래 3개 미만: 코드 갈래는 TASK-01 공개판·TASK-02 운영판 둘이고 TASK-02는 TASK-01 변경을 옮김. TASK-03·04는 앞 작업에 의존).

## 지적·결정 기록

- 2026-11-25 브레인스토밍 결정: [brainstorm.md](brainstorm.md).
- 계획 검증 1회차 BLOCKED(PR-01~06 모두 수용) → 2판, 2회차 BLOCKED(R2-01~03 모두 수용) → 3판, 3회차 APPROVED: [plan-review.md](plan-review.md).
