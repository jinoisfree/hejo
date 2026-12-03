# HEJO-STATE-RETRY 수락 시험

3판 · 2026-12-03(구현 검증 1회 V-1·V-2 반영: AT-SR-02·04·07) · 2판(계획 검증 1회 SR-R1-01~03 반영: AT-SR-01·03·06) · 1판 · 2026-12-03 · 명세 [spec.md](../../docs/changes/HEJO-STATE-RETRY-20261203/spec.md)

상태: 2판은 코드 작성·실행(구현 커밋 `8186fa6`). 3판 고침(AT-SR-02·04·07)은 코드 미반영 · 미실행. 계약7 계획 검증 1회 BLOCKED 뒤 2판 보완([plan-review.md](../../docs/changes/HEJO-STATE-RETRY-20261203/plan-review.md)).
모두 앱 시험(`app/Tests`, swiftc 묶음, 기존 `app/scripts/test.sh` 입구)이다. 가짜 계정(`fixture-member`), 임시 `LocalStore`, 가짜 허브 응답(`me`·회원 상태 `fetch`·`push`)만 쓴다. 실제 허브 프로세스·서버 Mac·키체인을 쓰지 않는다. 시간은 주입한 시계나 짧은 간격으로 진행하고, 시험 하나는 5초 안에 끝나야 한다.
기대값 출처: spec 4절(간격 수열 1·2·4·8·16·30·30초), `MemberState.interval`(30초), 문 `read_plan` `enter` 규칙과 현재 명세 REQ-AS-01(알림·질문 스레드 보존), 기존 실패 문구 `화면 상태를 맞추지 못했어요`(`ConversationController` `memberState.onFailure`).

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-SR-01 | SR-01.AC-01 | 출입증 준비됨, 가짜 `me`가 1~8번째 `unreachable`, 9번째 성공. 저장된 회원 계정 이름 있음(`memberState.account` 비어 있지 않음). 주입 시계로만 시간 진행 | `me` 호출 9번. 연속한 두 `me` 호출 사이 주입 시계 간격이 정확히 1, 2, 4, 8, 16, 30, 30, 30초(각 ±0.01초). 9번째 성공 뒤 `configure`(또는 같은 일을 하는 연결 시작) 1번, `memberState.hasFetched == true`. 그 뒤 주입 시계 2분 진행해도 `me` 추가 0번 |
| AT-SR-02 | SR-01.AC-02 | 출입증이 시작 뒤 15초(주입 시계)에 준비됨, `me`는 처음부터 성공 | 출입증 준비 전 `me` 호출 0번, 실패 표시(`onFailure(true)`) 0번, 출입증 확인 간격 0.5초. 첫 `me` 호출 시각이 15초 이상 15.5초 이하. `me` 1번, `configure` 1번, `hasFetched == true` |
| AT-SR-03 | SR-01.AC-03 | AT-SR-01과 같이 연결이 늦게 맺어지는 시작. 선택된 방 `alpha`(창 보임)에 스레드 셋: (N) 사장 글이 있는 일반 스레드, 안 읽은 직원 글 2개 (L) 직원만 쓴 24시간 안 스레드(알림으로 울림), 안 읽은 직원 글 1개 (Q) 답을 기다리는 질문 스레드, 안 읽은 직원 글 1개. 읽음 계획은 실제 문 `read_plan`(대역 문 하네스)으로 계산 | 연결 전: 가짜 `push` 0번(연결 전 안 읽음 숫자는 관측하지 않음). 연결 뒤: `push`에 `thread:alpha/<N>` 키가 실리고 `unread(N)=0`. `push`에 `thread:alpha/<L>`·`thread:alpha/<Q>`·`bell:alpha/<L>`·`bell:alpha/<Q>` 키 없음. 실린 `read:alpha` 값 < min(L·Q의 rootSeq). `unread(L)=1`, `unread(Q)=1`, 방 합계 `unread(employee:"alpha")=2`. 할 일 서랍 스냅숏에 L의 알림 카드와 Q의 질문 카드가 연결 전과 같이 남음 |
| AT-SR-04 | SR-01.AC-04 | 출입증 준비됨, 가짜 `me`가 첫 번째 `unreachable`, 두 번째 성공. 연결은 실제 `configure`와 같은 `connect` 호출(가짜 `fetch`·`push`와 함께 **`wait`·`probe`를 넘김**, `probe`는 지원함을 돌려주고 `wait`는 시험이 끝날 때까지 돌아오지 않음) | 첫 실패 뒤 `stateFailure`(섬 실패) 문구가 `화면 상태를 맞추지 못했어요`, 경고창(모달) 0번. 두 번째 `me` 성공 뒤 `wait`가 아직 돌아오지 않은 상태에서 첫 전체 조회가 받아들여지고(`hasFetched == true`) 실제 시간 1초 안에 `stateFailure == nil` |
| AT-SR-05 | SR-01.AC-05 | 가짜 `me`가 `rejected("unauthorized")` | `me` 호출 1번 뒤 더 부르지 않음(주입 시계로 2분 진행해도 1번). 실패 표시 있음. `configure` 0번 |
| AT-SR-06 | SR-01.AC-06 | 각각 새 시작에서, 사건 (가) 로그아웃 (나) 수동 로그인 완료(가짜 `onSignedIn`이 계정 `fixture-other`, 설정 `petName=새이름`으로 `applyMemberSettings` 호출) (다) 앱 종료 처리를 두 시점에 일으킨다: (A) `me`가 `unreachable`로 실패해 다음 시도를 기다리는 중 (B) `me` 요청을 보낸 뒤 가짜 허브가 응답을 붙잡고 있는 중. (B)에서는 사건 뒤 붙잡은 `me`를 계정 `fixture-member`·설정 `petName=옛이름` 성공 응답으로 돌려준다 | 6가지 경우 모두: 사건 뒤 주입 시계를 2분 진행해도 시작 재시도의 `me` 추가 호출 0번. (B) 늦은 성공 응답 뒤에도 `currentAccount`·설정 창 계정 표시가 사건 직후 값(가: 빈 값, 나: `fixture-other`)과 같고, 저장된 펫 이름이 `옛이름`으로 바뀌지 않으며((나)는 `새이름` 유지), `memberState.join` 0번 추가, `configure` 총 횟수 = (가)(다) 0번, (나) 1번(수동 로그인 쪽) |
| AT-SR-07 | SR-01.AC-07 | 허브 처음부터 준비, 출입증은 시작 뒤 0.3초(주입 시계)에 준비, `me` 성공. 연결은 AT-SR-04와 같이 `wait`·`probe`가 있는 `connect` | `onFailure(true)` 0번, 시작부터 연결 뒤까지 표본한 모든 시점에서 `stateFailure == nil`. `me` 1번(시각 0.3~0.5초), `configure` 1번, 추가 요청 없음(주입 시계 2분 진행 후에도) |
| AT-SR-08 | NFR-SR-01 | 변경 전후 `git diff` | `gate/`·`hub/`·`schemas/` 변경 0줄. `LocalStore` 설정 형식(`Settings` 필드) 추가 없음 |

시험 대상이 `AppDelegate` 안에 묶여 직접 부르기 어려우면, 구현 담당이 재시도 판단·실행을 관제 화면 칸 안의 작은 형식으로 빼서 그것을 시험한다(design 2절). AT-SR-04·07의 연결은 시험 대역이 `wait` 없는 `connect`로 실제 긴 기다림 경로를 우회하면 안 된다(구현 검증 V-2). 이 경우에도 `AppDelegate`의 실제 시작·로그아웃·수동 로그인·종료 경로가 그 형식을 쓰는지 소스 검사 한 줄 이상으로 확인한다(예: 옛 `for _ in 0..<20 where client.bearer == nil` 대기와 `try?` 한 번 호출이 남아 있지 않음).
