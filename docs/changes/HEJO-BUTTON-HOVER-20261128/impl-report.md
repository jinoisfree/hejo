# HEJO-BUTTON-HOVER 구현 보고 (최종, 보완 1회차 이후)

- 작성: 구현 담당(claude-sonnet-5-5) · 2026-11-29 · 상태: TASK-01~03 완료, 커밋함, 푸시 전
- 공개 worktree: `/Volumes/ServerData/mac-mini-m4-homeserver/paseo-work/.worktrees/hejo-button-hover-public-20261128` (브랜치 `hejo-button-hover-public-20261128`, 시작 = `github/main` `8d623e3326484401921d31bd94a44623fd3066e3`, 착수·커밋 직전 `git fetch github` 뒤 tip 동일, `HejoButton.swift` 무변경 확인)
- 커밋(공개 worktree, 모두 `git commit --only`):
  - `24a3fc0` 수락 시험 AT-BH-01~11 + 포인터 경로 재생기 + test.sh 등록
  - `ed58bc2` 시험 보강(AT-BH-10 틈 가리킴, 표본 간격 허용, AT-HB-38 전환 기다림)
  - `789fc0c3` → 전체 `789fc0c88a34e09af1f27753f80ced1d5bb15cab` 제품: `HejoButton.swift` 줄 단위 hover·전환 (D-04 포함)

## 변경
### 제품 `app/Sources/HejoButton.swift` (spec 6절)
- **줄 영역 추적**: 줄(같은 부모의 `usesReplyStyle` 버튼, 2개 이상)의 첫 버튼이 부모 뷰에 영역 하나를 단다(소유자는 별도 `RowTracker: NSResponder`). 버튼 추적 영역은 그대로. 갱신은 각 버튼 `updateTrackingAreas`에서 다시 만들고, 대표 버튼이 빠지면 `viewWillMove(toSuperview:)`에서 제거. 전역 마우스 위치 조회·주기 조회 없음, 입력은 추적 영역 이벤트의 `locationInWindow`.
- **상태**: `hovered`(가리킴) + `rowInside`(줄 영역 안, 줄 전체가 공유). 버튼 `mouseExited`는 위치가 줄 영역 밖일 때만 `rowInside`를 끈다(틈으로 나가면 유지). 줄 영역 enter/exit가 최종 판단.
- **`tone`**(정착 모양, 호출자 계약 유지): 가리킨 누를 수 있는 버튼 → green/blue(기존). 주된 버튼은 `!hovered && rowInside && 줄에 누를 수 있는 버튼 ≥1`이면 outline, 아니면 blue(D-04: 모두 누를 수 없는 줄은 효과 없음, 가리킨 누를 수 없는 주된 버튼은 기존대로 blue). 결과 버튼 규칙 그대로.
- **전환**: 정착 모양 사이를 `Look`(채움·테두리·글자·아이콘·그림자)으로 만들어 premultiplied RGBA로 선형 혼합(smoothstep). 켜짐(목표가 blue/green) 0.15초, 그 밖(채움이 사라지는 쪽) 0.35초. 시간은 `draw`가 시계로 직접 계산, 타이머(1/60초, `.common`)는 `needsDisplay`만 올리고 끝나면 `invalidate`·전환 상태 삭제(AC-11). 도중에 목표가 뒤집히면 지금 보이는 `Look`에서 이어서 시작. 결과 버튼·카운트다운 중·창 없음·`reduceMotion()`이면 전환 없이 즉시(`var reduceMotion`, 기본 `accessibilityDisplayShouldReduceMotion`). hover가 아닌 이유로 tone이 바뀌면(활성 상태, configure) 즉시.
- 옛 경로 정리: `hover(_:)`의 형제 `hovered` 초기화·즉시 다시 그리기와 "형제 hover 중이면 outline" 규칙은 교체(spec 6.2). 5초 취소 `animation` 타이머·`remaining` 그림·색 값·크기·간격은 그대로.
- 시험 보조로 `transitionRunning`(읽기 전용)·`transitionClock` 노출.

### 시험
- `app/Tests/ButtonHoverTests.swift`(신규) + `TestMain.swift` `--button-hover` 입구 + `app/scripts/test.sh` 끝에 등록. 기준본 PNG가 있으면(`.build/button-hover/baseline/`) AT-BH-05에서 정착 픽셀을 대조.
- **기존 시험 수정 줄(기다림만)**: `app/Tests/ButtonsTests.swift` AT-HB-38 `capture(_:)` 맨 앞에 `RunLoop.current.run(until:Date(timeIntervalSinceNow:0.5))` 한 줄과 주석 한 줄. 기대값은 안 바꿈.
- 시험 방법 상세(수락 시험 기대값 변경 아님): ① 헤드리스 창에서 `visibleRect`가 창 전체를 돌려줘 재생기가 `inVisibleRect` 영역을 조상 bounds로 잘라 쓴다. ② 정착 시각은 "마지막 미정착 표본 ~ 첫 정착 표본" 구간이 범위와 겹치면 합격(런루프 표본 간격이 1/60초보다 거침, 부하 때 0.1초까지 관측). 정착 비교 영역은 버튼 틀에서 좌우 5pt를 뺀 안쪽(이웃의 사라지는 그림자 겹침 제외). ③ "0.05초/0.10초 표본이 중간값"은 정해진 구간(켜짐 0.04~0.12초, 꺼짐 0.07~0.25초)의 모든 표본이 양 끝과 8/255 넘게 다르고 그런 표본이 1개 이상으로 판정(smoothstep 시작이 완만해 0.03초 이전은 8/255 미만일 수 있음). ④ AT-BH-08 연속 표본 차는 1/60초 간격 대비 표본 간격 비율로 환산해 25% 판정. ⑤ AT-BH-03은 틈 진입 직후 꺼짐 전환(blue→outline, 0.35초) 동안의 표본을 세지 않고, 정착(0.5초) 뒤 거절로 들어갈 때부터 blue 채움 표본을 센다(진입 때 blue에서 outline으로 가는 전환은 정상).
- AT-BH-11: `draw` 호출 횟수는 `FileChip`이 final이라 하위 클래스 계측이 불가해, 정착 뒤 `needsDisplay=false`로 지우고 1초 뒤 `needsDisplay`·`transitionRunning`이 모두 꺼져 있는지로 판정. 정리 코드는 `HejoButton.finishTransition(redraw:)`(타이머 `invalidate`·`transition=nil`), 호출은 타이머 마지막 틱·`viewDidMoveToWindow`(window nil)·즉시 정착 경로.

## 기준본 결과 (재실행 안 함, 기록)
- `app/.build/button-hover/baseline.log`(2판 기대와 일치): AT-BH-01·02·03·04·06·07·08·10 실패, 05·09·11 통과. 정착 PNG 20장 `app/.build/button-hover/baseline/`.
- AT-BH-10에 '틈 가리킴' 입력을 더한 뒤 기준본 재실행: `app/.build/button-hover/baseline-at10.log` — `light-pill: disabled row changed at (94.0, 21.0) (228/255, [outline, neutral, neutral, neutral])` 실패(기대값, GAP-BH-01).

## 변경 후 결과
- `.build/app-tests --button-hover`: AT-BH-01~11 전부 PASS(4설정: 라이트·다크 × 알약·동그라미). AT-BH-05는 기준본 PNG와 정착 픽셀 ≤2/255로 대조해 PASS. 로그 `app/.build/button-hover/new-run.log`, 전체 앱 시험 중 로그 `app-test.log`.
- 표본 연속 PNG(알약·다크): `app/.build/button-hover/frames/AT-BH-01-dark-pill-*.png`(9장), `AT-BH-06-dark-pill-*`(11장), `AT-BH-07-dark-pill-*`(28장 내외, 실행마다 표본 수가 다름).
- 대표 정착 관측(참고, 부하에 따라 달라짐): 켜짐 정착 0.10~0.20초 구간, 꺼짐 0.27~0.40초 구간 안.

## TASK-03 (AT-BH-12) 전체 회귀
환경 메모: 이 셸의 `TMPDIR`가 길어 gate 시험 `AF_UNIX path too long`(기준본에서도 동일)이 나서 `USER=u LOGNAME=u TMPDIR=/tmp/h`로 짧게 줬다. `HEJO_PYTHON`=Hermes 시험 venv(`…/9cbdaddabb27b1ce/test-environment/gen-a842…/venv/bin/python`), `PYTHONPATH`=`…/environments/8d034a58…/workspace`.
- `pytest gate/tests tests/acceptance`: 6 failed, 708 passed. 실패 6개(`test_delivery_parity::test_native_labels_outcome_and_repeat_are_idempotent`, `test_gateway_progress::test_real_gateway_progress`, `test_gate_delivery::test_at_hf_22`, `test_gate_foundation::test_at_hf_08[True]`, `test_slack_move_gate::test_at_sm_10_11_12_actual_gateway_scheduler`, `test_telegram_remove::test_at_htr_02_tracked_sources`)는 기준본 `8d623e3`(worktree `hejo-release-0.2.11`, 변경 없음)에서도 같은 6개로 똑같이 실패 — 이 변경이 만든 실패 0(gate는 건드리지 않음). 결과 `/tmp/pytest-*.txt`.
- `python -m gate.tests.gateway_delivery`: `ModuleNotFoundError: yaml`로 실패, 기준본도 동일(환경).
- `bash scripts/test.sh`는 위 pytest 실패 때문에 `set -e`로 앱 시험 전에 멈추므로, 뒤 단계를 같은 환경에서 나눠 실행했다: `bash app/scripts/test.sh` 종료 0(전체: 본 시험·fixture·wait-jitter·AT-BH 포함), `app/Tests/result_done_fixture.py app/.build/app-tests buttons`: AT-HB-31/32/33/33b/33c/34/35/36/37/38 PASS, RESULT_DONE_WIRE_PASS, 종료 0. 참고: 첫 실행에서 wait-jitter가 "wheel target window is unavailable"로 한 번 실패했으나(백그라운드 실행, 화면 세션 문제로 보임) 같은 바이너리를 앞에서 다시 돌리면 통과했고 기준본 바이너리도 같은 명령에서 통과해 이 변경과 무관. AT-BH-07은 표본 구간 설계 보정 전 한 번 간헐 실패했고(0.03초 표본), 구간 보정 뒤 5회 연속·전체 실행 통과.
- `python3 scripts/scan_private.py`(Hermes 런타임 venv `…/f7d4a96e48d052af/environments/e84c…/venv/bin/python`): 종료 0, `app/.build/button-hover/scan.log`. (시스템 `python3`는 `scan_error`라 venv 사용.)

## 하지 않은 것 / 범위 확인
- 금지 사항 준수: 수락 시험 기대값 변경 없음, 색·크기·간격·최종 모양 변경 없음, 전역 마우스 위치 주기 조회 없음, `gate/`·`schemas/`·`hub/`·`docs/spec/current`·`~/.hermes` 무변경, 앱 설치·버전 올림·git push 없음.
- 사람 확인(증거 3)은 다음 릴리스 설치 뒤 사용자 몫.
- 남음: 계획 담당 2회차 검토, TASK-04 현재 명세 반영, 별도 릴리스(빌드·설치).
- 푸시 대상(승인 대기): 저장소 `/Volumes/ServerData/mac-mini-m4-homeserver/paseo-work/.worktrees/hejo-button-hover-public-20261128`, 원격 `github`, 브랜치 `main`(공개 `github/main` `8d623e3` 위 fast-forward), 커밋 `789fc0c88a34e09af1f27753f80ced1d5bb15cab`. 푸시는 사용자 승인 뒤 플러그인이 한다.
