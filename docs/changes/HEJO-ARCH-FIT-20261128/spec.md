# HEJO-ARCH-FIT 명세 — 0.2.11을 공항 설계에 맞추기

- 판: 1판 · 상태: 승인(2026-11-28 사용자 "너의 추천대로 진행하자") · 기준: 공개 `github/main` `8d623e3326484401921d31bd94a44623fd3066e3`(앱 0.2.11)
- 설계: [design.md](design.md) · 작업: [tasks.md](tasks.md) · 인계: [handoff.md](handoff.md)
- 운영 모드: 연합개발(교차 모델) · 위험도: 일반(design 3절 근거)

## 1. 문제

0.2.11 점검(2026-11-28, 이 작업의 대화 기록)에서 뼈대는 근간 설계에 맞았지만 아래가 어긋났다.

- [확인] 앱이 공항 홈을 `~/.hermes`로 박았다(`app/Sources/AirportFinder.swift:9`). 3절 관제 화면 칸 "홈 경로 상수 금지"와 "코드는 경로를 박지 않고 찾는다"에 어긋난다.
- [확인] 펫 말풍선의 "나중에 다시 알림"이 `hejo-local.json`의 `reminders`에만 있다(`app/Sources/BubbleReveal.swift:84-100`). 회원 전체에 맞추는 상태(종·확인·읽음)는 허브 회원 상태가 원본인데 이것만 Mac마다 다르다.
- [확인] 문이 팀킷 연결 이름을 고정 목록으로 거른다(`gate/connection_runtime.py:158,161`, `personal`·`company`·`google-*`·`x`·`instagram`). 연결 목록의 원본은 team-kit이며 문에 같은 목록 사본이 있다.
- [확인] 배포 빌드에 쓰이지 않는 앱 스레드 판정 코드(`ThreadAssessment.assess`, 승인 정규식·단어 목록, `app/Sources/ThreadTools.swift:74-123`)가 들어 있다. 판정 원본은 문 `gate/history_queries.py`다.
- [확인] 서명 인증서 기본 이름이 운영자 로컬 인증서 이름이다(`app/scripts/build.sh:4`, `app/scripts/test.sh:18`).
- [확인] 디스코드 창 배치를 문이 `shared/hejo/discord/layout.json`에 저장한다(`gate/discord.py:264-272`). 원본은 허브 회원 상태의 화면 배치라 사본으로 문서화하되, 지워져도 앱이 다시 연결되면 복구되어야 한다.
- [확인] 문서: 개발 체크아웃과 공개판의 `docs/ARCHITECTURE.md`가 두 판이었고, 칸 표에 없는 저장 위치·`kit/` 부재·6절 축소·2절 사장 계정 위치·README 읽음 설명이 실제와 달랐다. 이 문서들은 계획 담당이 TASK-01로 고쳤다(개발 `main` `40b4d26`).

## 2. 범위

- 안: 공개판 코드(`app/`, `gate/`, `hub/`, `app/scripts/`)와 문서 공개 반영. 수락 시험 코드.
- 밖: 서버 문 설치·운영판 줄 이식, 앱 배포(0.2.12 릴리스는 별도), team-kit 변경, 개인값 검사 전체 이력 검사(3단계), 공개 키트(3단계), 개발 체크아웃의 운영 전용 명세 `docs/spec/current/google-connections.md` 처리(GAP-01).

## 3. 요구와 수락 기준

**REQ-HAF-01 앱은 공항 홈을 찾는다.**
- AC-01(정상): 환경값 `HERMES_HOME`이 비어 있지 않으면 앱은 `<HERMES_HOME>/hejo/local-pair.json`을 읽는다. `~`로 시작하면 홈 디렉터리로 펼친다.
- AC-02(경계): `HERMES_HOME`이 없거나 빈 문자열이면 `<사용자 홈>/.hermes`를 쓴다.
- AC-03(실패): 그 위치에 파일이 없거나 형식이 틀리면 지금처럼 "없음"(`nil`)이고 다른 위치를 뒤지지 않는다.
- AC-04(구조): `app/Sources`에서 `.hermes` 글자는 기본값을 정하는 한 곳에만 있다.

**REQ-HAF-02 "나중에 다시 알림"은 회원 상태에 둔다.**
- AC-01(정상): 다시 알림을 정하면 회원 상태 키 `remind:<글 id>`에 기한(유닉스 초, 10진 정수 문자열)이 써진다. 지우면 값 `null`. 허브 로그인 기기는 허브로, 허브 없는 기기는 지금의 회원 상태 로컬 저장과 같은 길로 간다. `hejo-local.json`의 `reminders`는 더 쓰지 않는다.
- AC-02(정상): 다른 기기가 회원 상태를 받으면 기한이 지난 다시 알림을 같은 규칙(읽음·확인·삭제·음소거·자격 걸러내기 그대로)으로 말풍선에 띄운다.
- AC-03(이관): 이 판을 처음 켠 기기에 로컬 `reminders`가 있으면 회원 상태를 처음 받은 뒤 한 번만 회원 상태로 옮긴다. 같은 키가 회원 상태에 이미 있으면 덮어쓰지 않는다. 옮기기에 실패하면 로컬 값을 지우지 않고 다음 실행에 다시 한다. 성공하면 로컬 `reminders`를 `nil`로 만든다.
- AC-04(허브 검사): 허브는 `remind:` 값이 `null`이거나 16자 이하 10진수(`2^53-1` 이하)일 때만 받고, 아니면 `bad_state`로 그 요청 전체를 거절한다. `remind:` 항목은 최근 1000개까지 남긴다(`bell:`과 같은 방식).
- AC-05(회귀): 읽음·확인·삭제로 다시 알림을 지우는 기존 동작, 말풍선 순서, 다른 회원 상태 키(`read:`·`thread:`·`bell:`·`confirm:`·`check:`)의 동작은 바뀌지 않는다. 문(`gate/`)은 `remind:`를 읽거나 쓰지 않는다.

**REQ-HAF-03 디스코드 배치 사본은 복구된다(검증 우선, 필요할 때만 수정).**
- AC-01: 문의 `layout.json`이 없는 상태에서 앱이 연결(재연결 포함)하고 기록 재생이 끝나면 앱은 현재 배치로 `discord_layout`을 한 번 보내고, 문은 같은 값을 `layout.json`에 쓴다.
- AC-02: 배치가 같으면 연결이 유지되는 동안 다시 보내지 않는다(지금 동작 유지).

**REQ-HAF-04 문은 연결 이름 목록을 갖지 않는다.**
- AC-01(정상): `account_connect`·`account_disconnect`·`account_undo`·`reconnect_start`·`reconnect_status`의 연결 이름이 `^[a-z0-9][a-z0-9-]{0,63}$`이면 문은 그 이름을 team-kit `hermes-connections` 인자로 그대로 넘긴다. 고정 목록에 없던 이름(예 `example-mail`)도 넘긴다.
- AC-02(실패): 형식이 틀린 이름(빈 값, 대문자, `-`로 시작, 65자, `/`·공백·`..` 포함, 문자열 아님)은 `invalid_action`이고 team-kit을 실행하지 않는다.
- AC-03(실패): team-kit이 모르는 이름을 거절하면 지금 team-kit 오류를 앱에 돌려주는 길 그대로 돌려준다. 재확인(`reauth`)·행동 기록 규칙은 바뀌지 않는다.
- AC-04(회귀): 지금 쓰는 이름(`personal`·`company`·`google`·`google-personal`·`google-company`·`x`·`instagram`)의 인자 배열은 바뀌지 않는다.

**REQ-HAF-05 배포 빌드에 앱 스레드 판정이 없다.**
- AC-01: `ThreadAssessment.assess`와 그 승인 정규식·단어 목록은 `HEJO_LEGACY_REFERENCE`·`HEJO_HISTORY_BASELINE`·`HEJO_THREE_TAP_DIAGNOSTIC` 중 하나가 켜진 빌드에만 컴파일된다. 배포 빌드(`app/scripts/build.sh`)가 쓰는 형식(예 `Result`)은 남아도 된다.
- AC-02: 배포 빌드와 앱 시험이 통과하고 화면 동작은 바뀌지 않는다(동작 보존).

**REQ-HAF-06 서명 인증서 기본 이름은 중립이다.**
- AC-01: `HEJO_SIGNING_IDENTITY`가 없을 때 기본 이름은 `hejo Local Development`다. 값이 있으면 그것을 쓴다(지금처럼).
- AC-02: 인증서가 없으면 지금 오류 문구에 찾은 이름을 함께 보여 준다.
- AC-03: README의 빌드 안내에 기본 이름과 `HEJO_SIGNING_IDENTITY`로 기존 인증서를 계속 쓰는 방법을 적는다. 운영자는 기존 인증서 이름을 이 환경값으로 넘겨 키체인 접근 허용이 바뀌지 않게 한다.

**REQ-HAF-07 설계도는 하나다.**
- AC-01: 공개 결과 커밋의 `docs/ARCHITECTURE.md`·`README.md`·`docs/spec/current/staff-access.md`는 개발 체크아웃(TASK-01 결과)과 글자 그대로 같다(REQ-HAF-06 README 문구 추가는 공개 쪽 먼저, 계획 담당이 개발 체크아웃에 반영).
- AC-02: 개인값 검사가 통과한다.

## 4. GAP

- **GAP-01** 개발 체크아웃에만 있는 `docs/spec/current/google-connections.md`(운영판 줄의 직원 Google 연결)는 공개판 제품에 없다. 운영 저장소로 옮길지 결정 대기. 이 작업에서는 공개판에 싣지 않는다.
