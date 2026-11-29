# HEJO-SHELF-VIEW 작업

| TASK | 내용 | REQ/AC · 시험 | 선행 | worktree(로컬 경로는 `AGENTS.local.md`) | 위험·증거 | 상태 |
|---|---|---|---|---|---|---|
| TASK-01 | team-kit: 쉬운 설명 자리·형식 검사 함수(`airport-check` 연결), `guide.yaml` `easy` 허용, Hermes 기본 쪽지 자리, `hermes-shelf` 명령과 모듈, 시험 | SV-01·02 · AT-SV-02~04, 07~09 | 없음 | 운영 저장소 `hermes-hejo-jino-shelf-20261128`(시작 운영 HEAD `bd34ee39`) | 일반·3 | 대기 |
| TASK-02 | team-kit 내용: 모든 항목 AI 초안 쉬운 설명, `catalog.json` 다시 생성, 사장 훑어보기 표 `easy-review.md`(운영 저장소, 비공개) | SV-01.AC-04, SV-03 · AT-SV-01·05·06 | TASK-01 | 같은 운영 worktree | 일반·3 | 대기 |
| TASK-03 | 공개 문: `shelf` 프레임·명령 실행·검사·투영, 안내판, 문 README, 시험 | SV-04 · AT-SV-10~16 | 없음 | 공개 `hejo-shelf-public-20261128` | 일반·3 | 대기 |
| TASK-04 | 공개 앱: `ShelfModel`·가이드북·도구 창·직원 카드·메뉴 두 곳·상태 문구·판 번호, 시험·캡처 | SV-05~07 · AT-SV-20~28 | TASK-03, HEJO-PROFILE-FIX TASK-03(앱 파일 겹침) | 같은 공개 worktree | 일반·3 | 대기 |
| TASK-05 | 운영 문 줄: TASK-03의 `gate/`·`schemas/`·문 시험을 `3fa3461` 위에 옮김 | SV-04 · AT-SV-10~16(이식) | TASK-03 | 운영 문 줄 `hejo-shelf-ops-20261128`(시작 `3fa3461`) | 일반·3 | 대기 |
| 사장 | `easy-review.md` 훑어보기·고칠 것 지시 | AT-SV-50 | TASK-02 | — | 4 | 통과(2026-11-29 "지금좋고 적용") |
| TASK-06 | 서버 적용(spec 4.6): team-kit 반영·조립 다시 쓰기·문 릴리스·재시작 1회·확인·`./sync` 커밋 | SV-08.AC-01~03 · AT-SV-40~43 | TASK-02·05 판정, 사장 AT-SV-50 승인, **계획 담당의 별도 지시** | 운영 worktree + 서버 | 고위험·4 | 지시(2026-11-29 사장 승인, handoff 끝 TASK-06 절) |
| 사장 | 새 앱 설치 뒤 창·카드 확인 | AT-SV-51 | TASK-04·06, 앱 릴리스 | — | 4 | 대기 |
| 계획 담당 | 판정 뒤 `docs/spec/current/staff-access.md` 갱신("hejo는 읽지 않는다" → 읽기 전용 목록 표시) + 새 현재 명세(가이드북·도구 창, 직원 카드), 앱 릴리스 준비, GAP-SV-01 사장 결정 요청 | — | 판정 | — | — | 대기 |

병렬 갈래: 없음(갈래 3개 미만: 서로 독립인 갈래는 운영 team-kit(TASK-01→02)과 공개(TASK-03→04) 두 개뿐이고, 운영 문 줄 TASK-05는 TASK-03 결과를 옮기므로 선행 관계).
