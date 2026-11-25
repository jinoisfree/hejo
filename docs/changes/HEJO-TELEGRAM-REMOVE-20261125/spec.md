# HEJO-TELEGRAM-REMOVE 명세 — 3판 (계획 검증 2회차 반영)

- 기준: 공개 main `c22e6774604398f84351d69dd926ba3510d31aa2`, 운영판(서버 공용 릴리스) `7617b0d76dd3f21765e27d9a7f87e3454afdbac1`, 계획 문서 기준 개발 main `22574829b46ff504fd1b9ac08a44a3f71e3a2e6e`.
- 결정 원본: [brainstorm.md](brainstorm.md). 위험도: 고위험(운영 설정·데이터 삭제), 코드 갈래는 일반.

## 문제

사장은 디스코드로 hejo 방을 쓰기 시작했고 텔레그램은 더 쓰지 않는다. 그런데 문·앱·안내판·서버에 텔레그램 문(토픽 동기화, 공용 댓글, 짝짓기, 설정 구역)이 그대로 있어 코드·시험·운영 부담이 두 배이고, 서버에서는 Hermes 텔레그램 봇이 계속 켜져 있다.

## 목표(관측 가능한 해결 조건)

공개 main과 운영판 어디에도 텔레그램 문 코드·프레임·앱 구역·시험이 없고, 서버 게이트웨이가 텔레그램 플랫폼 없이 디스코드·hejo·기존 플랫폼으로 돌며, hejo 텔레그램 저장 자료가 서버에 남지 않는다.

## 범위

- 안: 공개 main과 운영판의 `gate/`·`schemas/`·`app/`·`tests/`·`evidence/`·`gate/README.md`·`README.md`의 텔레그램. 서버의 Hermes 텔레그램 켜짐(`config.yaml` 공식 끄기 키)과 hejo 텔레그램 자료. 개발 main 작업 폴더의 커밋 안 된 텔레그램 댓글 코드.
- 밖: `docs/changes/*` 이력, Hermes 본체와 Hermes 자신의 텔레그램 파일(`telegram_update_receipts_*.json` 등), `.env`의 `TELEGRAM_*` 값(비밀 파일 — 사장이 원하면 직접 지움), 세 줄 합치기, 디스코드 동작, `gate/buttons.py`가 빌려 쓰는 Hermes 번역 키 `platform.telegram.*`(텔레그램 기능이 아니라 Hermes 공용 문구다 — design 4절).

## 요구와 수락 기준

수락 시험 원본: [tests/acceptance/HEJO-TELEGRAM-REMOVE.md](../../../tests/acceptance/HEJO-TELEGRAM-REMOVE.md).

- **REQ-HTR-01 문에 텔레그램 없음.** 문 등록 뒤 `telegram` 처리기 공장이 없고 `discord` 공장은 1개다. `gate/telegram.py`·`gate/telegram_comments.py`가 없고 문이 텔레그램 저장 위치를 읽거나 만들지 않는다.
  - AC-01(정상) 등록 공장 목록. AC-02(정상) 텔레그램 이름 잔존 검사 허용 목록 외 0. AC-03(경계) 옛 `telegram.json`·`shared/hejo/telegram/`이 있는 홈에서 문을 켜도 그 경로에 대한 열기·목록·상태 조회 0회, 바이트·mtime 불변, 정상 기동한다.
- **REQ-HTR-02 안내판에서 텔레그램 프레임 제거, 옛 앱 연결 유지.** `hejo-wire-v1.json`에 `telegram*` 정의·참조가 없다. 옛 앱이 보내는 `{"type":"telegram"}`류 프레임은 기존 "제거된 기능 프레임" 계약대로 `error`(`code:"unexpected_frame"`, `ref` = 보낸 `id`)를 받고 연결은 유지된다(두 기준판 `gate/server.py` 600~604행: 등록 안 된 종류는 스키마 검사 전에 `unexpected_frame`). `hello.features`에 `telegram`이 있어도 연결된다.
  - AC-01(정상) 스키마 검사. AC-02(실패) 옛 앱이 보내던 프레임 4종(`telegram`·`telegram_pair`·`telegram_unpair`·`telegram_save`) 각각 → `unexpected_frame`(ref 일치), 같은 연결에서 이어서 보낸 `discord` 상태 조회가 `discord_status`로 성공. AC-03(경계) `features:["rooms","telegram","discord"]` 짝짓기·연결 성공.
- **REQ-HTR-03 앱에 텔레그램 없음.** `GateClient.features == ["rooms","discord"]`. "연결과 동기화" 페이지에 디스코드 구역이 있고 텔레그램 구역이 없다. `TelegramState`·`TelegramSettingsSection` 정의 0. 연결 때 앱이 `telegram` 프레임을 보내지 않고, 기존 `discord` 상태 조회(연결당 1건)는 그대로 보낸다. AppKit 유지.
  - AC-01 기능 목록, AC-02 설정 페이지 구성, AC-03 연결 때 보낸 프레임 종류(텔레그램 0, 디스코드 조회 1).
- **REQ-HTR-04 디스코드 무변경.** 디스코드 수락 시험이 텔레그램 공존 기대만 빠진 채 모두 통과한다. 제거하는 시험은 AT-HD-34·AT-HD-44 둘뿐이다.
  - AC-01 개정된 `test_discord.py` 전체 통과. AC-02 기록장 레코드 종류 불변.
- **REQ-HTR-05 문서.** `gate/README.md`·`README.md`에 텔레그램 운용·설치 안내가 없고 디스코드 안내([docs/discord-setup.md](../../discord-setup.md))로 이어진다. `evidence/HEJO-TELEGRAM/`·`tests/acceptance/HEJO-TELEGRAM.md` 삭제. 개인값 검사 통과.
- **REQ-HTR-06 운영판도 같음.** 운영판 커밋에서 REQ-01~05가 같고, 운영판 고유 기능(기록 전송·Google 호환 설치·디스코드)은 그대로다.
  - AC-01 운영판 시험·Google 호환 검사가 AT-HTR-32 판정 규칙으로 합격. AC-02 공개판과 운영판의 텔레그램 제거 대상 목록이 design 2절과 일치.
- **REQ-HTR-07 서버 적용.** 서버 게이트웨이가 운영판 새 릴리스로 돌고, Hermes 텔레그램 플랫폼이 꺼지고, hejo 텔레그램 자료가 지워진다. 되돌리기가 가능하다.
  - AC-01(정상) `gateway_state.json` `platforms`에 `telegram` 없음, `discord`·`hejo`·프로필별 `hejo`·기존 플랫폼 있음. 설치 링크·RELEASE = 새 운영판 커밋.
  - AC-02(정상) `<HOME>/hejo/telegram.json`·`<HOME>/shared/hejo/telegram/` 없음. 적용 중 만든 백업은 사장 실물 확인 M1(TASK-03)·M2(TASK-04)가 모두 통과한 뒤 지운다.
  - AC-03(실물, 증거 4) 사장이 디스코드에서 직원에게 글 1개 → 앱과 디스코드에 답이 보임. 앱 설정에 텔레그램 구역 없음(새 앱 설치 뒤, TASK-04).
  - AC-04(실패) 확인 실패 시 롤백 절차로 이전 릴리스·설정 유효 상태(`hermes config get` 기준)·자료(경로별 해시·권한)가 돌아온다. 운영 전에 임시 홈 리허설로 자료·설정 복원을 확인한다(AT-HTR-43).
- **REQ-HTR-08 개발 작업 폴더 정리.** 개발 main 작업 폴더의 커밋 안 된 텔레그램 댓글 코드 5개 경로를 되돌린다. 다른 작업의 커밋 안 된 문서는 건드리지 않는다.

## 비기능

- NFR-HTR-01 개인값: 시험·문서·증거에 토큰·id·이메일·절대 개인 경로 0(`scripts/scan_private.py`).
- NFR-HTR-02 비밀 파일: `.env`·`auth.json`·토큰 파일을 열지 않는다. 텔레그램 끄기는 Hermes 공식 명령(`hermes config set`)으로만 한다.
- NFR-HTR-03 메시지 발송 금지: 에이전트는 실제 디스코드·텔레그램·Slack 글을 보내지 않는다(실물 확인은 사장).

## 미확정

- 새 앱 배포 방법(공개 판 번호·설치 경로)은 TASK-04에서 기존 배포 절차를 확인해 정한다. 옛 앱은 REQ-02로 새 문에서도 연결되므로 TASK-03을 막지 않는다.
