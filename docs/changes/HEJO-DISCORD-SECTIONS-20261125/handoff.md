# 설계 인계: HEJO-DISCORD-SECTIONS TASK-01~03 / 디스코드 포럼을 섹션별 분류로

```text
0. 기준: 공개 base = github/main c22e6774604398f84351d69dd926ba3510d31aa2, 운영판 base = Q 7617b0d76dd3f21765e27d9a7f87e3454afdbac1
   (서버 릴리스 7617b0d76dd3-discord-follow). spec·design·수락 시험 3판(계획 검증 1·2회차 반영, plan-review.md), 2026-11-25, 결정 D-01~D-05 사용자 답. 고위험이므로 사용자가 이 계획을 보고
   구현 담당을 고른 것을 명시 승인으로 본다. 교차 모델(연합개발).
   착수 전: git fetch github. github/main이 c22e677에서 움직였으면 새 tip에서 시작하고, gate/discord.py·gate/server.py·
   schemas/hejo-wire-v1.json이 c22e677과 다르면 멈추고 보고한다. 서버 문 RELEASE가 7617b0d가 아니면 TASK-03 전에 멈춘다.
1. 공식 문서: docs/ARCHITECTURE.md 3·4절, docs/spec/current/hejo-discord.md(공개 줄), 이 폴더 spec.md·design.md·tasks.md,
   tests/acceptance/HEJO-DISCORD-SECTIONS.md, 참고 HEJO-DISCORD-20261124/handoff-task05.md 9(3)·9(4)(시험 환경·운영 설치 절차).
2. 요구와 수락 기준: REQ-DK-01~07(spec). 핵심: 앱이 계산한 배치를 discord_layout으로 보냄 → 문이 사본 layout.json 저장 →
   sync_channels가 섹션·DM 분류로 채널 배치(빈 섹션도 분류 유지, 사본에서 빠진 섹션·빈 hejo만 삭제), 실제 자식 수 기준 50개 한도와
   가득 찬 분류 맞바꿈(hejo 경유), 이름 순 정렬, 속도 제한은 retry_after 대기 후 재시도(3회) +
   실패 시 max(retry_after,60)초 뒤 재동기화 1개.
3. 유지할 계약: 기존 프레임·정의 전부(규격은 추가만), channels.json 기존 키·타입(category는 null 허용 — 이전 문 검사 통과),
   sent.jsonl·discord.json·settings.json 불변, 기록장 레코드 종류 불변, 사본 없을 때 동작(모두 hejo 분류) 그대로,
   hello.features 그대로, 웹후크 발신은 동기화 대기에 막히지 않음, 로그에 id·이름 없음.
4. 책임과 흐름: 섹션 규칙은 앱 SidebarLayout 한 곳(계산 함수 추가), 앱 DiscordState가 연결별로 보냄. 문은 받은 목록을
   그대로 배치(섹션 판정 없음). layout.json은 원본이 아닌 디스코드용 사본(문 단독 쓰기, 마지막 보고가 이김).
5. 기존 경로 판정: design 6절. hejo 단일 분류 = 교체(목적지 계산 하나로), 보관 이동·채널 만들기·이름 바꾸기 = 유지.
6. 위험도: 고위험(2판 재분류 — 영속 파일 모양 변경·새 파일, 동기화 잠금 안 대기·재예약의 동시성; spec 위험도 줄). 필요 증거:
   TASK-01·02 수준 2(롤백 호환 AT-DK-27 포함), TASK-03 설치 수준 3 + M1. 롤백: design 8절(직전 릴리스
   7617b0d76dd3-discord-follow의 hejo-install 루트 1회)과 롤백 뒤 확인(9(5)). 구현에 참여하지 않은 다른 모델의 최종 검증 전까지
   완료 판정은 최대 부분 완료다(구현 담당이 계획 담당과 같은 모델이면 보고에 적는다).
7. 변경 성격: 의미 변경. 비교: test_discord.py·test_telegram.py 무수정 통과, 사본 없을 때 AT-DK-07.
8. 수락 시험: AT-DK-01~30(문), AT-DK-50~54(앱), M1(구현 담당). 상태 명세 완료·코드 미작성. 구현 담당이 코드로 옮기며
   기대값·합격 기준 변경 금지(바꿔야 하면 멈춤). 가짜 객체 확장은 시험 문서 공통 절 범위에서 자유.
9. 작업 범위와 절차(증거: main 작업 폴더 .build/discord-sections/, 보고서 이 폴더 impl-report.md):
   (1) 공개 worktree ../.worktrees/hejo-discord-sections-public-20261125(브랜치 같은 이름, github/main tip에서)를 만든다.
       TASK-01: gate/discord.py(design 4절), gate/server.py 분배 목록에 discord_layout, schemas/hejo-wire-v1.json 정의 추가
       (design 3절), tests/acceptance/test_discord_sections.py(새), test_slack_move_gate.py AT-SM-02 해시 한 줄(+근거 주석 한 줄),
       docs/discord-setup.md의 분류 설명(6·100·112행 부근)을 새 동작으로. 커밋 A(git commit --only, 자기 경로만).
       TASK-02: app/Sources/SidebarLayout.swift·DiscordState.swift·연결 배선 파일, app/Tests/. 커밋 B.
   (2) 시험(공개 worktree, handoff-task05 9(3)과 같은 Hermes 시험 환경):
       pytest tests/acceptance/test_discord.py tests/acceptance/test_telegram.py tests/acceptance/test_slack_move_gate.py
       tests/acceptance/test_discord_sections.py 종료 0, bash scripts/test.sh(앱 포함) — 기존 실패 집합이 base와 같은지 비교,
       runtime Python scripts/scan_private.py 종료 0, bash app/scripts/build.sh 종료 0.
   (3) TASK-03 운영판: worktree ../.worktrees/hejo-discord-sections-ops-20261125(브랜치 같은 이름, 7617b0d에서)에 커밋 A의
       gate/discord.py·gate/server.py·schemas/hejo-wire-v1.json·tests/acceptance/test_discord_sections.py·
       tests/acceptance/test_slack_move_gate.py를 같은 blob으로 적용(운영판 test_slack_move_gate.py가 공개판과 다르면 해시 줄만
       바꾸고 보고). 앱·docs는 넣지 않는다. 커밋 Q2. 시험: (2)의 pytest + gate/tests/test_telegram_comments.py,
       install/check_google_compat.py --component hejo --target <Q2 트리> --validate-build, scan_private.py — 모두 종료 0.
   (4) 운영 적용(Q2): handoff-task05 9(4)와 같은 절차(의존성 설치 없음, 사전 확인, hejo-release로 <Q2 앞 12자>-discord-sections
       릴리스, 내림 → 보호 파일 해시 전후 → hejo-install 루트 1회 → 올림). 확인: 링크·RELEASE = Q2, 재시작 뒤 discord·hejo·
       telegram 연결, 새 ERROR 0, 허브 PID 불변, M1(layout.json 없음, channels.json 바이트 설치 전후 같음).
   (5) 롤백 뒤 확인(운영 롤백을 실제로 할 때만, 하면 보고): 링크·RELEASE = 7617b0d, 재시작 뒤 discord 연결, 다음 동기화에서
       channel_problem 없음(앱 상태 또는 로그 경고 0), channels.json의 channels 항목 수·채널 id 롤백 전후 같음(중복 생성 0),
       새 ERROR 0. 하나라도 어긋나면 멈추고 보고.
   (6) 공개 푸시·앱 릴리스(TASK-04)는 하지 않는다(계획 담당 검증 뒤 사용자 승인).
   금지: 위 파일 밖 수정, Hermes 본체·허브·team-kit·텔레그램 수정, .env·config·금고 열람, pip 설치, 디스코드에 손으로 글·
   채널·분류 만들기, 메시지 발송, push, 실제 서버 id·이름·경로를 시험·문서에 쓰기.
   병렬 갈래: 없음(갈래 3개 미만: TASK-02·03이 TASK-01에 의존).
10. 가정·미확정:
    - [가정] 실제 자식 수는 discord.py CategoryChannel.channels(캐시)로 센다. 캐시가 이동 직후 갱신되지 않으면 문이 이동 결과를
      반영해 세고, 방법이 없으면 멈추고 보고.
    - [가정] discord.py 2.7.1 RateLimited.retry_after, HTTPException.status==429(응답 retry_after). 설치된 소스로 확인, 다르면 멈춤.
    - [가정] 분류·채널 위치 변경은 discord.py edit(position=)로 가능. 문이 만들지 않은 채널의 상대 순서를 바꾸지 않는 방법이
      없으면 멈추고 보고.
    - [제안] 재시도 3회·재예약 하한 60초(spec 미확정 절).
11. 사용자 확인: 2026-11-25 진행 방식 연합개발, D-01~D-04 질문 도구 답(모두 추천안), D-05는 요청서 권장 채택.

[인계 전 점검]
- 공개 tip·운영판 Q의 문·규격 파일 동일 확인(spec 기준 절). 착수 때 0의 조건 재확인.
- G1 요구·결정 기록, G2 현황 근거(design 1절)·기존 경로 판정, G3 AC↔시험 연결(사전 독립 검토 = 계획 검증, 통과 전 보류),
  G4 위험·롤백·기준 커밋 — 통과.
```
