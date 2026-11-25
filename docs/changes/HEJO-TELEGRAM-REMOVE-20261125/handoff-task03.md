# 설계 인계: HEJO-TELEGRAM-REMOVE / TASK-03 서버 적용 (1판, 2026-11-26)

절차 원본: [design.md](design.md) 4절(0~10, [롤백]). 설치·내림·올림 방법의 선례: [HEJO-DISCORD handoff-task03b.md](../HEJO-DISCORD-20261124/handoff-task03b.md)
9(1)(3)(4b)(5)·[롤백], [handoff-task05.md](../HEJO-DISCORD-20261124/handoff-task05.md) 9(4), 원본 [HEJO-HISTORY-OPS handoff-task03.md](../HEJO-HISTORY-OPS-20261125/handoff-task03.md)
(유휴 확인·내림/올림 순서·보호 파일 해시). 아래는 이번 작업에 정해진 값과 다른 점만 적는다.

```text
[설계 인계: HEJO-TELEGRAM-REMOVE TASK-03 / 서버 문을 Q로 바꾸고 Hermes 텔레그램을 끄고 hejo 텔레그램 자료를 백업 뒤 삭제]
0. 기준: Q = adf54d76c967707078f19c7dab09d8a50f44d489(worktree ../.worktrees/hejo-telegram-remove-ops-20261125,
   TASK-02 검증 완료 — verdict.md 2회). 현재 운영 = 공용 릴리스 7617b0d76dd3-discord-follow(RELEASE 7617b0d…, 설치 링크 6개가
   그 gate를 가리킴, 2026-11-26 계획 담당 읽기 확인) — 되돌리기 원본. 운영 모드: 연합개발.
   승인: 사장 2026-11-25 브레인스토밍(서버 포함·자료 삭제), 2026-11-26 "진행해"(TASK-03 허가).
1. 공식 문서: spec.md REQ-HTR-07, design.md 4절, tasks.md TASK-03, 수락 시험 tests/acceptance/HEJO-TELEGRAM-REMOVE.md
   AT-HTR-40~44·M1(AT-HTR-45는 TASK-04 마지막).
2. 요구: 서버 문이 Q로 돌고, Hermes 텔레그램 플랫폼이 꺼지며, hejo 텔레그램 자료(금고 telegram.json, shared/hejo/telegram/)가
   백업된 뒤 원래 위치에서 사라진다. hejo·디스코드·slack·photon·기록 전송(capabilities 200)은 그대로.
3. 유지할 계약: 선례 3번 전부(보호 파일 동작 D-04 범위, 허브 무변경, 앱 무변경). .env·config.yaml·auth.json·금고 파일 내용을
   열거나 출력하지 않는다. 텔레그램 자료는 복사·해시·권한·크기만 다루고 내용 출력 금지.
4. 흐름: (0) 리허설 → (1) 사전 기록 → (2) Q 릴리스 → (3) 내림 → (4) 백업 → (5) 텔레그램 끄기 → (6) 설치 전환 →
   (7) 원본 삭제 → (8) 올림 → (9) 확인. 재시작 1회(되돌리기 제외). (5)는 반드시 (8) 올림 전(design 2절 순서 근거).
5. 경로 판정: 교체 — 링크가 7617b0d 릴리스에서 Q 릴리스로. 기존 릴리스 폴더 전부 보존. Hermes 설정에
   platforms.telegram.enabled=false 추가(.env 토큰은 그대로). 텔레그램 자료는 백업 폴더로 이동 개념(복사 → 해시 일치 → 원본 삭제).
6. 위험도: 고위험(운영 게이트웨이 재시작, 운영 자료 삭제, Hermes 설정 쓰기). 증거 수준 3(운영 응답·로그·해시) + 4(사장 M1).
7. 변경 성격: 의미 변경(텔레그램 제거).
8. 수락 시험: AT-HTR-43(리허설, 운영 전 필수), AT-HTR-40·41·42(확인), AT-HTR-44(롤백 시에만), M1(사장).
9. 절차(증거: 개발 main 작업 폴더 .build/telegram-remove/task03/, 디렉터리 0700·파일 0600, 비밀 값·토큰·id·자료 내용 기록 금지):
   (0) 리허설 AT-HTR-43: 임시 HERMES_HOME(0700, /tmp 아래 새 경로)에 가짜 hejo/telegram.json(0600)·
       shared/hejo/telegram/{settings.json,topics.json,sent.jsonl}(디렉터리 0700·파일 0600, 가짜 내용)을 만든다. 경로별 sha256·권한·
       목록과 `HERMES_HOME=<임시> hermes config get platforms.telegram.enabled` 출력을 기록 → 아래 (4)(5)(7)을 임시 홈에 실행 →
       [롤백]의 자료 복원·`HERMES_HOME=<임시> hermes config unset platforms.telegram.enabled` → 시작 기록과 전부 같아야 통과.
       모든 hermes 명령에 HERMES_HOME을 명시한다(운영 홈 접근 0). get/set/unset 하위 명령이 없거나 임시 홈에서 실패하면
       운영 단계로 가지 않고 멈춰 보고한다. 통과 뒤 임시 홈은 지운다(에이전트가 만든 것만).
   (1) 사전 기록(읽기만): 시스템 데이터 볼륨 여유 `df -h /System/Volumes/Data` ≥ 20 GiB(미만이면 멈춤 — HEJO-DISCORD-SECTIONS
       TASK-03이 디스크 부족으로 롤백된 전례). Q worktree HEAD = Q·트리 깨끗. 설치 링크 6개(루트 + 프로필 5개 plugins/hejo)
       대상과 공용 RELEASE가 **7617b0d**인지 확인 — 다르면(예: 다른 작업이 438b711495ae-discord-sections 등을 설치함) 멈추고 보고.
       루트 영수증 해시, 서비스 2개 상태, 허브 PID, gateway_state.json platforms 목록, 진행 중 턴·작업 0(선례 preflight 방법).
       유휴가 아니면 멈춘다. `hermes config get platforms.telegram.enabled` 출력(파일 열기 금지). 텔레그램 자료 경로별
       이름·크기·sha256·권한 비트(파일·디렉터리), 내용 출력 금지.
   (2) 릴리스: HEJO_PYTHON=<실행 환경 Python> <Q 트리>/install/hejo-release /Users/Shared/hejo-releases/adf54d76c967-telegram-remove/hejo
       (새 빈 경로만). 종료 0, RELEASE = Q 전체 해시, 조립본에 telegram*.py 0개·discord.py·history.py 있음.
       실행 환경 Python으로 조립본 import gate.server·check_requirements() True.
   (3) 내림: 선례와 같은 순서(메일 신호 → gateway). 앱·허브는 건드리지 않는다.
   (4) 백업: <루트 홈>/hejo/backups/telegram-remove-20261125/(0700)에 hejo/telegram.json과 shared/hejo/telegram/ 전체를 권한 보존 복사
       (cp -Rp 류). 원본과 백업의 경로별 sha256·권한 일치 기록. 불일치면 (5) 이후로 가지 않고 [롤백](올림만 하면 됨 — 아직 아무것도 안 바뀜).
   (5) `hermes config set platforms.telegram.enabled false` 1회 → `hermes config get platforms.telegram.enabled`로 반영 확인.
   (6) 전환: 보호 파일 전후 해시, "/Users/Shared/hejo-releases/adf54d76c967-telegram-remove/hejo/install/hejo-install" --home "<루트 홈>"
       기본 모드 1회. 멈춤 조건은 선례와 같음.
   (7) 원본 삭제: <루트 홈>/hejo/telegram.json, <루트 홈>/shared/hejo/telegram/ 만. 삭제 뒤 두 경로 없음·백업 존재 확인.
   (8) 올림: gateway → 메일 신호.
   (9) 확인(AT-HTR-40~42): 링크 6개·영수증·공용 RELEASE = Q. capabilities 200·history-v1(curl). gateway_state platforms에 telegram 없음,
       discord·hejo·프로필 hejo 5개·slack·photon 있음. 재시작 이후 로그 줄: 새 ERROR/Traceback 0, 텔레그램 어댑터 연결 줄 0,
       디스코드 봇 로그인 있음, Hermes "explicitly disabled" 경고 1회는 허용. hejo 로거 줄에 토큰·id 원문 없음. 허브 PID 불변.
       재시작 뒤 shared/hejo/telegram/이 다시 생기지 않았음.
   보고 뒤 사장 M1(디스코드 방 채널에 직원 앞 글 1개 → 앱·디스코드에 답)을 요청한다(에이전트는 메시지를 보내지 않음).
   금지: 선례 금지 전부(허브·team-kit·앱 교체·Hermes 본체·비밀 파일 열람·메시지 발송·push·코드 수정) + .env 수정, 백업 폴더 삭제
   (TASK-04 AT-HTR-45 전까지), 다른 hermes config 키 변경, pm·pip 설치, 7617b0d·438b711495ae 등 기존 릴리스 폴더 수정·삭제.
   병렬 갈래: 없음(운영 단일 절차).
10. 가정·미확정:
    - [확인] design 1절: Hermes는 platforms.<x>.enabled=false가 env 자격보다 우선, config get·set·unset 있음. 텔레그램 자료를 쓰는
      hejo 코드는 Q에 없음(AT-HTR-03·30).
    - [확인] 2026-11-26 읽기: 설치 링크 6개 = 7617b0d76dd3-discord-follow, telegram.json(0600)·shared/hejo/telegram/(0700, .auth.lock·
      sent.jsonl·settings.json·topics.json) 있음.
    - [주의] HEJO-DISCORD-SECTIONS의 운영 릴리스 438b711495ae-discord-sections(7617b0d 위, 텔레그램 코드 포함)는 설치되지 않은 상태다.
      이 작업 뒤 그 작업이 운영 적용을 다시 하려면 Q 위로 옮겨야 한다(옮기지 않고 설치하면 텔레그램 코드가 돌아온다).
      계획 담당이 그 작업 쪽에 알린다. 이 작업 중 그 릴리스가 설치돼 있으면 (1)에서 멈춘다.
11. 사용자 확인: 0번 승인. 이 인계서가 이번 운영 쓰기의 허가다(AGENTS.md 운영 공항 규칙: 인계서 허가 + 롤백 절차).

[롤백]
- 조건: (9)의 hejo·디스코드·기록 전송·기존 플랫폼 확인 실패, 전환 멈춤 조건, (4)~(7) 중 명령 실패.
- 절차(design 4절 [롤백]): 내림 → (7) 이후라면 백업에서 두 경로 복원(권한 0600/0700, 해시가 (1) 기록과 같음) →
  (5) 이후라면 `hermes config unset platforms.telegram.enabled`(원래 = 키 없음; (1) 기록이 다르면 그 값으로) →
  (6) 이후라면 "/Users/Shared/hejo-releases/7617b0d76dd3-discord-follow/hejo/install/hejo-install" --home "<루트 홈>" 1회 →
  올림 → AT-HTR-44 확인(해시·권한·config get·링크·RELEASE = 7617b0d·gateway_state platforms가 (1)과 같음). 새 릴리스·백업 폴더는 지우지 않는다.
  되돌리기도 실패하면 더 손대지 말고 상태를 기록해 보고한다.

[인계 전 점검]
- Q 검증 완료(verdict 2회). 되돌리기 원본 7617b0d 릴리스 존재·현재 링크 대상. 새 릴리스 경로 adf54d76c967-telegram-remove 없음(계획 담당 확인).
```
