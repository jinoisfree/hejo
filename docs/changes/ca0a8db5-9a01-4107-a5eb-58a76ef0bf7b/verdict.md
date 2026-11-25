## 검증 판정: HEJO-DISCORD TASK-03a (작업 ca0a8db5) — 검증 1회 (2026-11-25)

1. 판정: **미완료(보류)**. TASK-03a는 사장 결정 D-04(main `84f685a`, [tasks.md](../HEJO-DISCORD-20261124/tasks.md))로 중단됐다. 구 기준(`632d090`) 이식본은 운영 반영에 쓰지 않는 증거로만 보존한다.
2. 검증 조건: 교차 모델(계획·검증 Claude, 구현 Codex), 다른 대화. 검토 대상: worktree `hejo-discord-ops-20261125`, P `582067b81170967272fc19cb2753bc0739a43ee6`(부모 `5f64379` → `632d090`). 구현 보고: main 작업 폴더의 `.build/discord-ops/impl-report-task03a.md`(추적 제외).
3. 설계 적합성(4.2): 이식 절차는 인계서 2판과 맞는다. cherry-pick 두 번 → 깨끗한 트리에서 P 확정 → P 이후 커밋 없음, README 충돌 1곳 정리, 운영 쓰기 없음. 그러나 설계의 **기준 자체**가 D-04로 무효가 됐다. 이식 기준은 HEJO-HISTORY-OPS TASK-01에서 검증된 운영판 커밋 C2로 바뀐다. 따라서 이 P는 설치 후보가 아니다.
4. 직접 확인한 것(읽기, 수준 1):
   - `git status --porcelain` 빈 출력. HEAD = P. 경로 집합 `git diff --name-only 632d090 P`가 검증본 `236b017..f6ec800`의 19개 경로와 같다(`diff` 종료 0). 변경은 19 files, +2003 −12.
   - 구현 로그: `at-hd-60.exit`가 있다. 보고서상 test_discord 48개·test_telegram 38개는 통과했다. 전체 pytest·텔레그램 댓글 단독·`scripts/test.sh`는 처음에 telegram 모듈 수집 오류(종료 2)가 났다. 환경을 보완한 뒤 다시 돌린 전체 실행은 D-04로 중단했다(종료 143). AT-HD-62·63은 미실행이다. 시험은 직접 다시 실행하지 않았다(기준이 바뀌어 의미 없음).
   - 운영 무변경: 공용 릴리스 폴더는 round21 하나, `~/.hermes/plugins/hejo` 링크도 round21 그대로, `shared/hejo/discord` 없음.
5. 지적과 처분:
   - V-03a-1 / 기준 커밋 / REQ-HD-09.AC-04 기준 변경(D-04) / 등급: 차단 / 보낼 곳: 기획설계 — C2 검증 뒤 handoff-task03.md를 3판으로 고친다(기준을 C2로, AT-HD-60 비교 기대: `C2..P′` 차이 = 디스코드 19개 경로. 단 C2가 바꾼 `gate/server.py`·`schemas/hejo-wire-v1.json`·`gate/README.md`·`test_slack_move_gate.py`의 겹침 정리 규칙과 AT-SM-02 해시 재계산을 새로 정한다).
   - V-03a-2 / AT-HD-61 환경 / 기본 Hermes 시험 환경으로는 telegram 모듈 수집이 실패한다 / 등급: 환경 요인 / 보낼 곳: 기획설계 — 3판에 시험 환경 구성(읽기 경로 보완 방법)을 명시한다.
   - 메모: 보고서 33행에 따르면 링크 루프 뒤 단계 실패의 자동 롤백이 호출부(`hejo-install` 907~911행)에 보이지 않는다. 03b 롤백 설계 때 반영한다(HEJO-HISTORY-OPS TASK-03과 같은 설치 경로).
6. 원인 분류: **요구·범위 변경**(사장 결정 D-04로 이식 기준이 바뀜). 구현 오류는 아니다.
7. 미검증 범위: 새 기준에서의 AT-HD-60~63 전부, 03b, 실물 M1~M10·M6b.
8. 다음 조건: HEJO-HISTORY-OPS TASK-01의 C2가 검증 완료되면 계획 담당이 handoff-task03.md 3판을 쓰고 계획 검증을 받은 뒤 새 worktree에서 다시 이식한다. 그 전에는 이 작업을 진행하지 않는다.

## 검증 판정: HEJO-DISCORD TASK-03a (작업 ca0a8db5) — 검증 2회 (2026-11-25, handoff-task03 3판)

1. 판정: **TASK-03a 완료**. HEJO-DISCORD 전체는 **부분 완료**이며, TASK-03b(서버 적용)와 실물 M1~M10·M6b가 남았다.
2. 검증 조건: 교차 모델(계획·검증 Claude, 구현 Codex), 다른 대화. 대상: worktree `hejo-discord-ops-c2-20261125`, P `8287d8a50c837bf4c29c534181be60df976d5efc`(← `2bf1f81` ← C2 `6f4c4b8`). 계획 담당이 확인한 트리는 깨끗하다. 구현 보고는 main 작업 폴더의 `.build/discord-ops-c2/impl-report-task03a.md`(추적 제외)에 있다.
3. 설계 적합성(4.2): 충족. 3판 9(2)대로 했다. README는 양쪽 원문을 보존했고, 규격·AT-SM-02 시험은 공개 4f0c7b5 blob이며, F-1을 이식했고, P 이후 추가 커밋이 없다. `install/`은 632d090과 같다(빈 diff). 운영 쓰기, 운영 홈 대상 hejo-install, discord.py 설치, 푸시는 모두 없었다. 새 칸이나 두 번째 원본도 없다.
4. 직접 확인한 것:
   - (수준 1) HEAD = P, `git status --porcelain` 빈 출력(`.build/verify-03a/commit.txt`). 앱 변경 10개 경로 통계와 AT-UC-32 시험 본문(`app/Tests/UICleanPolishTests.swift:94`, 판단 버튼 글자 검사 — 디스코드 변경 경로 밖)을 읽었다.
   - (수준 2·3, 직접 실행) P에서 Hermes 시험 환경(PY_T + team-kit lib·runtime workspace·runtime site-packages·extra-deps, `HEJO_TEAM_KIT_LIB` 설정, 임시 HOME·HERMES_HOME)으로 `pytest tests/acceptance/test_google_legacy.py tests/acceptance/test_google_legacy_disconnect.py tests/acceptance/test_discord.py tests/acceptance/test_slack_move_gate.py` → **종료 0, 194 passed**(`.build/verify-03a/pytest-google-discord.log`). 처음 실행에서는 `HEJO_TEAM_KIT_LIB`를 빠뜨려 128 errors(KeyError)가 났다. 이는 내 환경 설정 실수이며, 구현 담당의 `run-checks.sh` 17행은 이 값을 설정했다.
   - 구현 로그 대조: AT-HD-60 `compare-port.py` 0(19개 경로, 공개 blob 12개, 규격 6종 뒤 추가만), AT-HD-62 Google 호환 0·조립 0·RELEASE=P·파일 4종·조립본 `check_requirements()` True, AT-HD-63 scan 0, 개별 discord 48·telegram 38·telegram_comments 103 통과, 연동 fixture·훅 0.
5. AT-HD-61 전체 실패에 대한 판정:
   - 공통 8개(P·C2 둘 다): 환경 요인이다(yaml 모듈 부재, Hermes 번역 키, 실제 게이트웨이 시험). C2에서도 재현되므로 이번 변경의 영향이 아니다. 기술 부채로 둔다.
   - P에만 있던 Google 설치 시험 16개: 이번 변경과 **무관한 순서·환경 요인**으로 판정한다. 근거는 셋이다. ① 시험 대상인 `install/`이 C2와 같다. ② 실패 항목이 실행마다 달랐다(보고서의 `WORKER_STATE_UNKNOWN`, `UNSAFE_LEGACY_STATE_PARENT`). ③ 같은 P에서 두 Google 파일 전체를 돌리면 통과한다(구현 담당 25개 재실행 0, 계획 담당 194 passed).
   - AT-UC-32(앱): P에서 3회 실패했고 C2에서는 단독 1회 통과했다. 원인은 확정하지 못했다. 다만 **03b에 설치되는 공용 릴리스에는 앱이 들어가지 않는다**(`hejo-release`는 gate·hub·schemas·config·install만 복사). 디스코드 앱 시험(AT-HD-50~53)도 통과했다. 그래서 TASK-03a·03b를 막지 않는 기술 부채(TD-03a-1)로 둔다. 이 줄에서 앱을 빌드·배포하려면 먼저 해결해야 한다.
6. 지적과 처분: V-03a-1(기준 변경)·V-03a-2(시험 환경)는 **해소**. TD-03a-1(AT-UC-32)·TD-03a-2(전체 pytest의 Google 시험 순서 의존과 환경 공통 실패 8개)는 기술 부채로, 별도 작업에서 다룬다.
7. 미검증 범위: 운영 적용 전부(03b), 실제 Discord 연결, 실물 M1~M10·M6b, 앱 AT-UC-32 원인.
8. 다음 조건: 사장 준비 완료("준비끝": 서버·커뮤니티·봇·Message Content·초대, `DISCORD_BOT_TOKEN`은 적용 직전 또는 03b 절차 안에서) → 계획 담당이 `handoff-task03b.md`를 쓴다(HEJO-HISTORY-OPS TASK-03의 루트 1회 전환 절차를 P 릴리스로 적용, 되돌리기 원본은 C2 릴리스, hejo-install 907~911행 자동 롤백 부재 반영) → 03b 실행 → 판정. 푸시: 운영 설치는 로컬 커밋 P로 조립하므로 원격 푸시가 필요 없다. 공개 main에는 디스코드가 이미 있다.

## 검증 판정: HEJO-DISCORD TASK-03b (작업 ca0a8db5) — 검증 3회 (2026-11-25, handoff-task03b 1판)

1. 판정: **부분 완료**. 운영 문은 P로 바뀌었고 기존 기능은 모두 정상이다. 다만 디스코드 봇이 로그인하지 못했다(토큰 거부). AT-HD-64의 디스코드 연결 항목과 실물 M1~M10·M6b가 남았다.
2. 검증 조건: 교차 모델, 다른 대화. 대상: 운영 상태(실측), 구현 보고 `.build/discord-ops-c2/impl-report-task03b.md`와 `task03b/` 증거. 코드 변경·커밋 없음(운영 작업).
3. 설계 적합성(4.2): 충족. 인계서대로 진행했다 — 사전 확인 → P 릴리스 → 메일 신호·gateway 내림 → `hermes pm install --extra discord` 1회 → 루트 1회 hejo-install → gateway·메일 신호 올림. 보호 파일은 영수증 외 해시 불변(계획 담당이 `hashes-before/after.json`을 직접 비교 — 바뀐 키는 `receipt`뿐), 허브 PID 불변. 디스코드 단독 실패라 인계서 예외대로 롤백하지 않았다. 증거 실행기 대기 조건을 고친 것(종료 143 → 보정)은 증거 도구 쪽 문제이며, 게이트웨이·설치기 재실행은 없었다.
4. 직접 확인한 것(계획 담당, 실측):
   - `readlink ~/.hermes/plugins/hejo` → `8287d8a50c83-discord` 릴리스, `RELEASE` = P `8287d8a5…`. C2·round21 폴더 보존.
   - `curl /v1/history/capabilities` → `version 1, mode history-v1`.
   - `.env` 키 이름: `DISCORD_BOT_TOKEN` 1개(값 미열람).
   - 게이트웨이 로그 끝부분: `discord.errors.LoginFailure: Improper token has been passed.` → `discord failed to connect` → "1 configured platform(s) failed to start and are parked (fix the reported error, then `hermes gateway restart`)". 다른 플랫폼 오류는 없음(구현 요약 `gateway-log-summary-new.json`: 비디스코드 ERROR 0).
   - 꾸러미 추가: discord-py 2.7.1, pynacl 1.6.2, davey 0.1.6, audioop-lts 0.2.2, 기존 변경 0(`package-diff.json`).
5. 지적과 처분:
   - V-03b-1 / 디스코드 로그인 실패 / 원인: Discord가 `.env`의 토큰을 거부(`LoginFailure` = 토큰 형식·값 불일치. 예: 다른 값(Client Secret·Application ID)을 붙여 넣음, 또는 붙여 넣은 뒤 Reset Token을 다시 눌러 무효화) / 등급: 차단(디스코드 기능) / 보낼 곳: 사용자 — 개발자 포털에서 토큰을 새로 받아 `.env`의 해당 줄을 교체하고 `hermes gateway restart`.
6. 원인 분류: **환경·외부 요인**(사용자가 넣은 비밀 값). 설계·구현 오류는 아니다.
7. 미검증 범위: 디스코드 로그인 뒤 연결·닫힘 운영 로그, 앱 상태, M1~M10·M6b.
8. 다음 조건: 사장이 토큰 교체 + 재시작 → 계획 담당이 로그에서 디스코드 로그인 성공과 새 ERROR 0을 확인(읽기만) → 사장 M1(짝짓기)~M10·M6b → 완료 판정 → 현재 명세에 운영 적용 표시.

### 검증 3회 보충 (2026-11-25 21:52, 사장 토큰 교체·`hermes gateway restart` 뒤)

- V-03b-1 **해소**. 계획 담당이 게이트웨이 로그를 읽어 확인했다(수준 3): `[Discord] Connected as` 봇 로그인, `[Discord] Wired native handlers from plugin 'hejo'`, `✓ discord connected`. hejo(루트·프로필 5개)·slack·photon·telegram도 모두 연결됐다. 21:52 이후 `gateway.error.log`에는 텔레그램 연결 경고 2줄만 있고 ERROR·Traceback은 없다. capabilities는 history-v1, 링크는 P 릴리스 그대로다.
- AT-HD-64 서버 쪽 항목 충족. 남은 것은 사장 실물 M1~M10·M6b다(짝짓기부터).

## 검증 판정: HEJO-DISCORD TASK-03 (작업 ca0a8db5) — 검증 4회 최종 (2026-11-25)

1. 판정: **완료**. 원래 목표인 "디스코드 채팅방을 hejo와 같게"를 충족했다. 포럼 채널 11개가 hejo 방 11개와 대응하고(`channels.json`), 양방향 글·첨부·이름 바꾸기·보관이 실물에서 동작한다.
2. 검증 조건: 교차 모델(계획·검증 Claude, 구현 Codex). 실물은 사장(안드로이드).
3. 설계 적합성(4.2): 충족. 채널은 손으로 만들지 않았고, 짝짓기·켜기 뒤 문이 만들었다(D-03 결정과 remember 준수). 닫힘 운영도 확인했다 — 게이트웨이 로그의 Hermes 경고 "Discord messages are being denied because no allowlist is configured"는 설계 2절의 닫힘 기본값이다. M10에서 Hermes 답은 0이었다.
4. 직접 확인한 것(계획 담당): 짝짓기 금고 `hejo/discord.json`이 있고, `settings.json`은 `{enabled: true}`, `channels.json`은 채널 11개·closed 0이다. 22:00 재시작 뒤 슬래시 동기화를 건너뛰었고(로그), 채널 생성 실패는 0이다. 기록장에 디스코드 사장 글(`client_msg_id` `discord:` 접두)이 13:13~13:21Z에 기록됐고, 그 시간대 스레드 삭제는 0이다(M6b 오해 확인).
5. 실물(수준 4, 사장 보고): M1 짝짓기, M2 채널 생성(속도 제한 해소 뒤), M3~M6, M6b(사장 정정: 정상), M7~M10 모두 통과.
6. 지적과 처분: V-03b-1(토큰) 해소. F-03b-2(RateLimited 대기·재시도 없음)는 운영 중 우회(재시작)로 해소했고, 코드 수정은 후속 작업. F-03b-3(제목 필수)은 디스코드 정책이며, 대안은 후속 브레인스토밍. TD-03a-1·2는 기술 부채.
7. 미검증 범위: 디스코드 실제 첨부 한도(M7은 보수 상수 확인만), 장기 운영 중 재시작 뒤 슬래시 동기화 창과 방 추가가 겹칠 때(F-03b-2).
8. 푸시: 불필요. 운영 설치는 로컬 커밋 P로 조립했고, 공개 main에는 디스코드가 이미 있다. 개발 main 문서 커밋은 로컬 계획 기록이다.

## 검증 판정: HEJO-DISCORD TASK-05 (작업 ca0a8db5) — 검증 5회 (2026-11-25, handoff-task05 1판)

1. 판정: **부분 완료**. 코드와 운영 적용은 충족했다. 사장 실물 M11(휴대폰 알림)과 공개 R 푸시가 남았다.
2. 검증 조건: 교차 모델(계획·검증 Claude, 구현 Codex), 다른 대화. 대상은 Q `7617b0d76dd3f21765e27d9a7f87e3454afdbac1`(운영판, P 위)와 R `c22e6774604398f84351d69dd926ba3510d31aa2`(공개, `38885c6` 위). 구현 보고는 `.build/discord-follow/impl-report-task05.md`다.
3. 설계 적합성(4.2): 충족한다. 사장 추가는 본문 발신 뒤·첨부 전 `_follow` 한 곳에서 한다. (tag, post)는 await 전에 미리 예약하고 실패하면 해제해 다음에 다시 시도하며, 로그는 종류만 남긴다. 예외는 위로 올리지 않는다. 다른 경로·규격·기록장은 건드리지 않았고 바뀐 파일은 2개뿐이다.
4. 직접 확인한 것:
   - `git show c22e677` diff를 읽었다(gate/discord.py +18). `_send_message` 안의 `pair` 변수(문맥 7행)를 그대로 쓴다. 두 파일의 blob이 Q와 R에서 같다(5c856ebc, 834e28ee). R 트리는 깨끗하다.
   - 직접 실행(수준 2): R에서 Hermes 시험 환경으로 `pytest tests/acceptance/test_discord.py tests/acceptance/test_telegram.py` → 종료 0, **87 passed**(AT-HD-46 포함). 로그는 R worktree의 `.build/verify-task05.log`다.
   - 운영 실측(수준 3): `~/.hermes/plugins/hejo` → `7617b0d76dd3-discord-follow` 릴리스이고 RELEASE = Q다. capabilities는 history-v1이다. 게이트웨이 로그에 22:51:16 슬래시 동기화 건너뜀, 22:51:24 `✓ discord connected`가 있고 `discord_follow_failed`는 없다.
   - 구현 로그 대조: Q pytest 종료 0(208), Google validate 0, Q·R scan 0, 변이 시험(호출 누락 시 AT-HD-46 실패) 확인.
   - 원격: `github/main` = `38885c6`(안내 문서는 이미 푸시됨). R은 빨리 감기로 올릴 수 있다.
5. 지적: 없다. 남은 것은 M11(사장)과 R 푸시 승인이다.
6. 원인 분류: 해당 없음(남은 조건은 사용자 차례다).
