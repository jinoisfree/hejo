## 검증 판정: HEJO-STATE-RETRY-20261203 / 앱 시작 때 회원 상태 연결 재시도 — 1회

1. **판정: 부분 완료.** 허브가 늦게 뜨는 경우의 재시도·간격·취소·늦은 응답 버림·혼합 방 읽음은 충족했다. 다만 정상 시작에서도 잘못된 실패 표시가 뜨고(V-1), 연결 뒤 실패 표시가 최대 25초 남는다(V-2). 둘 다 차단이다.
2. **검증 조건:** 교차 모델(구현 codex/gpt-6.2-sol, 검증 Claude). 계획 담당이 자기 설계를 검증했으므로 설계 적합성을 따로 판정했다(3절). 검토한 코드: 공개 worktree `../.worktrees/hejo-state-retry-public-20261203`, 브랜치 `hejo-state-retry-public-20261203`, 커밋 `8186fa6317c250dd43f2107e9f9e2879ed8a2da3`(기준 `8d1c09e`). 검토 중 작업 트리는 깨끗했다.
3. **설계 적합성(4.2):** 설계 2판은 요구를 다 채우지 못했다. design 2절이 "출입증 없음"과 "`me` 연결 불가"를 같은 실패로 묶어 첫 시도에서 실패 표시를 하게 했다. 그런데 자동 로그인 시작은 `client.resume()`이 출입증을 비우고(`GateClient.swift:155`) 키체인에서 비동기로 다시 읽으므로(`GateClient.swift:175`), 정상 시작에서도 첫 시도 때 출입증이 거의 항상 없다. 그래서 설계대로 구현하면 정상 시작마다 실패 표시가 뜬다(V-1). AC-07(정상 시작 회귀)의 Given도 "출입증이 처음부터 준비됨"이라 이 경우를 덮지 못했다. 또 AC-04의 "연결되면 기존 규칙대로 지워진다"는 실제 연결 경로에서 지워지는 시점이 첫 긴 기다림 응답 뒤라는 사실을 보지 못했다(V-2). 설계 3판·수락 시험 3판으로 고쳤다.
4. **직접 확인한 것**
   - diff 전체(`git diff 8d1c09e 8186fa6`): `AppDelegate.swift`(+84/-8), 시험 3개 파일, `app/scripts/test.sh`. 보고에 없는 변경 없음. 옛 10초 대기·`try?` 한 번 호출은 지워졌고 호출자는 시작 한 곳이다.
   - 취소 연결: `onSignedIn`·`signOut`·`applicationWillTerminate`가 `cancelMemberSettingsSync()`를 부른다. `me` 응답 뒤 `Task.isCancelled`를 확인하고 나서야 `apply`가 실행된다. 설계와 맞다.
   - 수락 시험 직접 실행: 구현 담당의 실행 스크립트로 `focused` → 종료 0, 13개 통과(로그 `/tmp/sr-verify-focused.log`). 증거 수준 2(대역 허브·주입 시계·실제 문 `read_plan` 하네스)와 수준 1(빌드 로그)에 도달한 것을 확인했다.
   - 수락 시험 기대값 무단 변경 없음. 변이 검사 로그(간격·늦은 응답)의 존재를 확인했다.
   - 전체 회귀(`scripts/test.sh`)는 다시 돌리지 않았다. 보고된 기준판 대비 공통 실패 6건과 Discord 1건(단독·모듈 재실행에서 양쪽 통과, 문 코드 동일)은 이번 앱 변경과 무관하다고 판단한다.
5. **지적**
   - **V-1** · 위치: `app/Sources/AppDelegate.swift` `syncMemberSettings`(`if delay == 1 { onFailure() }`가 `fetch`가 nil(출입증 없음)일 때도 실행됨)와 `startMemberSettingsSync`(`client.resume()` 직후 바로 시작) · 위반: AC-07(정상 시작 회귀), AC-04 의도(허브 실패에만 표시) · 근거: `GateClient.resume`이 `token=nil` 뒤 `connectLoop`에서 비동기로 키체인을 읽는다(`GateClient.swift:155,175`). 따라서 첫 `fetch`는 nil이고, 정상 시작에서도 섬에 `화면 상태를 맞추지 못했어요`가 뜬다. 출입증 대기에 허브 간격(1·2·4…)도 적용되어, 출입증이 15.1초에 준비되면 첫 `me`가 31초에 나간다. 시험 AT-SR-07은 출입증이 0초에 준비된 상태로만 돌아 이를 놓쳤다 · 등급: 차단 · 보낼 곳: 기획설계(설계 2판 2절이 원인) → 3판으로 고침 → 구현.
   - **V-2** · 위치: `app/Sources/MemberState.swift` `connect` 수신 루프(첫 전체 조회 `accept` 뒤 `onFailure(false)` 없음, `wait`가 돌아온 뒤에만 부름 `:202`), `app/Tests/MemberSettingsRetryTests.swift` `Fixture.apply`(`state.connect`에 `wait`·`probe`를 넘기지 않음) · 위반: AC-04(연결되면 실패 표시 해제), 30-verification 4.5(시험 대역이 실제 경로를 우회) · 근거: 실제 `configure`는 `wait`·`probe`를 넘긴다(`MemberState.swift:163-167`). 그러면 `connect`가 `activate()`를 부르지 않아 실패 표시는 첫 긴 기다림 응답(허브 `state_wait_seconds = 25`, `hub/server.py:46`)이나 30초 대체 조회 뒤에야 지워진다. 시험 대역은 `wait` 없이 연결해 `activate()`→`sync()`→`onFailure(false)`로 바로 지워지는 다른 경로를 탔다. V-1과 겹치면 정상 시작마다 실패 문구가 최대 약 25초 보인다 · 등급: 차단 · 보낼 곳: 구현(수락 시험 3판 AT-SR-04·07이 기대값을 정함).
   - 비차단·기술 부채: 없음.
6. **기획설계로 넘긴 것:** V-1의 설계 원인. 처리 완료 — spec 3판 AC-02·04·07, design 3판 2·4절, 수락 시험 3판 AT-SR-02·04·07.
7. **미검증 범위와 남은 위험:** 설치 앱·운영 허브·키체인으로 재시작 뒤 확인(수준 4)은 범위 밖이다(설치 작업 때 확인). `AppDelegate` 실제 결선은 소스 검사로만 확인했다.
8. **원인 분류:** V-1 = 설계·계약 오류(요구 불변: 출입증 대기와 허브 실패를 구별하지 않음). V-2 = 구현 오류(실패 표시 해제 시점)와 시험 오류(대역이 실제 경로 우회)가 겹침. 수락 시험 3판이 기대값을 정했다. 완료까지 남은 조건: 아래 재작업과 그 시험 통과, 같은 범위의 회귀(앱 시험·빌드·scan_private).
   - 재작업(구현): (1) 출입증 없음은 실패가 아니라 대기다. 0.5초마다 다시 확인하고, 실패 표시를 하지 않으며, 허브 간격을 진행시키지 않는다. 첫 실패 표시는 출입증이 있는 상태의 `me` `unreachable`에서만 한다. `rejected` 규칙은 유지한다. (2) `MemberState.connect` 수신 루프에서 첫 전체 조회를 받아들인 직후 `onFailure(false)`를 부른다. (3) AT-SR-02·04·07을 3판대로 고친다. 특히 AT-SR-04·07은 `wait`(돌아오지 않음)·`probe`를 넘긴 `connect`로 시험한다. AT-SR-01·03·05·06은 그대로 다시 통과해야 한다.
9. **현재 명세 반영 요청:** 완료 판정 뒤에 한다(아직 아님).
