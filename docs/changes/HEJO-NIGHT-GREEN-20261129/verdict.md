# HEJO-NIGHT-GREEN 판정 1 (TASK-01 검토)

2026-11-29 · 검토 대상: 운영 저장소 브랜치 `hermes-hejo-jino-night-green-20261129` 커밋 `0defd418f7be01da7e203f391809e79dd216d160`(기준 `afac3964`) · 조건: 교차 모델(구현 Sonnet 5.5, 검토 Opus 5.5)

**판정: 부분 완료** — TASK-01 합격, TASK-02(서버 적용·1회 바로잡기)와 사장 관측 AT-NG-20 남음.

## 확인한 것(검토자가 직접)
- 변경 파일 5개(`paseo_autofix.py`, `report_status.py`, 시험 2파일, ops-targets)만 커밋됨. 금지 경로 변경 없음.
- REQ-NG-01: `judge_origin_again()` 한 곳에서 night일 때만 `origin_pending`. 호출 = 결과 보고 2곳(기존 동작 이동), `confirm()` 성공, `rollback()` 성공(`persist_job` 앞으로 옮겨 저장됨), `request()` 보류 확인, tick의 보류 확인 합치기. 실패(`failed`·`rollback_failed`)는 켜지 않음 — `rollback_failed`는 `NEEDS_DECISION`에 없어 켜면 거짓 🟢가 되므로 맞는 판단.
- REQ-NG-02: `needs_decision`이 `held_confirmed_ts` 있는 `nothing`을 제외. 확인 없는 leftover는 그대로 결정 필요.
- REQ-NG-03: `report_status.retitle()` 한 곳, `mark_hejo`·`paint_hejo`가 공유. 기존 인라인 코드 제거(공존 경로 없음).
- 재실행: 지정 범위 시험 `-k "night or hejo or retitle or hold or morning"` 30 passed(exit 0, `/tmp/ng-review.log`). 구현 보고의 5파일 기준 268 → 변경 후 281 passed·1 skipped, 새 시험이 옛 코드에서 실패함(13 failed)을 로그로 확인.
- 바로잡기 연습 `rehearse.log`: 대상 2작업 결과·아침 보고 🟢, 비대상 유지, 보관본 = 사전 상태.
- 실행 원본 sha256은 지금도 기준과 같음(`d09e7d0c…`, `4d62083a…`).

## 설계 적합성(4.2)
- 칸·원본: 새 칸·새 파일 없음, 표식 규칙 한 원본. 적합.
- 경계: hejo 문·디스코드·본체 미변경. 적합.
- 덧대기: 판정 경로는 기존 `settle_origin` 재사용, 새 경로 없음. 적합.

## 남은 지적(경미)
- `correct-origin.py`가 상태 파일 보관을 잠금 밖에서 한다. TASK-02에서는 보관을 잠금 안으로 옮기거나 autofix launchd 실행 사이에 돌린다.
- 별도 `impl-report.md` 없이 호스트 보고·ops-targets로 대신함. 일반 위험 작은 작업이라 수용.
- team-kit 전체 11건 실패·`test_hejo_parity` 오류는 기준 코드와 같은 식별자(환경·기존 문제)로 이 작업 원인 아님.

## 남은 작업
TASK-02: spec 5절대로 서버 적용, 재시작 1회, 1회 바로잡기, 기록장 확인, `./sync`, `./airport-check`, 운영 저장소 main 커밋. 그 뒤 AT-NG-20 사장 관측.
