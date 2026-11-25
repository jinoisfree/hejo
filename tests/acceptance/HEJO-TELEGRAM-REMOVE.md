# HEJO-TELEGRAM-REMOVE 수락 시험 — 1판

- 원본 요구: [spec.md](../../docs/changes/HEJO-TELEGRAM-REMOVE-20261125/spec.md). 상태: 모두 "명세 완료 · 코드 미작성 · 미실행 · 미검토".
- 코드는 구현 담당이 공개판·운영판 worktree에 옮긴다. 자동 시험은 `tests/acceptance/test_telegram_remove.py`(문)와 `app/Tests/`(앱, 기존 `DiscordTests.swift`에 더하거나 새 파일 — `TestMain.swift` 등록)에 둔다. 기대값·합격 기준을 바꾸지 않는다. 바꿔야 한다고 판단되면 멈추고 보고한다.
- 공통 환경: 임시 `HERMES_HOME`, HEJO-DISCORD 수락 시험과 같은 가짜 명부(`default`/`Main`, `alpha`/`Alpha`, `beta`/`Beta`), 실제 Hermes 모듈 import, `gate.tests.support` 러너. 증거 수준은 표시가 없으면 2.
- 기대값 근거: 사장 결정(brainstorm.md), 안내판 계약(`hejo-wire-v1.json`), 기존 서버 오류 계약(`server.py` 605~606행 `invalid_frame`), HEJO-DISCORD 승인 기대값 중 텔레그램과 무관한 부분.

## 문·안내판

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-HTR-01 | 01.AC-01 | 문 등록 뒤 `get_platform_handler_factories('telegram')`, `('discord')` | 텔레그램 0개, 디스코드 1개. `hejo` 플랫폼 등록 1개 |
| AT-HTR-02 | 01.AC-02, 05 | 저장소 추적 파일에서 대소문자 무시 `telegram` 검색(`docs/changes/` 제외. TASK-01·02 시점에는 계획 담당이 TASK-04에서 고칠 `docs/ARCHITECTURE.md`·`docs/spec/current/`도 제외하고, TASK-04 뒤 다시 제외 없이 실행) | 일치 줄이 아래 허용 목록뿐: `gate/buttons.py`의 `platform.telegram.` 번역 키 줄, `gate/tests/test_delivery_parity.py`의 같은 키 줄, `tests/acceptance/HEJO-TELEGRAM-REMOVE.md`·`test_telegram_remove.py`(이 시험 자신), `tests/acceptance/HEJO-SLACK-MOVE.md`·`test_slack_move_gate.py`·`HEJO-DISCORD.md`의 "HEJO-TELEGRAM(-REMOVE)" 이력 주석 줄. 파일 `gate/telegram.py`·`gate/telegram_comments.py`·`app/Sources/TelegramState.swift` 없음 |
| AT-HTR-03 | 01.AC-03 | 홈에 옛 `hejo/telegram.json`(0600, 임의 내용)과 `shared/hejo/telegram/settings.json`·`topics.json`을 미리 둠 → 문 켜기, 앱 짝짓기·연결, 글 1개 왕복, 문 끄기 | 기동·왕복 정상. 두 경로의 파일 목록·바이트·mtime 전후 동일. 문이 `shared/hejo/telegram/`을 새로 만들지 않음(미리 두지 않은 별도 홈에서 실행 시 경로 없음) |
| AT-HTR-04 | 02.AC-01 | `schemas/hejo-wire-v1.json` | `$defs`에 이름이 `telegram`으로 시작하는 정의 0, 파일 어디에도 `"#/$defs/telegram` 참조 0. 공개 main `c22e677`(운영판은 `7617b0d`) 판과 비교해 바뀐 것은 텔레그램 정의 6종과 그 참조 줄 제거뿐(JSON으로 읽어 그 키들만 뺀 기준 판과 같음) |
| AT-HTR-05 | 02.AC-02 | 연결된 앱 소켓에 `{"v":1,"type":T,"id":"x-T"}`(+ `telegram_save`는 `"enabled":true`)를 T = `telegram`·`telegram_pair`·`telegram_unpair`·`telegram_save` 순서로 보냄, 이어서 정상 `ping`류(기존 시험이 쓰는 가장 가벼운 정상 프레임) | 각각 `{"type":"error","code":"invalid_frame","ref":"x-T"}` 1개, 소켓 열린 채로 다음 정상 프레임에 응답. 기록장 불변 |
| AT-HTR-06 | 02.AC-03 | `client.pair(features=["rooms","telegram","discord"])` | 짝짓기·`welcome` 성공, 디스코드 상태 조회 정상 |
| AT-HTR-07 | 04.AC-02 | `gate.journal.RECORD_TYPES` | `{'message','edit','delete','state','room','room_delete'}`(AT-SM-02와 같음) |
| AT-HTR-08 | 01.AC-02 | `gate.adapter` 모듈의 어댑터 클래스 | `claims_external`·`telegram` 속성 없음. `send_typing`·`stop_typing`·기록 후크 동작은 디스코드 시험으로 확인(AT-HTR-10) |

## 앱

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-HTR-20 | 03.AC-01 | `GateClient.features` | `== ["rooms","discord"]` 정확 비교 |
| AT-HTR-21 | 03.AC-02 | 설정 창 생성 | "연결과 동기화" 페이지에 `discordSection`이 붙어 있음. 창 속성·하위 뷰에 텔레그램 구역 없음(타입 `TelegramSettingsSection` 정의 자체가 없어 빌드로 확인), 소스에 `TelegramState` 정의 0, SwiftUI import 0(이 작업이 건드린 파일) |
| AT-HTR-22 | 03.AC-03 | 앱 대역 게이트(기존 파이썬 픽스처)로 연결 → 첫 기록 적재까지 | 앱이 보낸 프레임 종류에 `telegram`으로 시작하는 것 0. `gate/tests/history_baseline.py`는 기록 외 요청 수 0을 확인하도록 갱신 |

## 디스코드 개정(HEJO-DISCORD.md에 그대로 반영)

| ID | 바뀌는 점 |
|---|---|
| AT-HD-01 | 기대에서 "`telegram` 공장 1개 유지"를 "`telegram` 공장 0개"로. 나머지 동일 |
| AT-HD-34 | 삭제(텔레그램↔디스코드 교차 반영 시험. 대상 없음). 표 행은 "삭제 — HEJO-TELEGRAM-REMOVE" 표시로 남긴다 |
| AT-HD-37 | 기대를 원문으로: 덧붙임 줄 `선택: A / B`와 `(이 선택은 hejo 앱에서 눌러 주세요)`(HEJO-IMESSAGE REQ-HI-05.AC-08과 같음) |
| AT-HD-44 | 삭제(`test_telegram.py` 통과 조건). 같은 표시 |
| AT-HD-52 | `["rooms","discord"]` 정확 비교 |
| AT-HD-53 | "디스코드 구역이 '연결과 동기화' 페이지에 있음"(텔레그램 구역과 함께 → 삭제). 안내 문구 조건 동일 |
| 공통 환경 줄 | "HEJO-TELEGRAM 수락 시험과 같은 가짜 명부" → 명부 값을 그대로 적은 문장으로 |
| 관측 보충 줄 | AT-HD-52 보충(TelegramTests 갱신 언급) 삭제 |
| M8 | 삭제 표시 |
| `test_discord.py` | 251행 텔레그램 단언을 0개로, `test_at_hd_34_*` 함수 삭제. 그 외 수정 없음 |

## 기존 시험 정리

| ID | 대상 | 기대 |
|---|---|---|
| AT-HTR-30 | 삭제: `tests/acceptance/test_telegram.py`, `HEJO-TELEGRAM.md`, `app/Tests/TelegramTests.swift`(+`TestMain.swift` 등록), `gate/tests/telegram_settling.py`, `evidence/HEJO-TELEGRAM/`, 운영판은 `gate/tests/test_telegram_comments.py` 추가 | 파일 없음 |
| AT-HTR-31 | `test_slack_move_gate.py` 안내판 해시 | AT-HTR-04를 통과한 새 파일의 sha256으로 갱신, 주석 한 줄 "HEJO-TELEGRAM-REMOVE removed the telegram definitions only". `HEJO-SLACK-MOVE.md` AT-SM-02 해시 이력에 같은 내용 추가 |
| AT-HTR-32 | 전체 | `bash scripts/test.sh`(Hermes 시험 환경) 종료 0, 런타임 Python `scripts/scan_private.py` 종료 0, `bash app/scripts/build.sh` 종료 0. 운영판은 추가로 `install/check_google_compat.py --component hejo --target <트리> --validate-build` 종료 0. 작업 전 기준선에서 이미 실패하던 시험이 있으면 그 목록과 전후 동일함을 기록(HEJO-DISCORD TD-03a-2의 환경 공통 실패 8개) |

## 서버(TASK-03, 증거 3·4)

| ID | AC | 관측 | 기대 |
|---|---|---|---|
| AT-HTR-40 | 07.AC-01 | `gateway_state.json` `platforms`, 설치 링크 6개, 공용 RELEASE, capabilities | `telegram` 없음. `discord`·`hejo`·프로필별 `hejo` 5개·`slack`·`photon` 있음. 링크·RELEASE = 운영판 새 커밋 Q. capabilities 200 |
| AT-HTR-41 | 07.AC-02 | `<HOME>/hejo/telegram.json`, `<HOME>/shared/hejo/telegram/` | 없음. 백업 해시 = 원본 해시 기록 |
| AT-HTR-42 | 07.AC-01 | 재시작 이후 게이트웨이 로그 | 새 ERROR/Traceback 0, 텔레그램 어댑터 연결 줄 0, 디스코드 봇 로그인 줄 있음. 토큰·id 원문이 hejo 로거 줄에 없음 |
| M1 | 07.AC-03 | 사장: 디스코드 방 채널에 직원 앞 글 1개 | hejo 앱과 디스코드에 직원 답이 보임 |
| M2 | 07.AC-03 | 사장: (TASK-04 새 앱 설치 뒤) 설정 → 연결과 동기화 | 텔레그램 구역 없음, 디스코드 구역 있음 |
