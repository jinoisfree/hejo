# HEJO-BUTTON-HOVER 검증 판정

## 1회차 (2026-11-28, 계획 담당 · 교차 모델: 구현 claude-sonnet-5-5와 다른 대화)
- 대상: 구현 중간 보고 [impl-report.md](impl-report.md)(TASK-01 기준본 확인에서 멈춤). 공개 worktree `hejo-button-hover-public-20261128`(HEAD `8d623e3`, 커밋 없음, 미커밋 `app/Tests/ButtonHoverTests.swift`·`app/Tests/TestMain.swift`).
- 판정: **미완료**(구현 진행 전 멈춤 보고. 제품 변경 없음).
- 직접 확인: [확인] worktree 상태·HEAD, `app/.build/button-hover/baseline.log` 11·13행(AT-BH-10 FAIL: 누를 수 없는 줄 tone `[outline,neutral,neutral,neutral]`, 228/255), `ButtonHoverTests.swift` 420-430행(AT-BH-10 입력·판정이 수락 시험 1판과 같음), 기준본 `HejoButton.swift:50`(`isEnabled`를 보지 않는 형제 규칙). 멈춤은 인계서 9.2 지시대로 정당하다.
- 원인 분류: **수락 시험 오류(기획설계)** — spec 1판 AC-10의 "지금처럼"이 기준본과 다름(GAP-BH-01, [tasks.md](tasks.md)).
- 조치: 결정 D-04(누를 수 없는 줄은 hover 효과 없음)로 spec 2판 4절·AC-10·6.2, 수락 시험 2판 AT-BH-10, handoff 9.2(기준본 기대 01~04·06~08·10 실패, 05·09·11 통과)를 고쳤다. 다른 AT 기대값은 그대로.
- 설계 적합성(4.2): 시험 도우미(재생기, 헤드리스 `visibleRect` 보정)와 기준본 껍데기(`-D HEJO_BH_BASELINE`)는 설계·수락 시험 범위 안. 제품 미수정이라 구조 판정은 다음 회차.
- 다음: 구현 재개(TASK-01 마무리 → TASK-02 → TASK-03).

## 2회차 (2026-11-29, 계획 담당 · 교차 모델이 아닌 같은 제공자 다른 대화: 구현 claude-sonnet-5-5, 검토 claude-opus-5-5)
- 대상: 공개 worktree `hejo-button-hover-public-20261128` 커밋 `24a3fc0`(시험)·`ed58bc2`(시험 보강)·`789fc0c88a34e09af1f27753f80ced1d5bb15cab`(제품), 부모 `github/main` `8d623e3`. 작업 트리 깨끗함. [impl-report.md](impl-report.md) 최종본.
- **판정: 완료** · 조건: 단일 모델(같은 제품 계열의 다른 대화. 위험도 일반이라 독립 검토 의무 없음).
- 직접 확인
  - [확인] 변경 파일 5개(`HejoButton.swift`, `ButtonHoverTests.swift` 신규, `ButtonsTests.swift` 기다림 2줄, `TestMain.swift` 입구, `app/scripts/test.sh` 등록)만 바뀜. 금지 경로(gate·schemas·hub·docs/spec/current·버전) 변경 없음.
  - [확인] 재실행: `.build/app-tests --button-hover`(실행 파일 00:02:38이 모든 변경 소스보다 나중, 작업 트리 깨끗함) → `BUTTON_HOVER_RESULT passed=11 failed=0`. 구현 담당 로그 `app-test.log`(앱 시험 전체 종료 0)·`buttons-fixture.log`(AT-HB-31~38 PASS)·`scan.log`, 기준본 `baseline.log`·`baseline-at10.log`(기대대로 실패)를 읽음.
  - [확인] 시험 판정 보정은 수락 시험보다 느슨하지 않다: 중간값은 0.05초 한 점 대신 0.04~0.12초(꺼짐 0.07~0.25초) 모든 표본, AT-BH-08은 표본 간격이 1/60초보다 길 때만 간격만큼 허용, AT-BH-03은 틈 진입으로 생긴 blue→outline 꺼짐 전환 자체만 제외(그 뒤 blue 채움 0개 판정 유지). AT-BH-11은 `FileChip`이 `final`이라 `draw` 계측 대신 `transitionRunning`·`needsDisplay`로 판정하고, 코드에서 전환 끝에 타이머를 `invalidate`하는 것을 확인(`HejoButton.swift` `finishTransition`).
- 설계 적합성(4.2): 적합. 줄 판단과 전환이 `HejoButton` 한 곳(spec 6.1). 줄 영역 추적은 대표 버튼이 부모 뷰에 하나(`RowTracker`), 위치는 이벤트 `locationInWindow`만 사용(전역 조회 없음). `tone`은 정착 모양을 돌려주어 계약 유지(6.3), 옛 "형제 hover" 규칙과 즉시 경로는 제거(6.2 교체). D-04는 `rowButtons.contains{ $0.isEnabled }` 조건으로 반영. 동작 줄이기·결과·카운트다운·창 없음은 즉시 정착.
- 차단 지적: 없음.
- 관찰(비차단)
  - O-1: AT-BH-05의 기준본 PNG 대조는 `.build/button-hover/baseline`이 있을 때만 돈다(새 체크아웃에서는 건너뜀). 평소 픽셀 복귀는 AT-HB-38이 계속 지킨다.
  - O-2: 줄 영역 추적 사각형은 버튼의 `updateTrackingAreas` 때 갱신된다. 줄 배치가 바뀌었는데 이 호출이 없는 경우가 실제로 생기면 후속 작업으로 다룬다.
  - O-3: `bash scripts/test.sh` 한 번 실행은 기준본에도 있는 gate pytest 6건 실패·`yaml` 모듈 부재에서 멈춘다(환경, 기준본 동일). 앱 시험 단계는 따로 돌려 통과.
- 남은 일: 푸시(사용자 승인), TASK-04 현재 명세 반영(푸시 뒤), 새 버전 빌드·설치(별도 릴리스).
