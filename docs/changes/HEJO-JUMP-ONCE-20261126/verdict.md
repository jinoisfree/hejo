## 검증 판정: HEJO-JUMP-ONCE-20261126 TASK-01(가정 확인 단계) / 카드 누름 한 번 이동·미리 받기·갱신 표시

1. **판정: 미완료** (2026-11-26) — 구현 담당이 인계서 9절 2번의 멈춤 조건대로 제품 수정 전에 멈췄다. 구현 잘못이 아니다.
2. **검증 조건:** 교차 모델(설계·검증과 구현이 다른 모델, 다른 대화). 검토한 상태: 공개 worktree `../.worktrees/hejo-jump-once-public-20261126`, 브랜치 같은 이름, HEAD `018036cbf24678ea3a29f826926531e8ab4d370b`(= base_commit), 미커밋 변경은 시험 두 파일(`app/Tests/HistoryAutoloadFixture.py`, `app/Tests/HistoryAutoloadHarness.swift`)뿐.
3. **설계 적합성(4.2):** 판정 대상 없음(제품 코드 변경 0). 대신 **설계 가정 G-2가 성립하지 않음을 확인했다.** 설계(design 2판 3.2 "보이는 방에 이미 그려진 스레드는 대상 글 본문만 채우고 글 구성을 바꾸지 않는다")로는 REQ-JO-02.AC-01(받는 범위의 모든 카드 대상이 준비됨)을 충족할 수 없다.
4. **직접 확인한 것**
   - `git -C <worktree> status`·`log`·`diff --stat`: 제품 소스 변경 없음, 시험 두 파일 +145/−5.
   - 코드(base_commit): 스레드는 답글을 이어진 한 구간(`history.messagePageIDs`)만 그린다(`ConversationModel.swift` `historyReplyIDs`). 글 지정 열기는 그 구간을 통째로 바꾸고 구간 밖 글을 메모리에서 지운다(`applyHistoryMessages` → `mergeHistoryReplyPage`의 `merge == .open, state.anchor != nil` → 교체, `obsolete` 삭제). 본문만 넣는 `applyHistoryBody`는 구간 순서를 건드리지 않는다. 구현 보고의 설명과 일치한다.
   - 로그 `.build/jump-once/baseline.log`: `G-2 body-only resident=true composition-preserved=true target-frame=false`, `G-2 anchored page changes visible composition=true target-frame=true`, `AUTOLOAD PASS jump-assumptions`, `1 passed`.
   - G-1(방 목록 없이 대상 스레드 하나 먼저 그리기): 성립한다는 보고와 근거(`history.summaries` 기반 렌더링)를 코드 위치로 확인했다. 위치 유지·시간 판정(AT-JO-07·12)은 아직 미실행이다.
   - 직접 재실행한 시험: 없음(제품 변경이 없고 로그와 코드가 일치해 반복하지 않았다).
5. **수락 시험 상태:** AT-JO-01~17 코드 미작성(가정 진단 1건만 작성), 미실행. 기준본 기록 중 AT-JO-17만 남김.
6. **원인 분류:** 설계·계약 오류(요구 불변으로 고칠 수 있는지에 따라 요구 변경이 될 수 있음). 가정 G-2가 틀렸다. 대화 스레드는 "최근 쪽" 또는 "지정한 글 주변" 한 구간만 가지므로, 지금 보이는 구간 밖의 오래된 답글을 화면을 바꾸지 않고 미리 준비해 둘 자리가 없다.
7. **선택지(사용자 결정 필요, D-01의 보장 범위에 닿음)**
   - A. 미리 받기는 각 대화의 최근 쪽(또는 이미 보이는 구간)과 원문·대상 글 본문까지. 대상 글이 그 구간 안이면 바로 이동, 구간 밖의 오래된 답글이면 누른 뒤 받아 한 번 이동(REQ-JO-01.AC-02). 새 저장 자리 없음, 기존 자동 불러오기 규칙 재사용.
   - B. 구간 밖 대상의 "글 주변 쪽"을 따로 보관했다가 누를 때 적용. 모든 카드가 바로 이동하지만 보관분의 유효성(읽음이 바뀔 때마다 문맥이 바뀌어 다시 받아야 함), 메모리, 중복 요청 규칙을 새로 설계해야 하고 요청 수가 늘어난다.
8. **다음:** 사용자 결정 뒤 spec REQ-JO-02(AC-01~03·07), design 3.2·8절, AT-JO-11~13, handoff를 3판으로 고치고 다시 인계한다. TASK-02(한 번 이동)·TASK-04(표시)는 이 결정과 무관하지만, 같은 파일을 고치므로 3판 인계 한 번으로 묶어 재개한다.
9. **남은 위험:** 읽음 변화로 문맥이 바뀔 때 글 지정 열기가 사라지는지는 미검증(구현 보고). TASK-01 재개 때 확인 항목으로 유지한다.

---

## 검증 판정 2회차: TASK-01(3판 재개, 가정 확인·기준본 대조)

1. **판정: 미완료** (2026-11-26) — 구현 담당이 인계서 3판의 멈춤 조건대로 제품 수정 전에 멈췄다. 구현 잘못이 아니다.
2. **검증 조건:** 교차 모델. 검토한 상태: 공개 worktree `../.worktrees/hejo-jump-once-public-20261126`, HEAD `018036cbf24678ea3a29f826926531e8ab4d370b`(= `github/main`, base_commit 그대로), 미커밋 변경은 시험 두 파일(`app/Tests/HistoryAutoloadFixture.py`, `app/Tests/HistoryAutoloadHarness.swift`)뿐. 제품 소스·`gate`·`schemas`·`hub`·`docs/spec/current` 변경 없음(구현 보고의 `git diff --exit-code` 종료 0, `git status`로 직접 확인).
3. **설계 적합성(4.2):** 판정 대상 없음(제품 변경 0). 대신 **설계 가정 G-3이 성립하지 않음을 확인했다.** design 3판 3.4의 "써지는 중 조각은 미리보기·순서용 값만 바꾼다"는 틀렸다.
4. **직접 확인한 것**
   - `.build/jump-once/g3-baseline.log`: 첫 조각("생각 중…" → 본문)에서 `unread` 0→1, `alerts` 0→1, `bell` null→true, `notice` 생김, `title`·`rootPreview` 변경. 둘째 조각(본문 → "승인해 줘")에서 알림이 질문으로 바뀜(`group` alert→question, `questions` false→true, `alerts` 1→0).
   - 문 코드 `gate/history_queries.py`: 안 읽음은 `not thinking(text)`만 보고 `final`을 보지 않는다(146행). 질문은 본문의 승인 문구 판정(`approval`, 20-30행)으로 정한다(45-47행). 로그와 일치한다.
   - `.build/jump-once/v3-final-baseline.log`: 맨 위 대상(목표 0으로 잘림)은 `AT-JO-09 FAIL moves=1 rebounds=2`와 `PASS moves=1 rebounds=0`(진행 중 갱신 보류 변형)이 모두 나왔고, 중간 대상은 `AT-JO-09 FAIL moves=2 rebounds=2`. 경계 대상은 판정이 흔들리고 중간 대상은 기준본 기대(실패)와 맞는다.
   - 직접 재실행한 시험: 없음(제품 변경이 없고 로그·코드가 보고와 일치).
5. **원인 분류**
   - GAP-JO-02 G-3 불성립: **설계·계약 오류 → 요구 조정**. 써지는 중에 바뀌는 집계를 언제 보여 줄지 사용자 결정이 필요했다. 2026-11-26 사용자가 기획설계 추천을 받아들여 D-11 "답이 끝난 뒤 한 번"으로 정했다.
   - AT-JO-09(와 같은 입력을 쓰는 AT-JO-01): **수락 시험 오류**. 대상이 목록 경계로 잘릴 수 있게 적어 기준본 판정이 흔들렸다. 구현 잘못이 아니다.
6. **수정(4판, 기획설계가 함)**
   - spec REQ-JO-04 본문·AC-03·05·06: 써지는 중 집계 변화도 끝 조각 뒤로 미룬다. 끝난 뒤 값은 기준본 최종값과 같다(승인 요청 전이 포함).
   - design 2절 정정 행, 3.4(앱이 문의 판정 규칙을 흉내 내지 않음), 6절 대안 G 기각, 8절 G-3 처리.
   - 수락 시험: 관측 절에 "가운데 대상"(두 목표가 경계에서 300pt 이상, 서로 50pt 이상 다름)과 "표본 시작"(누름 직전 원점, 진행 중 갱신 끝난 뒤 누름)을 추가. AT-JO-01·09 보완, 경계 대상은 AT-JO-01b(기록)로 분리. AT-JO-18에 "생각 중" → 본문, 본문 → 승인 요청 전이를 넣고 사이 구간 표시 유지·끝난 뒤 값 일치를 판정.
   - tasks: GAP-JO-02, 시험 오류 기록, D-11, TASK-01 재개 조건. handoff 4판.
7. **다음:** 4판 계획 검증 → 승인 뒤 구현 담당이 같은 worktree에서 TASK-01을 이어 4판 입력으로 기준본을 다시 남기고 TASK-02~06을 진행한다. 착수를 막는 가정은 더 없다.

---

## 검증 판정 3회차: TASK-01(4판 재개, 기준본 대조)

1. **판정: 미완료** (2026-11-26) — 구현 담당이 수락 시험 입력 문제로 제품 수정 전에 멈췄다. 구현 잘못이 아니다.
2. **검증 조건:** 교차 모델. 공개 worktree HEAD `018036cbf24678ea3a29f826926531e8ab4d370b`(= `github/main`), 미커밋은 `app/Tests/HistoryAutoloadFixture.py`·`HistoryAutoloadHarness.swift`뿐(직접 `git status` 확인). 제품·`gate`·`schemas`·`hub`·`docs/spec/current` 변경 없음.
3. **설계 적합성(4.2):** 판정 대상 없음(제품 변경 0). 설계 결함은 새로 나오지 않았다.
4. **직접 확인한 것**
   - `.build/jump-once/v4-baseline.log`: AT-JO-01(가운데 대상, 카드 목표 1079.5pt·글 목표 1004pt) `FAIL moves=1 rebounds=1 settleFrame=31`, AT-JO-09 `FAIL moves=2`(1111.5pt 거쳐 1004pt), AT-JO-01b `moves=1 rebounds=1 settleFrame=33`. 기준본 기대(01·09 실패, 01b 기록)와 일치한다. 세 경우 모두 누른 직후 원점이 2368→2400pt로 32pt 반대로 움직인다(되튐 원인 후보, TASK-02에서 확인).
   - `.build/jump-once/v4-at-jo-18-contract.log`: 첫 글 `message final=absent`, `final:false`를 넣은 사본은 `Additional properties are not allowed`, 후속 `edit final=false`. `schemas/hejo-wire-v1.json` 686행 `message` 정의 확인.
   - 입구 자료: `IslandModel.Action.worker`와 `ConversationView.openFromBubble`은 `ConversationKey`만 받는다(구현 보고, 이전 회차에서 `ConversationView.swift:311-315, 539-545` 직접 읽음).
   - 직접 재실행한 시험: 없음(제품 변경 없음, 로그·코드가 보고와 일치).
5. **원인 분류:** 수락 시험 오류 2건(기획설계). AT-JO-18 첫 프레임 입력이 공개 규격과 충돌, AT-JO-08이 글 id 없는 입구에 글 대상 조건을 적용.
6. **수정(5판):** spec 4절 '준비됨'(카드 대상 정의 추가)·REQ-JO-01.AC-08, 수락 시험 관측 절 '가운데 대상'·AT-JO-08·18, tasks 기록, handoff 5판. 요구와 사용자 결정은 그대로다.
7. **다음:** 5판 계획 검증 뒤 구현 담당이 TASK-01을 이어 AT-JO-08·18 기준본을 남기고 TASK-02~06을 진행한다. 4판 AT-JO-01·01b·09 기준본은 재사용한다.
