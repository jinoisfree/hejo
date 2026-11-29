# HEJO-NIGHT-GREEN 수락 시험 명세

명세: [spec.md](../../docs/changes/HEJO-NIGHT-GREEN-20261129/spec.md). 구현 담당이 team-kit `tests/test_paseo_autofix.py`(기존 파일, 기존 `env`·`night_job` 준비 재사용)와 `tests/test_report_status.py`(기존)로 옮기며 기대값을 바꾸지 않는다. 임시 `HERMES_HOME`, 가짜 원격·가짜 Paseo·가짜 칠하기 기록(`env['origin']`)만 쓴다. 실제 상태·기록장을 열지 않는다.

| 시험 | AC | 입력 | 기대값 |
|---|---|---|---|
| AT-NG-01 | AC-NG-01 | 새벽 작업 1개 결과 보고(`reported`, remaining 있음) → tick → `request(…, '확인')` → tick(게시 성공) → tick | 결과 보고 직후 `env['origin']==[]`; 확인 성공 뒤 `env['origin']`에 그 키 `done` 정확히 1개, `origin_pending` 없음 |
| AT-NG-02 | AC-NG-02 | 같은 스레드 새벽 작업 A·B 둘 다 `reported` → A만 확인 → tick → B 확인 → tick | A 확인 뒤 칠함 0, B 확인 뒤 `done` 1 |
| AT-NG-03 | AC-NG-03 | (a) 커밋 있는 `reported` → `되돌리기` 성공 (b) 게시 실패하도록 원격을 막고 `확인` | (a) `done` 1 (b) 칠함 0, 상태 `failed` |
| AT-NG-04 | AC-NG-04 | 보류(`held`, remaining "실패 원인 불명") → `request(…, '확인')` → tick | 상태 `nothing`+`held_confirmed_ts`, `done` 1 |
| AT-NG-05 | AC-NG-05 | 기존 아침 보고 색 시험 4개 | 착수 기준 로그와 같은 결과 |
| AT-NG-06 | AC-NG-06 | `retitle('*🔴 X 아침 시스템 보고*\n둘째 줄', 'done')`, 그리고 hejo 가짜 기록장에서 `paint_hejo(…, 'done')` | `'*🟢 X 아침 시스템 보고*\n둘째 줄'`; 고친 글 버튼 `[]`, 답 상태 `closed`. `partial`→🟡·`asked`/`answered` 기존 규칙, 표식 없는 첫 줄은 표식을 앞에 붙임(`mark_hejo`와 같음) |
| AT-NG-07 | AC-NG-07 | hejo 플랫폼 새벽 작업 확인 성공 | 결과 보고 글 첫 줄 🟢, 아침 보고 글 첫 줄 🟢 |
| AT-NG-08 | AC-NG-08 | 기존 `report_status`·`button_policy`·`night_schedule`·`org_review` 시험 | 착수 기준 로그와 같은 결과 |
| AT-NG-10 | NFR-NG-01 | AT-NG-01~07 실행 중 | 가짜 원격 push 횟수는 기존 확인 경로만큼, 새 글 올리기 0(고치기만), 로그에 본문 없음 |
| AT-NG-20 | AC-NG-09·사장 관측 | 서버 적용·바로잡기 뒤 | 11-28·11-29 아침 보고·결과 보고 첫 줄 🟢(기록장 읽기), 디스코드 스레드 이름 🟢 |
