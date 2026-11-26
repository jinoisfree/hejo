# TASK-03D-0 사전 검토 보고

작업 ID: `c704553b-ab4e-4c71-876b-4d77941de218`

## 판정과 범위

**현 v2 설계·시험 명세는 보완 후 재검토가 필요하다. TASK-03D-1 자동 착수를 권고하지 않는다.** 사용자 목표와 기존 시설 안의 배치는 적합하지만, 읽기 동작 분류·블록의 공유 업무 소속 증명·목록 응답의 비공개 자료 제한이라는 세 소비자 경계가 구체 수정 범위와 독립 시험에 빠져 있다. P1 차단 지적 3건과 P2 보완 2건을 계획 담당에게 반환한다. 요구 축소나 권한 확대를 제안하지 않는다.

이 보고는 현재 [handoff](handoff.md)의 TASK-03D-0, [spec](spec.md)의 REQ-HNA-07~10, [design](design.md)의 v2, [수락 명세](../../../tests/acceptance/HEJO-NOTION-API.md)의 AT-HNA-07~10에 대한 사전 검토다. 제품·시험·설계 원본을 고치지 않았다. 새 제품 후보가 없으므로 후보 구현 결함 또는 AT 통과 판정이 아니다.

검토 주체는 이 구현 대화이며, 앞선 v1 후보와 준비 실행기에 참여했다. 이번 v2 설계/후보 작성에는 참여하지 않았지만, 전체 변경의 설계 비참여자에 의한 최종 독립 검토를 대신한다고 표시하지 않는다. 기존 모델 정보는 새로 조사하거나 단정하지 않았다. 계획 담당이 이 검토의 독립성 조건과 지적 처분을 최종 판정해야 한다.

## 검토 변경본과 증거 수준

- 지정 worktree: 브랜치 `role-workflow/19-c704553b`, HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`, 추적 diff와 status 출력 없음.
- 실제 설치 소스를 읽었다. Git HEAD로 대신하지 않았다. 기존 여섯 후보, 제목 delta와 관련 기준 16파일의 해시가 이전 manifest/review10과 일치했다. 제목 `app_setup.py`는 SHA-256 `d3acf2ad4031c7a86736204604fd5c86f90bfd03b143d8d012e620e9127bef7f`, 모드 `0644`다.
- 현재 `app_scope.py` SHA-256은 `bc880d37e502bc425695a6e4599be7e98e3f71f1d04889d7500067fb7292b5b0`, `notion/api.py`는 `0790b5b85190de5ed7d90baa852b7fa822b3d30325268c3d31caa9869d0825c3`다. 그 외 검토 파일과 이전 증거 대조는 [baseline.json](logs/task03d-0/baseline.json)에 있다.
- 증거 수준 2: 현재 함수 AST를 분리해 가짜 SQLite·선택 UUID·전송 대역으로 실행했다. 제품 import·실계정 요청·비밀 읽기·운영 쓰기는 없다. 이 대역은 전체 플러그인/승인/도구 통합 시험이 아니다.
- 기존 산출물 240개와 여섯 파일 archive의 13파일, 제목 archive의 3파일을 해시 대조했다. 관련 소스 10파일은 탐색 전후 동일하다. 추가 분류기 탐색의 4파일도 전후 동일하다. [보존 결과](logs/task03d-0/preservation.json).
- 기존 [review10 국소 관측](logs/review10/scope-reproduction.json)은 근거로 읽었고 동일 root-only 재현이나 기존 전체 시험을 반복하지 않았다. 외부 공식 문서는 공개 문서 조회만 했다.

## 차단 지적

### D0-01 · P1 · 새 읽기 동작이 중앙 계약에서 외부 동작이 됨

**위반 대상:** REQ-HNA-08/09, AT-HNA-08/09, design의 읽기 전용 children 및 소비자 경계. 수신: 계획 담당 → 구현 담당.

**코드 근거:** `<SOURCE>/lib/hermes_governance/contracts.py:1087`의 `build_APP_OPERATIONS()`에는 Notion read 목록에 children이 없다. `write_policy.py:16,49,79`의 `classify/gate`는 미분류 동작을 `external_action`으로 다룬다. `app_registry.py:237`의 등록 handler와 `app_tools.py:67`의 실행 미들웨어도 이 분류기를 사용한다. `notion/api.py`의 READ/schema/handle만 고쳐도 이 계약은 바뀌지 않는다.

**실패 시나리오:** 유효한 grant와 선택 루트를 가진 직원이 새 children 읽기를 한다. handler를 직접 부르는 시험은 성공해도 등록된 도구에서는 소유자 대화가 아니면 `APP_OWNER_CHAT_REQUIRED`, 소유자에게는 외부 동작 승인을 요구할 수 있다. 읽기 전용 동작이 실제 사용 경로에서 거짓 실패한다.

**확인:** 실제 중앙 계약·classify/gate를 AST 분리 실행한 결과 children은 `external_action`, 기존 query는 `read`였다. 비소유자 결정은 block, 소유자 결정은 approve였다. [classifier-probe.json](logs/task03d-0/classifier-probe.json). 아직 children 제품 구현은 없으며 실제 등록 host를 실행한 결과는 아니다.

**보완 요구:** 새 동작의 read 분류를 기존 단일 계약에 포함하고 등록 도구 및 미들웨어/승인 소비자까지 범위를 명시한다. 허용된 읽기의 불필요한 승인 없음, grant 없는 호출 거부, 기존 write/delete 분류 불변을 각각 독립 단언한다. 분류만 read로 바꾸어 다음 D0-02의 공유 작업 검사를 생략하면 안 된다.

### D0-02 · P1 · children은 기존 블록 공유 업무 증명을 자동 상속하지 않음

**위반 대상:** REQ-HNA-09, AT-HNA-09의 공유 작업 제한 유지. 수신: 계획 담당 → 구현 담당.

**코드 근거:** `<SOURCE>/lib/hermes_packs/notion/api.py:105`의 `work_block_scope()`는 work 역할이면서 `action == 'api'`일 때만 `params.block_id`를 검사한다. `common_id`의 shared page에서 도달할 수 있음을 증명하며, 문맥이 없으면 `WORK_SCOPE_CONTEXT_REQUIRED`다. `handle:722`에서 이 함수를 호출한다는 사실만으로 새 `action='children'`/최상위 `block_id`가 검증되지는 않는다. `app_scope.py:157`의 조상 검사는 직원 선택 범위이며 공유 업무 소속 증명과 다르다.

**실패 시나리오:** 직원 선택 범위 안의 block을 읽지만 그 block의 공용 업무 소속은 증명되지 않았다. 기존 raw 블록 API는 거부하고 새 이름의 children은 같은 guard를 조용히 건너뛸 수 있다. app_scope만 확인하는 양성 시험으로는 이를 잡지 못한다.

**확인:** 가짜 work 역할과 빈 shared 목록에서 raw API는 `WORK_SCOPE_CONTEXT_REQUIRED`로 거부됐다. 같은 기존 함수는 children 이름을 검사하지 않고 반환했고, 별도의 실제 app_scope 함수는 가짜 허용 조상을 가진 block의 children 데이터를 반환했다. [probes.json](logs/task03d-0/probes.json)의 children. 새 action 전체가 실제로 실행됐다고 주장하지 않는다.

**보완 요구:** 새 block/page 인자와 기존 공용 업무 증명을 잇는 명시적 경로를 설계한다. common_id 없음/비공개 업무/다른 shared root/현재 업무 연결 철회는 거부하고 적법한 shared 소속만 통과해야 한다. 직원 선택과 Notion 접근 권한도 함께 검사한다. 이 정책의 page ID와 block ID 경계를 정하고 현재 raw 경로는 보존한다. 공용 업무 증명 경로의 반복 cursor·조회 실패도 유한 종료해야 한다(D0-05).

### D0-03 · P1 · 컨테이너 허용만으로 목록 응답의 비공개 자료는 걸러지지 않음

**위반 대상:** REQ-HNA-08/09, AT-HNA-08/09의 하위 목록과 공유 작업 제한. 수신: 계획 담당 → 구현 담당.

**코드 근거:** `<SOURCE>/lib/hermes_facility/work_scope.py:25`의 `notion_problem()`은 입력 JSON에 등장한 private common/page/source 참조를 검사한다. `<SOURCE>/lib/hermes_packs/notion/api.py:194`의 `_request()`도 요청 path/body를 검사한다. 응답은 검사하지 않는다. `app_scope.py:157,165`는 요청 컨테이너의 조상만 확인하고 결과를 그대로 보낸다. `api.py:771`의 DB query는 받은 행을 `row()`로 노출한다. 새 children도 컨테이너 GET 뒤 응답을 그대로 반환하면 같은 문제가 생긴다. design 3의 search별 ancestry 필터가 query/children 응답 정책을 대신하지 않는다.

**실패 시나리오:** 선택한 지원 DB 아래에 비공개 업무에 연결된 행이 있다. DB query의 요청에는 DB ID만 있어 private 행 ID 검사가 작동하지 않지만 응답에는 행 ID/제목이 담긴다. 선택 루트 안에 있다는 이유로 이를 허용하면 Notion scope는 만족하면서 업무 공개 범위를 위반한다. 상위 페이지 자식 목록도 비공개 child page의 이름/ID를 직접 노출할 수 있다.

**확인:** 가짜 DB와 private knowledge_ref를 만들었다. DB query 입력은 현재 정책을 통과했고 실제 app_scope 함수가 반환한 목록에 그 private 행이 남았다. 동일 private 행을 명시한 요청은 `PRIVATE_WORK_NOTION_REFUSED`였다. [probes.json](logs/task03d-0/probes.json)의 query. 이 증거는 현재 helper 조합의 결과이며 등록 host 전체의 실제 유출 또는 미작성 v2 후보 결함을 확정한 것은 아니다.

**보완 요구:** 새 검색뿐 아니라 query/children에서 caller로 내보낼 행·child page/block 정보의 공개 정책을 정한다. 금지 항목 때문에 결과 전체를 거부할지 안전하게 제외할지는 계획 담당이 정하되 제목/ID/본문/오류·공개 로그로 새지 않아야 하고, 제외 때문에 다음 cursor를 잃어서는 안 된다. shared에서 private로 바뀐 뒤 새 호출도 재평가한다. container/ancestry만 허용하는 독립 fixture와 금지 응답 필터 제거 변이로 거짓 통과를 막는다. 기존 raw 목록 응답과의 관계도 명시한다.

## 추가 보완

### D0-04 · P2 · 두 API 버전 경로와 관측 불가능한 DB 누락의 기대값 구분

**대상:** REQ-HNA-07/09, AT-HNA-07/09 호환, spec:59, design 1/6. 수신: 계획 담당.

고수준 `notion/api.py:48`의 기본 API는 `2022-06-28`이지만, `operations.py:22,90`의 기존 raw API는 `2026-03-11`을 보낸다. `app_registry.py:180`은 새 연결에 full_api도 제공하며, 두 경로 모두 같은 app_scope를 지난다. 따라서 모든 search 응답을 page/database로만 검증하면 기존 raw data_source 검색을 거짓 실패시킬 수 있고, 최신 raw fixture만 쓰면 고수준 DB 동작을 거짓 통과시킬 수 있다. `operations.py:238`은 writable이 제한된 프로필의 raw 쓰기를 거부한다. 이 차단을 새 DB 쓰기 성공을 위해 풀면 안 된다.

공식 이전 버전 안내에 따르면 2022 검색은 다중 data source DB를 결과에서 생략하고, 그 DB를 retrieve/query/create 대상으로 사용하면 호환 오류가 발생할 수 있다. 따라서 결과에서 사라진 특정 DB를 2022 검색만으로 반드시 식별해 개별 “지원 불가” 오류로 표시한다는 기대값은 만들 수 없다. [Notion 버전 전환 안내](https://developers.notion.com/guides/get-started/upgrade-guide-2025-09-03).

**보완 요구:** 지원되는 단일 DB의 2022 page/database 및 database_id 부모 fixture와 기존 raw 경로의 data_source fixture를 분리한다. 실제 요청 header·객체 경로까지 확인한다. 검색 누락은 원인 미확정/공유·호환 안내와 재조회로 다루고, 명시 요청에 대한 호환 오류·알 수 없는 객체 응답은 성공으로 저장하지 않는다. 이 처분은 새 버전 마이그레이션이나 권한 확대가 아니다. AT의 “지원 불가 버전 응답”만으로 두 경로 보존을 입증하지 않는다.

### D0-05 · P2 · setup 외 조상·공유 소속 증명의 전체 비용/종료 조건 미정

**대상:** REQ-HNA-08/09, design 2~5, AT-HNA-07 오류 및 AT-HNA-09 증명 실패. 수신: 계획 담당.

setup 120초 deadline과 요청별 `min(15초, remaining)`은 적절한 출발점이다. 다만 새 도구 search의 결과별 조상 증명과 D0-02의 공유 소속 증명에는 별도 전체 요청 예산/응답 한계가 적혀 있지 않다. 현재 `api.py:185`의 기본 요청 timeout은 20초, 도구 page_size 한계는 50, `app_scope.member`는 최대 20회다. 단순 직렬 최악 예산 산술은 20,000초이며 실측 성능값은 아니다. 요청 단위 cache가 있어도 서로 다른 조상 체인을 가진 결과의 총량은 제한해야 한다.

또 `work_block_scope:115`의 seen 10,000개 제한은 내부 cursor while의 반복을 제한하지 않는다. 같은 cursor가 반복되고 wanted block이 없으면 다음 outer seen 검사까지 돌아오지 않을 수 있다. 단순히 기존 함수를 children에 연결하는 것으로 종료 조건이 충족되지 않는다.

**보완 요구:** 도구 호출별 증명 예산과 반복 cursor/비정상 pagination 처리, timeout 후 명시 오류를 정한다. fake clock·다른 조상 체인·반복 shared cursor·큰 단일 응답으로 검증한다. setup의 출력은 옵션 본문만이 아니라 connect 응답 포장·JSON 인코딩 후 caller 한계까지 확인한다. 현재 CLI 1,000,000바이트, UI는 1,000,000 미만, wire frame은 1,048,576이므로 하나의 “1MB”로 경계를 흐리지 않는다. 관련 코드: `gate/connection_runtime.py:190`, `gate/connection_manager.py:237`, `app/Sources/ConnectionModels.swift:123`, `schemas/hejo-wire-v1.json`.

## REQ/AC별 충족성과 거짓 판정 검토

| 요구/시험 | 설계·명세의 유효한 부분 | 빠진 경계와 거짓 통과/실패 | 현재 판정 |
|---|---|---|---|
| REQ-07 / AC-07 / AT-07 | 뒤 페이지·page/단일 DB·종류/알려진 부모·미확인 부모·기존 UUID/ID 유지, 자동 승격 금지. 반복 cursor/HTTP/deadline/과대 출력 실패 및 저장 보존을 명시 | D0-04/05. 옵션 생성 helper만 확인하면 connect가 label/hint를 버리거나 완전하지 않은 저장 선택을 재사용하는 것을 놓침. 부모를 무조건 workspace로 만드는 fixture도 거짓 통과 원인 | 방향 적합, 호환/한계 처분 필요. 수락 코드/실행 미실행 |
| REQ-08 / AC-08 / AT-08 | 실제 upstream search 한 페이지와 query/filter/page_size/start_cursor, 빈 필터 페이지의 cursor 유지. 인덱스 미반영은 children/query 사용 | D0-01~03/05. handler 직호출 성공이 등록 도구 성공은 아님. app_scope 반환 cursor만 보고 tool JSON의 cursor/has_more 누락을 놓칠 수 있음. 현재 handle(search/query)은 next_cursor만 출력함(api.py:757/773). 최종 공개 응답 계약을 명시해야 함 | 기능 방향 적합, 차단 경계 미해결. 수락 코드/실행 미실행 |
| REQ-09 / AC-09 / AT-09 | 호출마다 현재 부모, 요청 단위 cache, cycle/깊이/조회 오류 fail closed, writable·승인·snapshot/undo 유지 | D0-01~04. 범위 밖 sibling만 두면 같은 선택 루트 안의 private 자료를 놓침. mutation 전송 0만 보면 모든 쓰기를 막는 코드도 통과함. 적법한 새 자식 쓰기와 거부/undo 충돌을 분리해야 함 | 차단 지적 해소 전 수락 불가. 수락 코드/실행 미실행 |
| REQ-10 / AC-10 / AT-10 | 별도 사용자 명시 선택·새 하위 생성/조회·A 보존, 이번 운영 권한 없음 | fixture 성공·운영 소스 해시·사용자 제목 화면만으로 실제 연결/읽기 성공으로 판단하면 거짓 통과. 검색 인덱스 지연 자체를 즉시 실패로 판단하면 거짓 실패 | 명세의 후속 구분 적합. 실제 연결/읽기 미실행·미충족 유지 |

공식 검색 문서도 변경 반영 지연과 페이지 순회 중 결과 변화, 완전한 재고 목록으로 쓸 수 없음을 설명한다. 따라서 “모든 접근 가능 자료가 한 번에 표시됨”을 성공 oracle로 쓰지 않고, 가짜 index와 직접 children/query 데이터를 별도로 고정해야 한다. [Notion 검색 한계](https://developers.notion.com/reference/search-optimizations-and-limitations.md).

## 기대값 독립성·필수 소비자 관측

현 수락 표는 요구에서 기대값을 적고 과거 root-only 기대값을 역사적으로 보존한 점이 적합하다. 아직 시험 코드가 없으므로 기대값 독립성을 구현 수준에서 수락할 수는 없다. 아래를 보완 인계의 관측 조건으로 제안하며 제품/수락 원본은 이 보고에서 수정하지 않았다.

| 경계 | 독립 oracle와 관측 | 실패를 잡는 방법 |
|---|---|---|
| setup → connect → gate/UI | 고정 가짜 목록과 parent graph에서 예상 종류·관계·선택 ID 집합을 먼저 적음. 기존 옵션 UUID/ID의 고정 사례, 전후 vault/config/공유 슬롯 바이트, 최종 label/hint와 선택 상태를 검사 | 생산 helper로 예상 label/ID를 다시 계산하지 않음. saved leaf 누락/부분 목록/빈 scope/명시 취소/재선택·외부 편집 undo 충돌을 분리. 현재 selected_options:92와 scopes:688~729, undo:492 경계를 관측 |
| 검색 → 조상 증명 → 공개 도구 JSON | 가짜 서버의 고정 parent graph와 index를 별도로 관리. query/filter/page_size/start_cursor 전달, empty+next/최종 페이지, 결과 집합·금지 제목/ID 부재와 메타데이터 전송 경로를 확인 | root-only 및 ancestry 필터 제거 변이를 각각 실패시킴. 부모 조회 예외를 전부 정상 빈 검색으로 바꾸는 변이도 거부/오류 단언으로 검출. 저장 루트 철회와 새 호출 이동/철회를 별도로 둠 |
| children/query → 업무 공개 정책 | selected root 안의 shared/private/unpublished 자료를 섞은 고정 publication DB. block/page/DB 종류별 데이터와 cursor를 사용. 허용된 경로에서만 내용 반환, 금지 응답·로그 부재 | D0-02 양성/음성 소속 증명과 D0-03 private 응답 필터 제거를 따로 검출. policy와 app_scope를 통째로 True로 대체한 시험을 수락 증거로 쓰지 않음 |
| 등록 도구 → 동작 분류 → 승인 → writable/undo | 가짜 명부의 A/B와 실제 등록 handler/hook을 사용. 합법적인 새 자식 읽기와 허용된 고수준 쓰기는 성공, 부적법한 scope/승인/snapshot/대화는 mutation 0. 되돌리기 후 자기 변경 복구 및 외부 편집 보존 | children을 미분류로 돌리는 변이 검출. 모든 write를 막아 mutation 0만 만족하는 거짓 통과 방지. raw 확장 쓰기의 제한을 해제하지 않음 |
| 깊이·시간·출력 | cycle 없는 고정 graph의 경계 안/밖, 조회 오류·반복 cursor·가짜 시간·최종 인코딩 바이트를 독립 구성 | 현 read 20회/write 10회는 루프에 루트 확인을 포함함. “20단계”를 edge 20개 성공으로 임의 기대하지 말고 포함/제외 경계를 명시. 임의 실제 sleep/네트워크 없이 종료 및 비저장 단언 |

## 설계 적합성 별도 판정

| 항목 | 판정과 이유 |
|---|---|
| 칸·원본·구조 | 적합. 기존 team-kit 시설, 기존 UUID 선택/금고/명부와 Notion 도구 확장으로 배치한다. 별도 권한 원본이나 배경 스캐너가 필요하지 않다 |
| 사용자 의도 | 적합. 기존 A 유지, 다른 기존 직원 B의 명시 상위 선택, 미래 하위 발견, 자동 상위 승격 금지와 일치한다 |
| 책임 경계·유지보수성 | 부분 적합. app_scope의 조상 범위, work_scope의 공개 범위, 중앙 동작 분류는 별개다. D0-01~03을 “기존 경로를 지나므로 유지”라는 가정 대신 명시적 생산자/소비자 책임으로 정해야 한다 |
| 성능·실패·API 호환 | 부분 적합. setup deadline과 단일 DB 범위는 합리적이다. D0-04/05의 두 API 경로, 검색 누락 한계와 증명 전체 예산 처분이 남는다 |
| 보존·취소·복구 | 방향 적합, 최종 증거 미완료. UUID 저장 형식 유지와 기존 slice transaction/충돌 undo를 재사용한다. 향후 새 DB 선택 후 옛 코드의 pages-only search는 404가 될 수 있으므로 단순 코드 롤백만으로 연결 표시/사용까지 복구됐다고 할 수 없다. design:78의 호환 점검을 실제 delta 적용 준비에서 구체화해야 한다 |

## 실행 결과와 반환

| 명령(논리 경로) | 실제 종료 | 결과/로그 |
|---|---|---|
| `python3 -B logs/task03d-0/review-probes.py <SOURCE> <WORKTREE>` | 0 | 기준 16파일 일치, helper 경계 탐색 2건 관측, 과거 산출물/archive 보존. [run.json](logs/task03d-0/run.json), [stdout](logs/task03d-0/run.stdout.log), [stderr](logs/task03d-0/run.stderr.log) |
| `python3 -B logs/task03d-0/classifier-probe.py <SOURCE>` | 0 | 미분류 read의 외부 동작 판정 관측. [classifier-run.json](logs/task03d-0/classifier-run.json), [stdout](logs/task03d-0/classifier.stdout.log), [stderr](logs/task03d-0/classifier.stderr.log) |
| `git diff --exit-code`, `git status --porcelain`, `git rev-parse HEAD` (지정 worktree) | 각각 0 | diff/status 출력 없음, 지정 HEAD 일치. [baseline.json](logs/task03d-0/baseline.json)의 git |

여기서 탐색 PASS는 해당 경계/위험을 관측했다는 뜻이며 AT-HNA-07~10 통과가 아니다. 실제 운영 관측·공식 apps/airport-check·제품 전체 시험은 실행하지 않았다. 운영 apply/restore, 실제 계정 연결/자료 생성, 비밀 읽기, 재시작, sync, 커밋, 푸시는 모두 미실행이다.

계획 담당은 D0-01~03의 설계/수락 시험 보완과 D0-04/05의 처분을 확정하고 역할 독립성 조건을 검토한 뒤 TASK-03D-1을 별도 배정해야 한다. 실제 사용자 연결/읽기와 AT-HNA-06/10, 이후 적용·보존·Git 반영 상태는 미완료로 유지한다. 이 보고는 공식 verdict를 변경하거나 자체 검토를 최종 독립 판정으로 승격하지 않는다.
