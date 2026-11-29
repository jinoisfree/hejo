## 검증 판정: HEJO-DRAWER-CARD / 1회차 (2026-11-29)

1. **판정: 부분 완료.** 1판 범위인 P-1 카드 높이와 P-2 선택 테두리는 충족했다. 2판에서 더한 P-3 세로 막대 기준(REQ-DW-03, D-02)은 구현되지 않았다.
2. **검증 조건**: 교차 모델(계획·검증은 Claude Opus 5.5, 구현은 Claude Sonnet 5.5로 별도 대화). 같은 대화 검토 아님. 검토한 코드는 공개 worktree `hejo-drawer-card-public-20261129` 커밋 `737added1025ba758a260e110b36e27255922139`(부모 `f85f205` = 현재 `github/main`), 깨끗한 작업 트리다.
3. **설계 적합성(4.2)**
   - P-1: 옛 `max(scroll,fitting)` 계산을 지우고, 목록을 뒤집힌(flipped) `TodoDrawerList`에 내용 높이만큼만 둔다. spec 3.1에 적은 방식과 같다. 늘어날 수 있는 항목이 남지 않고 REQ-DW-01 AC-01~03을 충족한다.
   - P-2: 질문 묶음 테두리를 `refreshGroupBorders()` 한 곳이 선택 여부로 정한다. 모드 전환 두 경로에서 다시 설정하고, 손쉬운 사용 선택 표시도 붙였다. REQ-DW-02 AC-04~08을 충족한다. 옛 고정 테두리는 지웠다(덧대기 없음).
   - 보고된 벗어남은 셋이다. (가) `cacheDisplay`가 묶음 테두리를 그리지 않아 `layer.render`를 겹친 점은 handoff 10번 [가정]이 허용한 대체 판정이다. (나) 빈 상태로 먼저 레이아웃한 뒤 카드를 넣는 시험 순서는 실제 앱 순서를 재현한 것이라 타당하다. (다) 기준본 테두리가 라이트 창에서도 다크색이던 숨은 결함을 함께 고쳤다. AC-07의 뜻에 맞는다.
   - P-3: 미구현. 이번 실행은 계획 1판으로 시작했고, 2판(D-02)은 실행 중에 확정돼 전달되지 않았다. 결과 화면(`after/dark-selected.png`)에서도 막대 x가 여전히 12·16·10으로 제각각이다.
4. **직접 확인한 것**
   - 변경 파일: `git diff f85f205 737adde` 4개 파일(`TodoDrawerView.swift` +33/−6, `DrawerCardTests.swift` 신규, `TestMain.swift`, `app/scripts/test.sh`).
   - 같은 worktree에서 `source .build/drawer-card/env.sh; bash app/scripts/test.sh`: 종료 0. AT-DW 10/10 PASS이고 AT-DW-08은 기준 카드 그림 12장과 비교했다. BUTTON_HOVER 11/11 등 기존 앱 시험도 통과했다. 로그는 `/tmp/dw-verify/app-test3.log`(검토용, 판정 뒤 삭제)다.
   - 환경 주의: Hermes 런타임 venv 파이썬으로 돌리면 aiohttp가 없어 AT-PG-08에서 멈추고, test-environment 파이썬은 OwnerProfileTransport에서 멈춘다. 제품과 무관하며, 구현 담당의 `env.sh` 환경에서만 끝까지 돈다.
   - 화면: `after/dark-selected.png`, `after/light-layout.png`를 열어 카드가 위에 붙고 남는 칸이 아래로 가는 것, 선택 묶음만 파란 2pt 테두리인 것을 봤다.
   - 시험 독립성: 기대값(52pt, 강조색 2pt, separator 1pt, 픽셀 ≤2/255)은 spec에서 왔고 제품 코드를 호출해 복사하지 않았다.
   - 증거 수준: 2(실제 AppKit 뷰를 쓴 앱 시험 하네스)로, 요구 수준에 도달했다.
   - 개인값 검사: `.build/drawer-card/scan.log`가 있다. [미실행] 검증자의 재실행은 하지 않았다. 다음 회차에 함께 확인한다.
5. **지적 목록**
   - 차단 B-1: REQ-DW-03(AC-09~12, AT-DW-12~14) 미구현. 처분: 이어서 구현(TASK-05).
   - 비차단 N-1: 루트 `scripts/test.sh`가 기존 실패 `test_telegram_remove.py::test_at_htr_02_tracked_sources`로 멈춘다. `f85f205`에서도 같다. 이 작업 범위 밖이므로 별도 작업 후보로 둔다.
6. **기획설계로 넘긴 것**: 없음. 2판 설계는 이미 확정됐다.
7. **미검증 범위와 남은 위험**: 긴 목록을 스크롤하는 도중 새 카드가 들어올 때 스크롤 위치 체감(목록을 뒤집은 영향)은 설치 뒤 사장 확인이 필요하다. 설치된 앱은 별도 릴리스 전까지 바뀌지 않는다.
8. **미완료 원인 분류**: 요구 추가(사용자 결정 D-02가 실행 중에 확정됨). 구현 결함이 아니다. 남은 조건: 같은 브랜치 `737adde` 위에서 TASK-05로 P-3을 구현하고, AT-DW-01~14와 `app/scripts/test.sh`를 다시 통과한 뒤 2회차 검증을 받는다.
9. **현재 명세 반영 요청**: 완료 판정 뒤 TASK-04에서 한다.

---

## 검증 판정: HEJO-DRAWER-CARD / 2회차 (2026-11-29)

1. **판정: 완료.** 대상: P-1·P-2·P-3 전부(REQ-DW-01~03, NFR-DW-01).
2. **검증 조건**: 교차 모델(계획·검증 Claude Opus 5.5, 구현 Claude Sonnet 5.5). 검토 코드는 공개 worktree 커밋 `96a54d10da639aed2a76a72233989a47e8221ccf`(부모 `737adde`, 그 부모 `f85f205` = 현재 `github/main`), 깨끗한 작업 트리.
3. **설계 적합성(4.2)**: 기준이 `AttentionRail.inset` 하나다. 묶음 여백 `groupInset`(4)과의 차 `railShift`로 질문 줄 막대와 "━ n개 남음"을 옮기고, 묶음 머리 주의 줄은 묶음 테두리 기준으로 그린다. 숫자를 따로 박지 않았고 설계 3.1의 P-3과 같다. 질문 줄 글자는 막대 뒤 4pt이고 오른쪽 버튼 frame은 그대로다(AC-10·11). 선택 테두리 2pt에서도 x가 같다(AC-12). 1회차 B-1은 해소됐다.
4. **직접 확인한 것**
   - `git diff 737adde 96a54d1`: `TodoDrawerView.swift`(+33/−6), `DrawerCardTests.swift`(AT-DW-12~14 추가, AT-DW-08 비교 영역 분리), `app/scripts/test.sh` 1줄.
   - AT-DW-08 변경은 spec 2판 AT-DW-08 문구(주의 줄은 위치 제외 색·폭·높이 비교)에 맞춘 것으로, 기대값 완화가 아니다.
   - AT-DW-12는 머리 주의 줄 x를 비트맵에서 찾아 재고(`dwDetectRail`), 막대 왼쪽 경계 픽셀 차도 확인한다. 제품 값을 복사하지 않았다.
   - 같은 worktree에서 `source .build/drawer-card/env.sh; bash app/scripts/test.sh`: 종료 0. AT-DW SUMMARY 13/13 PASS(AT-DW-08은 카드 12장 비교), BUTTON_HOVER 11/11.
   - 같은 환경에서 `scripts/scan_private.py`: 종료 0.
   - 로그는 `/tmp/dw-verify2/`(판정 뒤 삭제)다.
   - 화면: `app/.build/drawer-card/after-rail/evidence/dark-selected.png`에서 세 종류 막대와 "━"가 한 세로줄에 있다.
   - 증거 수준: 2(요구 수준 도달).
5. **지적**: 차단 없음. 비차단 N-1(루트 `scripts/test.sh` 기존 실패 `test_at_htr_02_tracked_sources`, `f85f205`부터 있음)은 별도 작업 후보로 유지한다.
6. **기획설계로 넘긴 것**: 없음.
7. **미검증 범위와 남은 위험**: 설치본 화면은 별도 릴리스 전까지 바뀌지 않는다. 긴 목록 스크롤 중 새 카드가 들어올 때의 체감(뒤집은 목록의 영향)과 실제 사장 화면 관측은 릴리스 뒤 사장 확인 몫이다.
8. **현재 명세 반영**: `docs/spec/current/hejo-thread-status.md` "가운데 창 카드 높이·선택·막대 (HEJO-DRAWER-CARD)" 절에 REQ-DW-01~03을 적었다(TASK-04 완료).
