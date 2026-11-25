# 계획 검증 기록 — HEJO-DISCORD TASK-03a (작업 ca0a8db5)

대상 계획: [handoff-task03.md](../HEJO-DISCORD-20261124/handoff-task03.md) 1판(main `09c0c42`), 수락 시험 AT-HD-60~64.

## 1회차 (2026-11-25) — BLOCKED, planHash `1a1734288f7ab82766682ae7e421c2896b74fc71ed09c9452c95a658a11e7445`

| ID | 등급 | 지적 | 처분 | 이유·근거 | 반영 |
|---|---|---|---|---|---|
| PR-01 | 차단 | 03a가 허용한 운영 홈 `--check`가 운영 잠금을 만들고 배타 잠금을 잡는다 | **수용** | 직접 확인: `632d090:install/hejo-install` 837행 `run`이 `--check`일 때도 853행 `check_google_compat.deployment_guard(home)` 안에서 실행된다. `install/check_google_compat.py` 659~676행은 `owner/.app-connect.lock`을 만들고(`mkdir`·`O_CREAT`) `LOCK_EX`를 잡는다. 이 잠금은 금고 쓰기 잠금이기도 하다. 그래서 03a의 "운영 쓰기 없음"과 맞지 않는다. | handoff 9(7)을 소스 판독만으로 바꿨다. 금지 절에 "hejo-install 실행(--check 포함, 운영 홈 대상)"을 넣었다. AT-HD-64에 03b에서만 한다는 조건을 넣었다. |
| PR-02 | 차단 | 검사에서 P를 참조한 뒤 마지막에 P를 커밋하는 순서가 잘못됐다 | **수용** | 1판의 (3)~(5)는 P를 쓰는데 커밋은 (9)에 있었다. `hejo-release`는 `git rev-parse HEAD`로 RELEASE를 적는다(`632d090:install/hejo-release` 20행). 그래서 커밋 전에 조립하면 RELEASE가 632d090이나 중간 커밋이 되고, 미커밋 수정이 조립본에 섞인다. | handoff 4·9에 (2b)를 넣었다. 허용된 수정까지 커밋한 깨끗한 트리에서 P를 확정하고 (3)~(6)을 같은 P로 실행한다. 시험 중 수정이 필요하면 멈춘다. (9)는 추가 커밋 금지로 바꿨다. 수락 시험 절 머리에 같은 P, 깨끗한 트리, 해시 기록을 명시했다. |
| PR-03 | 권고 | 최종 실물 확인 인계에 M6b를 명시해야 한다 | **수용** | spec REQ-HD-09.AC-03이 M1~M10과 M6b를 요구한다. 1판 6절에는 M1~M10만 있었다. | handoff 6절을 "M1~M10과 M6b(실물 확인 절 전체)"로 바꿨다. tasks.md TASK-03b와 AT-HD-64는 이미 M6b를 포함한다. |

반박·보류: 없음. 요구·수락 기준 변경 없음(절차·조건 보강만). 2판을 다시 검증받는다.

## 2회차 (2026-11-25) — APPROVED, planHash `c264f1fcb77588e006eee2d0821ef5da41e56e4f548ca403606f32a1f324a185`

| ID | 등급 | 지적 | 처분 | 이유·근거 | 반영 |
|---|---|---|---|---|---|
| PR-04 | 권고 | "커밋은 (2b) 하나"가 앞선 cherry-pick 커밋까지 막는 것처럼 읽힌다 | **수용**(문구만) | 9(2)의 cherry-pick 두 번은 커밋을 만든다. 금지하려던 것은 P 확정 뒤의 추가 커밋뿐이다. 절차의 뜻은 바뀌지 않는다. | handoff 9(9)를 "(2b)에서 최종 P를 기록한 뒤 추가 커밋을 만들지 않는다(cherry-pick 커밋과 (2b) 정리 커밋은 P 이전이라 허용)"로 고쳤다. |

계획 유지(뜻 변경 없음). 반박·보류 없음.
