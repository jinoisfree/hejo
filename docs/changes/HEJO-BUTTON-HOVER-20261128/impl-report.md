# HEJO-BUTTON-HOVER 구현 보고 (중간: TASK-01 기준본 결과가 예상과 달라 멈춤)

- 작성: 구현 담당(claude-sonnet-5-5) · 2026-11-28 · 상태: **TASK-01 기준본 확인에서 멈춤, 제품 코드 미수정**
- 공개 worktree: `/Volumes/ServerData/mac-mini-m4-homeserver/paseo-work/.worktrees/hejo-button-hover-public-20261128` (브랜치 `hejo-button-hover-public-20261128`, 시작 `8d623e3326484401921d31bd94a44623fd3066e3`). 착수 때 `git fetch github` 결과 tip이 같음(`HejoButton.swift` 변경 없음). 커밋 없음(변경은 작업 트리에 있음).

## 한 일 (TASK-01 일부)
- `app/Tests/ButtonHoverTests.swift`(새 파일): 포인터 경로 재생기(`BHRig`)와 AT-BH-01~11. `app/Tests/TestMain.swift`에 `--button-hover <출력 폴더>` 입구 한 줄. 아직 `app/scripts/test.sh` 등록은 하지 않음.
  - 재생기: 줄 부모 뷰와 하위 뷰의 모든 `trackingAreas`를 돌며 영역 안팎 전이에 `mouseEntered/mouseExited`(`NSEvent.enterExitEvent`, `locationInWindow`=점)를 `owner`에 보낸다. 헤드리스(화면에 안 올린) 창에서는 `visibleRect`가 창 전체를 돌려줘서(영역이 4개 버튼 모두 310×60) `inVisibleRect` 영역은 조상 bounds로 잘라 계산한다.
  - 기준본 빌드는 `-D HEJO_BH_BASELINE`(제품에 없는 `reduceMotion`·`transitionRunning`을 시험 쪽 빈 껍데기로 대신)로 컴파일. 정착 PNG 기록은 `HEJO_BH_RECORD=<폴더>`, 기준본 대조는 `HEJO_BH_BASELINE_DIR=<폴더>`.
- 기준본(`8d623e3`)에서 실행: 정착 픽셀 PNG 20장 `app/.build/button-hover/baseline/`(aqua·darkAqua × pill·circle × idle·approve·reject·comment·confirm), 결과 `app/.build/button-hover/baseline.log`.

## 기준본 결과 (예상과 비교)
| AT | 기준본 결과 | 예상 | 일치 |
|---|---|---|---|
| AT-BH-01 | FAIL (승인 바탕이 거절 정착 때와 228/255 차, blue 채움 표본 1) | 실패 | ○ |
| AT-BH-02 | FAIL (틈에 있는 동안 blue 채움 표본 10) | 명세에 따로 없음(틈 구간이 있어 실패가 자연스러움) | – |
| AT-BH-03 | FAIL (틈 진입 뒤 tone [blue,neutral,neutral,neutral]) | 실패 | ○ |
| AT-BH-04 | FAIL (파랑−초록 119 > 한도 8) | 실패 | ○ |
| AT-BH-05 | PASS (이 시험은 기준본 PNG 대조만. 기존 AT-HB 시험 기다림 보강은 TASK-02) | 통과 | ○ |
| AT-BH-06·07·08 | FAIL (즉시 전환: 0.05초 표본이 끝값, 한 표본에 100% 변화) | 실패 | ○ |
| AT-BH-09 | PASS | 통과 | ○ |
| **AT-BH-10** | **FAIL** (`canSend==false` 줄에서 거절에 진입하면 tone이 [outline,neutral,neutral,neutral]로 바뀌고 승인 바탕이 228/255 변함) | **통과** | **✕** |
| AT-BH-11 | PASS | (명시 없음) | – |

(각 AT는 설정 4가지를 순서대로 돌다 첫 실패에서 멈추므로 위 숫자는 `light-pill` 설정 기준이다.)

## 멈춘 이유 — AT-BH-10 기준본 불일치
`HejoButton.tone`(기준본 47-51행)의 주된 버튼 규칙 `siblings.contains { $0.hovered && $0 !== self }`는 `isEnabled`를 보지 않는다. 누를 수 없는 줄에서도 거절을 가리키면 가리킨 거절 자체는 neutral로 그대로지만(`hovered && isEnabled` 불충족) **승인은 outline**으로 바뀐다. 그래서 spec 5절 AC-10 "누를 수 없는 버튼은 가리켜도 강조·전환이 없다(지금처럼 tone 변화 없음)"와 AT-BH-10 "모든 표본 픽셀이 진입 전과 같음"의 전제가 기준본에서 이미 성립하지 않는다. spec 4절 새 규칙(줄 영역 안이면 승인 outline)도 그대로 구현하면 누를 수 없는 줄에서 똑같이 승인이 outline이 되어 AT-BH-10을 어긴다.

지시대로 제품은 고치지 않았고 수락 시험 기대값도 바꾸지 않았다. 계획 담당 결정이 필요하다:
- (A) 기준본 동작 유지: 누를 수 없는 줄에서도 줄 영역 안이면 승인 outline(지금과 같음, 깜박임 고침만 적용). 이 경우 AC-10/AT-BH-10을 "가리킨 누를 수 없는 버튼 자신은 neutral 유지, 승인 outline은 기준본과 동일"로 고친다.
- (B) 누를 수 없는 줄은 hover 효과 전부 없음: tone 규칙에 `isEnabled`(줄에 누를 수 있는 버튼이 있을 때만 outline)를 넣어 AT-BH-10 문구대로 만든다. 이것은 hover 깜박임 고침 범위 밖의 화면 동작 변경이다(오프라인 상태 줄의 모양이 달라짐).
- 구현 담당 의견: (B)가 AC-10 문구·사용자 목표(깜박임 제거)와 맞고 코드도 `tone` 한 줄이지만, 모양 변경 금지 조항("최종 모양 변경 금지")과 부딪힐 수 있어 선택을 계획 담당에 맡긴다.

## 아직 안 한 일
- TASK-01 마무리(결정 반영, `app/scripts/test.sh` 등록, 시험 커밋), TASK-02, TASK-03. 사용한 임시 도구: `app/.build/button-hover/build-tests.sh`(커밋 안 함).

## 검증 기록
- `app/.build/button-hover/build-tests.sh .build/app-tests-baseline -D HEJO_BH_BASELINE`: 컴파일 성공(경고만, 기존 소스).
- `HEJO_BH_RECORD=… .build/app-tests-baseline --button-hover …`: 종료 1(기준본 실패 예상 포함), 로그 `app/.build/button-hover/baseline.log`.
- 제품 시험 `bash scripts/test.sh`, `scan_private.py`: 미실행(제품 미수정, 멈춤).
