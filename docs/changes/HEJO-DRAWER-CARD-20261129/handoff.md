# [설계 인계: HEJO-DRAWER-CARD TASK-01~03 / 가운데 창 카드 늘어남·선택 표시·막대 기준]

0. **기준**: base_commit = `github/main` `f85f205`(앱 0.2.13). 착수 때 `git fetch github` 뒤 tip이 바뀌었으면 그 tip에서 시작한다. 이때 `TodoDrawerView.swift`가 바뀌었으면 멈추고 보고한다. / spec 2판·수락 시험 2판 / 작성 2026-11-29 / 승인: 사용자 결정 D-01·D-02 / 운영 모드: 교차 모델(연합개발).
1. **공식 문서**: [spec.md](spec.md)(명세·설계, 0절 칸 표), [tasks.md](tasks.md), 시안 [mockup-selection.png](mockup-selection.png)(C안), [mockup-rail.png](mockup-rail.png)(막대 기준), 수락 시험 `tests/acceptance/HEJO-DRAWER-CARD.md`, `docs/ARCHITECTURE.md`(관제 화면 칸). 이 문서들은 planner checkout(개발 `main`)에 있고 공개판에는 없다. 읽을 때는 planner checkout 경로로 읽는다.
2. **요구와 수락 기준**: REQ-DW-01(카드·질문 묶음은 자연 높이만 차지하고 위에 붙으며, 남는 높이는 아래 빈 칸으로 남김), REQ-DW-02(질문 카드 선택 시 묶음 테두리를 강조색 2pt로, 배경은 그대로, 모드 전환을 따르고 손쉬운 사용 선택 표시), REQ-DW-03(빨간 주의 줄·질문 줄 막대·"━ n개 남음"의 시작점을 모두 테두리 안쪽 6pt 한 줄에 맞춤, 질문 줄 글자는 막대 뒤 4pt, 머리 사진·제목과 일반 카드는 그대로), NFR-DW-01(전체 시험 통과).
3. **유지할 계약**: spec 3.3. `show(_:filter:selected:)`, `cardViews`·`footerText`, 카드 52·간격 7·여백 6·칸 너비 290, 일반 카드 선택·hover 그림, 기존 수락 시험 기대값.
4. **책임·흐름**: `TodoDrawerView` 한 곳이 배치와 묶음 테두리를 정한다. 선택 원본은 그대로 `ConversationView.drawerSelectedID` → `show(selected:)`다.
5. **기존 경로 판정**: spec 3.2. `stack` 높이 `max(scroll,fitting)` 계산, 고정 묶음 테두리, 제각각인 막대 x는 교체하고, 옛 경로를 남기지 않는다. 그 밖은 유지한다.
6. **위험도·증거**: 일반(화면 그리기만 바뀌고 저장·계약·보안 영향 없음). 필요한 증거 수준은 2다(앱 시험 하네스, 실제 AppKit 뷰와 비트맵). 다크·라이트 각각 선택 전후 PNG를 증거로 남긴다. 되돌리기는 커밋 되돌림이다.
7. **변경 성격**: 의미 변경(화면). 비교는 기준본 PNG와 수락 시험 기대값으로 한다.
8. **수락 시험**: AT-DW-01~14. 기대값 출처는 spec 2절, 기존 상수, D-01·D-02다. 상태: 명세 확정 / 코드 미작성 / 미실행 / 독립 검토 없음.
9. **작업 범위·순서**
   1. 공개 worktree를 만든다: `../.worktrees/hejo-drawer-card-public-20261129`, 브랜치 같은 이름, 시작 0절 base_commit. 증거는 그 worktree의 `.build/drawer-card/`에 두고 커밋하지 않는다. 시험할 때는 Hermes venv 파이썬을 `HEJO_PYTHON`으로 준다. 호스트가 배정한 `role-workflow/…` worktree는 개발 `main` 기준이라 제품 수정에 쓰지 않는다.
   2. **TASK-01**: AT-DW-01~10·12~14를 `app/Tests/`에 쓴다(새 파일 또는 `TodoDrawerTests.swift` 옆). 기존 입구(`app/scripts/test.sh`)로 돌아가게 한다. 제품을 고치기 전 기준본에서 돌려 결과를 `.build/drawer-card/baseline.log`, 기준 픽셀을 `.build/drawer-card/baseline/`에 남긴다. 기대 결과: 01·02·04는 실패, 05·06·10은 실패, 03·07·08·09는 통과하거나 판정 불가다. 판정 불가는 09가 선택 테두리가 없어서 비교 대상이 없는 경우다. 12·13은 실패하고 14는 통과해야 한다. 다르게 나오면 제품을 고치지 말고 멈추고 보고한다.
   3. **TASK-02**: spec 3절대로 `app/Sources/TodoDrawerView.swift`를 고친다. 다크·라이트에서 선택 전후 가운데 창 PNG를 `.build/drawer-card/after/`에 남긴다.
   4. **TASK-03**: `bash scripts/test.sh` 전체(AT-DW-11)와 `python3 scripts/scan_private.py`를 돌린다(둘 다 venv 파이썬). 실패하면 기준본에서 같은 명령을 돌린 결과와 비교한다.
   5. 시험 커밋과 제품 커밋을 `git commit --only`로 자기 경로만 넣어 만든다. 커밋 전에 `github/main`이 바뀌었으면 그 위로 올리고 AT-DW를 다시 돌린다. `impl-report.md`는 planner checkout의 이 폴더에 쓴다.
   - 금지: 개발 `main`·planner checkout의 제품 코드 수정, 수락 시험 기대값 변경, 일반 카드 모양·크기·간격·색 값 변경, 새 설정·저장 값, `gate/`·`schemas/`·`hub/` 수정, `docs/spec/current` 수정(TASK-04에서 함), `~/.hermes` 설정·재시작·비밀 파일, 앱 설치, 버전 올리기, git push, 범위 밖 정리.
   - 선행 작업: 없음.
   - 병렬 갈래: 없음.
10. **가정·미확정**: [가정] 기존 시험 하네스의 헤드리스 창 `cacheDisplay`에 묶음의 `layer.border`가 잡힌다. 잡히지 않으면 픽셀 대신 `layer.borderColor/borderWidth` 값으로 판정해도 된다. 그 경우 impl-report에 이유를 적는다. 착수를 막는 미확정은 없다.
11. **사용자 확인**: D-01을 2026-11-29 대화에서 시안을 보고 받았다. 사전 위임은 없다.

## 인계 전 점검
- base_commit `f85f205`에서 `TodoDrawerView.swift` 105~108행(높이 계산), 177~199행(묶음), 403~419행(질문 줄 막대), 499~520행(카드 그림), `SidebarMotion.swift` 102~106행(`AttentionRail`)과 `SidebarMotion.swift` 8~9행을 확인했다.
- G1: 요구·범위·제외·사용자 결정. G2: 현황 근거, 원본 하나, 경로 판정. G3: AC↔AT 연결. G4: 위험 일반, REQ→AC→AT→TASK, 착수를 막는 미확정 없음.

---

# [설계 인계 2회차: HEJO-DRAWER-CARD TASK-05 / 세로 막대 기준(P-3)]

0. **기준**: 공개 worktree `../.worktrees/hejo-drawer-card-public-20261129`, 브랜치 `hejo-drawer-card-public-20261129`, base = `737added1025ba758a260e110b36e27255922139`(1회차 검증본, 부모 `github/main` `f85f205`). 착수 때 `git fetch github`으로 tip이 `f85f205`인지 확인한다. 바뀌었으면 멈추고 보고한다. / spec 2판·수락 시험 2판 / 작성 2026-11-29 / 승인: D-02 / 1회차 판정 [verdict.md](verdict.md)(부분 완료, B-1).
1. **할 일**: spec 2판 REQ-DW-03(AC-09~12)과 3.1 "P-3" 설계, 수락 시험 AT-DW-12~14. 시안은 [mockup-rail.png](mockup-rail.png).
2. **목표 좌표**(가운데 창 좌표, 칸 왼쪽 = 0): 카드·묶음 테두리 왼쪽 끝 x=6. 아래 막대와 글자의 왼쪽 끝을 모두 x=12(테두리 + `AttentionRail.inset`)에 둔다: 일반 카드 빨간 주의 줄, 질문 묶음 머리 빨간 주의 줄, 질문 줄 막대(회색·파랑·초록), "━ n개 남음" 글자. 질문 줄 글자는 x=19(막대 뒤 4pt). 숫자를 따로 박지 말고 `AttentionRail.inset`과 묶음 여백에서 계산한다. 현재 x는 머리 주의 줄 16, 질문 줄 막대·"━" 10, 일반 카드 주의 줄 12다.
3. **유지**: 묶음 머리 사진·제목·시간·상태 글 rect, 묶음 테두리 frame, 일반 카드 전체 픽셀, 질문 줄 오른쪽 버튼 frame, 1회차의 높이·선택 테두리 동작(AT-DW-01~10), 주의 줄의 색·폭 3·위아래 여백 10.
4. **순서**
   1. AT-DW-12~14를 `app/Tests/DrawerCardTests.swift`에 더한다. 제품을 고치기 전 `737adde`에서 돌려 `.build/drawer-card/rail-baseline.log`와 기준 그림(`rail-baseline/`)을 남긴다. 기대: 12·13 실패, 14 통과. AT-DW-14의 "기준본" 비교 대상은 이 `737adde` 기록이다(P-1·P-2는 머리 글자·사진 위치를 바꾸지 않았다). 기대와 다르게 나오면 제품을 고치지 말고 멈추고 보고한다.
   2. `app/Sources/TodoDrawerView.swift`를 고친다(spec 3.1 P-3, 방법은 재량). 다크·라이트 선택 전후 PNG를 `.build/drawer-card/after-rail/`에 남긴다.
   3. 1회차와 같은 환경(`source .build/drawer-card/env.sh`)에서 `bash app/scripts/test.sh`를 돌린다: AT-DW 13/13 PASS(01~10·12~14), 종료 0. `python3 scripts/scan_private.py`도 같은 환경에서 종료 0이어야 한다. 루트 `scripts/test.sh`의 기존 실패(verdict N-1)는 같은 실패인지만 확인한다.
   4. `git commit --only`로 자기 경로만 넣어 `737adde` 위에 새 커밋을 만든다(이력 다시 쓰기 금지). impl-report.md 끝에 "2회차" 절을 더한다.
5. **금지**: 1판 handoff 9번 금지 목록 그대로(수락 시험 기대값 변경, 일반 카드 모양 변경, `gate/`·`schemas/`·`hub/`, `docs/spec/current`, `~/.hermes`, 설치, 버전 올리기, git push 등).
6. **위험도·증거**: 일반 · 2. 변경 성격: 의미 변경(화면 좌표).
