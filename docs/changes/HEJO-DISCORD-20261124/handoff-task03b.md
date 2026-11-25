# 설계 인계: HEJO-DISCORD / TASK-03b 서버 적용 (1판, 2026-11-25)

선례이자 절차 원본: [HEJO-HISTORY-OPS handoff-task03.md 2판](../HEJO-HISTORY-OPS-20261125/handoff-task03.md).
같은 설치 경로(루트 1회 hejo-install 기본 모드)로 이미 성공했다(그 작업 verdict 4회). 아래는 **다른 점만** 정하며, 적지 않은
절차·금지·증거 규칙은 선례를 그대로 따른다.

```text
[설계 인계: HEJO-DISCORD TASK-03b / 운영 문을 P(C2+디스코드)로 갱신하고 Hermes 디스코드를 켠다]
0. 기준: P = 8287d8a50c837bf4c29c534181be60df976d5efc(worktree hejo-discord-ops-c2-20261125, TASK-03a 검증 2회 완료,
   docs/changes/ca0a8db5-9a01-4107-a5eb-58a76ef0bf7b/verdict.md). 현재 운영 = 공용 릴리스 6f4c4b85a20d-history-ops
   (RELEASE = C2 6f4c4b85…) — 되돌리기 원본. 운영 모드: 연합개발.
   승인: 사장 2026-11-25 — 운영판+디스코드 이식(D-03), 디스코드 채널 세팅 요청, 준비 완료(서버·커뮤니티·봇·초대,
   기본 프로필 .env에 DISCORD_BOT_TOKEN 저장 "저장됨"). 설치기 보호 파일 동작은 HEJO-HISTORY-OPS D-04와 같은 범위로 허가.
1. 공식 문서: spec.md REQ-HD-09.AC-01·02, design.md 10절(적용 전 기록·복원), tasks.md TASK-03b,
   수락 시험 AT-HD-64, 선례 인계서(위 링크)와 그 증거 .build/history-ops/task03/(preflight.py·operation-v2.jsonl 재사용 가능).
2. 요구: 운영 문이 P로 돌고, Hermes 디스코드 플랫폼이 연결되며(닫힘 운영), hejo·텔레그램·기존 플랫폼 연결과
   기록 전송(capabilities 200·history-v1)이 유지된다.
3. 유지할 계약: 선례 3번 전부 + 디스코드 허용 값 없음(닫힘 운영 — spec 설계 2절). 에이전트는 .env·config.yaml을 열지 않는다.
4. 흐름: 사전 확인 → P로 새 불변 릴리스 → 서비스 내림 → (Hermes 공식) 디스코드 의존성 설치 → 루트 1회 hejo-install →
   서비스 올림 → 확인. 재시작은 1회(되돌리기 제외).
5. 경로 판정: 교체 — 링크가 C2 릴리스에서 P 릴리스로. C2·round21 폴더 보존. Hermes venv에 discord extra 추가(유지 — design 10절:
   롤백 때 남겨 둠).
6. 위험도: 고위험(운영 게이트웨이 재시작, 새 외부 플랫폼 연결, 짝짓기 인증). 증거 수준 3(운영 응답·로그) + 4(사장 M1~M10·M6b).
7. 변경 성격: 의미 변경(디스코드 창 켜기).
8. 수락 시험: AT-HD-64 = 아래 (6)의 확인 항목. 실물은 tests/acceptance/HEJO-DISCORD.md 실물 확인 절(M1~M10·M6b, 사장).
9. 절차(증거: main 작업 폴더 .build/discord-ops-c2/task03b/, 0600, 비밀 값·토큰·id 원문 기록 금지):
   (1) 사전 확인(읽기만): P worktree HEAD = P·트리 깨끗. 설치된 링크 6개 대상 = C2 릴리스, 루트 영수증 해시, 서비스 2개 상태,
       허브 PID, 진행 중 턴·작업 0(선례 preflight와 같은 방법). 유휴가 아니면 멈춘다(사장이 재시작을 지시하면 그때 진행).
       .env는 **키 이름만**: `grep -E '^(DISCORD_|GATEWAY_ALLOW_ALL_USERS|GATEWAY_ALLOWED_USERS)' <루트>/.env | cut -d= -f1`
       → DISCORD_BOT_TOKEN 하나만 있어야 한다. 다른 DISCORD_* 또는 GATEWAY_ALLOW* 이름이 있으면 멈추고 보고(닫힘 운영 위반 가능).
       디스코드 플랫폼이 config.yaml에서 꺼져 있는지·허용 값이 있는지는 파일을 열지 말고 Hermes 읽기 명령(예: `hermes config`·
       `hermes gateway status` 등 값 마스킹 출력)이 있으면 그 출력의 이름·상태만 기록한다. 그런 명령이 없으면 [미확인]으로 적고 계속한다.
       Hermes 의존성 상태 기록: `hermes pm status`, 실행 환경 Python으로 설치 꾸러미 목록(importlib.metadata 이름==판) → pip-before.txt.
   (2) 릴리스: HEJO_PYTHON=<실행 환경 Python> <P 트리>/install/hejo-release /Users/Shared/hejo-releases/8287d8a50c83-discord/hejo
       (새 빈 경로만). RELEASED·종료 0, RELEASE = P, 조립본에 discord.py·history.py·telegram_comments.py.
       실행 환경 Python으로 조립본 import gate.server·check_requirements() True.
   (3) 내림: 선례와 같은 순서(메일 신호 → gateway). 앱은 건드리지 않는다.
   (4a) 디스코드 의존성(Hermes 공식 방법): `hermes pm install --extra discord` 1회, 종료 코드·출력 요약 기록(토큰 무관).
        뒤 `hermes pm status`·꾸러미 목록 → pip-after.txt, before와 비교해 새로 생긴·바뀐 꾸러미 목록 기록.
        discord.py 2.7.1 외에 기존 꾸러미의 판이 바뀌었으면 기록하고 계속하되 보고서에 표시한다. 명령 실패 시: 되돌릴 것 없음 —
        (4b) 이후를 진행해 hejo는 P로 올리고(디스코드 없이도 문은 뜸), 디스코드 미연결로 보고한다.
        실행 환경 Python 경로가 바뀌었으면(새 generation) 이후 단계는 새 경로를 쓰고 기록한다.
   (4b) 전환: 선례 (4)와 같음 — 전후 보호 파일 해시, "/Users/Shared/hejo-releases/8287d8a50c83-discord/hejo/install/hejo-install"
        --home "<루트 홈>" 기본 모드 1회. 멈춤 조건도 선례와 같음.
   (5) 올림: gateway → 메일 신호.
   (6) 확인(AT-HD-64):
       - 모든 설치 링크·영수증이 P 릴리스, 공용 RELEASE = P. capabilities 200·history-v1(curl).
       - 게이트웨이 로그(재시작 이후 줄만): hejo·텔레그램·기존 플랫폼 연결, 디스코드 어댑터 연결 성공(봇 로그인), 새 ERROR/Traceback 0.
         Hermes의 "허용 사용자 없음" 류 경고 1회는 닫힘 운영의 정상(설계 2절 `_is_allowed_user` 닫힘 기본값).
       - 로그에 토큰·서버 id·사용자 id·짝 코드가 hejo 로거 줄에 없음(NFR-HD-04).
       - shared/hejo/discord/는 짝짓기 전이라 없거나 settings만 있어도 정상. 채널은 만들지 않는다(짝짓기·켜기 뒤 문이 만든다).
       - 허브 PID 불변.
   (7) 되돌리기(아래 [롤백]).
   금지: 선례 금지 전부(허브·team-kit·앱 교체·Hermes 본체·비밀 파일 열람·메시지 발송·push·코드 수정) + .env 수정(토큰 제거는 사장),
   `hermes pm install`의 다른 extra나 pip 직접 사용, 디스코드에서 채널·글 만들기, 짝짓기 코드 발급(사장 M1).
   병렬 갈래: 없음(운영 단일 절차).
10. 가정·미확정:
    - [확인] Hermes는 DISCORD_BOT_TOKEN이 있으면 디스코드를 켜고(gateway/config.py 플러그인 플랫폼 활성 규칙), 의존성은
      pm extra "discord"(pyproject discord.py[voice]==2.7.1)다. lazy install은 새 generation을 만들고 재시작을 요구할 수 있어
      (pm/extras.py ensure_import) 내린 상태에서 미리 설치한다.
    - [가정] config.yaml에 디스코드 허용 값이 없다(사장이 .env에 넣지 않았고 키 이름 확인으로 .env 쪽은 확인). config 쪽은
      앱 상태 "Hermes 디스코드 허용이 열려 있음" 없음(M10)으로 실물 확인.
    - [확인] 설치된 앱에 디스코드 설정 구역이 있다(실행 파일 문자열). 짝짓기는 앱에서 사장이 한다.
11. 사용자 확인: 위 0번 승인. 이 인계서가 이번 운영 쓰기의 허가다(AGENTS.md 운영 공항 규칙: 인계서 허가 + 롤백 절차).

[롤백]
- 조건: (6)의 hejo·기록 전송·기존 플랫폼 확인 실패, 또는 전환 멈춤 조건. (디스코드만 연결 안 됨은 롤백 조건이 아니다 — 보고.)
- 절차: 내림 → "/Users/Shared/hejo-releases/6f4c4b85a20d-history-ops/hejo/install/hejo-install" --home "<루트 홈>" 1회 →
  올림 → 링크·영수증이 (1) 기록과 같고 capabilities 200·기존 플랫폼 연결 확인. P 릴리스 폴더는 지우지 않는다.
  설치기의 링크 루프 뒤 단계(홈 채널·admin) 실패에는 자동 롤백이 없다(hejo-install 907~911행) — 그 경우 위 절차로 되돌린다.
- 디스코드 플랫폼 자체가 게이트웨이를 불안정하게 하면: 사장에게 .env의 DISCORD_BOT_TOKEN 줄 삭제를 요청 → 재시작 1회.
  discord extra는 남겨 둔다(design 10절). 되돌리기도 실패하면 더 손대지 말고 상태를 기록해 보고한다.

[인계 전 점검]
- P 검증 완료(03a 검증 2회). 되돌리기 원본 C2 릴리스 존재(현재 링크 대상). .env 키 이름 DISCORD_BOT_TOKEN 1개(계획 담당 확인).
```
