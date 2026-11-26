# 부분 기록 조회 계약 — 목표 v1

상태: TASK-02 확정 제안. 적용된 계약은 아니다. 구현 시 HTTP 계약 원본은 `schemas/hejo-history-v1.json`, WS 협상은 기존 `schemas/hejo-wire-v1.json`에 둔다. 이 문서는 기획 결정·근거이며 구현 이후 schema를 링크한다. REQ/AC는 [spec](spec.md).

## 1. 경계와 협상

기존 loopback/Tailscale·Bearer 인증·폐기 기기 검사를 그대로 적용한다. 조회로 메시지·회원 상태를 쓰지 않는다. 내부 `_meta`·토큰·운영 경로를 응답/로그에 노출하지 않는다.

새 앱은 WebSocket을 열기 전에 `GET /v1/history/capabilities`를 호출한다. 이 경로만 주소 경계 안에서 비인증 허용하며 응답은 `{version:1, mode:"history-v1"}`와 아래 공개 상한뿐이다. 명부/기록/회원 정보는 없다. 404/버전 미지원은 문 업데이트 필요로 표시하고 연결·자동 전체 replay를 시작하지 않는다. 네트워크 오류는 미지원과 구별한다. 인증 수단·기존 자격은 삭제하지 않는다.

지원 확인 뒤 hello.features에 `history-v1`을 넣는다. 서버는 이 모드에서 since를 복구 이력 요청으로 해석하지 않는다. welcome에 `history:{version:1,session:<랜덤 토큰>,through:H}`를 추가한다. H는 원본 head의 순간값이다. **welcome enqueue → 연결 등록 → 이후 seq>H publication enqueue**를 await 없는 동일 publication 경계에서 수행한다. welcome 전에 live 프레임이 나가거나 H 뒤 글이 누락되면 불합격이다. 기존 송신 큐/크기/느린 연결 종료 정책은 유지한다.

새 모드의 초기 전량 sync는 실행하지 않는다. 이후 새 message/edit/delete/state/room 프레임은 기존 WS 의미 그대로 전달한다. 구 앱은 feature가 없으므로 기존 replay 계약을 유지한다. 두 모드는 연결당 배타적이다. 새 모드에서 sync 요청은 명시적 unsupported_mode 오류다. 새 앱→구 서버의 자동 legacy fallback은 금지한다.

session은 현재 인증 기기·연결·서버 인스턴스에 묶인다. HTTP 요청마다 기존 인증을 다시 확인하고 session의 기기 일치를 확인한다. 임의 session/다른 기기/끊긴 연결은 거절한다. 서버 재시작·재연결 시 새 session을 발급하며 재연결은 최신 화면 재조회로 복구한다. 오프라인 기간의 전체 사건을 자동 replay하지 않는다.

## 2. 회원 상태와 조회 시각

`POST /v1/history/context`: `{session,generation,memberRevision,ready,items,home,hidden,names,now}`. `items`는 MemberState.items(허브 document와 로컬 pending을 기존 merge 규칙으로 합친 값) 중 read/thread/bell/confirm/check 관련 키다. home/hidden/names는 현재 앱의 표시 범위·표시 이름이며 권한을 부여하지 않는다. now는 앱의 기존 noticeClock 시각(시험에서는 고정 시각)이다. 서버는 현재 명부에 없는 범위·잘못된 타입을 거절한다. MemberState의 정상 키/value 검증과 크기 경계를 재사용하되 허브 파일을 읽거나 쓰지 않는다.

응답 `{context,generation,memberRevision}`. context는 연결 안의 메모리 전용 계산 입력이며 두 번째 회원 원본이 아니다. generation은 앱이 회원 상태/로컬 pending/표시 범위/시각을 바꿀 때 증가시킨다. 이전 context 응답을 새 generation에 적용하지 않는다. 새 context 준비 중에는 이전 값을 갱신 중으로 표시하고 0/읽음으로 바꾸지 않는다. ready=false일 때 초기 읽음 자동 seed/읽음 변경 계획은 반환하지 않는다. 인증이 완료된 로컬 회원 모드는 기존 hasFetched 판단과 동등하게 ready를 정한다.

허브의 MAX_BYTES=1MiB·각 값 4096B가 근거다. 이 HTTP 요청 상한은 메타 여유를 포함해 2MiB이며 전역 파일 업로드 상한을 바꾸지 않고 경로별로 검사한다. 초과는 413이고 부분 context를 적용하지 않는다. 새 context 설치는 원자적이며 이전 context는 in-flight 응답용으로 최대 2세대만 보유한다. 연결 종료 시 모두 폐기한다.

24시간 알림 경계는 서버가 반환한 nextNoticeExpiry와 앱 시각으로 재조회한다. 알림이 없다는 이유로 타이머를 끄지 않는다. 로컬 시각 조정·회원 상태 변경에도 재계산한다. 임의의 새 UTC/locale 규칙으로 기존 의미를 바꾸지 않는다.

## 3. 공통 조회 계약

`POST /v1/history/query` 요청: `{session,context,request,kind,scope,limit,cursor?,target?,query?,action?,mode?,anchor?}`. request는 앱 요청 식별자, scope는 room 또는 home(현재 context 범위)다. 응답 공통: `{request,session,context,through,items,next,complete}` 및 종류별 totals. through=T는 응답 계산에 사용한 현재 원본 head다. seq 정수는 기존 앱에서 안전한 범위와 동일하게 검증한다.

- 페이지 기본/최대 50개. 메타/본문을 포함한 **페이지 JSON은 512KiB 이하**. limit은 1~50, 초과·음수는 400. 512KiB는 기존 1MiB WS 상한보다 작게 한 응답의 파싱/적용량을 제한하려는 제품 예산이다.
- 페이지에 못 들어가는 단일 메시지는 같은 위치의 `{id,revision,contentRef}`로 반환한다. `POST /v1/history/content`는 ref·cursor를 받아 해당 revision의 JSON UTF-8 바이트를 최대 256KiB씩 base64 조각으로 반환한다(응답 전체 512KiB 이하, totalBytes·offset·next·SHA-256 포함). 원본 배열 필드에는 단일 프레임보다 큰 합성 결과가 가능하므로 임의 총 본문 상한으로 유효한 글을 잘라내지 않는다. 실제 표시 대상 또는 명시적 열기만 조각을 이어 받는다. 조각 수신 중 편집·삭제되면 409/삭제로 중단하며 혼합 revision을 조립하지 않는다. 끝까지 크기·해시·schema 검증 후 표시한다. 중간 실패는 미완료이고 전체 본문으로 캐시에 게시하지 않는다. 임시 파일 스트림을 사용하며 자동으로 모든 contentRef를 내려받지 않는다.
- 일반 조회 요청 64KiB 이하, query는 UTF-8 4096B 이하. content 요청은 ref·cursor만 받는다. HTTP 오류는 `{code,request,retryable}`로 제한하며 개인값/원본 예외를 반사하지 않는다.
- 400 invalid_query, 401/403 auth, 404 target_missing, 409 stale_context/cursor_expired/session_expired, 413 too_large, 503 unavailable. 오류는 빈 결과가 아니다. 삭제 대상은 명시적 tombstone/target_missing이며 미로딩과 구별한다.
- 취소는 앱 request generation 폐기+HTTP task 취소다. 취소·방 전환 뒤 도착한 결과는 적용하지 않는다. 요청당 timeout 10초, 자동 재시도는 transient 오류 1회만 허용하고 이후 명시적 재시도 UI를 둔다. 페이지 끝(next=null,complete=true)에서는 재요청하지 않는다.

## 4. 조회 종류와 실제 소비자

| kind | 반환과 소비자 |
|---|---|
| overview | 방/홈 totals(unread,questions,alerts), 방 최신 seq, nextNoticeExpiry. 방 항목은 페이지화하고 홈 총합은 서버 전체 범위 계산. 사이드바/펫/서랍의 개수는 이것이 원본. 전체 메시지 ID 목록을 내려주지 않음 |
| threads | 제한 스레드 요약: key, rootID/rootSeq/rootTime, latestSeq, originalMaxSeq, lastTime, title(48자), preview(80자), rootPreview(240자), messageCount, unread, assessment(requestID/pendingID/working/settled/approved), bell, waitingButtonCount. 대형 버튼 ID 목록·본문·전체 첨부 배열은 제외 |
| messages | 한 스레드의 최신 50개 또는 cursor 이전 50개. 각 현재 메시지는 original seq와 latest revision을 구분하고 text/files/buttons/checklist/answer_to/branch_from 등 기존 의미 필드를 보존. paging 여부와 root 메타를 별도 반환하여 첫 로딩 글을 스레드 시작으로 오인하지 않음 |
| resolve | 최대 50개 ID 또는 한 room/thread/검색 대상의 존재·현재 위치·삭제 상태·요약/근처 페이지. 알림/펫/링크/서랍/캐시 첨부 접근이 사용. 미로딩을 삭제로 간주하지 않음 |
| notices | 현재 notice 그룹별 총개수 및 항목 페이지(대상 ID/key/요약/순서). 기존 questions 우선 그룹·그룹 내 root 순서 유지. 표시된 것만 추가 조회하고 전체 목록을 초기 수신하지 않음 |
| search | mode=groups/sidebar/room의 기존 검색 의미(아래). 결과 페이지는 ID·snippet·root 요약을 제공하고 전체 본문은 resolve/messages로 열 때 조회 |
| receipt | 최대 50개 client_msg_id의 accepted/not_found/deleted 상태·원본 seq/key/msg_id. 기록장의 owner message와 기존 중복 판정 기준 사용. reconnect pending 전송 확인이며 새 메시지를 생성하지 않음 |
| read_plan | action=seed/enter/mark_all/thread/notice/all_notices. 기존 전체 자료 기준으로 계산한 허브 상태 변경안만 반환. 클라이언트 MemberState.set이 기존 경로로 쓰며 문은 회원 상태를 저장하지 않음. 아래 조건 적용 |
| copy | 사용자 명시적 전체 스레드 복사 전용. snapshot 순서의 모든 메시지 페이지. 초기/스크롤 경로에서 호출 금지. 진행률·취소 제공, 마지막 페이지까지 검증 후 기존 ThreadTools.copy 형식으로 한 번만 클립보드 적용 |

문서의 캐릭터 수는 기존 Swift 문자열의 표시 문자 기준이다. Unicode 정규화·한글·이모지 결합을 fixture로 확인하며 Python 코드포인트 수로 임의 대체하지 않는다. context의 이름/숨김은 presentation 입력이고 기존 sidebar 검색이 hidden을 실제로 적용하지 않는 동작도 유지한다.

read_plan은 `{context,through,action,changes,next,complete}`이며 changes는 키→값이다. 항목 수가 크면 같은 snapshot의 페이지를 끝까지 모아 MemberState.set 한 번으로 적용한다. 총 변경안이 기존 허브 문서 상한을 넘으면 명시 오류로 종료하고 일부를 읽음 처리하지 않는다. 새 글은 through 이후이므로 이 read 계획으로 읽히지 않는다. 계획 수집 중 회원 상태/context/선택/사용자 의도가 바뀌면 취소한다. seed는 기존 read 키 및 thread 키 존재 여부, enter는 ringing root 바로 앞 read cap과 non-ringing thread 최대 original seq, mark_all은 방·스레드 read와 기존 알림 읽음 의미를 그대로 따른다. 배경 조회 자체는 read_plan action을 실행하지 않는다.

## 5. 페이지 일관성과 최신성

첫 threads/messages/search/notices/copy 조회는 당시의 정렬된 **ID·순서**를 메모리에 고정한 snapshot을 만들고 cursor를 발급한다. 새 저장 파일은 없다. 연결당 최대 8 snapshot·각 60초 TTL·ID 목록 총 8MiB. 한도를 넘으면 503로 명시 실패하고 전량 다운로드로 우회하지 않는다. TTL은 인프라 메모리 상한용이며 처리량 수치가 아니다. 같은 페이지 재요청은 동일 membership을 반환한다. cursor는 server instance/session/context/kind/scope/query hash/snapshot/offset에 묶인 서버 생성 불투명 토큰이다. 클라이언트가 offset을 직접 조작할 수 없다.

**membership는 고정, 내용은 응답 순간 최신(T)**이다. 이미 삭제된 ID는 tombstone으로 반환하고 글을 복원하지 않는다. 편집된 글은 최신 revision을 반환한다. 뒤에 생긴/정렬 위치가 바뀐 항목은 live 갱신으로 현재 목록을 재조회해 합친다. 기존 snapshot에는 원래 있던 모든 ID가 한 번씩 존재하므로 기존 글 누락·중복을 막는다. refresh는 안정 ID로 merge하고 화면 anchor를 유지한다. TTL 만료는 현재 anchor로 새 snapshot을 한 번 열어 재개하며 계속 만료되면 갱신 안내와 수동 재시도를 제공한다.

모든 응답·메시지에 through/revision을 붙인다. 앱은 최신 revision보다 오래된 본문을 덮어쓰지 않는다. 삭제 tombstone도 revision을 가진다. 화면의 latest dirty seq보다 오래된 totals는 최신값으로 확정하지 않는다. 문이 응답 객체를 만든 시점과 publication이 같은 revision에 속하도록 인덱스 갱신은 원본 commit 이후 await 없는 경계에서 이루어진다. 네트워크 await 동안 원본 lock을 잡지 않는다.

## 6. live·재접속·전송 확인

새 session live cursor는 H에서 시작하여 기존 WS의 seq를 연속 처리한다. 과거 페이지 through는 live cursor가 아니다. 조회가 T의 최신 내용을 이미 가져왔다면 이후 도착한 H+1..T 사건은 per-item revision에 따라 중복 본문 적용을 건너뛰되 live 순서 확인과 pending ACK는 처리한다. cursor는 적용/무효화가 끝나기 전에 전진하지 않는다.

수신한 신규 message는 현재 화면 범위면 cache에 반영하고 나머지는 집계/관련 페이지를 stale로 만든다. unknown edit/state/delete도 누락을 없는 글로 확정하지 않고 ID resolve와 집계 재조회로 처리한다. 이벤트 하나마다 전체 본문/전체 기록을 다시 스캔하거나 디스크 전체 재기록하지 않는다. 동일 화면 조회는 최대 1 in-flight+추가 dirty 1개로 병합한다. 빈 큐에서도 마지막 dirty 갱신은 반드시 수행한다.

seq gap, 큐 overflow, 서버 재시작이면 새 session bootstrap으로 복구하며 since=0 전량 replay로 가지 않는다. 재연결 시 pending client_msg_id는 receipt로 판정하고, 조회 실패를 전송 실패로 확정하지 않는다. not_found는 재확인 안내만 하고 기존 정책대로 자동 재전송하지 않는다. 앱→서버 send/click/thread/room 명령과 출입증 계약은 유지한다.

최초 H 이전 기록/페이지/재연결 snapshot은 새 펫 알림을 발생시키지 않는다. 세션 H 이후 연속 live 사건만 fresh 후보이며 기존 읽음·음소거·알림 판단에 통과한 경우에만 알린다. 저장된 reminder ID가 페이지에 없다는 이유로 지우지 않고 resolve의 삭제/처리 결과로 판단한다. 상태 수신 전 fresh 후보는 한정 큐(기존 2000 사건 한도)에 보관하고 초과 시 재연결한다.

## 7. 순서·파생 계산의 원본

서버 `gate/history.py`의 기록장 기반 조회 projection/계산이 새 모드의 원본이다. 앱은 context 입력·응답 표시·로컬 pending의 기존 합성만 맡는다. 일부 messages 배열로 unread/assessment/notices/search를 재계산하는 fallback은 금지한다. 기존 순수 UI 렌더/문자열 서식/버튼 정책은 앱에 유지한다.

- 직접방 **화면**: 첫 원본 seq 오름차순, 최근 페이지는 끝 50개. `Model.threads`의 latestSeq 내림차순(선택/검색용)과 혼동하지 않는다. 별도 mode=selection은 기존 latestSeq 내림차순. 동률은 기존 명세에 없으면 안정 key 순서로 정하고 비교 때 동률만 정규화한다.
- 홈 화면: 스레드 안 최대 timestamp 오름차순, 동률 key.id 오름차순. 현행 homeScope(홈 채널 또는 전체 명부 직접방)를 사용한다.
- unread: 직원 원본 seq가 max(room read,thread read,legacy migrated read)보다 크고 thinking이 아닌 글 수. edit seq로 읽음을 새로 만들지 않는다.
- assessment/notices: `ThreadAssessment.assess`, `WorkspaceTools.notices`의 질문 선택/answer_to/승인 어휘/닫힘/확인/버튼 다중 대기/24시간 경계를 결과 동일하게 이관한다. 정책을 단순 요약으로 바꾸지 않는다. 서버 계산은 현재 기록장에서 만든 ordered timeline을 사용한다.
- 검색 groups: NFC·공백 trim·소문자, 본문/파일명/화자/상태 문자열; 전체 구문 또는 모든 단어 포함, thinking 제외, 최신 timestamp/id순 후보 **200개를 먼저 자른 뒤** 묶고 exact 우선/latest/readKey순. sidebar: 전체 구문 포함, 기존 문자열 조합, 30개 한도. room: 기존 localizedCaseInsensitiveContains 본문 검색. 두 검색을 임의로 통일하지 않는다.
- 초기 seed/enter·회원 상태 LWW/읽음 최대값 규칙은 기존 MemberState/hub 계약이 원본이며 이 작업에서 변경하지 않는다.

서버 재시작 시 기존 Journal._recover가 원본을 읽고 단 한 번 projection을 재구성한다. 이후 commit된 사건만 갱신한다. 복구 후 매 쿼리마다 전체 events를 replay하거나 message마다 Journal.message 전수 검색을 반복하지 않는다. 기존 adapter/rooms/files/local/telegram의 쓰기·원본 조회는 유지한다. 서버 인덱스는 메모리 전용이며 삭제해도 원본으로 복원한다.

## 8. 추가 일관성 경계

copy는 전체 수집 동안 해당 스레드의 revision이 바뀌면 409로 중단한다. 마지막 finalize 확인도 같은 revision을 요구한다. 삭제/편집이 섞인 복사 결과는 클립보드에 게시하지 않으며 사용자가 재시도한다. 안정 상태의 전체 복사 서식은 기존 ThreadTools.copy와 동일하다. 일반 조회와 달리 자동 재시도로 전체 수집을 반복하지 않는다.

read_plan은 첫 요청의 H와 context를 고정한다. 이후 페이지에서 계산을 다시 하지 않는다. 변경안에는 값뿐 아니라 기존 MemberState.set이 쓰는 타입/의미를 보존하고 앱이 기존 at/dev를 생성한다. 서버는 허브 문서의 저장자가 아니다. all_notices도 24시간 경계가 페이지마다 달라지지 않는다.

서버의 최근 목록 조회는 정렬 인덱스 끝에서 페이지를 찾고 메시지 조회는 스레드별 인덱스를 쓴다. 집계는 context+head 범위에서 재사용하고 live 변화에는 영향받은 스레드만 재계산한다. 전체 검색·최초 context 평가에서 필요한 전체 순회는 bounded chunk로 나누어 event loop를 양보하며, 계산 중 head/context가 바뀌면 결과에 정확한 기준을 붙이거나 취소한다. 네트워크 요청 하나가 장시간 루프를 독점하지 않게 한다. 중간 상태를 최신 totals로 발행하지 않는다.

## 9. 초기 요청 범위

최초 overview 한 페이지·threads 한 페이지와 현재 펼친 스레드 한 개의 messages 한 페이지만 요청한다. 나머지 행은 요약으로 표시하고 실제 펼치기/스크롤 때 본문을 받는다. 방 명부는 기존 계약으로 받고 overview의 미수신 방 totals는 미로딩 표시한다. 화면에 보이지 않는 모든 방/스레드의 본문·contentRef를 배경 순회하지 않는다. 알림 표시 메타데이터의 전체 페이지 수집은 아래 TASK-04 알림/서랍 보완 계약을 따른다. 필요한 사이드바 행의 추가 overview는 화면 접근에 따른 페이지 요청이며 과거 본문 수신과 구별한다.

페이지 direction은 화면 목록/본문에서 older로 고정한다. 최초 응답은 정렬 끝의 최근 limit개를 화면 정렬순으로 반환하고 next는 바로 앞 구간이다. notices/search/overview는 각 계약 순서의 앞 limit개부터 forward로 진행한다. anchor는 stable thread/message ID이며 만료 후 재개·검색 이동 시 그 위치를 포함한 한 페이지를 반환한다. 잘못된 mode/scope 조합은 400이다. room/thread key는 기존 room+thread 식별자 쌍을 사용하고 문자열 결합으로 충돌시키지 않는다. 현재 사용자가 볼 수 있는 명부/방의 기존 조회 범위를 넘는 resolve/search는 허용하지 않는다.

## 구현 중 명확화 — 직접 구현 체크포인트 2

- 검색/notice 같은 파생 목록에서 cursor membership 항목이 현재 조건에서 빠지면 `removed:true`로 표시한다. 이는 해당 목록에서의 탈락이며 메시지 삭제 tombstone이 아니다. 실제 삭제는 resolve/messages의 deleted 또는 target_missing으로 판단한다. 조건 탈락을 앱 전역 캐시 삭제로 적용하지 않는다.
- key resolve와 messages anchor 페이지는 원래 root 요약을 별도 root에 반환한다. newerCount는 snapshot에서 이 페이지 뒤 항목 수이며, complete/next는 older 방향의 끝만 나타낸다. anchor 주변 페이지가 전체 스레드를 대체하지 않는다.
- 현재 구현은 부분 상태다. capabilities를 통한 지원 광고는 남은 room 검색·응답 계약을 마친 후 활성화한다. 앱 전환 전까지 신구 모드의 소비자는 기존 협상 경계를 따른다.

## 검색 의미 구현 결정 — 직접 구현 체크포인트 3

context에 선택적 `locale` 식별자를 추가했다. 새 앱은 `Locale.current.identifier`를 전달하고 locale 변경 시 context generation을 바꾼다. room 검색은 locale 누락을 오류로 거절하며 home scope와 조합하지 않는다. workspace 검색 정규화 규칙은 그대로이고 snippet은 기존 WorkspaceSearch의 첫 highlight 주변 30자/미일치 60자 규칙을 따른다.

[Apple의 검색 계약](https://developer.apple.com/documentation/corefoundation/cfstringfindwithoptionsandlocale%28_%3A_%3A_%3A_%3A_%3A_%3A%29)에 따라 기존 앱과 같은 CoreFoundation 검색 함수를 재사용한다. ICU collation 기반 대안은 합자/전각/이모지/soft hyphen에서 다른 결과를 냈고, 자체 casefold·grapheme 경계 대안도 가족 이모지 내부 검색에서 달라 채택하지 않았다. `gate/history_search.py`는 공개 CoreFoundation C API를 ctypes로 호출하며 native 객체를 호출 수명 안에 해제한다. PyICU는 제품 의존성으로 추가하지 않았다.

현재 history-v1의 locale/snippet 의미 지원은 CoreFoundation 사용 가능한 문에 한정한다. 사용 불가능하면 capabilities는 503 unavailable이며 지원을 광고하거나 다른 검색 알고리즘으로 조용히 대체하지 않는다. 기존 legacy 문 경로는 유지한다. 이 플랫폼 한계는 제품 완료 검토에서 확인할 항목이며 타 플랫폼 지원을 주장하지 않는다. 새 앱은 이 오류를 전량 replay fallback으로 처리하지 않는다.

capabilities는 주소 경계를 확인한 뒤 공개 version/mode/상한만 비인증 반환한다. 인증·명부·기록은 노출하지 않는다. 응답 schema에는 context/page/read plan/content/error와 thread summary·집계 형태를 추가했다. page items 안의 wire 메시지와 종류별 행에 대한 앱 디코더 검증은 TASK-04에서 함께 연결하며 상위 응답 schema만으로 개별 wire 값 검증을 대체하지 않는다.


## Controller 연결 계약 보완 — 사이드바 전체 메타데이터

직접 기획·구현 중 기존 소비자와 snapshot 8개 한도를 대조했다. `overview`와 `read_plan(action=seed)`에만 `scope=home, mode=sidebar` 조합을 허용한다. 이 조합은 context.home 대신 현재 인증 연결의 명부·방 전체를 대상으로 한다. 다른 action/kind의 범위를 넓히지 않으며 본문 전량 다운로드를 허용하지 않는다. 결과는 기존 50행/512KiB 및 동일 cursor 계약을 따른다. 모든 방을 각각 요청해 snapshot 한도를 소진하는 방식은 사용하지 않는다. seed의 모든 페이지는 한 번의 기존 MemberState.set으로 적용한다.

overview 행에 `latestActivity`(유한 epoch seconds)를 추가한다. 각 방의 전체 메시지 timestamp 최대값이며, 기존 Swift sidebar의 timestamp 해석 실패 시 해당 메시지 revision을 사용하는 규칙을 보존한다. 메시지 edit만으로 정상 timestamp의 활동 시각을 변경하지 않는다. home 항목의 기존 seq 정렬 키는 latestSeq를 그대로 사용한다. 이 보완은 기존 사이드바 의미 보존을 위한 메타데이터 계약이며 별도 자료 원본은 만들지 않는다.

후속 cursor나 copy finalize 참조가 없는 단일 완료 응답은 계산 후 snapshot을 보관하지 않는다. 참조가 있는 다중 페이지와 copy는 기존 8개/60초/8MiB 한도를 그대로 따른다. 완료 응답을 반복 조회하거나 방을 옮기는 것만으로 회수 불가능한 snapshot을 쌓지 않는다. 기존 cursor의 재시도 membership과 copy 최종 revision 검증은 유지한다.


## 직접 구현 보강 — 체크포인트 7 / 화면의 부분 본문

thread summary에 `rootRole`(owner/employee)을 필수로 추가한다. 자동 답글 선택은 이 필드를 쓰며, 제한 페이지의 첫 메시지를 root로 추정하지 않는다. `rootID` 원문이 없으면 별도 요약 카드로 표시한다. 명시적 펼치기는 resolve(target key)와 resolve(rootID)를 사용하고 root의 contentRef만 명시적으로 읽는다. 다른 큰 본문은 각각의 원문 버튼으로 요청한다. 미로딩/실패를 빈 대화·삭제로 바꾸지 않는다.

목록·답글의 이전 페이지는 현재 context의 cursor로 요청한다. 같은 요청의 중복 입력은 합치고 선택/회원 입력/연결 세대 변경은 취소한다. live 갱신 뒤 이미 받은 목록 ID는 유지하고 서버 summary의 기존 정렬 기준(home lastTime/thread, room rootSeq)으로 병합한다. 읽던 화면은 보이는 카드/메시지 ID와 화면 내 offset을 보존한다. 이 변경은 부하 예산의 실측 통과나 소비자 전체 전환 완료를 뜻하지 않는다.


## 직접 구현 보강 — 체크포인트 8 / 전체 복사·메시지 이동

전체 복사는 사용자 명시 동작에만 실행한다. copyRef·thread revision·messageCount를 모든 페이지에서 대조하고 중복 ID/순환 cursor를 거절한다. 페이지별 본문은 일반 resident/cache에 넣지 않고 임시 디렉터리(0700)의 조각(0600)으로 내보낸다. 완료·취소·실패 모두 임시 조각을 제거한다. 기존 ThreadTools.copy 서식을 공유하고 원래 순서로 결합한 뒤 마지막 finalize가 성공했을 때만 클립보드를 한 번 바꾼다. 진행량과 취소를 제공하며 copy/content 수집은 자동 재시도하지 않는다. 최종 클립보드 문자열 메모리는 명시적으로 복사한 전체 텍스트 크기에 비례한다. 일반 초기/스크롤 로딩의 resident 예산 통과를 이 동작으로 주장하지 않는다.

메시지 이동은 resolve의 target key와 anchor ID를 사용한다. 이후 이전 페이지도 동일 anchor를 포함해 snapshot binding을 보존한다. newerCount가 남으면 최근 답글로 돌아갈 수 있게 표시한다. 링크/알림 이동은 로컬 본문 부재를 삭제로 취급하지 않으며 실제 서버 오류를 표시한다.


### TASK-04 검색 표시 계약 보완

WorkspaceResults와 Sidebar의 검색은 기존 전체 로컬 검색과 같은 범위다. `search`의 `scope:home`, `mode:groups|sidebar`는 홈 선택 필터와 독립적으로 인증된 전체 방을 검색한다. 명시한 방 scope는 해당 방만 검색하며 인증 밖 방은 거절한다. groups의 숨김/생각 중 제외, sidebar의 숨김 포함과 각각 200/30 후보 한도는 유지한다. room 검색은 기존 locale 계약을 유지한다.

검색 hit는 `id,key,snippet,notes,role,speaker,timestamp,revision` 표시 자료다. `notes`는 본문에 모든 검색어가 있지 않을 때 기존 첨부명/처리상태 표시와 동일하게 선택한다. groups에는 원문 루트의 검색 주변 문구 `rootSnippet`을 추가한다. snippet을 ConversationMessage나 body cache에 넣지 않는다. 결과 선택은 key/id로 기존 resolve anchor를 호출한다.

클라이언트 검색 작업은 검색어·session·context·live head가 바뀌면 이전 작업을 취소하고 결과를 버린다. 검색 페이지 전체 수집 중 head가 달라지면 실패로 표시한다. 요청 중·실패·명시 재시도를 표시하며 실패를 검색 결과 없음으로 바꾸지 않는다. 결과는 최대 200개 후보/30개 sidebar hit의 세션 표시 자료이며 영구 저장하지 않는다.


### TASK-04 알림/서랍 표시 계약 보완

`notices scope:home mode:sidebar`는 overview/sidebar와 같이 인증된 전체 방의 알림 표시 메타데이터를 조회한다. 일반 notices scope:home은 기존 홈 선택 범위를 유지하며, sidebar mode를 방 scope와 조합하면 거절한다. 알림에는 `speaker,timestamp,preview`(기존 서랍과 같은 첫 비어 있지 않은 줄의 300 grapheme)가 포함된다. 원문을 복제하거나 preview를 ConversationMessage로 만들지 않는다.

Controller는 알림의 모든 페이지를 수집하고 head/context가 유지된 경우에만 noticeRows/notices를 함께 교체한다. 중간 실패는 기존 완료 목록을 보존하고 갱신 상태/기존 retry 경로를 표시한다. 홈/방 알림 UI는 이 전체 메타데이터를 각 범위로 필터링한다. 서랍은 같은 표시 자료로 카드/수를 만들고, 마감의 notice key/id는 로컬 본문 부재와 무관하게 resolve anchor로 이동한다. 펫의 모든 asked-message 판정은 알림 자격 조건과 다르므로 이 목록으로 대체하지 않는다.

이번 전체 알림 메타데이터 수집은 사용자의 알림 전체 페이지·서랍 집계 전환 지시에 따라 기존 전역 서랍 수를 보존하기 위한 예외다. 50개 제한 응답을 순차 수집하며 본문/contentRef를 요청하지 않는다. 전체 알림 메타데이터의 규모별 성능 예산 충족은 아직 검증하지 않았고 제품 기본 활성화 전 남은 게이트다. 부하 시험 금지는 유지한다.


### TASK-04 Island 질문 표시 계약

`questions scope:home`은 인증된 전체 방에서 employee·reply_state:asked·confirm 값 부재인 현재 메시지의 표시 메타데이터를 seq 오름차순으로 제공한다. 홈 선택/숨김/읽음/답변 여부/생각 중 여부로 제외하지 않는다. 이는 기존 ConversationController.islandInput→IslandModel 조건이며 notices의 자격과 구분한다. 음소거는 기존 앱 입력에서 적용한다. 행은 id/key/seq/revision/speaker/preview(첫 비어 있지 않은 줄의 24 grapheme)이며 본문/cache에 넣지 않는다. 다른 scope 및 mode/target/query/action/anchor/copyRef는 거절한다.

앱은 전체 질문 페이지의 head/context와 ID 중복을 확인한 뒤 원자 교체한다. 준비되기 전 입력을 최초 질문 이벤트 기준으로 삼지 않는다. Island의 새 작업 답글 판정 기준은 로드된 본문의 최대 seq가 아니라 연결의 live seq다. 과거 페이지를 받았다는 이유로 새 답글 알림을 발생시키지 않는다. 말풍선 BubbleReveal의 승인/리마인더/본문 링크·일정 소비자는 아직 전환되지 않았으며 이 질문 목록으로 대체하지 않는다. 전체 질문 메타데이터의 규모별 예산은 미검증이고 제품 모드 활성화 전 남은 게이트다.

### 말풍선의 부분 본문 경계 (체크포인트 12)

캐시 부재는 삭제가 아니다. snapshot baseline 이하 순번의 본문은 후속 로딩돼도 새 답변 이벤트로 사용하지 않는다. 리마인더와 현재 말풍선의 삭제 판정에는 확인된 삭제를 사용하고, 미확인 due 항목은 원문 조회 전 소비하지 않는다. 원문 링크·CalendarMatch에는 snippet이 아닌 전체 본문을 전달한다. 본문·상태 조회 연결과 전역 읽음 판정은 후속 구현 대상이며 이 단계만으로 제품 history 모드를 활성화하지 않는다.

### 말풍선 대상 상태 조회 (체크포인트 13 설계)

`message_state scope:home target:[id…]`는 최대 50개 ID의 현재 상태만 조회한다. 홈 필터와 독립된 인증된 방 전체가 범위이며, 권한 밖/알 수 없는 ID는 `missing`으로만 반환한다. `present`는 key·원래 seq·현재 revision·read·eligible(employee이고 생각 중 아님)를 포함하고 본문은 포함하지 않는다. `deleted`는 해당 방 권한이 확인된 기록장 tombstone만 나타낸다. 회원 context가 ready가 아니면 읽음 판정은 409로 거절한다. 클라이언트는 세션·context·through가 바뀐 다중 요청 결과를 폐기하며, missing/통신 실패를 삭제로 사용하지 않는다. 리마인더와 질문 후보의 존재/읽음 확인에만 쓰고, 선택된 표시 후보의 원문은 기존 방별 resolve/contentRef로 받는다. 새로운 원본·영구 저장소는 만들지 않는다.

### history 첨부 접근 (체크포인트 14)

history 모드에서 LocalStore.records/hasFile은 첨부 존재·권한의 원본이 아니다. 다운로드는 기존 인증된 GET을 사용하고 비동기 디스크 읽기 이후 HEAD로 현재 서버 등록과 크기를 재확인한 뒤 게시한다. 서버 주소·계정·connection epoch·삭제/첨부 변경 revision이 달라지면 결과를 거절한다. 이미 Downloads에 저장된 복사본도 history 모드에서는 서버 확인 없이 재사용하지 않는다. 임시 첨부 cache는 주소+회원/페어링 identity의 SHA-256 namespace에 저장하며 썸네일은 접근 generation이 바뀌면 폐기한다. 사용자가 명시적으로 저장한 Downloads 파일 자체를 삭제하지 않는다. legacy 모드 분기는 최종 전환 시 정리한다.

## 본문 캐시 무효화·배치 저장 (체크포인트 15)

HistoryCache의 선택적 room/thread manifest 필드는 live scope 무효화에만 쓴다. ID 변경 또는 thread/room 변경에서 사건 순번 이하의 복사본을 제거하고 더 최신 복사본은 보존한다. 범위가 없는 이전 manifest는 해당 범위 사건에서 보수적으로 폐기한다. 원본 권한/존재 판단은 서버에 남는다. 조회 페이지당 manifest 저장은 한 번이며 중간 오류 때도 완료된 부분의 manifest를 저장한다. 삭제된 body 파일은 이전 manifest가 남는 crash에도 재시작 시 복원되지 않는다. resident bytes/pin 계약의 구현은 아직 별도 남아 있다.

## Resident 본문 및 Sidebar 표시 (체크포인트 16)

일반 resident 본문은 직렬화 크기 합계 5MiB, 500개를 기준으로 LRU 제거한다. 실제 RSS·AppKit 사본 크기와 구분한다. visible anchor·명시적 원문 anchor·선택 root는 화면 교체까지 pin하고 pin으로 인한 초과는 별도 값으로 노출한다. 원본/집계/읽음은 eviction과 무관하다. Sidebar는 미수신 집계와 알려진 0을 구분하며 unknown 숫자 badge를 숨긴다. 이미 받은 집계가 갱신 중이면 기존 값과 갱신 표식을 함께 표시한다. 실제 큰 표시 본문/렌더 사본 예산 검증은 미완료다.

## 첨부 임시 파일 수명 (체크포인트 17)

history 전용 첨부 cache는 서버/계정/연결 epoch/삭제·첨부변경 revision이 바뀌면 물리 제거한다. 사용자 Downloads 및 legacy cache는 제거하지 않는다. 정리 확인은 프레임 수신·활성 timer·명시적 transfer 진입에 있다. 정리 실패는 UI/transfer 오류이며 stamp를 성공으로 갱신하지 않는다. 동일 session 총량 제한과 정지 중 disconnected 상태의 즉시 정리는 아직 미완료다. 업로드 늦은 응답은 접근 generation 변경 시 사용하지 않으며 서버 pending 만료는 기존 files cleanup 책임이다.

## 기존 스레드 전송 의도 — 체크포인트 18

history 앱은 새 작성 place/home에서 생성한 대상만 newPost로 분류한다. 실패 저장·복원·재시도에서도 이 의도를 유지하며, resident body 부재로 새 글을 만들지 않는다. 기존 스레드의 전송 전에는 기존 인증 resolve(target key, limit:1)의 root summary를 검사한다. 조회 본문을 cache/model에 추가하지 않고 session/epoch/context/live through 변경을 거절한다. 첨부 업로드 뒤에도 다시 확인한다. 조회 실패는 전송 실패 초안 또는 bubble 초안으로 보존한다. 이 조회는 전송과 서버 원자 트랜잭션이 아니며 기존 서버 send 계약을 바꾸지 않는다. 단체방 controlRecipient의 마지막 직원 선택 전환은 아직 남았다.

## 스레드 작업 상태·첨부 링크 조회 — 체크포인트 19

thread summary.activity는 전체 Journal의 lastSpeaker(마지막 비-owner 직원 또는 null), working(미완료 edit 또는 미완료 생각 중 본문 존재), latestEmployeeTime(직원 글 원래 timestamp 최댓값 또는 null)을 제공한다. 승인/읽음 assessment와 다른 의미다. typing·명시적 stopped 대상 우선순위는 앱에서 보존한다.

미로딩 첨부 링크는 인증 GET /v1/files/{employee}/{file_id}/metadata로 등록 descriptor(file_id,name,mime,size)와 원문 ts를 조회한다. 기존 files.registered와 동일한 등록·삭제·경로 검증을 공유하고 경로/owner 등 내부 _meta는 노출하지 않는다. 앱은 16KiB 응답 상한·행 검증·접근 generation을 검사한 뒤 기존 download/HEAD 재확인/Downloads 흐름을 사용한다. 조회는 메시지 body cache를 채우지 않는다. 신규 영구 원본은 없다.

### 앱 스크롤 모드 적용 범위 — 체크포인트 21

NativeThreadList의 historyMode는 페이지 합치기 시 보이는 메시지 ID와 화면 offset을 보존하며 본문 제거 시 지연 snapshot을 해제한다. legacy 모드는 기존 하단 거리 유지를 사용한다. 현재 퇴거된 본문 구간을 재조회하는 연결은 미완료이며, cursor 완료를 resident 본문 완비로 해석하지 않는다.

### 퇴거 본문 복원 — 체크포인트 22

퇴거는 삭제가 아니다. Model은 본문 없는 ID/key/original seq 메타데이터를 세션 동안 유지한다. 상단 접근/명시 복원은 이전 퇴거 ID 하나를 기존 인증 resolve(limit:1)로 요청하고 현재 operation/session/context 및 key/revision을 확인한 뒤 적용한다. 기존 목록·본문 cursor/complete는 보존한다. contentRef는 기존 명시 원문 경로로 처리한다. 복원 본문은 다음 viewport pin 변경까지 pin하며 기존 예산 초과 관측에 포함된다. missing은 retryable 상태로 유지하고 명시 삭제만 퇴거 기록을 없앤다. 세션 초기화도 기록을 비운다.


## TASK-04 첨부 파생 캐시 수명 확정 (체크포인트 26)

GateHTTP의 history-files는 재생성 가능한 첨부 캐시다. 유휴 파일의 논리 크기 합을 100MiB(기존 단일 첨부 50MiB 상한 두 개), 개수를 128개로 제한한다. 서버 원본과 사용자 Downloads에는 적용하지 않는다. 이 값은 운영 설정이나 새 원본이 아니라 앱 파생 캐시 정책이다. 실제 할당 디스크 블록/RSS 상한을 의미하지 않는다.

다운로드 게시 후 및 기존 Controller 정리 tick에서 수정 시각이 오래된 파일부터 제거한다. 다운로드는 원래 매번 인증 GET/HEAD를 수행하므로 게시 시각이 마지막 사용 순서다. 0바이트 파일도 개수 한도를 적용한다. 열린 파일의 비동기 읽기·최종 권한 HEAD·Downloads 저장까지 URL별 참조 수로 pin하며 종료/실패 시 해제한다. 방금 반환할 download URL은 그 게시 시점의 정리에서만 보호한다. 현재 thumbnail 소비자는 반환 직후 같은 main actor에서 동기 NSImage 읽기를 하며 그 사이 await가 없다. 앞으로 비동기 소비자를 추가하면 동일 pin 계약이 필요하다.

활성 pin으로 인한 일시 초과를 허용하며 GateHTTP의 historyFileBytes/historyPinnedFileBytes/historyFileExcessBytes로 마지막 정리 시점의 논리 byte를 관측한다. 정리 실패는 호출 오류 또는 기존 Controller transferFailure로 드러낸다. 회원/세션/권한 generation 변경의 폐기는 pin보다 우선한다. 장기 캐시 URL 보장을 하지 않으며 사용자 영구 복사는 Downloads가 맡는다.

시험용 byte limit은 GateHTTP 생성자에 작은 값으로 주입하며 제품 기본값은 100MiB다. 두 7바이트 파일과 8바이트 한도로 인증 HEAD 대기 중 pin/용량 퇴거/해제를 검증한다. 부하 측정 재개 허가가 아니다.

### 활성 렌더 텍스트 보유 예산 (TASK-04 체크포인트 31)

NativeThreadList는 contents/layouts/deferred의 post·mark·note NSAttributedString을 객체 식별자로 중복 제거하고 UTF-16 code unit × 2 바이트를 계산한다. 실제 사용 가능한 NSTableView 행의 NSTextView 저장소는 별도 사본으로 합산한다. 이는 문자열 payload 관측이며 attributed attributes·glyph/layout 구조·accessory 이미지·할당 오버헤드·RSS를 포함하지 않는다.

history 모드의 지연 표시 여부에는 10MiB 텍스트 payload 예산을 적용한다(일반 resident 5MiB와 별도인 표시 예산). 현재/새 텍스트와 활성 TextKit 사본의 합이 넘으면 지연 표시를 건너뛰고 즉시 교체하여 이전 세대를 추가 보유하지 않는다. 필수 표시/선택/pin 본문을 자르거나 숨기지 않으며 textPayloadExcessBytes로 초과량을 드러낸다. 단일 대형 표시를 포함한 전체 렌더 메모리 상한이 보장된다는 뜻은 아니다. legacy 표시의 지연 정책은 유지한다. 이미지의 decode 크기/캐시 byte 상한 및 전체 활성 렌더 검증은 아직 남았다.

### 첨부 미리보기 bitmap 예산 (TASK-04 체크포인트 32)

기존 Pictures의 AttachmentThumbnailCache가 파생 미리보기를 소유한다. 파일 타일은 최대 220×180 point이므로 Retina 표시를 포함할 512 pixel 최대 변으로 첫 이미지 프레임을 축소하고 방향 변환을 적용한다. 원본 ImageIO source cache는 끄며 결과는 sRGB 8-bit RGBA bitmap으로 정규화한다. bytesPerRow×height를 비용으로 사용한다. 원본 다운로드/열기·인증 경로는 바꾸지 않는다.

캐시의 강한 보유는 16MiB(최대 512×512 RGBA 16개)와 128개로 제한하고 오래 사용하지 않은 항목부터 제거한다. 실제 셀 생성 시에만 미리보기를 요청한다. contents/layouts의 accessory 콜백은 이미지를 캡처하지 않고 셀 생성 때 캐시를 조회한다. 표시 셀은 동일 NSImage를 공유하고 캐시 퇴거 뒤에도 표시 중일 수 있다. weak registry의 retainedBytes/displayedExcessBytes로 캐시 밖 표시 보유를 포함한 bitmap payload와 초과를 관측하며 수명을 늘리지 않는다. 권한 generation 변경은 캐시를 비운다. 이는 ImageIO의 일시 decode 메모리·AppKit/GPU 사본·프로세스 RSS 상한을 보장하지 않는다. 하나의 펼친 카드 안 다수 활성 타일은 표시 보유 예외이며 전체 활성 렌더 검증에서 별도 취급한다.

### 양방향 퇴거 본문 접근 (TASK-04 체크포인트 34)

상단은 before보다 작은 원래 seq 중 가장 가까운 퇴거 ID, 하단은 after보다 큰 seq 중 가장 가까운 퇴거 ID를 기존 Model 파생 메타데이터에서 선택한다. 하단 접근은 history 모드의 사용자 아래 방향 wheel 및 문서 하단 100point 경계에서만 요청하며 기존 0.35초 요청 간격을 공유한다. View는 표시 답글의 최대 seq(표시 답글이 없으면 보유 답글 최대 seq)를 after로 삼는다. 보유 답글도 없으면 실제 보유 root의 원래 seq를 시작 경계로 삼아 가장 가까운 다음 퇴거 답글을 복원한다. root를 마지막 답글로 간주하지 않는다.

선택된 ID는 기존 Coordinator restore의 인증 resolve(limit:1), operation/session/context/key/revision 및 contentRef 검사로 들어간다. 서버 API·페이지 next/complete·읽음 원본은 변경하지 않는다. 퇴거 방향 판정은 삭제 사건이나 커서 초기화로 바꾸지 않는다. 기존 history stable anchor/하단 거리 보존 정책을 사용하고 legacy 하단 동작은 추가 요청을 하지 않는다.

## 제품/참조 빌드 경계 — 체크포인트 39

제품 LocalStore는 history 기본이며 legacy 모드 요청을 거절한다. 과거 frames.jsonl의 읽기·복구·쓰기와 GateClient sync replay는 HEJO_LEGACY_REFERENCE 또는 기존 baseline/diagnostic 시험 플래그에서만 컴파일한다. 이는 rollback·이전 의미 비교를 보존하는 시험 구성이고 제품의 구 서버 fallback 계약이 아니다. 제품에서 서버 capabilities 미지원 시 기존 update-required 동작을 유지한다. 읽음 마이그레이션 및 서버 구 앱 호환 계약은 변경하지 않는다.

## 체크포인트 40 — 제품 계산 경계

wire·서버 계약 변경 없음. 제품 LocalStore records/append/hasFile 표면은 제거한다. Model/WorkspaceTools의 전체 집계·로컬 읽음 추론은 참조 빌드에서만 존재한다. 제품 집계는 summary/totals, 읽음은 read_plan을 소비하는 readIntent, 첨부는 인증 HTTP 경로를 따른다. 서버 구 앱 replay와 읽음 이관 자료는 보존한다.

## 체크포인트 41 — 제품 소비자 경계

wire·서버 계약 변경 없음. 제품 답장/작업 상태는 서버 activity와 인증 대상 확인을 사용한다. View의 삭제·root·답글 집계·전체 복사는 서버 상태 및 copy/finalize를 사용한다. 참조 빌드의 로컬 oracle은 제품 fallback으로 컴파일하지 않는다. 상세 검증과 남은 정렬 fallback 감사는 handoff 체크포인트 41을 따른다.
