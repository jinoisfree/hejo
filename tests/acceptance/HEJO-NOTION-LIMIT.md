# HEJO-NOTION-LIMIT 수락 시험 명세

- 상태: 명세 확정, 코드 미작성(구현 담당이 운영 worktree `hermes/plugin-store/team-kit/tests/test_notion_limit.py`·`test_hejo_attachment_unicode.py`로 옮긴다. 기대값·합격 기준의 소유는 계획 담당)
- 원본 요구: [spec](../../docs/changes/HEJO-NOTION-LIMIT-20261204/spec.md)
- 환경: 임시 `HERMES_HOME`, 가짜 명부(직원 A·B), 가짜 노션 opener(요청 경로·방법·횟수를 기록하고 정해 둔 응답·HTTP 오류·`Retry-After`를 돌려줌), 가짜 시계·가짜 sleep. 실제 노션·토큰·직원 홈을 쓰지 않는다. 로그는 `caplog`.

## 가짜 노션 트리(T)
허용 쪽 S(직원 선택값) → 표 D(부모 S) → 쪽 P(부모 D). P 최상위 블록 60개(문단·목록), 그중 25개가 하위 2개씩, 그 하위 중 5개가 다시 하위 2개. 따로 허용 밖 쪽 X와 그 하위 블록 x1.

| 시험 ID | AC | 입력 | 기대값 | 기준 `84f2476f`에서 |
|---|---|---|---|---|
| AT-NL-01 | AC-01 | 미들웨어 경유 `notion` `page`(P) | 성공(오류 없음), 본문 블록 수 = 트리와 같음. 기록된 HTTP 수 ≤ `children` 읽기 수 + 3(서로 다른 조상 S·D·P) + 3 | 실패(`NOTION_BUDGET_EXCEEDED`) |
| AT-NL-02 | AC-04 | 미들웨어 경유 `append`(P, 문단 37개, `seen_last_edited`·`after` 없음) | 성공, `verification.error` 없음, `blocks_match` true | 실패(확인 단계 `NOTION_BUDGET_EXCEEDED`) |
| AT-NL-03 | AC-02(가) | AT-NL-01을 두 번(서로 다른 호출) | 두 번째 호출도 S·D 조상 확인 GET을 다시 함(기록에 있음) | 해당 없음 |
| AT-NL-04 | AC-02(나) | 한 호출에서 P를 읽은 뒤 같은 호출 안에서 x1의 children 읽기 | `APP_OUT_OF_SCOPE`, x1 children GET 0회 | 통과 |
| AT-NL-05 | AC-02(다) | P의 children 응답에 `in_trash:true` 블록 t1을 넣고, 같은 호출에서 t1 children 읽기 | t1에 대해 조상 확인 GET이 일어나고, t1 GET 응답이 `in_trash`면 `APP_SCOPE_UNVERIFIED` | 통과 |
| AT-NL-06 | AC-02(라)(마) | (라) 한도 사전 없이 `api.request`로 P의 블록 두 개 children을 차례로 읽음 (마) 허용 쪽 선택이 없는 프로필로 AT-NL-01 | (라) 두 요청 모두 조상 확인 GET 수행(지금과 같음) (마) 조상 확인 GET 0회, 결과 지금과 같음 | 통과 |
| AT-NL-06b | AC-02(바)(사) | 깊이 트리: 허용 쪽 S 아래로 블록이 차례로 이어진 줄 b1…b25(b_i의 부모 b_{i-1}, b1의 부모 S). 한 호출에서 S의 children부터 b_i의 children을 차례로 읽어 내려감 | 단계 19인 b19의 children 읽기까지 허용, 단계 20인 b20의 children 읽기는 `APP_SCOPE_UNVERIFIED`이고 그 GET 0회(메모 없이 b20을 바로 읽을 때와 같은 판정) | b19 통과, b20 거부(기존 판정 같음) |
| AT-NL-06c | AC-02(바)(아) | 같은 깊이 트리에서 한 호출 안에 b12를 읽기로 확인(children 읽기)한 뒤 같은 호출에서 b12에 쓰기(PATCH `blocks/b12/children`) / b9에 쓰기 | b12 쓰기는 `APP_SCOPE_UNVERIFIED`, PATCH 0회. b9 쓰기는 허용 | 통과(메모가 없으므로) |
| AT-NL-06d | AC-02(바) | 한 호출에서 b5를 확인해 메모한 뒤, 메모되지 않은 b18을 바로 읽음(올라가다 b5 메모를 만남: k=13, d=5) / 같은 방식으로 b22(k=17, d=5) | b18 허용, b22 `APP_SCOPE_UNVERIFIED` | 통과 |
| AT-NL-07 | AC-03 | (a) 한 호출에서 HTTP 300회 뒤 301번째 (b) 가짜 시계 180초 뒤 요청 (c) 179초·299회 | (a) `NOTION_BUDGET_EXCEEDED` + 줄 `reason=http http=300` (b) 같은 오류 + `reason=deadline` (c) 성공 | (a)(c) 실패, (b) 실패 |
| AT-NL-08 | AC-05 | 가짜 opener가 GET `pages/<id>`에 404, PATCH `blocks/<id>/children`에 500 | 각각 줄 1개, 정규식 `^notion_http_error code=\d{3} method=(GET\|POST\|PATCH\|DELETE) route=[a-z_]+ mark=([0-9a-f]{8}\|-)$`, 줄에 가짜 id·본문·토큰 문자열 없음. 결과 오류 `NOTION_HTTP_ERROR` | 실패(줄 없음) |
| AT-NL-09 | AC-06 | GET `pages/<P>`가 429(`Retry-After: 2`) 한 번 뒤 200 | 성공, 가짜 sleep 2초 1번, 그 요청의 HTTP 수 2 | 실패 |
| AT-NL-09b | AC-06 | `append`(P, 문단 3개)의 PATCH `blocks/<P>/children`이 429(`Retry-After: 1`) 한 번 뒤 200. 가짜 노션은 200일 때만 블록을 붙인다 | 두 PATCH 본문이 바이트 같음, PATCH가 한도 HTTP 수에 2번 듦, 가짜 노션의 실제 변경 1번(새 블록 3개), 결과 성공·`verification.blocks_match` true·`verification.error` 없음 | 실패 |
| AT-NL-09c | AC-06 | 같은 append에서 PATCH가 (a) 500 (b) 409 (c) 시간 초과 | 세 경우 모두 PATCH 1번(다시 보내기 0), sleep 0번. 결과는 기준과 같음((a) 알 수 없는 변경 표시, (b) `NOTION_HTTP_ERROR`, (c) `CONNECTIONS_READ_FAILED`/알 수 없는 변경) | 통과 |
| AT-NL-10 | AC-06·07 | GET과 PATCH 각각 429(`Retry-After` 없음) 4번 연속 | 각각 재시도 3번(sleep 1초씩, 요청 4번), 결과 `NOTION_RATE_LIMITED`, `notion_http_error code=429` 줄. PATCH 경우 가짜 노션 실제 변경 0번 | 실패 |
| AT-NL-11 | AC-06 | 남은 한도 시간 5초에서 429(`Retry-After: 30`) | 기다리지 않고 바로 `NOTION_RATE_LIMITED`, sleep 0번 | 실패 |
| AT-NL-12 | AC-08 | `append`(P, `paragraphs=[{type:"table", rows:[["관리번호","상태"],["P-001","등록"],["P-002","출원"]]}]`) | PATCH 본문의 첫 블록이 `type:"table"`, `table.table_width`=2, `has_column_header` true, `has_row_header` false, 하위 `table_row` 3개, 각 `cells`가 rich_text 배열 2개. 결과 성공 | 실패(unknown block type) |
| AT-NL-13 | AC-08 | 같은 입력에 `header:false`, 그리고 batch 안 append | `has_column_header` false, batch도 같은 PATCH 본문 | 실패 |
| AT-NL-14 | AC-09 | (a) 행 길이 2·3 섞임 (b) `rows:[]` (c) 목록 블록 `children` 안의 표 (d) `{type:"table", rows:[…], text:"x"}` (e) 칸 글 2001자 (f) 표 1개(행 60) + 문단 41개(전체 102) | 모두 노션 호출 전 거부, 쓰기 HTTP 0회 | (a)~(e) 거부 이유가 'unknown block type'으로 다름. 기준에서는 실패로 친다 |
| AT-NL-15 | AC-10 | AT-NL-12 입력. 가짜 노션: PATCH 응답 `results` = 표 블록 1개(`has_children` true), 이후 GET `blocks/<표>/children` = 행 3개(입력과 같은 칸 글) | 결과 `appended` = 1, `verification.blocks` = 1, `blocks_match` true, 되돌리기 기록의 `block_ids` = [표 id] 하나, 표 행 GET 1번, `rollback_available`이 같은 호출에 문단 1개만 넣었을 때와 같음 | 실패 |
| AT-NL-15b | AC-10 | 같은 입력. 표 행 GET이 (a) 행 2개(하나 빠짐) (b) 행 4개 (c) 칸 글 하나가 다름 (d) 500 | (a)(b)(c) `blocks_match` false. (d) `verification.error` 있음, `blocks_match`가 true 아님. 넷 모두 쓰기 결과(`ok`)는 PATCH 기준 그대로 | 실패 |
| AT-NL-15c | AC-10 | 같은 입력에서 PATCH 응답 `results`가 비어(id 0개) 삽입 증명(`children_diff`)으로 가는 경우: 직전·직후 직접 하위 목록에 새 표 1개, 그 표의 행 GET = 입력과 같은 행 3개 | 증명 성공, `verification.method` = `children_diff`, `block_ids` = [표 id], 되돌리기 기록에 `incomplete` 없음 | 실패 |
| AT-NL-15d | AC-10 | 15c와 같되 새 표의 외형(2열·헤더 있음)은 같고 행 GET이 (a) 칸 글 하나 다름 (b) 행 순서 바뀜 (c) 행 2개 (d) 500 | 넷 모두 증명 실패: 결과 `ok` false·`status` `unknown`, 되돌리기 기록 `incomplete` true, `block_ids`에 그 표 id 없음, 그 id로 되돌리기(휴지통) 요청 0회 | 실패 |
| AT-NL-15e | AC-10 | `response_prefix` 경로(PATCH 응답 id가 입력보다 많고 직전 목록 없음)에서 15d (a)와 같은 다른 내용 표 | 증명 실패, 15d와 같은 결과 | 실패 |
| AT-NL-16 | AC-11 | P 본문에 `table`(has_children) + `table_row` 2개 | `page` 결과에 `{type:"table", rows:[[…],[…]]}` 형태로 칸 글이 보임. 다른 블록 출력 모양은 기준과 같음 | 실패(칸 글 없음) |
| AT-NL-17 | AC-12·07 | `notion` 스키마 | `paragraphs` 설명에 `table` 형식이 있고, 오류 안내에 `NOTION_RATE_LIMITED`·`NOTION_BUDGET_EXCEEDED`(300회·180초)의 뜻이 있다 | 실패 |
| AT-NL-20 | AC-13 | 임시 홈에 `shared/hejo/files/<id>/` + NFD 이름 파일, 기록장 `_meta.files`에 같은 NFD 경로·직원 A. 직원 A 홈에서 `doc_read`·`read_file` 허용 검사에 NFC 경로 / NFD 경로 / (반대로 NFC 저장·NFD 요청) | 모두 허용, 돌려준 경로가 디스크의 그 파일(`is_file`, 같은 inode) | NFC 요청 실패 |
| AT-NL-20b | AC-13 | 같은 방식으로 NFD 이름의 PNG 첨부(직원 A). 직원 A 홈에서 `vision_analyze` 허용 검사(`_path_problem`, `image_url`)에 NFC / NFD 경로, 그리고 NFC 저장·NFD 요청 | 모두 허용(None) | NFC 요청 실패 |
| AT-NL-21 | AC-14 | 같은 문서·이미지 첨부를 `doc_read`·`read_file`·`vision_analyze` 각각으로: 직원 B 홈에서(NFC·NFD 둘 다) / 기록장에 없는 파일 / `files` 밖 / `.`으로 시작하는 id | 모두 거부(도구별 기존 문구) | 통과 |
| AT-NL-22 | NFR-NL-01 | notion·app_scope·files 관련 기존 시험 전부(`tests/test_notion*.py`, `test_app_scope*.py`, `test_files.py`, `test_tiers_files_bridge.py`, `test_project_attachments.py`) | 기준 대비 실패 노드가 같거나 줄어듦. 수치 단정 변경은 목록으로 보고 | — |

| AT-NL-23 | AC-16 | 업무 담당 홈에서 (a) `api` `patch-block-children`(common_id 없음) (b) `api` `update-page-markdown` / `create-database`(쓰기 범위가 정해진 프로필) | 오류가 각각 기존 문구로 시작하고 `action=append`와 `type:table` 안내 문장을 포함함. 노션 쓰기 HTTP 0회 | 안내 문장 없음(실패) |
| AT-NL-24 | AC-15 | 임시 조립 홈에서 `hermes-skill-assemble --write`(또는 서버에서 `--check` 차이 0) 뒤 업무 담당 노션 가이드북 | `type:"table"`·`action="append"`·"patch-block-children·create-database·마크다운 API를 표 넣기에 쓰지 않는다" 취지 문장이 있다. 본문 블록 API 안내는 common_id 있는 공용 업무로 한정돼 있다 | 없음(실패) |

## 수동·실환경 시험

| 시험 ID | AC | 방법 | 합격 기준 | 증거 수준 |
|---|---|---|---|---|
| AT-NL-30 | 전체 | 서버 적용(handoff TASK-02) | 실행 원본 세 파일 sha256 = 후보, `hermes-plugin-store --check` 0, 재시작 1회 뒤 플랫폼 모두 연결, 재시작 뒤 10분 새 오류 줄 0 | 3 |
| AT-NL-31 | AC-01·04·08 | 사장이 신고 스레드에서 "표로 바꿔줘"를 다시 요청 | 직원이 쪽을 읽고 표를 넣음. 그 시간대 로그에 `notion_budget_exceeded` 0, 직원 보고에 표 넣기 성공 | 4 |
| AT-NL-33 | AC-15·16 | 서버 적용(handoff TASK-04) | 실행 원본 `api.py`·`operations.py` sha256 = 후보, 원본 가이드북 = 후보, `hermes-skill-assemble --check --profile tiny-hippo` 차이 0, `hermes-plugin-store --check` 0, 재시작 1회 뒤 연결·새 오류 0 | 3 |
| AT-NL-32 | AC-13 | 사장이 아무 방에서 한글 이름 엑셀과 한글 이름 사진을 올려 읽기·보기 요청 | 직원의 `doc_read`·`vision_analyze`가 첨부 거부 없이 성공 | 4 |
