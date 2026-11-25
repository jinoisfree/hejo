# 설계 인계: HEJO-DISCORD / TASK-05 사장 알림 — 글 묶음 참여자 추가 (1판, 2026-11-25)

```text
[설계 인계: HEJO-DISCORD TASK-05 / hejo가 보낸 포럼 글 묶음에 사장을 참여자로 추가]
0. 기준: 운영판 P = 8287d8a50c837bf4c29c534181be60df976d5efc(worktree hejo-discord-ops-c2-20261125, 현재 운영 릴리스
   8287d8a50c83-discord). 공개 줄 = 38885c6d1f9390225c3d5c2e38915fa50b541ce5(worktree hejo-discord-guide-20261125,
   github/main cad31dc 위 안내 문서 커밋, 푸시 승인 대기). 두 줄의 gate/discord.py(blob 229ad811)·tests/acceptance/
   test_discord.py(blob a8e35053)는 같다 → 같은 변경을 두 줄에 적용. 승인: 사장 2026-11-25("1은 옴 2는 안 옴" 진단 뒤 수정 진행).
   운영 모드: 연합개발.
1. 공식 문서: spec.md REQ-HD-05.AC-09(새), design.md 4·5절(발신), tasks.md TASK-05, 수락 시험 AT-HD-46·M11,
   운영 적용 선례 handoff-task03b.md(이번에는 의존성 설치 없음).
2. 요구: 문이 웹후크로 글 묶음(post)에 보낸 뒤, 짝 정보의 사장 계정(`pair['user_id']`)을 그 글 묶음의 참여자로 추가한다.
   진단 근거(사장 실물): 폰에서 사장이 만든 포스트는 직원 답 알림이 오고, hejo가 만든 포스트는 오지 않는다 → 디스코드는
   글 묶음 안 글을 참여자에게만 알린다.
3. 유지할 계약: AC-01~08 전부(발신 순서·내용·멘션 해제·sent.jsonl·작성 중), 웹후크 토큰 비저장, 로그는 종류만,
   기록장 레코드 종류 불변, 앱 프레임 불변, 공개 규격(schemas) 불변.
4. 흐름·책임: gate/discord.py `_send_message`에서 본문 통(chunk) 발신이 끝나 `post`가 정해진 직후(첨부 발신 전),
   한 함수(예: `_follow(post, tag)`)가 `_bot.http.add_user_to_thread(snowflake(post), snowflake(pair['user_id']))`를
   부른다(작성 중 표시가 이미 `bot.http.send_typing`을 쓰는 것과 같은 수준의 의존). 메모리 집합(태그·post)으로 프로세스당
   글 묶음 하나에 성공 1회만. 예외는 잡아서 `log.warning('discord_follow_failed kind=%s', type(exc).__name__)`, 집합에
   넣지 않음(다음 발신 때 재시도), 예외를 올리지 않음. 짝이 바뀌면(태그 다름) 새로 추가.
5. 경로 판정: 추가(새 호출 하나). 기존 경로 유지.
6. 위험도: 일반(외부 API 호출 하나 추가, 실패가 발신을 막지 않음, 되돌리기 = 이전 릴리스). 증거: 수준 2(대역 AT-HD-46),
   운영 3(게이트웨이 로그), 실물 4(사장 M11).
7. 변경 성격: 의미 변경(알림 대상 추가). 비교: AT-HD-31 등 기존 발신 시험 무수정 통과.
8. 수락 시험: AT-HD-46(tests/acceptance/HEJO-DISCORD.md, 구현 담당이 test_discord.py에 코드로 옮김 — 기대값 변경 금지),
   M11(사장). 가짜 봇(test_discord.py 134행 `self.http = SimpleNamespace(send_typing=...)`)에 `add_user_to_thread` 기록을 더한다.
9. 작업 범위와 절차(증거: main 작업 폴더 .build/discord-follow/, 보고서 .build/discord-follow/impl-report-task05.md):
   (1) 운영판: worktree hejo-discord-ops-c2-20261125(브랜치 hejo-discord-ops-c2-20261125, HEAD = P)에서 gate/discord.py와
       tests/acceptance/test_discord.py만 고쳐 커밋 Q(git commit --only). 깨끗한 트리.
   (2) 공개 줄: worktree hejo-discord-guide-20261125(HEAD = 38885c6)에 같은 두 파일 변경을 적용해 커밋 R. Q와 R의 두 파일
       blob이 같아야 한다.
   (3) 시험(Q, R 각각, TASK-03a 3판 9(4)와 같은 Hermes 시험 환경 + HEJO_TEAM_KIT_LIB는 운영판만):
       `pytest tests/acceptance/test_discord.py tests/acceptance/test_telegram.py tests/acceptance/test_slack_move_gate.py` 종료 0
       (discord 49 이상), Q는 `gate/tests/test_telegram_comments.py`도. 두 줄 모두 runtime Python `scripts/scan_private.py` 종료 0.
       Q는 `install/check_google_compat.py --component hejo --target <Q 트리> --validate-build` 종료 0.
   (4) 운영 적용(Q): handoff-task03b.md 절차를 따르되 (4a) 의존성 설치는 하지 않는다. 사전 확인(유휴·링크 6개 = P 릴리스),
       `install/hejo-release /Users/Shared/hejo-releases/<Q 앞 12자>-discord-follow/hejo`, 조립본 import 확인, 내림(메일 신호 →
       gateway), 보호 파일 해시 전후 기록, 새 릴리스 hejo-install --home <루트 홈> 1회, 올림(gateway → 메일 신호).
       확인: 링크·RELEASE = Q, capabilities history-v1, 재시작 뒤 discord·hejo·telegram 연결, 새 ERROR 0, 허브 PID 불변,
       슬래시 동기화 건너뜀 로그(F-03b-2 창 회피 확인). 롤백: P 릴리스 8287d8a50c83-discord의 hejo-install 루트 1회.
   (5) 공개 푸시는 하지 않는다(계획 담당 검증 뒤 사용자 승인).
   금지: 다른 파일 수정, .env·config·금고 열람, 허브·team-kit·앱 변경, pm·pip 설치, 디스코드 글·채널 만들기, 메시지 발송, push.
   병렬 갈래: 없음(갈래 3개 미만: 같은 변경을 두 줄에 적용하고 운영 적용은 Q에 의존).
10. 가정·미확정:
    - [확인] discord.py 2.7.1 `HTTPClient.add_user_to_thread(channel_id, user_id)`(http.py 1355), 봇 권한에 스레드 관리 있음(사장 초대 때).
    - [가정] 웹후크가 만든 새 글 묶음의 첫 글(직원이 시작한 스레드)은 채널 "모든 메시지" 설정으로 새 포스트 알림이 간다.
      첫 글 뒤 참여자가 되므로 이후 답은 알림. M11에서 확인, 아니면 보고.
    - 이미 만들어진 글 묶음은 다음 발신 때 자동 추가된다(사장이 손으로 팔로우하지 않아도 됨).
11. 사용자 확인: 위 0번.
```
