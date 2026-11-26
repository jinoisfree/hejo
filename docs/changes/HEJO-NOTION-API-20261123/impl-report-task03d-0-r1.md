# TASK-03D-0-R1 사전 재검토

작업 ID: `c704553b-ab4e-4c71-876b-4d77941de218`

## 결과

**v2.1은 D0-01/02/04의 설계 지적을 해소했다. D0-03/05는 아래 R1-01/02의 실패 경계와 시험 보완이 남아 조건부다.** 구현 착수 전 두 항목의 처분을 계획 담당에게 요청한다. 제품 후보는 없으며, 현재 설치 코드에 아직 계획이 구현되지 않았다는 이유로 지적을 반복하지 않았다. TASK-03D-1에 자동 착수하지 않았다.

재검토 원본은 최신 [handoff](handoff.md)의 TASK-03D-0-R1, [verdict](verdict.md)의 TASK-03D-0 판정, [design](design.md)의 v2.1:82~114, [수락 명세](../../../tests/acceptance/HEJO-NOTION-API.md)의 v2.1 보완이다. [이전 보고](impl-report-task03d-0.md)와 기존 탐색은 그대로 보존·재사용했다. 이번 대화는 이전 v1 구현 참여자이며 전체 작업의 최종 독립 검증을 대신하지 않는다.

## 실제 기준과 증거 한계

- 지정 worktree HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`, 브랜치 `role-workflow/19-c704553b`. diff/status 출력 없음.
- 실제 설치 기준 16파일과 분류기 관련 4파일, 합계 20파일이 이전 관측 해시와 일치했다. 추가 소비자를 포함한 코드/시험 26파일의 해시를 기록했다. 설치 제목 후보는 `d3acf2ad4031c7a86736204604fd5c86f90bfd03b143d8d012e620e9127bef7f`다. 기존 여섯 후보·제목 delta를 다시 적용하지 않았다.
- 현재 계획을 포함한 기존 산출물 256개와 archive 13+3파일을 읽기 대조했다. 상세 기준은 [baseline.json](logs/task03d-0-r1/baseline.json).
- 새 탐색은 현재 `_request`의 HTTP 오류 소비 경계와 `verification`/`notion_undo.complete`만 AST 분리 실행했다. 임시 `HERMES_HOME`, 가짜 A/B 명부·publication DB·HTTP 오류만 사용했다. 실제 제품 import, 실계정 요청, 비밀 읽기, mutation은 0이다. 후보 guard나 예산 실행기를 구현하지 않았다.
- AST 탐색은 수준 2의 제한 관측이다. 등록 도구·정상 승인 쓰기·journal의 종단 간 성공이나 새 수락 시험 통과를 뜻하지 않는다. 원래의 등록 분류/raw block/query 탐색과 기존 전체 시험은 재실행하지 않았다.

## D0 지적별 처분 재검토

| 지적 | v2.1 변경과 실제 소비자 대조 | 처분 |
|---|---|---|
| D0-01 중앙 분류 | design:88이 `contracts.build_APP_OPERATIONS`의 notion.read를 단일 원본으로 지정하고 api READ/schema/handle, `app_registry.live`, `app_tools` 분류/승인 소비자까지 적었다. 수락 보완은 실제 등록 handler/미들웨어, 무 grant 거부, 기존 write/delete/미등록 분류 보존과 분류 제거 변이를 요구한다 | **설계 차원 해소.** 후보 구현/등록 도구 실행 증거는 아직 없음 |
| D0-02 공용 업무 소속 | design:92가 raw `params.block_id`와 children `block_id`를 기존 `work_block_scope`로 합치고 work의 common_id/현재 shared 소속, 비-work의 기존 정책을 구분했다. 페이지 UUID를 통한 증명 우회도 금지했다. 정상 shared root/자식과 무문맥/private/unpublished/다른 root/철회 거부·guard 제거 변이가 수락 표에 추가됨 | **설계 차원 해소.** 별도 판정기를 만들거나 직원 scope로 공유 소속을 대체하지 않는 책임 배치가 적합 |
| D0-03 비공개 응답 | design:96~98은 기존 publication 정책을 `_request` 읽기 응답에 적용하고 중첩 참조·raw·내부 증명까지 응답 전체 거부로 명시했다. 정상 ancestry 빈 페이지와 권한 오류도 구분했다 | **부분 해소.** 알려진 private 목록/중첩 참조에 대한 새 정책은 명확하지만, 쓰기 뒤 부수 조회·최종 출력 실패(R1-01), HTTP 오류/오류 변환 소비자(R1-02)의 구체 단언이 남음 |
| D0-04 버전/공개 cursor | design:102가 고수준2022와 raw2026, database/data_source 부모/경로를 분리하고 raw 쓰기 제한·DB 검색 누락의 원인 미확정을 유지했다. design:104와 수락 보완은 최종 tool JSON의 has_more/next_cursor를 명시한다 | **설계 차원 해소.** API 버전 상향이나 raw writable 완화 없이 검증 가능. 원래 raw의 data 포장도 유지해야 하며 모든 응답을 고수준 형태로 평탄화하지 않음 |
| D0-05 전체 한계 | design:108~110이 setup120초, 도구/증명60초·HTTP100회, 중첩 비초기화, read20/write10, 반복 shared cursor와 단일 JSON/최종 출력 한계를 적었다. 수락 보완에 독립 fake clock·실제 인코딩 경계·소비자별 한계가 추가됨 | **부분 해소.** 종료·예산 계약은 충분히 구체화됐으나 새 제한이 mutation 이후 발생할 때의 상태/출력 단언은 R1-01에 남음. 예산 기능 자체는 미구현·미검증 |

위 해소는 계획의 책임·기대값에 대한 판정이다. 현재 소스의 children 미분류·raw 전용 work_block_scope 등을 제품 수정 완료로 기록하지 않는다.

## R1-01 · P1 차단 · 쓰기 후의 새 읽기/출력 실패에 대한 상태 oracle 부족

**보낼 곳:** 기획설계. **위반/관련 기준:** REQ/AC-HNA-09, AT-HNA-09 쓰기, design:98/108/110. 원인은 실패 계약과 시험 명세의 미완결이며 미작성 후보의 구현 결함 판정이 아니다.

**확인한 코드:**

- `<SOURCE>/lib/hermes_packs/notion/api.py:1680~1696`은 pending journal 후 mutation을 실행하고 inverse를 저장한 뒤 GET 검증을 한다. `verification:1373~1399`는 `NotionError`를 verification.error로 바꾸고, `attachment_count:1940~1966`는 일부 읽기 오류를 None으로 처리한다.
- `change:1728~1749`의 undo capture도 추가 GET를 할 수 있다. 보통 `NotionError`가 바깥으로 나가면 status는 failed가 되고, 아직 unknown pending인 항목은 제거될 수 있다. 모든 지점이 mutation 전 거부와 같은 의미가 아니다.
- `<SOURCE>/lib/hermes_governance/notion_undo.py:35~47`의 page/capture는 생성된 페이지와 자식 상태를 다시 읽는다. `complete:50~57`는 verification.error가 있으면 False지만, 원래 고수준 결과의 ok를 바꾸지는 않는다.
- `<SOURCE>/lib/hermes_packs/notion/operations.py:562~587`은 mutation 응답을 journal에 먼저 남기며 후속 GET 실패 때 result 존재를 근거로 status=unknown, write_performed=true를 반환한다. 이 경로를 일반 “자료 없는 읽기 오류”로 덮으면 반영 상태와 복구 단서를 잃는다.
- 기존 `tests/test_notion.py:696~708`은 고수준 ok=true와 검증 미확정/불일치를 함께 허용한다. `tests/test_notion_api.py:323`은 raw readback 실패를 완료로 보지 않는다. R1의 요구를 단순히 “검증 실패면 모든 ok=false”로 구현하여 기존 쓰기 의미를 바꾸어서는 안 된다.

**남은 실패 시나리오:**

1. 승인된 고수준 create/update/append의 HTTP 쓰기는 성공한다. 그 뒤 GET가 새 private 응답 정책에서 거부되거나 공통 HTTP100회/60초 예산이 소진된다. “mutation 응답 자체에는 적용하지 않는다”는 design:98만으로는 이 GET와 capture/journal 처리까지 보호되지 않는다.
2. raw mutation 결과와 pending/undo 기록이 생긴 뒤, 새 최종 tool 출력 제한에서 거부된다. design:110의 “자료 없는 명시 오류”가 일반 읽기 오류로만 만들어지면 실제 반영 여부·재시도 금지·복구 기록을 전달하지 못한다. 예산 제한의 예외형과 before_mutation 경계에 따라서도 zero-write 주장이 달라질 수 있다.
3. 반대로 error를 정상 빈 목록으로 바꾸거나 검증이 끝났다고 보고하면 과도한 성공 판정이 된다. 검증 미완료와 실제 변경 반영은 구분해야 한다.

**새 관측:** 현재 verification에 예정된 정책 오류와 같은 일반 `NotionError('PRIVATE_WORK_NOTION_REFUSED')`를 가짜 읽기에서 주입했다. verification.error가 남고 `complete=False`였지만 입력한 이미 반영된 쓰기 결과의 ok=true는 바뀌지 않았다. [new-boundary-probe.json](logs/task03d-0-r1/new-boundary-probe.json). mutation·change·journal을 실행한 재현은 아니며 성공 쓰기를 직접 관측했다고 표시하지 않는다. 이 결과는 기존 계약의 구분을 보여 주는 근거다.

**필요한 보완:** 기존 정책을 면제하지 않고, 새 실패 지점을 mutation 전/전송 후 응답 미확정/확인된 mutation 뒤 검증 실패로 나누어 결과·journal·재시도 처리 oracle를 추가한다. 적어도 아래를 후속 격리 수락 시험에 명시한다.

- mutation 전 정책/예산 거부는 실제 전송 0. 전송 뒤에는 근거 없이 mutation_calls=0 또는 안전한 재시도 가능 상태를 만들지 않는다.
- 성공 응답 뒤 private 검증/capture 거부, 예산 소진, 최종 인코딩 초과를 각각 주입하고 실제 fake transport mutation 횟수 1·자동 재전송 없음·기존 pending/inverse/receipt 보존을 확인한다. 검증 완료/undo 가능 상태를 과장하지 않는다.
- 고수준 기존 ok/verification 의미와 raw의 write_performed/status 의미를 구분한다. 공개 출력에서는 금지 자료를 제거하되 안전한 반영 상태와 후속 확인 필요성을 보존한다. 실제로 검증을 끝낸 정상 쓰기·undo의 양성도 유지한다.
- 회복 확인이 안 된 경우 복구 성공을 주장하거나 A/B 범위를 자동 초기화/확대하지 않는다. journal/receipt 같은 기존 원본에서 해결하며 새 장부를 만들지 않는다.

## R1-02 · P1 차단 · HTTP 오류 JSON과 연결 오류 소비자가 빠진 응답 보호 경계

**보낼 곳:** 기획설계. **위반/관련 기준:** REQ/AC-HNA-07/09, AT-HNA-07 오류·09 응답, design:96~98/110. 원인은 응답/오류 경계와 해당 시험 입력의 누락이다.

**코드 근거:** `<SOURCE>/lib/hermes_packs/notion/api.py:204~209`의 정상 JSON 반환과 별도로, `except HTTPError:210~218`은 오류 본문을 `json.load(exc)`로 읽어 message 300자를 `NotionError`에 붙인다. 고수준 handle:778~781과 raw handle을 감싼 api.handle:725~728은 예외 문자열을 공개 오류에 사용한다. 정상 JSON 반환 지점에만 새 검사/크기 제한을 놓으면 이 분기는 지나지 않는다.

**새 실패 관측:** 가짜 HTTP403의 message에 publication DB에 등록된 private UUID와 가짜 제목 표식을 넣었다. 현재 `_request` 예외에 두 값이 그대로 포함됐다. 같은 JSON을 기존 notion_problem에 직접 넣으면 PRIVATE_WORK_NOTION_REFUSED였다. fake HTTP 호출 1회이며 실계정 요청은 없다. [new-boundary-probe.json](logs/task03d-0-r1/new-boundary-probe.json)의 httpErrorBoundary.

이는 실제 Notion이 해당 문구를 보냈다는 주장이 아니다. 성공 목록에만 private fixture를 넣는 시험이 오류 경로의 유출을 놓친다는 코드 근거다. v2.1의 원문 오류/자료 비노출 목표는 적합하지만 “JSON 응답 반환 경계”와 현재 수락 보완만으로 성공·HTTP 오류 두 소비자를 구체적으로 포괄하지 못했다.

**연결 소비자도 확인 필요:** `<SOURCE>/lib/hermes_facility/app_connect.py:682~687,762~769`는 Notion scopes 오류를 synology처럼 안내하지 않고, `PRIVATE_WORK_NOTION_REFUSED`를 포함한 미등록 ValueError/기타 예외를 CONNECTIONS_READ_FAILED로 일반화한다. 자료 누출을 막는 일반 오류라는 점은 유효하지만, design:98의 “UI/도구는 권한 오류로 표시”까지 시험하려면 setup→connect→gate의 안전한 오류 분류/표시를 관측해야 한다. 이를 정상 SCOPE_EMPTY 또는 부분 목록으로 바꾸는 보완은 허용되지 않는다.

**필요한 보완:** 읽기 요청의 HTTP 오류 본문과 정책 DB/JSON 처리 실패도 비노출·유한 읽기 경계에 포함한다. 서버 message를 공개 오류/로그로 전달하는 대신 허용된 일반 오류·상태만 남기고, R1-01의 mutation 결과 의미는 보존한다. 고수준2022/raw2026 각각 HTTP 오류 JSON 안의 private 참조·큰 오류 본문·비정상 JSON을 시험하고, 정확한 fake status/오류 유형은 내부 관측에서 대조하되 공개 원문은 요구하지 않는다. setup 연결 오류와 도구 오류가 권한 거부를 정상 빈 페이지/성공으로 바꾸지 않는 최종 소비자 단언을 추가한다. 새로운 개인자료 판정표나 새 API 버전은 필요하지 않다.

## 예산·cursor·정상 빈 페이지의 검토

추가 지적을 반복하지 않는 범위에서 다음 계약은 수락할 수 있다. 다만 후보 구현 시 실제 공개 출력과 물리 HTTP 대역에서 검증해야 하며, 현재 통과 결과는 아니다.

| 경계 | 현재 v2.1 판정과 거짓 통과/실패 방지 |
|---|---|
| 중첩 예산 초기화 | design:108이 최상위 호출 예산의 하위/조상/공유/raw 재사용을 명시했다. 각 helper 호출이 아니라 실제 opener 전송을 독립 계수해야 한다. unbound 조상 조회가 예산을 초기화/면제하지 않아야 한다. 허용된 100번째와 거부되는 101번째, 남은 시간 0일 때 전송 0을 구분하면 적합 |
| 실행/승인 소비자 | 등록 handler 안의 증명뿐 아니라 같은 도구 호출에서 pre-tool guard/미들웨어가 만드는 HTTP도 인계의 전체 범위에 포함해 관측한다. 서로 별도 호출로 예산을 다시 주거나 fake 시계만 초기화하면 거짓 통과다. 별도 사용자 도구 호출은 새 예산인 점과 구분한다 |
| 시간과 출력 | 각 요청의 남은 시간 timeout만 검사하지 않고 응답 읽기·정책/JSON 처리·최종 포장 시점까지 총 예산을 관측한다. 한도 초과의 안전한 오류를 만드는 경로도 충분히 작은 고정 출력이어야 한다. 실제 caller가 더 짧으면 handoff대로 보고한다. mutation 후의 오류 의미는 R1-01 처분 필요 |
| 원시/최종 바이트 | 단일 읽기 JSON 1,000,000바이트 이하와 최종 tool/connect 1,000,000 미만은 서로 다른 기준이다. 최종 999,999/1,000,000은 포장·UTF-8·한글 escaping을 포함한 실제 bytes로 고정한다. 옵션 문자 수만 세면 거짓 통과, CLI가 허용하는 정확한 1,000,000을 UI도 허용한다고 보면 거짓 실패/통과가 섞임 |
| 정상 범위 밖 검색 | 정상 응답에서 현재 조상을 끝까지 증명해 밖으로 판명된 항목만 제외한다. private/접근 오류와 달리 results=[]/has_more=true/next_cursor 유지가 맞다. 마지막 페이지의 false/null도 최종 도구 JSON에서 검사한다 |
| 증명 불가 | HTTP403/404, publication 거부, 순환·깊이 초과·비정상 부모·비정상 cursor를 단순 member=False/정상 빈 목록으로 뭉개면 안 된다. design v2:69의 명시 거부와 v2.1:98/104를 유지해야 한다. 조회 오류를 모두 빈 목록으로 바꾸는 변이도 음성 단언으로 검출한다 |
| 의도된 전체 거부 | known private가 섞인 경우 허용 행도 반환하지 않는 새 명세는 의도된 실패다. 바깥 범위 항목을 먼저 필터해서 private 검사를 피하거나 일반 권한 오류에 cursor만 남기면 거짓 통과다. 단순 integration/search 누락을 private 증거라고 추정하지 않는다 |
| 두 버전/기존 선택 | 2022 database와 raw2026 data_source fixture를 분리하고 header/path를 고정한다. raw data envelope·writable 제한, 저장 leaf ID/value·취소·재선택과 A/공유 슬롯 보존을 유지한다. 옛 root-only 단언은 승인된 새 AC의 별도 시험으로만 교체한다 |

## 설계 적합성과 시험 독립성 별도 판정

기존 team-kit 시설·중앙 contracts·app_scope·work_scope/publication DB에 각각 책임을 둔 v2.1의 배치는 적합하다. 새 권한 원본/캐시나 계정·직원을 만들 필요가 없다. 응답 전체 거부를 명시한 덕분에 허용 행만 임의로 골라 내는 별도 정책도 피했다. DB 버전과 공개 pagination 계약, 중첩 예산의 근거 없는 리셋 금지도 적합하다.

실패/복구 책임은 **부분 적합**이다. 읽기 오류/출력 한계와 기존 mutation·검증·undo 경계를 접합하는 R1-01, 정상 HTTP와 오류 HTTP의 두 반환 경계를 잇는 R1-02가 남는다. 기존 API를 고치지 않았다는 이유로 이 새 소비자 영향을 후속 구현자 판단에만 넘겨서는 안 된다.

수락 보완은 고정 publication/parent graph, 실제 등록 경로, 정상/거부 쌍과 분류/guard/응답 검사 제거 변이를 요구해 이전보다 강해졌다. 아직 시험 코드가 없어 기대값 독립성이 구현됐다고 판정할 수 없다. 새 실패 주입 위치와 상태 oracle도 production classifier/guard 결과를 예상값으로 다시 쓰지 말고, fake HTTP 실제 mutation 횟수·원본 journal/receipt의 전후 상태·공개 출력으로 독립 관측해야 한다. 정상 쓰기 하나만 통과하거나 기존 write 전체를 거부해서 mutation0 음성만 통과하는 구현도 수락하지 않는다.

후속 운영 복구는 별도 승인 인계다. 새 상위/DB 저장값을 옛 pages-only 코드가 오해하는 위험과 A/B 값 자동 복원 금지는 기존 design:78을 유지한다. 이번 검토에서 실행기나 복구 절차를 새로 구현하지 않았다.

## 실행·보존·반환

| 명령(논리 경로) | 실제 종료 | 관측 근거 |
|---|---|---|
| `python3 -B logs/task03d-0-r1/audit.py <SOURCE> <WORKTREE>` | 0 | 기준20파일 일치·검토26파일 해시·산출물256개·archive13+3 보존 기준. [audit-run.json](logs/task03d-0-r1/audit-run.json), [stdout](logs/task03d-0-r1/audit.stdout.log), [stderr](logs/task03d-0-r1/audit.stderr.log) |
| `python3 -B logs/task03d-0-r1/new-boundary-probe.py <SOURCE>` | 0 | 현재 HTTP 오류의 private 표식 노출과 verification/complete의 구분 관측. [run](logs/task03d-0-r1/new-boundary-probe-run.json), [stdout](logs/task03d-0-r1/new-boundary-probe.stdout.log), [stderr](logs/task03d-0-r1/new-boundary-probe.stderr.log) |
| `git diff --exit-code`, `git status --porcelain`, `git rev-parse HEAD` | 각각 0 | 지정 worktree의 diff/status 비어 있음, 지정 HEAD 일치. [baseline.json](logs/task03d-0-r1/baseline.json)의 git |

탐색 PASS는 기존 소비자 동작의 제한 관측에 성공했다는 의미다. v2.1 제품 통과·실제 mutation 성공·보호 결함의 실계정 재현이 아니다. 제품/수락 시험/설계/verdict 원본, 운영·계정·비밀·재시작·sync·커밋·푸시는 모두 변경/실행하지 않았다. 과거 동일 시험을 반복하지 않았다. 최종 문서·증거 보존 검사 결과는 `logs/task03d-0-r1/final-check.json`에 남긴다.

계획 담당에게 R1-01/02의 구체 실패 계약·시험 처분을 반환한다. AT-HNA-07~10 실행·실제 연결/읽기와 전체 최종 독립 검토는 미충족으로 유지한다. 이 보고는 공식 verdict를 대신 갱신하거나 TASK-03D-1을 승인하지 않는다.
