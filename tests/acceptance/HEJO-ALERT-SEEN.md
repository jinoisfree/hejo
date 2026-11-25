# HEJO-ALERT-SEEN 수락 시험

- 판: 1판(spec 1판과 짝) · 상태: 명세 확정 / 코드 미작성 / 실행 전 / 독립 검토 없음(일반 위험, 사전 검토 생략 이유는 tasks.md)
- 가짜 홈·가짜 명부만 쓴다. 직원 id는 `alpha` 같은 가짜 값, 멘션 예시는 `@acct`·`@a`·`@b`.
- **앱 시험의 관측 환경:** 출시 경로인 기록 나눠 받기 모드에서 관측한다(`app/Tests/HistoryTransportHarness.swift` + `gate/tests/history_transport_app.py` 같은 실제 HTTP 대역 문). 관측값은 (1) 문이 받은 읽음 요청(action·room·thread), (2) 그 뒤 문의 허브 상태 `bell:`·`thread:` 키, (3) 컨트롤러의 가운데 창 스냅숏(`drawerSnapshot`)에 그 카드가 있는지다. 레거시 참조 모드 시험(`app/scripts/test.sh`)의 기존 AT-TD-39·AT-UC-17·AT77은 회귀로 함께 통과해야 한다.
- 증거 수준: 공통 5절 2(대역 통합). 실제 서버·설치 앱 확인은 릴리스 작업.

| 시험 | AC | 입력·절차 | 기대값(출처: spec 4절, 사용자 결정 D-01·D-02) |
|---|---|---|---|
| AT-AS-01 | AS-01.AC-01 | 알림 스레드 1건(24시간 안, 직원 글만). 가운데 창 카드 선택(`selectDrawerCard`, 클릭과 같은 경로) | 읽음 요청 `notice` 1건(그 key) → `bell:`=`thread:`=그 스레드 최대 seq → 스냅숏에서 카드 없음. 선택된 스레드 = 그 key |
| AT-AS-02 | AS-01.AC-02 | 같은 준비. 방에 들어간 뒤 채팅의 스레드 카드 클릭 경로(`chooseThread`) | AT-AS-01과 같음 |
| AT-AS-03 | AS-01.AC-04 | 알림 스레드가 가장 최근인 방에 사이드바로 들어간다(`chooseEmployee`). 자동 선택이 끝날 때까지 기다린다 | 선택된 스레드 = 그 알림 스레드, 답글 모드. 그 key에 대한 `notice` 읽음 요청 0건, `bell:` 키 없음, 스냅숏에 카드 있음 |
| AT-AS-04 | AS-01.AC-03 | AT-AS-03 직후 "답글" 버튼 동작(`writeReply`, 버튼 invoke와 같은 경로) | 선택·답글 대상 그대로, `notice` 읽음 요청 1건 → 카드 없음 |
| AT-AS-05 | AS-01.AC-05 | 같은 방·같은 타임스탬프의 알림 스레드 3건(첫 줄이 서로 다른 가짜 본문). 그중 가운데 것을 채팅에서 클릭 | 그 1건만 `bell:` 생김, 스냅숏 알림 카드 2건 남음(남은 2건의 messageID가 고르지 않은 두 스레드) |
| AT-AS-06 | AS-01.AC-06 | 답 요청 스레드(reply_state=asked) 1건. 카드 선택 → 스레드 클릭 → "답글" 버튼 | 세 동작 뒤에도 `notice` 읽음 요청 0건, 카드 남음. 이어서 사장 답 전송 → 카드 없음 |
| AT-AS-07 | AS-01.AC-07 | 대역 문이 읽음 요청에 409(`state_not_ready`)를 준다. 알림 스레드를 채팅에서 클릭. 그다음 대역 문을 정상으로 바꾸고 다시 클릭 | 첫 클릭: 앱 크래시·모달 없음, 선택 = 그 key, 허브 상태 변화 없음, 카드 남음. 두 번째 클릭(재시도): `bell:` 생김, 카드 없음 |
| AT-AS-08 | AS-01 전체(단일 입구) | 정적 검사: `grep -n markAlertSeen app/Sources/*.swift` | 정의 1줄 + 호출 1줄. 호출이 있는 함수가 직접 선택 입구이고, `reveal`·`chooseThread`·`writeReply`(남아 있으면 카드 안 여는 버튼)가 그 입구를 부른다. `selectAutomatic`·임시글 복원은 부르지 않는다 |
| AT-AS-09 | AS-02.AC-01~07 | 문 pytest(`gate/tests/test_history_queries.py`에 추가): 가짜 기록장에 알림 스레드·질문 스레드를 만들고 요약의 `notice.preview`를 본다. 본문 표: `"@acct\n\n요약: 가짜 소식 하나"`, `"@a @b\n본문 줄"`, `"@acct 안녕하세요\n둘째 줄"`, `"@acct"`, `"@acct\n\n"`, `"보고 제목\n둘째 줄"`, `"@ 본문\n둘째"`, 멘션 줄 + 400자 둘째 줄, 질문(reply_state=asked)의 `"@acct\n질문 줄"` | 차례로 `"@acct · 요약: 가짜 소식 하나"`, `"@a @b · 본문 줄"`, `"@acct 안녕하세요"`, `"@acct"`, `"@acct"`, `"보고 제목"`, `"@ 본문"`, 300 글자 묶음에서 잘린 `"@acct · …"`(길이 = 300), `"@acct · 질문 줄"` |
| AT-AS-10 | AS-02.AC-08 | AT-AS-09의 같은 요약에서 `title`·`preview`·`rootPreview`, 섬 질문 목록의 `preview` | 기준 커밋과 같은 값(본문 첫 48·80·240, 질문 첫 줄 24) |
| AT-AS-11 | 회귀 | `bash scripts/test.sh`(gate pytest + 앱 시험), 기록 하네스 전체, `python3 scripts/scan_private.py` | 기준 커밋 대비 새 실패 없음, 개인값 검사 통과 |
