# HEJO-STATE-RETRY 수락 시험

1판 · 2026-12-03 · 명세 [spec.md](../../docs/changes/HEJO-STATE-RETRY-20261203/spec.md)

상태: 명세 완료 · 코드 미작성 · 미실행 · 사전 검토 없음(일반 위험, 바뀌는 곳 한 함수, 사장 결정으로 범위 고정).
모두 앱 시험(`app/Tests`, swiftc 묶음, 기존 `app/scripts/test.sh` 입구)이다. 가짜 계정(`fixture-member`), 임시 `LocalStore`, 가짜 허브 응답(`me`·회원 상태 `fetch`·`push`)만 쓴다. 실제 허브 프로세스·서버 Mac·키체인을 쓰지 않는다. 시간은 주입한 시계나 짧은 간격으로 진행하고, 시험 하나는 5초 안에 끝나야 한다.
기대값 출처: spec 4절, `MemberState.interval`(30초), 기존 실패 문구 `화면 상태를 맞추지 못했어요`(`ConversationController` `memberState.onFailure`).

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-SR-01 | SR-01.AC-01 | 출입증 준비됨, 가짜 `me`가 1~3번째 `unreachable`, 4번째 성공. 저장된 회원 계정 이름 있음(`memberState.account` 비어 있지 않음) | `me` 호출 4번. `configure`(또는 같은 일을 하는 연결 시작) 1번. 연결 뒤 `memberState.hasFetched == true`. 시도 사이 간격이 줄지 않고 모두 ≤ 30초(주입 시계 기준) |
| AT-SR-02 | SR-01.AC-02 | 출입증이 시작 뒤 15초(주입 시계)에 준비됨, `me`는 처음부터 성공 | 출입증 준비 전 `me` 호출 0번, 준비 뒤 `me` 1번, `configure` 1번, `hasFetched == true` |
| AT-SR-03 | SR-01.AC-03 | AT-SR-01 상태. 선택된 방 `alpha`에 알림·질문 없는 안 읽은 직원 글 2개, 창 보임 | 연결 뒤 읽음 계획(`enter`)이 적용되어 가짜 `push`에 `read:alpha` 또는 그 스레드 `thread:` 키가 실리고 `model.unread(employee:"alpha") == 0`. 연결 전에는 `push` 0번 |
| AT-SR-04 | SR-01.AC-04 | 가짜 `me`가 계속 `unreachable` | 첫 실패 뒤 `stateFailure`(섬 실패)의 문구가 `화면 상태를 맞추지 못했어요`. 이어서 `me`를 성공으로 바꾸면 연결되고, 첫 회원 상태 조회 성공 뒤 그 실패가 지워진다(`nil`). 경고창(모달) 0번 |
| AT-SR-05 | SR-01.AC-05 | 가짜 `me`가 `rejected("unauthorized")` | `me` 호출 1번 뒤 더 부르지 않음(주입 시계로 2분 진행해도 1번). 실패 표시 있음. `configure` 0번 |
| AT-SR-06 | SR-01.AC-06 | `me`가 계속 `unreachable`인 재시도 대기 중에 (가) 로그아웃 (나) 수동 로그인 완료(가짜 `onSignedIn`으로 `applyMemberSettings` 호출) (다) 앱 종료 처리 — 각각 새 시작에서 | 그 뒤 `me`를 성공으로 바꾸고 주입 시계를 2분 진행해도 시작 재시도 쪽의 `me`·`configure` 추가 호출 0번. (나)에서 `configure` 총 1번(수동 로그인 쪽) |
| AT-SR-07 | SR-01.AC-07 | 출입증·허브 처음부터 준비, `me` 성공 | `me` 1번, `configure` 1번, 추가 요청 없음(주입 시계 2분 진행 후에도) |
| AT-SR-08 | NFR-SR-01 | 변경 전후 `git diff` | `gate/`·`hub/`·`schemas/` 변경 0줄. `LocalStore` 설정 형식(`Settings` 필드) 추가 없음 |

시험 대상이 `AppDelegate` 안에 묶여 직접 부르기 어려우면, 구현 담당이 재시도 판단·실행을 관제 화면 칸 안의 작은 형식으로 빼서 그것을 시험한다(design 2절). 이 경우에도 `AppDelegate`의 실제 시작·로그아웃·수동 로그인·종료 경로가 그 형식을 쓰는지 소스 검사 한 줄 이상으로 확인한다(예: 옛 `for _ in 0..<20 where client.bearer == nil` 대기와 `try?` 한 번 호출이 남아 있지 않음).
