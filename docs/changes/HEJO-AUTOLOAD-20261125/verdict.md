## 검증 판정: HEJO-AUTOLOAD TASK-01 (작업 ID b46a3333-4007-4dbc-bc17-f25a5a510b52)

### 1차 (2026-11-25) — 구현 담당의 보류 보고 검토

1. **판정: 미완료.** 제품 구현이 시작되지 않았다. 구현 담당은 인계서 10절의 착수 중단 조건에 따라 멈췄고, 멈춘 판단은 옳다.
2. **검증 조건**: 교차 모델(구현 Codex, 검증은 계획 담당 대화). 검토한 코드 상태: 구현 worktree(브랜치 `hejo-autoload-public-20261125`) HEAD `570c611f11fb531a8a98eff9823348ea5c0d9f37`, 추적 변경 0, 새 커밋 0.
3. **설계 적합성(4.2)**: 4판 설계에 결함 1건. 인계서 10절의 "목록이 카드 높이 변화 때 보이는 글 위치를 유지한다"는 가정이 한 경우에 틀렸다. 설계는 REQ-ALD-04.AC-01(다음 답글이 붙어도 튀지 않음)을 이 가정에 기대고 있었다. 나머지 설계는 이번 검토로 바뀌지 않는다.
4. **직접 확인한 것**
   - `.build/autoload/anchor-probe` 재실행: 종료 1. 위쪽 카드 5개가 커질 때 이동 0pt(통과), 목록 맨 끝에서 다음 쪽이 붙을 때 3,283pt(실패). 구현 담당 로그 2회와 같은 값.
   - 원인 코드: `app/Sources/NativeThreadList.swift` `readerAnchor`(135-148행)는 화면이 목록 끝에서 2pt 안이면 글 기준점을 내지 않고, `apply`(189-204행)는 그때 "끝에서의 거리"를 유지한다. 새 글을 따라가기 위한 기존 동작이다.
   - 측정 소스 `AnchorProbe.swift`: 실제 `NativeThreadList`에 기록 모드로 카드를 넣고 화면 y를 잰다. 대역 없이 실제 목록 코드를 쓴다(증거 수준 3, 기준판 한정).
   - `git status`·`git rev-parse HEAD`: 추적 변경 없음, 기준 커밋 그대로. 보고와 일치.
   - 기준판 로그: 기록 하네스 32개 통과(`baseline-history.log`), `scripts/test.sh` 506 통과·5 실패(`baseline-suite.log`), `app/scripts/test.sh` 단독은 설정 메타데이터 보호 검사에서 종료 1(`baseline-app.log`). 로그 내용을 읽어 확인했고 다시 실행하지는 않았다.
5. **지적**
   - 번호: V-1 · 위치: `design.md` 3절, `handoff.md` 10절 · 위반 기준: REQ-ALD-04.AC-01 · 근거: 위 측정 3,283pt · 등급: 차단 · 보낼 곳: 기획설계 · 처분: 수정(5판, design 조건 12와 4절 판정 행, spec REQ-ALD-04.AC-01 문구·REQ-ALD-06.AC-08, AT-ALD-14 입력 (가)(나)·AT-ALD-35 추가).
   - 번호: V-2 · 위치: 기준판 `scripts/test.sh`, `app/scripts/test.sh` · 근거: 구현 전 기준 커밋에서 5개 실패와 설정 메타데이터 검사 실패 · 등급: 기술 부채(이번 변경과 무관) · 처분: 기록. 구현 뒤 같은 실패 목록인지 비교하도록 인계서 9절에 적었다. 설정 메타데이터 검사의 원인은 미확인이다.
6. **기획설계로 넘긴 것**: V-1(처리함).
7. **미검증 범위**: AT-ALD-01~35 전부(코드 미작성). 이전 답글이 앞에 붙을 때의 위치 유지(AT-ALD-12)는 기준판에서도 아직 재지 않았다.
8. **미완료 원인 분류**: 설계·계약 오류(요구 불변). 사용자가 정한 요구("화면이 튀지 않고 자동으로 채워진다")는 그대로이고, 목록의 기존 동작에 대한 설계 가정이 틀렸다. 완료까지 남은 조건: 5판 인계대로 TASK-01 구현과 AT-ALD-01~35 실행, 검증, 현재 명세 반영(TASK-02).

### 2차 (2026-11-25) — 5판 부분 구현 보고 검토

1. **판정: 부분 완료.** 위치 유지(V-1)는 구현 초안에서 해결됐다. 수락 흐름은 19시나리오 중 9개만 통과했고 커밋이 없다.
2. **검증 조건**: 교차 모델. 검토한 코드 상태: 구현 worktree(브랜치 `hejo-autoload-public-20261125`) HEAD `570c611f11fb531a8a98eff9823348ea5c0d9f37` 위의 미커밋 작업본(추적 수정 8개, 새 시험 파일 2개). 커밋된 변경본이 아니므로 이 검토는 중간 점검이다.
3. **설계 적합성(4.2)**: 5판 설계에 빈 곳 2건(V-3, V-4). 구현 방향은 설계와 맞는다: 범위 알림과 스크롤 판단은 `NativeThreadList`(`onLoadViewport`, `readerAnchor(allowAtEnd:)`), 대화 화면은 `autoloadAppended` 표시만 넘기고 스크롤을 직접 옮기지 않으며, `restoreNewer`·`onNewer`와 버튼 다섯 종류의 문구는 소스에서 사라졌다(검색 0건).
4. **직접 확인한 것**
   - `.build/autoload/candidate-anchor-probe` 재실행: 종료 0. 위쪽 카드 성장 0pt, 목록 끝 자동 추가 0pt(기준판 3,283pt), 새 글 따라가기 끝 여백 0pt. 실제 목록 코드 사용(증거 수준 3, 목록 단위).
   - `git status`·`git diff --stat`: 보고한 8개 파일과 새 파일 2개뿐. `gate`·`schemas`·`install` 변경 없음.
   - 로그 읽음: `candidate-autoload.log` 9 통과·10 실패, `bounded-history.log` 27 통과·5 실패(실패는 기존 복원 fixture 5종), `candidate-suite.log`의 실패 5개가 기준과 같음(`suite-failures.diff`). 다시 실행하지는 않았다.
   - 기존 복원 시험의 단언을 기준 커밋에서 읽었다(`gate/tests/history_transport_app.py` 532-617행, `HistoryTransportHarness.swift` 342-400행). 구현 담당의 설명과 일치한다.
5. **지적**
   - V-1(1차): 처분 수락. 구현 초안에서 0pt 확인. 최종 판정은 커밋된 변경본의 AT-ALD-14·35로 한다.
   - 번호: V-3 · 위치: `spec.md` REQ-ALD-05, `design.md` 3절 · 위반 기준: REQ-ALD-01.AC-07, NFR(요청 반복) · 근거: 한도 2개 fixture에서 정지 상태 복원 요청 2,297건·2,162건 관측(구현 초안, `restore-contract-after-markers.log`). 5판은 받는 범위 전체를 복원 대상으로 했고 한도가 범위보다 작을 때의 규칙이 없었다 · 등급: 차단 · 보낼 곳: 기획설계 · 처분: 수정(6판, design 조건 13, spec REQ-ALD-05 재작성·AC-02, AT-ALD-16 수정·AT-ALD-36 추가).
   - 번호: V-4 · 위치: 기존 복원 시험 5종과 `handoff.md` 9절의 금지 범위 · 위반 기준: 10-planning STEP 4(기존 경로 판정 누락) · 근거: REQ-ALD-05가 "휠 입력 뒤 복원" 계약을 바꾸는데 그 계약을 단언하는 기존 시험의 처리를 정하지 않았고, 그 시험 파일이 금지 범위(`gate/`) 안에 있었다 · 등급: 차단 · 보낼 곳: 기획설계 · 처분: 수정(6판, design 4절 판정 행, 수락 시험 명세 "기존 회귀 시험의 기대값 변경" 절, spec REQ-ALD-06.AC-05 예외, handoff 9절 허용 예외).
   - 번호: V-5 · 위치: 구현 작업본 · 위반 기준: AT-ALD-01~35 · 근거: 새 하네스 10시나리오 실패(basic, older, anchored 3종, cursor 4종, live), 아직 코드로 옮기지 않은 시험 다수, 커밋 없음, 시나리오와 AT 번호의 대응표 없음 · 등급: 차단 · 보낼 곳: 구현 · 처분: 대기.
   - V-2(기술 부채) 보강: 앱 단독 시험 중 실제 hejo 설정 폴더와 `hejo-local.json`의 수정 시각이 바뀌는 것이 기준판과 후보 양쪽에서 관측됐다(`final-settings-diff.log`). 내용과 변경 주체는 미확인이다. 이번 변경이 만든 문제가 아니라는 근거는 기준판에서도 같다는 점뿐이다. 별도 조사 대상으로 남긴다.
6. **기획설계로 넘긴 것**: V-3, V-4(처리함).
7. **미검증 범위**: 구현 diff의 줄 단위 검토, AT-ALD-01~36 전부의 직접 실행, 조정자의 실패 분류·커서 재구성 코드. 커밋된 변경본이 나오면 한다.
8. **미완료 원인 분류**: 설계·계약 오류(요구 불변) 2건(V-3, V-4)과 구현 미완(V-5). 완료까지 남은 조건: 6판 인계대로 구현 마무리와 커밋, AT-ALD-01~36과 기존 회귀 시험 통과, 검증, 현재 명세 반영.

### 3차 (2026-11-25) — 6판 부분 구현·중단 보고 검토

1. **판정: 부분 완료.** 구현 담당이 수락 시험과 요구의 충돌을 발견해 멈췄다. 멈춘 판단은 옳다. 커밋은 아직 없다.
2. **검증 조건**: 교차 모델. 검토한 코드 상태: 구현 worktree HEAD `570c611f11fb531a8a98eff9823348ea5c0d9f37` 위 미커밋 작업본(추적 수정 9개, 새 시험 파일 2개). 중간 점검이다.
3. **설계 적합성(4.2)**: 요구와 설계는 서로 맞는다. 틀린 것은 수락 시험이다(V-6). 추가로 설계가 말하지 않던 경우 하나(원문 아래 빈 곳에서의 이어 받기)를 조건 14로 명시했다.
4. **직접 확인한 것**
   - 기준 커밋 코드: 눌러서 펼치면 화면이 카드 맨 아래로(`ConversationView.swift` 456행 `scrollTo(bottom:true)`), 검색·알림으로 열면 가리킨 글이 화면 가운데로 간다(`NativeThreadList.swift` 230-245행). 서버의 앵커 쪽은 가리킨 글이 첫 글이다. 따라서 중간에서 연 직후 "받은 답글의 맨 위"는 화면에 있고, REQ-ALD-03에 따라 이전 쪽을 받는 것이 맞다.
   - `v6-anchored-responses.json`과 impl-report의 대응표를 읽었다. 구현 담당의 관측(연 직후 이전 쪽 3건)과 설명이 일치한다. 3건까지 이어진 것은 fixture 답글이 짧아 한 쪽이 받는 범위보다 낮기 때문일 수 있고 구현 결함일 수도 있다. 6판 시험은 fixture 크기를 정하지 않아 둘을 가를 수 없었다.
   - `git status`: 추적 수정 9개(6판에서 허용한 `gate/tests/history_transport_app.py` 포함)와 새 파일 2개. 그 밖의 `gate`·`schemas`·`install` 변경 없음.
   - 이번 차에는 시험을 다시 실행하지 않았다(작업본이 중단 상태).
5. **지적**
   - 번호: V-6 · 위치: `tests/acceptance/HEJO-AUTOLOAD.md` AT-ALD-11·14·15·28·31 · 위반 기준: 30-verification 3.1(거짓 실패), REQ-ALD-03 · 근거: AT-ALD-15의 "1~119번째는 앱에 없다"와 AT-ALD-28의 "이전 쪽 3건이 내려간 뒤에야"는 중간에서 연 직후 맨 위가 화면에 있다는 사실과 맞지 않는다. 맞게 구현해도 실패한다. 또 fixture의 답글 높이를 정하지 않아 요청이 이어지는 것이 정상인지 결함인지 가를 수 없다 · 등급: 차단 · 보낼 곳: 기획설계 · 처분: 수정(7판. fixture 크기 조건 추가, 해당 시험의 시점·건수 수정, spec REQ-ALD-03.AC-01 문구·AC-06·AC-07 추가, design 조건 14, AT-ALD-37 추가). 요구는 바꾸지 않았다.
   - V-5(구현 미완): 계속 대기. 이번 보고 기준으로 새 하네스의 통과 9시나리오는 재실행되지 않았고, 기존 복원 fixture `view-root`·`view-root-owner`는 새 기대값에서 시간 초과, 나머지 세 fixture는 미이관이다.
   - V-4 보강: 기존 회귀 표의 `view-root`류 기대값을 "보이는 글 기록 기준"으로 바꿨다. 420pt 창에서 넷이 모두 보인다는 것은 내가 확인하지 않은 전제였다.
6. **기획설계로 넘긴 것**: V-6(처리함).
7. **미검증 범위**: 구현 diff의 줄 단위 검토, AT-ALD-01~37의 직접 실행. 커밋된 변경본이 나오면 한다.
8. **미완료 원인 분류**: 수락 시험 오류(V-6)와 구현 미완(V-5). 완료까지 남은 조건: 7판 인계대로 구현 마무리와 커밋, AT-ALD-01~37과 기존 회귀 시험 통과, 검증, 현재 명세 반영.

### 4차 (2026-11-25) — 구현 커밋 검토

1. **판정: 부분 완료.** 수락 시험 37개에 대응하는 시나리오와 기존 회귀가 모두 통과한다. 다만 코드 검토에서 답글이 순서가 뒤바뀌거나 빈틈을 둔 채 보이는 경우 두 가지를 찾았다(V-7). 시험에 없던 경우다.
2. **검증 조건**: 교차 모델(구현 Codex, 검증은 계획 담당 대화). 검토한 코드 상태: 구현 worktree 브랜치 `hejo-autoload-public-20261125`의 커밋 `db8a2240cefacd74b0bb466372b580490a0ed030`(기준 `570c611f11fb531a8a98eff9823348ea5c0d9f37`), 작업본 깨끗함.
3. **설계 적합성(4.2)**: 구현은 설계 조건 1~14를 따른다. 요청 주체는 조정자 하나(`updateLoadingTargets`→`nextLoad`), 스크롤 판단은 `NativeThreadList` 하나, 대상별 실패와 60초 뒤 1회 재시도, 갱신 실패 중 자동 요청 중지(`nextLoad`의 `failure == nil`), 커서 재구성 최대 2회, 보이는 글만 복원이 코드에 있다. 설계 쪽 빈 곳: "답글은 항상 한 덩어리"(REQ-ALD-04.AC-02)를 다음 쪽 받기에만 적용해 썼고, 다시 열기와 중간 상태의 새 글 도착을 다루지 않았다(8판 조건 15로 보완).
4. **직접 확인한 것**
   - 커밋 diff 전체를 읽었다(앱 소스 6개, 하네스·시험 5개, 1,483줄 추가·207줄 삭제).
   - 검증 담당 재빌드·재실행: `bash app/Tests/HistoryTransport.sh`와 `--legacy` 종료 0, `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py` 종료 0, 64개 통과(새 시나리오 32개, 기존 32개). 실제 loopback HTTP/WS와 AppKit 사용(증거 수준 3). 로그: 계획 폴더 `.build/autoload-verify/build.log`, `acceptance3.log`. 처음 두 번의 실행은 임시 폴더 경로 문제로 시험 문이 뜨지 않아 무효였다(`acceptance.log`, `acceptance2.log`).
   - 시험 코드 대조: `anchored`·`cursor-*`·`root-edge`·`missing`·`retry*` 시나리오의 단언을 명세의 기대값과 줄 단위로 맞춰 봤다. 요청 건수·응답 범위·위치 1pt·버튼 수가 명세대로다. 나머지 시나리오는 이름과 대응표만 확인했다.
   - 변경 범위: 11개 파일. `gate`·`schemas`·`install`에서는 허용한 `gate/tests/history_transport_app.py`만 바뀌었고, 그 diff는 복원 fixture 5종의 요청 수·단계 순서 기대값에만 닿는다.
   - 불러오기 버튼 문구 검색: 앱 소스에 0건.
   - 로그로만 확인(재실행 안 함): `scripts/test.sh` 실패 5개가 기준과 같음, `app/scripts/test.sh`는 기준과 같은 지점(설정 메타데이터 검사)에서 종료 1.
5. **지적**
   - 번호: V-7 · 위치: `app/Sources/ConversationModel.swift` `applyHistoryMessages`(합치기), `app/Sources/ConversationView.swift` `historyReplies`의 `order = ids + 그 밖의 상주 글` · 위반 기준: REQ-ALD-04.AC-02(한 덩어리, 순서) · 근거(코드로 확인, 실행 재현은 하지 않음): (가) 중간 글에서 연 뒤 접고 눌러서 다시 펼치면 앵커 없는 열기라 쪽 id 목록은 최신 50개로 바뀌는데 앞서 받은 중간 묶음 본문은 남는다. 화면은 쪽 id 목록 뒤에 "그 밖의 상주 글"을 붙이므로 251~300번째 뒤에 70~219번째가 보인다. (나) 더 최근 답글이 남은 중간 상태에서 그 스레드에 새 글이 오면 새 글은 쪽 id 목록에 없어 받은 묶음의 끝에 바로 붙어 보인다(사이 답글이 빈 채) · 등급: 차단 · 보낼 곳: 구현(시험 누락은 기획설계가 AT-ALD-38·39로 보완) · 처분: 대기.
   - 번호: V-8 · 위치: `HistoryCoordinator.swift` 자동 요청 반복 · 위반 기준: 30-verification 4.4(재시도 한계) · 근거: 자동 요청이 예외 없이 끝났는데 "필요함" 판정이 그대로면 같은 대상을 곧바로 다시 고른다. 예: `content()`는 `contentKeys[id]`가 다르면 아무것도 하지 않고 돌아오는데 `needsLoad(.content)`는 참조만 본다. 지금 경로에서는 키가 항상 채워져 일어나지 않을 것으로 보이지만 막는 장치가 없다 · 등급: 비차단 · 보낼 곳: 구현 · 처분: 대기(성공 뒤에도 필요 상태가 그대로면 그 대상을 실패로 표시).
   - 번호: V-9 · 위치: `app/Tests/HistoryAutoloadHarness.swift` · 근거: 답글 순서를 모델의 id 열로만 확인하고 화면 조각의 순서는 보지 않는다(AT-ALD-28의 "화면 답글 조각의 id도 같은 순서"). V-7이 시험에 걸리지 않은 이유다. AT-ALD-32의 "10초 뒤 증가 0"도 단언이 없다. 구현 담당의 mutation check 기록이 없다 · 등급: 비차단 · 보낼 곳: 구현 · 처분: 대기.
   - V-1·V-3·V-4·V-6: 처분 수락(해당 시험 통과 확인). V-5: 해소. V-2(기술 부채): 그대로.
6. **기획설계로 넘긴 것**: 한 덩어리 규칙의 빠진 경우(8판: spec REQ-ALD-04.AC-05·06, design 조건 15, AT-ALD-38·39). 처리함.
7. **미검증 범위**: mutation check, 설치된 앱에서의 수동 확인(M-ALD-01·02), `scripts/test.sh`·`app/scripts/test.sh`의 직접 재실행, 대응표로만 확인한 시나리오의 단언 내용.
8. **미완료 원인 분류**: 구현 오류(V-7. 승인된 REQ-ALD-04.AC-02에 어긋남)와 수락 시험 누락(같은 경우를 시험이 다루지 않음, 기획설계 보완 완료). 완료까지 남은 조건: V-7 수정과 AT-ALD-38·39 통과, V-8·V-9 처분, 기존 64개 재통과, 검증, 현재 명세 반영.

### 5차 (2026-11-25) — 보완 커밋 `2ffd3df` 검토

1. **판정: 부분 완료.** V-7·V-8·V-9는 코드와 시험에서 처리됐다. 그 수정이 새 문제 하나를 만들었다(V-10). 또 원격 공개판이 앞서 있어 푸시 후보를 다시 만들어야 한다.
2. **검증 조건**: 교차 모델. 검토한 코드 상태: 구현 worktree 브랜치 `hejo-autoload-public-20261125`의 커밋 `2ffd3dfe126dcea31a008ced76ffdb8aa0af8a4f`(부모 `db8a224`, 기준 `570c611`), 작업본 깨끗함.
3. **설계 적합성(4.2)**: 조건 15의 (가)(나)는 구현됐다. 합치기 판단이 모델 한 곳(`mergeHistoryReplyPage`)에 있고 화면은 모델이 준 순서(`replyOrder`)만 그린다. 설계 쪽 빈 곳: 조건 15가 "답글 쪽을 한 번도 받지 않은 스레드"를 말하지 않았다(9판 (다)로 보완).
4. **직접 확인한 것**
   - `db8a224..2ffd3df` diff의 앱 소스 4개 파일을 모두 읽었다. 시험 2개 파일은 지워진 단언만 확인했다(기존 단언은 화면 조각 기준으로 바뀌어 남았고 약해진 기대값은 찾지 못했다).
   - V-7 처리: 앵커 없는 열기에서 겹침·맞닿음이 없으면 기존 묶음의 본문·비움 기록·참조를 지우고 새 쪽에서 시작한다. 더 최근 답글이 남은 상태의 실시간 글은 순서 목록에 넣지 않는다(`appendHistoryReply`의 `newerCount == 0` 조건).
   - V-8 처리: 응답 뒤에도 필요 상태가 그대로면 그 대상을 실패로 표시한다(`HistoryCoordinator.swift`의 `needsLoad(target) ? .failed : nil`).
   - 원격 확인: `git fetch github main` 뒤 `github/main`은 `c22e677`이고 `570c611` 위 4커밋이다. 바뀐 앱 소스는 `ConversationController.swift`·`IslandModel.swift`·`TodoDrawerModel.swift`로, 이 작업의 6개 파일과 겹치지 않는다. 문의 기록 조회 코드(`gate/history_queries.py`, `gate/history_search.py`)가 바뀌었다.
   - 이번 차에는 시험을 직접 다시 실행하지 않았다. 추가 수정과 merge가 확정이라 다음 커밋에서 전체를 실행한다. 구현 담당 로그(67개 통과, mutation 2건 검출)는 보고로만 확인했다.
5. **지적**
   - 번호: V-10 · 위치: `app/Sources/ConversationModel.swift` `historyReplyIDs`·`appendHistoryReply`, `app/Sources/ConversationView.swift` `threadContent`의 `replies = order.compactMap` · 위반 기준: 유지할 기존 동작(공통 1절 3), REQ-ALD-04.AC-07(9판) · 근거(코드로 확인, 실행 재현은 하지 않음): 답글을 그리는 순서가 쪽 id 목록에서만 나온다. 쪽 상태는 스레드 쪽을 받았을 때만 생긴다. 앱이 켜진 동안 새로 생긴 스레드는 원문이 실시간으로 와서 자동 경로가 스레드 쪽을 받지 않으므로(`needsLoad(.thread)`는 원문이 없을 때만 참) 쪽 상태가 없다. 이때 `appendHistoryReply`는 쪽 상태가 없으면 그냥 돌아오고 `historyReplyIDs`는 빈 목록을 돌려준다. 그래서 그 스레드에 실시간으로 온 답글은 본문이 앱에 있어도 그려지지 않는다. 그 스레드를 선택하면 갱신이 쪽을 받아 보이게 된다. 기준판과 `db8a224`에서는 상주 답글을 모두 그렸으므로 `2ffd3df`에서 생긴 후퇴다 · 등급: 차단 · 보낼 곳: 구현(시험 누락은 기획설계가 AT-ALD-40으로 보완) · 처분: 대기.
   - 번호: V-11 · 위치: 구현 브랜치와 `github/main` · 위반 기준: 40-paseo-role-workflow 2절(기준이 앞서면 merge 뒤 재검증) · 근거: 원격 tip `c22e677`이 구현 브랜치에 없다 · 등급: 차단(푸시 후보 조건) · 보낼 곳: 구현 · 처분: 대기.
   - V-7·V-8·V-9: 처분 수락(코드 확인. 시험 재실행은 다음 커밋에서).
   - 남은 위험(지적 아님): 중간 묶음을 보는 상태(더 최근 답글 남음)에서 사장이 그 스레드에 답글을 보내면, 보낸 글의 임시 표시도 조건 15 (나)에 따라 끝까지 받기 전에는 보이지 않는다(`historyReplyIDs(pending:)`). 보낸 직후의 화면 이동이 이를 가리는지는 확인하지 않았다. 다음 검토에서 시험으로 본다.
6. **기획설계로 넘긴 것**: 조건 15 (다), REQ-ALD-04.AC-07, AT-ALD-40(처리함).
7. **미검증 범위**: `2ffd3df`의 시험 직접 재실행, 설치된 앱 수동 확인, `scripts/test.sh`·`app/scripts/test.sh` 직접 재실행.
8. **미완료 원인 분류**: 구현 오류(V-10, 보완 수정이 기존 동작을 깨뜨림)와 환경·외부 요인(V-11, 원격 기준 전진). 완료까지 남은 조건: V-10 수정과 AT-ALD-40 통과, `github/main` tip merge, 전체 재실행, 검증, 현재 명세 반영.

### 6차 (2026-11-26) — 통합 커밋 `b291225` 검토

1. **판정: 부분 완료.** V-10·V-11은 해소됐다. 구현 담당이 지시대로 관측해 보고한 "중간 묶음에서 보낸 글이 보이지 않음"이 기존 동작의 후퇴라 차단으로 올린다(V-12).
2. **검증 조건**: 교차 모델. 검토한 코드 상태: 구현 worktree 브랜치 `hejo-autoload-public-20261125`의 통합 커밋 `b2912252f7113d6307545e5df592c98bd6ffe7f0`(부모 `37e8a9f` 수정 커밋, `c22e677` 원격 tip), 작업본 깨끗함.
3. **설계 적합성(4.2)**: V-10 수정은 조건 15 (다)의 첫째 방법(이번 연결에서 원문이 실시간으로 온 스레드를 끝까지 닿은 덩어리로 봄)이고 판단이 모델 한 곳(`hasUnpagedLiveHistory`, `appendHistoryReply`)에 있다. 설계 쪽 빈 곳: 조건 15가 사장 본인의 보내기를 따로 다루지 않아, (나)의 "끝까지 닿기 전에는 새 글을 붙이지 않음"이 보낸 글에도 적용됐다(10판 (라)로 보완).
4. **직접 확인한 것**
   - `2ffd3df..37e8a9f` 앱 소스 diff를 읽었다(ConversationModel, HistoryCoordinator).
   - merge 확인: `git diff 37e8a9f b291225`가 원격 범위 `570c611..c22e677`의 diff와 같다(merge에서 손댄 줄 없음). `c22e677`은 통합 커밋의 조상이다. `gate`·`schemas`·`install` 변경은 원격 tip 대비 `gate/tests/history_transport_app.py` 하나.
   - 검증 담당 재빌드·재실행(통합 커밋): `HistoryTransport.sh`와 `--legacy` 종료 0, `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py` 종료 0, 68개 통과(증거 수준 3). 로그: 계획 폴더 `.build/autoload-verify/build-v9.log`, `acceptance-v9.log`, 커밋 기록 `commit-v9.txt`.
   - 로그로만 확인(재실행 안 함): `scripts/test.sh` 원격 기준 543 통과·6 실패, 통합본 544 통과·5 실패. 공통 실패 5개 외 차이는 Discord `AT-HD-46` 하나이고, 분리 실행에서 양쪽 모두 3회 같은 단언으로 실패했다(이 작업과 무관한 불안정 시험). `app/scripts/test.sh`는 양쪽 모두 임시 사용자 폴더의 네트워크 fixture에서 같은 이유로 종료 1, 나머지 13개 명령은 양쪽 종료 0.
   - `v9-send-observation.log`: `delivered_exists=true delivered_rendered=false newer_count=131`.
5. **지적**
   - V-10: 처분 수락. AT-ALD-40 통과, 판정을 끈 변형에서 시험이 실패함(구현 담당 `v9-liveness-mutation.log`, 보고로 확인).
   - V-11: 처분 수락(위 merge 확인).
   - 번호: V-12 · 위치: `ConversationModel.historyReplyIDs(pending:)`·`appendHistoryReply`의 `newerCount == 0` 조건과 보내기 경로 · 위반 기준: 유지할 기존 동작(공통 1절 3), REQ-ALD-04.AC-08(10판) · 근거: 구현 담당 관측. 더 최근 답글 131개가 남은 중간 묶음에서 답글을 보내면 보내는 중 표시와 서버 확인 뒤 모두 화면에 없다. 기준판(`570c611`)은 상주 글을 모두 그려 보낸 글이 끝에 보였다. 검색으로 긴 스레드 중간을 연 뒤 답하는 드문 경우지만, 사장이 자기 답글이 사라진 것으로 보게 된다 · 등급: 차단 · 보낼 곳: 구현(요구 누락은 기획설계가 10판으로 보완) · 처분: 대기.
6. **기획설계로 넘긴 것**: 조건 15 (라), REQ-ALD-04.AC-08, AT-ALD-41(처리함).
7. **미검증 범위**: 설치된 앱 수동 확인(M-ALD-01·02), `scripts/test.sh`·`app/scripts/test.sh` 직접 재실행.
8. **미완료 원인 분류**: 요구·AC 누락에서 온 구현 결과(V-12). 사용자 요구("보낸 글은 보인다"는 기존 동작)는 그대로이고 명세가 이 경우를 빠뜨렸다. 완료까지 남은 조건: V-12 수정과 AT-ALD-41 통과, 기존 68개 재통과, 검증, 현재 명세 반영.

### 7차 (2026-11-26) — 보완 커밋 `5a4b3f7` 검토 · 최종

1. **판정: 완료.** 사용자 요구(불러오기 버튼 없이 화면에 닿으면 자동으로 불러오고, 실패 때만 "다시 시도")와 수락 기준 39개가 충족됐고, 유지할 계약이 보존됐으며, 미해결 차단 지적이 없다.
2. **검증 조건**: 교차 모델(구현 Codex, 검증은 계획 담당 대화). 검토한 코드 상태: 구현 worktree 브랜치 `hejo-autoload-public-20261125`의 커밋 `5a4b3f797be9b41ea084dd6e3dbef2a4591d5af7`(부모 `b291225`), 작업본 깨끗함. 원격 `github/main` tip `c22e6774604398f84351d69dd926ba3510d31aa2`가 조상이다(`git fetch` 뒤 `merge-base --is-ancestor` 종료 0).
3. **설계 적합성(4.2)**: 조건 15 (라)대로 구현됐다. 보내기 직전에 같은 조정자가 앵커 없는 열기를 끝내고(`HistoryCoordinator.prepareReply`·`openForReply`), 스크롤은 대화 목록 한 곳이 보내는 글의 임시 id와 서버 확인 id를 같은 글로 이어 붙잡는다(`NativeThreadList.replyPlacement`, `NativeThreadCard.Post.clientMessageID`). 새 요청 주체나 새 스크롤 주체는 없다. 전 과정에서 요청 주체는 조정자 하나, 스크롤 판단은 목록 하나, 답글 순서 판단은 모델 합치기 한 곳이다.
4. **직접 확인한 것**
   - `b291225..5a4b3f7` 앱 소스 diff 전체를 읽었다(앱 소스 7개, 시험 2개).
   - 검증 담당 재빌드·재실행(커밋 `5a4b3f7`): `HistoryTransport.sh`와 `--legacy` 종료 0. `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py`는 68 통과·1 실패(`root-only`, AT-ALD-13/26). 같은 시나리오를 따로 3번 더 돌려 1 실패·2 통과였다(V-13). 로그: 계획 폴더 `.build/autoload-verify/build-v10.log`, `acceptance-v10.log`, `commit-v10.txt`.
   - 변경 범위: 원격 tip 대비 `gate`·`schemas`·`install` 변경은 허용한 `gate/tests/history_transport_app.py` 하나.
   - 로그로만 확인(재실행 안 함): `scripts/test.sh` 원격 기준과 후보 모두 544 통과·5 실패, 실패 목록 같음(`v10-compare-*`, `v10-commit-standard.*`). AT-ALD-41 단독 5회 통과(`v10-settled-focused-1~5.log`).
5. **지적**
   - V-12: 처분 수락. AT-ALD-41이 보내는 중·서버 확인 뒤 두 시점의 화면 위치와 답글 조각 순서를 단언하며 통과했다.
   - 번호: V-13 · 위치: `app/Tests/HistoryAutoloadHarness.swift`의 `root-only` 시나리오 · 근거: 실패한 실행의 요청 기록에서 선택 스레드 원문 조회가 두 번 나갔다. 그 사이에 다른 스레드(0066)의 선택 갱신이 끼어 있다. 하네스가 `ConversationView`를 만들 때 방의 최신 스레드가 선택되면서 진행 중이던 원문 조회가 취소되고, 새 선택에서 다시 요청된 것으로 보인다([가정], 요청 기록 근거, 코드로 끝까지 추적하지 않음). 취소된 응답은 적용되지 않으므로 같은 상태에서 중복 요청이 나간 것은 아니다. 시험이 선택이 가라앉기 전부터 요청 수를 세는 것이 문제다 · 등급: 비차단(시험 결함, 제품 동작은 AC-07의 "같은 상태에서 한 번"에 맞음) · 보낼 곳: 구현 · 처분: 후속 작업으로 등록(tasks.md TASK-03). 이 하네스는 `scripts/test.sh`에 묶여 있지 않아 일반 시험을 흔들지 않는다.
   - 남은 위험(지적 아님): 중간 묶음 상태에서 보내기는 먼저 최근 쪽을 받은 뒤에 전송한다. 그 조회가 실패하면 보내기도 실패하며, 기존 "보내기 실패" 처리(초안 보존과 다시 보내기)로 간다. 이미 있던 보내기 전 대상 확인과 같은 성격의 의존이다.
   - V-1~V-11: 처분 수락(앞 차수). V-2(기술 부채: 앱 단독 시험 중 실제 설정 폴더 메타데이터 변화)는 그대로 남는다.
6. **기획설계로 넘긴 것**: 없음.
7. **미검증 범위와 남은 위험**: 설치된 앱에서의 수동 확인 M-ALD-01·02(새 판 설치 뒤에만 가능, 릴리스는 범위 밖), `app/scripts/test.sh` 최종 커밋 재실행(지시에 따라 생략, 원격 tip 불변), V-13의 원인 추적.
8. **현재 명세 반영 요청**: REQ-ALD-01~07(자동 불러오기 범위, 실패와 재시도, 이전·최근 답글, 한 덩어리 규칙, 비워진 본문 복원, 유지 계약)을 `docs/spec/current/hejo-performance.md`의 기록 조회 절에 반영한다.

### 8차 (2026-11-26) — 후속 TASK-03·04 검토

1. **판정: 완료(TASK-03·04).** 새 차단 지적 V-14는 이미 공개판에 올라간 TASK-01 코드의 문제라 이번 후속 커밋의 판정을 막지 않고 TASK-05로 분리한다.
2. **검증 조건**: 교차 모델. 검토한 코드 상태: 후속 worktree 브랜치 `hejo-autoload-tests-public-20261126`의 통합 커밋 `0a20aff1d1c691bd0a20b918d4b25233026d0aac`(부모 `17b56a4` TASK-03, `2366051` 원격 tip). 원격 `github/main` 대비 차이는 시험 파일 2개.
3. **설계 적합성**: TASK-03은 기대값을 바꾸지 않고 세는 시점과 fixture만 고쳤다. TASK-04는 시험 경로가 실제 폴더를 쓰지 않음을 보였고 보호 검사를 완화하지 않았다.
4. **직접 확인한 것**
   - `df46dbe..17b56a4` diff 읽음(`HistoryAutoloadFixture.py`, `HistoryAutoloadHarness.swift`).
   - 통합 커밋 재빌드 종료 0, `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py` 종료 0, 69개 통과. `root-only`와 `anchored-send`를 함께 5번 돌려 1번 실패(구현 담당의 분리 실행상 실패는 `anchored-send`). 로그: 계획 폴더 `.build/autoload-verify/build-followup.log`, `acceptance-followup.log`, `followup-repeat.log`, `commit-followup.txt`.
   - TASK-04 원인 코드 확인: `ThreeTapController.receive`가 상태를 받을 때마다 `LocalStore.update`로 설정을 저장한다(값 변화와 무관).
   - 로그로만 확인: `root-only` 20회·5회 연속 통과, 변형 점검, `scripts/test.sh` 추가 실패 없음, 실제 설정 쓰기 차단 상태의 `app/scripts/test.sh` 종료 0.
5. **지적**
   - V-13: 처분 수락(수정).
   - V-2: 처분 수락(시험 경로 무관, 원인은 따로 실행된 개발 빌드 hejo의 10초 주기 저장. 직접 쓰기 기록은 없음).
   - 번호: V-14 · 위치: TASK-01 코드(공개판 `df46dbe`에 포함), `NativeThreadList` 보내기 위치 유지(`replyPlacement`) · 위반 기준: REQ-ALD-04.AC-08, AT-ALD-41 · 근거: 구현 담당 분리 실행 병합 전후 각 5회 중 2회 실패(서버 확인 뒤 보낸 글의 화면 위치가 130pt→505pt), 검증 담당 반복 5회 중 1회 실패. 글은 화면 안에 남고 순서 단언은 통과한다. 7차 판정 때 구현 담당 단독 5회 통과와 검증 담당 1회 통과만 보고 간헐성을 놓쳤다 · 등급: 차단(TASK-01 기준) · 보낼 곳: 구현 · 처분: TASK-05로 분리, 사용자 결정 대기.
6. **미검증 범위**: 설치된 앱 수동 확인, V-14의 원인.

### 9차 (2026-11-26) — 후속 TASK-05·06 검토

1. **판정: 완료(TASK-05·06).** 이번 판정으로 후속 브랜치 전체(TASK-03·05·06)가 푸시 후보가 된다.
2. **검증 조건**: 교차 모델. 검토한 코드: 후속 worktree 브랜치 `hejo-autoload-tests-public-20261126`의 `7540da13639b1094774195ea6815b3d0d4cdf826`. 부모는 `6372f26`(TASK-05)과 `0a20aff`(8차 판정 커밋)이다. 원격 `github/main` `2366051`이 조상이고 작업 트리는 깨끗하다.
3. **설계 적합성(4.2)**
   - TASK-05: 스크롤 판단은 계속 `NativeThreadList` 한 곳에만 있다(새 스크롤 주체 없음).
     - 보내는 중에는 `scrollTo`가 위치를 정하고, 일반 읽기 위치 복원(`readerAnchor`/`keep`)을 같이 예약하지 않는다.
     - 서버 확인이 오면 같은 전송 위치로 이어 놓는다.
     - `prepareLoadViewport`는 `replyPlacement`를 정한 뒤 예약하도록 순서를 바꿨다.
     - AT-ALD-41 기대값은 바뀌지 않았다.
   - TASK-06: 저장 여부는 세 손가락 탭 경로의 저장 주체인 `ThreeTapController.persist` 한 곳에서 정한다.
     - 그 밖의 변경은 `LocalSettings`에 `Equatable`을 붙인 것뿐이다.
     - 저장 경로(`LocalStore.update`), 파일 형식, 저장 실패 알림은 그대로다.
   - 문(gate)·`schemas`·`install` 변경은 없다.
4. **직접 확인한 것**
   - `0a20aff..7540da1` 앱 소스와 시험 diff 전체를 읽었다(`NativeThreadList.swift`, `ThreeTapController.swift`, `LocalStore.swift`, `ThreeTapTests.swift`).
   - 재빌드: `HistoryTransport.sh` 종료 0.
   - `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py`: 종료 0, 69개 통과.
   - `anchored-send`와 `root-only`를 함께 15번 연속 돌렸다: 15번 모두 통과(실패 0). 수정 전에는 5번 중 1~2번 실패했다.
   - `app-tests`를 현재 커밋으로 다시 컴파일해 임시 `HOME`에서 `--task35-capture` 실행: 종료 0, `THREE_TAP_SETTINGS_WRITE_PASS`, `AT-HF-86 APP PASS`. 실행 전후 실제 `hejo-local.json`의 inode와 수정 시각이 같았다.
   - 변형 점검: `guard updated != current` 한 줄을 지운 사본은 종료 1. `unchanged absent state preserves settings inode and mtime` 단언에서 실패한다.
   - `scan_private.py` 종료 0. 원격 `git ls-remote github refs/heads/main` = `2366051`, 후보의 조상이다.
   - 로그(계획 폴더 `.build/autoload-verify/`): `build-task0506.log`, `acceptance-task0506.log`, `task05-repeat.log`, `task06-focused.log`, `task06-mutation.log`, `commit-task0506.txt`.
   - 로그로만 확인한 것(다시 돌리지 않음):
     - 구현 담당의 `anchored-send` 30회 연속 통과와 계측 로그(`task05-trace/attempt-7.log`, 원인: 일반 위치 복원이 목록 원점을 375pt 옮겼다).
     - `scripts/test.sh` 기준·후보 각각 544 통과·5 실패로 실패 목록이 같다.
     - 실제 설정 쓰기를 막은 상태의 `app/scripts/test.sh` 종료 0.
     - `--legacy` 빌드 종료 0.
5. **지적**
   - V-14: 처분 수락(수정 확인).
   - 남은 위험(지적 아님): 보내는 중인 동안 위쪽 카드 높이가 바뀌면, `scrollTo` 재시도(0.45초까지)가 끝난 뒤에는 서버 확인이 올 때까지 읽기 위치 보정이 없다. 서버 확인 때 다시 놓이므로 최종 위치는 맞다.
   - 새 지적 없음.
6. **미검증 범위**: 설치 앱 수동 확인 M-ALD-01·02(릴리스 범위 밖), 실제 트랙패드 제스처.
7. **푸시 후보**: 저장소 후속 worktree, 원격 `github`, 브랜치 `main`, 커밋 `7540da13639b1094774195ea6815b3d0d4cdf826`. 빨리 감기로 올라가며 TASK-03·05·06이 함께 포함된다.
8. **원격 반영 확인(2026-11-26)**: 사용자 직접 푸시. `git ls-remote github refs/heads/main` = `7540da13639b1094774195ea6815b3d0d4cdf826`. `merge-base --is-ancestor` 확인 완료.
9. **앱 설치(2026-11-26, 사용자 지시 "남은 일 직접")**: `7540da1`(tree `93d72b0`, 0.2.8)로 빌드해 `/Applications/hejo.app`을 교체했다. 이전 앱(`570c611`)은 Paseo LocalEvidence의 `HEJO-AUTOLOAD-20261125/install-20261126T022416Z/backup/hejo.app`에 보관했다. Google 설정은 이전 앱에서 옮겼고 값이 같음을 해시로 확인했다. 서명 검증을 통과했고, 실행 뒤 문(루프백)에 연결되고 요청이 응답한 것을 확인했다. 설정 조사 때 만든 임시 백업은 지웠다. M-ALD-01·02 화면 확인은 사장 몫이다.
10. **사장 확인(2026-11-26)**: 설치한 앱이 정상 작동한다고 사장이 확인했다(M-ALD-01·02).
