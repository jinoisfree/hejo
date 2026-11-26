# 설계 v1

칸·원본·쓰기 주체·수명과 사용자 결정은 [spec](spec.md)을 따른다. 내부 연결 경로의 수정이므로 외부 기술 도입 조사는 생략한다.

## 원인과 책임

[확인] 설치된 team-kit `lib/hermes_packs/mac_apps/discovery.py::installed_apps`는 scan 결과와 Obsidian 서비스만 최초 후보에 넣는다. 뒤의 remote_app 처리는 기존 grant에서만 출발한다. 따라서 Notion 앱이 없고 grant도 없는 B에는 연결 후보가 없다.

[확인] `lib/hermes_facility/app_connect.py::run`은 설치 앱이 없을 때 **기존 grant가 있어야** catalog.remote_app을 사용한다. 새 연결은 APP_MISSING으로 끝난다. 이는 18번의 기존 연결만 지원하는 계약과 일치하지만 이번 새 요구에는 부족하다.

[확인] `gate/connection_manager.py::Connections.document`는 connectable 항목에 연결 행동을 만들고, 실제 요청은 기존 인증·재확인을 거친다. `app/Sources/ConnectionsWindow.swift`는 이 행동과 기존 자격·범위 입력 흐름을 사용한다. 새로운 창을 만들 근거는 없다.

## 목표 흐름과 경로 판정

1. **통합:** 기존 catalog의 `local_install_required: false`를 설치 없이 연결을 제공할 수 있는 기능의 원본으로 사용한다. 설치 목록과 등록 API 후보를 기존 discovery에서 연결 키로 합쳐 직원별 연결 상태를 계산한다. 명부는 실제 grant의 원본으로 유지한다.
2. **교체:** app_connect의 신규 `connect` 진입은 해당 catalog 기능이면 기존 grant 없이도 자격·범위 준비를 시작할 수 있게 한다. `change` 설정 요청의 기존 grant 검사는 유지한다. 연결 후보 제공과 실제 grant 생성은 구별한다.
3. **유지:** 자격 검증, 명시 페이지 선택, 트랜잭션, 요청 인증·재확인, 취소·되돌리기, 앱 범위 집행. 조회·초기 진입에서 기존 직원 A의 슬롯을 수정하거나 B를 자동 연결하지 않는다.
4. **통합:** 현재 remote_app의 기존 연결 전용 설명과 discovery 뒤쪽 보완 분기를 새 단일 후보 생성 경로에 맞춘다. 같은 Notion을 설치 항목과 가상 항목으로 두 번 만들지 않는다. 모든 tool route를 원격으로 취급하지 않는다.
5. **유지:** hejo JSON 계약·기존 UI 입력·설치 필수 앱 판정. 서비스 이름은 사용자에게 Notion으로 보이게 기존 catalog의 표시 책임에서 해결한다. 별도 직원/서비스 허용표를 덧대지 않는다.

설정 대상 B의 연결키는 기존 `notion.id`를 사용한다. 한 직원에 복수 계정을 붙이거나 A의 자격을 복제하지 않는다. 소스 책임은 위 catalog/discovery/app_connect이며 gate/UI 수정은 실제 소비 불일치 재현이 있어야 재설계한다.

## 대안

| 안 | 판단 |
|---|---|
| A를 해제하고 다시 연결 | 사용자의 기존 연결 유지 결정에 반함 |
| 데스크톱 설치를 요구 | API 연결의 실제 의존성과 맞지 않음 |
| 명부·금고에 B를 직접 추가 | 검증·선택·되돌리기 흐름 우회이므로 금지 |
| 기존 catalog와 연결 흐름 확장 | 채택. 현재 권한·저장 책임을 보존하면서 신규 연결 진입만 해결 |

## 검증·복구

수락 기대값 원본은 [시험 명세](../../../tests/acceptance/HEJO-NOTION-API.md). 18번의 미연결 Notion APP_MISSING 기대값은 그 작업의 역사적 증거로 보존한다. 이번에는 승인된 새 요구의 기대값으로 별도 시험하고, 알 수 없는 앱·설치 필수 앱 음성 시험을 유지한다.

초기 실행은 임시 HERMES_HOME·가짜 직원 A/B·가짜 자격만 사용한다. 기존 격리 하네스 구조를 참고하되 제품 콜백을 성공 대역으로 교체하지 않는다. 외부 HTTP와 설치 탐색만 대역으로 한다. 운영 데이터·비밀 파일을 fixture로 복사하지 않는다.

TASK-01 재현은 수락했다. 수정안·수락 기준에 대한 사용자 검토 승인으로 G3를 해제하고 TASK-02 격리 후보 구현을 인계한다([승인 기록과 범위](handoff.md)). 자동 계획 검증이나 최종 독립 검토 완료를 뜻하지 않는다. 후보 구현·최종 독립 검토가 완료된 후 변경 파일·해시·코드 백업·busy 확인·검사·최대 재시작 횟수를 특정한 운영 인계를 작성한다. 운영 코드를 되돌릴 때에는 **18번 적용 상태**로 돌아가며 A/B의 자격·범위·명부·대화는 코드 archive에 넣거나 복원하지 않는다.

18번의 운영 수집 보존 문제와 앱 전체 릴리즈 작업은 별도 담당의 기록을 유지한다. 이번 새 연결의 격리 재현을 관계없는 전체 빌드·재시작에 묶지 않는다.


## 적용·복구와 수집 경계 보완 — V-HNA-05

사용자 요구·제품 후보·AC는 불변이다. 코드 전용 설치 적용/복구와 수집 저장소를 재생성하는 sync는 별도 쓰기 단위로 관리한다. 무관한 수집 미보존 항목은 **수집 차단**이며, 설치 대상 코드/모드/경로·archive·busy·충돌 확인을 통과한 코드 적용/복구의 독립 차단으로 쓰지 않는다. 특히 복구는 자기 대상 바이트가 알려진 후보/원본일 때만 가능하고 타 작업의 대상 파일 편집은 덮어쓰지 않는다. 수집 HEAD/status 관측은 계속 보고하되 무관한 내용 조사·수집 쓰기를 허용하는 force/skip 설정은 추가하지 않는다. 관련 코드 기준 변화는 apply 재검토 사유로 유지한다. 구체 수정 계약과 범위는 [현재 handoff](handoff.md) TASK-03A-R1을 따른다.

## 페이지 선택 표시 보완 — V-HNA-06/07

사용자 화면과 가짜 원시 응답 재현에서 제목 해석 결함을 확인했다. app_setup의 notion_pages 분기는 원시 page의 최상위 title을 읽지만, 페이지 제목은 properties 안의 type=title 속성이다([Notion 공식 page 문서](https://developers.notion.com/reference/page)). 기존 notion/api.py::_title_of는 해당 구조를 이미 처리한다. 제목 해석 원본을 재사용해 선택 label로 전달하며 gate/UI의 계약과 옵션 ID/범위 집행은 유지한다. 빈/동일 제목은 기존 옵션 식별자로 구분하고 페이지 내용이나 추가 API로 우회하지 않는다. 기존 TASK-02의 최상위 title fixture는 실제 응답 형식과 달랐으며 새 별도 시험으로 보완한다. 구체 범위는 handoff의 TASK-03C-R1이다.

## 상위 범위·미래 하위 발견 v2 초안

상태: 사용자 범위 승인 완료·고위험 사전 독립 검토 대기. 요구 원본은 spec.md REQ-HNA-07~10. 새 칸/권한 저장소 없이 기존 공항 시설 team-kit과 명부·금고의 선택 범위를 사용한다.

### 확인 근거와 원인 분류

- app_setup.Adapters.scopes(notion_pages): page 필터의 search 한 번만 호출한다. DB 제외·뒤 페이지 누락·평면 표시는 현재 구현의 제한이다. 실제 계정의 상위가 누락된 개별 원인은 실계정 조회를 하지 않아 미확정이다.
- app_scope.notion_request: member는 현재 부모를 최대 20단계 확인하지만 bound search는 선택 UUID마다 pages GET만 하고 has_more=false로 반환한다. 검색/권한을 혼동한 설계 제약이며 DB UUID도 pages 경로로 조회한다. [국소 재현](logs/review10/scope-reproduction.json)으로 루트만 검색·새 자식 직접 조회 허용·DB 필터 무시를 확인했다.
- notion/api.py handle(search/databases/query)는 cursor 소비자다. _body는 300블록·깊이 제한과 more만 제공하여 자식 목록의 완전한 페이지네이션 계약이 아니다. 기존 page 출력은 요약으로 유지한다.
- app_connect.selected_options/choice_fields는 기존 선택 보존·id/label/value 전달을 담당한다. app_registry.derived_settings의 writable도 같은 UUID를 소비한다. notion/api.py outside는 쓰기에 최대 10단계 부모 검사를 추가한다. app_scope만 변경하고 쓰기 가능하다고 단정할 수 없다.
- 기존 test_app_scope의 root-only 검색/POST search 미호출 단언은 변경되는 계약이다. 범위 외 차단 단언은 유지하고 새 의미의 독립 fixture로 교체한다. 과거 시험/로그는 수정하지 않는다.

### 채택 제안과 책임

1. **선택 후보(기존 app_setup에 통합):** 현행 API 2022-06-28의 page/database 검색과 cursor를 처리한다. 종류와 검색에서 확인한 부모 관계로 상위부터 식별 가능한 label/hint를 만든다. 미확인 부모를 루트로 단정하거나 공유되지 않은 부모를 선택 가능하게 만들지 않는다. 기존 leaf 옵션도 유지하고 자동 체크·승격은 하지 않는다. 원시 UUID value와 기존 옵션 ID는 유지한다. 원하는 상위가 없으면 Notion의 공유 상태 확인/새로 조회를 안내한다.
2. **선택 목록의 종료/오류:** 무한 순회 금지. 기존 app_connect 호출자 제한 180초보다 짧은 전체 검색 deadline 120초를 제안한다(측정 성능값이 아니라 실패 정리를 위한 설계 예산). 개별 요청은 기존 15초와 남은 시간 중 작은 값. 반복 cursor·비정상 응답·deadline·기존 gate 출력 1MB 한계에 도달하면 부분 목록을 완전한 성공으로 제출하지 않고 명시 오류로 종료한다. 기존 저장 범위와 A는 보존한다. 연결 전후 검증을 포함한 실제 시간/출력 여유는 가짜 clock/큰 fixture로 확인하고 부족하면 계획에 보고한다.
3. **검색(기존 app_scope 분기 교체):** 원래 query/filter/page_size/start_cursor로 실제 search 한 페이지를 조회하고, 결과별 현재 ancestry를 증명한 범위 안 항목만 반환한다. 선택 루트만 돌려주는 가짜 search 경로는 제거한다. 다음 cursor/has_more는 상류의 다음 페이지 진행을 보존한다. 범위 내 결과가 0개라도 다음 페이지가 있으면 끝이라고 하지 않는다. 범위 밖 결과의 제목/ID/본문은 호출자·공개 로그에 전달하지 않는다. 증명용 metadata 읽기는 기존 unbound 경계 내부만 허용하고 본문 조회로 확장하지 않는다. 캐시는 요청 단위만 허용하여 다음 호출에서 이동/철회를 재평가한다.
4. **확실한 하위 목록(기존 Notion 도구 확장):** 기존 request→app_scope 경로를 쓰는 읽기 전용 children 동작을 notion 도구에 추가한다. block/page ID와 cursor/page_size로 한 페이지의 자식 block 정보를 반환하고 has_more/next_cursor를 제공한다. 기존 page 본문 요약과 구분하여 도구 설명에서 사용법을 연결한다. DB 행은 기존 query와 cursor를 재사용한다. 직원은 다음 cursor와 자식 ID로 내려가며, 백그라운드 감시·무한 재귀·새 저장소는 만들지 않는다. 검색을 완전한 재고 목록으로 설명하지 않는다.
5. **집행/쓰기(유지):** 저장 UUID의 선택 루트와 실제 부모 경로로 허용한다. 데이터베이스 UUID도 해당 객체 경로에서 검사한다. 기존 20단계 읽기 경계와 10단계 쓰기 경계, mutation 승인·snapshot/undo·work_scope 정책을 완화하지 않는다. 깊이/증명 실패는 명시 거부한다. 기존 선택 DB를 pages로 잘못 조회하는 검색은 위 3으로 제거한다. derived_settings의 writable까지 가짜 DB 루트로 통합 시험한다.
6. **호환(유지):** 전역 API 버전 변경 없음. 2025-09-03 이후 data_source 중심 API로의 마이그레이션은 별도 범위다. 기존 raw API guard는 계속 적용한다. 새 버전 형식을 옛 database 형식으로 추정하거나 권한을 넓혀 오류를 우회하지 않는다.

대안: 현재 leaf 전체 선택은 미래 형제를 포함하지 않아 기각한다. 워크스페이스 전체 자동 허용은 사용자 선택과 최소 범위를 훼손해 기각한다. search만 개선하는 안은 인덱스 지연/불완전성 때문에 충분하지 않다. 현행 계약을 유지한 목록 표시만 개선하는 안은 새 하위 발견 요구를 해결하지 못한다.

### 시험·검토·복구

격리 가짜 홈/명부/HTTP만 사용한다. 페이지/DB 루트, 두 번째 후보 페이지, 새 자식/행, 밖의 형제, 이동·철회, 순환/깊이 초과, 빈 중간 검색 페이지, 중복·반복 cursor, DB 호환 오류, deadline, 기존 저장값 재선택/취소/A 보존을 다룬다. 기존 root-only 코드 및 ancestry 필터 제거 변이가 각각 AT-HNA-08/09에서 검출돼야 한다. setup→connect→gate 표시, 도구 schema→handle→request→scope→writable까지 소비자 경계를 검증한다.

운영 적용과 실계정 시험은 이번 격리 계획에 포함하지 않는다. 격리 후보 폐기가 첫 단계 복구다. 이후 최종 후보 diff·해시·자기 파일 archive와 원자 적용/복구 범위를 별도 준비하고 추가 검토한 뒤 적용한다. 범위 선택 후 저장값을 옛 버전이 오해할 가능성을 검토하고, 호환되지 않으면 단순 코드 롤백을 허용하지 않는다. 실제 선택 범위를 에이전트가 복구 명목으로 넓히거나 초기화하지 않는다.

외부 근거: [검색 한계](https://developers.notion.com/reference/search-optimizations-and-limitations), [검색 API](https://developers.notion.com/reference/post-search), [API 버전 전환](https://developers.notion.com/guides/get-started/upgrade-guide-2025-09-03). 최신 문서의 data_source 형식을 현행 2022 API에 그대로 적용하지 않는다.

## v2.1 — TASK-03D-0 지적 처분(재검토 대상)

사용자 승인 목표와 권한은 그대로다. 아래가 v2에서 모호했던 소비자/실패 계약을 대체한다. 원인 분류는 설계·시험 명세 누락이며 제품 구현 오류로 돌리지 않는다. D0-01~05 모두 수용, 아직 검토 해소 판정은 아니다.

### D0-01: 단일 동작 분류 원본

children은 기존 governance/contracts.build_APP_OPERATIONS의 notion.read에 추가한다. notion 도구 READ/schema/handle과 등록 app_registry handler, app_tools 미들웨어·승인 분류가 같은 동작을 소비한다. read 분류는 grant나 직원 범위 검사를 면제하지 않는다. 기존 write/delete 및 미등록 동작 분류는 유지한다. 직접 handler 시험만으로 수락하지 않는다.

### D0-02: 직원 범위와 공유 업무 소속을 각각 증명

children 입력은 block_id(페이지도 block ID로 취급), common_id(기존 work 역할에서 필수), cursor, page_size다. 기존 work_block_scope를 raw api.params.block_id와 children.block_id가 공통 소비하도록 확장한다. 별도 공유 소속 판정기를 만들지 않는다. work 역할은 현재 common_id의 shared_pages에서 도달함을 증명해야 한다. 문맥 없음·private/unpublished 업무·다른 shared root·연결 철회·증명 오류는 거부한다. 비-work 역할에 새 common_id 요구를 추가하지 않되 기존 private 정책과 직원 scope는 그대로 적용한다. 직접 페이지 UUID를 제시해 블록 증명을 건너뛰지 않는다. raw API 기존 계약도 유지한다.

### D0-03: 컨테이너 응답의 비공개 자료 차단

정책 원본은 기존 work_scope.notion_problem과 publication DB다. 새 private 명부/캐시를 만들지 않는다. Notion _request의 JSON 응답 반환 경계에서 기존 정책으로 응답 전체를 검사한다. search/query/children 및 기존 raw 목록·내부 증명 응답에도 같은 경계를 적용한다. page/block 안의 참조를 포함한 중첩 자료도 검사 대상이다. 알려진 private 참조가 하나라도 있으면 **응답 전체를 거부**하고 기존 PRIVATE_WORK_NOTION_REFUSED의 일반 오류만 반환한다. 부분 성공·빈 결과·cursor를 반환하지 않으며 원문 ID/제목/본문/Notion 오류문을 오류나 로그에 붙이지 않는다. 이는 모르는 모든 자료를 private로 추정하는 새 정책이 아니라 기존 private 참조 검사의 응답 경계 확장이다. 기존 입력/조상 요청 검사는 유지하여 private 부모를 거치는 증명도 거부한다. 검사가 실패하면 공개 허용으로 대체하지 않는다.

한 응답에 shared/private가 섞이면 허용 행도 이번 호출에서는 반환되지 않는 의도적 거부다. UI/도구는 권한 오류로 표시하고 전체 목록 완료라 하지 않는다. 정상 응답의 ancestry 필터로 빈 결과가 된 경우에는 원래 next_cursor/has_more를 유지한다. 이 둘을 혼동하지 않는다. 읽기 응답 정책을 mutation 결과 처리에 추가하여 성공한 쓰기를 실패로 오판하게 만들지 않는다. 네트워크 쓰기 전 기존 정책은 계속 유지한다. raw/고수준의 읽기 여부는 실제 operation/method·route 계약으로 판단하며 POST search/query도 읽기에 포함한다.

### D0-04: API 버전·최종 공개 출력

고수준 setup/search/databases/query는 기존 2022-06-28 page/database 형식, raw operations는 기존 2026-03-11 page/data_source 형식을 유지한다. 공유 app_scope는 두 형식의 객체 경로/부모를 구분한다. 전역 버전 변경 없음. raw writable 제한을 풀지 않는다. 2022 검색에서 빠진 DB의 원인은 알 수 없으므로 특정 객체의 지원 불가를 추정하지 않는다. 공유·호환 여부 안내와 새로 조회를 제공한다. 명시 요청에서 받은 호환 오류는 성공 저장으로 바꾸지 않는다.

공개 search/databases/query/children JSON은 기존 필드를 유지하고 has_more:boolean 및 next_cursor:string|null을 제공한다. HTTP 응답이 아니라 최종 tool JSON에서 빈 중간 페이지/최종 페이지를 확인한다. malformed cursor/has_more는 명시 오류이며 정상 빈 목록으로 바꾸지 않는다.

### D0-05: 요청 전체 예산과 종료

setup의 120초 예산은 유지한다. 도구의 새 검색/목록과 공유 소속 증명은 최상위 호출당 총 60초·HTTP 최대 100회 예산을 둔다. 이는 실측값이 아닌 유한 종료를 위한 설계 상한이다. 하위 조상/공유 증명·raw 경로가 같은 호출 예산을 소비하며 중첩 호출에서 초기화하지 않는다. 요청 timeout은 기존 한도와 남은 시간 중 작은 값, 시간이 소진되면 새 요청을 하지 않는다. 요청 단위 부모 cache만 허용한다. 기존 읽기 20회/쓰기 10회 한도는 늘리지 않으며 루트 확인도 반복 횟수에 포함한다. 공유 순회는 기존 seen 한도에 더해 cursor 재사용·빈/불일치 cursor·비정상 rows를 검출한다. 초과는 일반 오류로 끝내고 성공/저장/무한 재시도로 대체하지 않는다.

목록/증명용 단일 JSON 원시 응답은 1,000,000바이트 이내에서 읽고 초과 시 중단한다. 이 제한을 이미지/파일 전송이나 mutation 결과에 임의 적용하지 않는다. setup/connect 최종 출력은 UTF-8 인코딩·포장 후 1,000,000바이트 미만이어야 한다. CLI의 <=1,000,000, UI의 <1,000,000, wire 1,048,576 상한을 각각 시험한다. gate/UI 한도를 늘려 우회하지 않는다. 최종 도구 출력도 1,000,000바이트 미만으로 제한하고 초과는 자료 없는 명시 오류다. 한도 안 경로의 성공과 경계 초과 거부를 모두 검사한다. 실제 caller가 더 짧은 timeout을 강제하면 기준을 보고하고 설계를 재검토한다.

### 변경 경로와 재검토 범위

app_setup/ app_scope/ notion api의 기존 후보 계획에 중앙 contracts의 read 목록, 기존 work_block_scope, 기존 work_scope 정책의 읽기 응답 소비 지점을 포함한다. operations의 버전/쓰기 정책은 유지한다. gate/UI는 출력/분류 소비자로 검사하되 한도/권한 계약을 확대하지 않는다. 별도 권한 계층이나 범용 프레임워크를 만들지 않는다. 후보 구현 전에 수락 명세의 아래 보완을 사전 재검토한다. 기존 v1 구현 참여자의 탐색은 설계 오류 근거로 수락하지만 전체 작업의 최종 독립 검토를 대신하지 않는다.

## v2.2 — R1-01/02 실패 계약 보완

사용자 승인 목표와 권한은 유지한다. v2.1의 일반 읽기 오류/출력 제한 문구가 아래 쓰기 상태 의미를 덮지 못한다. 원인은 설계·수락 명세 누락이다. 두 지적을 수용하며 보완된 부분만 사전 재검토한다.

### R1-01: 실패 시점별 상태·기록·출력

기존 change/operations와 notion_undo의 journal·pending·inverse·receipt를 유일한 상태 원본으로 사용한다. 새 장부를 만들거나 네트워크/읽기 실패 때문에 기존 기록을 지우지 않는다. 전송 경계와 확인된 mutation 응답을 구분한다.

| 실패 시점 | 전송·공개 의미 | 기존 기록/후속 행동 |
|---|---|---|
| mutation 전 정책·예산 거부 | 실제 mutation 전송 0일 때만 zero-write를 표시. 일반 안전 오류 | 기존 준비 기록 계약 유지, 실행된 변경을 생성하지 않음 |
| mutation 전송 후 응답 미확정 | status unknown, 실제 반영 여부 미확정. mutation_calls=0/안전 재시도라고 표시 금지 | pending과 확인 가능한 기존 증거 보존, 자동 재전송/자동 복구 없음 |
| 성공 응답 후 verification GET 거부/예산 초과 | 고수준 기존 ok=true 의미를 보존하면서 verification.error 및 미검증을 명시. complete/app_ready는 false. 검증 성공으로 포장하지 않음 | 이미 기록된 inverse/receipt 보존. 기존 복구 가능성은 실제 완성된 증거로만 판단 |
| 성공 응답 후 capture GET 거부/예산 초과 | 이미 반영된 변경임을 유지하고 검증/복구 준비 미완료를 표시. 단순 pre-write failed나 zero-write로 변환 금지 | 확보한 inverse와 pending을 제거하지 않음. capture 미완성은 app_ready=false, 새 UI undo 성공/준비 완료 주장 금지 |
| raw 성공 응답 후 후속 조회 실패 | 기존 raw ok=false/status=unknown/write_performed=true 의미 유지. 기존 raw data 포장을 정상 경로에서 바꾸지 않음 | result와 rollback_key 등 기존 증거 유지, rollback_available은 검증된 경우만 true |
| 쓰기 결과 최종 인코딩 초과 | 결과 전체를 일반 읽기 오류로 버리지 않음. 작은 안전한 상태 요약으로 반환 | journal/receipt는 그대로, 중복 전송 없음. 상세 출력 실패와 변경 반영 상태를 분리 |

마지막 안전 요약은 허용된 고정 필드만 담는다: 기존 ok/status, 확인된 write_performed(미확정은 false로 단정하지 않음), verification의 일반 오류/미확정 표시, 기존 rollback_available 및 안전한 로컬 receipt/rollback key, 재시도 금지·후속 확인 필요의 고정 안내. 페이지 ID/제목/속성/본문/서버 원문을 포함하지 않는다. 고수준 기존 ok/verification 의미와 raw 상태 의미를 통일하려고 바꾸지 않는다. 미확정 상태의 전송 횟수는 내부 대역으로 검증하며 공개 메시지는 반영 여부를 과장하지 않는다. 안전 요약 자체는 고정 크기 필드로 최종 한도 미만이어야 한다.

새 예산/정책 실패는 일반 NotionError로 던진 뒤 상위에서 쓰기 전 실패로 오판하게 두지 않는다. change와 operations의 기존 전송/저장 경계에서 이미 반영된 결과를 보존하도록 처리한다. JSON 최종 출력 제한은 기록 저장 이후 결과를 지우거나 예외로 unwinding해 pending을 청소하는 경로가 되어서는 안 된다. batch는 이전 성공·현재 미확정·미실행 후속을 구분하고 실패 뒤 다음 mutation을 실행하지 않는다. 별도 사용자 호출에서 후속 확인은 가능하지만 이 호출의 초과 예산을 갱신하거나 보안 검사를 면제하지 않는다. 기존 undo는 현재 상태 증명과 충돌 검사를 유지하며 실패를 자동 초기화/권한 확대/자동 rollback으로 처리하지 않는다.

### R1-02: 성공·HTTP 오류·로컬 오류의 비노출 경계

읽기 HTTP 성공 JSON뿐 아니라 HTTPError 본문도 동일한 유한 읽기 경계를 갖는다. 오류 body는 읽지 않고 폐기하거나 필요한 경우 원시 한도 내에서만 읽는다. 서버 message는 정책 검사 결과와 관계없이 공개 오류/로그에 복사하지 않는다. HTTP status와 허용된 일반 오류 코드만 보존한다. 큰 오류 body·비정상 JSON·publication DB 오류·정책 처리 오류는 generic failure이며 정상 빈 목록으로 바꾸지 않는다. 기존 unknown/HTTP status/실제 전송 의미는 보존하여 R1-01을 위반하지 않는다. mutation HTTP 오류도 원문 비노출 변환을 적용하지만 성공 mutation payload에 읽기 목록 정책을 추가하지 않는다.

setup→connect→gate에서는 알려진 private 정책 거부를 기존 PERMISSION_REQUIRED와 고정 일반 안내로 매핑한다. 기존 사장 동작을 자동 실행하거나 새 OS 권한 요청으로 바꾸지 않는다. 정책 DB/파싱 실패는 CONNECTIONS_READ_FAILED, 기존 인증/네트워크 분류는 원문 없이 기존 안전 코드로 유지한다. 정확한 private ID/제목/서버 message는 UI/hint/로그에 없다. 도구는 PRIVATE_WORK_NOTION_REFUSED 등 허용된 고정 코드를 사용한다. 알려지지 않은 예외 문자열을 오류 코드처럼 통과시키지 않는다. 저장값·A/공유 슬롯은 그대로이며 SCOPE_EMPTY·완전한 부분 목록·성공으로 바꾸지 않는다.

영향받는 소비자는 api._request의 성공/HTTPError 처리, handle 오류 변환, app_connect의 scope 예외 매핑과 gate의 reason/hint 소비, change/operations의 후속 검증·capture·출력, notion_undo.complete/capture 및 기존 journal 저장이다. 원본을 무조건 바꿀 대상 목록이 아니라 구현과 시험에서 누락하면 안 되는 경계다. 정상 쓰기·검증·undo 및 raw 포장/분류/버전은 회귀 보존한다.
