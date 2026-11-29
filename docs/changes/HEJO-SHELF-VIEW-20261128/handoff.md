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

---
[보완 인계 1: 2026-11-29, 판정 1(verdict.md) 뒤]
- 근거: [verdict.md](verdict.md) V-1~V-3, spec 2판 REQ-SV-02 AC-01, 수락 시험 AT-SV-07b(새)와 AT-SV-07(도구 부분은 07b 규칙으로).
- **TASK-01b**(운영 team-kit worktree, 같은 브랜치 `c0f56aca` 위):
  - V-1: 직원 도구를 실행 중 등록 규칙 그대로 바꾼다. 팩 설정 해석(`AppContext.get_config('packs')`와 같은 해석) → 없거나 비면 모든 팩, 있으면 `selected(enabled)` → 플랫폼에서 못 쓰는 팩 제외 → `tool_granted(home, name) is False` 제외.
  - 규칙을 복사하지 않는다. 실행 쪽 함수를 그대로 부르거나, 실행 쪽과 함께 쓰는 순수 함수로 뽑는다. 뽑을 때는 기존 team-kit 시험으로 동작 보존을 보인다.
  - 읽기 전용이어야 한다. 홈에 파일이 생기지 않아야 하며 AT-SV-08이 그대로 지킨다.
  - 읽기 전용으로 계산할 수 없으면(게이트웨이를 띄워야만 알 수 있으면) 멈추고 보고한다.
  - AT-SV-07b를 추가하고, AT-SV-07의 도구 기대값을 2판 규칙으로 고친다. 그 밖의 수락 시험 기대값은 바꾸지 않는다.
  - V-2: 이름 규칙에 맞지 않는 스킬을 조용히 건너뛰지 않는다. 계속 건너뛴다면 그 동작과 이유를 시험과 주석으로 드러낸다.
  - 운영 홈 읽기 전용 `hermes-shelf --json`을 다시 실행하고 직원별 도구 개수를 보고한다(`.build/shelf/live-shelf.json`).
  - team-kit 전체 pytest(기준 대비 새 실패 0), `./airport-check --snapshot .`
- **V-3**(공개 worktree):
  - PROFILE-FIX 공개 브랜치의 현재 tip(`8efaf34` 이상, 그 판정 대상)을 `hejo-shelf-public-20261128`에 병합한다. 충돌에서 의도 판단이 필요하면 멈추고 보고한다.
  - 앱 `unit()` 전체와 `--shelf`, 문 pytest, `scan_private.py`를 다시 돌린다.
- 금지·TASK-06 차단은 9절 그대로다. 문·앱 코드는 V-3 병합 외에 바꾸지 않는다(문서 모양 v1 그대로).

---
[인계: TASK-06 서버 적용, 2026-11-29]
- 사장 결정(2026-11-29): 쉬운 설명 표 "지금 좋고"(AT-SV-50 통과, 고칠 것 없음), 서버 적용 "적용". 이 결정으로 허가되는 운영 작업은 다음이다.
  - 실행 원본(`<HOME>`) 교체: team-kit·서가·직책 명세서·`bin/hermes-shelf`·`catalog.json`
  - 조립 장부 보호 해시 정합(F2)과 `hermes-skill-assemble --write` 1회
  - 문 릴리스·설치 1회, 게이트웨이 재시작 **1회**(롤백 때 1회 추가)
  - 운영 저장소 main의 `./sync`·커밋
- 기준: 후보 = 운영 team-kit 브랜치 `457f8d41`(시작 `bd34ee39`), 운영 문 줄 `392c23f8c8cdd57935717d67b05f5d0d1f49ccd9`. 지금 서버 문 링크 = `3fa3461fe95f-owner`. 위험도 고위험, 증거 수준 4. 선례: [HEJO-BUTTONS handoff](../HEJO-BUTTONS-20261127/handoff.md) 9절 TASK-06·07, [HEJO-PROFILE-FIX handoff](../HEJO-PROFILE-FIX-20261128/handoff.md) TASK-02, spec 4.6.
- 순서
  1. **사전 확인**
     - 게이트웨이가 유휴다(진행 중 턴·작업 0, 직전 시작 뒤 300초 초과). 문 링크 6개가 모두 `3fa3461fe95f-owner`다.
     - 운영 저장소 HEAD가 `bd34ee39` 뒤로 움직였으면, 후보가 바꾸는 경로와 겹치는지 본다(`git diff bd34ee39 HEAD -- <후보 경로>`).
       - 겹치면 후보를 현재 HEAD 위에 cherry-pick으로 새 worktree에 다시 만든다(BUTTONS kit2 선례). 이어서 team-kit 전체 시험과 `./airport-check`를 다시 돌린다.
       - 의도 판단이 필요한 충돌이면 멈추고 보고한다.
     - 실행 원본의 대상 파일 sha256이 후보 기준(미러)과 같은지 확인한다. 다르면 멈추고 보고한다.
  2. **백업**: 운영 worktree `.build/shelf/backup/`에 sha256과 함께 둔다. 대상은 바뀔 실행 원본 파일 전부, `owner/skill-assembly.yaml`, 각 직원의 바뀔 조립 대상 `SKILL.md` 전부다.
     - 0700 임시 사본에서 복원 연습을 한 번 한다(재시작 없음).
  3. **F2**: `owner/skill-assembly.yaml`에서 보호 해시가 설치본과 어긋난 `SKILL.md` 5건의 `sha256`을 현재 설치본 해시로 맞춘다(선례 운영 저장소 `2894058b`).
     - 그 5건의 설치본이 렌더링 결과와 같은지(`--check` 기준) 먼저 확인한다.
     - 다르면(학습으로 바뀐 내용이면) 맞추지 말고 멈추고 보고한다.
  4. **team-kit 반영**: 후보 파일을 실행 원본의 realpath 실제 파일에만 넣는다. 임시 파일을 쓴 뒤 이름 바꾸기로 교체하고, 새 파일은 권한을 그대로 둔다. 이어서 다음을 확인한다.
     - `bin/hermes-plugin-store --check`
     - `catalog.json` = `generate_catalog()`
     - `hermes-config-assemble --check` 차이 0
     - `hermes-skill-assemble --check`
  5. **조립**: `hermes-skill-assemble --write` 1회. 거절된 대상이 있으면 쓰기 전에 멈추고 롤백한다. 끝나면 다음이 모두 맞아야 한다.
     - `--check` 깨끗
     - 직원별 Hermes 스킬 개수가 적용 전과 같음
     - 우리 `SKILL.md`의 `name`·`description`이 같음(AT-SV-06 방식)
  6. **문 릴리스**: 운영 문 줄 `392c23f`로 `install/hejo-release <공용 릴리스 폴더>/392c23f8c8cd-shelf/hejo` 1회, 그 릴리스의 `hejo-install --home <루트 홈>` 1회.
  7. **재시작 1회**.
  8. **확인**
     - AT-SV-40~43.
     - F3: `employee-google-workspace`가 목록에 있으면 출처·`easy` 값을 기록한다(바꾸지 않음).
     - 문 로그 경고·오류는 기존 재시작 줄과 구분해 적는다.
     - 시험 전후 실제 문 기록장 스레드 수가 같은지 적는다.
  9. **기록**: 운영 저장소 main에서 다음 순서로 한다.
     - `./sync`(토큰 경고가 나면 커밋하지 않고 멈춤) → `./airport-check`
     - `git commit --only <sync가 바꾼 이 작업의 미러 경로 + docs/changes/HEJO-SHELF-VIEW-20261128/easy-review.md·ops-targets.md>`
     - 실제 경로·PID·해시는 `ops-targets.md`에만 쓴다.
     - 이 작업과 무관한 sync 변경은 커밋에 섞지 않고 목록만 보고한다.
- **롤백**(spec 4.6)
  - 3~5에서 실패하면: 백업으로 원본·장부·조립 대상을 되돌리고, 새 파일(`bin/hermes-shelf`·새 모듈·`__pycache__`)을 지운다. `--check`가 깨끗한지 확인한다. 재시작은 하지 않는다.
  - 6~8에서 실패하면: 위에 더해 `3fa3461fe95f-owner` 릴리스의 `hejo-install --home <루트 홈>`과 재시작 1회를 추가한다.
  - 어느 경우든 되돌린 뒤 멈추고 보고한다.
- **금지**: Hermes 본체, ddots, 금고·`.env`·`auth.json`·토큰 파일 열기, 실제 Slack·hejo·디스코드·고객 메시지 보내기, 기록장 쓰기(임시 홈 제외), 허가 밖 재시작, 앱 설치·릴리스 게시, 공개 저장소 push·운영 저장소 push(플러그인 승인으로만), rebase·force.
- **보고**: impl-report.md에 TASK-06 절을 더한다. 운영 저장소 main 커밋 전체 해시, 문 릴리스 이름, 재시작 횟수, AT-SV-40~43 결과를 적는다.

---
[인계: TASK-06b 장부 보호 해시 갱신, 2026-11-29, 판정 3 V-4]
- 허가: TASK-06 사장 승인 범위 안의 장부 정합이다(재시작 없음, 실행 코드 변경 없음).
- 순서
  1. `~/.hermes/bin/hermes-skill-assemble --check`가 `0 differences`인지 확인한다. 아니면 멈춘다.
  2. `owner/skill-assembly.yaml`을 `.build/shelf/backup/`에 해시와 함께 둔다.
  3. TASK-06 `--write`로 쓴 47개 항목만 `sha256`을 현재 설치본 해시로 바꾼다. 다른 키·순서·주석은 유지하고, 이전부터 다르던 2개는 건드리지 않는다.
  4. 다시 `--check` 0 차이를 확인한다. 장부 해시 불일치 수가 2로 줄었는지 센다.
  5. 운영 저장소 main에서 `./sync` → `./airport-check` → `git commit --only` 장부 미러 경로와 `docs/changes/HEJO-SHELF-VIEW-20261128/ops-targets.md`(한 줄 추가). `launchd/ai.hermes.gateway.plist`는 섞지 않는다.
- 실패하면 백업 장부로 되돌리고 멈춘다.
- 금지: 재시작, 다른 실행본 변경, 비밀 파일 열기, push.
- 보고: impl-report.md에 TASK-06b 절을 더한다(새 main 커밋 전체 해시, 불일치 수 전후).
