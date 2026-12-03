# HEJO-STATE-RETRY 설계

3판 · 2026-12-03(구현 검증 V-1·V-2 반영) · 2판(SR-R1-01~03 반영) · 근거 커밋: 공개 `github/main` `8d1c09e734568d3592b8bece3dd8135cbd5e55d7` · 칸 표: [spec.md](spec.md) 첫 절

## 1. 현재 흐름 [확인]

```text
applicationDidFinishLaunching
  └ 자동 로그인: client.resume(); Task { await syncMemberSettings() }       (AppDelegate.swift:146)
syncMemberSettings
  ├ bearer를 0.5초 × 20번 기다림
  ├ guard hubAddress, bearer, try? HubClient.me  → 실패면 return (재시도·실패 표시 없음)   (:217-221)
  └ currentAccount = me.account; applyMemberSettings(me.settings)
applyMemberSettings
  └ memberState.join(...); memberState.configure(hub:token:)               (:209-212)
수동 로그인: connection.onSignedIn → applyMemberSettings                      (:106)
로그아웃: memberState.disconnect(); currentAccount = ""                        (:375)
```

`configure` 뒤에는 `MemberState.connect`의 수신 루프가 허브 재시작을 1.5초마다 다시 시도하므로, 끊긴 자리는 "첫 연결 전" 하나뿐이다.

## 2. 변경 후 책임과 흐름

- 시작 때 회원 연결의 책임자는 지금처럼 `AppDelegate.syncMemberSettings` 하나다. 이 함수가 "출입증 준비 → `me` 성공"까지 다시 시도하고, 성공하면 지금과 같이 `applyMemberSettings`를 부른다.
- 시도 규칙: 출입증이 없으면 실패가 아니라 준비 대기다. 0.5초마다 다시 확인하고 실패 표시를 하지 않으며 허브 간격을 늘리지 않는다(시작 때 `client.resume()`이 출입증을 비우고 키체인에서 비동기로 읽기 때문). 출입증이 있고 `me`가 `unreachable`이면 기다린 뒤 다시 시도한다. 간격은 1초에서 시작해 실패마다 두 배, 상한 `MemberState.interval`(30초)이다(1, 2, 4, 8, 16, 30, 30 …, 흔들기 없음). 첫 `unreachable`에서 `memberState.onFailure?(true)`를 불러 섬에 기존 실패 문구를 띄운다. `rejected`이면 다시 시도하지 않고 실패 표시만 한다.
- 실패 표시 지우기: `MemberState.connect`의 긴 기다림 수신 루프는 지금 첫 전체 조회(`probe` 뒤 `fetch(nil)`·`accept`)를 받아들여도 `onFailure(false)`를 부르지 않고, 첫 긴 기다림이 돌아온 뒤에야 부른다(허브 최대 25초). 그 첫 전체 조회를 받아들인 직후 `onFailure(false)`를 부르도록 `MemberState.swift` 수신 루프를 고친다. 다른 실패·복구 표시 규칙은 그대로 둔다.
- 재시도 작업은 하나만 존재한다. 로그아웃·수동 로그인(`onSignedIn`)·앱 종료 때 취소하고, 성공 뒤에는 끝난다. 취소는 기다리는 중뿐 아니라 `me` 요청이 나가 있는 중에도 효력이 있어야 한다. `URLSession` 요청이 취소 뒤에도 성공으로 돌아올 수 있으므로, 응답을 받은 뒤 계정·설정·`join`·`configure`를 쓰기 전에 그 시도가 아직 현재 것인지(세대 번호 등) 다시 확인하고 아니면 응답을 버린다. 방식은 구현 담당이 고른다.
- 시험할 수 있도록 재시도 판단(다음 간격, 계속/중단)을 `AppDelegate` 밖의 작은 값 형식이나 함수로 뺄 수 있다. 위치는 관제 화면 칸 안(`app/Sources/`)이며 새 저장값은 없다. 이름과 모양은 구현 담당이 정한다.

## 3. 대안

| 안 | 내용 | 판정 |
|---|---|---|
| A. 시작 연결 재시도(채택) | `syncMemberSettings`가 성공까지 다시 시도 | 원인 자리에서 고친다. 바뀌는 곳이 한 함수 |
| B. `read()`가 회원 상태 미연결이면 요청을 쌓아 두기 | 읽음 요청을 대기열에 남겨 연결 뒤 보냄 | 기각. 연결이 영원히 안 되는 원인을 덮는 덧대기이고, 배치·종·보류 등 다른 회원 상태도 같이 멈춰 있다 |
| C. 앱이 허브 프로세스가 뜰 때까지 시작을 늦춤 | 로그인 항목 순서 조정 | 기각. 허브가 다른 Mac에 있거나 재시작될 때는 효과 없고, 앱 시작 경로 전체를 늦춘다 |

## 4. 기존 경로 판정

| 경로 | 판정 | 이유 |
|---|---|---|
| `syncMemberSettings`의 10초 대기 후 한 번 시도 | 교체 | 같은 함수 안에서 재시도 규칙으로 바꾼다. 옛 한 번 시도 경로는 남기지 않는다 |
| `applyMemberSettings`·`memberState.join`·`configure` | 유지 | 연결 성공 뒤 하는 일은 같다 |
| `connection.onSignedIn` | 유지 + 재시도 취소 호출 추가 | 수동 로그인이 연결을 맡으면 시작 재시도가 겹치지 않게 |
| `signOut`·`applicationWillTerminate` | 유지 + 재시도 취소 | AC-06 |
| 문 `read_plan` `enter` 규칙(울리는 알림·질문 스레드는 읽지 않음) | 유지(D-01) | 연결 뒤에도 같은 규칙으로 읽는다. AT-SR-03이 혼합 방으로 확인 |
| `HistoryCoordinator.read`의 `hasFetched` 검사 | 유지 | 회원 상태를 모르는 채 읽음 계획을 만들면 문 `state_not_ready`가 되거나 틀린 값을 쓴다. 검사는 맞고, 연결이 안 되는 것이 원인이다 |
| `MemberState` 수신 루프의 1.5초 재시도 | 유지 | 첫 연결 뒤 허브 재시작은 이미 다시 붙는다 |
| `MemberState` 수신 루프의 첫 전체 조회 뒤 실패 표시 | 교체(작음) | 첫 전체 조회 수락 직후 `onFailure(false)`. AC-04 |

## 5. 위험과 롤백

- 위험도 일반(앱 연결 흐름 변경, 되돌릴 수 있음, 저장 형식 변경 없음).
- 실패 영향: 재시도가 취소되지 않으면 로그아웃 뒤 다시 연결되거나 `configure`가 두 번 불릴 수 있다 → AC-06으로 막는다. 간격이 짧으면 허브 로그가 많아진다 → 상한 30초와 증가 간격.
- 롤백: 커밋 되돌림. 허브 회원 상태는 사장 행동으로만 쓰였으므로 되돌릴 자료가 없다. 허브 상태 파일을 손으로 고치지 않는다.

## 6. 검증 설계

- 앱 시험(swiftc 묶음, `app/scripts/test.sh`)에 [수락 시험](../../../tests/acceptance/HEJO-STATE-RETRY.md) AT-SR-01~07을 넣는다. 가짜 `me`(실패 횟수 조절, 응답 보류 후 나중에 돌려주기), 가짜 출입증 준비 시각, 가짜 시계 주입으로 실제 30초를 기다리지 않는다. AT-SR-03은 실제 문 `gate/history_queries.py`의 `read_plan`을 쓰는 기존 기록 하네스 방식(예: `app/Tests/HistoryAlertSeenHarness.swift`의 대역 문)으로 알림·질문이 섞인 방을 만든다.
- 필요한 증거 수준: 2(대역 허브·가짜 시계로 실제 앱 코드 경로 실행) + 1(빌드). 실물 확인(수준 4: 서버 Mac 재시작 뒤 허브 로그에 `GET /v1/me`가 나타남)은 설치가 범위 밖이라 이번 완료 조건이 아니며, 설치 작업 때 확인 항목으로 남긴다.
