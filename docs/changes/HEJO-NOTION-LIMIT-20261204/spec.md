# HEJO-NOTION-LIMIT-20261204 노션 한도 늘리기와 오류 고침

- 상태: 초안 4판(사장 관측 1회차 반영 REQ-NL-05 추가. 계획 검증 1·2회차 반영, [plan-review.md](plan-review.md)) · 2026-12-04 · 승인: 사장 범위·수치 결정(아래 0.1) 완료, 화면 계획 승인 대기
- 기준: hejo `99e61e2`(문서만), 운영 저장소 main `84f2476f9b0e988a115b1be6680c741672f95760`
- 실제 대상(직원·방·스레드·쪽 id): 운영 저장소 `docs/changes/HEJO-NOTION-LIMIT-20261204/ops-targets.md`
- 운영 모드: 연합개발(교차 모델)

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 노션 호출 한도·HTTP 오류 처리·표 블록 붙이기·쪽 읽기의 표 표시 | 기본 선반(키트) | 그 공항 조립 층 team-kit `lib/hermes_packs/notion/api.py` | team-kit 개발 | team-kit 갱신 때 교체 |
| 노션 허용 범위(조상) 확인 | 기본 선반(키트) | team-kit `lib/hermes_facility/app_scope.py` `notion_request` | team-kit 개발 | team-kit 갱신 때 교체 |
| 업무 담당 노션 가이드북(표 넣는 길 안내) | 기본 선반(키트) | 그 공항 조립 층 `roles/work/skills/notion/SKILL.md`(조립 결과 = 직원 `skills/hippo/hippo-notion/SKILL.md`, `owner/skill-assembly.yaml`이 대응) | team-kit 개발(원본 수정 → 조립기 `hermes-skill-assemble --write`) | team-kit 갱신 때 교체 |
| hejo 첨부 읽기 허용 대조 | 기본 선반(키트) | team-kit `lib/hermes_packs/files_docs/files.py` `hejo_attachment` | team-kit 개발 | team-kit 갱신 때 교체 |
| 첨부 파일·기록장 `_meta.files` | 공용 창고 | `<HOME>/shared/hejo/files`, `shared/hejo/journal` | 시설 런타임(문) | 영구. **읽기만, 이 작업은 바꾸지 않음** |
| 노션 허용 쪽 선택·쓰기 범위 값 | 사장 금고·직원 설정 | 금고 `apps.*`, 직원 `config.yaml` `notion.*` | 사장(설정 화면) | **바꾸지 않음** |

점검표 답:
1. 고칠 곳은 모두 기본 선반의 기존 세 파일이다. 새 칸·새 파일·새 설정 키·두 번째 원본이 없다. 범위 확인 결과의 재사용은 **한 번의 노션 호출(한도 사전과 같은 수명)** 안에서만 쓰는 메모이고 저장하지 않는다.
2. 쓰기 주체는 team-kit 개발이다. 사장 금고·직원 설정·공용 창고를 쓰지 않는다.
3. team-kit 갱신 때 교체된다. 보존할 사장·직원 자료가 없다.
4. 개인값은 코드·시험에 넣지 않는다. 시험은 임시 홈·가짜 노션(opener)·가짜 명부만 쓴다. 실제 id는 운영 저장소 ops-targets에만 둔다.
5. 수치(300회·180초)는 코드 상수이고 공항마다 같다. 다른 사장의 공항에서도 코드 수정 없이 같게 동작한다.

### 0.1 사장 결정(2026-12-04, 이 대화)
- 범위: "노션 한도·HTTP 오류", "노션 표 넣기 막힘", "엑셀 첨부 못 읽음"을 고친다. "진단 요청 안내 틀림"은 "진단은 일단 수정중지"로 **이번 범위 밖**이다.
- 한도: 노션 호출 하나당 **HTTP 300회·180초**(지금 100회·60초).

## 1. 현황 [확인]

신고 스레드(작은하마, ops-targets): 사장이 엑셀을 올려 "노션에 그대로 옮겨줘", 이어서 "표로 가독성 있게"를 요청했다.

1. **노션 한도 초과.** 같은 턴의 append 뒤 자동 확인과 쪽 읽기가 `NOTION_BUDGET_EXCEEDED`로 실패했다. 운영 로그는 모두 `notion_budget_exceeded reason=http http=100 age_ms≈28000~31000`이다(4회).
   - 원인: `app_scope.notion_request`는 노션 요청마다 대상의 조상 줄을 따라 올라가며 허용 쪽인지 확인한다(`member`). 이 확인의 GET도 같은 한도에서 센다(`api._request`가 `send`). 확인 결과 캐시(`cache = {}`)는 **요청 하나** 안에서만 살아서, 쪽 본문을 읽을 때(`_body`가 하위 블록마다 `blocks/<id>/children`) 블록마다 조상 줄 전체를 다시 GET한다. 블록 60여 개·하위 있는 블록이 여럿인 쪽 한 번 읽기가 100회를 넘는다.
   - 확인 위치: `app_scope.py` `notion_request`(124~162행 `member`·`cache`), `notion/api.py` `_request`(363~372행 100회), `read_budget`(60초), `_body`(665행~).
2. **`NOTION_HTTP_ERROR`.** 쪽 다시 읽기가 23.3초 뒤 이 오류로 끝났다. HTTP 번호는 기록되지 않는다(`_request`가 `error.code`만 두고 로그를 남기지 않음). [가정] 앞선 호출이 30초에 100회를 쓴 직후라 노션 속도 제한(429)일 가능성이 크다. 틀렸다면 이번에 넣는 로그 줄로 다음에 가린다.
3. **표 넣기 막힘.** 기본 붙이기(`append`)의 블록 종류에 표가 없다(`_paragraphs`: `TEXT_BLOCKS | ATTACH_BLOCKS | divider`). 직원은 블록 API(`work_block_scope` → `WORK_SCOPE_CONTEXT_REQUIRED`, common_id 필요)와 마크다운 API(전체 범위 프로필만)를 시도했다가 막혀 표 대신 목록으로 넣었다. 두 막힘은 각각 의도된 경계라 이번에 풀지 않는다.
4. **엑셀 첨부 못 읽음.** 디스크와 기록장 `_meta.files[].path`의 파일 이름은 한글 분해형(NFD)인데, 직원(모델)은 결합형(NFC)으로 경로를 적었다. `files.hejo_attachment`가 `Path(entry.path).resolve() == target`으로 **글자 그대로** 비교해서 거부했다(파일은 열림 — APFS는 두 형태를 같은 파일로 찾음). 직원이 NFD로 다시 적은 뒤에야 읽혔다. 저장소에는 이미 한 규칙 `hermes_facility/path_form.normal`(NFC 비교)이 있는데 이 함수만 쓰지 않는다.

## 2. 요구와 수락 기준

**REQ-NL-01 큰 노션 쪽도 한 번의 호출로 읽고 붙이고 확인한다.**
- AC-01(범위 확인 재사용, 정상): 한 노션 호출(한도 사전 하나) 안에서 허용 범위로 확인된 대상은 다시 조상 GET을 하지 않는다. 확인된 부모의 `blocks/<부모>/children` 응답에 든 하위 블록은 부모가 확인됐으므로 확인된 것으로 친다(보관·휴지통 상태인 하위는 제외). 가짜 트리(허용 쪽 S → 표 D → 쪽 P, P에 최상위 블록 60개 중 25개가 하위 2개씩, 그 하위 중 5개가 다시 하위 2개)에서 `page` 읽기가 성공하고, HTTP 수가 `children 읽기 수 + 서로 다른 조상 수 + 3` 이하다.
- AC-02(경계 유지, 실패): 메모는 한 호출 밖으로 새지 않고, 기존 깊이 제한(읽기 20단계·쓰기 10단계, `member`의 `range(20 if 읽기 else 10)`)을 잃지 않는다. (바) 메모에는 대상마다 허용 쪽까지의 단계 수를 함께 둔다. 새 확인이 k단계 올라가 메모된 대상(단계 d)을 만나면 k+d로 판정하고, 그 값이 이번 요청 방법의 한도 이상이면 메모가 없을 때와 같이 거부한다(`APP_SCOPE_UNVERIFIED`). (사) 확인된 부모(단계 d)의 children 하위는 단계 d+1로 메모한다. (아) 읽기로 메모된 대상이라도 쓰기 요청은 쓰기 한도로 다시 판정한다. (가) 다른 호출(새 한도)에서는 같은 대상을 다시 확인한다. (나) 허용 쪽 밖 트리의 블록은 메모가 있어도 `APP_OUT_OF_SCOPE`. (다) 확인된 부모의 children 응답에 든 블록이라도 보관·휴지통이면 메모하지 않는다. (라) 한도 사전이 없는 호출(미들웨어 밖)은 지금과 같이 요청마다 확인한다. (마) 허용 쪽 선택이 없는 프로필(`require_selected`가 None)은 지금과 같다.
- AC-03(한도 수치): 한 호출의 한도는 HTTP 300회·180초다. 301번째 요청과 180초 뒤 요청은 지금처럼 `NOTION_BUDGET_EXCEEDED`이고 진단 줄(`reason=http http=300` / `reason=deadline`)을 남긴다. 128개·중복 열쇠 규칙은 그대로다.
- AC-04(append 뒤 확인): AC-01 트리의 쪽 P에 블록 37개를 append하면 성공하고 결과 `verification.error`가 없으며 `blocks_match`가 true다.

**REQ-NL-02 노션 HTTP 오류를 가릴 수 있게 하고, 속도 제한은 기다렸다 다시 한다.**
- AC-05(로그 줄): 노션이 HTTP 오류를 돌려주면 게이트웨이 로그에 `notion_http_error code=<번호> method=<GET|POST|PATCH|DELETE> route=<경로 첫 마디> mark=<한도 mark 또는 ->` 한 줄을 남긴다. 경로의 id·본문·토큰은 적지 않는다. 로그 실패는 결과를 바꾸지 않는다.
- AC-06(429 재시도): 429면 `Retry-After`(초) 만큼 기다렸다 같은 요청을 다시 보낸다. 헤더가 없거나 읽을 수 없으면 1초. 기다림이 남은 한도 시간을 넘으면 기다리지 않고 바로 실패한다. 다시 보내기는 요청당 최대 3번이고 각각 HTTP 수에 들어간다. [가정] 노션은 429 요청을 처리하지 않는다(노션 API 문서 "Request limits"). 쓰기(POST·PATCH·DELETE)도 같은 규칙으로 **같은 본문**을 다시 보낸다. 429가 아닌 오류(4xx·5xx·시간 초과)는 읽기·쓰기 모두 다시 보내지 않는다(지금의 `unknown`·`UnknownChange` 판정 그대로).
- AC-07(오류 이름): 다시 보내기를 다 써도 429면 `NOTION_RATE_LIMITED`(새 안전 오류, `SAFE_ERRORS`에 추가)로 끝난다. 그 밖의 HTTP 오류는 지금처럼 `NOTION_HTTP_ERROR`다. 직원이 받는 도구 설명(`notion` 스키마 설명 또는 오류 안내 한 곳)에 두 오류와 `NOTION_BUDGET_EXCEEDED`의 뜻(노션 측 속도 제한 / 이 호출 한도 300회·180초)을 한 줄로 적는다.

**REQ-NL-03 기본 붙이기로 노션 표를 넣고, 쪽 읽기에서 표 내용을 본다.**
- AC-08(표 붙이기): `append`(단독·batch 안)의 `paragraphs` 항목 `{type:"table", rows:[[칸 글, …], …], header?: bool(기본 true)}`를 노션 `table` 블록(`table_width`=열 수, `has_column_header`=header, `has_row_header`=false, 하위 `table_row`의 `cells`)으로 넣는다. 최상위에만 둔다. 모든 행의 칸 수가 같고 1 이상이며, 칸 글은 문자열이다(2000자 넘으면 거부). 표 행 하나는 블록 하나로 세어 기존 "전체 100개" 한도에 들어간다.
- AC-09(거부): 행 길이가 다르거나, 빈 `rows`, 하위(`children`) 안의 표, 모르는 열쇠는 노션 호출 전에 거부하고 쓰기 0회다.
- AC-10(확인·되돌리기): 블록 수 셈은 지금 append와 같이 **최상위 블록 기준**이다(표 1개 = 1, 행은 세지 않음. `appended`·`verification.blocks`·`block_count`). PATCH 응답에는 표 블록 하나가 오고, 되돌리기 대상(`block_ids`)은 표 블록 id 하나다(표를 휴지통에 넣으면 행도 함께 사라진다). 표가 있으면 확인 단계에서 표마다 `blocks/<표>/children`을 따로 읽어 행 수와 칸 글을 입력과 대조한다. 행이 빠지거나 더 있거나 칸 글이 다르면 `blocks_match`는 false다. 이 읽기가 실패하면 `verification.error`에 남기고 `blocks_match`는 true로 두지 않는다. PATCH 응답 id가 불완전해 삽입 증명(`children_diff`·`response_prefix`)으로 id를 정할 때는, 표 후보의 외형(종류·`table_width`·`has_column_header`·`has_children`)이 맞고 **그 후보의 행을 읽어 행 수·순서·칸 글이 입력과 모두 같을 때만** 맞는 블록으로 인정한다. 행이 다르거나 행 읽기가 실패하면 증명 실패이고, 지금의 불완전 갈래(`ok` false, `status` `unknown`, 되돌리기 기록 `incomplete`)로 간다. 그 표 id로 `block_ids`를 확정하거나 자동 되돌리기를 하지 않는다. 되돌리기 가능 여부 규칙(`rollback_available` 등)은 같은 append의 다른 블록과 같다. 다른 블록 종류의 결과는 지금과 같다.
- AC-11(쪽 읽기): `page` 읽기 결과에서 표 블록은 `type:"table"`과 행별 칸 글(`rows`)을 보여 준다(300블록 읽기 한도 안에서). 다른 블록의 출력 모양은 같다.
- AC-12(안내): `notion` 스키마의 `paragraphs` 설명에 표 형식 한 줄을 더한다. 블록 API의 common_id 요구와 마크다운 API 범위 제한은 바꾸지 않는다.

**REQ-NL-04 hejo 첨부는 한글 저장 형태와 관계없이 읽힌다.**
- AC-13(정상): 기록장·디스크 이름이 NFD이고 직원이 NFC로 적은 경로(그 반대도)로 `doc_read`·`read_file`·`vision_analyze`(이미지 첨부)를 부르면 허용된다. 세 도구 모두 실제 허용 검사 경로(`_path_problem`)를 지나서 확인한다. 열리는 파일은 디스크의 그 파일이다. 비교는 `path_form.normal` 한 규칙을 쓴다.
- AC-14(경계 유지): 세 도구 모두에서 다른 직원에게 붙은 첨부, 기록장에 없는 파일, `shared/hejo/files/<id>/<이름>` 밖 경로, `.`으로 시작하는 id는 지금처럼 거부한다.

**NFR-NL-01** 고친 뒤 기존 notion·app_scope·files 관련 시험의 실패 노드가 기준보다 늘지 않는다(기대값 변경 금지. AC-03 수치를 직접 단정하는 기존 시험이 있으면 그 단정만 새 수치로 고치고 impl-report에 목록을 적는다).

**REQ-NL-05 업무 담당이 표를 넣을 때 막힌 길이 아니라 append로 간다(사장 관측 1회차, 2026-12-04 11:24).**
배경 [확인]: 서버 적용 뒤 사장이 "다시 표로 바꿔줘"를 요청했다. 쪽 읽기는 한도 오류 없이 끝났다(REQ-NL-01 관측). 그러나 직원은 `api` `patch-block-children`(→ `WORK_SCOPE_CONTEXT_REQUIRED`)과 `api` `create-database`(→ "확장 API 쓰기는 전체 연결 범위…")를 시도했다. 그리고 "기본 추가 기능에는 표 형식이 없다"고 보고했다. 원인은 둘이다. (가) 업무 담당 가이드북 `roles/work/skills/notion/SKILL.md` "전체 문서 API" 절은 본문 블록을 `patch-block-children`으로 다루라고 안내한다. 그런데 업무 담당에게 이 길은 common_id 없는 쪽에서 막혀 있다. (나) `notion`은 지연 도구라 직원이 스키마 설명(표 형식)을 따로 열어 보지 않으면 모른다. 그리고 막힌 길의 오류 문구는 대신 쓸 길을 알려 주지 않는다.
- AC-15(가이드북): 업무 담당 가이드북에 다음 규칙을 한 곳에 적는다. common_id 없는 쪽에 본문(문단·목록·표)을 더할 때는 `notion(action="append", page_id, paragraphs)`를 쓴다. 표는 `{type:"table", rows:[[…]], header?}`다. 행 포함 호출당 100블록이 한도이고 넘으면 나눈다. 표 넣기에 `patch-block-children`·`create-database`·마크다운 API를 쓰지 않는다. 기존 목록 본문을 표로 바꿀 때는 표를 먼저 append하고 옛 블록 정리는 삭제 승인으로 한다. 기존 "본문은 … patch-block-children" 문장은 이 규칙과 어긋나지 않게 고친다(common_id가 있는 공용 업무에서만 블록 API). 조립 뒤 직원 쪽 `hippo-notion/SKILL.md`에 같은 문장이 있다.
- AC-16(막힌 길 안내): 업무 담당 호출에서 `WORK_SCOPE_CONTEXT_REQUIRED`와 "확장 API 쓰기는 전체 연결 범위를 허용한 프로필에서만 실행합니다." 오류 문구 뒤에 한 문장을 붙인다. 내용은 "본문·표 추가는 action=append(paragraphs, 표는 type:table)로 한다."이다. 오류 앞부분(기존 문구)은 그대로 두어 기존 판정·시험과 맞춘다. 거부 자체(쓰기 0회)는 바뀌지 않는다.
- AC-17(사장 관측): 사장이 같은 스레드에서 다시 표를 요청하면 직원이 `append`의 `table`로 표를 넣는다. 그 시간대 로그에 `notion_budget_exceeded` 0이다(= AT-NL-31).

## 3. 설계

### 3.1 흐름(바뀐 뒤)
노션 도구 호출 → `register_budget`가 한도 사전(300회·180초)을 만든다 → 각 요청이 `app_scope.notion_request`를 지난다 → 대상이 한도 사전의 **확인 메모**에 있으면 조상 GET 없이 보낸다. 없으면 지금처럼 조상을 올라가 확인하고 결과를 메모에 넣는다 → 확인된 부모의 children 응답이면 하위 id들을 메모에 넣는다 → `_request`가 보내고, 429면 기다렸다 다시, 그 밖의 HTTP 오류는 로그 줄 뒤 오류.

- 메모의 자리: 한도 사전(`read_budget`가 만드는 dict)에 둔다. 한도와 수명이 같고(한 호출), ContextVar로 호출마다 분리된다. 별도 전역 캐시를 만들지 않는다.
- 메모 열쇠: (종류, 정규화 id) → 허용 쪽까지 단계 수. 종류는 `pages`·`blocks`·`databases`·`data_sources`. 허용 쪽 자신은 0. 조상을 올라가 확인하면 지나온 대상마다 단계 수를 적는다. children 응답의 하위는 부모 단계 + 1로 `blocks`에 넣고, `child_page`·`child_database`면 `pages`·`databases`로도 넣는다. 판정은 늘 "단계 수 < 이번 요청 방법의 한도(읽기 20·쓰기 10)"다(AC-02 바~아).
- 표 확인: append 확인 단계에서 표마다 행 읽기 1회(행 ≤ 100이라 한 쪽). 이 GET도 한도에 든다.

### 3.2 대안
- **A(채택) 한 호출 안 확인 메모.** 원인 자리(확인 캐시의 수명)를 고친다. 경계 판단 규칙은 그대로다.
- B(기각) 한도만 올리기. 블록 수에 비례해 조상 GET이 늘어 300회도 큰 쪽에서 다시 넘는다. 속도 제한(초당 약 3회)에 더 자주 걸린다.
- C(기각) 확인 GET을 한도에서 빼기. 한도의 목적(한 호출이 노션을 과하게 쓰지 않게)을 깨고 속도 제한을 늘린다.
- 표: **블록 API 개방(기각)** — 업무 공개 등급 경계(common_id)를 푸는 것이라 이번 요청이 아니다. **마크다운 API 허용(기각)** — 프로필 범위 설정 변경이다. 기본 붙이기에 표 종류를 더하는 것이 같은 확인·되돌리기 경로를 그대로 쓴다.

### 3.3 기존 경로 판정
- `notion_request`의 요청별 `cache`: **교체**(한도 사전의 메모로). 한도 사전이 없을 때만 지금 방식이 남는다(AC-02 라).
- 한도 수치 100·60: **교체**(300·180).
- `_request`의 HTTPError 처리: **교체**(로그 줄 + 429 재시도 + 새 오류 이름).
- `_paragraphs` 블록 종류·`_body` 읽기·append 확인: **유지 + 표 종류 추가**.
- `work_block_scope`·마크다운 API 범위 검사: **유지**.
- `hejo_attachment` 경로 비교: **교체**(글자 비교 → `path_form` 비교).

### 3.4 롤백
- 서버: 게이트웨이 정지 → 백업(`~/Library/Application Support/hejo-backups/notion-limit-<짧은 해시>/`)의 세 파일 복원 → `hermes-plugin-store --check` 0 → 시작.
- 운영 저장소: 작업 브랜치 커밋을 main에 넣지 않으면 된다.

## 4. 범위 밖
- 진단 요청 허용 방·안내 문구(사장 "일단 수정중지").
- 블록 API의 common_id 요구, 마크다운 API 범위, `common_work_*` 도구가 작은하마 범위에서 빈 형식으로 보이는 문제.
- append 첫 생성 뒤 되돌리기 가능 여부(`rollback_available`)의 기존 규칙.
- 이미 만든 특허 쪽의 목록 본문 정리(직원이 표를 넣은 뒤 사장 승인으로 지운다).
- 앱 릴리스·공개 게시.
