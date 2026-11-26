# TASK-03D-1 구현·자체 시험 보고

[확인] 승인된 v2/v2.1/v2.2의 격리 후보와 수준2 시험 증거를 제출한다. 제품 7파일·시험 4파일을 지정 worktree의 `.build/task03d-1-local/kit`에서 변경했다. 설치 소스·공유 수집·기획/설계/수락 명세 원본에는 변경이 없다. 자체 시험 결과이며 최종 독립 검토·운영 적용·실제 연결 성공 판정은 아니다.

기준 HEAD는 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`이다. 설치본은 Git HEAD와 별도로 이전 여섯 후보와 제목 delta가 반영된 코드다. 착수 기준과 최종 보존 대조는 [baseline](logs/task03d-1/baseline.json), [최종 감사](logs/task03d-1/evidence-check.json)에 있다. 설치 코드 539파일, 사전 검토 26파일, gate/UI 소비자 4파일이 기준과 일치한다.

최종 [제품 패치](logs/task03d-1/product.patch) SHA-256: `8889f9c89f18721e726634d7dad57acaafdb7d2777f573896f86f75274d6a969`.
[시험 패치](logs/task03d-1/tests.patch) SHA-256: `33d02982e10c91219b7365583494ee87e96e295577e7a8e371480ff460696c85`.
개별 전후 해시·신규 파일 구분은 [candidate-hashes](logs/task03d-1/candidate-hashes.json), 실행 조건은 [재현 안내](logs/task03d-1/reproduce.md)에 있다. 설치본의 정확한 before 기준에 적용하는 패치이며 Git HEAD에 바로 적용하는 패치로 간주하지 않는다.

## 변경과 책임

| 기존 파일 | 구현 내용 |
| --- | --- |
| app_setup.py | 2022 page/DB search의 전체 cursor 순회, 기존 제목 helper, 종류·확인한 부모 관계·동일/빈 제목 구별. UUID value/옵션 ID 유지, 자동 선택 없음. 120초·응답/출력 상한과 부분 실패 거부 |
| app_scope.py | root-only 합성 검색 제거. 원래 검색 인수로 실제 한 페이지 조회 후 현재 부모 증명으로 필터. 정상 빈 페이지의 cursor/has_more 유지. root 재확인·요청 단위 metadata cache·순환/미확인/철회 거부, read20/write10 경계 |
| notion/api.py | children schema/handler/read 분류, raw와 공통 work_block_scope, 읽기 응답 전체 private 검사, 유한 JSON 읽기·HTTPError 본문 폐기. 중첩·preflight/실행 공통 시간/HTTP 예산. 쓰기 후 verification/capture 실패와 journal 보존, batch 중단, 출력 초과 시 안전한 상태 요약 |
| notion/operations.py | raw 목록의 최종 pagination, 기존 receipt에 호출 예산 참조 전달, 확인된 쓰기 뒤 unknown/write_performed 의미와 결과 보존 |
| contracts.py | 기존 notion.read 목록에 children 추가 |
| app_connect.py | private/인증/정책 처리 오류의 안전 분류, 연결 최종 JSON 상한 |
| connection_checks.py | scope 선택 전에 실행되는 Notion 인증 검사에서도 private/정책 처리 실패를 안전한 기존 reason으로 전달 |

새 제품 모듈·권한 원본·설정 키·영구 상태 장부는 만들지 않았다. 예산은 호출 문맥과 기존 메모리 receipt에만 연결하며 journal 형식에 clock/callable을 저장하지 않는다. 미완료 읽기 preflight의 자원 기록은 128건에서 추가 호출을 거부하며 기존 예산을 지워 초기화하지 않는다.

시험은 새 test_hna.py/hna_connections.py와 기존 test_app_scope.py/test_notion.py의 승인된 계약 변경에 한정했다. root-only/POST 미호출 기대값은 실제 검색으로, 서버 message 기대값은 고정 안전 오류로 바꿨다. 범위 밖 거부·쓰기/undo 보호를 제거하거나 skip/xfail로 완화하지 않았다.

## AC별 관측

| 요구/수락 | 실제 실행 경로와 oracle | 결과 |
| --- | --- | --- |
| REQ-HNA-07 / AT-HNA-07 | 실제 setup→CLI parser/run_command→app_connect→gate. 두 번째 search 페이지의 page/DB, 한국어·분리 텍스트·이름 바뀐 title 속성·빈/동일 제목·미확인 부모. 기존 leaf ID 재선택, 새 연결 취소와 A 바이트 보존, 선택 저장/undo | 격리 통과 |
| AT-HNA-07 실패 | 반복 cursor/비정상 목록/중간 HTTP/가짜 deadline/과대 JSON. 부분 목록 저장 없음. private→PERMISSION_REQUIRED, 정책 DB 실패→CONNECTIONS_READ_FAILED, A/저장값 보존 | 격리 통과 |
| REQ-HNA-08 / AT-HNA-08 | 실제 upstream POST query/page_size/cursor, 첫 페이지는 범위 밖 결과만 있어 정상 빈 results+다음 cursor, 두 번째 새 자식 발견. search 누락 상태에서도 children의 빈 중간 페이지·다음 페이지 공개 출력 | 격리 통과 |
| REQ-HNA-09 / AT-HNA-09 | 현재 부모 이동/순환/오류/깊이 실패, root 포함 read20/write10 허용/거부, 실제 등록 AppContext→prehook/미들웨어→handler→scope. grant 철회 재평가 | 격리 통과 |
| 공유/private 보호 | raw/children의 shared 성공과 missing/private/다른 root/철회 거부, shared 반복 cursor 유한 거부. search/query/children/raw 전체 응답 거부, publication 갱신 재평가, 알려진 private 조상의 자식 거부 | 격리 통과 |
| 버전·쓰기 | high-level 2022 database/query와 raw 2026 data_source 헤더/경로, 기존 raw writable 거부. 선택 DB의 derived writable→실제 guard/snapshot→create→undo 양성. 외부 편집/승인·undo 충돌은 관련 기존 회귀로 확인 | 격리 통과 |
| 예산·출력 | 가짜 clock의 60/120초·중첩 HTTP100회, preflight→실행 deadline 유지. raw JSON 1,000,000 허용/1,000,001 거부. 최종 tool/connect JSON 999,999 허용/1,000,000 거부. CLI 소비자 1,000,000 허용/초과 거부 | 격리 통과 |
| R1-01 실패 계약 | mutation 전 예산 실패의 전송0. 전송 후 timeout의 pending/unknown. create/append verification와 실제 capture 읽기에 private/예산 실패 각각 주입, update verification에도 별도 주입. fake mutation1, inverse/receipt 보존, 고수준 ok와 verification.error·app_ready=false 구별. raw 확인 뒤 실패는 unknown/write_performed=true, 전송 미확정은 false 단정 없음 | 격리 통과 |
| R1-01 batch/출력 | verification 실패 뒤 후속 mutation 중단. 고수준/raw 과대 쓰기 결과의 작은 상태 요약·기존 복구 단서·journal 보존. batch 요약에서도 앞선 done/현재 unknown/후속 skipped 구분 | 격리 통과 |
| R1-02 오류 | 2022/raw2026 HTTP403/404/408/503의 읽을 수 없는 가짜 오류 body를 폐기. 원문 message/ID 없음, status/unknown 의미 보존. 정책 DB 오류를 정상 빈 결과로 바꾸지 않음 | 격리 통과 |
| UI/wire 소비자 | ConnectionModels의 `<1,000,000`, GateClient/wire의 1,048,576 한계와 gate 변환의 기존 상한·소비자 해시 | 소스 대조. Swift 실행·실제 websocket 미실행 |
| AT-HNA-06/10 | 실계정 연결·선택·신규 하위 발견/읽기 | 미실행·미충족 유지 |

등록 수집기와 CLI 프로세스 전송은 가짜지만 내부 분류·scope/shared/private·승인/journal/undo와 공개 결과 변환은 실제 코드다. 별도 시험들이 같은 소비자들을 연결하며, 실제 host 프로세스와 socket을 한 번에 통과한 증거로 표시하지 않는다. HTTP 가짜는 고정 객체 그래프/전송 횟수/현재 DB와 저장 파일을 oracle로 사용한다. 보호 함수의 성공 반환을 대역으로 만들지 않았다.

## 실행 증거

아래 명령의 WORKTREE는 지정 worktree를 뜻한다. 로그의 command와 종료 코드를 직접 대조했다.

| 명령 | 실제 결과 | 증거 |
| --- | --- | --- |
| `python3 -B logs/task03d-1/run.py WORKTREE acceptance` | 종료0, 최종 79 passed. 예상 밖 격리 거부0 | [acceptance-12](logs/task03d-1/acceptance-12-run.json), [stdout](logs/task03d-1/acceptance-12-stdout.log) |
| `python3 -B logs/task03d-1/run.py WORKTREE regressions` | 종료0, 최종 474 passed. 연결/setup/registry/scope/분류·high-level/raw·승인·undo 관련 12파일. 예상 밖 격리 거부0 | [regressions-07](logs/task03d-1/regressions-07-run.json), [stdout](logs/task03d-1/regressions-07-stdout.log) |
| `python3 -B logs/task03d-1/mutations.py WORKTREE` | 실행기 종료0, 의도한 결함 11종 모두 pytest 종료1과 해당 단언 실패로 검출. 매번 원본 바이트 복원 | [변이 결과](logs/task03d-1/mutation-results.json) |
| `python3 -B logs/task03d-1/mutations.py WORKTREE output-overwrite` | 최종 batch 요약 보완 뒤 영향받은 출력 변이만 재확인. 실행기 종료0·pytest 종료1·단언3개 검출·복원 | [최종 출력 변이](logs/task03d-1/mutation-output-overwrite-results.json) |
| `python3 -B logs/task03d-1/check-evidence.py WORKTREE` | 최종 종료0. 두 패치 dry-run/apply/reverse 6명령 각각0, 최종 전후 해시 일치 | [감사/명령 원문](logs/task03d-1/evidence-check.json) |

문서·증거의 Python/JSON 구문, 로컬 링크와 지정 개인값 패턴 검사는 `python3 -B logs/task03d-1/check-documents.py` 종료0이었다. [검사 결과](logs/task03d-1/document-check.json)와 [산출물 해시](logs/task03d-1/artifact-hashes.json)를 제출한다. 전체 저장소 개인값 검사로 확대하지 않았다.

변이별 검출 단언 수는 root-only 5, ancestry 제거1, read 분류 제거1, 공통 shared 증명 우회7, 응답 정책 제거8, 쓰기 뒤 zero-write 오판4, inverse 삭제4, app_ready 강제 true8, HTTP body 노출8, 출력 실패 덮기2(최종 보완 뒤3), 중첩 예산 초기화10이다. 수락 시험의 기대값은 변이와 별개로 고정했으며 collection/import 실패를 변이 검출로 세지 않았다. 출력 요약 외 최종 보완과 무관한 변이는 반복하지 않았다.

이전 실패 시도도 로그를 보존했다. acceptance-01은 legacy DB query의 read 분류 누락과 scope 오류 매핑 등 제품 문제 및 대역 누락을 드러냈고 수정했다. acceptance-03/04는 가짜 token·page-as-block 전송/preview 취소 구성 오류, acceptance-08은 기존 high-level preflight의 `1:` 인덱스 접두어를 빠뜨린 기대값 오류였다. regressions-01은 코드 facade/선택 환경 탐색 격리 구성, regressions-02는 업로드의 dir_fd 경로·이전 메시지/검색 기대값·읽기 pagination 적용 위치, regressions-03은 기존 수동 inverse 가용성과 timeout 기대값을 드러냈다. 실제 보호를 약화하지 않고 소비자 계약에 맞춰 수정했다. 후기 runner는 선택 환경 탐지를 차단한 채 정확한 알려진 호출만 예상 거부로 기록한다. 최초 감사 종료1은 archive 키 이름을 잘못 읽은 감사기 오류였고 [실패 기록](logs/task03d-1/evidence-attempt01.json)을 보존했다. 최종 감사는 해당 키만 바로잡아 통과했다.

## 보존·미완료·검토 인계

기존 작업 산출물 275개, 여섯 파일 archive 13개, 제목 archive 3개, 설치 코드 539개와 소비자 4개가 기준 해시 그대로다. 두 최종 시험의 후보 해시도 제출 후보와 일치한다. Git diff/status는 비어 있고 HEAD는 기준과 같다. 공유 수집에는 쓰지 않았으며 미보존 7항목의 sync 차단을 해제하지 않았다.

[미실행] 운영 apply/restore, 실제 계정/API·비밀 조회, 권한 확대, 재시작(0회), sync, 개인자료 정리, 커밋, 푸시. 이번 복구는 격리 후보의 폐기이며 운영 파일을 복구/재적용하지 않는다. AT-HNA-06/10과 실제 화면·host 연결은 후속 수준3 관측이다.

계획 담당은 제출 패치·최종 해시·실제 전송/journal oracle와 변이 증거를 대조해 수락 여부를 판정해야 한다. UI/wire는 위 소스 대조 범위를 넘겨 실행 성공으로 승격하지 않는다. 후보 수락 뒤 운영 적용 delta·기준/archive·복구 범위와 최종 추가 검토를 별도로 확정해야 한다. 본 보고는 독립 검토나 전체 완료 판정을 대신하지 않는다.
