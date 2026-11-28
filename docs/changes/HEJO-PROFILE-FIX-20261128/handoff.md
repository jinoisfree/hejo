[설계 인계: HEJO-PROFILE-FIX TASK-01~03 / 사장 이름·사진 저장 서버 적용 + 사진 자르기 창]

0. 기준: spec 1판(2026-11-28, 승인). 공개 `github/main` `8d623e3`, 운영 문 줄 `d97e47dc37b59cef43f0fd475e829b5a03b9d19e`(서버 설치본). 운영 모드 교차 모델 연합개발, 계획 검증 끔.
1. 공식 문서: [spec.md](spec.md)(0절 칸, 1절 원인, 3절 AC, 4절 설계·롤백), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-PROFILE-FIX.md](../../../tests/acceptance/HEJO-PROFILE-FIX.md), 옮길 원본 HEJO-OWNER-PROFILE [spec](../HEJO-OWNER-PROFILE-20261125/spec.md)·[수락 시험](../../../tests/acceptance/HEJO-OWNER-PROFILE.md)·커밋 `a6266cd`, 서버 적용 선례 [HEJO-BUTTONS handoff](../HEJO-BUTTONS-20261127/handoff.md) 9절 TASK-06과 [FOLLOW handoff](../HEJO-DISCORD-FOLLOW-20261127/handoff.md) TASK-03, [ARCHITECTURE](../../ARCHITECTURE.md), 로컬 경로 `AGENTS.local.md`.
2. 요구: REQ-PF-01~05. 핵심: 서버 문이 `/v1/owner`·사장 사진을 몰라 저장 실패(원인 [확인]). 운영 줄로 옮겨 설치하면 지금 앱(0.2.11)으로 바로 고쳐진다. 앱은 사진을 고르면 정사각형 자르기 창(끌기·1~4배)을 거쳐 256×256 PNG를 올리고, 바로 "넣기"면 지금과 같은 결과. 문이 모르면(404·405) 갱신 안내.
3. 유지할 계약: HEJO-OWNER-PROFILE의 HTTP·wire·파일 위치·권한(공개판과 같게), 운영 줄의 BUTTONS·FOLLOW·디스코드 동작, 사진 PNG 규칙(256×256, ≤512 KiB, `valid_png`), 직원·방 사진 실패 문구, `LetterPictureDialog`.
4. 흐름: 사장 → 앱 → 문 `PUT /v1/owner`·`/v1/pictures/owner/owner` → 공용 창고 → welcome/roster `owner`. 자르기는 앱 메모리 안에서만, 문에는 결과 PNG만.
5. 기존 경로 판정: spec 4.4(가운데 자동 자르기 교체, `changePicture` 파일 주소 경로 제거).
6. 위험도: 고위험(운영 서버 문 교체·재시작). 증거 수준: TASK-01 3, TASK-02 4, TASK-03 3. 롤백: spec 4.2.
7. 변경 성격: 운영 줄은 공개판 기능 이식(의미 변경), 앱은 의미 변경(자르기 창). 비교: AT-PF-02(기준·후보 실패 목록), AT-PF-10(기본값 픽셀 동일).
8. 수락 시험: AT-PF-01~19, 명세 확정·코드 미작성·미실행. 구현 담당이 문 시험은 운영 worktree `gate/tests/`, 앱 시험은 `app/Tests/PictureCropTests.swift`(새)로 옮기며 기대값을 바꾸지 않는다. 각 worktree 착수 커밋에서 기존 전체 시험을 먼저 돌려 `.build/profile-fix/baseline-*.log`에 남긴다.
9. 작업 범위·금지·선행
   - TASK-01(운영 worktree, `d97e47d`에서 새 브랜치 `hejo-profile-fix-ops-20261128`): spec 4.1. `git format-patch -1 a6266cd -- gate schemas tests` 기준으로 옮기고 충돌(`adapter.py`·`discord.py`)은 같은 뜻으로 맞춤, `telegram.py` 부분 제외. 시험: 문 pytest 전체·수락 pytest 전체·`scripts/scan_private.py`(Hermes venv, 메모 `hejo-checks-need-hermes-venv`). `git commit --only`.
   - TASK-02(서버, TASK-01 판정 없이 바로 이어서 가능): ① 사전 확인 — 게이트웨이 유휴(진행 중 턴·작업 0), 직전 시작 뒤 300초 초과, `<HOME>/plugins/hejo` → `d97e47dc37b5-buttons`, 설정 보류 변경 0 → ② `install/hejo-release <공용 릴리스 폴더>/<후보 앞 12자>-owner/hejo` + `hejo-install --home <루트 홈>` 1회 → ③ 게이트웨이 재시작 **1회** → ④ AT-PF-03 → ⑤ AT-PF-04(임시 홈, BUTTONS AT-HB-40 임시 문 방식) → ⑥ 운영 저장소 main에 `docs/changes/HEJO-PROFILE-FIX-20261128/ops-targets.md`만 `git commit --only`. 실패하면 spec 4.2 롤백(이전 릴리스 재연결 + 재시작 1회 추가 허가) 뒤 멈추고 보고. 실제 경로·PID·커밋 값은 그 ops-targets.md에만 쓴다.
   - TASK-03(공개 worktree, `github/main` `8d623e3`에서 새 브랜치 `hejo-profile-fix-public-20261128`): spec 4.3. 세 입구 공통 창, `PictureCodec` 자르기 사각형·경계 맞춤, `changePicture` 파일 주소 인자 제거와 호출부·기존 시험 이관(`HomeRoomTests`·`PicturesSidebarTests` 등, 기대값 그대로), 404·405 문구, 0.2.12/14, 앱 시험 등록, 캡처 `.build/profile-fix/crop-light.png`·`crop-dark.png`. 전체 `bash scripts/test.sh`. AppKit만(SwiftUI 없음).
   - 금지: Hermes 본체, ddots, team-kit·직원 쪽 파일, 금고·`.env`·`auth.json`·`config.yaml`·`discord.json` 열기, 실서버 기록장·`sent.jsonl`·`owner.json` 쓰기(임시 홈 제외), 실제 Slack·hejo·디스코드·고객 메시지 보내기, 허브 변경, 앱 설치·릴리스 게시, 개발 `main`·planner checkout 제품 코드 수정, 공개판 `gate/` 변경, git push, rebase·force, 허가 밖 재시작.
   - 병렬 갈래: 없음(갈래 3개 미만: TASK-01→02 직렬 한 갈래 + TASK-03 한 갈래, 파일 겹침 없음).
10. 가정·미확정: [가정] 운영 줄 충돌 두 파일은 표시 이름 자리만 다르다 — 다르면(운영 줄에만 있는 사장 표기 경로가 더 있으면) 같은 `owner_label`로 맞추고 impl-report에 목록을 남긴다. 착수 차단 없음.
11. 사용자 확인: 2026-11-28 사장 결정 — 서버 설치 포함(재시작 1회), 자르기 창은 사장·직원·방 사진 고르기 모두. 이 계획 승인으로 허가되는 운영 작업은 문 릴리스 설치·재시작 1회(+롤백 1회)와 운영 저장소 문서 커밋이다.

[인계 전 점검]
- `github/main` = `8d623e3`, 서버 설치본 RELEASE = `d97e47dc…` [확인 2026-11-28].
- G1 spec 3절·사장 결정, G2 spec 0·1·4절, G3 수락 시험 명세(독립 검토 없음 — 고위험이므로 최종 판정 때 교차 모델 검증), G4 위험·롤백·REQ→AC→시험→TASK(tasks.md).
