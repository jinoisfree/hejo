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
