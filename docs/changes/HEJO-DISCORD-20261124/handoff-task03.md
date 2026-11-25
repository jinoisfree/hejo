# 설계 인계: HEJO-DISCORD / TASK-03a 운영판 디스코드 이식 (3판, 2026-11-25 — 기준을 HEJO-HISTORY-OPS C2로 옮김(D-04, 검증 1회 V-03a-1·2). 2판: 계획 검증 PR-01~04 반영 [plan-review](../ca0a8db5-9a01-4107-a5eb-58a76ef0bf7b/plan-review.md), [verdict](../ca0a8db5-9a01-4107-a5eb-58a76ef0bf7b/verdict.md))

TASK-03(서버 적용)은 두 단계로 나눈다(사장 결정 2026-11-25 "운영판+디스코드 이식", [tasks.md](tasks.md) 결정 기록 D-03).
이 인계서는 **TASK-03a만** 허가한다. 운영 공항(`~/.hermes`)과 공용 릴리스 폴더에 쓰는 TASK-03b는 03a 검증과
사장 준비 완료 보고 뒤 별도 인계서(`handoff-task03b.md`)로 허가한다.

```text
[설계 인계: HEJO-DISCORD TASK-03a / 운영판 디스코드 이식]
0. 기준: 계획 문서 = 이 인계서를 담은 main 커밋. 이식 기준(운영판) = C2 6f4c4b85a20d708a96aceda05f0230e7dfe1bc35
   (HEJO-HISTORY-OPS TASK-01 검증 완료, 같은 작업 TASK-03으로 서버에 적용됨 — 현재 공용 릴리스 RELEASE 값과 같음,
   계획 담당 확인 2026-11-25). C2 = 632d090(Google 연결·텔레그램 댓글 운영판) + 기록 전송 이식 542e3ac + ICU 분리 6f4c4b8.
   구 기준 이식본 582067b(632d090 위)는 증거로만 보존하고 쓰지 않는다. 이식할 디스코드 변경 =
   f6ec80026fded21b46fe6ea62a45eeee08a39c22(부모 236b017, 기능 19개 파일) + 3b9da3d3007f62d4cbce8f4669691f4eb73fcc63의
   단독 변경(부모 e6673e0 대비 gate/discord.py·tests/acceptance/test_discord.py — 검증 3회 F-1 수정).
   둘 다 verdict 4회 검증 완료본. spec 2판 + REQ-HD-09.AC-04(이번 추가), design 2판 10절.
   승인: 사장 결정(2026-11-25, 진행 방식 연합개발·계획 검증 켜기, 설치판 = 운영판+디스코드). 운영 모드: 연합개발(교차 모델).
1. 공식 문서: spec.md REQ-HD-09, design.md 10절, tasks.md TASK-03a·D-03, 수락 시험 tests/acceptance/HEJO-DISCORD.md
   "운영판 이식" 절(AT-HD-60~64), 운영판 배포 기록 docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/deployment-handoff.md
   (설치 경로·hejo-install·check_google_compat 계약 — 읽기 전용 참고).
2. 요구와 수락 기준: REQ-HD-09.AC-04. 현재 운영판의 모든 기능(텔레그램 댓글 gate/telegram_comments.py, Google 연결
   install/check_google_compat.py·google-connection-support.json·hejo-install 최초 전환)을 그대로 두고, 디스코드 문만 더한
   커밋을 만든다. 디스코드 동작은 검증본과 같아야 한다(기대값 변경 없음).
3. 유지할 계약: 운영판의 gate·install·schemas 동작 전부, 통신 규격 기존 정의(추가만 — 검증 2회 B-1과 같은 규칙,
   AT-SM-02 해시는 운영판 규격 + 디스코드 6종 기준으로 다시 계산해 갱신 허가), check_google_compat 지원 선언
   (google-connection-support/1) 무변경, 앱의 Google 화면 무변경.
4. 흐름: 운영판 C2 6f4c4b8 → (f6ec800 diff 적용, 3b9da3d F-1 적용, AT-SM-02 해시) → 이식 커밋 P 확정(깨끗한
   트리) → 같은 P로 비교·전체 시험·Google 호환 검사·임시 위치 릴리스 조립. 서버 설치는 하지 않는다.
5. 경로 판정: 유지 — 운영판 경로 전부. 추가 — 디스코드 문(공개 main에 이미 있는 것과 같은 코드). 공개 main과 운영판의
   갈라짐(운영판에만 텔레그램 댓글·Google 연결)은 이번에 합치지 않는다(사장 결정. 합치기는 별도 작업).
6. 위험도: 고위험(운영에 들어갈 코드, 인증·권한·데이터 무결성 — spec 첫 절). 필요한 증거 수준: 3(실제 Hermes 시험 환경
   Python으로 전체 시험·호환 검사·릴리스 조립 실행). 실물(4)은 TASK-03b 뒤 사장 M1~M10과 M6b(수락 시험 명세 실물 확인 절 전체).
7. 변경 성격: 의미 변경(디스코드 추가) 이식. 비교: 디스코드 19개 경로의 변경 줄이 검증본(236b017..f6ec800 + F-1)과 같음,
   그 밖의 경로는 C2와 같음(AT-HD-60). 추가 대조: 공개 main의 디스코드 이식 4f0c7b5(기록 전송 위, 공개 verdict 8회 검증)와
   blob 비교 — 아래 9(2).
8. 수락 시험: AT-HD-60~63(아래 9번 절차와 짝), 기대값 출처 spec REQ-HD-09.AC-04와 verdict 4회 검증본.
   상태: 명세 작성(이 커밋), 코드 = 기존 test_discord.py·운영판 시험 재사용(새 시험 코드 없음), 실행 전.
9. 작업 범위와 절차(증거 로그는 main 작업 폴더의 추적 제외 .build/discord-ops-c2/):
   (1) 작업 공간: 새 worktree(로컬 경로는 AGENTS.local.md), 브랜치 hejo-discord-ops-c2-20261125, 시작점 C2 6f4c4b8.
       구 worktree hejo-discord-ops-20261125(582067b)는 건드리지 않는다. 증거는 .build/discord-ops-c2/.
       공유 main 작업 폴더에서 merge·cherry-pick하지 않는다(다른 작업의 미커밋 변경이 있음).
   (2) 이식: f6ec800을 cherry-pick. 계획 담당 사전 확인(git merge-tree --merge-base=236b017 6f4c4b8 f6ec800):
       내용 충돌 2곳 — gate/README.md(운영판 문구와 디스코드 절을 모두 남겨 정리), tests/acceptance/test_slack_move_gate.py.
       자동 병합된 schemas/hejo-wire-v1.json은 루트 oneOf에서 디스코드 참조가 기존 deadline 참조 **앞에** 들어가
       "추가는 뒤에만" 규칙(검증 2회 B-1)과 공개 검증본 순서에 어긋난다. 그래서 아래 두 파일은 공개 검증본 blob으로 맞춘다
       (C2의 두 파일 blob이 공개 디스코드 이식의 부모 0830054와 같으므로, 공개 4f0c7b5의 blob = C2 + 디스코드 추가 그대로):
         schemas/hejo-wire-v1.json → 4f0c7b5 blob 6072ac0d6f3b51cd76a8dd79e3fef29f4728702c(SHA-256 87aa0ca6…0ca8)
         tests/acceptance/test_slack_move_gate.py → 4f0c7b5 blob 82453cb83aba62449dbe3ead6bc2c21fc1dd67d8(AT-SM-02 = 87aa0ca6…0ca8)
       (`git checkout 4f0c7b5 -- <두 경로>`). 이어 3b9da3d를 cherry-pick(단독 변경 2파일). 그 밖의 파일을 고치지 않는다.
       계획 담당 사전 대조(병합 트리 + F-1 기준, 확정 기대값): 아래 12개 경로의 P blob은 공개 4f0c7b5와 같아야 한다 —
       gate/server.py, gate/rooms.py, gate/discord.py, schemas/hejo-wire-v1.json, tests/acceptance/test_discord.py,
       tests/acceptance/test_slack_move_gate.py, app/Sources/DiscordState.swift·PetSettingsWindow.swift·SettingsPages.swift,
       app/Tests/DiscordTests.swift·TelegramTests.swift·legacy_feature_fixture.py. 나머지 7개(gate/README.md·__init__.py·
       adapter.py, app/Sources/AppDelegate.swift·ConversationController.swift·GateClient.swift, app/Tests/TestMain.swift)는
       운영판 문맥 때문에 공개와 다를 수 있으며 변경 줄 비교(3)로 확인한다.
   (2b) P 확정(PR-02): 허용된 수정(README 충돌 정리, 위 두 파일 맞춤)까지 모두 커밋한 뒤 `git status --porcelain`이
       빈 깨끗한 트리에서 `git rev-parse HEAD`를 P로 기록한다(메시지 예: "Add Discord forum support to the operating
       hejo line", git commit --only). 아래 (3)~(6)은 모두 이 P, 이 깨끗한 트리에서 실행한다. 시험 중 코드 수정이
       필요해지면 고치지 말고 멈춰 보고한다(고치면 새 P를 확정하고 (3)~(6)을 전부 다시 실행해야 하므로 계획 담당
       판단을 먼저 받는다).
   (3) AT-HD-60 비교: git diff --stat 6f4c4b8 P 가 디스코드 19개 경로뿐인지, 각 경로의 추가·삭제 줄이 검증본과 같은지
       (README 정리 줄, 규격 참조 순서, AT-SM-02 해시 값 제외) 기록. (2)의 12개 경로 blob 일치를 git rev-parse로 기록.
       규격은 JSON으로 C2 대비 추가가 디스코드 $defs 6종과 세 oneOf 뒤 추가뿐인지 확인.
   (4) AT-HD-61: Hermes 시험 환경으로 `python -m pytest tests/acceptance gate/tests -q -p no:cacheprovider
       --basetemp=$(mktemp -d /tmp/hdo.XXXX)/t`. 환경(설치 금지·읽기 전용, HEJO-HISTORY-OPS handoff 42~43행과 같음):
       PY_T = ~/.hermes/installs/*/test-environment/gen-*/venv/bin/python, PYTHONPATH = 실행 환경 workspace +
       실행 환경 venv site-packages(구 회차 V-03a-2: 이것 없이는 telegram 모듈 수집 실패). 실제 경로는 착수 때 확인·기록.
       종료 0이 기준. 실패가 있으면 같은 명령·환경으로 C2 6f4c4b8(이식 전)에서 실행해 같은 실패인지 대조한다. 기준에서도 같은
       실패면 "기존 실패"로 목록과 함께 보고(합격 아님 — 계획 담당 판정). test_discord.py 48개·test_telegram.py·
       gate/tests/test_telegram_comments.py는 각각 따로도 실행해 결과를 적는다.
       `bash scripts/test.sh`(앱 빌드·앱 시험 포함)도 실행. 기존 불안정 AT-UC-32·설정 보호 검사 실패는 verdict 3·6회의
       기존 기술 부채 기준대로 기준판 대조와 함께 보고.
   (5) AT-HD-62: `"$PY" -I -B install/check_google_compat.py --component hejo --target <P 작업 트리> --validate-build`
       종료 0. 이어 `HEJO_PYTHON="$PY" install/hejo-release <.build/discord-ops-c2/release-candidate/hejo>`(새 빈 경로,
       공용 폴더 아님) → `RELEASED` 와 종료 0, 조립본 RELEASE = P, 조립본 gate/에 discord.py·telegram_comments.py 둘 다,
       gate/에 history.py, install/에 check_google_compat.py. 조립본 gate를 실행 환경 Python(PYTHONPATH = 조립본 부모 +
       runtime workspace)으로 `import gate.server` 성공, `gate.check_requirements()` True(HEJO-HISTORY-OPS AC-04와 같은
       방식 — discord.py가 없어도 문이 떠야 한다). 호환 검사가 디스코드 파일 때문에 실패하면(고정 파일 집합·지문 등)
       고치지 말고 멈춰 원인 줄과 함께 보고한다.
   (6) AT-HD-63: Hermes runtime venv Python으로 `scripts/scan_private.py` 종료 0.
   (7) 설치 경로: `git diff --stat 632d090 P -- install`이 빈 출력인지 확인한다(빈 출력이면 구 회차 소스 판독
       .build/discord-ops/impl-report-task03a.md "정상 갱신 경로 소스 판독"과 HEJO-HISTORY-OPS TASK-03이 실제로 쓴 루트 1회
       전환 절차가 그대로 유효). 비어 있지 않으면 바뀐 줄을 판독해 적는다. **소스 판독만** 한다(PR-01: `hejo-install --check`도 `run`이
       check_google_compat.deployment_guard로 운영 홈의 잠금 파일을 만들고 배타 잠금을 잡는다 — 632d090
       install/hejo-install 837·853행, install/check_google_compat.py 659~676행). 운영 홈 대상 실물 검사는 03b 인계에서
       정한다. hejo-install·team-kit을 어떤 모드로도 운영 홈에 실행하지 않는다.
   (8) Hermes venv에 discord.py가 있는지 import만 확인(계획 담당 관측: 없음). 설치하지 않는다.
   (9) 보고: (2b)에서 최종 P를 기록한 뒤 추가 커밋을 만들지 않는다(cherry-pick 커밋과 (2b) 정리 커밋은 P 이전이라 허용). 보고서는 worktree에 커밋하지 않고 main 작업 폴더의 .build/discord-ops-c2/impl-report-task03a.md(추적 제외)에 쓴다.
       계획 담당이 검증 때 impl-report.md로 옮긴다.
   금지: ~/.hermes 쓰기(설정·.env·config.yaml·금고·플러그인 링크), 공용 릴리스 폴더 쓰기, 게이트웨이
   재시작, hejo-install 실행(--check 포함, 운영 홈 대상), team-kit 실행, discord.py 설치, 비밀 파일 열기, 실제 디스코드·텔레그램·Slack 메시지,
   Hermes 본체·ddots·운영 저장소 수정, 공개 main·운영판 브랜치 원본 변경, git push.
   병렬 갈래: 없음(갈래 3개 미만: 이식·검사가 한 커밋에 대한 직렬 절차).
10. 가정·미확정:
    - [확인] 지금 설치된 앱은 디스코드 설정 구역 문구를 담고 있다(실행 파일 문자열 검색, 2026-11-25).
      그래서 짝짓기에 앱 교체가 필요 없다고 본다. 화면 실물은 M1에서 확인.
    - [확인] 현재 공용 릴리스(C2) gate/에 discord.py 없음, shared/hejo/discord 없음, Hermes runtime venv에 discord 모듈 없음.
    - [확인] Hermes는 DISCORD_BOT_TOKEN이 있으면 디스코드 플랫폼을 켜고 discord.py를 필요 시 자동 설치한다
      (hermes-agent gateway/config.py PLATFORM_TOKEN_ENV_NAMES·플러그인 플랫폼 활성 규칙, plugins/platforms/discord/
      adapter.py check_discord_requirements). 그래서 TASK-03b에서 config.yaml 편집이 필요 없을 가능성이 높다 —
      [미확정] 03b 계획에서 확정.
    - [확인] 운영판 정상 갱신 경로: HEJO-HISTORY-OPS TASK-03이 루트 1회 hejo-install 기본 모드로 C2를 적용했다(verdict 4회).
      03b는 그 절차를 따른다. 단 링크 루프 뒤 단계 실패의 자동 롤백 부재(구 보고 hejo-install 907~911행)를 03b에 반영한다.
11. 사용자 확인: 사장이 2026-11-25 설치판(운영판+디스코드 이식)을 골랐다. 운영 쓰기는 이 작업에 없다.

[인계 전 점검]
- 6f4c4b8·f6ec800·3b9da3d·4f0c7b5 모두 로컬 저장소에 있음. 이식 충돌 예상 2곳 + 규격 순서 1곳(merge-tree), 처리 규칙은 9(2).
- G1: REQ-HD-09.AC-04 추가, 범위·제외 범위 위. G2: 설치 원본 결정과 경로 판정 기록. G3: AT-HD-60~63 명세,
  계획 검증(계약7) 대기. G4: 고위험·증거 3, 운영 쓰기 없음(롤백 불필요 — 03b에서 정함).
```

## 사장 준비(03b 전, 병행)

디스코드 서버 만들기 → 커뮤니티 켜기 → 봇 만들기(Message Content Intent) → 초대(채널 관리·웹후크 관리·메시지 보내기·
스레드에서 보내기·공개 스레드 만들기·스레드 관리·기록 보기·파일·링크 첨부) → 기본 프로필 `.env`에 `DISCORD_BOT_TOKEN`
한 줄. 디스코드 허용 사용자·역할·채널·홈 채널 값은 넣지 않는다(닫힘 운영). 토큰은 다음 게이트웨이 재시작부터 쓰이므로
03b 적용 직전에 넣는 것을 권한다.
