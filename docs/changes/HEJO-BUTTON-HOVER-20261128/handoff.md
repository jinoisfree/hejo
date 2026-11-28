# [설계 인계: HEJO-BUTTON-HOVER TASK-01~03 / 버튼 줄 깜박임 제거·부드러운 hover]

0. **기준**: base_commit = `github/main` `8d623e3326484401921d31bd94a44623fd3066e3`(착수 때 `git fetch github` 뒤 tip이 바뀌었으면 그 tip에서 시작하고 `HejoButton.swift`가 바뀌었는지 확인, 바뀌었으면 멈추고 보고) / spec 2판·수락 시험 2판(GAP-BH-01, D-04) / 작성 2026-11-28 / 승인: 사용자 결정 D-01·D-02 / 운영 모드: 교차 모델(연합개발, 계획 검증 끄기).
1. **공식 문서**: [spec.md](spec.md)(명세·설계), [tasks.md](tasks.md), [brainstorm.md](brainstorm.md), 수락 시험 `tests/acceptance/HEJO-BUTTON-HOVER.md`, 관련 기준 `tests/acceptance/HEJO-BUTTONS.md`(AT-HB-31·33·38), `docs/ARCHITECTURE.md`(관제 화면 칸). 이 문서들은 planner checkout(개발 `main`)에 있다.
2. **요구와 수락 기준**: REQ-BH-01(줄 영역 안에서는 주된 버튼이 파랑으로 돌아가지 않음, 줄 밖에서 돌아옴, 정착 모양은 기준본과 같음), REQ-BH-02(켜짐 0.15초·꺼짐 0.35초 단조 전환, 도중 뒤집힘 이어짐, 동작 줄이기면 즉시, 누를 수 없음·결과 버튼 그대로, 끝나면 다시 그리기 멈춤), NFR-BH-01(전체 시험 통과).
3. **유지할 계약**: spec 6.3. `Tone`·`tone`(정착 상태 값), `configure` 인자, 크기, 손쉬운 사용·포커스 고리, AT-HB-31·33·38 기대값.
4. **책임·흐름**: `HejoButton` 한 곳이 줄 hover 판단(추적 영역 이벤트의 `locationInWindow`로, 줄 영역 추적 하나 추가)과 전환 값을 갖고, `draw`는 정착 값 사이를 섞어 그린다.
5. **기존 경로 판정**: spec 6.2. `hover(_:)` 즉시 경로와 `tone`의 "형제 hover 중" 규칙은 교체(옛 경로 남기지 않음). 버튼별 추적 영역·5초 취소 타이머는 유지.
6. **위험도·증거**: 일반(같은 부품을 쓰는 여러 화면의 동작 변경, 저장·계약·보안 영향 없음). 필요한 증거 수준 2(앱 시험 하네스, 실제 AppKit 뷰·그리기, 포인터는 재생기). 되돌리기는 커밋 되돌림.
7. **변경 성격**: 의미 변경(화면 동작). 비교: 정착 픽셀은 기준본 PNG와, 전환은 수락 시험 시간 범위와.
8. **수락 시험**: AT-BH-01~12(`tests/acceptance/HEJO-BUTTON-HOVER.md` 1판). 기대값 출처: spec 4·5절, 기준본 정착 픽셀, HEJO-BUTTONS 시험. 상태: 명세 확정 / 코드 미작성 / 미실행 / 독립 검토 없음(사용자 결정).
9. **작업 범위·순서**
   1. (재개: 이미 만든 공개 worktree와 미커밋 시험을 그대로 이어 쓴다. 호스트가 알려 준 `role-workflow/…` worktree는 개발 `main` 기준이라 공개판 작업에 쓰지 않는다.) 공개 worktree를 만든다: `../.worktrees/hejo-button-hover-public-20261128`, 브랜치 같은 이름, 시작 0절 base_commit. 증거는 그 worktree의 `.build/button-hover/`(커밋하지 않음). 시험은 Hermes venv 파이썬을 `HEJO_PYTHON`으로 준다.
   2. **TASK-01**: 포인터 경로 재생기와 AT-BH-01~11을 `app/Tests/`(새 파일 또는 `ButtonsTests.swift` 옆)에 쓰고 기존 실행 입구(`app/scripts/test.sh`)에 등록한다. 제품 수정 전 시작점에서 돌려 정착 픽셀 기준본을 `.build/button-hover/baseline/`에, 결과를 `.build/button-hover/baseline.log`에 남긴다. 기준본에서 AT-BH-01~04·06~08·10이 실패하고 05·09·11이 통과하는지 확인한다(2판: 02는 틈 구간, 10은 GAP-BH-01로 기준본 실패가 기대값). 다르게 나오면 제품을 고치지 말고 멈추고 보고한다.
   3. **TASK-02**: spec 6절대로 `HejoButton.swift`를 고친다. 기존 시험(AT-HB-38 등)은 픽셀 비교 전에 전환이 끝날 때까지 런루프를 진행하는 기다림만 더하고 기대값은 바꾸지 않는다(바꾼 줄을 impl-report에 줄별로). AT-BH-01·06·07 표본 연속 PNG(알약·다크)를 `.build/button-hover/frames/`에 남긴다.
   4. **TASK-03**: `bash scripts/test.sh` 전체(AT-BH-12), `python3 scripts/scan_private.py`. 실패가 있으면 기준본의 같은 명령 결과와 비교한다.
   5. 시험 커밋과 제품 커밋을 만든다(`git commit --only`로 자기 경로만). 커밋 전에 `github/main`이 바뀌었으면 그 위로 올리고 AT-BH를 다시 돌린다. `impl-report.md`를 planner checkout의 이 폴더에 쓴다.
   - 금지: 개발 `main`·planner checkout의 제품 코드 수정, 수락 시험 기대값 변경, 색·크기·간격·최종 모양 변경, 새 사용자 설정, 전역 마우스 위치 주기 조회, `gate/`·`schemas/`·`hub/` 수정, `docs/spec/current` 수정(TASK-04), `~/.hermes` 설정·재시작·비밀 파일, 앱 설치, 버전 올리기, git push, 범위 밖 정리.
   - 선행: 없음.
   - 병렬 갈래: 없음(파일 겹침: `HejoButton.swift`·`ButtonsTests.swift`를 TASK-01·02가 함께 다룸, 갈래 3개 미만).
10. **가정·미확정**: [가정] 기준본 시험 환경(헤드리스 창 `cacheDisplay`)에서 전환 중간 프레임을 표본으로 찍을 수 있다. 안 되면(전환이 레이어 애니메이션이라 `cacheDisplay`에 안 잡힘 등) 표본 방법을 바꾸지 말고 멈추고 보고한다. 착수를 막는 미확정은 없다.
11. **사용자 확인**: D-01·D-02를 2026-11-28 대화로 받았다. 사전 위임 없음.

## 인계 전 점검
- base_commit `8d623e3`에서 `HejoButton.swift` 39-51·126행을 확인했다. 진행 중인 다른 공개 브랜치(ARCH-FIT, PROFILE-FIX 공개)는 `HejoButton.swift`를 건드리지 않는다(`git diff github/main...<branch>` 확인).
- G1: 요구·범위·제외·사용자 결정. G2: 현황 근거, 원본 하나, 경로 판정. G3: AC↔AT 연결(사전 검토 없음, 사용자 결정). G4: 위험 일반, REQ→AC→AT→TASK, 착수 차단 미확정 없음.
