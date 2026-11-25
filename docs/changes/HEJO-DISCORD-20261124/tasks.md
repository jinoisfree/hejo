# HEJO-DISCORD 작업과 상태 — 2판(계획 검증 1회차 반영)

| 작업 | 연결 | 범위 | 선행 | 위험·증거 | 상태 |
|---|---|---|---|---|---|
| TASK-01 | REQ-HD-01~07, NFR-HD-01~05 / AT-HD-01~17·20~45(43개) | 문: `gate/discord.py`(새), `gate/__init__.py`(공장 등록), `gate/adapter.py`(디스코드 다리 생성·종료·`_record`·`send_typing`·`stop_typing` 깨우기; `claims_external`은 바꾸지 않음), `gate/rooms.py`(`room_command`의 텔레그램 알림 옆에 디스코드 알림 한 곳 — 검증 1회 V-1), `gate/server.py`(프레임 넘기기), `schemas/hejo-wire-v1.json`(프레임 6종·기능 `discord`), `gate/README.md`(운용 안내), `tests/acceptance/test_discord.py`(명세를 코드로), 필요한 `gate/tests/` | 없음 | 고위험 · 수준 2(대역), 정착 측정 3 | 검증 완료(verdict 4회, 커밋 `3b9da3d`) |
| TASK-02 | REQ-HD-08 / AT-HD-50~53 | 앱: `app/Sources/DiscordState.swift`(새), `SettingsPages.swift`(디스코드 구역), `PetSettingsWindow.swift`(구역 속성·"연결과 동기화" 페이지 배치 — 검증 1회 V-2), `GateClient.swift`(기능·프레임 넘기기), `AppDelegate.swift`·`ConversationController.swift`(구역 연결·갱신), `app/Tests/`(새 디스코드 시험, 그리고 `TelegramTests.swift`의 `features` 정확 비교를 `["rooms","telegram","discord"]`로 갱신 — 검증 1회 V-3) | 프레임 계약은 spec·schema 기준(TASK-01과 파일 겹침 없음, 순서는 TASK-01 뒤 권장) | 일반 · 수준 1~2 | 검증 완료(verdict 4회, 커밋 `3b9da3d`) |
| TASK-03a | REQ-HD-09.AC-04 / AT-HD-60~63 | 운영판 이식: 현재 공용 릴리스 커밋 C2 `6f4c4b8`(Google 연결·텔레그램 댓글·기록 전송 포함 운영판, D-04로 `632d090`에서 변경) 위에 디스코드 검증본(`f6ec800` + `3b9da3d` F-1)을 옮긴 커밋, 전체 시험·Google 호환 검사·임시 위치 릴리스 조립, 운영판 설치 경로 읽기 조사. 운영 쓰기 없음 | TASK-01·02 검증 완료 | 고위험 · 수준 3 | 검증 완료(P `8287d8a`, verdict 2회). 구 기준 이식 `582067b`은 증거만 |
| TASK-03b | REQ-HD-09.AC-01~03 / AT-HD-64, M1~M10·M6b | 서버 적용(닫힘 운영): 적용 전 기록·복원 절차(design 10절), 03a 커밋으로 새 불변 공용 릴리스 → 설치 홈 전환, 게이트웨이 재시작(discord.py는 Hermes 자동 설치), 로그 확인, 사장 실물 확인 | TASK-03a 검증 완료, 사장 준비(봇·서버·커뮤니티·초대·토큰) | 고위험 · 수준 3~4 | **운영 적용 완료**(2026-11-25, 릴리스 `8287d8a50c83-discord`, 실물 M1~M10·M6b 통과 — [verdict 4회](../ca0a8db5-9a01-4107-a5eb-58a76ef0bf7b/verdict.md)) |

병렬 갈래: 없음(갈래 3개 미만: 코드 갈래는 TASK-01 문·TASK-02 앱 둘뿐이고 TASK-03은 둘에 의존).

## 지적·결정 기록

- 계획 검증 1회차 BLOCKED → 2판: [plan-review.md](plan-review.md).

남은 작업(검증 4회 기준):
- TASK-04 공개 통합·현재 명세 반영 — 검증 완료(verdict 6회, 공개 커밋 `86fb981` + 문서 커밋), 푸시 승인 대기: 개발 커밋 `3b9da3d`를 공개 원격(`github/main`, 개발 main과 공통 조상 없음)의 현재 tip 위로 옮겨 다시 검증하고, `docs/ARCHITECTURE.md`(디스코드 창: 칸·저장 위치·닫힘 운영)와 `docs/spec/current/`에 반영한다. 사용자 허가 뒤 별도 인계.
- TASK-03 운영 적용·실물 확인: 03a(이식, [handoff-task03.md](handoff-task03.md)) → 03b(적용, 별도 인계).

## 결정 D-03 (2026-11-25, 사장)

- 관측: 서버의 공용 릴리스는 `632d090`(개발 갈래 `role-workflow/google-disconnect-c20a9994`)이고 디스코드가 없다. 디스코드가 든 공개 main(`570c611`, 0.2.8)에는 운영판의 텔레그램 댓글(`gate/telegram_comments.py`)과 Google 호환 설치(`install/check_google_compat.py`·`google-connection-support.json`)가 없다. 공개 main을 그대로 설치하면 이 기능이 운영에서 사라진다.
- 선택지: (1) 운영판+디스코드 이식 (2) 두 줄 먼저 합치기 (3) 공개 main 그대로 설치.
- 결정: **(1)**. 공개 main과 운영판을 합치는 일은 별도 작업으로 남긴다(기술 부채: 세 줄 — 개발 main·공개 main·운영판).
- 앱: 지금 설치된 앱이 디스코드 설정 구역을 담고 있어(실행 파일 문자열 확인) 이번 작업에서 앱을 바꾸지 않는다.

## 결정 D-04 (2026-11-25, 사장) — TASK-03a 보류

- 0.2.8 앱이 운영 문에 없는 기록 전송을 요구해 서버·맥북 hejo가 빈 화면이다([HEJO-HISTORY-OPS](../HEJO-HISTORY-OPS-20261125/spec.md)). 사장 결정: 그 작업을 먼저 한다.
- 영향: TASK-03a는 착수하지 않는다. 이식 기준은 `632d090`이 아니라 HEJO-HISTORY-OPS TASK-01의 운영판 커밋 C2(검증 뒤)로 바뀌며, 그때 handoff-task03.md의 기준·AT-HD-60 비교 기준을 계획 담당이 갱신한다.

## 후속 후보와 기술 부채 (2026-11-25, TASK-03 운영 적용 뒤)

- F-03b-2 채널 생성 속도 제한: Hermes 디스코드 어댑터가 슬래시 명령 동기화 동안 `max_ratelimit_timeout=30`을 걸고, discord.py 버킷은 생성 때 값을 유지한다. 첫 연결 직후 짝짓기·켜기 때 채널 생성이 `RateLimited`로 모두 실패했고, 자동 재시도가 없어 게이트웨이 재시작으로 풀었다. 수정 방향: `sync_channels`가 `RateLimited`·429를 받으면 `retry_after`만큼 기다린 뒤 이어 만들고, 실패 뒤 지연 재동기화를 예약한다.
- F-03b-3 제목 없는 새 글(사장 요청): 디스코드 포럼은 새 글에 제목이 필수다(디스코드 정책). 원하면 일반 채널 + 자동 스레드 방식을 별도 브레인스토밍한다(design 대안표에서 휴대폰 목록 문제로 기각한 안).
- TD-03a-1 앱 AT-UC-32(운영판 줄), TD-03a-2 전체 pytest의 Google 시험 순서 의존과 환경 공통 실패 8개 — [verdict 2회](../ca0a8db5-9a01-4107-a5eb-58a76ef0bf7b/verdict.md).
- 세 줄 갈라짐(개발 main·공개 main·운영판) — D-03의 별도 작업.

## TASK-05 사장 알림(참여자 추가) — 2026-11-25

| 작업 | 연결 | 범위 | 선행 | 위험·증거 | 상태 |
|---|---|---|---|---|---|
| TASK-05 | REQ-HD-05.AC-09 / AT-HD-46, M11 | `gate/discord.py` 발신 뒤 사장 참여자 추가 + `tests/acceptance/test_discord.py` AT-HD-46. 운영판 줄(P `8287d8a` 위)과 공개 줄(안내 문서 커밋 `38885c6` 위) 두 커밋, 운영 적용(03b와 같은 루트 1회 절차), 공개 푸시 | TASK-03 완료 | 일반(외부 API 호출 추가, 되돌리기 쉬움) · 수준 2 + 운영 3 + 실물 4 | 인계([handoff-task05.md](handoff-task05.md)) |
