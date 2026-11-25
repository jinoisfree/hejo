# HEJO-TELEGRAM-REMOVE 설계 — 3판 (계획 검증 2회차 반영)

칸: 새 칸 없음. 근간 [ARCHITECTURE.md](../../ARCHITECTURE.md)의 기존 칸(문·관제 화면·안내판·사장 금고·공용 창고·사장 지시서)에서 텔레그램 항목을 지운다. 쓰기 주체·수명은 그대로다. 변경 성격: 의미 변경(기능 제거). 비교 방법: 디스코드·기존 시험 무회귀 + 제거 검사.

## 1. 실측 (2026-11-25, 읽기만)

- [확인] 세 줄: 공개 main `c22e677`(디스코드 포함, 텔레그램 댓글 없음), 운영판 `7617b0d`(브랜치 `hejo-discord-ops-c2-20261125`, 서버 공용 릴리스 `<공용 릴리스 폴더>/7617b0d76dd3-discord-follow`, 기록 전송·Google 호환 설치·디스코드·텔레그램 댓글 포함), 개발 main(계획 문서용, 두 줄과 조상 공유 없음).
- [확인] 서버 `gateway_state.json` `platforms` = slack, photon, hejo, telegram, discord, 프로필별 hejo 5개. `config.yaml`(기본·프로필)에 텔레그램 절 없음 → 텔레그램은 `.env` 토큰으로 켜져 있다(Hermes `gateway/config_env.py` 512행 `_Cred(Platform.TELEGRAM, ("TELEGRAM_BOT_TOKEN",)…)`).
- [확인] Hermes는 `platforms.<x>.enabled: false`가 환경 변수 자격보다 우선한다(`gateway/config_env.py` 62~74행 경고 문구 "explicitly disabled … wins over env creds"). `hermes config set` 명령이 있다(`hermes_cli/config.py` 4008행). → `.env`를 열지 않고 끌 수 있다.
- [확인] hejo 텔레그램 저장 자료: `<HOME>/hejo/telegram.json`(금고, 짝·댓글 연결), `<HOME>/shared/hejo/telegram/`(`settings.json`·`topics.json`·`sent.jsonl`·`.auth.lock`). 쓰는 곳은 `gate/telegram.py` 64·83·103행, `gate/telegram_comments.py` 1240·1250행뿐.
- [확인] `<HOME>/telegram_update_receipts_*.json`은 hejo 코드가 쓰지 않는다(문 전체 검색 0) → Hermes 소유, 범위 밖.
- [확인] `gate/discord.py`는 텔레그램을 import하지 않는다(공개 main import 목록). 문·앱의 텔레그램 연결점(공개 main):
  - 문: `gate/__init__.py` 30~31행(공장 등록), `gate/adapter.py` 51·123~124·137~138·153(`claims_external`)·180~181·221~222·811~812·839~842행, `gate/server.py` 479~480행(프레임 넘기기), `gate/rooms.py` 53행(`bridge` 알림).
  - 앱: `app/Sources/TelegramState.swift`, `SettingsPages.swift` 42~(구역), `PetSettingsWindow.swift` 7·114행, `AppDelegate.swift` 77·345·370행, `ConversationController.swift` 417행, `GateClient.swift` 24~25·101·137·193~195행.
  - 안내판: `schemas/hejo-wire-v1.json` 정의 `telegram`·`telegram_pair`·`telegram_unpair`·`telegram_save`·`telegram_status`·`telegram_code`와 그 `$ref` 82~94행 부근.
  - 시험: `tests/acceptance/test_telegram.py`·`HEJO-TELEGRAM.md`, `app/Tests/TelegramTests.swift`(+`TestMain.swift` 등록), `gate/tests/telegram_settling.py`, `gate/tests/history_baseline.py` 90~97행(기록 외 요청을 텔레그램 조회로 가정 — 실제로는 텔레그램·디스코드 조회 둘), `test_discord.py` 251·671~689행, `test_slack_move_gate.py` 60~63행(안내판 해시 고정), 앱 대역 파이썬 픽스처들(`*_fixture.py`, `hejo_reconnect.py`, `hejo_smooth_regression.py`)의 `telegram` 프레임 응답.
  - 증거·문서: `evidence/HEJO-TELEGRAM/TASK-07.md`, `tests/acceptance/HEJO-DISCORD.md`·`HEJO-SLACK-MOVE.md`의 텔레그램 언급.
- [확인] 운영판에만 더 있는 것: `gate/telegram_comments.py`, `gate/tests/test_telegram_comments.py`, `gate/README.md` 104~125행 "Telegram 공용 댓글", `adapter.py` 댓글 연결(공개 main 대비 +17행), `app/Tests/google_connection_fixture.py`, `README.md` 40행(설치 안내의 텔레그램 단계).
- [확인] 안내판 `hello.features`는 자유 문자열 배열(297~303행) → 옛 앱의 `telegram` 기능 이름은 연결을 막지 않는다. 등록 안 된 종류의 프레임은 스키마 검사보다 먼저 `FrameError("unexpected_frame", ref)`(server.py 600~604행, 주석 "Removed feature frames are unknown") → 오류 프레임 뒤 `continue`(연결 유지, 692~695행). 계획 검증 PR-01로 정정(1판의 `invalid_frame`은 오류).
- [확인] 개발 main 작업 폴더의 커밋 안 된 `gate/telegram_comments.py`·`gate/tests/test_telegram_comments.py`·`gate/telegram.py`는 운영판 `7617b0d`의 같은 파일과 바이트 동일(diff 0행) → 되돌려도 유일본이 사라지지 않는다. `gate/adapter.py`·`gate/README.md`는 같은 댓글 작업의 개발 main 쪽 덧붙임이다.

## 2. 변경 후 흐름과 판정

변경 뒤 바깥 메신저 문은 디스코드 하나다. 문 등록은 `discord` 처리기와 `hejo` 플랫폼만 한다. 앱은 디스코드 구역만 그린다.

| 대상 | 판정 | 근거·방법 |
|---|---|---|
| `gate/telegram.py`, `gate/telegram_comments.py`, 그 시험·측정 스크립트 | 제거 | 사장 결정. 다른 모듈이 import하지 않음(디스코드 포함) |
| `adapter.py`·`server.py`·`rooms.py`·`__init__.py`의 텔레그램 연결점 | 제거 | 호출 대상이 사라짐. `adapter.claims_external`은 텔레그램만 판정(공개·운영판 153행)하므로 함수째 제거한다. 디스코드는 쓰지 않음(AT-HD-01 "F.handle_message는 원래 메서드 그대로"). 바깥 소비자 [확인]: 서버 team-kit `lib/hermes_router/ingress.py` 364~375행이 photon·bluebubbles 글에서만 `getattr(hejo, "claims_external", None)`으로 부르고 없으면 `claimed=False`로 기존 입장 경로를 탄다 → 제거해도 동작 동일(텔레그램이 없으면 늘 False였다). team-kit은 고치지 않는다 |
| 안내판 텔레그램 정의 6종 | 제거 | 소비자 0. 옛 앱 요청은 `unexpected_frame`(ref 일치)으로 처리, 연결 유지(REQ-02) |
| 앱 `TelegramState`·구역·기능 이름 | 제거 | REQ-03 |
| `gate/buttons.py` `platform.telegram.*` 번역 키, `test_delivery_parity.py`의 같은 키 | **유지** | Hermes 공용 승인·슬래시 확인 문구를 앱 버튼 결정 줄에 빌려 쓰는 것으로 텔레그램 기능과 무관. 바꾸면 앱 문구가 바뀜(범위 밖) |
| `test_slack_move_gate.py` 안내판 해시 | 갱신 | 텔레그램 정의만 빠진 새 파일 해시로. 주석에 "HEJO-TELEGRAM-REMOVE: 텔레그램 정의 제거만" 한 줄 |
| `history_baseline.py` 가짜 텔레그램 대역 | 갱신 | 텔레그램 대역을 디스코드 조회 대역으로 바꾼다. 앱은 `welcome`마다 `discord` 조회 1회를 계속 보낸다(공개 `GateClient.swift` 247행, 운영판 198행, `DiscordState.swift` 61행 `query()`). 대역은 `discord`만 받아 응답하고, 텔레그램 요청 0건과 디스코드 조회 보존(연결당 1건)을 각각 확인한다. 조회를 없애거나 관측을 조회 전에 끝내지 않는다 |
| 앱 대역 픽스처의 `telegram` 응답 | 제거 | 앱이 더 보내지 않음 |
| HEJO-DISCORD 수락 시험 AT-HD-01·34·37·44·52·53, M8 | 개정 | 수락 시험 원본 표 참고 |
| `docs/changes/*` 텔레그램 이력 | 유지 | 사장 결정(이력) |
| 현재 명세·ARCHITECTURE(공개판) | 갱신(TASK-04, 계획 담당) | 검증 뒤 현재 명세 반영 |
| 서버 Hermes 텔레그램 | 끄기 | `hermes config set platforms.telegram.enabled false`. `.env` 토큰은 그대로(비밀 파일) |
| 서버 hejo 텔레그램 자료 | 백업 → 삭제 | 사장 결정. 백업은 실물 확인 뒤 삭제 |

공존 없음: 제거만 하므로 권위 경로 문제 없음. 서버 적용 순서가 중요하다 — 새 문(텔레그램 처리기 없음)이 뜨는 순간 Hermes 텔레그램이 켜져 있으면 텔레그램 글이 hejo를 거치지 않고 Hermes 직원에게 바로 간다. 그래서 **텔레그램 끄기를 같은 내림 구간 안, 올림 전에** 한다.

## 3. 대안

| 안 | 내용 | 판정 |
|---|---|---|
| A (채택) | 공개 main 제거 → 같은 변경을 운영판에 이식 → 운영판 릴리스로 서버 적용(Hermes 텔레그램 끄기·자료 삭제 포함) | 세 줄 구조(D-03)를 유지하며 두 배포 줄 모두에서 사라짐 |
| B | 문 코드는 두고 앱 구역만 숨김 + 서버에서 텔레그램만 끔 | 사장 요청("모두 삭제")과 다름, 죽은 코드·시험이 남음 → 기각 |
| C | 이번에 공개 main과 운영판을 먼저 합친 뒤 한 번만 제거 | 범위가 크게 늘고(43k행 차이) D-03이 별도 작업으로 정함 → 기각 |

## 4. 서버 적용과 롤백 (TASK-03)

선례: [HEJO-DISCORD handoff-task03b.md](../HEJO-DISCORD-20261124/handoff-task03b.md) (1)~(7)·[롤백], [handoff-task05.md](../HEJO-DISCORD-20261124/handoff-task05.md) 9(4). 다른 점만 적는다.

0. 리허설(AT-HTR-43): 임시 `HERMES_HOME`에서 단계 4·5·7과 [롤백]의 자료·설정 복원을 먼저 실행해 통과해야 1로 간다.
1. 사전 기록(읽기): 유휴, 링크·RELEASE = `7617b0d`, `gateway_state` platforms, 텔레그램 자료 파일 **이름·크기만**, `hermes config get platforms.telegram.enabled` 출력(파일 열기 금지), 텔레그램 자료 경로별 sha256·권한 비트.
2. 새 불변 릴리스: 운영판 새 커밋 Q로 `<공용 릴리스 폴더>/<Q 앞 12자>-telegram-remove/hejo`.
3. 내림(메일 신호 → gateway).
4. 백업: `<HOME>/hejo/backups/telegram-remove-20261125/`(0700)에 `telegram.json`과 `shared/hejo/telegram/`을 복사(권한 보존, 내용 출력 금지). 원본 해시와 백업 해시 일치 기록.
5. `hermes config set platforms.telegram.enabled false` 1회 → `hermes config`로 반영 확인.
6. 새 릴리스 `hejo-install --home <루트 홈>` 1회(보호 파일 전후 해시).
7. 원본 삭제: `<HOME>/hejo/telegram.json`, `<HOME>/shared/hejo/telegram/`.
8. 올림(gateway → 메일 신호).
9. 확인: REQ-07.AC-01·02, 새 ERROR/Traceback 0, capabilities 200, 허브 PID 불변, 게이트웨이 로그에 텔레그램 어댑터 연결 줄 0 과 Hermes "explicitly disabled" 경고 1회 허용.
10. 백업 폴더는 M1(TASK-03)과 M2(TASK-04 새 앱 설치 뒤)가 모두 통과한 뒤 TASK-04 마지막 단계에서 삭제(AT-HTR-45).

[롤백] 조건: 9의 hejo·디스코드·기존 플랫폼 확인 실패, 설치 멈춤 조건. 절차: 내림 → 백업에서 두 경로 복원(권한 0600/0700) → `hermes config unset platforms.telegram.enabled`(원래 상태 = 키 없음. `hermes_cli/config.py` 4008~4010행에 get·set·unset 확인) → `<공용 릴리스 폴더>/7617b0d76dd3-discord-follow/hejo/install/hejo-install --home <루트 홈>` 1회 → 올림 → AT-HTR-44 확인. 새 릴리스 폴더는 지우지 않는다. 백업 삭제(10) 뒤에는 자료 복원 불가 — 그래서 10은 M1·M2 통과 뒤에만. 릴리스 되돌리기는 현재 운영본(`7617b0d`)을 설치한 것과 같은 `hejo-install --home` 경로라 별도 리허설을 두지 않는다(HEJO-DISCORD TASK-05 운영 적용에서 이 경로로 설치 성공).
