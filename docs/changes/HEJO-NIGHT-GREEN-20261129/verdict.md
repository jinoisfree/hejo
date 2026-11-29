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

---

# HEJO-NIGHT-GREEN 판정 2 (TASK-02 검토)

2026-11-29 · 검토 대상: 운영 저장소 main `ee4ab72ba4484764a8bd7fefcfcf012fb67acf7f`(= `0defd418` ff + ops-targets 적용 결과) · 조건: 교차 모델

**판정: 부분 완료(구현·서버 적용 완료, 푸시 승인·사장 관측 대기)**

## 확인한 것(검토자가 직접)
- main 이력: `afac3964` → `0defd418` → `ee4ab72b`. `0defd418..ee4ab72b`는 ops-targets 1파일뿐(코드는 TASK-01 검토본 그대로).
- 실행 원본 sha256 = main 사본: `paseo_autofix.py` `3661347f0ef7962a…`, `report_status.py` `3fa1965e91b93714…`.
- 실제 상태(읽기): 11-27·11-28·11-29 모두 `confirmed`, `origin_pending` 없음.
- 기록장 직접 읽기(`read-ledger.py`, 읽기 전용): 11-28·11-29 아침 보고·결과 보고 4글 첫 줄 🟢, 버튼 없음, `closed`, 스레드 글 수 4·4(새 글 없음). AC-NG-09 충족.
- 원격: `origin/main` = `c0f142df`(조상) → `ee4ab72b` 미푸시.
- 바로잡기 스크립트는 판정 1 지적대로 보관을 잠금 안으로 옮긴 판으로 실행(ops-targets 기록).

## 설계 적합성(4.2)
판정 1과 같음(적합). 적용 경로는 spec 5절과 같고, cherry-pick 대신 같은 결과의 ff 병합은 차이 없음.

## 범위 밖 관찰
- `night-2026-11-27` 아침 보고는 🔴·`asked`로 남아 있다(이 작업은 사장이 지목한 11-28·11-29만 바로잡음). 새 코드는 앞으로의 확인에만 적용되므로 11-27(및 더 이전) 보고는 그대로다. 사장이 원하면 같은 스크립트에 키만 넣어 별도 지시로 바로잡는다.

## 남은 일
1. 운영 저장소 `origin/main` ← `ee4ab72b` 푸시 승인.
2. AT-NG-20 사장 관측: 디스코드 11-28·11-29 스레드 이름이 🟢.
3. 판정 뒤 `~/Library/Application Support/hejo-backups/night-green/` 보관 폴더 삭제(관측 확인 전까지 롤백용으로 유지).
