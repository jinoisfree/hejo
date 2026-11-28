# HEJO-PROFILE-FIX 작업

| TASK | 내용 | REQ/AC · 시험 | 선행 | worktree(로컬 경로는 `AGENTS.local.md`) | 상태 |
|---|---|---|---|---|---|
| TASK-01 | 운영 문 줄: `a6266cd`의 `gate/`·`schemas/`·문 시험을 `d97e47d` 위에 옮김(텔레그램 제외) | REQ-PF-01 · AT-PF-01·02 | 없음 | 운영 `hejo-profile-fix-ops-20261128`(시작 `d97e47d`) | 대기 |
| TASK-02 | 서버 적용: 사전 확인 → 문 릴리스·설치 → 재시작 1회 → AT-PF-03·04 → 운영 저장소에 기록 커밋 | REQ-PF-02.AC-01·02 · AT-PF-03·04 | TASK-01 | 운영 worktree + 서버 | 대기 |
| TASK-03 | 공개 앱: 사진 자르기 창, `PictureCodec` 자르기 사각형, `changePicture` 파일 주소 경로 제거, 404·405 문구, 0.2.12/14, 시험·캡처 | REQ-PF-03·04·05 · AT-PF-10~19 | 없음 | 공개 `hejo-profile-fix-public-20261128`(시작 `github/main` `8d623e3`) | 대기 |
| 사장 | 0.2.11 앱으로 이름·사진 저장 확인(TASK-02 뒤), 0.2.12 게시·설치 뒤 자르기 확인 | AT-PF-05 | TASK-02, TASK-03 | — | 대기 |
| 계획 담당 | 판정 뒤 `docs/spec/current` 반영(사진 자르기, 운영 문 적용 사실), 0.2.12 릴리스 준비 | — | 판정 | — | 대기 |

병렬 갈래: 없음(갈래 3개 미만: 운영 TASK-01→02 직렬 한 갈래, 앱 TASK-03 한 갈래. 두 갈래는 파일이 겹치지 않아 순서 무관).
