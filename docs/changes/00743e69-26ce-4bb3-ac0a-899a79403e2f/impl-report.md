# 채팅방 진입 구현 인계

- 작업은 마지막 읽던 글 또는 최신 스레드에서 방을 열고, 약 10개와 창 높이에 맞춰 대화를 준비하며, 읽던 위치를 유지하면서 앞뒤 스레드를 이어 보는 것이다.
- 받은 설계는 [구현 전 인계](handoff.md), [보완 설계](design.md), [재인계 판정](verdict.md)이다. 공개 기준은 `40ca6cc6c58d41de27fb24feb95af9fc9797025a`다. 연합개발 일반 위험이며 필요한 증거는 수준 2·3이다.
- 구현 worktree와 브랜치는 각각 `../.worktrees/hejo-chat-entry-20261129`, `hejo-chat-entry-20261129`다. 검증 기록은 작업 worktree의 `.build/chat-entry/`에 둔다.

## 동작과 책임

`ConversationView`는 AppKit 대화 목록에서 실제 보이는 글 ID와 상대 Y를 읽어 창 메모리에 보관한다. 공항·계정·로그인 세대의 경계에서 폐기하고, 연결 세대 변경 때 같은 계정의 위치를 새 조회로 복원한다. 작성 대상과 초안은 기존 경로가 유지한다. 접기 전에 위치를 보관하고 펼칠 때 실제 글이 놓인 한 화면을 준비한다.

`ThreadWindow`는 양쪽 경계의 복합 키와 10개 표시 단위를 관리한다. `HistoryCoordinator`는 기존 문 조회로 대상 근처의 요약과 필요한 본문을 얻는다. 대상 지정 커서를 최신 목록 커서와 구분하며, 복합 키가 확인되지 않으면 같은 scope의 일반 조회를 확인한다. 읽기 중 높이 변화와 앞쪽 삽입은 `NativeThreadList`의 위치 보정으로 처리한다. 기존 진입의 이중 위치 지정과 공개 목록의 뒤쪽 고정 표시 경로를 대체했다.

도중 발견한 스냅샷 슬롯 한도는 방 변경 때 조회 컨텍스트를 새로 잡고, 이미 확보한 이전 커서를 재사용하며, 슬롯 부족 때 한 번만 새 컨텍스트에서 재시도하는 방식으로 처리했다. 서버 메시지 형식·읽음 원본·운영 설정 변경은 없다.

## 구현자 판단

제품 코드 구현 완료. 합성 통합과 실제 AppKit 실행으로 증거 수준 2·3을 확보했다. 아래에 기록한 실환경 변형과 기준 커밋에서도 실패한 전체 시험이 남아 있어 제품 최종 판정은 독립 검토에 넘긴다.

## 검토 대상

- 공개 작업 브랜치 `hejo-chat-entry-20261129`. 공개 원격 `github/main`은 조회 시 기준 `40ca6cc6c58d41de27fb24feb95af9fc9797025a`였고, 로컬 후보는 그 위 세 커밋이다.
- 제품 구현은 `fa4fb64ecd45b410de31a6a38d089d2d9b982e6c`, 추가 AppKit 계측과 재실행 시험은 `cee66c3837ba2e2f89352fd2699831c140d5544c`다. 홈 카드 읽음 회귀 시험의 대상 식별을 실물 루트 ID에 맞춘 `7832b16a3d92be23263ebd1cce19bd5493f728c5`가 최종 검토 대상이다.
- `AppDelegate.swift`에서 접기·펼치기의 화면 수명을 연결하고 `GateClient.swift`에서 로그인 세대를 구분했다. `ConversationModel.swift`는 지정 조회에서 요약 투영을 갱신하면서 일반 목록 커서를 보존한다.
- `HistoryChatEntryHarness.swift`, `HistoryChatEntryFixture.py`는 실제 AppKit 창과 루프백 문에 합성 기록을 사용한다. `HistoryAutoloadHarness.swift`의 기존 목록·경계 시험은 10개 표시 단위에서 기존 검증 목적을 수행하도록 스크롤 횟수만 맞췄다. 수락 명세와 기존 판정문은 그대로다.
- 지정 위치의 계산을 복사한 소스에서 한 행 밀어 시험하면 6~15번 확인이 7~16번으로 바뀌어 실패했다. 원본 코드는 종료 0, 변형은 종료 2였다. 이 범위 외 조건은 실제 AppKit·루프백에 대한 지연과 오류 주입으로 검사했다.

## 수락 시나리오 관측

| 번호 | 관측한 결과 |
|---|---|
| 1 | 먼 답글의 첫 카드 표시, 이전 위치가 없는 방의 최신 표시, 삭제 확인 뒤 최신 표시를 관측했다. 앞선 로딩 표시 동안 엉뚱한 최신 카드가 나오지 않았다. |
| 2 | 800×600pt의 실제 대화 목록에서 10개와 전체 4개인 방의 4개를 확인했다. 별도 실제 AppKit 목록의 800×1000pt 시험에서는 높이 40pt 카드로 열 개씩 늘려 30개에서 화면을 채웠다. |
| 3 | 첫 10개가 앞 5개와 뒤 10개로 각각 늘어 15개와 25개가 됐다. 서버 순서, ID 중복 없음, 선택·읽음 불변, 같은 커서 요청 중첩 없음이 시험에 포함됐다. |
| 4 | 저장 위치의 앞쪽에 행을 붙인 뒤 답글 Y가 −12pt였다. 별도 AppKit 목록에서 앞 10개를 붙이고 위쪽 합성 이미지의 높이를 160pt 늘린 16개 샘플도 −12pt였다. 실제 첨부 전송의 이 구간은 미실행이다. |
| 5 | 기존 검색·알림·본문 자동 로딩·스트리밍·오류 재시도는 자동 로딩 회귀 명령으로 검사했다. 실행 결과는 다음 절에 기록한다. |
| 6 | 다른 스레드의 초안과 목적지가 유지됐다. 같은 임시 데이터 폴더에서 새 프로세스로 열면 최신이 나왔다. 먼 홈 대상의 복합 키와 조회 재시도도 확인했다. |
| 7 | 먼 대상은 전체 130개 중 6~15번으로 열렸다. 뒤쪽 확장 10개와 별도 AppKit 목록의 마지막 남은 3개를 확인했다. |
| 8 | 이전 방 요청을 실제로 보류하고 새 방의 요청과 레이아웃이 안정된 뒤 해제했다. 선택과 표시 위치 변화가 없었다. 같은 방 요청 교체와 사용자 입력은 기존 자동 로딩 회귀의 해당 시나리오를 참조한다. |
| 9 | 접기·펼치기 직후 첫 대화 프레임의 답글 위치가 −12pt였다. |
| 10 | 방의 최초 지정 10~59번, 동일 anchor와 후속 커서의 1~9번, 첫 표시 6~15번을 확인했다. 홈에서는 두 방에 같은 ID를 둔 134개 입력의 모호한 404 뒤 50·50·34개를 읽어 정확한 대상을 찾았다. 일시적 503도 별도로 기록됐다. |
| 11 | 같은 계정 재접속의 이전 요청을 새 welcome 뒤에 풀었다. 이어진 10개 샘플이 모두 −12pt였다. 같은 공항 로그아웃·다시 로그인에서 최신이 나왔다. 별도 허브 계정으로의 실제 전환은 미실행이다. |
| 12 | 준비된 화면이 추가 HTTP 응답을 보류한 상태에서 이전 답글과 10개를 먼저 표시했다. |

AppKit 관측과 별도로 실제 화면 녹화 파일은 생성하지 않았다. 합성 창의 PNG, 표시 주기 좌표, AppKit 위치 추적, 문 요청 시각과 커서 기록을 남겼다. 독립 검토에서 전체 시험의 기준 실패와 미실행 실환경 변형의 판정을 확인한다.

## 명령과 증거

아래 로그는 공개 작업 worktree의 `.build/chat-entry/` 기준이다. `run.sh`는 임시 합성 `HERMES_HOME`으로 작업하고 명령 종료 때 임시 영역을 정리한다. 빌드와 Swift 회귀에 쓴 제품 소스는 최종 대상과 동일하다.

| 명령 | 종료 | 결과 및 로그 |
|---|---:|---|
| `bash .build/chat-entry/run.sh build` | 0 | 서명 포함 제품 빌드. `build.log`. |
| `bash .build/chat-entry/run.sh transport` | 0 | 해당 제품 소스와 AppKit·HTTP 시험 빌드. `transport.log`. |
| `bash .build/chat-entry/run.sh acceptance` | 0 | 실제 AppKit 합성 시나리오와 프로세스 재실행 통과. `acceptance.log`, `acceptance/frames.jsonl`, `acceptance/geometry.json`, `acceptance/layout.jsonl`, `acceptance/requests.json`, `acceptance/restart/frames.jsonl`. |
| `bash .build/chat-entry/run.sh history` | 0 | 공개 모드의 기존 자동 로딩 회귀 72개 통과. 전량 수신 시나리오는 별도 실행. `history-final.log`. |
| `bash .build/chat-entry/run.sh transport-legacy`, `pytest app/Tests/HistoryAutoloadFixture.py::test_history_autoload[legacy]` | 0·0 | 전량 수신 모드 빌드와 화면 회귀 1개 통과. `transport-legacy-final.log`, `legacy.log`. |
| `bash .build/chat-entry/run.sh guard` | 0 | 공개값 정적 검사. `guard.log`. |
| `git diff --check 40ca6cc6..HEAD` | 0 | Git 공백 오류 검사. 별도 로그 없음. |
| `bash .build/chat-entry/run.sh app` | 0 | 최종 후보에서 홈 카드 읽음 21개, 위치 추적, 버튼 hover 11개를 포함한 앱 전체 스크립트 성공. `app.log`. 이전 홈 ID 가정 실패는 `app-card-key-first.log`. |
| `bash .build/chat-entry/run.sh suite` | 1 | pytest 865 통과·22 실패. 시작 커밋은 동일 조건에서 866 통과·21 실패였다. 유일하게 달랐던 Discord 시험은 두 변경본에서 각각 단독 재실행해 종료 0. `suite.log`, `baseline-suite.log`, `candidate-discord.log`, `baseline-discord.log`. |
| `git ls-remote github refs/heads/main`, `git merge-base --is-ancestor github/main HEAD` | 0·0 | 공개 원격 기준과 후보 조상 관계 확인. `remote-main.log`. |
| `HistorySession.rows` 합성 조회와 스키마 인라인 검사 | 0 | 130개의 일반 페이지 81~130·31~80·1~30과 지정 페이지 10~59·1~9 검증. `query-contract.log`. |
| `xcrun swift` 범위 계산과 한 행 변형 검사 | 0·2 | 원본과 한 행 변형을 구분함. `window-mutation.log`. |
| `pytest app/Tests/test_card_alert_transport.py` | 0 | 마지막 후보의 홈 클릭 등 21개 통과. `card-alert.log`. |
| `app-tests --wait-jitter`와 추적 판독, `app-tests --button-hover` | 0·0 | 앞선 앱 시험 바이너리에서 단독 실행. 바뀐 홈 카드 시험과 독립된 동일 제품 코드다. `wait-jitter.log`, `button-hover.log`. |

최종 AppKit 수락 실행의 창 좌표는 281개, 별도 이미지 위치 좌표는 16개, 재실행 좌표는 53개다. 실제 화면 변화는 근거 파일에서 확인할 수 있다.

## 남은 확인과 독립 검토

운영용 첨부가 늦게 내려오는 실제 경로와 별도 허브 계정 로그인 전환은 미실행이다. AppKit 합성 이미지 높이 변경 및 같은 공항의 로그아웃·재접속과 구분한다. 기기 로컬 위치의 수명에는 영속 데이터 이관이 없다. 404의 복합 키 탐색과 같은 계정의 지연 응답 처리, 연결 세대로 자르는 경계를 집중 검토한다.

## 2차 구현 보완 · 직접 펼침

- 시작 후보 `7832b16a3d92be23263ebd1cce19bd5493f728c5`, 보완 후보 `067ffa0e8c4fe824caee53d837d06d5f436e8852`, 공개 작업 브랜치 `hejo-chat-entry-20261129`. 위 첫 구현의 해시와 로그는 당시 근거다.
- `ConversationView`의 카드·답글 묶음 직접 펼침은 하나의 탐색 요청으로 처리한다. 확정된 마지막 메시지의 실제 프레임이 생길 때 끝을 한 번 배치한다. 긴 마지막 메시지에는 본문 펼침을 적용한다. 복원·검색의 지정 글 이동은 기존 메시지 대상을 사용한다.
- `ConversationModel`은 실제 최근 끝까지 도달한 쪽에서 마지막 메시지 ID를 제공한다. `HistoryCoordinator`는 기존 요청 순서 안에서 직접 펼침의 최근 쪽을 방·사이드바 집계보다 먼저 받고, 진행 중인 선택 조회와 중복을 줄였다. 이전 두 컨텍스트의 스냅샷 슬롯이 남아 일시 실패한 경우에만 제한된 새 컨텍스트 재시도를 쓴다. 대기 중 스크롤·다른 이동·방 전환은 해당 펼침과 위치 요청을 취소한다.
- 테스트에는 서버의 시계와 용량에 영향을 주지 않도록 별도 합성 스냅샷에서 얻은 과거 답글 쪽을 주입했다. 최근 본문은 기존 실제 HTTP 경로로 받아 보류·해제했다. 계정 전환은 동일한 합성 게이트 연결에서 두 회원 상태를 차례로 연결해 로그인 세대 변경 없이 화면 기억 키가 구분되는지 관측했다.

### 시험 13과 계정 전환의 증거

- `acceptance/direct-frames.json`에서 카드 첫 펼침과 답글 묶음 첫 펼침 모두 실제 마지막 답글의 높이 1,249pt, 창 높이 600pt, 메시지 하단과 창 하단 5,037pt로 두 하단의 편차가 0pt였다. 원글만 있는 스레드도 두 하단이 2,111pt로 일치했다. 각각 `direct-card-first.png`, `direct-pile-first.png`, `direct-root-first.png`를 저장했다.
- 원래 중간 답글만 가진 동안 그 위치로의 이동 0회, 최근 응답 뒤 위치 명령 1회. 입력과 방 전환 뒤 늦은 응답의 위치 명령 0회. 검색과 방 복원에서는 지정 중간 답글이 남았다. `acceptance/layout.jsonl` 및 `acceptance/requests.json`.
- 합성 계정 전환 뒤 첫 화면은 새 계정의 최신 10개였다. `acceptance/account-switch-first.png`, `acceptance/frames.jsonl`. 운영 계정 로그인과 외부 첨부 전송은 실행하지 않았다.

### 최종 후보 명령과 로그

명령은 공개 작업 worktree에서 실행했다. 로그 경로는 `.build/chat-entry/direct/` 기준이다.

| 명령 | 종료 | 결과 및 로그 |
|---|---:|---|
| `bash .build/chat-entry/direct/run.sh transport` | 0 | 공개 제품 경로에 연결되는 AppKit 수락 실행 파일 빌드. `transport.log`. |
| `bash .build/chat-entry/direct/run.sh acceptance` | 0 | 합성 AppKit 수락과 새 프로세스 재실행 모두 통과. pytest 1 passed. `acceptance.log`, 화면 PNG 네 장, `acceptance/frames.jsonl` 414행, `acceptance/layout.jsonl` 430행, `acceptance/requests.json`. |
| `bash .build/chat-entry/direct/run.sh app` | 1 | 서명된 제품 빌드, 앱 기능 회귀, 홈 카드 21개와 위치·추적 시험 통과. 버튼 hover 11개 중 `AT-BH-06`이 0.05초 주변 샘플 0개로 실패. 나머지 10개 통과. `app-final.log`. |
| 직전·최종 후보의 `app-tests --button-hover` 단독 비교 | 1·1 | 두 실행 모두 9개 통과, `AT-BH-06`·`AT-BH-07` 실패. `prior-build.log`, `button-hover-prior.log`, `button-hover-final.log`. |
| `python app/Tests/result_done_fixture.py app/.build/app-tests buttons` | 0 | 전체 스크립트의 마지막 버튼 전송 시험을 합성 홈에서 별도 실행. `RESULT_DONE_WIRE_PASS`. `result-buttons-final.log`. |
| `bash .build/chat-entry/direct/run.sh history` | 0 | 공개 기록 자동 로딩 72개 통과. `history.log`. |
| `bash .build/chat-entry/direct/run.sh transport-legacy`와 legacy 기록 pytest | 0·0 | 전량 수신 모드 빌드와 기록 회귀 1개 통과. `transport-legacy.log`, `legacy.log`. |
| `bash .build/chat-entry/direct/run.sh guard` | 0 | 정적 검사. `guard.log`. |
| `git diff --check 7832b16..HEAD` 및 공개 기준과 게이트·스키마·수락 시험·시험 실행 스크립트 비교 | 0·0 | 공백 오류 0건과 비교 대상 파일의 동일성. `source-parity.log`. |
| `python3 .build/chat-entry/direct/compare.py baseline candidate`의 `bash scripts/test.sh` | 1·1 | 기준과 최종 후보 각각 866개 통과, 21개 실패. 실패 ID 차집합 0개. `baseline-suite.log`, `candidate-suite.log`, `suite-failure-diff.log`. |
| Discord 추가 실패 항목을 동일한 pytest 환경에서 각각 단독 실행 | 0·0 | 기준과 최종 후보 각각 1개 통과. `baseline-discord.log`, `candidate-discord.log`. |

### 전체 회귀 실패 비교

최종 후보 첫 실행에서만 Discord 타이밍 시험 `test_at_hd_31_32_33_37_38_settling_names_titles_and_mentions`이 더 실패했다. 이 시험은 0.16초 뒤의 호출 수를 비교한다. 최초 비교 21대 22의 원본은 `baseline-suite-round1.log`, `candidate-suite-round1.log`에 있다. 같은 Python 환경, 시험 순서, 임시 합성 홈 조건에서 기준과 최종 후보의 전체 시험을 순차 재실행했을 때 Discord가 양쪽에서 통과했고 남은 21개 실패 ID가 같았다. 게이트 소스, 스키마, 이 시험과 전체 실행 스크립트도 두 커밋에서 동일하다. 이 결과에서 후보에 추가로 귀속되는 실패는 관측되지 않았다. 전체 스크립트는 양쪽 모두 게이트 pytest에서 종료 1이므로 앱 시험 결과는 별도로 기록한다.

앱 전체 시험에서 관측한 `AT-BH-06`은 직전 후보 `7832b16`으로 빌드한 실행 파일에서도 dark-circle의 동일한 측정 구간에 샘플 0개로 재현됐다. 같은 환경에서 실행한 두 단독 비교의 실패 ID는 `AT-BH-06`과 `AT-BH-07`로 일치했다. 이 턴에서 해당 시험이나 버튼 구성은 수정하지 않았다. 기록 자동 로딩과 직접 펼침은 별도로 통과했다.

공개 원격 `github/main`의 읽기 조회는 종료 0이고 공개 기준 커밋을 가리켰다. `remote-main.log`. 최종 후보는 이 기준의 자손이다. 이번 결과는 독립 검토용 로컬 커밋이다.

## 3차 검증 보완 · 연속 화면과 공개 기준 호버

대상은 공개 작업 브랜치 `hejo-chat-entry-20261129`의 `067ffa0e8c4fe824caee53d837d06d5f436e8852`다. 제품 소스와 추적 시험 코드는 해당 커밋 그대로 사용했다. 기록 기능은 빌드 폴더에 생성한 계측용 하네스 사본에만 넣었다. 앞선 전체 검사 결과는 동일 커밋 근거로 유지한다.

### 합성 AppKit 창의 연속 화면

아래 경로는 작업 worktree의 `.build/chat-entry/visual-proof/` 기준이다. 기존 하네스의 대기와 실제 AppKit 뷰의 레이아웃 직후에 창의 콘텐츠 픽셀을 저장했다. 같은 표본에서 가시 메시지 ID, 답글 문서 좌표, clip rect와 단조 증가 시각을 얻었다. 준비 전 화면도 함께 저장하고, 첫 콘텐츠 또는 직접 펼침이 확인된 표본을 `verified-index.json`에서 각 구간의 0번으로 표시했다.

| 관측 구간 | 이미지 | 확인한 위치 |
|---|---:|---|
| 새 방 첫 진입 | 33 | 최신 스레드 10개. 첫 콘텐츠 `window/00026.png`, 전체 좌표 프레임 62. |
| 읽던 방 복원과 앞쪽 글 추가 | 45 | 첫 복원 `window/00034.png`. `00070.png`에서 `00071.png`로 스레드 10개가 15개가 됐고, 원점 998→1,918pt에서 답글의 화면 상대 위치 −12pt를 유지했다. |
| 카드와 답글 묶음 직접 펼침 | 28·95 | 응답을 보류하는 동안 펼쳐진 답글이 없었다. 각 구간의 첫 펼침 `window/00087.png`와 `window/00122.png`에서 답글과 뷰포트 하단이 각 5,037pt였다. 레이아웃 로그의 위치 명령은 경로당 1건이다. |
| 별도 합성 목록의 앞쪽 글과 지연 첨부 | 18 | 첫 콘텐츠 `attachment/00001.png`부터 지연 첨부 반영 이후까지 저장했다. 기준 답글을 잡은 뒤 16개 표본에서 −12pt로 일정했다. 삽입 전후 `00002.png`→`00003.png`와 첨부 전후 `00006.png`→`00007.png`에서 뷰포트 픽셀 해시가 각각 같다. 앵커 이동은 1,200pt와 160pt로 해당 레이아웃 증가량과 같다. |

`capture/window/index.jsonl` 201행과 `capture/attachment/index.jsonl` 18행은 각각 PNG 파일명과 좌표를 연결한다. `capture/verified-index.json`에 첫 화면, 전후 좌표, `layout.jsonl` 행 번호를 모았다. 영상은 기록된 표본 간격으로 재생한다. 앱 창 표본 간격 중앙값은 구간별 17.7~21.9ms, 합성 목록은 89ms였다. 앞쪽 글과 첨부 적용을 각각 양쪽에서 감싼 목록 표본 간격은 22.5ms, 30.9ms다. AppKit 렌더링을 통한 수준 3 근거다. 앱 창 표본 간격은 최대 173.3ms, 합성 목록은 최대 152.9ms라 일부 디스플레이 갱신 사이의 픽셀은 미관측 범위다.

| 명령 | 종료 | 근거 |
|---|---:|---|
| 제품 Swift 소스와 계측용 `HistoryChatEntryHarness.swift`를 `HEJO_HISTORY_TRANSPORT_TEST`로 빌드 | 0 | `capture-build.log`. `instrument.py`로 기존 합성 하네스에 관측만 추가. |
| `python3 .build/chat-entry/visual-proof/capture.py` | 0 | `capture/pytest.log`. 원래 합성 수락의 기존 단언과 프로세스 재실행 통과. 별도 합성 홈은 실행 종료 때 정리. |
| `python3 .build/chat-entry/visual-proof/verify.py .build/chat-entry/visual-proof/capture` | 0 | `capture/verify.log`. PNG, 좌표, 두 앵커 이동과 직접 펼침 명령을 대응시킴. |
| `python3 .build/chat-entry/visual-proof/video.py .build/chat-entry/visual-proof/capture` | 0 | `capture/video.log`. 다섯 MP4를 생성하고 ffprobe로 각 원본 이미지 개수와 인코딩 프레임 개수가 일치함을 확인. |
| 두 worktree의 HEAD·상태, 공개 기준부터의 `git diff --check`와 호버 관련 파일 비교 | 0 | `source.log`. 양쪽 worktree의 추적 변경 없음. |

영상은 `capture/latest-entry.mp4`, `warm-entry-prepend.mp4`, `direct-card.mp4`, `direct-pile.mp4`, `attachment.mp4`에 있다. `capture/`는 약 26 MiB이며 독립 검토 때까지 보관한다.

### 공개 기준과 후보의 버튼 호버

`40ca6cc6c58d41de27fb24feb95af9fc9797025a`로 테스트 바이너리를 별도 빌드했다. 빌드·서명 종료 0은 `baseline-build.log`에 있다. `python3 .build/chat-entry/visual-proof/hover.py`가 같은 AppKit 환경, 작업 경로, 바이너리 빌드 플래그, 합성 홈 설정으로 공개 기준과 최종 후보의 `app-tests --button-hover`를 차례로 실행했다. 두 실행에서 같은 11개 시험을 사용했다.

| 변경본 | 시험 종료 | 결과 |
|---|---:|---|
| 공개 기준 `40ca6cc6` | 1 | 10개 통과. `AT-BH-06`에서 0.05초 주변 표본 0개. `hover-pair/baseline.log`. |
| 최종 후보 `067ffa0` | 0 | 11개 통과. `hover-pair/candidate.log`. |

공개 기준에서 이전 앱 전체 시험의 `AT-BH-06` 실패 조건을 재현했다. 이전 단독 비교의 `AT-BH-07`은 이번 짝지은 실행에서 양쪽 모두 통과했다. 후보에서 추가로 실패한 항목은 0개다. `hover-pair/comparison.log`. 이번 작업에 귀속되는 실패를 관측하지 않아 후보 커밋을 유지한다.
