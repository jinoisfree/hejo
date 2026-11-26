## 체크포인트 48 — 공개 기능 보존 통합 및 화면 승인 대기

개발 커밋 `8691c962d93d3dc72b024aeafb6e102567494d04`, 공개 후보 `59589595bf769badfc7928ab1203f0b915cd3710`. 공개 부모 `27e0e95fab5de0294ae925c188bb50f5ba361411`, 공통 tree `e21d430a1b712f20c3de026ed6a77c1662c1ffad`. 배정 브랜치가 로컬 main을 포함한다. 이전 후보의 삭제 경로 122개를 복원했다. 공개 부모 대비 파일 삭제는 0개다. 기존 개발 문서와 창 전환 변경도 후보에 포함된다.

펫 배치와 드래그를 공개 기준으로 복원하고 창 전환 시계와 연결했다. 호환 replay에서 수신 프레임의 화면 알림을 묶고 제품 history는 서버 집계를 사용한다. 자유 입력 답변 뒤 담당자의 스트리밍이 끝나면 서버에서도 완료로 판정한다. 서버·수락 시험 463개, 앱 전송·계약 37개와 AppKit 5개 묶음을 자체 점검했다. [검증](evidence/push-preflight/snapshot-48-checks.log) · [공개 부모 대비 변경](evidence/push-preflight/public-candidate-48.tsv). 부하 재측정·운영 설치·독립 검증은 미실행이며 실제 속도 개선 폭은 미확인이다. 원격 쓰기 없이 명시적 스냅샷 화면 승인 대기.

# TASK-01 구현 인계 — 채팅 부분 로딩 비교 기준

## 받은 설계와 판단

인계 원본은 같은 폴더의 `handoff.md` v3, 기준 커밋은 `8b873b974d3b4d6df3044f78116b3b4ec79d675f`다. 전체 변경은 고위험이며 이번 허가는 제품 무변경 기준 조사뿐이다. TASK-02 이후 제품 계약·구현·배포를 승인하지 않는다.

[확인] 격리 하네스 구현, 실제 문/앱 수신 경로의 작은 의미 기준 2회 비교, 최초 부하 시도, 소비자 조사 및 GAP 대조를 수행했다. **1,000개 warm-up에서 첫 120초 timeout이 발생했다. 남은 부하 17회는 전부 미실행이며 재시도하지 않았다.** 완료 표본이 없으므로 성능 중앙값·개선 성공·절대 시간 예산을 제시하지 않는다. TASK-01 결과의 수락과 후속 계획은 기획 담당이 판단한다.

## 변경과 책임

- `app/Tests/HistoryBaseline.swift`: 메모리 자격 증명과 임시 LocalStore/다운로드/클립보드 경로를 주입하고 실제 GateClient → ConversationController → ConversationView를 AppKit 창에 붙인다. 입력 큐·첫 표시·CPU/RSS/캐시 계측을 제공한다.
- `app/Tests/HistoryBaselineSemantics.swift`: 고정 시각에서 단계별 메시지/스레드/읽음/질문/종/확인/체크/검색/복사/홈·사이드바 순서를 관측한다. 링크를 실제 View로 열고 AppKit 편집기에 입력한다.
- `app/Tests/HistoryBaseline.sh`: `-O -whole-module-optimization`, macOS 13 target, 별도 진입점으로 빌드한다. AppMain/TestMain을 제외하며 기존 runner는 변경하지 않는다. AppDelegate 사본은 필요하지 않았다.
- `app/Tests/HistoryBaselineStorageProbe.swift`: Foundation 임시 교체 디렉터리 문제의 작은 재현. `HEJO_HISTORY_BASELINE && HEJO_HISTORY_STORAGE_PROBE`에서만 켜진다.
- `gate/tests/history_baseline.py`: 실제 Journal/AuthStore/GateServer.websocket을 임시 홈·loopback에서 실행한다. 부하의 최초 timeout 이후 정지하고 기존 timeout 기록이 있는 출력 경로의 재실행을 거부한다. `--semantic`은 작은 fixture만 두 번 실행한다.
- `gate/tests/history_baseline_semantics.py`: 가짜 직원 3명, 단체방 2개, 직접방의 결정적 17개 사건. 질문/승인 답변/닫힘, 생각 중→완료 편집, 메시지·방 삭제, 같은 시각, 오래된 스레드 새 답변, 한글/대소문자/공백/첨부 검색을 포함한다.

제품·schema·기존 시험 기대값·runner는 무변경이다. 삭제한 제품 경로와 운영 변경은 없다. 문서·증거는 기획 checkout의 공식 작업 폴더에 있고, 신규 시험은 배정 worktree에 있다. 다른 작업의 비추적 문서나 성능 코드는 편입하지 않았다.

## 격리 결함의 원인과 처분

초기 sandbox는 임시 fixture 루트 외 모든 쓰기를 막았다. 실제 LocalStore.save의 Foundation `createFile`이 false를 반환해 GateFailure.storage가 발생했다. 같은 정책에서 Data.write/POSIX open은 성공했다. Foundation의 itemReplacementDirectory는 Darwin의 시스템 임시 위치에 `TemporaryItems/NSIRD_<실행파일>_*`를 만들며 TMPDIR만 바꿔도 이 경로가 바뀌지 않았다.

하네스 sandbox에 **해당 하네스 이름의 NSIRD 경로와 그 부모 디렉터리 자체만** 추가했다. 운영 지원 폴더 읽기 금지, fixture/허용 교체 경로 밖 쓰기 금지, loopback 외 송신 금지는 유지한다. `storage-probe.json`은 이전 정책의 createFile 실패와 수정 정책의 성공, 두 정책 모두 외부 가짜 경로 쓰기 차단을 기록한다. 실패한 정책이 성공으로 판정되지 않도록 양성·음성 probe를 함께 검사한다. 운영 지원 폴더를 쓰도록 허용한 해결이 아니다.

필요한 대역은 메모리 credential 저장소, 외부 Telegram 상태 조회의 오류 응답, 작은 시험의 회원 상태 fetch/push뿐이다. 실제 인증·기록장·문 websocket·앱 저장/수신 로직은 그대로 실행한다. BoundedWebSocket.send_str 하위 클래스는 부모 전송을 그대로 호출한 뒤 frame/UTF-8 payload byte 수를 세는 관측 장치다. Hermes 본체/외부 플랫폼/운영 LocalIngress·maintenance는 실행하지 않는다. 전송량은 WebSocket/TCP 헤더가 아닌 JSON payload 기준이다.

## 고정한 의미 기준과 측정 한계

`evidence/task01/semantic.json`이 이번 코드 기준의 고정 결과다. 두 실행의 semantic 배열은 완전히 같다. 고정 원시 시각은 2026-01-01 UTC이며 24시간 경계도 관측한다. ID·본문·순서·읽음·알림·종·확인·체크·검색·복사 결과는 제품 코드에서 관측했고 새 조회 알고리즘을 만들어 기대값으로 쓰지 않았다. 시간/기기별 측정 필드와 credential/device의 임의 프로토콜 값은 semantic 배열에 넣지 않는다. 회원 상태는 첫 수신 전후를 모두 기록하며 표본 입력과 명시적 체크 조건은 신규 Python/Swift 파일에 있다.

기본 기능 체크는 삭제 글·방 부재, 확인/체크/음소거 변경, 회원 상태 수신 여부, 링크 왕복 및 실제 View 선택, 실제 편집기 입력을 독립된 fixture ID/값으로 확인한다. 같은 결과 두 번이라는 사실만으로 누락된 행동을 통과시키지 않는다. 이후 제품 구현에서 이 기준 파일을 새 결과로 덮어써서는 안 되며, 비교 방식·기준 변경은 기획 담당 권한이다.

| 부하 | 결과 | 해석 |
|---|---|---|
| 1,000개 짧은 글 warm-up | 120초 timeout | 앱 프로세스 종료, 첫 부하 중단 경계 |
| 1,000개 본 측정 5회 | 미실행 | timeout 뒤 중단 |
| 10,000개 warm-up+5회 | 미실행 | 같은 최근 1,000개 내용, 과거만 증가하는 fixture는 생성 코드로 정의됨 |
| 긴 단일 스레드 10,000개 warm-up+5회 | 미실행 | timeout 뒤 중단 |

부하 결과의 원본은 `load.json`이며 작은 의미 시험의 지연은 부하 통과 수치가 아니다. timeout 표본의 첫 표시/입력/CPU/RSS/최종 cache/frame/byte 수는 완료 파일이 없어 **미수집**이다. 임의로 120초 또는 작은 시험 값으로 채우지 않았다. 실행 중 읽기 관측에서는 가짜 캐시에 31개 프레임/8,144 bytes가 있었으나 시계·전체 자원 표본을 동반하지 않은 중간 관측이므로 수락 성능 지표로 쓰지 않는다.

부하에 사용한 Swift·빌드 스크립트는 이전 checkpoint SHA-256과 일치하도록 복원하여 `load-source/`에 보존했다. Python driver는 hash가 확인된 이전 checkpoint 소스에 당시 격리 수정만 적용해 복원했다. 실행 시 저장한 바이너리 hash는 load.json에 있다. 현재 semantic용 바이너리는 후속 계측 추가본이므로 서로 다른 실행 hash를 혼용하지 않는다. 부하 바이너리 자체는 보존하지 못했고 소스/빌드 조건으로 재현 가능한 기록을 남겼다. 재현 가능성이 부하 재실행 허가는 아니다.

## GAP-HH-01 적용 관계

[확인] 성능 커밋 `221e84082a4230caca6b450cb3b2e0ee9d085ee8`은 현재 HEAD 조상이 아니며 해당 커밋을 포함하는 브랜치는 `role-workflow/20-60f149af`다. 현재 ConversationModel/ConversationController는 **그 성능 커밋의 부모와 바이트 차이가 없다**(`gap-checks.json`, diff 종료 0). 성능 커밋 대비 현재 diff는 추가 43/삭제 161이며 성능 변경의 반대 방향과 일치한다. 따라서 현재 기준 tree에서는 이 두 파일의 최적화가 미통합 상태다. 동등 최적화가 현재 해당 파일에 적용됐다는 증거는 없다.

기획 checkout의 기존 hejo-performance 명세와 기존 작업 handoff/verdict는 조사 출처로 해시를 남겼다(`gap-sources.json`). 기존 verdict 최신 부분은 플러그인 공개 승인까지 확장된 작업의 기록이며 현재 제품 tree의 적용 증거를 대신하지 않는다. 기존 성능 수치를 현재 기준으로 재사용하지 않았다. 기준 선택·통합 여부는 TASK-02에서 결정해야 하며 자동 merge/cherry-pick은 하지 않았다.

## 소비자·대체 조회 대응

직접 접근의 전수 검색 근거는 `app-consumers.txt`, 문의 records 접근 함수 목록은 `gate-consumers.json`이다. 모델 내부의 bare messages 및 전달받은 messages 배열의 사용도 실제 코드로 확인했다. 아래 대체 조회는 **기획 검토 입력**이며 새 제품 계약이 아니다.

| 원래 책임·소비자 | 현재 의미·필요 범위 | 부분 조회에서 필요한 것 | 의미 기준/기존 시험 |
|---|---|---|---|
| LocalStore.init/append/redact/hasFile, Model.init/apply | 전체 연속 사건·복구·삭제 접기 | snapshot/live cursor 구분, 삭제 사실·파일 가시성 조회 | LocalStore, ConversationTests, RoomsTests |
| Model.threads/timeline | 최초 제목·최신 preview·latestSeq 순서, 전체 스레드 | 제한 목록 요약 + 내부 본문 페이지 | ConversationTests, ThreadToolsTests |
| Model.sidebar/homeThreads/displayRooms/header | 방·홈 범위 최신성/순서/구성원 | 범위별 집계와 요약. 홈 정렬은 방 스레드 정렬과 다름 | HomeRoomTests, WorkspaceTests |
| unread/markAllRead/enterRoom/seedUnseenRooms | 직원 원본 seq, 생각 중 제외, ringing 앞 read cap, 최초 회원 상태 경계 | 회원 상태 revision에 맞는 읽음·종 집계. 미로딩을 0으로 초기화 금지 | ConversationTests, MemberStateTests |
| assessment/bell/confirm/check | 전체 timeline의 질문·승인·완료, 본문 hash별 체크 | 상태 계산의 단일 책임과 메시지 revision/원본 seq | ThreadToolsTests, WorkspaceTests |
| WorkspaceTools.notices/readAllNotices/markAlertSeen | 미응답 질문, 24시간 알림, 읽음/확인/종 | 방·홈 집계와 알림 대상 ID 조회 | WorkspaceTests, HomeRoomTests |
| WorkspaceSearch.groups/sidebar, View.search/revealSearch | 전체 본문·첨부명·이름·상태 검색, 상한 적용 후 묶음, 비동기 취소 | 서버 검색/결과 위치 조회; 현재 후보 상한·정렬·query generation 보존 | WorkspaceTests |
| View.refresh/loadOlder/streamReveal | Window 표시 확대, 전체 메시지 스트리밍 탐지 | 요청 상태·페이지·anchor와 live 스트리밍 분리 | ConversationTests, ConversationUpdateTests |
| ThreadTools.copy/link, AppDelegate.followLink/View.openFromBubble | 전체 복사·room/thread 이동 | 명시적 전체 복사 조회 및 미로딩 대상 구간 조회 | ThreadToolsTests, WorkspaceTests |
| Controller.timeline/threads/pending/receive | pending echo, client_msg_id ACK, reconnect sync_done의 미확인 전송 판정 | 최근 본문만 받아도 개별 ACK/재접속 확인을 별도로 조회해야 함 | ConversationTests, BubbleReplyTests |
| Controller.checklist/fileURL/islandInput | 메시지 존재·첨부 연결·확인 상태 반영 | ID별 현재 상태·첨부 권한 조회 | ConversationTests, DownloadsTests |
| AppDelegate.refreshPetActivity/BubbleReveal.update | 초기 replay 이후 fresh 알림, reminder 대상 존재·읽음 | history를 live 알림으로 발행하지 않기. 미로딩 ID를 삭제로 보아 reminder 제거 금지 | BubbleReplyTests |
| IslandModel.update/presentation | 질문 전체·작업 뒤 새 답·highSequence | 질문 집계와 live 완료 이벤트 분리 | IslandTests |
| TodoDrawerModel.snapshot/reveal | 알림 카드 중복 제거, 마감 알림의 메시지 연결 | 미로딩 메시지를 ‘연결 없음’으로 확정하지 않고 ID 조회 | TodoDrawerTests |
| WorkspaceViews.NoticeChip | 파생 notice.messages의 개수·표시 | notices 계약을 소비; 별도 원본 불필요 | WorkspaceTests |
| GateHTTP.cachedFile | records의 등록·삭제 관계 | 서버 현재 첨부 허용 여부, 로컬 가용 상태 구분 | DownloadsTests |
| Journal._recover/append/page/message | 원본 전량 보관·삭제/편집 접기·연속 replay | 원본 유지, 재생성 가능한 조회 인덱스. 최근 50글마다 message 전수스캔 금지 | gate/tests/test_boundaries.py, test_threads.py |
| adapter deletion/branch/latest_employee_message/first_thread_message/receive | 삭제 복구·분기·직원별 조회·중복 client ID·대화 문맥 | 서버 내부 전체 원본 접근 유지 가능; 앱의 전체 수신을 요구하지 않음 | test_threads.py, test_employee_query.py, test_owner_query.py, test_report_query.py |
| rooms.recipients/room_context, context.conversation_lines | 스레드 주인·방 문맥, 길이 제한 | 서버 내부 책임 유지 | test_rooms.py, test_answer_targets.py |
| files.registered/cleanup | 원본에 근거한 첨부 권한·정리 | 유지. 앱의 부분 캐시를 권한 원본으로 사용하지 않음 | test_boundaries.py |
| local.post/authored/thread | 중복·작성자 확인·서버 전용 스레드 조회 | 기존 내부 계약 유지 또는 명시적 조회 인덱스 공유 | test_extensions.py |
| telegram.receive_external/reply_thread/anchor | 중복 외부 글·답장 대응·앵커 | 서버 내부 원본 접근 유지; 운영 Telegram 실행 없음 | test_extensions.py, telegram_settling.py |

## 최소 응답 후보와 열린 계약

[제안] 문이 원본 기록장을 접어 방/홈 요약, 스레드 목록 페이지, 스레드 내부 페이지, 전체 검색, ID/링크 위치, 명시적 전체 복사, 전송 확인 조회를 제공한다. 허브에 대화 사본을 두지 않는다. 예시 구조는 다음과 같으며 schema 확정본이 아니다.

```json
{"snapshot":{"journalSeq":100,"memberRevision":3},"scope":"fixture-room","items":[{"thread":"fixture-thread","title":"질문","preview":"최근 답","latestSeq":100,"originalMaxSeq":98,"unread":2,"questionMessage":"fixture-message"}],"next":"opaque-cursor","complete":false}
```

- 정렬: 직접방 스레드 latestSeq, 홈의 마지막 시각/ID, 검색 exact/시각/key 등 현재 각 함수의 기준을 분리한다. 하나의 공통 정렬로 바꾸지 않는다.
- 커서: 서버/회원/방·쿼리/정렬/snapshot에 묶인 불투명 토큰. 이전 페이지 위치와 live 적용 완료 seq는 서로 다른 필드여야 한다. 기간·만료·삭제 중 재시작 계약은 미확정이다.
- 버전·오류·호환: 기능 협상, 지원하지 않는 서버, snapshot 만료/변조/삭제/권한/과대 응답을 명시한다. 오류를 빈 페이지로 만들거나 무음 전체 다운로드로 우회하지 않는다. 구 앱/신 서버·신 앱/구 서버의 정확한 정책은 TASK-02 결정 대상이다.
- 회원 상태: 읽음·종·확인·체크·음소거·홈 구성은 기존 허브 회원 상태가 원본이다. 집계의 journalSeq와 memberRevision 관계, 계산에 필요한 제한된 상태 전달/조회 방식, 미수신/지연 시 표시를 확정해야 한다. 서버에 두 번째 회원 원본을 만들지 않는다.
- 바이트·항목·긴 단일 스레드 상한, 절대 응답 예산, 캐시 세대 전환·실패 복구·snapshot/live 경계는 아직 열린 항목이다. 본문을 전부 요약에 숨겨 전달하는 해결은 아니다.

## 검증·위험·검토 요청

정확한 실행 명령·종료 코드·소스/입력/바이너리 hash 및 로그는 `evidence/task01/checkpoint-final.json`을 따른다. 별도 빌드, 기본 시험 타깃 compile/link, 기본 플래그에서 하네스 비활성 typecheck, 작은 의미 2회 비교, schema 검사, 가짜 홈 개인값 검사 및 신규 파일 정적 검사를 구분했다. 기존 전체 회귀는 제품 무변경 단계의 인계 조건에 따라 강제하지 않았고 실행했다고 주장하지 않는다.

mutation 성격의 격리 검사는 이전 정책 실패/수정 정책 성공 및 외부 쓰기 거절을 직접 확인했다. 제품 알고리즘 mutation은 제품 무변경 제약 때문에 수행하지 않았다. 하위 에이전트는 사용하지 않았다.

수준 2는 자격/회원 상태/외부 플랫폼 대역 부분, 수준 3은 실제 문 websocket·Journal·LocalStore·AppKit 실행 부분에 해당한다. 실제 맥북 재설치/물리 입력/운영 규모/운영 알림/배포는 미실행이며 수준 4로 표현하지 않는다. timeout에서 미수집된 지표와 실제 복사 시 OS pasteboard 동작은 확인하지 않았다(복사 문자열만 관측).

검토자는 timeout 정지 유지, semantic 기준의 충분성, 회원 상태·ACK·reminder 소비자의 누락 위험, GAP 미통합 기준 선택, snapshot/live 계약을 특히 검토해 달라. 일부 지표 미수집을 이유로 부하를 재실행하려면 먼저 기획 재검토가 필요하다. 이번 결과로 제품 변경을 시작하지 않는다.

## 검토 대상 코드 상태

검토 커밋: `55fb8a56ebbd30752d19aa8160d852d498be58f3`, 브랜치 `role-workflow/23-d84e08ca`. 기준 대비 변경 파일은 위 신규 시험 6개뿐이며 제품 diff는 0이다. 커밋 후 worktree는 깨끗함을 확인했다. 푸시 대상 확정·승인 요청·원격 쓰기는 하지 않았다. TASK-01 검토 결과에 따라 TASK-02를 진행해야 한다.

## V-HH-01 재현 정보 보완

[확인] 기존 환경을 재사용해 작은 의미 시험만 실행했다. 하네스 변경·설치·빌드·새 커밋은 없으며 검토 커밋은 `55fb8a56ebbd30752d19aa8160d852d498be58f3` 그대로다. 구현 worktree의 비추적 `app/.build/history-baseline-env.sh`에 실제 기존 Python, Hermes 모듈 검색 경로, Sparkle 경로 및 설치/bytecode 방지 변수를 기록했다. 개인 경로는 이 로컬 파일에만 둔다. 검토자는 반드시 배정 구현 worktree 루트에서 이 파일을 source한다. 다른 기본 Hermes venv를 대신 선택하지 않는다.

[확인] Python 3.14.7 / macOS 27.2 / arm64, aiohttp 3.14.3, jsonschema 4.26.0. 직접 의존 패키지 버전과 필수 import 목록은 [환경 영수증](evidence/task01-r1/environment.json)에 있다. 임시 가짜 HERMES_HOME을 설정한 별도 프로세스에서 aiohttp·jsonschema·hermes_constants·gate.auth·gate.journal·gate.server 및 하네스 모듈 import가 모두 성공했다(종료 0). 서버/앱 실행 전에 검사했다.

실행 cwd는 배정 구현 저장소 루트다. 아래 `history_evidence`는 공식 작업 문서 폴더의 `evidence/task01-r1`로 설정한 로컬 경로 변수다. 독립 검토 재실행은 다른 새 증거 폴더를 사용하여 이번 결과도 보존한다.

```sh
source app/.build/history-baseline-env.sh
"$HEJO_PYTHON" -m gate.tests.history_baseline --semantic --binary app/.build/history-baseline --output "$history_evidence"
```

[확인] 명령 종료 0. [새 원시 결과](evidence/task01-r1/semantic.json)의 두 실행에서 각각 30개 의미 snapshot을 수집했고 불변조건도 통과했다. 새 두 배열 각각을 기존 동결 파일의 두 배열 각각과 직접 비교한 네 조합 모두 일치한다. 전체 JSON에는 타이밍 등이 있어 파일 hash 자체가 같아야 한다는 판정을 하지 않았다. [비교 기록](evidence/task01-r1/comparison.json)에 두 파일 hash, 배열 수와 일치 결과를 기록했다. 기존 동결 semantic SHA-256은 `d466f524ca9dfa73fbba37850453a4efadbc8f9d2b3953f7308597adb5c0a281`로 유지됐다.

[확인] 실행 전 [before.json](evidence/task01-r1/before.json)의 소스 6개·실행 파일 3개 hash가 기존 checkpoint-final과 일치했다. 실행 후 모두 불변이며 작업 전후 git 상태는 clean, HEAD도 동일하다. 기존 task01 증거 전체의 파일별 hash를 전후 비교하여 load.json·복원 소스·동결 기준 포함 불변을 확인했다. semantic stdout/stderr는 `evidence/task01-r1/semantic-run.log`(출력 없음), 실제 종료코드는 `semantic-exit.txt`에 기록했다.

[미실행] 부하/warm-up 재실행, 전체 회귀, 재빌드, 운영 설치, 제품 변경, TASK-02 이후 구현, 푸시. V-HH-02·03 및 전체 제품 완료 판정은 이번 보완 범위 밖이다. 검토자는 로컬 환경 매핑과 새 동결 배열 비교 증거를 검토하여 V-HH-01 수락 여부를 판정한다.

## TASK-03 착수 전 승인 기록 불일치

[보류] handoff v4와 plan-review 및 호스트 상태를 읽기 전용으로 대조했다. 호스트는 실행 중 상태지만 기록된 검토는 TASK-01 v3의 3회 APPROVED(`1a4beef342a15aee5ce49483ad6b4a3c0e0992cba0fc6831f954ba0167935521`)다. handoff v4는 새 계약의 G3·제품 변경 승인을 대기로 명시하고 이전 승인의 재사용을 금지한다. 최신 전달 지시도 새 계획 검증·승인 후 실행을 조건으로 하므로 이번에 제품 구현을 시작하지 않았다.

[확인] HEAD `55fb8a56ebbd30752d19aa8160d852d498be58f3`, git status --porcelain 출력 없음(각 종료 0). [착수 확인 기록](evidence/task03/approval-gate.json)에 확인한 인계 hash와 이전 승인 식별자를 기록했다. 제품·schema·하네스·호스트 상태 변경, 시험·부하 실행, 커밋·푸시 없음. 기획 담당이 새 TASK-02/TASK-03 계획 검증과 승인 기록을 확정하여 다시 인계해야 한다.

## 직접 구현 체크포인트 1 — TASK-03 조회 기반 (자체 점검)

사용자가 기존 기획 대화에 제품 구현·시험까지 직접 수행하도록 명시했다. 자동 역할 인계는 재시도하지 않는다. 이 절은 독립 검증/제품 완료가 아니라 직접 구현의 중간 결과다.

기준 `55fb8a56ebbd30752d19aa8160d852d498be58f3` → `6cb267c764dfba0195242fdc5b125c1a8789144d`, 배정 브랜치 role-workflow/23-d84e08ca. 변경은 gate/history.py, gate/journal.py, gate/tests/test_history_index.py 세 파일이며 커밋 뒤 clean이다.

- 기록장 recover/commit 경계에 현재 메시지 인덱스를 연결했다. original seq와 수정 revision 분리, message/thread/room 삭제 tombstone, owner client_msg_id 전송 확인을 제공한다. 기존 journal 형식·message/replay 계약은 바꾸지 않았다.
- 연결 수명의 HistorySession에 제한 페이지·불투명 cursor·context/key 바인딩·TTL/개수/ID 메모리 한도, 대형 본문의 서명된 조각 참조, 완전 복사 수집/최종 revision 확인을 구현했다. 페이지를 재시도할 때 본문 크기가 바뀌어도 ID membership은 같고, 큰 본문은 contentRef로 분리한다. 서명 비밀은 클라이언트에 전달하는 session token과 별개다.
- 아직 HTTP/WS에 연결하지 않았다. capability 광고·새 앱 모드·회원 context 계산·집계/검색·캐시/UI 전환은 미구현이다. 이 커밋만으로 앱 초기 수신량이나 응답성이 개선됐다고 주장하지 않는다.

자체 시험 10개 및 기존 thread/boundary 25개, 합계 **35 passed**, 종료 0. 실제 Journal fsync/recovery 및 기존 서버 loopback 경로를 사용했다. 보호 경계는 50/1/끝 페이지, 조회 중 edit/delete, retry ID 안정성, 타 session/context cursor 거절·TTL·용량, 큰 본문 조각/수정 충돌, 미완료 복사/최종 revision, 실패한 disk commit의 인덱스 미게시다. 기존 os.write 실패 주입으로 저장 경계를 검사했다. 알고리즘 mutation은 아직 미실행이며 전 기능 통합 전 검증 범위에 남긴다.

재현 환경: 기존 HEJO_PYTHON/PYTHONPATH 매핑 유지. 기존 환경에 pytest 및 pip가 없어 최초 실행은 각각 종료 1이었다. 운영 환경을 변경하지 않고 uv pip --target app/.build/history-test-deps로 pytest 9.2.0·pytest-asyncio 1.5.0 및 의존 4개를 로컬 빌드 폴더에 설치했다. 이 위치를 PYTHONPATH 맨 앞에 추가한다. 임시 시험 기반 경로가 긴 기본 실행은 adapter.connect fixture에서 20 error/5 pass였고 짧은 임시 --basetemp에서는 통과했다. 내부 원인을 단정하지 않으며 실제 최종 명령·결과를 남겼다. import 정리 중 발생한 IndentationError는 수정 후 재검사했다. 기존 anyio 플러그인의 pytest 별칭 폐기 예정 경고 1건은 남아 있다.

증거: `evidence/task03-direct/checks.json`, regression.log, whitespace.log, private-scan.log. 실제 명령/종료코드·커밋 전 최종 소스 hash 포함. 전체 저장소 개인값 검사는 가짜 --home에서 종료 0, 신규 두 파일 정적 패턴 별도 검사도 0건이다. 가짜 명부/금고 검사는 실제 개인값 전체 부재를 보증하지 않는다. diff --check 및 staged diff --check 종료 0. 부하/warm-up·운영·맥북·푸시 없음.

다음은 같은 대화가 HTTP/WS 인증·session 연결과 회원 상태/집계/검색 계약을 완성한다. 구현 단계의 토큰/완료 문구를 제거해 승인 우회한 것이 아니라 사용자의 직접 역할 변경을 따른다. 제품 전체 최종 독립 검토와 성능·맥북 조건은 아직 충족하지 않았다.

## 직접 구현 체크포인트 2 — 인증된 조회와 의미 집계 (자체 점검)

- 기준 `6cb267c764dfba0195242fdc5b125c1a8789144d` → `68bb25bbbfeb7d2c43f0e0bf8dc173b2a76d1cb6`, 배정 브랜치 `role-workflow/23-d84e08ca`. 사용자 직접 구현·시험 선택에 따라 같은 대화에서 작업했다. 별도 검토자·독립 검증을 사용하지 않았다. 커밋 후 worktree clean.
- `gate/server.py`의 기존 인증·WS에 history session을 연결했다. history-v1은 head 순간값 이후 live만 받고 기존 feature 없는 연결은 replay를 유지한다. 연결/기기 바인딩, 끊긴 session 거절, context 두 세대, 요청/응답 크기 경계와 종류별 요청 조합 검증을 추가했다. 기존 리스너·journal 저장 형식·명령 쓰기 경로는 유지한다.
- `gate/history_queries.py`는 현재 기록장 projection과 회원 context로 전체 스레드 요약·unread·질문/알림·읽음 변경안·groups/sidebar 검색을 계산한다. 부분 메시지 배열로 집계를 대체하지 않는다. 읽음 변경은 서버에 저장하지 않고 첫 snapshot의 변경안·head를 후속 페이지에서도 유지한다. scope 밖 ID/receipt는 노출하지 않는다.
- messages와 key resolve는 anchor를 포함하는 페이지 및 실제 root 요약을 반환한다. `newerCount`는 anchor 뒤 아직 내려받지 않은 snapshot 항목 수다. older `complete`가 최신 쪽까지 전부 받았다는 뜻은 아니다. 검색 cursor에서 현재 조건에서 빠진 항목은 `removed:true`이며 실제 메시지 삭제를 뜻하지 않는다.
- 제목/preview의 Swift 표시 문자 단위를 보존하기 위해 `regex`의 grapheme cluster 분리를 사용한다. `gate/requirements.txt`, plugin 요구 검사, README에 의존성을 선언했다. 시험용 패키지는 무시되는 worktree build 폴더에만 설치했으며 운영 Python 환경은 수정하지 않았다.
- 보호 시험: 실제 HTTP/WS 초기 replay 배제/구 앱 호환/live 연속성, 인증 기기 불일치·연결 종료, context 교체·크기/잘못된 JSON, 미로딩 자료의 집계/검색·고정 읽음 계획, 검색 membership 탈락과 삭제 구분, anchor/root/잘못된 조합. 순수 시험은 원본 seq 읽음·24시간·answer_to·표시 문자·검색 후보 200/30 경계를 검사한다.
- 검증: `evidence/task03-transport-final/checks.json`의 명령·종료코드·소스 hash는 위 커밋과 대조 완료. 새 조회/인덱스/전송 시험과 기존 threads/boundaries 합계 **46 passed**, 종료 0 (`regression.log`). anyio의 pytest 별칭 폐기 예정 경고 1개는 기존 시험 도구 경고로 기록하며 실패를 무시하지 않았다.
- 독립 기준 비교: `history_query_oracle` 종료 0, 원래 동결 Swift 결과의 최종 상태 관측 **11개**와 제목/preview/최신 seq/unread/assessment/notices/home 순서/groups/sidebar 결과가 일치 (`oracle.json`, `oracle.log`). 동결 snapshot의 회원 상태를 입력으로 사용했으므로 회원 상태 전이 자체의 동등성 증거는 아니다. 원본 30개 전부 비교·실맥북 검증으로 표현하지 않는다. 동결 semantic 파일 SHA는 변하지 않았다.
- JSON schema 정합성, 소유 11파일 정적 개인값 패턴 검사, fake home의 scan_private, diff whitespace 모두 종료 0. fake home 검사는 실제 명부·금고 개인값 부재를 보증하지 않는다. 기존 `evidence/task03-transport/`는 이전 변경본의 시험 기록으로 보존하며 최종 증거와 혼용하지 않는다. 이번 범위 mutation check는 미실행이며 실제 네트워크 경계 시험·동결 비교를 사용했다. 후속 완료 검토 때 중요 회귀 방어의 mutation 검증은 남아 있다.
- **부분 구현**: room 검색의 Foundation locale 의미, 검색 snippet 동등성, 완전한 응답 schema와 모든 mode/scope 경계, capability 광고는 남았다. 서버가 아직 완전한 history-v1 지원이라고 광고하지 않도록 capabilities 경로는 미등록이다. 앱 cache/Controller/View와 모든 소비자 전환은 아직 하지 않았다. 초기 전량 수신 문제 해결·제품 완료·성능 개선을 주장하지 않는다.
- 다음: 같은 대화에서 남은 서버 계약/작은 비교 시험을 채우고 capability를 연 뒤 TASK-04 앱 전환을 진행한다. 서버 summary 메모리/검색 크기 상한과 live 중 무효화도 계속 확인한다. TASK-01 부하 timeout·나머지 17회 not_run 보존, 부하 재실행/운영 설치/푸시 없음. 기존 전체 회귀·실맥북 관측·운영 배포·독립 최종 검토 미실행.

## 직접 구현 체크포인트 3 — 검색 의미·지원 확인·앱 캐시 기반 (자체 점검)

- 기준 `68bb25bbbfeb7d2c43f0e0bf8dc173b2a76d1cb6`에서 서버 검색/응답 계약 커밋 `0fa7154`, 앱 캐시 커밋 `f9c6e7ae23894e4a773cd3216bad1a2edb3aab1c`까지 구현했다. 같은 대화에서 직접 수행했으며 별도 구현자/검토자 없음. 커밋 후 worktree clean.
- room 검색을 본문·현재 클라이언트 locale·스레드 최신 seq 순으로 구현했다. groups/sidebar의 snippet은 기존 WorkspaceSearch 알고리즘과 비교했다. context locale·room/home 조합 거절, 공개 capabilities 및 응답 메타/summary schema를 추가했다. CoreFoundation이 없는 환경은 history 지원 광고를 하지 않는다. 상세 결정/한계는 protocol의 체크포인트 3 절이다.
- 실제 Swift 함수와 21개 문자열 사례×4 locale×검색/현재 locale 검색/snippet의 **252개 비교 일치**. 처음 ICU와 자체 변환의 불일치를 발견하고 CoreFoundation 호출로 수정했다. 이는 이 작은 corpus의 근거이며 모든 Unicode/OS 버전 조합의 증명은 아니다. PyICU 빌드 비교는 로컬 무시 폴더에서만 수행했고 제품 의존성·운영 환경에는 추가하지 않았다.
- `HistoryCache.swift`: 계정 식별자 hash별 `cache/history-v1/`에 현재 메시지 사본을 두며 기본 500개/32MiB 상한과 LRU 퇴거, revision 거절, tombstone 보존, 재시작 index 복구를 제공한다. body는 접근할 때 읽는다. 기존 frames.jsonl·회원 상태·초안·자격·live seq를 읽거나 저장하지 않는다. 아직 LocalStore/Controller에서 활성화하지 않은 TASK-04 기반이다. 기존 전량 replay/캐시 읽기는 앱 소비자 전환 때 교체할 예정이며 이 상태가 제품 개선 완료는 아니다.
- 별도 `HistoryCacheHarness.swift`는 HEJO_HISTORY_CACHE_TEST로 격리했다. 작은 2칸/1KiB 시험 한도를 주입하여 3개 메시지로 퇴거·최신 revision·삭제·과대 body 거절·재시작·계정 분리·legacy 보존을 확인했다. 기본 플래그 typecheck도 종료 0이다. 500개 파일 부하 시험이 아니며 원래 부하 금지를 우회하지 않았다.
- 최종 증거 `evidence/task03-search-cache/checks.json`: 새/기존 관련 pytest **49 passed**, 종료 0. Foundation 비교 252/252, 이전 동결 관측 11개 비교, 캐시 build/run/default typecheck, schema·소유 파일 정적 패턴·fake home scan_private·whitespace 모두 종료 0. 1개 anyio 폐기 예정 경고는 기존 도구 경고다. source hash는 최종 커밋과 직접 대조했다.
- 남은 작업: GateClient capability preflight/history session/HTTP 취소·응답 디코드·receipt, LocalStore legacy 읽기 차단/새 cache 연결, Model의 server summary·read plan 소비, Controller 초기 제한 요청·dirty 병합·재연결·pending 처리, View 상단 스크롤/anchor, 검색/알림/펫/서랍/링크/복사 등 소비자 전환. native 검색 지원 여부·응답 행 검증도 앱 계약과 함께 확인한다. 앱 전체 빌드/회귀·실맥북·독립 최종 검토 미실행. 부하 재실행·운영 설치·푸시 없음. 다음도 같은 대화가 직접 진행한다.

## 직접 구현 체크포인트 4 — 앱 history 통신·legacy 격리 (자체 점검)

- 기준 `f9c6e7ae23894e4a773cd3216bad1a2edb3aab1c` → `ca6a7f0b1d117449658ed47b043cdf670de5fc12`, 배정 브랜치 유지, 커밋 후 clean. 같은 대화에서 직접 구현·시험했다.
- `GateClient`에 history 모드의 capability preflight, welcome session/head 검증, 별도 메모리 liveSequence, 순서 불연속 거절 및 재연결 경계를 추가했다. HTTP page through를 live seq로 쓰지 않는다. 동기식 `onHistoryFrame` 소비가 성공한 뒤에만 liveSequence를 전진한다. history 모드에서는 sync_done/legacy append를 거절한다. 서버 404/지원 버전 불일치는 updateRequired로 끝나며 WS·전량 replay로 우회하지 않는다.
- `HistoryHTTP`는 기존 GateRedirectPolicy를 공유하여 리디렉션을 따르지 않는다. 요청 10초, 응답 512KiB 수신 중 제한, 인증된 session/epoch/context/request 확인, 종류별 행 검증을 수행한다. 지정 transient 네트워크 오류/503만 1회 재시도한다. copy query는 자동 재시도하지 않으며 content도 copy 소비자가 retry:false를 지정할 수 있다. 큰 본문은 임시 파일에 256KiB 조각을 쓰고 offset/total/revision/SHA-256 검증 후 JSON으로 읽는다. 임시 파일은 성공·실패 모두 정리한다. 모든 ref 자동 받기 기능은 없다.
- `LocalStore(historyMode:true)`는 legacy frames.jsonl을 열거나 repair/재생하지 않고, 주소 변경 때도 legacy 파일을 비우지 않는다. append는 명시 오류다. 인증 후 historyCache()로 주소·회원 계정(로컬은 credentialAccount)별 부분 캐시를 열 수 있다. 기존 회원 상태·초안·출입증 구조는 유지한다.
- **아직 앱 활성화 전이다.** LocalStore 기본값은 false이며 AppDelegate/Model/Controller/View를 전환하지 않았다. 이는 중간 구현의 전환 경계로, 소비자 이관 후 기본 실행 경로를 history로 전환하고 대체된 legacy 앱 경로를 정리해야 한다. 부분 messages로 unread/notices/assessment를 계산하는 현재 모델에 새 모드를 먼저 연결하지 않았다. 현재 배포 앱의 느림 해결을 주장하지 않는다.
- 새 `HistoryTransport.sh`/`HistoryTransportHarness.swift`는 별도 HEJO_HISTORY_TRANSPORT_TEST 진입점으로 모든 제품 소스를 컴파일하되 AppMain을 제외한다. 원래 HistoryBaseline 소스·바이너리·증거는 변경하지 않는다. 메모리 자격 저장소·임시 앱 홈만 사용하고 키체인·설치 앱을 건드리지 않는다.
- `gate/tests/history_transport_app.py`는 명시 실행 전용이다. 실제 Journal/AuthStore/GateServer → Swift GateClient/HistoryHTTP/LocalStore/HistoryCache 경로에서 직원 글 2개(하나는 20,000자)+live 1개로 최신/과거 페이지·contentRef 조립·live seq 분리·legacy 불변·cache 연결·gap 거절·잘못된 행 거절을 확인했다. 별도 구 서버 대역은 capability 404일 때 WS 호출 자체가 없음을 확인했다. 전송 확인 receipt의 Controller 처리·재연결 전체 UI는 아직 검사하지 않았다.
- 최종 증거 `evidence/task04-transport/checks.json`: 별도 Swift 전체 소스 build 종료 0, 실제 경로 시험 **2 passed**, 종료 0. fake home scan_private, 소유 신규 파일 정적 패턴 검사, diff whitespace, bash -n 모두 종료 0. 최종 소스 hash와 커밋 대조 완료. 컴파일에는 기존 AirportFinder/AppDelegate/ConversationView Swift 동시성 경고가 남아 있고, pytest에는 기존 anyio 폐기 예정 경고 1개가 있다.
- 중간 빌드 1회는 빌드 중 시험 소스를 수정하여 compiler의 input modified 검사로 실패했다. 최종 소스 고정 후 다시 빌드/실행했으며 해당 실패를 제품 시험 통과로 계산하지 않았다. 새 변경이 없는 기존 서버 49개 전체 검사는 이번에 반복하지 않았다.
- 남은 TASK-04: Model 서버 요약/집계·회원 context/read_plan 소비, Controller 초기 overview+threads+펼친 messages 한 페이지만 수신·dirty 병합·epoch/generation 취소·receipt pending·큰 본문 명시 열기, View 상단 스크롤/anchor/오류/미로딩 표시, 검색·알림·펫·서랍·링크·전체 복사·첨부 소비자 전환. 초기 읽음/알림 seed 및 fresh 판단은 서버 summary/context 준비 전 0/읽음으로 처리하지 않는다. 제품 모드 활성화는 이 소비자 전환과 함께 한다. 부하 재실행·운영 설치·푸시 금지 유지. 실맥북·성능·독립 최종 검토 미실행.


## 직접 구현 체크포인트 5 — TASK-04 Model의 부분 본문·전체 요약 분리

- 기준 `ca6a7f0b1d117449658ed47b043cdf670de5fc12` → 검증 커밋 `fbe63a35a55967923d0d85ec377b00f3c5b366c0`. 배정 구현 브랜치 clean. 변경은 앱 소스 5개와 기존 transport companion 시험 1개다. TASK-01 하네스·동결 증거와 서버 제품 소스는 무변경.
- `HistoryProjection`은 session 안의 서버 summary/totals/페이지 cursor/revision 상태다. 본문 preview를 가짜 ConversationMessage로 만들지 않는다. Model은 context 입력을 기존 MemberState.items에서 만들고, 서버 요약의 unread/originalMaxSeq/assessment/bell과 별도 본문 페이지를 받는다. pending/request ID는 본문 미로딩 때도 보존한다.
- 페이지 수신은 기존 live apply를 호출하지 않으며 live cursor를 올리지 않는다. 더 최신인 live 수정·삭제와 thread tombstone을 이전 페이지가 되돌리지 못하게 했다. contentRef와 missing을 삭제/완전한 본문과 구별한다. 현재 HTTP 수신 본문은 HistoryCache에 쓰며 resident 개수 500 제한을 적용한다. 전체 live/cache 수명과 resident bytes 제한은 후속 Controller 전환과 함께 마무리해야 한다.
- 읽음 intent는 기존 로컬 전체 messages 계산 대신 콜백으로 전달하도록 분리했다. 완성된 read_plan 적용 시 context/generation, 선택·가시성 intent 세대, 회원 ready를 확인하고 기존 MemberState.set을 한 번 호출한다. JSON 변경안뿐 아니라 기존 회원 항목과 합친 예상 document도 1MiB를 초과하면 적용 전 거절한다. 이 검사는 보수적인 클라이언트 사전 검사이며 허브의 정리/쓰기 규칙을 새 원본으로 만들지 않는다. **Controller의 모든 read_plan 페이지 수집/콜백 연결은 아직 미구현**이다.
- history 모드의 notices는 별도 서버 행을 소비하도록 분리했다. notices 페이지 공급·UI unknown/updating 표시는 아직 전환 전이다. 일반 제품 진입점은 여전히 historyMode:false이며 legacy 분기는 최종 소비자 전환 때 제거할 임시 공존이다.

### 직접 시험·한계

[evidence/task04-model/checks.json](evidence/task04-model/checks.json)에 실제 명령, 종료코드, 최종 source/binary hash와 로그가 있다. 별도 전체 Swift 소스 build 종료 0. 기존 경고(AirportFinder Sendable, AppDelegate monitor capture, ConversationView actor timer)는 남았다. 작은 실제 gate→Swift 시험 2개 종료 0(최종 1.59초). 메모리 자격·임시 앱 홈을 쓰고 기존 실제 Journal/AuthStore/GateServer/HistoryHTTP 경로에 Model을 추가했다.

직접 관측: 본문 0개일 때 summary messageCount=2/unread=2, 본문 1개 로딩 후 unread=2와 live cursor=2 유지. live 3 수신 뒤 Model에 합성 edit 4/delete 5를 주입한 경계 시험에서 과거 page를 다시 적용해도 최신 본문/삭제가 보존된다. 이 edit/delete 주입은 모델 경계 시험이며 실제 서버 edit/delete 전송 시험이라고 주장하지 않는다. 실제 서버 read_plan의 thread watermark=3을 선택 변경 뒤에는 거절하고 현재 intent에서 적용했다. 기존 MemberState outbox가 갱신되고 context가 무효화되며 이전 context 페이지가 거절된다. 잘못된 room 타입은 decoder가 거절하고 missing은 이미 보이는 본문을 삭제하지 않는다. 기존 unsupported server/preflight 차단 시험도 통과했다.

`git diff --check`와 신규 파일 포함 소유 6파일 정적 패턴 검사 종료 0. 가짜 홈 scan_private 종료 0이며 실제 개인값 전체 검사나 바이너리 검사로 확대 해석하지 않는다. 전체 회귀·mutation check·독립 검토·부하·운영 설치·푸시는 미실행. 자체 점검이다. 이번 단계는 제품 전체 완료 또는 성능 개선 확인이 아니다.

### 다음 직접 구현 경계

1. Controller에 초기 제한 조회, 단일 in-flight + dirty 병합, session/context/선택 generation 취소, 읽음 계획 전체 페이지 원자 적용, receipt pending을 연결한다. 기존 sync_done의 미확인 전송 자동 실패 처리를 새 모드에서 사용하지 않는다. 현재 readIntent 콜백은 아직 소비자가 없으므로 제품 모드를 켜지 않는다.
2. 기존 Sidebar는 전체 messages의 timestamp로 latest를 계산하고 서버 overview는 latestSeq만 제공한다. seq로 timestamp 정렬을 대체하면 의미가 달라진다. 사이드바 소비자 전환 전에 서버 전체 집계에 필요한 시각 필드를 기존 의미와 맞게 확정·시험한다. 아직 Sidebar 구현은 기존 상태다. 숫자 API의 미확인 0을 UI에서 실제 0으로 표시하지 않도록 optional totals/refreshing을 함께 사용한다.
3. View 상단 페이지 로딩·안정 anchor, 검색/알림/펫/서랍/링크/복사/첨부를 전환한다. `assessment.request/pending`의 optional 본문만으로 대기 여부를 판단하는 소비자는 requestID/pendingID와 명시 resolve로 바꾼다. resident body bytes, live cache 갱신/무효화와 paging window 퇴출도 완성한다.
4. 소비자 전환과 작은 실제 경로 시험을 마친 후 제품 history 모드를 활성화하고 대체된 legacy 앱 경로를 정리한다. 부하 재실행·운영 설치·푸시 금지를 유지한다. 같은 대화가 직접 계속하며 별도 담당으로 전달하지 않는다.


## 직접 구현 체크포인트 6 — TASK-04 Controller 제한 조회·읽음 계획

기준 `fbe63a35a55967923d0d85ec377b00f3c5b366c0` → `dc920b50496d8854c30e9f809cc3505d178055b0`, 배정 구현 브랜치 clean. 14개 제품/schema/시험 파일 변경. 공식 계약 보완은 [protocol](protocol.md)의 Controller 연결 절에 기록했다. 구현/시험은 같은 대화의 자체 점검이며 독립 검증이 아니다.

### 변경과 책임

- 앱 `HistoryCoordinator`는 Controller 소유의 비동기 조회 수명 관리자다. 초기 context→seed→전체 sidebar overview 메타데이터→현재 scope의 최근 threads/notices→선택된 한 thread의 최근 messages 순서다. 전체 본문을 선취하지 않는다. 입력/선택/session 변경은 작업 세대로 취소하고, live 변화는 단일 in-flight 작업 뒤 dirty 상태로 합친다. context 설치 중 추가 live가 오면 dirty context를 잃지 않는다. 전체 overview의 다음 알림 만료 시각을 보고 context를 갱신한다.
- readIntent 콜백을 연결했다. read_plan의 모든 cursor 페이지를 같은 context/through/intent 안에서 모으고 마지막에만 Model의 기존 MemberState.set 경로로 적용한다. 취소/실패 때 앞 페이지를 일부 저장하지 않는다. 초기 seed와 현재 보이는 방의 enter는 별도 의도로 처리한다. 회원 ready 전에는 자동 seed/읽음 계획을 실행하지 않는다.
- pending client_msg_id를 방별 50개씩 receipt 조회한다. accepted/deleted만 pending에서 제거하며 not_found·조회 오류는 자동 실패/재전송하지 않는다. WebSocket send 시작 뒤 불확실한 네트워크 오류도 pending을 보존한다. GateFailure처럼 전송 전 확정 오류는 기존 실패 경로를 유지한다. accepted receipt는 기존 followup/읽음/첨부 보관 후처리로 이어진다. 이 pending의 접속 단절·중복 ACK fault 조합은 아직 직접 시험하지 않았으며 소비자 전환 때 보강한다.
- history 모드에서는 표시 pause 중에도 welcome/live를 적용한다. pause 상태의 UI 통지와 reveal만 막으며 durable 프레임을 무한 배열로 쌓지 않는다. 기존 legacy 동작은 제품 전환 전까지 유지한다.
- sidebar overview의 latestActivity와 전체 unread/questions/alerts를 Model.sidebar에 연결했다. timestamp가 정상인 글을 edit해도 정렬 활동 시각은 바뀌지 않는다. home의 기존 seq 기준은 유지한다. `historyAggregatesReady`와 optional totals가 있으며 **View에서 미확정/갱신 중으로 표시하는 연결은 아직 남았다**.
- `overview`와 `read_plan(seed)`의 `scope=home,mode=sidebar`만 인증 명부 전체를 메타데이터 대상으로 삼는다. 본문/다른 읽음 action의 범위는 넓히지 않는다. 단일 완료 응답은 후속 cursor가 없으므로 snapshot을 보관하지 않는다. 다중 페이지와 copy는 8개/60초/8MiB 및 기존 cursor 재시도/최종 revision 확인을 유지한다. 기존 용량 시험은 단일 완료 페이지가 12번 반복되어도 축적되지 않는 경우와 copy 참조 8개 한도를 각각 검사하도록 현행 계약에 맞췄다.

### 직접 검증

[evidence/task04-controller/checks.json](evidence/task04-controller/checks.json)에 실제 명령·종료코드·최종 14파일 hash와 바이너리 hash를 기록했다. 최종 커밋 소스와 일치하고 worktree clean을 확인했다.

- 별도 전체 Swift 소스 build 종료 0. 기존 Sendable/actor 경고는 남았다.
- 서버 51개 시험 종료 0: history index/transport/query 및 threads/boundaries. 동일 실행에는 중간 앱 4개도 포함되어 로그는 55 passed다. 이후 앱만 바뀌어 최종 바이너리로 앱 4개를 별도 재실행했고 종료 0(4 passed)이다. 서버 파일은 그 사이 바뀌지 않았다.
- 최종 실제 앱 시험은 기존 preflight/HTTP/Model 2개와 실제 ConversationController 2개다. 표시 pause 상태에서 연결/초기 seed/최근 한 thread 수신을 확인하고, 명시 thread 읽음 뒤 live 새 글을 받으면 messageCount=3, unread=1, live cursor=3임을 확인했다.
- 51개의 짧은 스레드는 **50행 페이지 경계 의미 시험**이다. 부하/warm-up/성능 측정이 아니다. mark_all 두 번째 페이지에 실제 서버 503을 두 번 주입해 HTTP 재시도까지 실패시켰다. thread 읽음 키가 하나도 저장되지 않았으며, 명시적 두 번째 요청 후 51개 키가 함께 반영됐다. 부분 저장을 하지 않는 오류 경로를 실제 HTTP→Controller→MemberState로 확인했다.
- sidebar metadata/seed가 home 밖의 현재 명부 방을 포함하지만 다른 scope/mode/본문 요청은 400으로 거절되는 실제 HTTP 시험 통과. timestamp 유지와 invalid timestamp fallback의 작은 계산 시험 통과. schema 자체 검증 종료 0.
- git diff --check 종료 0. 신규 파일 포함 소유 14파일 정적 패턴 0건. 가짜 홈 scan_private 종료 0; 실제 개인값 전체·바이너리를 검사했다고 주장하지 않는다.

전체 회귀·mutation check·독립 검토·부하·운영 설치·푸시는 미실행이다. 오류 주입 시험을 mutation check로 표시하지 않는다. 제품 속도 개선이나 최종 완료 판정을 내리지 않았다.

### 다음 직접 작업

제품 진입점은 계속 `historyMode:false`다. 다음은 View/소비자 전환이다. 현재 View.threadContent는 본문 첫 행을 root로 가정하고 비어 있으면 preconditionFailure하므로 미로딩 summary 카드부터 구현해야 한다. rootPreview를 실제 메시지로 만들지 말고 explicit resolve/contentRef와 구별한다. NativeThreadList 상단 입력/안정 anchor와 threads/messages cursor를 연결한다. 현재 Coordinator는 초기/dirty refresh만 제공하며 상단 추가 페이지·명시 resolve/copy/search API는 아직 없다.

검색/알림/펫/서랍/링크/전체 복사/첨부 권한 확인을 서버 계약으로 옮기고, `historyAggregatesReady`와 실패/retry 표시를 UI에 연결한다. partial timeline을 빈/삭제된 thread로 판단하는 코드와 request/pending 본문 존재만으로 전체 상태를 계산하는 코드를 제거한다. LocalStore.hasFile의 legacy records 의존, live cache 갱신/무효화, resident bytes 상한도 마무리한다. receipt pending의 네트워크 오류·재접속·중복 ACK 시험을 보강한다. 마지막에만 제품 모드를 켜고 대체 legacy 앱 경로를 제거한다. 같은 대화에서 직접 계속하고 부하 재실행·운영 설치·푸시 금지를 유지한다.


## 직접 구현 체크포인트 7 — 부분 본문 화면·추가 페이지

- 기준: `dc920b50496d8854c30e9f809cc3505d178055b0`. 최종 커밋 `12096deefcc45ca9c5ddc7d43ecadb2d298e35b4`. 소스·바이너리 해시는 evidence/task04-view/checks.json을 따른다. 자체 점검이며 독립 검증이 아니다.
- 원문 없는 summary 카드와 실제 root를 분리했다. rootID가 없는 최근 페이지의 첫 답글을 root로 표시하지 않는다. 실제 rootRole을 summary/schema/클라이언트 검증에 추가하고 자동 답글 선택·날짜·정렬은 서버 요약을 쓴다. 미로딩 본문을 삭제로 판단하는 draft/선택 정리 경로를 차단했다.
- Controller 단일 요청 루프에 목록/답글 이전 cursor, 명시적 thread/root resolve, 개별 contentRef 읽기를 연결했다. 선택/회원/연결 변경 시 취소하며 중복 요청을 합친다. 원문 읽기는 자동 prefetch하지 않는다. onChange가 선택 세대를 바꾼 경우에도 대기열을 소비하기 전 다시 검사한다.
- 상단 사용자 스크롤과 이전 글 버튼을 연결했다. NativeThreadList는 보이는 카드/메시지 ID와 화면 offset을 보존한다. 갱신/실패/명시적 retry 표시를 추가하고 live 목록 갱신은 이미 받은 ID를 유지한다.
- 실제 loopback gate + Swift Controller + AppKit View 시험: 최근 50개에 root가 없는 51개 짧은 사건(원문 하나만 contentRef 경계 확인용), 50→51개 목록 cursor, 원문 resolve, root/답글 구분, scroll anchor 보존. 기존 read_plan 2페이지 오류 주입·원자 적용 및 live 시험도 함께 확인했다. 부하/처리량 측정이 아니다.
- 시험 보정: 목록 cursor 시험이 초기 home 화면을 alpha 범위로 잘못 단정해 1회 실패했다. 실제 선택 범위를 사용하도록 고쳤다. 제품 기대값을 바꾼 것이 아니며 최초 실패 로그도 보존했다. 최종 실제 결과는 checks.json 참조.

### 남은 작업과 활성화 경계

제품 `historyMode:false` 유지. 검색·알림·펫·서랍·링크/검색 anchor·전체 복사/첨부 소비자는 미완료다. 부분 본문을 전체 복사하지 않도록 history 모드 복사 버튼은 아직 비활성이다(legacy 모드 동작 유지). 전체 복사는 별도 copy 페이지/finalize/진행·취소 경로를 구현해야 한다. Sidebar 숫자의 unknown/updating 표시 전환, contentRef의 세밀한 행 위치/재개, 페이지 eviction 후 재조회도 후속 검증 대상이다.

receipt 재접속·중복 ACK 오류 주입, LocalStore.hasFile 제거, live cache 무효화와 resident bytes/pin·배치 캐시 저장이 남았다. 제품 모드 활성화·대체 legacy 앱 경로 제거는 이 소비자 전환과 작은 실제 경로 시험을 마친 뒤 수행한다. 원래 목표는 아직 부분 완료이며 맥북 실측/운영 설치/부하 재실행/푸시는 하지 않았다.


## 직접 구현 체크포인트 8 — 전체 복사·메시지 anchor

기준 `12096deefcc45ca9c5ddc7d43ecadb2d298e35b4`, 최종 커밋 `7e2608fc40bbfdb62a116dacb78a80ed24b58133`. 최종 변경본·검증 결과는 evidence/task04-copy/checks.json을 따른다. 자체 점검이며 독립 검증이 아니다.

- 전체 복사 버튼을 copy/finalize 실제 경로로 전환했다. 페이지별 copyRef/revision/count, 중복 ID와 cursor를 검증하고 마지막 finalize 뒤에만 클립보드를 쓴다. contentRef를 포함한 copy 수집은 자동 재시도하지 않는다. 진행량 표시와 취소를 제공하며 취소/실패는 기존 클립보드를 보존한다. 미로딩 요약 카드에서도 전체 복사를 요청할 수 있다.
- 본문은 일반 cache/resident에 합치지 않고 권한을 제한한 임시 조각으로 처리한다. 최종 텍스트 결합 뒤 finalize하므로 결합 중 변경도 최종 검증에서 거절한다. 최종 문자열의 메모리는 명시적 전체 복사 크기에 비례한다. 취소/실패/성공 뒤 조각 정리는 defer 경로다.
- ThreadTools.copy의 기존 header/본문 서식을 공유 함수로 분리했다. 원래 고정 문자열 기대값(링크·날짜·상태·첨부 간격)과 다중 페이지 실제 복사 결과를 함께 확인한다. 본문 decoder는 Model과 복사 경로가 공유하며 missing/deleted/contentRef를 완전한 메시지로 변환하지 않는다.
- 링크는 로컬 timeline 유무로 거절하지 않고 실제 resolve를 요청한다. 알림/서랍에서 이미 전달된 메시지 ID는 anchor query로 이동한다. 이전 페이지에도 같은 anchor를 보내고 newerCount가 남으면 최근 답글로 이동하는 버튼을 표시한다. 목록/펫/서랍 전체 자료 공급 전환까지 완료한 것은 아니다.

남은 범위: 서버 검색용 표시 모델 및 검색/Sidebar 결과 전환, 알림 전체 페이지·펫·서랍 집계, 첨부 권한/LocalStore.hasFile 의존, live cache 무효화·resident bytes/pin·배치 저장, receipt 재접속·중복 ACK 시험, Sidebar unknown/updating. 제품 historyMode:false 유지. 소비자 전환과 작은 실제 경로 시험 후 활성화·대체 legacy 제거를 수행한다. 부하·운영 설치·푸시는 미실행이다.

체크포인트 8 최종 검증: 전체 Swift 빌드 종료 0, 실제 gate/Swift/AppKit 6 passed(종료 0), 변경/신규 파일 AST·정적 개인값 패턴·가짜 홈 scan_private·diff 검사 종료 0. 소스 해시와 커밋 일치, worktree clean, TASK-01 semantic 해시 불변. 기존 서버 제품은 이번 단계 무변경이므로 이전 서버 전체 시험을 반복하지 않았다. 세부 로그와 미실행 범위는 checks.json에 기록했다.


## 직접 구현 체크포인트 9 — 서버 검색 표시/선택 전환

커밋 `33cb87872094308dbcd39f0c2e4f3e75ecf072f0` (이전 `7e2608fc40bbfdb62a116dacb78a80ed24b58133`). 배정 브랜치에서 12개 소스/시험/schema 파일만 변경, 커밋 뒤 clean. 독립 검증이 아닌 자체 점검이다.

- HistorySearchHit/Group은 body와 분리된 세션 표시 모델이다. 발신자·시간·첨부/처리상태 힌트와 rootSnippet을 서버가 제공한다. strict hit/group schema와 앱 행 검증을 보완했다. WorkspaceResults는 기존 서식을 공통 표시 행으로 렌더링하고 snippet을 완전한 메시지로 만들지 않는다.
- Workspace 검색창과 Sidebar 검색은 서버 요청을 사용한다. 검색어/session/context/live head가 바뀌면 취소하고 결과를 버린다. 실패/갱신을 빈 결과와 구분하고 명시 재시도를 제공한다. 전체 검색 scope:home은 인증된 방 전체이며 홈 선택 필터에 가두지 않는다. 원래 후보 한도·숨김·생각 중·검색 순서는 유지한다.
- 검색 결과 제목 클릭은 key/id의 resolve anchor를 호출한다. 미로딩 글을 찾은 시점에는 본문/cache가 늘지 않고, 선택한 뒤 실제 원문을 받는다. 검색 51개 그룹의 다음 페이지 수집과 원문 부재를 시험했다.
- 검증: 전체 Swift 빌드 종료 0; 서버 28개 종료 0; 실제 gate/Swift/AppKit 7개 종료 0. 검색창 입력 교체, 실제 제목 클릭, Sidebar 검색 503 두 번 후 실패/재시도, 미로딩 anchor 이동, 누락된 hit 필드 거절 포함. 로그·명령·소스/바이너리 해시는 [checks](evidence/task04-search/checks.json).
- 최초 앱 시험은 6통과/1실패였다. 진단 결과 fixture가 기본 좁은 Sidebar여서 검색 UI를 열지 않았으며 펼친 Sidebar 상태로 수정했다. 기대값을 완화하지 않았다. 첫 실패/진단/중간 성공 로그를 보존했다. 최종 시험은 실제 검색창과 결과 제목 클릭으로 강화했다.
- 신규 파일 포함 Python AST/JSON/정적 개인값 패턴 및 diff 검사 종료 0. 가짜 홈 scan_private 종료 0이지만 실제 명부/금고 개인값 패턴은 검사하지 않는다. 동결 task01 semantic hash 불변 확인. 기본 제품 historyMode:false 유지.
- 미완료: 알림 전체 페이지, 펫/서랍 집계, 첨부/hasFile, live cache 무효화·resident bytes/pin·배치 저장, receipt 재접속·중복 ACK, Sidebar unknown/updating, 제품 활성화/대체 legacy 제거. 전체 회귀·부하 재실행·운영 설치·독립 검증·푸시 미실행. 원래 맥북 개선 목표는 아직 완료가 아니다.


## 직접 구현 체크포인트 10 — 전체 알림과 서랍 메타데이터

커밋 `732285dcfbcfc82ef95c335ca3dcc93a8670ddec`, 이전 `33cb87872094308dbcd39f0c2e4f3e75ecf072f0`. 제품/시험/schema 10파일 변경, 배정 worktree clean. 자체 점검이며 독립 검증 아님.

- notices sidebar mode는 인증된 전체 방을 조회한다. 일반 home scope는 홈 선택 필터를 유지한다. notice의 speaker/timestamp/preview는 기존 서랍 표시용 첫 줄 300 grapheme이며 본문/cache로 변환하지 않는다. schema와 앱 행 검증을 함께 변경했다.
- Controller는 모든 페이지를 먼저 모아 동일 head/context·중복 ID·cursor 순환을 확인한 후 목록을 한 번에 교체한다. 중간 실패 시 부분 목록은 적용하지 않는다. 기존 갱신/실패/retry와 서랍 갱신 표시를 사용한다.
- 서랍은 서버 notice 표시 모델로 카드/수를 만들고, 키별 조회 표를 사용해 각 카드마다 전체 알림을 다시 찾지 않는다. 마감의 연결 key/id는 로컬 본문 부재로 제거하지 않는다. 본문이 없는 링크는 기존 resolve anchor가 실제 존재 여부를 확인한다.
- [검증 기록](evidence/task04-notices/checks.json): Swift 전체 빌드 0, 서버 29개 0, 실제 gate/Swift/AppKit 8개 0. 51개 알림·서랍을 본문 1개로 표시, 두 번째 페이지 503 두 번의 부분 적용 방지와 재시도, 미로딩 마감 링크 보존을 확인했다. 기존 검색/복사/읽음/anchor 시험도 통과했다.
- AST/JSON/정적 개인값·diff 검사 0. 가짜 홈 scan_private 0(실제 명부/금고 개인값 패턴은 제외). 최종 커밋 소스/바이너리 해시 기록, 동결 task01 semantic hash 불변. 제품 historyMode:false.
- 설계 명확화: 전체 알림 표시 메타데이터는 전역 서랍 수 보존을 위해 수집한다. 이전 숨은 방 notices 순회 금지 문구는 최신 사용자 지시에 따른 메타데이터 예외로 protocol에 수정했다. 본문/contentRef 배경 전수 조회 금지는 유지한다. 전체 메타데이터 규모별 성능 예산은 아직 검증하지 않았다.
- 미완료: 펫(IslandModel 및 AppDelegate/Bubble), 첨부/hasFile, live cache·resident bytes/pin·배치, receipt 재접속/중복 ACK, Sidebar unknown/updating, history 활성화와 legacy 제거. 알림 자격 조건은 펫의 전체 asked 조건과 다르므로 임의 대체하지 않았다. 전체 회귀·부하·운영 설치·독립 검증·푸시 미실행.


## 직접 구현 체크포인트 11 — Island의 전체 질문 표시

커밋 `ada32b2392649d2f737f01fd10674375a3b4e5f5`, 이전 `732285dcfbcfc82ef95c335ca3dcc93a8670ddec`. 11파일 변경, worktree clean. 자체 점검이며 독립 검증 아님.

- 별도 questions 조회는 기존 Island의 employee/asked/confirm 부재 조건을 서버 원본 projection에서 계산한다. notice 조건으로 대체하지 않는다. 답변 달림·생각 중·숨김·읽음은 asked를 자동 제거하지 않는다. firstLine 24 grapheme 표시 메타데이터는 본문/cache가 아니다. schema에 kind/허용 scope/금지 필드와 행 계약을 추가했다.
- 앱은 head/context·cursor·중복 ID를 확인한 전체 질문 페이지를 원자 적용한다. Island 입력의 준비 상태와 최초 기준을 분리하고 새 작업 답글의 highSequence를 live seq로 유지한다. 구 모드의 메시지 입력도 같은 표시 Question으로 읽되 제품 history는 false 상태다.
- [증거](evidence/task04-island/checks.json): Swift 전체 빌드 종료 0, 서버 30개 종료 0, 실제 gate/Swift/AppKit 9개 종료 0. notices에는 없는 asked 두 개를 본문 한 개 상태에서 확인, 최초 수신의 이벤트 억제, 과거 본문 명시 로딩 시 새 worker 이벤트 억제, confirm 후 질문 감소를 시험했다. 서버는 answered 상태 변경 시 제외도 확인했다.
- AST/JSON/정적 개인값·diff 검사 0, 가짜 홈 scan_private 0(실제 명부/금고 패턴 제외), 커밋 소스/바이너리 해시 및 동결 semantic 불변 확인. 기존 부하 증거 변경 없음.
- 펫 전체 완료가 아니다. AppDelegate.refreshPetActivity/BubbleReveal의 reminders 존재 판정/readIDs/원문 링크·일정/inline reply target은 아직 전체 messages/timeline에 의존한다. 이 경로는 별도로 전환해야 하며 Island 질문 자료만으로 대체하지 않는다. 첨부·cache·ACK·Sidebar 상태·제품 활성화/legacy 제거도 남았다. 전체 회귀·부하·운영 설치·푸시·독립 검증 미실행.

## 직접 구현 체크포인트 12 — 말풍선 부분 본문 보존

- 기준 `ada32b2392649d2f737f01fd10674375a3b4e5f5` → `f1fc42526191872e6e2a40e255c2c6e16691fba0`, 배정 브랜치 clean.
- BubbleReveal에 snapshot baseline/live through와 명시적 삭제 집합을 전달한다. 과거 본문 추가 로딩·재접속은 새 답변 이벤트가 아니며, 캐시 부재로 현재 말풍선이나 리마인더를 제거하지 않는다. 미로딩 due 항목은 보존하고 로딩된 다른 due 항목을 막지 않는다. 원문 링크·CalendarMatch 코드는 유지했다.
- Model의 revision 검사 후 HTTP tombstone/live delete만 삭제 집합을 갱신한다. 질문의 로컬 열람 억제 집합도 전체 질문 ID로 유지하여 본문 eviction으로 초기화하지 않는다.
- 검증: 전체 제품 소스 포함 별도 Swift 빌드 0, 작은 실제 경로 9개 통과, 가짜 홈 개인값 검사 0, diff 검사 0. 증거 [checks](evidence/task04-bubble-preservation/checks.json). 동결 TASK-01 의미 증거 불변. 자체 점검이며 독립 검증 아님.
- **부분 구현**: 미로딩 리마인더/질문을 표시하기 위한 서버 상태·본문 resolve, 전역 readIDs 판정, thread 삭제 및 timeline 기반 inline reply target 이관은 아직 남았다. 이번 수정은 캐시 부재에 의한 잘못된 삭제를 막는 경계다. 원문 링크는 전체 본문 전달 시험으로 확인했지만 CalendarMatch 회귀·mutation check는 이번에 실행하지 않았다.
- 다음: 같은 대화에서 위 서버 확인 경로를 먼저 연결하고 첨부/hasFile, live cache·resident bytes/pin·배치, receipt 재접속/중복 ACK, Sidebar unknown/updating을 계속한다. `historyMode:false` 유지, 활성화·legacy 제거 미완료. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 13 — 말풍선 상태·원문 조회

- 기준 `f1fc42526191872e6e2a40e255c2c6e16691fba0` → `6a7a96c84d398051cc7d4156df859f88f0520ba0`, 배정 브랜치 clean. 제품 history 기본값은 false다.
- 인증된 `message_state`는 최대 50개 ID의 존재·삭제·원래 순번·revision·읽음·표시 적격 상태만 반환한다. 홈 필터 밖도 인증된 방이면 포함하고 권한 밖 ID는 missing으로 감춘다. 회원 context 미준비는 409다. schema와 앱 행 검증을 함께 추가했다.
- HistoryBubbleResolver가 리마인더·질문·현재 알림의 전역 상태를 확인하고 실제 표시할 질문/리마인더 최대 두 본문만 기존 resolve/contentRef로 가져온다. session/context/live through 변경 시 결과를 버리며 missing/실패는 삭제로 소비하지 않는다. 별도 영구 원본이나 회원 상태 쓰기는 없다. 실패는 말풍선에 표시하고 대화 다시 열기/새 context에서 다시 조회한다.
- BubbleReveal은 전역 상태로 읽음·삭제·음소거/생각 중 due 정리를 하고 서버 순번으로 질문 후보를 선택한다. 부분 본문이 더 오래된 미로딩 질문을 추월하지 않는다. 열람한 질문 억제 상태는 body eviction에도 유지한다. 원문 링크·CalendarMatch는 전체 본문과 원래 메시지 날짜를 사용한다.
- AppDelegate의 history 답장 대상은 timeline 존재 여부 대신 서버 summary·확인된 메시지·현재 typing을 사용한다. 이미 선택된 대상은 조회 중 보존하지만 방 권한 상실/확인된 thread 삭제로 차단한다. legacy 모드는 최종 활성화 게이트 전까지 남긴다.
- 검증: Swift 빌드 0, 서버 31개 및 작은 실제 gate/Swift/AppKit 9개 통과. 실제 미로딩 리마인더 조회 후 model 본문 수 불변, 링크·CalendarMatch 버튼, 질문 표시/열람 억제를 확인했다. 권한 필터 mutation은 외부 방 노출 단정에서 실패했고 원복 후 통과했다. 첫 빌드 actor 오류와 첫 앱 시험의 감소 불가능한 읽음 fixture 오류 및 수정 근거도 보존했다. [증거](evidence/task04-bubble-resolve/checks.json).
- 가짜 홈 개인값 검사·변경 파일 AST/JSON/개인값 패턴·diff 검사 0. TASK-01 semantic SHA-256 불변. 자체 점검이며 독립 검증 아님. 전체 회귀·실제 펫 창을 통한 AppDelegate 수동 조작·큰 규모 예산·부하·운영 설치·푸시는 미실행이다.
- 남은 작업: 첨부 권한/LocalStore.hasFile, live cache 무효화·resident bytes/pin·배치, receipt 재접속/중복 ACK, Sidebar unknown/updating, 최종 소비자 감사·history 활성화·대체 legacy 제거. 알림 metadata 규모와 표시 본문 byte 예산 검증도 남았다. 같은 대화에서 직접 계속하며 부하 재실행·운영 설치·푸시 금지를 유지한다.


## 직접 구현 체크포인트 14 — history 첨부 권한

- 기준 `6a7a96c84d398051cc7d4156df859f88f0520ba0` → `5d55dd6e3d3998a3bb24cc1208cb20565f785b1a`, 배정 브랜치 clean. historyMode:false 유지.
- history 첨부 다운로드/열기는 LocalStore.hasFile/records를 사용하지 않고 기존 인증 GET과 후속 HEAD 등록·크기 확인으로 게시한다. 서버 주소·계정·연결 epoch·삭제/첨부 변경 revision을 검사한다. 업로드도 전송 전/응답 후 같은 접근 상태를 검사한다. legacy 분기는 최종 전환까지 유지한다.
- 첨부 임시 cache는 historyIdentity(address+회원 또는 페어링 identity) SHA-256 namespace로 분리한다. 썸네일 접근 generation 변경 시 폐기하며 늦은 응답은 새 화면에 게시하지 않는다. Downloads의 사용자 파일 자체는 삭제하지 않는다.
- 검증: 별도 전체 Swift 소스 빌드 0, 실제 gate/Swift/AppKit 작은 시험 10개 통과. 신규 시험은 legacy records가 비어 있고 첨부 본문이 로딩되지 않은 상태의 다운로드/저장, 잘못된 방 거절, thread 삭제 후 기존 저장본 재열기 거절을 확인한다. 가짜 홈 개인값 검사·변경 파일 정적 검사·diff 검사 0. 동결 TASK-01 semantic 불변. [증거](evidence/task04-files/checks.json).
- 자체 점검이며 독립 검증 아님. 전송 도중 삭제/재접속 고장 주입·전체 회귀·부하·운영 설치·푸시는 미실행. 다음은 전송 중 취소 시험과 live body cache 무효화·resident bytes/pin·배치, receipt 재접속/중복 ACK, Sidebar unknown/updating, 소비자 감사와 활성화/legacy 제거다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 15 — 전송 경합·본문 캐시 무효화

- 기준 `5d55dd6e3d3998a3bb24cc1208cb20565f785b1a` → `aaa7902e665ea4f184a11e147c7b0e93d605ffd7`, 배정 브랜치 clean. historyMode:false 유지.
- 인증된 파일 응답의 실제 byte 전송을 시험에서 일시 정지하고 thread 삭제 수신/WS 재접속 완료 후 재개했다. 늦은 결과는 history 파일 cache와 Downloads에 게시되지 않으며 재접속 후 새 요청은 성공한다. 인증·등록·HTTP·WS는 실제 경로이고 지연만 고장 주입했다. 업로드 도중 경합은 미검증이다.
- HistoryCache manifest에 선택적 room/thread를 보관하고 live message/edit/state/delete는 ID, thread 삭제·room 변경/삭제는 범위 단위로 오래된 복사본을 제거한다. 더 최신 revision은 보존하고 scope 없는 이전 manifest 행은 범위 변경 때 보수적으로 폐기한다. 새 contentRef도 오래된 본문을 무효화한다. 이는 재생성 가능한 파생 cache이며 원본 추가가 아니다.
- 응답 페이지는 index를 한 번 저장한다. 중간 오류에도 성공한 변경을 manifest에 반영하며 본문 파일은 개별 atomic 쓰기다. 본문 없는 조회도 기존 캐시를 읽어 권한/존재의 원본으로 쓰지 않는다. 디스크 32MiB/500개 한도는 기존대로이며 resident byte/pin은 아직 남았다.
- [검증 증거](evidence/task04-cache-invalidation/checks.json): 전체 Swift 소스 빌드 0, 작은 실제 gate/Swift/AppKit 시험 13개 통과, 캐시 재시작/범위/revision/배치 오류 시험 통과. 무효화 제거 mutation은 assertion으로 실패(-5)했다. 개인값 가짜 홈·변경 소스 정적 검사·diff 0. 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 다음: resident bytes/pin, receipt 재접속/중복 ACK, Sidebar unknown/updating, 소비자 감사, 작은 시험 후 history 활성화와 대체 legacy 제거. 첨부 cache의 물리적 만료/정리와 업로드 경합도 남은 위험으로 검토한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 16 — resident 예산·receipt·Sidebar 상태

- 기준 `aaa7902e665ea4f184a11e147c7b0e93d605ffd7` → `c1ff1534e749a36c70da5bdb617d4c67939d2a83`, 배정 브랜치 clean. 제품 historyMode:false 유지.
- HistoryResidentBudget는 본문의 JSON 직렬화 크기 기준 5MiB(10×512KiB), 500개를 제한하고 최근 수신/변경 순서로 화면 밖 본문을 제거한다. 이는 실제 RSS/AppKit layout 메모리 측정이 아니다. 화면의 visible anchor ID, 명시적으로 연 원문 anchor, 선택한 root는 pin한다. viewport/선택 교체 시 pin을 바꾸고 초과 본문을 제거한다. pinnedBytes/excessBytes는 예외를 숨기지 않고 조회 가능하다. 단일 큰 표시 본문·렌더 사본의 실제 메모리 예산은 아직 미검증이다.
- Sidebar Item/Row에 unknown/updating/ready 표시 상태를 연결했다. unknown에서는 부분 숫자 badge를 숨기고 ?/집계 확인 중을 표시한다. 기존 집계가 있으나 갱신 중이면 ↻/집계 갱신 중을 표시하며 timestamp 정렬은 유지한다. tooltip·접근성에도 반영했다.
- receipt 시험은 실제 send→Journal 기록→owner echo 유실→WS 재접속→인증 receipt 조회→pending 제거→동일 ACK 두 번을 확인한다. 서버 글/외부 실행 호출은 하나다. HTTP/WS/인증/기록/receive는 실제이며 Hermes handle_message 실행 경계만 기록용 대역이다. 기존 Hermes runner fixture는 dispatch가 0건이어서 첫 시험/대기 시험이 실패했고 로그를 보존했다. 그 경계 전체의 실행 검증을 주장하지 않는다. receipt 제품 로직은 수정 없이 시험으로 확인했다.
- [증거](evidence/task04-resident/checks.json): 최종 Swift 전체 소스 빌드 0, 작은 실제 경로 14개 통과, 캐시+resident bytes/count/pin/해제 시험 0. pin 무시 mutation -5 기대 실패(첫 mutation 작성 오류는 별도 기록). 개인값 가짜 홈·신규/변경 소스 정적 검사·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남은 작업: 첨부 cache 물리적 만료/정리와 업로드 중 세션/삭제 경합, resident eviction 후 재스크롤 복원·렌더 보관 사본·편집 pin 소비자 감사, 전체 소비자 감사, 작은 실제 경로 시험과 관련 회귀 후 history 활성화·대체 legacy 제거. receipt not_found/deleted 경계의 앱 시험 보강 여부도 확인한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 17 — 첨부 수명·receipt 경계·소비자 감사

- 기준 `c1ff1534e749a36c70da5bdb617d4c67939d2a83` → `5b16389f5d36e9ef7780b23f40c4e9fac42b9983`, 배정 브랜치 clean. historyMode:false 유지.
- GateHTTP는 history 접근 generation 변경 시 전용 cache/history-files를 물리 제거한다. Controller 수신/활성 timer 및 명시적 업로드·다운로드 진입에서 확인한다. 정리 실패는 표시하고 transfer 진입에서는 throw하며 성공 전 stamp를 갱신하지 않는다. Downloads·legacy cache는 보존한다. 정지 중 연결만 끊긴 경우 다음 확인까지 남을 수 있고, 동일 session 총량 제한은 미검증이다.
- 실제 서버 stage 완료 응답을 지연한 뒤 thread 삭제 또는 재접속을 주입했다. 늦은 결과는 unavailable로 거절되고 owner message가 기록되지 않으며 원래 업로드 파일은 보존된다. 기존 다운로드 시험은 삭제 후 임시 파일 제거와 사용자 Downloads 보존까지 확인한다.
- receipt not_found는 pending/실패 없음 유지 후 늦은 실제 수락으로 해소한다. deleted는 자동 실패나 재전송 없이 pending을 정리한다. 인증된 실제 receipt 조회 결과를 관측하고 전송 요청이 한 번인지 확인했다. 외부 직원 실행만 대역이다.
- [증거](evidence/task04-file-lifecycle/checks.json): 최종 전체 Swift 소스 빌드 0, 작은 gate/Swift/AppKit 실제 경로 18개 통과. 첫 신규 guard 문법 빌드 실패와 receipt 하네스 분기 오류의 2개 timeout을 보존하고 수정했다. 가짜 홈 개인값·AST/정적·diff 0, TASK-01 semantic 불변. 자체 점검이며 독립 검증 아님.
- [소비자 감사](consumer-audit.md)에 A1–A7을 기록했다. 다음은 미로딩 답장/전송 의도/첨부 링크의 timeline 의존, eviction 후 cursor 소진·재스크롤 복원, 렌더 측정 cache·보관 사본을 수정·검증한다. 이 문제를 해결하기 전 활성화하지 않는다. 관련 회귀 후 history 기본 활성화·대체 legacy 제거를 같은 대화에서 수행한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 18 — 미로딩 답장·새 글 의도

- 기준 `5b16389f5d36e9ef7780b23f40c4e9fac42b9983` → `32986a39d09225e3e49029426f2f8109e59448fe`, 배정 브랜치 clean. historyMode:false 유지.
- history 전송의 새 글 여부는 명시적 새 작성 대상 생성으로 결정한다. 실패 기록·초안 복원·재시도·followup에서도 본문 부재로 의도를 바꾸지 않는다. bubble의 timeline 존재 guard는 기존 인증 resolve(limit:1) 확인으로 대체했다. 기존 스레드는 session/epoch/context/live through와 root key/revision을 확인하며 조회 본문을 resident/cache에 넣지 않는다. 첨부 전송 후에도 재확인한다.
- 실제 gate/Swift 경로에서 미로딩 1:1 bubble 답장, 조회 오류 후 기존 답장 의도 보존·초안 복원·같은 스레드 재시도, 명시적 새 글의 별도 스레드를 확인했다. resolve 오류만 주입했고 외부 직원 실행은 no-op 대역이다. 실제 인증·HTTP·WS·Journal은 우회하지 않았다.
- [증거](evidence/task04-send-intent/checks.json): 전체 Swift 소스 빌드 0, 작은 실제 경로 19개 통과. timeline 기반 newPost mutation은 reply_misclassified로 실패(-5, pytest 1), 원복·재빌드 후 해당 시험 통과. 가짜 홈 scan·정적 개인값·AST·diff 0. TASK-01 semantic 불변. 자체 점검이며 독립 검증 아님.
- [감사](consumer-audit.md) A1은 1:1 경로만 확인했으며 단체방 controlRecipient의 마지막 직원 선택은 아직 부분 timeline 의존이다. working/interruptions와 /stop의 의미도 함께 전환한다. A3 미로딩 첨부 링크, A4 퇴거 후 재스크롤 복원, A5 렌더 사본 예산, A6 편집 capture 감사, A7 첨부 캐시 상한·정지 중 정리가 남았다. 전체 소비자 회귀 후 활성화·legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 19 — 단체방 제어·미로딩 첨부 링크

- 기준 `32986a39d09225e3e49029426f2f8109e59448fe` → `ec2771c3f7f6b4866c499c0b84ff6f6493bf834b`, 배정 브랜치 clean. historyMode:false 유지.
- 서버 summary.activity에 전체 Journal의 마지막 직원·미완료 스트리밍/생각 중 여부·직원 글 원래 시각 최댓값을 추가했다. schema와 Swift 행 검증/표시 모델을 전환했다. controlRecipient·working·interruptions가 history에서는 부분 timeline을 사용하지 않는다. typing 및 명시적 stopped 대상 우선순위를 유지하고 bubble·sendText·/stop은 인증 resolve의 최신 요약을 사용한다.
- 인증 첨부 metadata는 기존 registered 조회의 삭제·경로·직원 확인을 공유한다. 앱은 16KiB 상한·descriptor/날짜·generation 검사 후 기존 open/download/HEAD 흐름으로 연결한다. body cache 부재가 첨부 링크 실패 원인이 되지 않는다. 내부 경로와 owner는 응답하지 않는다. 공개 계약은 schemas/files.md.
- [증거](evidence/task04-controls-files/checks.json): 전체 Swift 빌드 0, 작은 실제 gate/Swift/AppKit 20개 통과, 서버/방/스레드 회귀 46개 통과. 마지막 직원 선택을 첫 직원으로 바꾼 mutation은 실패했고 원복 후 강화한 최종 activity 시험 통과. 최초 앱 시험 19통과/1실패는 시험 URL이 /v1/ws 뒤에 파일 경로를 붙인 오류로 수정·보존했다. 가짜 홈 scan·AST/JSON/정적·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남은 범위: A4 퇴거 후 상단 재스크롤 복원·안정 anchor, A5 렌더 사본/측정 캐시 byte 예산, A6 편집/modal capture 감사, A7 첨부 총량·정지 중 정리. 전체 소비자 감사·관련 회귀를 거쳐 활성화와 대체 legacy 제거를 수행한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 20 — 렌더 본문 수명 정리 (부분 완료)

- 기준 `ec2771c3f7f6b4866c499c0b84ff6f6493bf834b` → `9dd22db10292332d1ec58996dd200bced7669fd8`, 배정 브랜치 clean. historyMode:false 유지.
- NativeThreadCard 측정 캐시는 본문을 weak로 참조하고 최대 256개의 숫자 메타데이터만 보관한다. 숨긴 TextKit 본문·링크/버튼/stack 콜백과 재사용 행의 본문·accessory를 해제한다. history 목록에서 본문이 제거되면 wheel 지연 snapshot을 즉시 비워 제거된 사본을 계속 보관하지 않는다. 일반 갱신의 기존 지연은 유지한다.
- [증거](evidence/task04-render-lifetime/checks.json): 별도/기본 Swift 빌드 및 작은 실제 경로 20개, 카드 회귀 통과. 스크롤 AT91은 변경 전 기준 소스와 변경 후 모두 같은 하단 거리 유지 단정에서 실패했다. 전체 회귀 통과가 아니며 A4의 anchor 적용 범위와 함께 해결한다. 가짜 홈 scan·diff 통과. 자체 점검이며 독립 검증 아님.
- A6 확인 범위: composer는 별도 drafts에 저장하고 marked text를 보존한다. 파일 선택 modal은 URL, 섹션 삭제 modal은 메타데이터를 사용한다. 체크리스트·첨부·체크박스 콜백은 메시지를 캡처하며 이번에는 숨김/재사용 시 해제했다. 실행 중 Task의 메시지 수명 및 편집 전환 경합은 아직 검증하지 않았다.
- 남은 작업: A4 퇴거 구간 재조회와 안정 anchor, legacy 하단 거리/history anchor 적용 범위 및 AT91 실패 해소; A5 활성 렌더 사본 예산·mutation·실제 셀 재활용 검증; A6 비동기 capture 감사; A7 첨부 총량·진행 중 파일 pin·정지 상태 정리. 전체 소비자 감사·관련 회귀 후 활성화/legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.

측정 캐시의 강한 본문 보유를 제거했으므로 해당 캐시의 본문 byte 보유량은 0이다. 전체 활성 AppKit 렌더 메모리/RSS의 상한을 뜻하지 않는다. 별도 mutation은 미실행이며 활성화 전 검증 항목으로 남긴다. AT91 실패의 정확한 계약 처분·기대값 변경은 이번 변경에 포함하지 않았다. 가짜 홈 scanner는 실제 개인 명부·금고 패턴의 부재를 보증하지 않는다.

## 직접 구현 체크포인트 21 — 스크롤 모드 경계·측정 캐시 mutation

- 기준 `9dd22db10292332d1ec58996dd200bced7669fd8` → `7412ef0fe149c34976de9b3b5f6cfaa334d3642c`, 배정 브랜치 clean. historyMode:false 유지.
- NativeThreadList.show의 내부 모드 인자를 historyMode로 통합했다. history는 보이는 메시지 ID/offset을 유지하고 legacy는 기존 하단 거리를 유지한다. 본문 제거 시 지연 사본 해제는 history에만 적용한다. 변경된 호출자와 하네스를 함께 전환했다.
- 기존 AT91 기대값을 변경하지 않고 실패를 해소했다. history에서 아래쪽 내용 증가와 앞 페이지 삽입 뒤 메시지 offset 오차 <1 point를 추가 검사했다. 첫 시험의 accessory ID 혼동(133)과 시험 이미지 자원 부재(1)는 수정·보존했다. 자원은 기존 build.sh의 복사/sips 방식으로 비추적 .build 안에만 준비했고 운영 설치하지 않았다.
- [증거](evidence/task04-anchor-scope/checks.json): 최종 기본/별도 Swift 빌드 0, AT91 전체 0, 작은 실제 경로 20개 통과. 임시 소스 사본에서 측정 캐시 weak를 strong으로 바꾼 mutation 빌드 0/실행 133이며 measurement_retains_body로 실패했다. 제품 소스와 정상 바이너리는 mutation 동안 바꾸지 않았다. 가짜 홈 scan·diff 통과, 동결 semantic 불변. 자체 점검이다.
- A4의 스크롤 모드 회귀만 해소했다. trimHistoryBodies는 아직 본문 제거 뒤 messagePages.next/complete를 갱신하지 않으며 loadOlder는 목록 cursor만 요청한다. 따라서 퇴거 구간 재조회·복원은 미완료다. 단순 cursor 초기화는 pinned root와 중간 빈 구간을 구별하지 못하므로 사용하지 않는다. 삭제와 구별되는 퇴거 구간/anchor 메타데이터를 Model의 파생 상태에 두고 Coordinator의 인증 조회→현재 context/revision 검증→View 위치 복원으로 연결해야 한다.
- 남은 범위: A4 복원, A5 활성 렌더 예산/실제 셀 재활용, A6 비동기 capture, A7 첨부 총량·진행 중 파일 pin·정지 중 정리. 전체 소비자 감사와 관련 회귀 후 활성화/legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 22 — 퇴거 본문 인증 복원

- 기준 `7412ef0fe149c34976de9b3b5f6cfaa334d3642c` → `89bbd0866e75a26b1a0c385f9b56d9a7582c5363`, 배정 브랜치 clean. historyMode:false 유지.
- Model은 퇴거 시 본문 없이 ID/key/original seq만 세션 파생 상태로 보관한다. 복원/명시 삭제/방 삭제/세션 초기화에서 정리하며 오래된 thread 삭제가 더 최신 revision의 퇴거 기록을 지우지 않는다. 일반 본문·페이지 cursor·집계의 권위는 그대로다. 세션 메타데이터 전체 byte 상한은 아직 계측하지 않았다.
- Coordinator.restore는 가장 가까운 이전 퇴거 ID 하나를 기존 인증 resolve(limit:1)로 조회한다. operation/session/context와 행 key/revision 검증을 거치며 contentRef는 기존 조각 경로를 사용한다. missing은 삭제로 처리하지 않고 retryable 실패로 남긴다. stale 응답으로 복원되지 않으면 restore_changed를 표시한다. messagePages.next/complete를 초기화하지 않는다.
- 복원 본문 하나를 다음 viewport pin 변경까지 임시 pin한다. 고정 root/현재 화면 pin과 함께 기존 예산 초과 관측에 포함된다. View 상단 요청은 열린 스레드의 보이는 답글보다 앞선 퇴거 본문을 먼저 요청하고, 별도 다시 불러오기 버튼도 제공한다. 실패/retry는 기존 Coordinator 표시 경로를 사용한다.
- [증거](evidence/task04-evicted-restore/checks.json): 최종 별도/기본 Swift 빌드 0, 작은 실제 경로 21개 통과, AT91 전체 0. 새 시험은 실제 Journal의 네 글과 주입된 두 본문 예산으로 퇴거·고정 root 보존·커서/읽음 불변·연속 요청 서버 조회 1회·실제 thread 삭제 뒤 퇴거 기록 제거와 복원 거절을 확인했다. 부하 시험이 아니다. 가짜 홈 scan·AST·diff 통과, 동결 semantic 불변. 자체 점검이다.
- 미완료: 물리적 상단 스크롤→연속 퇴거→복원의 View 통합 반복 및 취소/편집 경합·mutation, A5 활성 렌더/셀 재활용, A6 비동기 capture, A7 첨부 총량·파일 pin·정지 중 정리. 이 검증과 전체 소비자 감사 후 활성화/legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 23 — 복원 편집·context 취소 경합

- 기준 `89bbd0866e75a26b1a0c385f9b56d9a7582c5363` → `dd1d89f6e1ba4d30dc7efea8cd6f9739f34d1c08`, 배정 브랜치 clean. historyMode:false 유지.
- 이전 operation의 content 대기 오류가 새 operation의 임시 pin을 해제할 수 있는 경로를 수정했다. 복원 catch는 operation과 pin ID가 모두 일치할 때만 정리하며 stop/input 세대 교체 시 이전 pin을 해제한다. 원래 Coordinator 책임 안의 변경이다.
- 실제 서버 조회 결과를 보관한 뒤 Journal edit/WS를 먼저 전달하고 앱의 수신 신호까지 기다려 응답을 해제했다. 오래된 응답은 restore_changed로 거절되고 퇴거 기록/본문 부재를 유지하며 retry 후 최신 편집 본문을 확인했다. 다른 변형에서는 같은 대기 중 회원 상태를 바꿔 context/operation을 교체한 뒤 응답을 해제하고 새 context에서 최신 본문 복원을 확인했다. HTTP/WS/인증/Journal은 실제이고 응답 지연만 주입했다.
- [증거](evidence/task04-restore-races/checks.json): 최종 전체 Swift 제품 소스 포함 별도 하네스 빌드 0, 작은 실제 경로 23개 통과, 가짜 홈 scan·Python AST·diff 0. 편집만 추가한 중간 22개 통과 로그도 보존. 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 한계: 이번 context 시험은 resolve 응답 지연 경계다. content 조각 대기와 새 pin 교체의 직접 중첩 시험 및 mutation은 미실행이다. View/렌더 변경이 없어 기본 AT91을 반복하지 않았으며 그 근거는 체크포인트 22다. 물리적 상단 재스크롤→연속 퇴거→복원 View 통합, A5 활성 렌더/셀 재활용, A6 비동기 capture, A7 첨부 총량·파일 pin·정지 중 정리가 남는다. 완료/활성화 선언 없음. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 24 — View 휠 복원 연결 시험

- 기준 `dd1d89f6e1ba4d30dc7efea8cd6f9739f34d1c08` → `22c531903113b5611e11d8e2dcc9782127de540b`. 배정 브랜치 clean. 이번 변경은 하네스/시험 두 파일이며 제품 코드는 불변, historyMode:false 유지.
- 실제 ConversationView/NSWindow를 구성하고 NativeThreadList에 합성 AppKit wheel event를 전달했다. 실제 인증 서버 조회로 서로 다른 퇴거 본문 두 개를 연속 복원하고 root 위치 오차 <1 point, 페이지 next/complete, 첫 복원 읽음 불변, 서버 복원 조회 정확히 2회, 실제 thread 삭제 뒤 기록 제거를 확인했다. Coordinator 직접 호출 변형과 별도로 View 연결을 검사한다.
- [증거](evidence/task04-view-restore/checks.json): 전체 제품 소스 포함 별도 하네스 빌드 0, 작은 실제 경로 24개 통과. 임시 View 사본에서 loadOlder의 restore 호출을 제거한 mutation 빌드 0, 시험 1(기대 실패); 기존 직접 호출 3개 통과/View만 실패. stderr 확인 시 Swift -5, restore_changed_page_or_semantics. 정상 제품 소스/바이너리는 교체하지 않았다. scan·AST·diff 0, 동결 semantic 불변. 자체 점검이다.
- 한계: 네 짧은 글의 상단 wheel dispatch 시험이다. 긴 문서에서 실제 스크롤 이동→새로운 연속 퇴거→복원 전체를 검증했다고 주장하지 않는다. content 조각 대기/새 pin 교체 중첩과 해당 mutation, A5 활성 렌더 예산/셀 재활용, A6 비동기 capture, A7 첨부 총량·파일 pin·정지 중 정리 및 최종 소비자 감사가 남는다. 제품 변경이 없어 AT91은 반복하지 않았고 체크포인트 22 증거를 유지한다. 활성화/legacy 제거 미실행. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 25 — 긴 화면 복원 순서·정지 중 첨부 정리

- 기준 `22c531903113b5611e11d8e2dcc9782127de540b` → `f15a9b4f164342a3d8eac21d1579736aed6974b4`, 배정 브랜치 clean. historyMode:false 유지. 제품 두 파일과 하네스/시험 두 파일 변경.
- View 상단에서 root만 보이면 기존 before가 nil이 되어 방금 퇴거한 최신 답글을 다시 선택할 수 있었다. 보이는 답글이 없을 때 현재 보유한 가장 오래된 답글 순번을 기준으로 이전 퇴거 본문을 요청한다. cursor 초기화나 두 번째 원본은 추가하지 않았다.
- 네 글에 각각 24줄을 둔 작은 fixture와 표시된 AppKit 시험 창에서 실제 viewport 이동, root만 보이는 조건, 서로 더 오래된 두 답글 복원, root offset <1 point·cursor 불변을 검증했다. 입력은 합성 wheel event이며 실제 하드웨어 입력/모든 왕복 퇴거 cycle의 검증은 아니다. 첫 창 미표시/즉시 좌표 검사는 wheel_did_not_move로 실패해 로그를 보존하고 기존 AT91 방식의 창 표시와 조건 대기로 수정했다.
- Controller는 일시 정지 중에도 기존 0.5초 타이머에서 임시 첨부 정리를 수행한다. history 조회/기타 갱신의 pause 경계는 유지한다. 실제 첨부 수신 뒤 pause+client.stop, 캐시 제거와 Downloads 보존, 재접속 다운로드, 서버 삭제 후 거절을 검사했다. 새 타이머/운영 변경 없음.
- [증거](evidence/task04-long-scroll/checks.json): 별도/기본 Swift 빌드 0, 작은 실제 경로 25개 통과, AT91 0. View fallback 제거 mutation은 최종 좁은 창에서 view_restore_lost_body_or_anchor로 실패(Swift -5, pytest 1). 처음 넓은 창 mutation이 통과해 root-only 조건을 명시적으로 강화했다. pause 정리 제거 변형은 FILE_READY 전에 timeout으로 실패했으며 더 구체적인 앱 종료 원인은 수집하지 않았다. scan·AST·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남은 작업: 연속 새 퇴거/왕복 재탐색 전체 cycle, content 조각 대기/새 pin 교체 중첩, A5 활성 렌더 예산·셀 재활용, A6 비동기 capture, A7 첨부 총량·파일 pin. 정지 중 정리만 이번에 해결했다. 소비자 최종 감사·관련 회귀 후 활성화/legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 26 — 첨부 캐시 총량·읽기 pin

- 기준 `f15a9b4f164342a3d8eac21d1579736aed6974b4` → `711c8452cdee6f9d329d1f866fe975b2be88513f`, 배정 브랜치 clean. historyMode:false 유지. GateHTTP/View와 하네스/시험 총 네 파일 변경.
- A7의 첨부 파생 캐시 정책을 [protocol](protocol.md)의 해당 절에 확정했다. 유휴 논리 파일 100MiB(단일 최대 첨부 두 개)·128개, 게시 시각 기준 오래된 파일부터 정리한다. 본문 cache/원본/Downloads와 분리된 기존 GateHTTP 책임이며 새 원본은 없다. Controller의 기존 정지 중 정리 tick도 같은 trim을 사용한다. 쓰기와 정리는 main actor에서 직렬화한다.
- openedFile의 비동기 disk read·최종 권한 HEAD·Downloads 저장 동안 URL별 참조 수 pin을 유지하고 defer로 해제한다. 방금 download가 반환할 파일은 해당 게시 정리에서 보호한다. 권한 generation 폐기는 pin보다 우선한다. 마지막 정리 시점 bytes/pinnedBytes/excessBytes를 노출하며 활성 pin의 초과를 숨기지 않는다. 이는 RSS/실제 디스크 블록 상한이 아니다.
- A6 일부: 첨부 열기 callback/Task는 ConversationMessage 전체 대신 작성자·날짜만 캡처한다. 원문 날짜와 작성자 의미는 유지한다. 전체 비동기 capture 감사 완료를 뜻하지 않는다.
- [증거](evidence/task04-attachment-budget/checks.json): 별도/기본 Swift 빌드 0, 작은 실제 경로 26개 통과, 카드 AT90·스크롤 AT91 0. 두 7바이트 첨부와 주입된 8바이트 예산에서 첫 파일의 실제 인증 HEAD 응답을 지연하고 다른 파일을 게시했다. 활성 pin 보호·초과 6바이트 관측·유휴 파일 퇴거·작업 후 pin 해제·Downloads 보존을 확인했다. pin 무시 mutation 빌드 0/pytest 1이며 active_file_evicted로 실패했다. 최초 Swift actor 상수 경고는 nonisolated 상수로 수정했다. scan·AST·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남은 범위: content 조각 대기/새 본문 pin 교체 중첩·연속 새 퇴거/왕복 복원 전체 cycle, A5 활성 렌더 예산/실제 셀 재활용, A6 나머지 capture 감사, A7 파일 개수 경계와 pin 취소 고장 주입 검증. 파일 byte/pin의 정상 경합은 이번에 검증했다. 전체 소비자 감사·관련 회귀 후 활성화/legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 27 — 첨부 개수 경계·취소 pin 검증

- 기준 `711c8452cdee6f9d329d1f866fe975b2be88513f` → `97cd0681e23598ef275083dd2a0b198abd38e0cf`, 배정 브랜치 clean. 시험 두 파일만 변경했으며 제품 소스와 historyMode:false는 유지했다.
- A7: 가짜 홈의 빈 파생 파일 129개를 만들어 실제 GateHTTP 정리 뒤 파일 수 128개를 독립 열거로 확인했다. byte 제한과 분리한 유한 경계 fixture이며 부하 측정이 아니다.
- 실제 인증 HEAD 두 번째 응답 대기 중 openedFile Task를 취소했다. CancellationError/URLError.cancelled만 허용하고 pin=0, Downloads 미게시, 후속 다운로드/정리 성공을 확인했다. 정상 완료의 Downloads 보존 시험도 유지했다.
- [증거](evidence/task04-attachment-cancel/checks.json): 전체 소스 포함 별도 하네스 빌드 0, 작은 실제 경로 27개 통과. 개수 제한을 129로 바꾼 임시 소스 mutation 빌드 0, 시험 1(두 변형 file_count_boundary 기대 실패). scan·AST·diff 0, 동결 semantic 불변. 기본 빌드·AT90/AT91은 제품 무변경이므로 체크포인트 26 증거를 유지했다. 자체 점검이며 독립 검증 아님.
- A6 추가 읽기 감사: View의 checklist 전송·버튼 Task와 Controller의 legacy 첨부 링크 Task에 메시지 캡처가 남아 있다. Controller.click은 전송 전에 메시지를 프레임으로 변환하지만 함수 인자 수명/실제 비동기 보유는 미검증이며 완료로 간주하지 않는다.
- 다음: A4 content 조각 대기/새 본문 pin 교체 중첩과 연속 퇴거/왕복 복원, A5 활성 렌더 예산/실제 셀 재활용, A6 남은 비동기 capture를 직접 마무리한다. A7 요청된 개수 경계·취소 pin 검증은 이번에 통과했다. 전체 소비자 감사·관련 회귀 뒤 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 28 — content 취소·왕복 퇴거 복원

- 기준 `97cd0681e23598ef275083dd2a0b198abd38e0cf` → `c0e9e28d0c8ac718388d6647ee7e203baf157c6a`, 배정 브랜치 clean. 시험 두 파일 변경, 제품 소스/historyMode:false 불변.
- A4: 네 실제 Journal 글과 resident 두 본문 예산에서 서버 resolve를 유효한 서명 contentRef 표현으로 바꾸고 조각 크기만 시험용 64바이트로 주입했다. 인증/서명 cursor/hash 조립은 실제 경로다. 첫 content 응답 대기 중 회원 상태/context를 바꿔 취소하고 두 번째 본문 pin을 잡았다. 서버에서 두 content 응답이 대기 중임을 확인한 뒤 풀어 첫 본문 미게시·두 번째 pin/본문 보존을 검사했다.
- 취소 본문 재조회 후 두 본문을 두 왕복 동안 교대로 복원했다. 매번 새 eviction 메타데이터→실제 인증 복원→메타데이터 제거, 본문 정확히 두 개, root 보존을 확인했다. 전체 restore 요청 7회, 여러 content 조각, 페이지 커서/complete·읽음 불변과 실제 thread 삭제 경계도 통과했다.
- [증거](evidence/task04-content-cycles/checks.json): 별도 하네스 최종 빌드 0, 관련 복원 시험 6개 통과(5.41초), scan·AST·diff 0, 동결 semantic 불변. 제품 알고리즘 무변경으로 새 mutation/기본 빌드/AT90·91/무관 시험은 반복하지 않았다. 이전 View mutation 증거 유지. 자체 점검이며 독립 검증 아님.
- 최초 시험의 같은 session stop/restart는 stale_context로 실패했다. stop은 실제 Controller 앱 종료 호출에서 사용하므로 이를 선택 변경 경로로 간주하지 않고 실제 memberState 변경으로 수정했다. 초기 실패 로그 보존. 체크포인트 27 시험의 async enumerator Swift 6 경고를 nextObject 반복으로 제거했다.
- 한계: 실제 URLSession 취소 스케줄을 사용하므로 이전 catch를 새 pin 이후로 강제 실행하는 모든 내부 순서의 증명은 아니다. 반복 왕복은 Coordinator 경로이며 기존 View wheel 검증과 구별한다. A5 활성 렌더 예산/실제 셀 재활용 및 A6 남은 async capture가 다음 작업이다. 전체 소비자 감사·관련 회귀 후 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 29 — 비동기 명령 캡처 축소

- 기준 `c0e9e28d0c8ac718388d6647ee7e203baf157c6a` → `9dc4ed1348e289f691bc56fd2e3e590a2af569b1`, 배정 브랜치 clean. 제품 세 파일과 기존 시험 세 파일 변경. historyMode:false 유지.
- A6: ConversationController.click/ConversationModel.click은 전체 ConversationMessage 대신 messageID·key·buttons를 받는다. 기존 발급 버튼 포함 검사, 의견 선택 처리, canSend, 전송 프레임 의미는 유지하고 모든 호출부를 함께 전환했다. 공개 protocol/schema/storage 변경 없음.
- View의 체크리스트 전송·답장 버튼 Task는 key/speaker/button 메타데이터만 캡처한다. 중지·되돌리기·분기·삭제 Task는 thread 전체 대신 key만, legacy 첨부 링크는 message 대신 speaker/date만 캡처한다. 접기 callback은 ID만, 체크박스 링크는 checks가 있을 때만 필요한 원문을 보유한다. 초안/전송 데이터의 의도된 보유는 변경하지 않았다.
- [증거](evidence/task04-async-captures/checks.json): 최종 기본/별도 Swift 빌드 각각 0. 격리 conversation_fixture·thread_fixture 각각 0으로 클릭·전송·첨부 및 스레드 제어 보존 확인. 시험용 자격 증명 정리 확인. 작은 history 실제 경로 28개 통과(25.19초). scan·diff·대체 경로 정적 검사 0, 동결 semantic 불변. 동작 보존 캡처 축소로 새 mutation은 생략하고 기존 기대값을 유지했다. 자체 점검이며 독립 검증 아님.
- A6 실행 중 Task의 확인된 전체 메시지/thread 캡처는 전환했다. 동기 checklist/confirm·복사 표시 callback과 렌더 사본의 수명은 A5와 함께 최종 감사한다. 모든 heap 보유를 측정했다는 뜻이 아니다.
- 다음 우선 작업: A5 contents/layouts/deferred·실제 NSTableView 셀 재활용의 활성 렌더 예산/해제 검증. 본문 serialized 5MiB를 전체 렌더/RSS 상한으로 주장하지 않는다. View 반복 스크롤과 Coordinator 왕복 복원 증거 차이를 확인한 뒤 전체 소비자 감사·관련 회귀·활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 30 — 실제 AppKit 셀 수명 검증

- 기준 `9dc4ed1348e289f691bc56fd2e3e590a2af569b1` → `c43ad3f23fb4f2aa3d3c14752c445837dbd53dd9`, 배정 브랜치 clean. 하네스 한 파일만 변경, 제품 소스/historyMode:false 불변.
- A5/A6: 실제 NSWindow·NSTableView에 작은 카드 8개를 표시하고 스크롤했다. 첫 셀 객체를 시험에서 계속 보유한 상태에서도 화면 밖으로 나가면 이전 내용을 놓고, 목록 제거 뒤 contents/layouts 및 셀 value가 비고 동기 callback의 weak token이 해제됨을 검증했다. 기존 deferred 본문 제거 및 TextKit 저장소 비우기 시험도 유지했다.
- [증거](evidence/task04-real-cell-lifetime/checks.json): 별도 하네스 빌드 0, 작은 실제 경로 1개 통과(2.15초, 무관 27개 미선택). 실제 didRemove의 releaseContent 호출을 제거한 임시 mutation 빌드 0, 시험 1(Swift -5, recycled_callback_retained 기대 실패). 제품 소스/정상 바이너리는 교체하지 않았다. scan·diff 0, 동결 semantic 불변. 제품 무변경으로 기존 기본 빌드/관련 회귀는 반복하지 않았다. 자체 점검이며 독립 검증 아님.
- 한계: AppKit이 특정 객체 ID를 반드시 재사용하도록 강제하지 않고 실제 셀 제거/재활용 수명 경계를 검사했다. 프로그램 스크롤이며 실제 하드웨어 wheel 또는 전체 View 왕복 시험은 아니다. 참조 해제를 전체 렌더/RSS byte 상한으로 주장하지 않는다.
- 다음: A5 활성 렌더의 본문·TextKit 사본·이미지·deferred 보유량을 구분해 기존 예산과 단일 표시/pin 예외를 확인한다. 전체 소비자 감사에서 View 반복 스크롤/Coordinator 왕복 증거 차이를 처리한 뒤 관련 회귀·history 활성화/대체 legacy 제거를 진행한다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 31 — 지연 렌더 텍스트 예산

- 기준 `c43ad3f23fb4f2aa3d3c14752c445837dbd53dd9` → `08f0f259eb7c94cf786d126b0b26c140368252ef`, 배정 브랜치 clean. NativeThreadList와 하네스 변경. historyMode:false 유지.
- contents/layouts/deferred의 post·mark·note attributed text는 객체별로 중복 제거하고 UTF-16 payload를 합산한다. 사용 가능한 실제 행의 TextKit 저장소는 별도 관측한다. history 지연 표시 후보가 10MiB 텍스트 예산을 넘으면 즉시 반영해 이전 세대를 추가 보유하지 않는다. 필수 표시/pin 본문은 자르지 않고 초과량을 노출한다. 상세와 한계는 protocol의 체크포인트 31 절.
- [증거](evidence/task04-render-text-budget/checks.json): 별도/기본 빌드 0, 작은 실제 경로 28개 통과, AT90·91 통과. 예산 조건 제거 임시 mutation 빌드 0/시험 1(over_budget_deferred_text 기대 실패). 최초 임시 빌드 스크립트 경로 escape 오류는 수정하고 로그 보존. scan·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 최종 감사 구분: Coordinator의 두 왕복 새 퇴거 복원은 확인됐지만 View 증거는 긴 네 글에서 두 과거 복원/anchor 보존까지다. 두 증거를 전체 View 반복 왕복 시험으로 합쳐 주장하지 않는다. A6 비동기 명령 캡처 축소와 동기 셀 callback 해제는 이전 증거 유지.
- 남음: A5 이미지 decode/캐시 byte 상한·활성 이미지 사본 및 전체 렌더 예산. 이번 UTF-16 관측을 attributes/glyphs/bitmap/RSS로 해석하지 않는다. View 반복 왕복 통합 및 최종 소비자 감사·관련 회귀 후 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 32 — 첨부 미리보기 bitmap 예산

- 기준 `08f0f259eb7c94cf786d126b0b26c140368252ef` → `6cf46e9147fe94b87b2372f88e105915a85b8bc6`, 배정 브랜치 clean. Pictures·ConversationView·하네스 변경. historyMode:false 유지.
- Pictures의 AttachmentThumbnailCache에서 ImageIO source cache를 끄고 최대 512px 첫 프레임을 방향 변환·sRGB RGBA로 축소한다. 캐시 강한 보유는 실제 bitmap bytesPerRow×height 기준 16MiB/128개, 오래 사용하지 않은 항목부터 퇴거한다. 셀이 공유 중인 이미지의 weak registry로 retained/excess를 관측한다. 원본 열기/다운로드 경로는 보존했다.
- View는 실제 accessory 셀 생성 때 요청하며 contents/layouts 콜백에서 NSImage 캡처를 제거했다. 권한 generation 폐기는 기존 경로에서 새 캐시를 비운다. 별도 두 번째 원본/저장 파일 없음. 상세는 protocol 체크포인트 32 절.
- [증거](evidence/task04-image-budget/checks.json): 최종 별도/기본 빌드 0, 작은 실제 경로 28개 통과(26.45초), AT90·91 0. 640×320 PNG→512×256, 종횡비/표시 크기·캐시 한 장 예산·퇴거 이미지 표시 보존·셀 해제 후 weak 해제를 직접 검증했다. byte 조건 제거 임시 mutation 빌드 0/시험 1(thumbnail_cache_budget 기대 실패). scan·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 한계/남음: 새 이미지 시험은 로컬 PNG codec/cache/FileTile 경로이며 인증 HTTP→View 표시 통합은 미검증이다. ImageIO 일시 메모리·AppKit/GPU 사본·RSS 상한은 아니다. 한 펼친 카드의 다수 활성 타일 예외는 별도 관측 대상이다. A4 전체 View 반복 왕복은 Coordinator 왕복 증거와 구별해 보완해야 한다. 최종 소비자 감사·관련 회귀 후 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 33 — 인증 첨부 View 수명 통합

- 기준 `6cf46e9147fe94b87b2372f88e105915a85b8bc6` → `b53e1b9a83ff887a95db0cde647527f1d4599c05`, 배정 브랜치 clean. 시험 두 파일만 변경, 제품 historyMode:false 불변.
- 작은 PNG 두 개를 실제 Gate 파일 저장/Journal 등록 후 인증 GET→View 실제 FileTile에서 512×256으로 표시했다. 다른 방으로 이동하여 셀을 제거한 뒤 원래 방에서 동일 NSImage를 재사용했고 GET 총 두 번을 확인했다. 실제 서버 thread 삭제 후 이미지 셀/weak 이미지 참조 해제, 추가 GET 없음도 통과했다.
- [증거](evidence/task04-image-view/checks.json): 하네스 빌드 0, 선택 시험 1개 통과(1.30초), 전체 작은 시험 29개 통과(26.51초). View 캐시 폐기 제거 mutation 빌드 0, 시험 1: IMAGE_READY/삭제 이후 process.communicate 15초 timeout. 특정 Swift 오류 메시지는 확인되지 않았으며 finally에서 자식 종료/회수했다. scan·AST·diff 0, 동결 semantic 불변. 제품 무변경으로 기본 빌드/AT90·91은 체크포인트 32 증거 유지. 자체 점검이며 독립 검증 아님.
- A5: 인증 다운로드→표시·방 전환 셀 재생성·삭제 폐기 통합 확인. 두 타일은 활성 예외의 최대량 시험이 아니며 ImageIO 일시 메모리/AppKit/GPU/RSS 상한을 증명하지 않는다.
- A4 감사: NativeThreadList는 onOlder만 제공하고 View.loadOlder는 before 기반 퇴거 복원을 호출한다. 반대쪽 퇴거 본문은 contentReferencePieces의 명시 복원 버튼으로 접근한다. 현재 Coordinator 두 왕복 증거를 물리적 View 상하 왕복으로 주장하지 않는다. 다음에는 더 새로운 퇴거 구간의 접근/복원 경계를 정하고 root·중간 gap·안정 anchor·context 변경을 유지하는 View 왕복 통합을 구현/시험한다. cursor 초기화나 전체 reload로 대체하지 않는다.
- 이후 전체 소비자 감사·관련 회귀 후 history 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 34 — View 양방향 퇴거 복원

- 기준 `b53e1b9a83ff887a95db0cde647527f1d4599c05` → `c82fbb27274cd398bddf13cf6adc20b39a458e8a`, 배정 브랜치 clean. 제품 네 파일·시험 두 파일 변경, historyMode:false 유지.
- Model의 after 경계는 같은 key의 뒤쪽 퇴거 seq 중 가장 가까운 ID를 선택한다. Coordinator는 기존 restore 경로를 재사용한다. NativeThreadList의 history 하단 아래 방향 wheel을 View.restoreNewer에 연결해 표시/보유 답글의 최대 seq 이후를 요청한다. before 상단·legacy 동작, 인증/session/context/revision 검사, root·cursor·집계 원본 보존. 새 서버 API/저장 형식 없음.
- [증거](evidence/task04-view-roundtrip/checks.json): 최종 별도/기본 빌드 0, 최종 작은 시험 30개 통과(28.72초), AT90·91 0. 긴 네 글/본문 예산 두 개에서 실제 NSWindow와 합성 wheel로 두 하단→상단 왕복 동안 새 퇴거·복원, 총 6회 ID 조회, root·page next/complete·읽음 보존을 확인했다. 각 가장자리로의 위치 설정은 프로그램 동작이며 실물 입력/부하 측정이 아니다.
- 하단 callback 제거 mutation 최종 빌드 0/시험 1: VIEW_CYCLE_STARTED 확인 후 RESTORE_READY 대기 15초 timeout. 첫 mutation은 왕복 이전 즉시 anchor 검사에서 실패했으므로 결함 검출 증거로 세지 않았다. 비동기 keep 완료까지 동일 <1point 조건을 기존 제한 내 기다리도록 시험을 수정했고 marker로 단계를 구별했다. 초기 로그 보존. scan·AST·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 기본 빌드/AT90·91은 최종 제품 소스와 동일하며 이후 변경은 기본 빌드에서 비활성인 하네스 조건부 시험 영역뿐이다.
- 남음: 최종 소비자 감사에서 resident 답글 없이 root만 남은 하단 경계와 단일 펼친 카드 활성 렌더 예외를 확인한다. 이후 관련 회귀·history 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 35 — root-only 하단 복원

- 기준 `c82fbb27274cd398bddf13cf6adc20b39a458e8a` → `5cbc8d2816bda52f68f904ecccda6dfa24e498e1`, 배정 브랜치 clean. View 한 파일·시험 두 파일 변경. historyMode:false 유지.
- 보유 답글이 전혀 없을 때 View.restoreNewer는 실제 보유 root의 원래 seq를 하단 경계로 삼는다. 답글이 있으면 기존 표시/보유 답글 최대 seq를 그대로 사용한다. 기존 Model nearest-after 및 인증 Coordinator restore를 재사용하며 cursor 초기화/전체 reload 없음.
- [증거](evidence/task04-root-only/checks.json): 별도 빌드 0, root-only 작은 실제 경로 1개 통과. 본문 예산 1개에서 root만 보유함을 확인한 뒤 실제 NSWindow·합성 아래 wheel→인증 resolve 1회→seq 2 답글 복원 및 root/커서/읽음 보존·실제 삭제 정리를 확인했다. root 경계 제거 mutation 빌드 0/시험 1(RESTORE_READY 15초 timeout; 자식 종료/회수).
- 전체 최초 실행은 view-long 15초 timeout으로 30 통과/1 실패. 같은 항목 단독은 통과, 전체 최종 31개 통과(27.52초). 최초 실패 원인은 미확정이며 로그를 보존한다. 오차/timeout/단정 변경 없음. scan·AST·diff 0, 동결 semantic 불변. 기본 빌드·AT90/91은 이번에 반복하지 않았다. 자체 점검이며 독립 검증 아님.
- A5 감사: NativeThreadCard.set은 layout.placed의 모든 post/mark/note에 TextKit 저장소를 만들고 모든 accessory를 생성한다. 카드 한 행 일부가 보인다는 사실은 타일별 viewport 제한을 뜻하지 않는다. 이미지 16MiB는 캐시 강한 보유 상한이며 활성 타일의 공유 bitmap은 별도 예외; 10MiB는 지연 텍스트 세대 추가 보유 제한이다. 둘 다 전체 렌더/RSS 상한이 아니다. 현재 프로토콜의 단일 펼친 카드 표시 예외를 유지하며 계측 한계를 숨기지 않는다.
- 남음: 최초 view-long timeout의 단계별 관측과 기존 단일 카드 표시 예외에 대한 최종 수락 판정을 명시한다. 전체 소비자 감사·제품 기본 모드 전환/대체 legacy 정리 및 관련 회귀는 미완료다. 기능 활성화와 성능/운영 게이트를 혼동하지 않는다. 부하 재실행·운영 설치·푸시 금지 유지.


## 직접 구현 체크포인트 36 — 복원 실패 관측·카드 소비자 감사

- 기준 `5cbc8d2816bda52f68f904ecccda6dfa24e498e1` → `8a877f4c47200aa63a2bc767f8ec30eb520687cc`, 배정 브랜치 clean. 제품 View·시험 두 파일 변경, historyMode:false 유지.
- 하네스 stderr에 initial-open/완료, view-ready, first-wheel/복원 완료, second-wheel, anchor-settled를 기록하고 성공한 View 시험에서 순서를 확인한다. wait 오류는 현재 단계를 포함하며 Python timeout은 자식 종료/회수 후 단계 목록·stderr를 남긴다. 15초 제한·anchor 허용 오차·기존 단정은 불변. 체크포인트 35 최초 timeout 원인을 소급 확정하지 않는다.
- 실제 소비자 감사에서 카드 분기/삭제 표시가 부분 messages/replies로 전체 사실을 판단함을 발견했다. history 모드의 직원 글 존재는 summary.activity.latestEmployeeTime != nil, 답글 수는 summary.messageCount-1로 교체했다. 기존 서버 값의 의미를 직접 확인했고 새 API/필드 없음. legacy 조건은 불변.
- [증거](evidence/task04-consumer-final/checks.json): 별도 빌드 0, 최종 작은 실제 경로 32개 통과(28.71초). 새 owner-root/본문 예산 1개 fixture에서도 분기 버튼이 유지된다. 최초 새 fixture의 필수 응답 필드 누락으로 invalidResponse가 발생했고 파일/버튼/reply_state를 정상 fixture에 추가했다. 실패 로그 보존. 상단 callback 제거 mutation은 first-wheel 뒤 restore_changed_page_or_semantics, 부분 본문 분기 조건 mutation은 unloaded_employee_branch_missing으로 각각 실패했다(각 Swift -5). scan·AST·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- A5 최종 기능 판정: design의 단일 표시/pin 예외를 적용한다. 본문 직렬화·UTF-16/TextKit payload·bitmap cache의 예산/초과 관측과 수명 증거는 수락하되 attributes/glyphs/ImageIO 일시 메모리/AppKit/GPU/RSS 전체 상한·성능 예산 수락으로 확대하지 않는다. 같은 제한을 반복 시험하는 일을 새 게이트로 만들지 않는다. A4 View 왕복(cp34)과 Coordinator content 취소/왕복(cp28)의 서로 다른 증거를 유지한다.
- 남음: 제품 진입점의 history 기본 전환 및 그로 대체되는 앱 legacy 초기 cache/replay·로컬 전체 검색/집계 경로 정리와 관련 회귀. 서버 구 앱 호환 replay, 읽음 legacy 마이그레이션, 원본 rollback 자료를 앱 구 경로와 혼동하여 삭제하지 않는다. notices/questions 전체 메타데이터 예외의 규모별 예산 및 맥북/운영/최종 독립 검토는 TASK-05 미검증이며 부하 재실행 금지 유지. 활성화·최종 완료 선언 없음.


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


## 체크포인트 44 — 첨부 호환 수정과 기준 브랜치 통합 판단

대상 `9db74fa4b0537c965b8a80fa82e19a68fa8ce906`. 서버 전체 회귀가 시각 없는 기존 등록 첨부의 다운로드에서 KeyError를 검출했다. 등록 확인과 다운로드는 유지하고 시각이 필요한 메타데이터 요청에는 404를 반환한다. 개별 삭제 후 접근 거절과 정리를 기존 시험에서 함께 확인했다.

격리 서버 회귀 163개, 게이트 수락 34개, 실제 앱 경로 32개, 원본 앱·캐시 계약 5개 통과. 17사건 journal의 최종 replay 프레임과 적용 head를 일치시켜 동결 관측 30개의 집계·읽음·알림·검색·정렬 비교가 통과했다. 단체방 사장 글을 포함한 서울 시각 전체 복사도 구 앱과 일치했다. context 2MiB, query 64KiB, UTF-8 검색 4096바이트와 응답 512KiB에서 경계값과 1바이트 초과를 시험했다. 응답 크기는 실제 HTTP의 결과 직렬화 직전에 고정값을 주입했다. 오류 응답 필드·fixture 원본 기록 재구성 전후 바이트도 확인했다. [검증 기록](evidence/task04-final-boundaries/checks.json).

설계 적합성(4.2)은 배정 브랜치의 제한 조회·원본 보존에 대해 자체 점검했다. 전체 판정은 부분 완료다. 개발 main `9bf18368873135c79ab0b9763da365f7ead5dd33`과의 가상 병합은 9개 파일에서 충돌했다. main은 로컬 전체 timeline에서 파생한 홈 정렬·판정·알림의 재사용을 시험하고, history 제품은 서버의 전체 집계와 제한 본문을 소비한다. 두 작업의 시험 의도가 겹치는 지점이므로 사용자 지시에 따라 실제 병합 전에 판단을 요청했다. 제안은 전체 정렬·읽음·알림의 권위는 서버에 유지하고 표시 파생값의 캐시와 무효화·입력 응답성은 통합하는 것이다. 기존 성능 시험의 기대 계산 횟수는 제품/참조 경로를 구분해 재검토한다.

부하 금지와 운영 설치 금지 유지. 맥북 재설치 성능 실측, 독립 최종 검토, 통합본 회귀·현재 명세 및 푸시가 남았다. 공개 이력과의 병합·원격 쓰기는 수행하지 않았다.

## 체크포인트 45 — 개발 main 표시 최적화 통합

사용자가 서버 전체 집계를 기준으로 통합하도록 선택했다. 개발 커밋 `9db74fa4b0537c965b8a80fa82e19a68fa8ce906`에 달력 최적화까지 포함된 main `2861fcd74cfca44d0a3b72bdfee7434b7426c076`을 병합한 결과는 `694527e2ceeb378556a338deeef96e2769413799`다. 두 부모를 보존했고 배정 worktree는 clean이다.

홈 순서는 서버 threadOrder, 읽음·질문·알림·스레드 상태는 서버 context의 집계를 사용한다. 표시 계층은 로딩한 본문·날짜·달력 결과와 동기 렌더 범위의 사이드바를 재사용한다. summary/context 또는 회원 상태가 바뀌면 렌더 범위를 무효화한다. 표시 본문 캐시는 history 렌더 종료 시 표시 대상에서 빠진 항목을 제거한다. 측정 캐시는 본문을 약하게 참조한다. 입력 갱신·선택 표시·구 앱 참조 경로를 함께 통합했고 현재 표시 계약을 docs/spec/current/hejo-performance.md에 반영했다.

설계 적합성(4.2) 자체 점검: 인증된 페이지에서 실제 본문 1개/전체 unread 2개인 상태로 홈·사이드바·알림·스레드 판정을 읽어 로컬 전체 계산 0회를 확인했다. 참조 구성은 기존 HP-01~03의 계산·통지 검사를 유지한다. 제품 AppMain·참조 시험·transport·현재 계약 진단 빌드 성공. 실제 앱 경로 32개, 구 앱·캐시 계약 5개, 작은 AppKit 기능 묶음 10개 통과. 최종 Python 서버·수락 시험은 460개 통과(기존 경고 2개). [검증 기록](evidence/task04-main-integration/checks.json).

TASK-05 기획 재검토: 이전 기준 runner는 WS만 계수하고 timeout이면 단계별 기록을 반환하지 않는다. 제품의 인증 HTTP 초기 응답과 스크롤 요청을 포함하는 별도 계측이 필요하다. 기존 load.json을 보존하며, 재개 전 작은 fixture로 요청별 HTTP/WS 바이트와 head, 최초 화면·입력·스크롤 시각, 외부 감독의 중간 결과 저장 및 강제 종료 뒤 자식 정리를 검증한다. 부하 실행·운영 설치에는 별도 인계가 필요하다. 실측·맥북 관측·독립 검토·푸시가 남아 전체 판정은 부분 완료다.
