# 설계 인계: HEJO-HISTORY-OPS TASK-03 / 서버 문 적용 (1판, 2026-11-25)

```text
[설계 인계: HEJO-HISTORY-OPS TASK-03 / 운영 문을 C2로 갱신]
0. 기준: 판정 2회(verdict.md)에서 검증 완료한 운영판 C2 = 6f4c4b85a20d708a96aceda05f0230e7dfe1bc35(브랜치
   hejo-history-ops-20261125, 운영 worktree). 현재 운영 = 공용 릴리스 round21(RELEASE 632d0907…).
   승인: 사장 D-01(2026-11-25, "gate 이식 — 서버 gate 갱신, 롤백 절차 포함"). 운영 모드: 연합개발.
1. 공식 문서: spec.md REQ-HO-05·AC-07, 이 인계서. 운영 시설 사실(대상 홈·installed 링크 6개·서비스 2개 label/plist·
   중지/재개 순서)은 추적 제외 .build/google-disconnect-evidence/round22-operation.json·round16-metadata.json과
   docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/deployment-handoff.md 96~117행(읽기 전용 참고).
   갱신 경로 판독: .build/history-ops/impl-report.md "다음 판단과 운영 코드 판독"(hejo-install 기본 모드,
   update_code_links 728~763행).
2. 요구: AC-07 — 운영 문이 C2 코드로 돌고 GET /v1/history/capabilities가 200·mode history-v1, 기존 플랫폼
   (hejo·텔레그램 등) 연결 유지, 사장이 서버·맥북 hejo 0.2.8에서 대화가 보임을 확인.
3. 유지할 계약: hejo 장부·config·금고·owner/선택·Google 장부·영구 기기 자격·허브(변경·재시작 없음)·
   team-kit/team bundle(이번에 적용하지 않음)·설치된 앱(교체 없음)·미설치 프로필(편입 없음).
4. 흐름: C2 → 새 불변 공용 릴리스 폴더 → 서비스 내림 → 설치된 홈마다 그 릴리스의 hejo-install(기본 모드)로 링크·영수증 전환
   → 서비스 올림 → 확인.
5. 경로 판정: 교체 — 플러그인 링크가 round21에서 새 릴리스로. round21 폴더는 그대로 보존(되돌리기 원본).
6. 위험도: 고위험(운영 게이트웨이, 데이터 무결성). 증거 수준 3(실제 운영 문 응답·로그) + 4(사장 실물 확인).
   되돌리기 조건: 아래 (7) 중 하나라도 실패.
7. 변경 성격: 의미 변경(운영 문 기능 추가). 비교: 적용 전후 링크·영수증·서비스 상태 기록.
8. 수락 시험: AT-HO-07 = 아래 (6)(7)의 확인 항목.
9. 절차(증거: main 작업 폴더 .build/history-ops/task03/, 0600, 비밀 값·토큰 원문 기록 금지):
   (1) 사전 확인(읽기만): 운영 worktree HEAD = C2이고 트리가 깨끗한지. 현재 ~/.hermes/plugins/hejo 등 installed 링크 6개의 대상,
       영수증 경로·해시, 공용 릴리스 round21 RELEASE, 서비스 2개 상태를 기록한다. round22 기록과 다르면(홈 집합·링크·서비스)
       멈추고 보고한다. 게이트웨이의 진행 중 턴·작업이 0인지 Hermes 상태로 확인한다. 0이 아니면 기다리지 말고 멈춰 보고한다.
   (2) 릴리스: HEJO_PYTHON=<실행 환경 Python> <C2 트리>/install/hejo-release /Users/Shared/hejo-releases/<C2 앞 12자>-history-ops/hejo
       (새 빈 경로만. 이미 있으면 멈춤). RELEASED·종료 0, RELEASE = C2. 실행 환경 Python -I로 조립본 import 시험(AT-HO-04 가 방식)을 한 번 더 한다.
   (3) 내림: round22와 같은 순서(메일 신호 → gateway)로 launchctl을 이용해 내린다. 실행 중인 hejo 앱은 건드리지 않는다
       (연결이 끊겼다가 다시 붙는다).
   (4) 전환: 설치된 홈마다(round22의 6개, 루트 포함) "<새 릴리스>/hejo/install/hejo-install" --home "<그 홈>"을 기본 모드로
       실행한다. 순서와 잠금은 설치기를 따른다. 설치기가 team bundle·--upgrade-legacy·Google 최초 전환·금고 쓰기를 요구하거나
       미설치 프로필을 더하려 하면 그 자리에서 멈추고 (8)로 되돌린다.
   (5) 올림: gateway → 메일 신호. 
   (6) 확인(AT-HO-07): 모든 installed 링크·영수증이 새 릴리스를 가리킨다. curl http://127.0.0.1:47820/v1/history/capabilities가
       200·mode history-v1. 게이트웨이 로그에 재시작 뒤 hejo·기존 플랫폼 연결 성공, 새 ERROR/Traceback 없음.
       서버 hejo 0.2.8 화면 캡처에서 대화 목록이 보임(screencapture, 증거 폴더). 허브 프로세스 PID 변화 없음.
   (7) 실패 시 되돌리기(8): 서비스 내림(3과 같은 순서) → 홈마다 "/Users/Shared/hejo-releases/632d0907d0dd-0f0ab1fd4895-round21/hejo/install/hejo-install"
       --home "<그 홈>" → 올림 → 링크·영수증이 (1) 기록과 같고 기존 플랫폼이 연결되는지 확인. 새 릴리스 폴더는 지우지 않는다.
       되돌리기도 실패하면 더 손대지 말고 상태를 기록해 보고한다.
   금지: 허브 변경·재시작, team-kit·team bundle 적용, 앱 교체·설치, venv 꾸러미 설치, config.yaml·.env·auth.json·금고·장부 수정이나 열람,
   round21 폴더 수정·삭제, 실제 Slack·고객·텔레그램 메시지 발송, Hermes 본체 수정, 원격 쓰기(push), 코드 수정(필요하면 멈춤).
10. 가정·미확정:
    - [가정] hejo-install 기본 모드가 installed 홈의 코드 링크만 전환하고 team bundle을 요구하지 않는다(구현 보고 판독). 틀리면 (4)에서 멈춤.
    - [가정] 게이트웨이 재시작 시 Hermes가 aiohttp·jsonschema만으로 hejo 플랫폼을 올린다(조립본 import 시험으로 뒷받침).
    - [미확정] 맥북 확인은 사장이 직접 한다(원격 조작 없음).
11. 사용자 확인: 사장 D-01. 이 인계서가 이번 운영 쓰기의 허가다(AGENTS.md 운영 공항 규칙: 인계서 허가 + 롤백 절차).

[인계 전 점검]
- C2 검증 완료(판정 2회). 되돌리기 원본 round21 존재(현재 링크 대상). 허브 무관(hub 트리 두 줄 동일).
```
