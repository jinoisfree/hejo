# HEJO-BUTTON-HOVER 검증 판정

## 1회차 (2026-11-28, 계획 담당 · 교차 모델: 구현 claude-sonnet-5-5와 다른 대화)
- 대상: 구현 중간 보고 [impl-report.md](impl-report.md)(TASK-01 기준본 확인에서 멈춤). 공개 worktree `hejo-button-hover-public-20261128`(HEAD `8d623e3`, 커밋 없음, 미커밋 `app/Tests/ButtonHoverTests.swift`·`app/Tests/TestMain.swift`).
- 판정: **미완료**(구현 진행 전 멈춤 보고. 제품 변경 없음).
- 직접 확인: [확인] worktree 상태·HEAD, `app/.build/button-hover/baseline.log` 11·13행(AT-BH-10 FAIL: 누를 수 없는 줄 tone `[outline,neutral,neutral,neutral]`, 228/255), `ButtonHoverTests.swift` 420-430행(AT-BH-10 입력·판정이 수락 시험 1판과 같음), 기준본 `HejoButton.swift:50`(`isEnabled`를 보지 않는 형제 규칙). 멈춤은 인계서 9.2 지시대로 정당하다.
- 원인 분류: **수락 시험 오류(기획설계)** — spec 1판 AC-10의 "지금처럼"이 기준본과 다름(GAP-BH-01, [tasks.md](tasks.md)).
- 조치: 결정 D-04(누를 수 없는 줄은 hover 효과 없음)로 spec 2판 4절·AC-10·6.2, 수락 시험 2판 AT-BH-10, handoff 9.2(기준본 기대 01~04·06~08·10 실패, 05·09·11 통과)를 고쳤다. 다른 AT 기대값은 그대로.
- 설계 적합성(4.2): 시험 도우미(재생기, 헤드리스 `visibleRect` 보정)와 기준본 껍데기(`-D HEJO_BH_BASELINE`)는 설계·수락 시험 범위 안. 제품 미수정이라 구조 판정은 다음 회차.
- 다음: 구현 재개(TASK-01 마무리 → TASK-02 → TASK-03).
