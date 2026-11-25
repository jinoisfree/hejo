# HEJO-TELEGRAM-REMOVE 계획 검증 기록

## 1회차 (2026-11-25) — BLOCKED

- 대상: 계획 1판(커밋 `f0d3aa6`), planHash `c1c1dadc42c3d3aa526ec48d4890b4915ade8e25b72fbb8b9750f733fd919b2d`.
- 판정: BLOCKED(차단 5, 권고 1). 6건 모두 수용하고 2판으로 고쳤다. 반박·보류 없음.

| ID | 등급 | 처리 | 근거 확인 | 고친 곳 |
|---|---|---|---|---|
| PR-01 | 차단 | 수용 | [확인] 두 기준판 `gate/server.py` 600~604행이 등록 안 된 종류를 스키마 검사 전에 `FrameError("unexpected_frame", ref)`로 거절(주석 "Removed feature frames are unknown"), 692~695행에서 오류 뒤 `continue`. 1판의 `invalid_frame`은 내 실측 오류였다 | spec REQ-02 본문·AC-02, design 1절, AT-HTR-05(네 ref 확인 + 같은 연결 `discord` 조회 → `discord_status`), 수락 시험 근거 줄, handoff 2번 |
| PR-02 | 차단 | 수용 | [확인] AT-HTR-02 허용 목록에 `test_discord.py`가 없는데 251행 개정 지시가 `telegram` 단언을 남겼다 | 부재 단언을 AT-HTR-01(`test_telegram_remove.py`)로 일원화. `test_discord.py` 251행은 `assert len(factory)==1`. AT-HD-01 개정은 텔레그램 문장 삭제. AT-HTR-02를 "리터럴 `HEJO-TELEGRAM-REMOVE`·`HEJO-TELEGRAM`·`platform.telegram.` 제거 후 0"으로 기계 판정 가능하게 바꾸고, 해시 주석 문구도 그 규칙에 맞춤 |
| PR-03 | 차단 | 수용 | 1판 관측값(목록·바이트·mtime)은 읽기만 하는 구현을 못 잡는다 | AT-HTR-03에 `sys.addaudithook` 기반 열기·목록·상태 조회 이벤트 0건(훅 동작 증명 포함) 추가, 변경 0·생성 0은 유지. spec REQ-01.AC-03 문구 맞춤 |
| PR-04 | 차단 | 수용 | [확인] REQ-07.AC-04에 시험이 없었고 백업 삭제가 M2 전이었다. Hermes `config get/set/unset` 존재(`hermes_cli/config.py` 4008~4010행) | AT-HTR-43(운영 전 임시 `HERMES_HOME` 리허설: 경로별 해시·권한·`config get` 복원, 불일치면 운영 시작 금지), AT-HTR-44(운영 롤백 시 확인), AT-HTR-45(백업 삭제는 M1·M2 뒤, TASK-04로 이동). design 4절 단계 0·1·10·[롤백]을 `config unset`으로. 릴리스 되돌리기 리허설을 따로 두지 않는 이유(현재 운영본을 설치한 같은 경로) 기록 |
| PR-05 | 차단 | 수용 | 1판은 "종료 0"과 "기준선 실패 기록"이 충돌하고 운영판 앱 실행 불가를 재량으로 남겼다 | AT-HTR-32를 (a) 필수 통과 목록 (b) 개인값 검사 (c) 실패 노드 ID ⊆ 기준선, 허용 조건 명시 (d) 운영판 Google 호환·조립 (e) 운영판 앱 기준선 실패 시 AT-HTR-20~22 "미검증(릴리스에 app/ 없음)"·소스 검사만 필수로 바꿈. `history_baseline.py`는 수동 측정 스크립트(`app/Tests/HistoryBaseline.sh`)라 import만 필수. handoff 7·9(2)·10번, spec REQ-06.AC-01 맞춤 |
| PR-06 | 권고 | 수용 | [확인] AT-HTR-10 없음. 공개판 HEJO-DISCORD.md에 AT-HD-43(`send_typing`)·AT-HD-31(발신·`sent.jsonl`) 있음 | AT-HTR-08이 AT-HD-43·AT-HD-31을 인용 |

- 2판 문서: spec.md·design.md 2판, tasks.md 2판, handoff.md 0번 2판 표시, `tests/acceptance/HEJO-TELEGRAM-REMOVE.md` 2판.

## 2회차 (2026-11-25) — BLOCKED

- 대상: 계획 2판(커밋 `e7853bc`), planHash `506bbd5f65de5a3764aaafc084c95bd74f3399dec1039ed3756fb6e6e29738de`.
- 판정: BLOCKED(차단 2, 권고 1). 3건 모두 수용, 3판으로 고침. 반박·보류 없음.

| ID | 등급 | 처리 | 근거 확인 | 고친 곳 |
|---|---|---|---|---|
| R2-01 | 차단 | 수용 | [확인] 공개 `app/Sources/GateClient.swift` 247행이 `welcome`마다 `telegram.query()`와 `discord.query()`를 둘 다 호출, `DiscordState.swift` 61행 `query()` = `discord` 요청. 2판의 "기록 외 요청 0"은 디스코드 조회까지 없애라는 뜻이 되어 REQ-04 무회귀와 충돌 | AT-HTR-22를 텔레그램 0 + 디스코드 조회 연결당 정확히 1(관측은 기록 적재 완료까지)로 분리, `history_baseline.py` 대역은 `discord`만 응답·단언. design 1·2절, spec REQ-03 본문·AC-03, handoff 2번 |
| R2-02 | 차단 | 수용 | [확인] 공개 `scripts/test.sh`는 `set -eu`로 pytest 뒤 다른 검사를 잇는다. 2판 (c)는 실패 집합만 비교해 수집 오류·중단에서 빈 집합이 참이 된다 | AT-HTR-32 (c)를 pytest 별도 실행(`--junitxml`, 기준선·변경 후)과 (c1) 완료 조건(종료 0·1만, junit errors 0, 수집 > 0) (c2) 수집 노드 = 기준선 − 허용 삭제 + 새 노드 (c3) 실패 ⊆ 기준선 (c4) 새 건너뜀 0으로 바꾸고, gateway_delivery·앱 시험은 각각 따로 종료 코드 기록 |
| R2-03 | 권고 | 수용 | [확인] design 2절 표에 `invalid_frame`이 남음 | `unexpected_frame`(ref 일치, 연결 유지)로 통일 |

## 3회차 (2026-11-25) — APPROVED

- 대상: 계획 3판(커밋 `cd3428b`), planHash `784836e5c3d48cefe3eb1d033c6966f82cb2910601cf872246368d70ed033429`.
- 판정: APPROVED, 지적 0. 계획은 3판 그대로 유지한다(교차 모델 사전 검토 통과 — G3 충족).
