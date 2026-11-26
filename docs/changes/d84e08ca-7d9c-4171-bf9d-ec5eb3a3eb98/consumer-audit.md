## 체크포인트 45 — 개발 main 표시 최적화 통합

사용자가 서버 전체 집계를 기준으로 통합하도록 선택했다. 개발 커밋 `9db74fa4b0537c965b8a80fa82e19a68fa8ce906`에 달력 최적화까지 포함된 main `2861fcd74cfca44d0a3b72bdfee7434b7426c076`을 병합한 결과는 `694527e2ceeb378556a338deeef96e2769413799`다. 두 부모를 보존했고 배정 worktree는 clean이다.

홈 순서는 서버 threadOrder, 읽음·질문·알림·스레드 상태는 서버 context의 집계를 사용한다. 표시 계층은 로딩한 본문·날짜·달력 결과와 동기 렌더 범위의 사이드바를 재사용한다. summary/context 또는 회원 상태가 바뀌면 렌더 범위를 무효화한다. 표시 본문 캐시는 history 렌더 종료 시 표시 대상에서 빠진 항목을 제거한다. 측정 캐시는 본문을 약하게 참조한다. 입력 갱신·선택 표시·구 앱 참조 경로를 함께 통합했고 현재 표시 계약을 docs/spec/current/hejo-performance.md에 반영했다.

설계 적합성(4.2) 자체 점검: 인증된 페이지에서 실제 본문 1개/전체 unread 2개인 상태로 홈·사이드바·알림·스레드 판정을 읽어 로컬 전체 계산 0회를 확인했다. 참조 구성은 기존 HP-01~03의 계산·통지 검사를 유지한다. 제품 AppMain·참조 시험·transport·현재 계약 진단 빌드 성공. 실제 앱 경로 32개, 구 앱·캐시 계약 5개, 작은 AppKit 기능 묶음 10개 통과. 최종 Python 서버·수락 시험은 460개 통과(기존 경고 2개). [검증 기록](evidence/task04-main-integration/checks.json).

TASK-05 기획 재검토: 이전 기준 runner는 WS만 계수하고 timeout이면 단계별 기록을 반환하지 않는다. 제품의 인증 HTTP 초기 응답과 스크롤 요청을 포함하는 별도 계측이 필요하다. 기존 load.json을 보존하며, 재개 전 작은 fixture로 요청별 HTTP/WS 바이트와 head, 최초 화면·입력·스크롤 시각, 외부 감독의 중간 결과 저장 및 강제 종료 뒤 자식 정리를 검증한다. 부하 실행·운영 설치에는 별도 인계가 필요하다. 실측·맥북 관측·독립 검토·푸시가 남아 전체 판정은 부분 완료다.

---

# 소비자 감사 — 체크포인트 43

현재 구현 변경본 기준. 검색 결과 전체는 evidence/task04-file-lifecycle/consumer-references.log. 이 문서는 활성화 전 수정 목록이며 전체 소비자 수락 선언이 아니다.

| ID | 실제 경로 | 판단·후속 수정 |
|---|---|---|
| A1 | ConversationController.sendBubbleReply | 기존 스레드 전송은 인증 resolve(limit:1), session/context/live 검사를 사용하도록 수정. 미로딩 1:1 bubble 전송 시험 통과. 단체방 controlRecipient·working·interruptions는 서버 activity로 전환. 미로딩 단체방 bubble와 /stop이 마지막 직원 beta를 선택하는 실제 경로 시험 통과. |
| A2 | ConversationController.transmit/saveFailure/retry 및 compose 흐름 | history newPost는 명시적 새 작성 대상 생성으로 결정하고 실패에도 보존한다. 미로딩 답장 실패·복원·동일 스레드 재시도·새 글 별도 스레드 시험 통과. timeline 기반 의도로 되돌린 mutation이 실패함. 전체 UI compose 소비자 회귀는 미실행. |
| A3 | ConversationController.openAttachmentLink | 인증 metadata 조회와 기존 download/HEAD로 전환. 본문 수 불변·직원 불일치·삭제 후 거절·실제 링크 open 시험 통과. 공개 계약 schemas/files.md. |
| A4 | Model eviction metadata·Coordinator 인증 restore·View loadOlder | 삭제와 구분되는 퇴거 기록, context/revision 검증, pinned root/중간 구간 복원 구현. Coordinator content 대기 취소·새 pin·두 왕복 새 퇴거 복원 검증(cp28). View 하단 after 복원과 긴 네 글의 두 상하 왕복 새 퇴거/복원 통합 통과(cp34). resident 답글이 전혀 없는 root-only 하단 복원 및 단일 ID 조회 시험 통과(cp35). 최초 전체 view-long timeout 원인은 미확정, 단독/최종 전체 재실행 통과. |
| A5 | NativeThreadCard/List·ConversationView·Pictures | weak 측정 캐시·실제 셀/callback 해제(cp30), 지연 UTF-16 예산(cp31), 512px 미리보기·16MiB/128개 캐시·표시 weak 보유 관측(cp32). 이미지 View/인증 다운로드·방 전환 재사용·삭제 폐기 통합 확인(cp33). 활성 타일 다수인 단일 카드와 AppKit 내부 사본/전체 렌더 상한은 미검증. |
| A6 | ConversationView/Controller 비동기 명령·표시 callback | 확인한 Task의 전체 message/thread 캡처를 명령 메타데이터로 전환(cp29). 초안은 기존 별도 저장, modal은 URL/메타데이터. 동기 callback은 실제 셀 제거 뒤 해제 검증(cp30). 모든 heap 객체 수명 검증으로 확대하지 않는다. |
| A7 | GateHTTP history-files | 권한 generation 물리 폐기, 유휴 100MiB/128개 및 읽기 pin, 정지 tick 정리 구현(cp25~27). 실제 HEAD 지연/취소·byte/개수 경계·재접속·Downloads 보존 시험 통과. AppKit 이미지 메모리는 A5의 별도 책임. |

업로드 거절 후 서버 임시 파일은 기존 gate/files.py cleanup과 RETENTION_SECONDS(24시간)의 책임이다. 이번 시험은 늦은 업로드 결과 거절·미전송을 검증했으며 24시간 만료 실행은 재현하지 않았다. 원본 등록 첨부를 임의 제거하지 않는다.

체크포인트 19에서 controlRecipient/working/interruptions 및 미로딩 첨부 링크를 전환했다. 전체 소비자 최종 감사와 A4–A7은 계속 필요하다.

체크포인트 20: 기본 스크롤 AT91이 하단 거리 유지 단정에서 실패했다. 기준 ec2771c 소스로 만든 대조 바이너리도 동일 실패(각 종료 1). history stable anchor와 legacy 하단 거리 유지의 적용 범위를 A4에서 정리하고 관련 회귀를 해소한다. 기대값은 변경하지 않았다.

체크포인트 21: AT91 실패는 historyMode에만 메시지 anchor 유지를 적용하여 해소했다. 기존 legacy 기대값 불변, history 내용 증가/앞 페이지 삽입의 <1 point 위치 시험 추가·통과. A4 퇴거 구간 재조회는 미완료다. A5 측정 캐시 strong mutation은 measurement_retains_body(종료 133)로 실패하여 검출 확인. 실제 셀 재활용/활성 렌더 상한·A6 실행 중 capture·A7은 남았다.

체크포인트 22: A4 퇴거 ID/key/seq 메타데이터와 인증 resolve 복원을 연결했다. cursor/complete를 유지하고 root pin·읽음·중복 요청 1회·실제 thread 삭제를 네 글 fixture로 검증했다. 상단 스크롤 및 명시 복원 UI는 연결했으나 반복 UI 통합, 취소/편집 경합, mutation은 후속 검증한다. A5/A6/A7은 그대로 남는다.

체크포인트 23: 복원 resolve 응답 지연 중 실제 edit와 회원 상태/context 변경 시험 통과. stale body 거절·retry 최신 본문을 확인했다. operation/pin ID 일치 조건으로 이전 작업 cleanup을 제한했다. content 조각 대기/새 pin 중첩과 mutation·반복 UI 복원 및 A5/A6/A7은 남는다.

체크포인트 24: 합성 AppKit wheel event→실제 View→인증 resolve로 두 퇴거 본문 복원·root offset·커서와 조회 2회를 검증했다. View 복원 호출 제거 mutation에서 View 변형만 실패, 직접 호출 3개 통과. 짧은 fixture의 상단 dispatch이며 긴 문서 이동/새 퇴거 반복·content pin 중첩·A5/A6/A7은 여전히 미완료다.

체크포인트 25: A4 root-only viewport에서 보유 답글 최저 seq를 이전 복원 기준으로 사용해 최신 퇴거 답글 재선택을 방지했다. 긴 네 글의 실제 viewport 이동·연속 과거 복원·anchor/cursor 및 해당 mutation 검증 통과. A7 pause 중 기존 timer의 캐시 정리를 실행하고 연결 종료/Downloads 보존/재접속을 검증했다. 첨부 총량·파일 pin, 모든 왕복 퇴거 cycle·content pin 중첩 및 A5/A6은 남는다.

체크포인트 26: A7 GateHTTP의 유휴 첨부 100MiB/128개 정리와 active-reader pin을 구현했다. 두 7바이트 첨부의 실제 HEAD 지연으로 byte 초과/유휴 퇴거/pin 해제/Downloads 보존 및 pin 무시 mutation 검증 통과. 개수 경계·pin 취소 고장 주입은 별도 미검증. A6 첨부 열기 callback은 메시지 전체 대신 작성자·날짜 캡처로 축소. A4 content pin 중첩·왕복 cycle, A5 및 나머지 A6 감사는 남는다.

체크포인트 27: A7 파일 개수 129→128 경계, 실제 HEAD 대기 중 취소 후 pin 해제·Downloads 미게시·후속 다운로드를 검증했다. 작은 실제 경로 27개 통과, count=129 mutation은 file_count_boundary로 실패. A4 content pin 중첩/왕복 cycle, A5 활성 렌더/셀 재활용, A6 남은 메시지 캡처 감사는 미완료. 제품 활성화는 아직 하지 않았다. 증거 evidence/task04-attachment-cancel/checks.json.

체크포인트 28: A4 실제 content 응답 두 개 대기/context 취소/새 pin 보존과 여러 조각 조립·두 왕복 새 퇴거 복원을 검증했다. 관련 시험 6개 통과. 반복은 Coordinator 경로이며 실제 View 왕복 전체 검증과 같지 않다. 이전 catch의 실행 순서를 강제하는 mutation은 미실행. A5 활성 렌더·셀 재활용과 A6 비동기 capture를 우선 마무리한다. 증거 evidence/task04-content-cycles/checks.json.

체크포인트 29: A6 버튼/체크리스트/스레드 제어/첨부 링크 Task를 명령 메타데이터 캡처로 전환했다. click 내부 API와 모든 호출부를 함께 교체했고 공개 계약 불변. 기본·별도 빌드, conversation/thread fixture, history 28개 시험 통과. 동기 표시 callback 수명과 A5 활성 렌더 예산/실제 셀 재활용은 최종 감사 필요. 증거 evidence/task04-async-captures/checks.json.

체크포인트 30: A5/A6 실제 AppKit 셀을 시험에서 계속 보유한 상태로 스크롤/목록 제거 시 value·callback weak token 해제를 검증했다. didRemove releaseContent 제거 mutation이 recycled_callback_retained로 실패했다. 활성 렌더 byte 예산과 이미지/TextKit 사본 전체 계측은 여전히 미완료이며 참조 해제 증거와 구분한다. 증거 evidence/task04-real-cell-lifetime/checks.json.

체크포인트 31: 지연 표시의 UTF-16 텍스트 예산 10MiB 적용·초과 관측, 공유 객체 중복 제거 및 해제 시험 통과. 예산 조건 제거 mutation 기대 실패. 이는 전체 렌더/RSS 상한이 아니다. 이미지 decode/byte 캐시·활성 사본과 전체 View 반복 왕복은 미완료. A4 Coordinator 왕복과 View 두 번 복원 증거는 구분한다. evidence/task04-render-text-budget/checks.json.

체크포인트 32: 첨부 미리보기 512px decode·16MiB/128개 cache 및 표시 weak 보유/해제 검증. View accessory 생성 시점으로 요청을 옮기고 이미지 캡처 제거. byte 제한 제거 mutation 기대 실패. 로컬 PNG 경로와 인증 HTTP→View 통합은 구분하며 후자는 남음. evidence/task04-image-budget/checks.json.

체크포인트 33: 실제 PNG 두 개의 인증 GET→View 표시·방 전환 이미지 재사용·서버 삭제 후 해제 통과. GET 두 번 유지. 캐시 폐기 제거 mutation은 삭제 후 15초 timeout으로 실패(특정 Swift 오류는 미확인). A4 현재 onOlder/before 경로와 명시 복원 버튼만 있으며 반대 방향의 물리적 View 복원 통합은 별도 필요. evidence/task04-image-view/checks.json.

체크포인트 34: onNewer→after 기반 가장 가까운 퇴거 ID→기존 인증 restore 연결. 실제 창/합성 wheel 두 왕복과 총 6 ID 조회 검증. 초기 즉시 anchor 검사 경합은 같은 오차 조건의 비동기 완료 대기로 바로잡고 초기 실패 로그를 보존했다. 하단 callback 제거 최종 mutation은 왕복 진입 후 timeout으로 실패. root-only 하단 및 활성 렌더 예외 최종 감사 필요. evidence/task04-view-roundtrip/checks.json.

체크포인트 35: 단일 펼친 카드는 layout.placed 전체의 TextKit/accessory를 생성한다. 이미지 캐시 16MiB/텍스트 지연 10MiB를 활성 카드 전체나 RSS 상한으로 주장하지 않는다. 기존 단일 표시/pin 예외의 수락 판단과 전체 소비자/활성화 감사는 남았다. evidence/task04-root-only/checks.json.

## 최종 기능 감사 범위 (체크포인트 36)

`evidence/task04-consumer-final/consumer-references.log`의 AppDelegate/Island/Controller/View 본문·timeline·readIDs 소비자를 현재 분기와 대조했다. 검색은 history 표시 모델/서버 조회를 사용하고 legacy 로컬 검색은 mode guard 뒤에 있다. 전송/재시도/그룹 제어·working은 서버 summary/명시 의도, 알림·펫은 전체 metadata와 인증 상태/원문 resolve를 사용한다. 본문 기반 렌더·강조·체크리스트는 로드된 본문에 대한 표시/편집 판단이며 전체 집계 원본으로 쓰지 않는다.

추가 발견 A8: 카드 분기 버튼의 직원 글 존재, 분기 색상/삭제 표시의 전체 답글 수를 부분 배열에서 계산했다. summary.activity.latestEmployeeTime 및 messageCount로 교체했다. root-owner/직원 본문 전부 퇴거 fixture에서 분기를 유지하며 해당 mutation은 실패한다. 삭제 표시의 선택 조건은 기존 의미를 유지했고 별도 삭제 버튼 UI 경계 시험은 추가하지 않았다.

A5는 설계된 단일 펼친 카드/pin 예외의 **기능 계약 범위에서 수락**한다. cache 상한을 전체 표시 사본/RSS 상한으로 해석하지 않는다. 전체 성능 예산은 TASK-05 미검증이다. A4 View 반복 왕복과 Coordinator 조각 취소/복원은 각각 기존 증거로 유지한다. 최초 view-long timeout의 원인 확정은 하지 않았고 이후 재발 시 단계를 보존하도록 관측을 보완했다.

이 감사는 제품 기본 활성화·legacy 제거·모든 기존 회귀의 완료 판정이 아니다. 다음 변경은 앱 진입점 전환과 실제 대체 경로 정리이며 서버 구 클라이언트 지원/허브 읽음 마이그레이션은 보존한다.

## 직접 구현 체크포인트 37 — 제품 history 진입점 전환

- 기준 `8a877f4c47200aa63a2bc767f8ec30eb520687cc` → `cdf22f9ff2a7104dda0151db607196fec31834f4`. 제품 두 파일·하네스 한 파일 변경, 배정 브랜치 clean.
- AppDelegate의 유일한 제품 LocalStore 생성에서 historyMode:true를 명시한다. 기존 history 초기화는 legacy frames.jsonl을 열거나 replay하지 않고 서버 preflight/session 및 제한 조회를 사용한다. 제품 빌드만 수행했으며 설치·실행·운영 변경은 없다.
- Sidebar 검색 결과 generation이 바뀌어 hit가 없어진 순간에도 resident 원문을 legacy 검색 결과로 표시하거나 선택하지 않도록 차단했다. 실제 서버 검색→anchor 조회로 본문이 존재하는 상태에서 검색 결과만 비운 시험으로 확인했다.
- [증거](evidence/task04-activation/checks.json): 제품 AppMain 포함 빌드 0, 별도 하네스 빌드 0, 작은 실제 경로 32개 통과(29.69초). 이전 View를 사용한 mutation은 stale_search_used_body로 Swift -5/pytest 1. scan·diff 0. 자체 점검이며 독립 검증 아님.
- 남음: LocalStore 기본 false 및 legacy 시험용 초기 cache/replay, View 로컬 전체 검색·Model 전체 집계의 대체 경로 정리. 기존 UI 시험이 이 경로를 사용하므로 기대값을 삭제하거나 시험을 약화하지 않고 인증 history fixture로 전환한 뒤 제거한다. 서버 구 앱 replay·LocalSettings 읽음 이관·rollback용 원본 cache는 보존한다. 기본 활성화는 구현했지만 TASK-04 정리·TASK-05 및 최종 완료는 미완료다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 38 — 로컬 전체 검색 경로 제거

- 기준 `cdf22f9ff2a7104dda0151db607196fec31834f4` → `35b10db1ec86475458f8d204fbfd464aeafd4d4c`, 배정 브랜치 clean. 제품 history 기본 활성화 유지.
- ConversationView의 전체 검색/Sidebar 로컬 messages 검색, 별도 debounce/generation 작업과 WorkspaceResults의 완전한 ConversationMessage 입력·선택 경로를 제거했다. 검색은 HistorySearchState의 인증 HTTP 결과와 snippet 표시, 선택은 인증 anchor resolve만 사용한다. 서버·wire 계약 변경 없음.
- WorkspaceSearch의 Group/words/preview/groups/sidebar는 변경 없이 시험 전용 WorkspaceSearchReference.swift로 이동했다. 제품에는 text highlight/snippet 표시만 남긴다. 기존 독립 의미 oracle과 rollback cache 재로딩 검사는 보존한다. HistoryBaseline.sh는 이동된 oracle을 컴파일 목록에 추가했으며 동결 baseline 증거·바이너리는 재생성하지 않았다.
- AT78 debounce/위아래 선택/Return·anchor/결과 크기 검사를 실제 인증 controller-search fixture로 옮겼다. AT89 실제 NSTableView 검색 행 생성·snippet/화자/방·행 수는 같은 인증 fixture에서 검사한다. 로컬 SidebarTests의 typography/highlight와 Workspace/Scroll 캡처는 명시적 표시 fixture로 유지하며 인증 통합 증거로 세지 않는다. snippet을 본문 Model/cache에 주입하지 않는다.
- [증거](evidence/task04-search-retirement/checks.json): 최종 하네스·기본 시험 빌드 각각 0, 작은 실제 경로 32개 통과(30.25초). 최종 Workspace AT77/78/79·Sidebar AT89·Scroll AT91 각각 0. scan·diff·bash syntax 0, oracle 원문 이동 비교 통과, 동결 semantic 불변. 새 mutation은 미실행. 자체 점검이며 독립 검증 아님.
- 남음: LocalStore/GateClient의 legacy cache/replay 및 Model의 로컬 전체 집계 경로와 해당 시험의 history 전환. 검색 표시의 미사용 본문 adapter/revealSearch 시험 호출도 최종 정리 대상으로 기록한다. 서버 구 앱 replay·읽음 마이그레이션·rollback 원본 자료는 보존한다. TASK-04 전체 완료·TASK-05 수락 아님. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 39 — 앱 legacy cache/replay 제품 빌드 제외

- 기준 `35b10db1ec86475458f8d204fbfd464aeafd4d4c` → `f9117d543094fbf536586a9454793ccd871837a6`, 배정 브랜치 clean. 제품 history 기본 활성화 유지.
- 일반 제품 구성의 LocalStore 기본값을 history로 고정하고 false 초기화를 파일 접근 전에 거절한다. legacy records 로딩·복구·재작성·추가 저장 구현과 GateClient legacy 수신/replay sync, Model 초기 records replay는 참조 시험 구성에서만 컴파일한다. 제품의 records는 빈 조회, append는 명시적 거절이며 hasFile은 false로 남아 있다. 마지막 두 호환 표면과 Model 전체 집계 분기는 후속 정리 대상이다.
- 기존 rollback/의미 비교 시험은 app/scripts/test.sh의 HEJO_LEGACY_REFERENCE로 유지한다. 기존 HEJO_HISTORY_BASELINE/HEJO_THREE_TAP_DIAGNOSTIC도 참조 동작을 보존한다. 제품 build.sh·HistoryTransport에는 이 플래그를 넣지 않았다. 서버 구 앱 replay·MemberState 읽음 이관·rollback 파일과 동결 증거는 불변이다. 참조 모드는 제품 fallback이 아니다.
- 남은 검색 본문 adapter와 revealSearch를 삭제했다. ScrollTests의 강조 검사는 key/id 기반 revealHistorySearch 호출로 옮겼으며 실제 인증 anchor 증거는 HistoryTransport 시험이 담당한다.
- [증거](evidence/task04-legacy-isolation/checks.json): history 하네스/참조 시험 빌드 각각 0, 실제 경로 32개 통과(29.23초), Workspace AT77/78/79·Scroll AT91 각각 0. 기본 LocalStore·false 거절·append 거절·잘못된 legacy 파일 원형 보존을 검사했다. nm/demangle 비교에서 redacting/rewrite/redactThread/sync 함수는 제품 구성 0개, 참조 구성에는 존재한다. scan·diff·shell syntax 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남음: Model/WorkspaceTools 등 로컬 전체 집계 분기를 history 서버 summary/totals/read_plan 경로로 정리하고 필요한 기존 의미 비교를 시험 구성에 보존한다. GateHTTP legacy hasFile/records 소비자와 LocalStore 호환 표면도 함께 없앤다. 전체 기존 회귀·읽음 이관 재실행·TASK-05 미완료. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 40 — 제품 로컬 전체 집계·첨부 cache 표면 제거

- 기준 `f9117d543094fbf536586a9454793ccd871837a6` → `a3b7f4f9acaef66387415b2574649ba2d63195ad`, 배정 브랜치 clean. 제품 history 활성화 유지. 변경 5파일.
- Model의 homeThreads/threads/unread/assessment/bell/originalSeq와 Sidebar 전체 집계는 제품에서 서버 summary/totals를 사용한다. 방 정렬의 latestActivity timestamp와 홈의 기존 latestSeq 의미를 유지했다. 읽음 명령과 notices는 readIntent·서버 noticeRows를 사용한다. 기존 전체 messages 계산은 의미 비교/rollback 참조 빌드에서만 컴파일한다.
- GateHTTP의 legacy records/hasFile 첨부 판정을 참조 구성으로 한정하고 LocalStore 제품 records/append/hasFile 표면을 제거했다. 인증 metadata/download/HEAD 경로는 유지한다. 제품 심볼 0개, 참조 심볼 존재를 각각 확인했다. 서버 구 앱 replay·MemberState 이관·동결 baseline은 변경하지 않았다.
- 실제 경로 최초 묶음/확인 묶음은 각각 31통과·view-cycle second-wheel 시간 초과였다. 단독은 통과했다. 네트워크 복원 완료와 지연 View 표시 완료를 분리하여 첫 본문이 표시된 뒤 두 번째 기준 anchor를 잡도록 하네스를 보완했다. 시간 제한·anchor 허용 오차·요청 수·왕복 횟수는 완화하지 않았다. 최종 묶음 32개 통과(30.30초). 최초 실패 로그는 보존하며 모든 간헐 실패 원인 해소로 확대하지 않는다.
- [증거](evidence/task04-model-retirement/checks.json): 제품 구성 하네스/참조 빌드 0, Workspace·Sidebar·Scroll·review56-existing 0. 후자는 MemberState 읽음 이관 시험을 포함한다. scan·diff·shell 검사 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남음: Controller/AppDelegate 등의 런타임 false 분기(단체방 activity, 첨부 링크, 전송 의도 등)와 기존 참조 UI 시험 소비자를 최종 정리해야 한다. 현재 제품은 false 초기화가 거절되어 이 분기로 진입하지 않지만 전체 legacy 소스 제거 완료로 선언하지 않는다. 전체 기존 회귀 및 TASK-05는 미완료. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 41 — 답장·첨부·화면 legacy 제품 분기 정리

- 기준 `a3b7f4f9acaef66387415b2574649ba2d63195ad` → `4caa8549bbe33d84f3c021eba8f072e850926cbf`, 배정 브랜치 clean. 제품 3파일 변경, 시험·수락 조건 변경 없음. 제품 history 활성화 유지.
- Controller의 controlRecipient/working/employeeReplied는 제품에서 서버 activity를 사용한다. 첨부 링크는 인증 metadata→기존 download/HEAD 경로만 사용한다. BubbleReply·원문 링크·실패 초안 복원·홈 전송 대상·newPost·전송 후 읽음에서 resident timeline으로 존재/신규 여부를 추론하는 경로는 참조 구성으로 한정했다. 전송 재시도·pending receipt·서버 대상 확인 계약은 유지한다.
- AppDelegate는 history Bubble 상태를 항상 전달하고 timeline 존재 fallback을 제거했다. View의 초안 복원은 서버 삭제 메타데이터, 실제 root는 summary rootID, 직원 존재/답글 수는 activity/messageCount, 전체 복사는 copy/finalize를 사용한다. legacy 로컬 추론·부분 복사는 참조 시험 구성에서만 컴파일한다. 서버 구 앱 replay·읽음 이관·rollback 자료는 불변이다.
- [증거](evidence/task04-consumer-retirement/checks.json): 최종 제품 구성 하네스·참조 빌드·AppMain 제품 빌드 0. 실제 경로 32개 통과(31.04초), 서버 history 기능 회귀 32개 통과(0.68초). Composer·notice/read·BubbleReply·Workspace·Scroll·읽음 이관 포함 review56-existing 각각 0. scan·diff 0, 동결 semantic 불변. 빌드 경고는 로그에 보존. 자체 점검이며 독립 검증 아님.
- 최종 감사에서 View newest/selectAutomatic/목록 정렬의 summary 부재 시 timeline fallback이 남아 있음을 확인했다. 제품의 summaries 기반 목록과 pending 표시를 구별하여 후속 정리한다. 본문 표시·실시간 새 답글 이벤트의 resident 소비는 전체 집계와 다르므로 일괄 삭제하지 않는다. TASK-05 성능·맥북 관측·독립 검토·현재 명세 반영/푸시 단계는 미완료다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 42 — View 정렬 정리·수락 증거 감사

- 기준 `4caa8549bbe33d84f3c021eba8f072e850926cbf` → `c8d22fc6d12166903d867f698882d9572b23ff92`, 배정 브랜치 clean. 제품 View 한 파일 변경, 시험·수락 조건 불변. history 활성화 유지.
- newest는 summary의 lastTime/rootSeq만 비교한다. selectAutomatic은 summary rootRole로 답장 대상을 정하고, 방 목록은 summary rootSeq로 정렬한다. timeline fallback은 참조 구성에만 남긴다. pending은 기존 includingPending에서 정렬 뒤 추가하므로 별도 전송 대기 글의 표시 순서를 유지한다.
- [증거](evidence/task04-order-retirement/checks.json): 최종 제품 구성 하네스·참조 시험·AppMain 제품 빌드 각각 0. 작은 실제 경로 32개 통과(29.44초), Composer·Workspace·Scroll 각각 0. scan·diff 0, 동결 semantic 불변. 독립 검증이 아닌 자체 점검이다. 영향 없는 서버/읽음 이관 회귀는 체크포인트 41 결과를 재사용한다.
- [수락 증거 대응](acceptance-evidence.md)을 작성했다. 기존 oracle의 11개 관측을 30개 prefix 전체나 read_plan/copy 직접 비교로 확대할 수 없다. 새 캐시 저장 단계별 중단/쓰기 실패와 namespace 교차, 일부 크기·원본 보존 조건도 수락 근거 보완이 필요하다. 통과 시험 수로 전체 수락을 대신하지 않는다.
- 다음은 코드 정리 반복이 아니라 작은 참조 진단을 통한 read_plan 전이/복사 형식 비교와 캐시 실패 경계 검증이다. 원본 baseline 소스·바이너리·동결 증거는 보존한다. 부하·실제 맥북·독립 최종 검토·현재 명세·푸시 단계는 미완료이며 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 43 — 구 앱 명령 비교·캐시 고장 경계

- 기준 `c8d22fc6d12166903d867f698882d9572b23ff92` → `a6d1b55c766091dd69c826d121dfcbb81dc395bd`, 배정 브랜치 clean. 새 진단 3파일만 추가, 제품·schema·기존 runner와 원래 하네스 불변. `HistoryContractProbe.sh reference`는 기준 `8b873b974d3b4d6df3044f78116b3b4ec79d675f`의 app/Sources를 byte 단위로 추출해 별도 이름의 바이너리로 빌드한다. 현재 제품 진단과 출력 경로를 구분하며 원래 baseline/storage 실행 파일과 동결 semantic/load 기록은 덮어쓰지 않는다.
- 원래 Model/MemberState의 seed/enter/mark_all/thread/notice/all_notices를 직접 실행한 15개 경우와 서버 read_plan의 결과를 read/thread/bell 키 및 0값까지 비교했다. 새 알고리즘으로 기대값을 만들지 않는다. 구 메서드 일부의 기본 Date() 때문에 새 알림 timestamp와 context 시각을 맞췄고, 오래된 질문은 오래된 채 유지했다. 동결 30개 snapshot 전체 비교로 확대하지 않는다. 빈 read_plan mutation은 unread-enter 차이로 검출했다.
- 원래 ThreadTools.copy와 실제 인증 HTTP/WS→HistoryCopy→finalize의 직접방 3개 스레드 문자열이 UTC에서 일치했다. 서버 페이지를 작은 두 항목으로 나누는 시험 대역을 사용해 조각 순서도 거친다. 조회 전후 fixture journal hash 불변을 확인했다. 단체방·사장 글·다른 시간대의 모든 형식까지 새로 검증했다고 주장하지 않는다.
- 현재 HistoryCache에서 실제 파일시스템 오류로 body 쓰기/manifest 게시 실패, invalidation manifest 실패, eviction 뒤 쓰기 실패를 재현했다. batch body가 실제 존재하고 manifest에는 없는 상태에서 `_exit` 후 새 프로세스가 미게시 본문을 제거하고 기존 항목을 유지함을 확인했다. legacy/settings sentinel 불변. 실제 LocalStore 주소 전환→기기 자격/회원 namespace 전환→재시작을 확인했으며 같은 ID의 각 namespace revision이 섞이지 않았다. OS 전원 손실·모든 원자 쓰기 내부 단계·disk-full 전체 모사로 확대하지 않는다.
- [증거](evidence/task04-contract-probe/checks.json): 두 진단 빌드 0, 최종 4시험 통과(1.55초), 기본 플래그 typecheck·scan·AST/bash/diff 0. 기존 제품/기본 시험 바이너리도 체크포인트 42 해시와 같고 baseline/storage probe는 TASK-01 해시와 같다. 제품 무변경으로 전체 회귀는 반복하지 않았다. 자체 점검이며 독립 검증 아님.
- 환경: 기존 Python 매핑이 사라져 첫 실행 127이었다. 새로 설치하지 않고 이미 있는 Python 3.14.7/aiohttp 3.14.3/jsonschema 4.26.0 및 기존 pytest 의존성을 사용했다. 실제 경로 매핑은 비추적 app/.build/history-contract-env.sh, 버전은 environment.json이다. 초기 진단/스크립트 실패와 수정 이유도 checks.json에 보존했다.
- 남음: 수락 표의 명시 크기/거절 응답/원본 보존·부분 의미/형식 비교 범위를 확인해 필요한 작은 시험만 보완한다. 부하·실제 맥북·독립 최종 검토·현재 명세·푸시 게이트는 미완료. 부하 재실행·운영 설치·푸시 금지 유지.

