# HEJO-ALERT-SEEN 수락 시험

- 판: 2판(spec 2판과 짝, 계획 검증 F1·F2 반영) · 상태: 명세 확정 / 코드 미작성 / 실행 전 / 독립 검토: 계획 검증 진행 중([plan-review.md](../../docs/changes/HEJO-ALERT-SEEN-20261125/plan-review.md))
- 가짜 홈·가짜 명부만 쓴다. 직원 id는 `alpha` 같은 가짜 값, 멘션 예시는 `@acct`·`@a`·`@b`.
- **앱 시험의 관측 환경:** 출시 경로인 기록 나눠 받기 모드에서 관측한다(`app/Tests/HistoryTransportHarness.swift` + `gate/tests/history_transport_app.py` 같은 실제 HTTP 대역 문). 관측값은 (1) 문이 받은 읽음 요청(action·room·thread), (2) 그 뒤 문의 허브 상태 `bell:`·`thread:` 키, (3) 컨트롤러의 가운데 창 스냅숏(`drawerSnapshot`)에 그 카드가 있는지다. 레거시 참조 모드 시험(`app/scripts/test.sh`)의 기존 AT-TD-39·AT-UC-17·AT77은 회귀로 함께 통과해야 한다.
- 증거 수준: 공통 5절 2(대역 통합). 실제 서버·설치 앱 확인은 릴리스 작업.
- **기준본 실행(F1):** 모든 시험을 제품 코드를 고치기 전에 착수 커밋 위에 먼저 작성해 실행하고, 아래 "기준본 기대" 열과 맞는지 로그로 남긴다. **보존**은 기준본에서 이미 통과해야 하는 시험이다(실패하면 시험이 틀렸거나 현황이 설계와 다르므로 제품을 고치지 말고 멈추고 보고). **재현**은 기준본에서 실패해야 하는 시험이다(통과하면 재현이 안 된 것이므로 멈추고 보고). 수정본에서는 모두 통과해야 한다.
- 각 선택은 그 동작 직후 조정자 작업이 끝날 때까지 기다린 뒤 관측한다. 읽음 요청 관측은 action별로 센다(`thread`와 `notice`는 서로 다른 요청).

| 시험 | AC | 입력·절차 | 기대값(출처: spec 4절, 사용자 결정 D-01·D-02) | 기준본 기대 |
|---|---|---|---|---|
| AT-AS-01 | AS-01.AC-01 | 알림 스레드 1건(24시간 안, 직원 글만). 가운데 창 카드 선택(`selectDrawerCard`, 클릭과 같은 경로) | 읽음 요청 `notice` 1건(그 key) → `bell:`=`thread:`=그 스레드 최대 seq → 스냅숏에서 카드 없음. 선택된 스레드 = 그 key | 보존 |
| AT-AS-02 | AS-01.AC-02 | 같은 준비. 방에 들어간 뒤 채팅의 스레드 카드 클릭 경로(`chooseThread`) | AT-AS-01과 같음 | 보존 |
| AT-AS-03 | AS-01.AC-04 | 알림 스레드가 가장 최근인 방에 사이드바로 들어간다(`chooseEmployee`). 자동 선택이 끝날 때까지 기다린다 | 선택된 스레드 = 그 알림 스레드, 답글 모드. 그 key에 대한 `notice` 읽음 요청 0건, `bell:` 키 없음, 스냅숏에 카드 있음 | 보존 |
| AT-AS-04 | AS-01.AC-03 | AT-AS-03 직후 "답글" 버튼 동작(`writeReply`, 버튼 invoke와 같은 경로) | 선택·답글 대상 그대로, `notice` 읽음 요청 1건 → 카드 없음 | 재현(`notice` 0건·카드 남음) |
| AT-AS-05 | AS-01.AC-05 | 같은 방·같은 타임스탬프의 알림 스레드 3건(첫 줄이 서로 다른 가짜 본문). 그중 가운데 것을 채팅에서 클릭 | 그 1건만 `bell:` 생김, 스냅숏 알림 카드 2건 남음(남은 2건의 messageID가 고르지 않은 두 스레드) | 보존 |
| AT-AS-06 | AS-01.AC-06 | 답 요청 스레드(reply_state=asked) 1건. 카드 선택 → 스레드 클릭 → "답글" 버튼 | 세 동작 뒤에도 `notice` 읽음 요청 0건, 카드 남음. 이어서 사장 답 전송 → 카드 없음 | 보존 |
| AT-AS-07a | AS-01.AC-07a | 대역 문(`gate/tests/history_transport_app.py`의 요청 가로채기)이 `read_plan` 중 `action == "notice"`만 409(`state_not_ready`)로 거절, 나머지 정상. 창 보임. 알림 스레드를 채팅에서 클릭 | 크래시·모달 없음, 선택 = 그 key. `thread` 요청 1건 성공 → `thread:` = 그 스레드 최대 seq(정상). `notice` 요청 1건 실패 → `bell:` 없음, 카드 남음. 조정자 실패 줄은 있어도 됨 | 보존 |
| AT-AS-07b | AS-01.AC-07b | 대역 문이 모든 `read_plan`을 409로 거절. 같은 클릭 | 크래시·모달 없음, `thread:`·`bell:` 모두 클릭 전 값 그대로, 카드 남음 | 보존 |
| AT-AS-07c | AS-01.AC-07c | 07a·07b 각각 뒤 대역 문을 정상으로 돌리고 같은 스레드를 다시 클릭 | `notice` 요청이 새로 1건 나가 성공 → `bell:` 생김, 카드 없음 | 보존 |
| AT-AS-08 | AS-01 전체(단일 입구) | 정적 검사: `grep -n markAlertSeen app/Sources/*.swift` | 정의 1줄 + 호출 1줄. 호출이 있는 함수가 직접 선택 입구이고, `reveal`·`chooseThread`·`writeReply`(남아 있으면 카드 안 여는 버튼)가 그 입구를 부른다. `selectAutomatic`·임시글 복원은 부르지 않는다 | 재현(호출 2줄) |
| AT-AS-09 | AS-02.AC-01~07 | 문 pytest(`gate/tests/test_history_queries.py`에 추가): 가짜 기록장에 알림 스레드·질문 스레드를 만들고 요약의 `notice.preview`를 본다. 본문 표: `"@acct\n\n요약: 가짜 소식 하나"`, `"@a @b\n본문 줄"`, `"@acct 안녕하세요\n둘째 줄"`, `"@acct"`, `"@acct\n\n"`, `"보고 제목\n둘째 줄"`, `"@ 본문\n둘째"`, 멘션 줄 + 400자 둘째 줄, 질문(reply_state=asked)의 `"@acct\n질문 줄"` | 차례로 `"@acct · 요약: 가짜 소식 하나"`, `"@a @b · 본문 줄"`, `"@acct 안녕하세요"`, `"@acct"`, `"@acct"`, `"보고 제목"`, `"@ 본문"`, 300 글자 묶음에서 잘린 `"@acct · …"`(길이 = 300), `"@acct · 질문 줄"` | 재현(멘션 줄 사례가 옛 첫 줄 값). 멘션 아닌 사례는 같은 값 |
| AT-AS-10 | AS-02.AC-08 | AT-AS-09의 같은 요약에서 `title`·`preview`·`rootPreview`, 섬 질문 목록의 `preview` | 기준 커밋과 같은 값(본문 첫 48·80·240, 질문 첫 줄 24) | 보존 |
| AT-AS-11 | 회귀 | `bash scripts/test.sh`(gate pytest + 앱 시험), 기록 하네스 전체, `python3 scripts/scan_private.py` | 기준 커밋 대비 새 실패 없음, 개인값 검사 통과 | 기준 실패 목록 기록 |
