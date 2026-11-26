## 체크포인트 45 — 개발 main 표시 최적화 통합

사용자가 서버 전체 집계를 기준으로 통합하도록 선택했다. 개발 커밋 `9db74fa4b0537c965b8a80fa82e19a68fa8ce906`에 달력 최적화까지 포함된 main `2861fcd74cfca44d0a3b72bdfee7434b7426c076`을 병합한 결과는 `694527e2ceeb378556a338deeef96e2769413799`다. 두 부모를 보존했고 배정 worktree는 clean이다.

홈 순서는 서버 threadOrder, 읽음·질문·알림·스레드 상태는 서버 context의 집계를 사용한다. 표시 계층은 로딩한 본문·날짜·달력 결과와 동기 렌더 범위의 사이드바를 재사용한다. summary/context 또는 회원 상태가 바뀌면 렌더 범위를 무효화한다. 표시 본문 캐시는 history 렌더 종료 시 표시 대상에서 빠진 항목을 제거한다. 측정 캐시는 본문을 약하게 참조한다. 입력 갱신·선택 표시·구 앱 참조 경로를 함께 통합했고 현재 표시 계약을 docs/spec/current/hejo-performance.md에 반영했다.

설계 적합성(4.2) 자체 점검: 인증된 페이지에서 실제 본문 1개/전체 unread 2개인 상태로 홈·사이드바·알림·스레드 판정을 읽어 로컬 전체 계산 0회를 확인했다. 참조 구성은 기존 HP-01~03의 계산·통지 검사를 유지한다. 제품 AppMain·참조 시험·transport·현재 계약 진단 빌드 성공. 실제 앱 경로 32개, 구 앱·캐시 계약 5개, 작은 AppKit 기능 묶음 10개 통과. 최종 Python 서버·수락 시험은 460개 통과(기존 경고 2개). [검증 기록](evidence/task04-main-integration/checks.json).

TASK-05 기획 재검토: 이전 기준 runner는 WS만 계수하고 timeout이면 단계별 기록을 반환하지 않는다. 제품의 인증 HTTP 초기 응답과 스크롤 요청을 포함하는 별도 계측이 필요하다. 기존 load.json을 보존하며, 재개 전 작은 fixture로 요청별 HTTP/WS 바이트와 head, 최초 화면·입력·스크롤 시각, 외부 감독의 중간 결과 저장 및 강제 종료 뒤 자식 정리를 검증한다. 부하 실행·운영 설치에는 별도 인계가 필요하다. 실측·맥북 관측·독립 검토·푸시가 남아 전체 판정은 부분 완료다.

---

## 체크포인트 44 — 첨부 호환 수정과 기준 브랜치 통합 판단

대상 `9db74fa4b0537c965b8a80fa82e19a68fa8ce906`. 서버 전체 회귀가 시각 없는 기존 등록 첨부의 다운로드에서 KeyError를 검출했다. 등록 확인과 다운로드는 유지하고 시각이 필요한 메타데이터 요청에는 404를 반환한다. 개별 삭제 후 접근 거절과 정리를 기존 시험에서 함께 확인했다.

격리 서버 회귀 163개, 게이트 수락 34개, 실제 앱 경로 32개, 원본 앱·캐시 계약 5개 통과. 17사건 journal의 최종 replay 프레임과 적용 head를 일치시켜 동결 관측 30개의 집계·읽음·알림·검색·정렬 비교가 통과했다. 단체방 사장 글을 포함한 서울 시각 전체 복사도 구 앱과 일치했다. context 2MiB, query 64KiB, UTF-8 검색 4096바이트와 응답 512KiB에서 경계값과 1바이트 초과를 시험했다. 응답 크기는 실제 HTTP의 결과 직렬화 직전에 고정값을 주입했다. 오류 응답 필드·fixture 원본 기록 재구성 전후 바이트도 확인했다. [검증 기록](evidence/task04-final-boundaries/checks.json).

설계 적합성(4.2)은 배정 브랜치의 제한 조회·원본 보존에 대해 자체 점검했다. 전체 판정은 부분 완료다. 개발 main `9bf18368873135c79ab0b9763da365f7ead5dd33`과의 가상 병합은 9개 파일에서 충돌했다. main은 로컬 전체 timeline에서 파생한 홈 정렬·판정·알림의 재사용을 시험하고, history 제품은 서버의 전체 집계와 제한 본문을 소비한다. 두 작업의 시험 의도가 겹치는 지점이므로 사용자 지시에 따라 실제 병합 전에 판단을 요청했다. 제안은 전체 정렬·읽음·알림의 권위는 서버에 유지하고 표시 파생값의 캐시와 무효화·입력 응답성은 통합하는 것이다. 기존 성능 시험의 기대 계산 횟수는 제품/참조 경로를 구분해 재검토한다.

부하 금지와 운영 설치 금지 유지. 맥북 재설치 성능 실측, 독립 최종 검토, 통합본 회귀·현재 명세 및 푸시가 남았다. 공개 이력과의 병합·원격 쓰기는 수행하지 않았다.

---

# HEJO-HISTORY 수락 증거 대응 — 체크포인트 43

기준: [수락 시험 v3](../../../tests/acceptance/HEJO-HISTORY.md), [인계](handoff.md), [소비자 감사](consumer-audit.md). 이 표는 기존 시험의 범위를 대조한 자체 점검이며 수락 조건 변경이나 독립 최종 검증이 아니다. 통과 개수는 전체 AC 충족을 뜻하지 않는다.

| 조건 | 실제 근거 | 확인 범위와 남은 조건 |
|---|---|---|
| AT-HH-00 동결 기준 | evidence/task01/semantic.json, evidence/task01-r1/comparison.json | 30 snapshot 고정 및 재현 비교. 원본 hash 유지. load.json 최초 timeout/나머지 미실행 유지 |
| AT-HH-01 초기 제한 수신 | gate/tests/history_transport_app.py의 partial_history_transport/controller_bootstrap, test_history_index.py의 page_50_then_1 | 작은 실제 HTTP/WS→앱 경로, 본문과 집계 분리 확인. 두 과거 규모 전송량·10초 무동작·성능 예산 전체 수락은 미확인. 부하 재실행 금지 |
| AT-HH-02 추가 페이지/anchor/복사 | controller_explicit_root_and_older_page, restores_evicted_body_without_resetting_cursor, copy_revision_change_preserves_clipboard; task04-view-restore/root-only 증거 | 작은 View 상하 왕복·root-only·context/revision/content 조각·copy 실패 보존 확인. 실제 하드웨어 스크롤/전체 RSS나 모든 복사 형식 oracle 비교로 확대하지 않음 |
| AT-HH-03 live/receipt | test_history_transport.py, live_edit_invalidates_disk_body, receipt_after_lost_ack_and_duplicate_ack, receipt_missing_and_deleted_boundaries | head 이후 live·구 revision 방어·재접속·중복 ACK·not_found/deleted 기능 시험. 모든 TTL/queue overflow 조합의 앱 실험을 포괄하지 않음 |
| AT-HH-04 캐시/호환 | swift_unsupported_server_never_opens_websocket, live_edit_invalidates_disk_body, task04-legacy-isolation/model-retirement, MemberStateTests | legacy 원형 보존·false init 거절·구 서버 preflight 차단·새 캐시 무효화 및 이관 회귀. 체크포인트 43에서 body/manifest 실제 쓰기 오류, batch 게시 전 프로세스 종료, 실제 LocalStore 서버/회원 namespace 전환을 확인했다. OS 전원 손실·disk-full·모든 내부 원자 쓰기 단계는 모사하지 않음 |
| AT-HH-05 의미/회원/알림 | task03-transport-final/oracle.json; controller_read_plan_pages_fail_without_partial_writes; notice_second_page_failure_does_not_publish_partial_drawer; island_questions_are_complete_without_loading_bodies | oracle은 최종 index의 11개 관측에서 집계/assessment/unread/bell/notices/home/group/sidebar 검색 비교. 모든 30 prefix를 직접 비교한 것이 아님. 체크포인트 43에서 구 앱 원본으로 읽음 명령 15경우의 read/thread/bell 키와 값을 직접 비교했다. 모든 확인/음소거/24h 전이 조합은 포괄하지 않음 |
| AT-HH-06 인증/크기/원본 | test_history_index.py, test_history_transport.py; unloaded_attachment_uses_server_registration_not_legacy_cache, attachment_inflight_generation_rejection, upload_access_change_discards_staged_result | session/context/cursor·첨부 폐기 기능 시험. 모든 명시 크기 한계·거절 응답 비반사·원본 journal hash는 체크포인트 43의 복사 조회 전후 불변을 확인했다. 모든 명시 크기/오류 조건에 대한 대응은 추가 근거 필요 |
| AT-HH-07 맥북 | 없음 | 운영 인계 전 미실행. 설치 금지 유지 |
| AT-HH-08 서버 의미 이관 | history_query_oracle.py, history_search_oracle.py; task03-transport-final/oracle.json | oracle의 notCovered를 유지: read-plan-transitions/copy-format/AppKit/performance. locale 검색은 후속 Foundation 비교와 test_history_queries/transport 경계 시험이 담당. 체크포인트 43의 별도 probe가 read_plan 15경우와 인증 copy/finalize의 UTC 직접방 3스레드를 구 앱 출력에 비교했다. 그룹/owner/다른 시간대·30 prefix 관측의 전체 대응은 추가 근거가 필요 |
| AT-HH-09 소비자/이전 경로 | consumer-audit.md, task04-search-retirement/legacy-isolation/model-retirement/consumer-retirement/order-retirement | 제품 legacy cache/replay/전체 집계/검색은 참조 구성과 분리. 이번 View 정렬은 summary만 사용하며 pending은 정렬 뒤 기존 경로에서 추가. 본문 렌더·live 이벤트·URL/modal 캡처를 전체 집계로 잘못 세지 않는다. 모든 기존 서버 회귀 및 독립 최종 소비자 검토는 아직 미완료 |

## 체크포인트 43 추가 근거와 남은 실행 순서

새 진단 및 원본 출력: [체크포인트 43](evidence/task04-contract-probe/checks.json). 원래 oracle과 동결 파일은 변경하지 않았다. 새 probe는 별도 시각 조건의 fixture이며 동결 30개 관측 전체 통과를 뜻하지 않는다.

1. read_plan/복사 비교 및 캐시 쓰기 실패·batch 중단·실제 서버/회원 전환의 작은 진단은 위 범위에서 완료했다. 같은 검사를 반복하지 않는다.
2. 기존 시험과 남은 명시 크기·거절 응답 비반사·원본 보존 조건을 함수/입력별로 대조해, 빠진 작은 고장 경계만 보완한다. copy의 group/owner/다른 시간대 등 형식 비교가 필요하면 원본 앱 진단을 확장한다.
3. 검증하지 않은 30 prefix/시각 상태 조합을 새 서버 결과에서 역산해 기대값으로 만들지 않는다. 비교 가능한 관측과 source head를 먼저 대응한다.
4. 부하·실제 맥북·독립 검토·현재 명세·원격 반영은 별도 게이트다. 이 문서는 부하 재실행·설치·푸시를 허가하지 않는다.
