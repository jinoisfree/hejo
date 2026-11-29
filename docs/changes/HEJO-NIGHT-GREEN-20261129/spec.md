# HEJO-NIGHT-GREEN: 새벽 작업 결과를 확인하면 아침 시스템 보고가 초록으로 종결

1판 · 2026-11-29 · 위험도 일반(보고 글 제목 표식·답 상태만 바꿈, 원격 쓰기·장부 쓰기 없음) · 연합개발

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 새벽 작업 처리기(`paseo_autofix.py`) | 기본 선반(키트) | 그 공항 team-kit `lib/hermes_team_services/` (실행 원본 한 벌, 운영 저장소 `hermes/`는 `./sync` 사본) | team-kit 개발 | team-kit 갱신 때 교체 |
| 보고 상태 표식(`report_status.py`) | 기본 선반(키트) | 같은 폴더 | team-kit 개발 | 갱신 때 교체 |
| 새벽 작업 상태 | 직원 사물함 | 시스템 보고 담당 직원 홈 `state/paseo-autofix.json`(기존, 새 파일 없음) | 시설 런타임 | 영구 |
| 아침 시스템 보고·결과 보고 글 | hejo 기록장(문이 디스코드로 비춤) | 게이트 기록장(기존) | 시설 런타임(글 고치기만) | 영구 |

점검표 답:
1. 새 칸·새 파일·두 번째 원본 없음. 제목 표식 바꾸기 규칙은 `report_status.py` 한 곳에 두고 `paseo_autofix.py`가 그것을 부른다(복사 없음).
2. 사장 지시 없는 쓰기 없음. 사장이 `확인`·`되돌리기`를 누른 뒤에만 보고 글을 고친다.
3. 갱신은 team-kit 파일 교체. 상태 파일 구조는 바꾸지 않는다(기존 `origin_pending` 표식 재사용).
4. 코드·시험에 개인값 없음. 시험은 임시 홈.
5. hejo 문·앱·디스코드 코드는 고치지 않는다. 디스코드 스레드 이름은 문이 이미 "첫 글 첫 줄"로 맞춘다.

## 1. 현황(2026-11-29 계획 담당 확인, 읽기만)

1. [확인] 사장 캡처: 디스코드 스레드 이름 `*🔴 <시스템 보고 담당> 아침 시스템 보고*`. 스레드 안에서 사장이 결과 보고의 `확인`을 눌렀고 `🟢 … 자동개편 결과 확인 완료 — night-2026-11-29`가 올라왔다. 스레드 이름은 🔴 그대로다.
2. [확인] 실제 상태 파일: `night-2026-11-28`·`night-2026-11-29` 둘 다 `status=confirmed`, `platform=hejo`, `origin_pending` 없음. 즉 11-28 보고도 같은 상태로 빨강에 남아 있다.
3. [확인] 원인 A — 다시 판정하지 않음: 아침 보고 색은 `settle_origin()`만 바꾼다. 이 함수는 `origin_pending`이 있을 때 tick에서 한 번 돈다. `origin_pending`은 결과 보고를 올릴 때(`finish_report`, 보류 보고)만 켜진다. 그때 작업은 `reported`/`held`라 "결정 필요"로 판정돼 빨강 유지, 표식은 지워진다. 그 뒤 `confirm()`·`rollback()`·보류 확인(`request()`의 HELD 갈래)은 `origin_pending`을 다시 켜지 않아 아침 보고는 다시 판정되지 않는다.
4. [확인] 원인 B — hejo에서는 글자 표식을 안 바꿈: `paint_hejo()`는 글 본문을 그대로 두고 버튼·답 상태(`closed`)만 바꾼다. Slack 경로(`report_status.mark`)와 hejo 도구 경로(`report_status.mark_hejo`)는 첫 표식 🔴→🟢를 바꾼다. 디스코드 문은 스레드 이름을 첫 글 첫 줄(`post_title`)로 맞추므로, 본문 표식이 안 바뀌면 이름도 🔴로 남는다. 결과 보고 글(`*🔴 … 새벽 자동 수정 결과*`)도 같은 이유로 🔴 글자가 남는다.
5. [확인] 원인 C — 보류 확인 뒤에도 결정 필요로 셈: `needs_decision()`은 `status=='nothing'`이고 `remaining`이 있으면 참이다. 사장이 보류를 `확인`해 `nothing`+`held_confirmed_ts`가 돼도 결정 필요로 셈한다.
6. [확인] `paseo_autofix.py`는 launchd 작업이 120초마다 실행한다(게이트웨이 밖). `request()`와 `report_status.mark_hejo`는 게이트웨이가 불러 쓴다. 운영 저장소 사본 = 실행 원본(sha256 일치, ops-targets).

## 2. 사장 결정(2026-11-29)

- "이렇게 종결처리된 거면 빨간색이 초록으로 종결처리되어야" — 새벽 작업 결과를 사장이 `확인`(또는 되돌리기)으로 처리하면, 그 결과의 `남는 문제`·`다음 확인` 줄이 있어도 아침 시스템 보고는 🟢 종결이다. (이 결정은 2026-11-05의 "결정할 것이 남지 않을 때만 초록"을 바꾸지 않는다. 사장 확인 자체가 결정이다.)

## 3. 요구·수락 기준

- **REQ-NG-01 확인·되돌리기 뒤 다시 판정.** 새벽 작업(`kind=night`)이 `confirm()` 성공(`confirmed`), `rollback()` 성공(`rolled_back`), 보류 확인(`nothing`+`held_confirmed_ts`)으로 끝나면 `origin_pending`을 켜서 다음 tick에 `settle_origin()`이 같은 아침 보고의 새벽 작업 전체를 다시 판정한다. 실패(`failed`, `rollback_failed`)는 켜도 빨강 유지(기존 판정).
  - AC-NG-01: 결과 보고(`reported`) 뒤 아침 보고는 칠하지 않음 → `확인` 처리 성공 → 다음 tick에 아침 보고 `done` 1회.
  - AC-NG-02: 같은 아침 보고에 새벽 작업 2개, 하나만 확인 → 칠하지 않음. 둘째도 확인 → `done` 1회.
  - AC-NG-03: `되돌리기` 성공 → `done` 1회. 게시 실패(`failed`) → 칠하지 않음.
  - AC-NG-04: 보류(`held`, remaining 있음) → `확인` → 다음 tick에 `done` 1회.
- **REQ-NG-02 결정 판정.** `needs_decision()`은 `nothing`+`held_confirmed_ts`인 작업을 결정 필요로 세지 않는다. `confirmed`·`rolled_back`은 지금처럼 결정 필요 아님. `reported`·`failed`·`held`와 사장 확인 없는 `nothing`+remaining은 지금처럼 결정 필요.
  - AC-NG-05: 기존 시험 `test_morning_report_stays_red_when_a_hold_or_failure_remains`·`…turns_green_only_when…`·`…waits_for_another_running…`·`test_old_results_and_other_kinds_never_repaint…` 그대로 통과.
- **REQ-NG-03 hejo 글 표식도 바꿈.** `paint_hejo()`가 글을 고칠 때 첫 줄 맨 앞 상태 표식을 `report_status.STATES[status]`의 표식으로 바꾼다(`done`·`declined` 🟢, `partial` 🟡, `failed`·`pending` 🔴). 표식 바꾸기 규칙은 `report_status.py`에 순수 함수 하나(예: `retitle(text, state)`)로 두고 `mark_hejo()`와 `paint_hejo()`가 함께 쓴다(기존 `mark_hejo` 동작 동일). 버튼·답 상태 처리는 지금 그대로.
  - AC-NG-06: 본문 `*🔴 X 아침 시스템 보고*\n…` → `done` 칠 → 본문 `*🟢 X 아침 시스템 보고*\n…`(둘째 줄부터 같음), 버튼 없음, 답 상태 `closed`.
  - AC-NG-07: 결과 보고 `*🔴 X 새벽 자동 수정 결과 — key*` → 확인 성공 뒤 `*🟢 …*`.
  - AC-NG-08: 기존 `report_status` 시험(`mark_hejo` 포함) 그대로 통과.
- **REQ-NG-04 이미 확인된 두 보고 바로잡기(1회).** 적용 뒤 서버 상태에서 `night-2026-11-28`·`night-2026-11-29`에 한 번 `origin_pending`을 켜고 결과 보고 글을 `done`으로 다시 칠한다(새 `paint_hejo`). 다음 tick에 두 아침 보고가 🟢가 된다. 다른 작업은 건드리지 않는다.
  - AC-NG-09(서버): 두 아침 보고 첫 줄 🟢, 두 결과 보고 첫 줄 🟢, 다른 글 변화 없음(기록장 읽기로 확인, ops-targets 기록).
- **NFR-NG-01** 원격 git 쓰기·Paseo 보내기·새 글 올리기 없음(글 고치기만). 로그에 본문 없음(기존처럼 종류 이름만).

## 4. 설계

- 책임 자리: 다시 판정 표식은 각 끝맺음 자리(`confirm()`·`rollback()`·`request()` HELD 갈래)에서 `job['origin_pending']=True`를 켠다(night일 때). 판정은 기존 `settle_origin()`/`needs_decision()` 한 곳. 글 표식은 `report_status.retitle()` 한 곳.
- `paint_hejo()`: `text = R_S.retitle(message['text'], status)` 후 기존 `D.edit_message`. `R_S`는 기존처럼 `L.extension('report_status')`로 불러온다.
- tick의 기존 `origin_pending and (thread…) and not held and settle_origin()` 줄을 그대로 쓴다. 새 경로 없음.
- 대안(기각): tick이 끝난 작업 전부를 매번 다시 판정 — 옛 보고를 대량으로 고칠 수 있어 기각. 디스코드 문에서 답 상태로 이름 바꾸기 — 문을 고쳐야 하고 원본(본문 표식)과 이름이 갈라져 기각.
- 기존 경로 판정: `paint_hejo` 본문 유지 → **교체**(표식 바꿈). `mark_hejo`의 인라인 표식 코드 → `retitle()`로 **이동**. 나머지 유지. 공존 경로 없음.

## 5. 운영 적용·롤백

- 적용: [HEJO-APPROVE-RESULT 선례](../HEJO-APPROVE-RESULT-20261128/handoff.md) TASK-02와 같은 순서(사전 sha256 → 보관 → 임시 파일+이름 바꾸기로 2파일 교체 → `hermes-plugin-store --check` → 게이트웨이 재시작 1회(진행 중 턴이 없을 때, `request()`·`mark_hejo` 반영용) → 연결 확인 → REQ-NG-04 1회 바로잡기 → 다음 tick 뒤 확인 → `./sync` → `./airport-check` → 운영 저장소 main `git commit --only`).
- REQ-NG-04 바로잡기는 상태 파일 보관 뒤 `L.locked` 안에서 두 키에만 `origin_pending=True`를 쓰고, `paint(home, job, 'done', '결과 확인')`을 두 작업에 한 번씩 부른다.
- 롤백: 보관 2파일 복원 + 재시작 1회 + 상태 파일 보관본 복원(바로잡기 전이면). 이미 🟢로 고친 글은 되돌리지 않는다(사장 결정과 같은 방향).
- 사장 관측(AT-NG-20): 디스코드 스레드 이름 두 개가 🟢로 바뀜.
