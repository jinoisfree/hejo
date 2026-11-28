[설계 인계: HEJO-SHELF-VIEW TASK-01~05 / 앱에서 가이드북·도구를 5세 말로 보기 + 직원 카드]

0. 기준: spec 1판(2026-11-28, 사장 계획 승인 대기 — 이 계획이 전달되면 승인된 것으로 본다). 공개 `github/main` `8d623e3326484401921d31bd94a44623fd3066e3`, 운영 문 줄(서버 설치본) `3fa3461fe95f0039428310f85aa206da885fd024`, 운영 저장소 HEAD `bd34ee390b95ca7f7704f837b5b04d24d55e16ba`. 운영 모드 교차 모델 연합개발, 계획 검증 끔.
1. 공식 문서: [brainstorm.md](brainstorm.md), [spec.md](spec.md)(0절 칸, 1절 현황, 3절 AC, 4절 설계·롤백, 5절 위험), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-SHELF-VIEW.md](../../../tests/acceptance/HEJO-SHELF-VIEW.md), [ARCHITECTURE](../../ARCHITECTURE.md), 운영 근간 `<운영 저장소>/docs/ARCHITECTURE.md` 2절, 현재 명세 [staff-access.md](../../spec/current/staff-access.md), [ADR-0001](../../decisions/ADR-0001-staff-access-pass.md), 선례 `gate/deadlines.py`·`bin/hermes-deadlines`·`hermes_facility/connection_guides.py`, 운영 저장소 규칙 `<운영 저장소>/AGENTS.md`, 로컬 경로 `AGENTS.local.md`.
2. 요구: REQ-SV-01~07(이번 인계), REQ-SV-08은 TASK-06(차단). 쉬운 설명은 원본 옆 `{title, what, when}` 세 글이다. 빠지면 검사가 실패한다. team-kit 명령이 직원별 출입증 칸·가이드북·도구·기본 도구를 문서 v1로 내고, 문은 엄격히 검사해 `shelf_status`로 보내고, 앱은 창과 직원 카드로 그린다. 쉬운 설명이 없으면 원래 설명을 보여 준다. 실패는 이유 코드와 정해진 문구로 처리한다.
3. 유지할 계약: `pack.yaml` `tools`는 이름 목록 그대로(`PackContext`·`selected()`). `catalog.json` = `generate_catalog()` 출력. `hermes-config-assemble` 결과 불변. Hermes 스킬 앞머리의 `name`·`description` 불변. 문의 기존 프레임·HTTP·마감 동작. 앱의 기존 메뉴 항목과 순서(추가만 함). 운영 문 줄의 BUTTONS·FOLLOW·PROFILE-FIX 동작.
4. 흐름: 원본(서가·창고·명세서·시설 쪽지) → `hermes-shelf --json`(읽기만) → 문 `shelf` 프레임(검사·투영, 담아 두지 않음) → 앱 `ShelfModel` → 창·카드(메모리만).
5. 기존 경로 판정: spec 4.7(`guide.yaml` 키 검사 교체, `deadlines.py` 하위 프로세스 실행은 겹치면 통합, 나머지 유지).
6. 위험도: 이번 인계 TASK-01~05는 일반이고, 전체 작업은 TASK-06 때문에 고위험이다. 증거 수준은 spec 5절. 롤백은 TASK-06 spec 4.6에 있다. 이번 인계에서 서버에 쓰는 작업은 없다.
7. 변경 성격: 의미 변경(새 기능). team-kit 쪽은 동작 보존 비교를 한다: AT-SV-03·04·05·06(easy 유무에 따른 결과 동일).
8. 수락 시험: AT-SV-01~28 명세 확정·코드 미작성·미실행. 구현 담당이 team-kit 시험은 운영 worktree `plugin-store/team-kit/tests/`로, 문 시험은 공개 worktree `tests/acceptance/`(또는 `gate/tests/`)로, 앱 시험은 `app/Tests/`로 옮긴다. 기대값은 바꾸지 않는다. 각 worktree 착수 커밋에서 기존 전체 시험을 먼저 돌려 `.build/shelf/baseline-*.log`에 남긴다. 문·개인값 검사는 Hermes venv가 필요하다(`HEJO_PYTHON`·`PYTHONPATH`, 메모 `hejo-checks-need-hermes-venv`).
9. 작업 범위·금지·선행
   - **TASK-01**(운영 저장소 worktree, `bd34ee39`에서 새 브랜치 `hermes-hejo-jino-shelf-20261128`): spec 4.1·4.3.
     - 형식 검사 함수는 한 곳에 두고 `airport-check` 항목으로 연결한다.
     - `core_toolsets.declarations`의 키 검사를 바꾼다.
     - 쪽지 자리(빈 틀)를 만든다.
     - `bin/hermes-shelf`와 `hermes_facility` 새 모듈을 만든다.
     - 시험은 AT-SV-02~04·07~09다. `./airport-check`도 돌린다. 기준선 올리기(`--rebaseline`)는 금지다.
   - **TASK-02**(같은 worktree, TASK-01 뒤): spec REQ-SV-03.
     - 우리 가이드북·팩 칸·도구·직책 칸·참조된 기본 도구 묶음·Hermes 기본 가이드북 전부에 AI 초안을 쓴다. 기준은 AC-02(5세 말, "~해요", 개인값 없음)다.
     - `catalog.json`을 다시 만든다.
     - `<운영 저장소>/docs/changes/HEJO-SHELF-VIEW-20261128/easy-review.md` 표를 만든다. 이 파일은 worktree 브랜치에 커밋한다.
     - AT-SV-01·05·06을 돌린다. AT-SV-05는 운영 홈에서 읽기 전용 `--check`만 실행하며 `--write`는 금지다.
     - 운영 홈에서 `hermes-shelf --json`을 읽기 전용으로 실행한다. 이때 worktree 코드를 `HERMES_HOME`=운영 홈으로 돌리고, 출력은 `.build/shelf/live-shelf.json`(추적 안 함)에 둔다. `easy:false` 개수를 보고한다.
   - **TASK-03**(공개 worktree 새 브랜치 `hejo-shelf-public-20261128`): spec 4.4.
     - 시작점은 `github/main` tip이다. HEJO-PROFILE-FIX TASK-03이 아직 `github/main`에 없으면 그 공개 브랜치의 검증된 tip에서 시작하고 impl-report에 적는다.
     - AT-SV-10~16을 돌린다.
   - **TASK-04**(같은 공개 worktree, TASK-03 뒤): spec 4.5, AppKit만.
     - 메뉴 두 곳, 창, 카드, 상태 문구, 판 번호를 만든다.
     - AT-SV-20~28을 돌리고 캡처를 남긴다.
     - HEJO-PROFILE-FIX의 앱 변경이 시작점에 없으면 멈추고 보고한다. 겹치는 `ConversationView.swift`·`Info.plist`를 추측으로 합치지 않는다.
   - **TASK-05**(운영 문 줄 새 브랜치 `hejo-shelf-ops-20261128`, `3fa3461`에서): TASK-03 커밋의 `gate/`·`schemas/`·문 시험을 옮긴다. 충돌은 같은 뜻으로 맞추고 운영 줄에만 있는 동작은 유지한다. AT-SV-10~16(이식)과 기준 대비 새 실패 0을 확인한다.
   - **TASK-06은 이번 인계 범위가 아니다.** 사장의 `easy-review.md` 승인(AT-SV-50)과 계획 담당의 별도 지시가 있어야 시작한다.
   - **금지**:
     - 대상: Hermes 본체, ddots.
     - 읽기: 운영 홈의 금고·`.env`·`auth.json`·토큰 파일 열기.
     - 운영 홈 쓰기: `~/.hermes` 아래 어떤 파일 쓰기(team-kit·서가·조립 결과·설정 포함). `hermes-skill-assemble --write`, `hermes-config-assemble` 쓰기, 문 릴리스·설치, 게이트웨이 재시작, `./sync`.
     - 보내기: 실제 Slack·hejo·디스코드·고객 메시지.
     - 그 밖: 허브 변경, 앱 설치·릴리스 게시, planner checkout과 개발 `main`의 제품 코드 수정, git push·rebase·force.
     - 커밋할 때는 `git commit --only <정확한 파일들>`.
   - **병렬 갈래**: 없음(갈래 3개 미만: 독립 갈래는 운영 team-kit TASK-01→02와 공개 TASK-03→04 둘이고, TASK-05는 TASK-03을 선행으로 씀).
10. 가정·미확정:
    - [가정] Hermes 앞머리 해석은 `metadata` 아래 모르는 키(`hejo`)를 무시한다. AT-SV-06으로 확인하고, 아니면 멈추고 보고한다(자리를 바꾸려면 설계 변경이 필요함).
    - [가정] 직원별 Hermes 스킬 목록은 본체 공개 함수로 다른 홈에 대해 계산할 수 있다. 홈별 하위 프로세스는 허용한다. 불가능하면 멈추고 보고한다.
    - [미확정] 쪽지 파일 이름과 검사 함수 위치는 구현이 정한다(spec 0절 칸 안에서).
    - 착수 차단: TASK-04는 PROFILE-FIX 앱 변경, TASK-06은 사장 승인·별도 지시가 있어야 한다.
11. 사용자 확인: 2026-11-28 브레인스토밍 사장 결정은 다음과 같다.
    - 보는 곳: 직원 카드 + 전체 창, 직원 카드를 새로 만든다.
    - 설명 원본: 원본 파일 칸. Hermes 기본 것은 team-kit 쪽지.
    - 범위: 보기만. 첫 작성: AI 초안 → 사장 훑어보기.
    - 서버 적용(TASK-06)은 사장 훑어보기 뒤 다시 확인을 받는다.

[인계 전 점검]
- `github/main` = `8d623e3`, 서버 문 링크 = `3fa3461fe95f-owner`, 운영 HEAD = `bd34ee39` [확인 2026-11-28].
- G1: spec 3절과 사장 결정. G2: spec 0·1·4절, GAP-SV-01(차단 없음). G3: 수락 시험 명세(독립 검토 없음, 고위험이므로 최종 판정 때 교차 모델 검증). G4: 위험·롤백·REQ→AC→시험→TASK(tasks.md), TASK-06 차단 조건.
