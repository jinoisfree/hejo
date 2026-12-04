[설계 인계: HEJO-NOTION-LIMIT-20261204 / 노션 한도 늘리기와 오류 고침] · 4판(사장 관측 1회차로 TASK-03·04 추가. 계획 검증 1·2회차 반영, [plan-review.md](plan-review.md))

## 칸·원본·쓰기 주체·수명
[spec.md 0절](spec.md#0-칸원본쓰기-주체수명)을 따른다. 새 칸·새 파일·새 설정 없음. 고칠 원본은 team-kit `notion/api.py`, `hermes_facility/app_scope.py`, `files_docs/files.py` 세 파일이다.

0. **기준**
   - 운영 저장소 main `84f2476f9b0e988a115b1be6680c741672f95760`. 2026-12-04 확인: 서버 실행 원본(`~/.hermes/plugin-store/team-kit/lib/…`)의 세 파일과 `notion/operations.py`가 이 커밋의 같은 파일과 바이트 같다.
   - spec 4판 · 2026-12-04 · 승인: 사장 범위·수치 결정(spec 0.1), 화면 계획 승인 대기. 화면 승인은 TASK-02의 게이트웨이 재시작 1회와 롤백 1회에 대한 **운영 작업 허가**다 · 운영 모드: 연합개발(교차 모델)
1. **공식 문서:** [spec.md](spec.md), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-NOTION-LIMIT.md](../../../tests/acceptance/HEJO-NOTION-LIMIT.md), [docs/ARCHITECTURE.md](../../ARCHITECTURE.md). 실제 대상: 운영 저장소 `docs/changes/HEJO-NOTION-LIMIT-20261204/ops-targets.md`. 앞선 작업: [HEJO-CLICK-PROOF](../HEJO-CLICK-PROOF-20261202/spec.md) REQ-CP-05·06(진단 줄·append 세기 생략).
2. **요구와 수락 기준:** REQ-NL-01(범위 확인 재사용·한도 300회·180초, AC-01~04), REQ-NL-02(HTTP 오류 로그·429 재시도, AC-05~07), REQ-NL-03(표 붙이기·쪽 읽기 표 표시, AC-08~12), REQ-NL-04(첨부 NFC/NFD, AC-13·14).
3. **유지할 계약:** 허용 범위 판정 규칙(조상 따라 올라가기, 보관·휴지통 거부, `APP_OUT_OF_SCOPE`/`APP_SCOPE_UNVERIFIED` 문구), `work_block_scope`의 common_id 요구, 마크다운 API 범위 검사, `NOTION_BUDGET_EXCEEDED` 문구와 진단 줄 형식(HEJO-CLICK-PROOF AC-13·14), 128개·중복 열쇠 규칙, append 세기 생략(REQ-CP-06), 기존 블록 종류의 PATCH 본문·결과 모양, 되돌리기 규칙, `hejo_attachment`의 거부 조건, 첨부 거부 문구.
4. **흐름(바뀐 뒤):** spec 3.1. 확인 메모는 한도 사전 안에 두고 한 호출이 끝나면 함께 사라진다.
5. **기존 경로 판정:** spec 3.3. 요청별 `cache`는 한도 사전이 없을 때만 남는다(이중 경로 아님: 한도 사전이 있으면 메모가 권위, 없으면 지금 방식).
6. **위험도:** 고위험(허용 범위 판정과 첨부 접근 판정을 바꿈, 운영 게이트웨이 재시작). 증거 수준: TASK-01 = 2, TASK-02 = 3, 사장 관측 = 4. 롤백: spec 3.4.
7. **변경 성격:** 의미 변경(버그 수정 + 한도 수치 변경 + 블록 종류 추가). 비교: 기준·후보에서 같은 시험을 돌려 AT-NL 표의 "기준에서 실패" 항목만 실패→통과가 되고 나머지 실패 노드는 같거나 줄어야 한다.
8. **수락 시험:** AT-NL-01~22와 가지 번호(06b~d, 09b·c, 15b~e, 20b)(자동, 코드 미작성 → 구현 담당이 작성), AT-NL-30(서버), AT-NL-31·32(사장). 기대값 출처는 spec AC와 노션 API의 `table`/`table_row` 블록 형식. 기대값·합격 기준을 바꾸지 않는다. 기대값이 틀렸다고 보면 멈추고 보고한다.
9. **작업 범위**

   **TASK-01 (운영 저장소 team-kit 후보)**
   - worktree = AGENTS.local.md의 HEJO-NOTION-LIMIT 줄(<운영 저장소> `84f2476f`에서, 브랜치 같은 이름, 구현 담당이 생성). 증거 = 그 worktree의 `.build/notion-limit/`.
   - (1) 기준 커밋에서 AT-NL-01·02·07·09·09b·12·15·20·20b를 먼저 돌려 실패를 `cause.log`에 기록한다.
   - (2) spec 3.1~3.3대로 세 파일만 고친다.
     - `app_scope.notion_request`: 한도 사전(`api._BUDGET.get()`)이 있으면 그 안의 확인 메모를 쓰고 채운다. 확인된 부모의 `blocks/<id>/children` 응답 하위를 메모에 넣는다(보관·휴지통 제외). 메모 값은 허용 쪽까지의 단계 수이고, 판정은 언제나 단계 수 < 이번 요청 방법의 한도(읽기 20·쓰기 10)다(spec AC-02 바~아). 한도 사전이 없으면 지금과 같다.
     - `notion/api.py`: 한도 300회·180초, `_request`의 HTTPError에서 로그 줄·429 재시도(`Retry-After`, 남은 시간 안, 최대 3번, 각 재시도도 HTTP 수에 듦)·`NOTION_RATE_LIMITED`(`SAFE_ERRORS` 추가). sleep은 시험에서 바꿀 수 있게 한다. `_paragraphs`·`_body`·`append_content_matches`에 `table` 종류. 확인(`verification`)은 최상위 블록 셈을 유지하고, 표마다 행을 따로 읽어 행 수·칸 글을 대조한다(spec AC-10). 되돌리기 `block_ids`는 표 id 하나. 삽입 증명 경로에서 표 후보는 행 수·순서·칸 글까지 맞을 때만 인정하고, 아니면 불완전 갈래로 간다(spec AC-10). 429 재시도는 쓰기도 같은 본문으로 하며 429가 아닌 오류는 재시도하지 않는다. 스키마 설명 갱신.
     - `files_docs/files.py` `hejo_attachment`: 경로 비교를 `path_form` 규칙으로. 돌려줄 경로는 디스크(기록장) 쪽 이름.
   - (3) AT-NL-01~21(가지 번호 포함)을 `team-kit/tests/test_notion_limit.py`·`test_hejo_attachment_unicode.py`로 작성해 통과시킨다.
   - (4) AT-NL-22: 관련 기존 시험 전부를 기준·후보에서 돌려 실패 노드 비교(`suite-comparison.log`). 기존 시험의 100·60 수치 단정이 있으면 그 단정만 300·180으로 고치고 목록을 impl-report에 적는다. 그 밖의 기존 기대값은 바꾸지 않는다.
   - (5) 시험 실행 환경은 운영 저장소 AGENTS.md의 team-kit 시험 방법(게이트웨이 환경 Python + `PYTHONPATH`)을 따른다. `./airport-check`가 worktree에서 돌면 실행해 결과를 적는다(`--rebaseline` 금지).
   - (6) 고친 세 파일과 새 시험(+ 수치 단정만 고친 기존 시험)만 그 worktree 브랜치에 `git commit --only`. 운영 저장소 main·실행 원본은 건드리지 않는다.
   - (7) impl-report는 이 저장소 `docs/changes/HEJO-NOTION-LIMIT-20261204/impl-report.md`에 쓴다(개인값 금지: 경로는 `<운영 저장소>`·`<HOME>`으로).

   **TASK-02 (서버 적용, 계획 담당이 TASK-01을 검증한 뒤에만)**
   - 사전 대조: 실행 원본 세 파일 sha256 = 기준 `84f2476f`의 같은 파일, 게이트웨이 running, 처리 중 작업 0. 다르면 멈춤.
   - 백업 `~/Library/Application Support/hejo-backups/notion-limit-<후보 짧은 해시>/`(0700)에 실행 원본 세 파일 보관 → 후보 세 파일로 교체(모드 보존) → `~/.hermes/bin/hermes-plugin-store --check` 0 → 게이트웨이 정지·시작 1회(HEJO-CLICK-PROOF TASK-05와 같은 launchd 방식) → AT-NL-30.
   - 실패 시: 백업 복원 → `--check` → 재시작.
   - 운영 `./sync`·main 커밋·푸시는 하지 않는다(계획 담당이 판정 뒤 정리).
   - 사장에게 보낼 실제 hejo·Slack 메시지를 만들지 않는다. AT-NL-31·32는 사장이 한다.

   **TASK-03 (가이드북·오류 안내 후보, 운영 저장소, TASK-01 브랜치 위에 이어서)**
   - 같은 worktree·브랜치(`hermes-hejo-jino-notion-limit-20261204`, 현재 `af74d961`)에서 이어서 커밋한다. 증거는 `.build/notion-limit/task03/`이다.
   - 고칠 곳은 셋이다. (가) `hermes/roles/work/skills/notion/SKILL.md` "전체 문서 API" 절(spec AC-15). (나) `team-kit/lib/hermes_packs/notion/api.py` `work_block_scope`의 오류 문구 뒤 안내(AC-16). (다) `team-kit/lib/hermes_packs/notion/operations.py` 확장 API 쓰기 거부 문구 뒤 안내(AC-16). 그 밖의 파일은 바꾸지 않는다.
   - 가이드북은 조립기의 `--write` 대상이다. `owner/skill-assembly.yaml`의 sha256 갱신이 조립기 몫이면 서버 단계(TASK-04)에서 한다. 저장소에는 원본만 커밋한다.
   - AT-NL-23·24를 `test_notion_limit.py`에 더한다. 24는 원본 파일 문장 검사로 해도 된다. 기준(`af74d961`)에서 실패를 `task03/cause.log`에 적는다. 기존 notion 시험이 두 오류 문구를 정확히 비교하면 앞부분 일치로 통과해야 한다. 기대값은 바꾸지 않는다. 안 되면 멈추고 보고한다.
   - 관련 시험 전체를 `af74d961`과 후보에서 비교한다. 새 실패가 0이어야 한다.
   - 커밋은 `git commit --only`로 한다.

   **TASK-04 (서버 적용, 계획 담당이 TASK-03을 검증한 뒤에만)**
   - 사전 대조: 실행 원본 `api.py` sha256 = `af74d961`의 같은 파일, `operations.py`·`~/.hermes/roles/work/skills/notion/SKILL.md` = `84f2476f`의 같은 파일, `hermes-skill-assemble --check --profile tiny-hippo` 차이 0, 게이트웨이 running, 처리 중 작업 0. 다르면 멈춘다.
   - 백업: `~/Library/Application Support/hejo-backups/notion-limit-<후보 짧은 해시>/`(0700)에 위 두 파일, 원본 가이드북, 직원 쪽 조립 가이드북(`profiles/tiny-hippo/skills/hippo/hippo-notion/SKILL.md`), `owner/skill-assembly.yaml`을 둔다.
   - 교체 → `hermes-skill-assemble --write --profile tiny-hippo`(거부하면 멈춘다) → `--check` 차이 0 → `hermes-plugin-store --check` 0 → 게이트웨이 정지·시작 1회 → AT-NL-33.
   - 실패 시: 백업 복원 → 두 `--check` → 재시작.
   - 운영 `./sync`·main 커밋·푸시·실제 메시지는 하지 않는다.

   - 병렬 갈래: 없음(파일 겹침: `notion/api.py`를 한도·HTTP 오류·표 세 부분이 함께 고침. 갈래 3개 미만으로 나뉨)
10. **가정·미확정:** [가정] `NOTION_HTTP_ERROR`가 429였다(spec 1.2). 틀려도 AC-05 로그 줄로 다음 발생 때 가린다. [가정] 노션은 429 요청을 처리하지 않는다(AC-06, 노션 API 문서). 착수 차단 없음.
11. **사용자 확인:** 범위 3개·수치 300회·180초·진단 범위 밖은 2026-12-04 사장 답(spec 0.1). 화면 계획 승인이 TASK-02 운영 작업 허가.

[인계 전 점검]
- 기준 `84f2476f`와 서버 실행 원본이 세 파일에서 같음(2026-12-04 `cmp` 확인).
- G1 요구·범위·제외(spec 2·4절), G2 원인 위치·판정(spec 1·3절), G3 AC↔AT 대응(수락 시험 표), G4 위험·롤백·실환경 계획(이 문서 6·9).
