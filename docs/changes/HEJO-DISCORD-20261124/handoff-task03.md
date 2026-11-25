# 설계 인계: HEJO-DISCORD / TASK-03a 운영판 디스코드 이식 (2판, 2026-11-25 — 계획 검증 1회차 PR-01~03 반영: [plan-review](../ca0a8db5-9a01-4107-a5eb-58a76ef0bf7b/plan-review.md))

TASK-03(서버 적용)은 두 단계로 나눈다(사장 결정 2026-11-25 "운영판+디스코드 이식", [tasks.md](tasks.md) 결정 기록 D-03).
이 인계서는 **TASK-03a만** 허가한다. 운영 공항(`~/.hermes`)과 공용 릴리스 폴더에 쓰는 TASK-03b는 03a 검증과
사장 준비 완료 보고 뒤 별도 인계서(`handoff-task03b.md`)로 허가한다.

```text
[설계 인계: HEJO-DISCORD TASK-03a / 운영판 디스코드 이식]
0. 기준: 계획 문서 = 이 인계서를 담은 main 커밋. 이식 기준(운영판) = 632d0907d0dd2ccf665ecedb8fef268d157d5d5d
   (현재 서버 공용 릴리스의 RELEASE 값, 브랜치 role-workflow/google-disconnect-c20a9994). 이식할 디스코드 변경 =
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
4. 흐름: 운영판 632d090 → (f6ec800 diff 적용, 3b9da3d F-1 적용, AT-SM-02 해시) → 이식 커밋 P 확정(깨끗한
   트리) → 같은 P로 비교·전체 시험·Google 호환 검사·임시 위치 릴리스 조립. 서버 설치는 하지 않는다.
5. 경로 판정: 유지 — 운영판 경로 전부. 추가 — 디스코드 문(공개 main에 이미 있는 것과 같은 코드). 공개 main과 운영판의
   갈라짐(공개: 기록 전송 HISTORY / 운영: 텔레그램 댓글·Google 연결)은 이번에 합치지 않는다(사장 결정. 합치기는 별도 작업).
6. 위험도: 고위험(운영에 들어갈 코드, 인증·권한·데이터 무결성 — spec 첫 절). 필요한 증거 수준: 3(실제 Hermes 시험 환경
   Python으로 전체 시험·호환 검사·릴리스 조립 실행). 실물(4)은 TASK-03b 뒤 사장 M1~M10과 M6b(수락 시험 명세 실물 확인 절 전체).
7. 변경 성격: 의미 변경(디스코드 추가) 이식. 비교: 디스코드 19개 경로의 변경 줄이 검증본(236b017..f6ec800 + F-1)과 같음,
   그 밖의 경로는 632d090과 같음(AT-HD-60).
8. 수락 시험: AT-HD-60~63(아래 9번 절차와 짝), 기대값 출처 spec REQ-HD-09.AC-04와 verdict 4회 검증본.
   상태: 명세 작성(이 커밋), 코드 = 기존 test_discord.py·운영판 시험 재사용(새 시험 코드 없음), 실행 전.
9. 작업 범위와 절차(증거 로그는 main 작업 폴더의 추적 제외 .build/discord-ops/):
   (1) 작업 공간: 새 worktree(로컬 경로는 AGENTS.local.md), 브랜치 hejo-discord-ops-20261125, 시작점 632d090.
       공유 main 작업 폴더에서 merge·cherry-pick하지 않는다(다른 작업의 미커밋 변경이 있음).
   (2) 이식: f6ec800을 cherry-pick(계획 담당 사전 확인: git merge-tree로 236b017 기준 3자 병합 시 충돌은
       gate/README.md 1곳뿐 — 운영판 문구와 디스코드 절을 모두 남겨 정리). 이어 3b9da3d를 cherry-pick
       (단독 변경 2파일). 그 밖의 파일을 고치지 않는다. AT-SM-02 해시만 예외(3번).
   (2b) P 확정(PR-02): 허용된 수정(README 충돌 정리, AT-SM-02 해시)까지 모두 커밋한 뒤 `git status --porcelain`이
       빈 깨끗한 트리에서 `git rev-parse HEAD`를 P로 기록한다(메시지 예: "Add Discord forum support to the operating
       hejo line", git commit --only). 아래 (3)~(6)은 모두 이 P, 이 깨끗한 트리에서 실행한다. 시험 중 코드 수정이
       필요해지면 고치지 말고 멈춰 보고한다(고치면 새 P를 확정하고 (3)~(6)을 전부 다시 실행해야 하므로 계획 담당
       판단을 먼저 받는다).
   (3) AT-HD-60 비교: git diff --stat 632d090 P 가 디스코드 19개 경로뿐인지, 각 경로의 추가·삭제 줄이 검증본과 같은지
       (README 정리 줄과 AT-SM-02 해시 값 제외) 기록.
   (4) AT-HD-61: Hermes 시험 환경(메모: test-environment venv Python + runtime workspace를 PYTHONPATH,
       설치 금지·읽기 전용)으로 `python -m pytest tests/acceptance gate/tests -q -p no:cacheprovider`.
       종료 0이 기준. 실패가 있으면 같은 명령을 632d090(이식 전)에서 실행해 같은 실패인지 대조한다. 기준에서도 같은
       실패면 "기존 실패"로 목록과 함께 보고(합격 아님 — 계획 담당 판정). test_discord.py 48개·test_telegram.py·
       gate/tests/test_telegram_comments.py는 각각 따로도 실행해 결과를 적는다.
       `bash scripts/test.sh`(앱 빌드·앱 시험 포함)도 실행. 기존 불안정 AT-UC-32·설정 보호 검사 실패는 verdict 3·6회의
       기존 기술 부채 기준대로 기준판 대조와 함께 보고.
   (5) AT-HD-62: `"$PY" -I -B install/check_google_compat.py --component hejo --target <P 작업 트리> --validate-build`
       종료 0. 이어 `HEJO_PYTHON="$PY" install/hejo-release <.build/discord-ops/release-candidate/hejo>`(새 빈 경로,
       공용 폴더 아님) → `RELEASED` 와 종료 0, 조립본 RELEASE = P, 조립본 gate/에 discord.py·telegram_comments.py 둘 다,
       install/에 check_google_compat.py. 호환 검사가 디스코드 파일 때문에 실패하면(고정 파일 집합·지문 등)
       고치지 말고 멈춰 원인 줄과 함께 보고한다.
   (6) AT-HD-63: Hermes runtime venv Python으로 `scripts/scan_private.py` 종료 0.
   (7) 설치 경로 조사(읽기 전용, AT-HD-64의 준비): P의 install/hejo-install에서 "이미 운영판이 설치된 홈들을 새 불변
       릴리스 폴더로 바꾸는" 정상 경로(--upgrade-legacy가 아닌 경로)의 명령·대상 홈·영수증·링크 동작과 되돌리기 명령을
       코드 행 번호와 함께 impl-report에 적는다. **소스 판독만** 한다(PR-01: `hejo-install --check`도 `run`이
       check_google_compat.deployment_guard로 운영 홈의 잠금 파일을 만들고 배타 잠금을 잡는다 — 632d090
       install/hejo-install 837·853행, install/check_google_compat.py 659~676행). 운영 홈 대상 실물 검사는 03b 인계에서
       정한다. hejo-install·team-kit을 어떤 모드로도 운영 홈에 실행하지 않는다.
   (8) Hermes venv에 discord.py가 있는지 import만 확인(계획 담당 관측: 없음). 설치하지 않는다.
   (9) 보고: (2b)에서 최종 P를 기록한 뒤 추가 커밋을 만들지 않는다(cherry-pick 커밋과 (2b) 정리 커밋은 P 이전이라 허용). 보고서는 worktree에 커밋하지 않고 main 작업 폴더의 .build/discord-ops/impl-report-task03a.md(추적 제외)에 쓴다.
       계획 담당이 검증 때 impl-report.md로 옮긴다.
   금지: ~/.hermes 쓰기(설정·.env·config.yaml·금고·플러그인 링크), 공용 릴리스 폴더 쓰기, 게이트웨이
   재시작, hejo-install 실행(--check 포함, 운영 홈 대상), team-kit 실행, discord.py 설치, 비밀 파일 열기, 실제 디스코드·텔레그램·Slack 메시지,
   Hermes 본체·ddots·운영 저장소 수정, 공개 main·운영판 브랜치 원본 변경, git push.
   병렬 갈래: 없음(갈래 3개 미만: 이식·검사가 한 커밋에 대한 직렬 절차).
10. 가정·미확정:
    - [확인] 지금 설치된 앱은 디스코드 설정 구역 문구를 담고 있다(실행 파일 문자열 검색, 2026-11-25).
      그래서 짝짓기에 앱 교체가 필요 없다고 본다. 화면 실물은 M1에서 확인.
    - [확인] 현재 공용 릴리스 gate/에 discord.py 없음, shared/hejo/discord 없음, Hermes runtime venv에 discord 모듈 없음.
    - [확인] Hermes는 DISCORD_BOT_TOKEN이 있으면 디스코드 플랫폼을 켜고 discord.py를 필요 시 자동 설치한다
      (hermes-agent gateway/config.py PLATFORM_TOKEN_ENV_NAMES·플러그인 플랫폼 활성 규칙, plugins/platforms/discord/
      adapter.py check_discord_requirements). 그래서 TASK-03b에서 config.yaml 편집이 필요 없을 가능성이 높다 —
      [미확정] 03b 계획에서 확정.
    - [미확정] 운영판 hejo-install의 정상 갱신 경로. (7) 소스 판독 결과로 03b를 설계한다. 03a 착수는 막지 않는다.
11. 사용자 확인: 사장이 2026-11-25 설치판(운영판+디스코드 이식)을 골랐다. 운영 쓰기는 이 작업에 없다.

[인계 전 점검]
- 632d090·f6ec800·3b9da3d 모두 로컬 저장소에 있음(계획 담당 git log 확인). 이식 충돌 예상 1곳(merge-tree).
- G1: REQ-HD-09.AC-04 추가, 범위·제외 범위 위. G2: 설치 원본 결정과 경로 판정 기록. G3: AT-HD-60~63 명세,
  계획 검증(계약7) 대기. G4: 고위험·증거 3, 운영 쓰기 없음(롤백 불필요 — 03b에서 정함).
```

## 사장 준비(03b 전, 병행)

디스코드 서버 만들기 → 커뮤니티 켜기 → 봇 만들기(Message Content Intent) → 초대(채널 관리·웹후크 관리·메시지 보내기·
스레드에서 보내기·공개 스레드 만들기·스레드 관리·기록 보기·파일·링크 첨부) → 기본 프로필 `.env`에 `DISCORD_BOT_TOKEN`
한 줄. 디스코드 허용 사용자·역할·채널·홈 채널 값은 넣지 않는다(닫힘 운영). 토큰은 다음 게이트웨이 재시작부터 쓰이므로
03b 적용 직전에 넣는 것을 권한다.
