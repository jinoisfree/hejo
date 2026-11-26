# HEJO-CARD-DONE 판정 보고

## 1회 — TASK-01 미완료(보류 보고 확인), 원인: 환경·배치 차이

- 검토 대상: [impl-report.md](impl-report.md)(보류), 호스트 배정 worktree `role-workflow/53-17c39527` HEAD `a1a7d4c601f801c8dd6705aa9e88085d56caf88d`(추적 변경 없음, 플러그인 수집 증거와 일치), 기준 시험 로그 `<배정 worktree>/.build/card-done/`.
- 조건: 교차 모델(계획 Claude, 구현 Codex).

### 직접 확인
| 항목 | 결과 |
|---|---|
| 공개 착수 tip | `git fetch github` 뒤 `github/main` = `018036cbf24678ea3a29f826926531e8ab4d370b`. 보고와 같음 |
| 배정 브랜치와 공개 이력 | 공통 조상 없음(보고와 같음). 배정 브랜치는 개발 `main`에서 갈라져 기록 모드·영수증·`gate/history_queries.py`가 없다 |
| 기준본 실행본 | `.build/card-done/public-baseline` detached = `018036c` |
| AT-CD-11(a) | `baseline-at11a.log`: 1 passed |
| AT-CD-11(b) | `baseline-at11b.log`: `AT-CD-11b PASS` |
| AT-CD-14 Python 기준 | `baseline-gate-short.log`: 592 passed, 2 failed(`test_at_hf_08[True]`, `test_at_hf_27_install_twice_and_check`) = 착수 커밋 실패 목록으로 인정 |
| 제품·묶음 N 시험 | 없음(미실행) |

### 설계 적합성(4.2)
설계는 공개판(`github/main`) 코드를 기준으로 했고, 그 기준은 맞다. 인계서 9절 1항도 공개 tip에서 worktree를 만들라고 했다. 그런데 호스트가 개발 `main`에서 갈라진 worktree를 배정하면서 "이 폴더에서만 변경"이라고 지시해 두 지시가 충돌했다. 구현 담당이 멈춘 것은 규칙상 올바른 판단이다. 요구·설계·수락 시험에는 결함이 없다.

### 원인 분류와 조치
- 원인: 환경·배치 차이(10-planning 7절). 요구·설계·시험 오류가 아니다.
- 조치: 공개 구현 worktree를 **배정 폴더 안**에 둔다. 두 지시를 모두 만족한다. 경로 `<배정 worktree>/.build/card-done/public`, 브랜치 `hejo-card-done-public-20261126`, 시작점은 착수 시 `github/main` tip이다. 제품·시험 커밋은 이 브랜치에만 만든다. 배정 브랜치 `role-workflow/53-17c39527`에는 제품 커밋을 하지 않는다.
- 이미 확보한 기준본 기록(AT-CD-11 a·b, AT-CD-14 실패 목록, 묶음 N 빌드 불가 진단)은 tip이 `018036c` 그대로면 다시 쓴다.
- 판정: **미완료**(제품 미구현). 다음은 보완 plan이다.
