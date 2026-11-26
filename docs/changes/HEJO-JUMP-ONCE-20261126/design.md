# HEJO-JUMP-ONCE 설계

- 1판 · 초안(계획 검증 대기) · 2026-11-26 · 짝: [spec.md](spec.md) 1판

## 1. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 이동 요청과 목록 위치 | 관제 화면(hejo 앱) | `app/Sources/ConversationView.swift`, `NativeThreadList.swift` | 개발 | 갱신 때 교체 |
| 미리 받기 대상 목록 | 관제 화면(hejo 앱) | `app/Sources/HistoryCoordinator.swift` | 개발 | 갱신 때 교체 |
| 갱신 표시·안내 줄 | 관제 화면(hejo 앱) | `app/Sources/TodoDrawerView.swift`, `ConversationView.swift` | 개발 | 갱신 때 교체 |
| 미리 받은 본문 | 기존 기록장 조회용 캐시 | 앱 메모리(`ConversationModel.history`) | 앱 | 지워도 다시 받음 |

새 칸·두 번째 원본·새 저장 위치·새 설정 없음. `docs/ARCHITECTURE.md` 8절의 다섯 질문은 [brainstorm.md](brainstorm.md)에 답했다.

## 2. 현황(`github/main` `2dea766` 기준)

| 사실 | 근거 |
|---|---|
| E1은 `reveal` → `historyLoading.open(key,anchor:)` → `refresh()` → `history.scrollTo(key.thread)` 순서다. 목적지는 스레드 카드 가운데 | `ConversationView.swift:18-26` |
| 본문 도착 뒤 `onAnchor`가 `history.scrollTo(key.thread,message:id,bottom:)`를 다시 부른다. 목적지는 글 가운데 | `ConversationView.swift:253`, `HistoryCoordinator.swift:288` |
| `scrollTo` 한 번은 0·0.15·0.45초에 각각 감속 이동(0.24초)을 새로 시작한다. 그동안 `positioningRevision`으로 위치 유지 보정을 막는다 | `NativeThreadList.swift:542-570`, `WorkspaceViews.swift:153-161` |
| E2·E5(전량 수신)·`openFromBubble`은 `scrollTo(thread)`를, E4·E5(기록 모드)는 `historyLoading.open`만 부르고 `onAnchor`에 기댄다 | `ConversationView.swift:313-315, 539-545, 572-602` |
| 방이 바뀌는 열기는 `openingEntry` → `history.enter(thread)`로 감속 없이 놓는 길이 따로 있다 | `ConversationView.swift:526-538, 703` |
| 선택·입력이 바뀌면 조정자가 작업을 취소하고 `demands`를 비운 뒤 전체 갱신을 시작한다 | `HistoryCoordinator.swift:324-347` |
| 갱신은 `history.refreshing`을 켠다. 새 문맥을 시작해도 받은 값은 화면에 남고 스레드 쪽 커서만 비운다 | `HistoryCoordinator.swift:490, 559`, `HistoryProjection.swift:72-76` |
| 갱신이 선택 스레드의 최신 쪽을 다시 받아 덮는다. 글 지정 열기(`.open(key, 글)`)가 대기 중일 때만 건너뛴다 | `HistoryCoordinator.swift:544-550` |
| 자동 불러오기는 보이는 방(scope)의 대상만 받고, 요약이 있어야 한다 | `HistoryCoordinator.swift:49-54, 75-93` |
| 카드창 경고는 카드 묶음 맨 앞에 줄로 들어간다. 아래쪽에는 되돌리기 줄(`footer`)이 이미 있다 | `TodoDrawerView.swift:77-79, 93-100` |
| 대화 목록 상태 줄은 카드 배열 맨 앞에 들어간다 | `ConversationView.swift:783-786, 1555-1559` |
| 왼쪽 방 목록은 이미 줄을 끼우지 않는 표시(↻)를 쓴다 | `ConversationChrome.swift:90-103` |

## 3. 목표 구조

### 3.1 이동 요청은 한 곳(REQ-JO-01, NFR-JO-01)
- `ConversationView`가 **이동 요청 하나**(대상 스레드, 글 id 선택, 강조 여부)를 가진다. 모든 이동 입구(E1~E5)는 이 요청을 세우기만 하고 `history.scrollTo`를 직접 부르지 않는다. 새 요청은 이전 요청을 지운다(AC-05).
- 요청은 대상이 **그려진 뒤**(목록 배치에 그 글의 틀이 있을 때) 한 번 실행하고 지운다. 그 판단은 `refresh()`가 목록을 그린 직후 한 곳에서 한다. `onAnchor`는 이동을 직접 부르지 않고 "받기 끝남"만 알려 같은 판단을 다시 돌린다.
- 준비 안 됨: 스레드 카드가 이미 그려져 있으면 그 카드로 한 번 이동하고 요청을 "글 대기"로 남긴다. 본문이 그려지면 같은 방향 규칙으로 마무리한다. 받기가 실패하면 요청을 지운다(AC-02, AC-06).
- 다른 방: 방을 바꾸는 열기는 기존 `openingEntry`/`history.enter` 길을 써서 첫 화면부터 대상에 놓는다(AC-07). `enter`가 글 id를 받아 글 가운데에 놓도록 넓힌다.
- `NativeThreadList.scrollTo`는 **한 번의 이동**이 된다. 0·0.15·0.45초 세 번 시작을 없애고, 감속 이동 하나가 매 프레임 대상의 지금 틀로 목적지를 다시 잡는다(이동 중 높이 변화, AC-03). 도착하면 대상을 기준점으로 하는 기존 위치 유지(`keep`)에 넘긴다. 리더 입력·새 요청이면 그 자리에서 끝난다(기존 `userScrolls`·`scrollRevision` 규칙).
- 최종 위치 규칙(`scrollOrigin`)은 그대로다. 답글 보내기의 `replyPlacement`, `chooseThread`의 `bottom:true`도 같은 한 번 이동을 쓰며 최종 위치는 같다(AC-10).

### 3.2 카드 대화 미리 받기(REQ-JO-02)
- `HistoryCoordinator`에 **카드 대상 목록**(스레드, 글 id)을 넘기는 입구를 하나 둔다. 넘기는 쪽은 카드창을 그리는 곳(`ConversationView`가 `todoDrawer.show`를 부르는 자리)이며, 카드창이 보일 때 받는 범위(카드창)의 카드만 넘긴다. 카드창이 닫히면 빈 목록을 넘긴다.
- 조정자는 이 목록을 기존 자동 불러오기 순서의 **맨 뒤**에서 처리한다(보이는 대화의 자동 불러오기와 사용자 요청이 먼저). 한 대상은 스레드 열기 쪽·원문·대상 글 본문을 받는다. 방(scope) 제한 없이 받는다.
- 부작용 금지: 선택·읽음·알림 확인·`historyOpenAnchor`·자동 붙임 표시(`automaticAppends`)를 건드리지 않는다. 보이는 방에 이미 그려진 스레드는 대상 글 본문만 채우고 그 스레드의 보이는 글 구성을 바꾸지 않는다(AC-02).
- 실패·대기 상태는 기존 `loadStates` 규칙을 쓴다(같은 연결·같은 판에서 한 번, 실패는 조용히). 조정자의 `failure`·`showProgress`에 올리지 않는다(AC-06, AC-08).
- 누른 뒤 갱신에서 지키기(AC-09): 준비된 대상으로 열었으면 갱신이 선택 스레드의 최신 쪽으로 덮어 대상 글을 빼지 않도록, 글 지정 열기 대기와 같은 건너뛰기 조건을 "이동 요청의 대상 글이 그 스레드에 그려져 있는 동안"으로 넓힌다. 선택이 바뀌어 작업을 취소해도 받은 본문은 지우지 않는다(지금도 남는다. 시험으로 고정).
- 메모리: 기존 `HistoryResidentBudget`만 따른다. 미리 받은 본문은 고정(pin)하지 않는다.
- 다른 방 첫 화면(AC-04): 방의 스레드 목록이 아직 없으면 대상 스레드만 먼저 그리고, 나머지가 오면 기존 위치 유지로 대상을 붙든다.

### 3.3 갱신 표시와 안내(REQ-JO-03)
- 카드창: `Snapshot.warning`에서 "갱신 중"을 떼어 `historyUpdating` 값만 남긴다. 표시는 카드창 제목 줄(필터 줄) 오른쪽의 작은 ↻이며 카드 묶음에 줄을 넣지 않는다. 나머지 글 안내는 기존 `footer`가 있는 아래쪽 고정 영역으로 옮긴다.
- 대화창: `history-status` 카드를 목록에 넣지 않는다. 갱신 중은 대화창 제목 줄의 ↻, 실패는 목록 위에 떠 있는 아래쪽 줄(목록의 보이는 높이를 바꾸지 않음)과 "다시 시도".
- 표시는 왼쪽 방 목록의 기존 ↻와 같은 글자·색을 쓴다.

## 4. 기존 경로 판정

| 경로 | 판정 | 내용 |
|---|---|---|
| 입구가 직접 부르는 `history.scrollTo`(E1·E2·E3·E5) | 교체 | 이동 요청으로 바꾸고 직접 호출을 같은 변경에서 지운다 |
| `onAnchor` → `scrollTo` | 교체 | 이동 요청 재판단으로 바꾼다. 답글 열기(`pending:`)의 위치 잡기는 유지 |
| `pendingRevealScroll` | 통합 | 이동 요청에 합치고 지운다 |
| `scrollTo`의 세 번 시작 | 교체 | 목적지를 따라가는 한 번 이동. `positioningRevision`은 그 이동의 수명으로 맞춘다 |
| `openingEntry`/`history.enter` | 유지(넓힘) | 글 id를 받는다 |
| 카드창 경고 줄 삽입 | 교체 | 표시와 아래쪽 줄. 줄 삽입 코드 제거 |
| `historyStatusContent`와 `history-status` 카드 | 제거 | 표시와 아래쪽 줄로 대체. 이 카드를 기대하는 시험은 새 기준으로 고친다(수락 시험 "기준본 기대" 참고) |
| 자동 불러오기(`loadingTargets`) | 유지 | 카드 대상은 별도 목록, 같은 실행 고리 |
| 선택 변경 때 전체 갱신 | 유지 | 범위 밖 |

## 5. 유지할 계약
- 문과의 통신(요청 종류·필드), 기록장 형식, 캐시 형식.
- 스크롤 최종 위치 규칙, 리더 입력 우선, 따라가기, 끝 거리 유지, 기록 기준점(HEJO-WAIT-JITTER·HEJO-AUTOLOAD의 수락 기준).
- 카드 누름의 읽음·알림 확인·강조 동작, 카드창 카드 내용·정렬.
- 자동 불러오기의 받는 범위·중복 없음·실패 표시(HEJO-AUTOLOAD).

## 6. 대안
- **A(채택)** 이동 요청 하나 + 한 번 이동 + 카드 대상 미리 받기 + 자리 없는 표시.
- **B(기각)** `scrollTo` 호출 수만 줄이고(입구 호출 제거) 세 번 시작은 유지: 목적지는 하나가 되지만 높이가 바뀌면 0.15·0.45초 보정이 다시 보인다.
- **C(기각)** 선택 변경 때 전체 갱신을 없애 원인을 제거: 기록 조정자의 문맥 규칙을 바꿔야 해 위험이 크고, 표시가 자리를 밀지 않으면 화면에 드러나지 않는다.
- **D(기각)** 미리 받기 없이 캐시 파일에서만 채우기: 처음 보는 대화는 여전히 기다린다.

## 7. 실패·경계
- 대상 글 없음: 3.1의 실패 경로. 안내는 3.3의 아래쪽 줄.
- 연결 끊김 중 누름: 준비됐으면 그대로 이동, 아니면 스레드 카드까지만. 다시 연결되면 기존 갱신이 채운다.
- 미리 받기 중 선택 변경: 작업이 취소되면 남은 대상은 다음 고리에서 다시 고른다(중복 요청 규칙 유지).

## 8. 가정과 멈춤 조건
- [가정] 방의 스레드 목록이 없어도 대상 스레드 하나를 먼저 그릴 수 있다(3.2 마지막). 모델 구조상 안 되면 TASK-03에서 멈추고 보고한다. 그 경우 REQ-JO-02.AC-04만 다시 정한다.
- [가정] 미리 받기의 스레드 열기가 보이는 스레드의 글 구성을 바꾸지 않게 가를 수 있다. 안 되면 멈추고 보고한다.
- [미확정→TASK-01에서 확인] 누름 한 번에 갱신이 몇 번 도는지, 그때 `demands`가 비워져 글 지정 열기가 사라지는 경우가 있는지. 기준본 기록으로 확인하고 design 2절에 덧붙인다.
