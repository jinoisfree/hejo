# HEJO-DRAWER-CARD 구현 보고 (TASK-01~03)

- 공개 worktree: `/Users/mac-mini-m4-homeserver/paseo-work/.worktrees/hejo-drawer-card-public-20261129` (브랜치 `hejo-drawer-card-public-20261129`)
- 시작 `github/main` `f85f205` (착수·커밋 직전 모두 fetch로 tip 동일 확인)
- 커밋: `737added1025ba758a260e110b36e27255922139` (시험·제품 한 커밋, 4개 파일)
- 증거(커밋 안 함): worktree `app/.build/drawer-card/` — `baseline.log`, `baseline/`(카드별 PNG 12장), `baseline-run/evidence/dark-layout.png`, `after/{dark,light}-{plain,selected,layout}.png`, `test-full.log`, `app-test.log`, `result-done.log`, `scan.log`, `env.sh`
- push·앱 설치·버전 올리기: 하지 않음

## 변경

| 파일 | 내용 |
|---|---|
| `app/Sources/TodoDrawerView.swift` | P-1: 목록(`stack`)을 위쪽에 붙는 flipped `TodoDrawerList`(NSStackView 하위)로 바꾸고 높이를 `fittingSize`로만 둠(옛 `max(scroll,fitting)` 계산 삭제). P-2: `questionGroups`에 묶음과 선택 여부를 두고 `refreshGroupBorders()`가 선택=`controlAccentColor` 2pt, 평소=`separatorColor` 1pt를 `effectiveAppearance` 아래서 설정. `show` 끝, `viewDidChangeEffectiveAppearance`, `ChatAppearance.didChange`에서 호출. 질문 카드 머리 그림은 그대로. `TodoDrawerCardView.init`에 `setAccessibilitySelected(selected)` |
| `app/Tests/DrawerCardTests.swift` (신규) | AT-DW-01~10. 실제 `TodoDrawerView` + history 모드 컨트롤러(가짜 명부 `alpha`, 임시 `LocalStore`). 실행: `.build/app-tests --drawer-card <출력>` |
| `app/Tests/TestMain.swift` | `--drawer-card` 디스패치 2줄 |
| `app/scripts/test.sh` | `--drawer-card` 실행 줄 추가(기준 폴더가 있으면 `HEJO_DW_BASELINE_DIR`로 AT-DW-08 픽셀 비교) |

금지 목록 준수: 일반 카드 모양·크기·간격·색 값, 수락 시험 기대값, `gate/`·`schemas/`·`hub/`, `docs/spec/current`, `~/.hermes` 변경 없음. 새 설정·저장 값 없음.

## TASK-01 기준본 결과 (제품 미수정, `f85f205`)

최종 시험 파일로 2회 실행, 판정 동일(`baseline.log`).

| AT | 기준본 | 비고 |
|---|---|---|
| 01 | FAIL | 첫 질문 묶음 453pt(자연 127pt) |
| 02 | FAIL | 묶음 테두리 선 사이 453pt |
| 03 | PASS | |
| 04 | FAIL | 묶음 393pt(자연 127pt) |
| 05 | FAIL | 선택해도 테두리 1pt |
| 06 | FAIL | 강조 묶음 0개 |
| 07 | 판정 불가 | 지울 강조 테두리가 없음 |
| 08 | PASS | 기준 PNG 12장 기록 |
| 09 | 판정 불가 | 따라갈 강조 테두리가 없음 |
| 10 | FAIL | 선택된 카드 없음 |

핸드오프 기대(01·02·04 실패, 05·06·10 실패, 03·07·08·09 통과 또는 판정 불가)와 일치한다.

## TASK-02·03 결과 (수정본)

- AT-DW-01~10: 10/10 PASS. AT-DW-08은 기준 PNG 12장과 ≤2/255 일치. 다크·라이트 선택 전후 PNG는 `after/`.
- `bash app/scripts/test.sh`: 종료 0, 기존 시험 전부 통과, `AT-DW SUMMARY 10/10 PASS`.
- root `scripts/test.sh`의 마지막 줄(`result_done_fixture.py … buttons`): 종료 0.
- `python3 scripts/scan_private.py`(Hermes pytest env): 종료 0.
- root `scripts/test.sh` 전체: pytest 873 passed, 1 failed로 `set -e`에 걸려 중단(종료 1). 실패는 `tests/acceptance/test_telegram_remove.py::test_at_htr_02_tracked_sources`이고 `tests/acceptance/HEJO-TIDY.md` 14~16행의 텔레그램 문구 때문이다. 기준본 `f85f205` 임시 worktree에서도 같은 파일이 같은 방식으로 실패해(1 failed, 9 passed) 이 작업과 무관한 기존 실패다. 이 실패 뒤 단계(app 시험, result_done)는 위처럼 따로 실행했다.

## 계획과 달라진 점 · 판단

1. **[가정] 불성립.** `cacheDisplay`는 묶음의 `layer.border`를 그리지 않는다(헤드리스 창에서 묶음 레이어가 루트 레이어에 붙지 않음). 그래서 시험 비트맵은 `cacheDisplay` 위에 각 묶음 `layer.render(in:)`를 겹쳐 만들고(`drawerRep()`), 색·두께는 `layer.borderColor/borderWidth` 값으로도 판정한다.
2. **P-1 재현 조건.** 늘어남은 서랍을 빈 상태로 먼저 레이아웃한 뒤 카드가 들어올 때 나타난다(처음부터 카드로 만들면 안 늘어남). 운영 순서와 같으므로 시험 rig도 빈 상태를 먼저 만든다. 기준본 PNG(`baseline-run/evidence/dark-layout.png`)가 사장 화면의 증상을 재현한다.
3. **기준본의 숨은 결함.** 묶음 테두리 색이 `NSColor.separatorColor.cgColor`를 시스템 모양으로 한 번 풀어 둔 값이라 라이트 창에서도 다크색(흰 12%)이 남았다. 수정본은 창의 `effectiveAppearance`로 풀고 모드 전환 때 다시 설정한다(AT-DW-09 통과).
4. **flipped 목록.** 짧은 목록을 위에 붙이려고 `stack`을 flipped로 했다(문서 보기를 바꾸는 spec 3.1의 예시와 같은 방식). 스크롤 위치 유지가 위 기준으로 바뀌는데 app 시험 전체가 통과했다. 실제 앱에서 긴 목록 스크롤·새 카드 삽입 체감은 설치 뒤 사장 확인이 필요하다.
5. **AT-DW-06.** 시작을 클릭한 질문 카드로 잡고 ↓↑↓를 검증했다(마감 카드가 첫 항목이라 `nil` 시작의 첫 ↓은 마감 카드에 간다). 그 외 AT-DW-07·09는 기준본에서 선택 테두리가 없으면 "판정 불가"로 보고하고 정상 실행에서는 실패로 센다.
6. **시험 환경.** 서명 인증서 `AIpet Local Development`(`HEJO_SIGNING_IDENTITY`), Sparkle 압축 파일은 planner `.build`에서 복사, 시험 python은 `app/.build/drawer-card/env.sh`(hermes-pytest 경로). `~/.hermes/hermes-agent/venv`에는 pytest가 없다.

## 남은 일 · 위험

- 계획 담당 검증 → TASK-04(현재 명세 반영) → 별도 릴리스. 설치 전에는 설치된 앱 화면이 바뀌지 않는다.
- 푸시는 사용자가 푸시 대상 확인 화면에서 승인한다.
- 기존 실패(`test_at_htr_02_tracked_sources`)는 `HEJO-TIDY.md` 문구 정리가 필요해 보이나 이 작업 범위 밖이다.

푸시대상: [{"repository":"/Users/mac-mini-m4-homeserver/paseo-work/.worktrees/hejo-drawer-card-public-20261129","remote":"github","branch":"hejo-drawer-card-public-20261129","commit":"737added1025ba758a260e110b36e27255922139"}]
