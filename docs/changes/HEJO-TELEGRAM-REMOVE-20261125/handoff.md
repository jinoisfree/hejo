```text
[설계 인계: HEJO-TELEGRAM-REMOVE TASK-01·02 / 공개판·운영판에서 텔레그램 제거]
0. 기준: 공개 main c22e6774604398f84351d69dd926ba3510d31aa2 / 운영판 7617b0d76dd3f21765e27d9a7f87e3454afdbac1 /
   계획 문서 개발 main(이 문서가 든 커밋) / spec·design 1판 / 2026-11-25 / 사장 결정 승인(brainstorm.md), 계획 검증 대기 /
   교차 모델(연합개발 + 계획 검증), 3판(계획 검증 2회차 반영)
1. 공식 문서: spec.md, design.md, tasks.md(이 폴더), 수락 시험 tests/acceptance/HEJO-TELEGRAM-REMOVE.md(개발 main),
   근간 docs/ARCHITECTURE.md, 선례 docs/changes/HEJO-DISCORD-20261124/handoff-task05.md 9(1)~(3)(두 줄 적용·시험 환경).
2. 요구와 수락 기준: REQ-HTR-01~06·08. 정상 = 문·앱·안내판에 텔레그램 없음, 디스코드 무변경. 핵심 실패 = 옛 앱의
   telegram 프레임은 unexpected_frame 오류(ref 일치)만 받고 같은 연결에서 디스코드 조회 성공(AT-HTR-05·06).
   앱은 연결마다 discord 조회 1건을 그대로 보낸다(AT-HTR-22 — 조회 제거 금지).
3. 유지할 계약: 디스코드 프레임·동작 전부, 기록장 레코드 종류, hello.features 자유 문자열, gate/buttons.py의
   Hermes 번역 키 platform.telegram.*(유지 — design 2절), 운영판의 기록 전송·Google 호환 설치·hejo-install.
4. 변경 후 흐름: 문은 discord 처리기와 hejo 플랫폼만 등록하고, 앱은 디스코드 구역만 그린다. 텔레그램 저장 위치는
   읽지도 만들지도 않는다.
5. 기존 경로 판정: design 2절 표(제거·유지·갱신). 공존 없음.
6. 위험도: 일반(여러 모듈·되돌릴 수 있는 계약 축소, 운영 쓰기 없음). 필요 증거: 1(빌드)·2(대역 시험), 운영판 조립 3.
   서버 적용(고위험)은 TASK-03 별도 인계.
7. 변경 성격: 의미 변경(기능 제거). 비교·합격: AT-HTR-32 (a)~(e) 판정 규칙(필수 통과 목록, pytest 완료·수집 노드 비교·새 건너뜀 0, 허용 기존 실패 = 기준선 노드 ID 부분집합,
   운영판 앱 기준선 실패 시 미검증 처리). 재량 판정 금지.
8. 수락 시험: tests/acceptance/HEJO-TELEGRAM-REMOVE.md AT-HTR-01~08·20~22·30~32와 "디스코드 개정" 표.
   명세 완료 · 코드 미작성 · 미실행 · 미검토. 구현 담당이 코드로 옮기고(기대값 변경 금지) 이 md 파일도 두 worktree에 복사한다.
9. 작업 범위와 절차(증거: 각 worktree의 .build/telegram-remove/, 보고서 이 폴더 impl-report.md):
   (0) 기준선: 아래 두 worktree를 만든 뒤 고치기 전에 기준 커밋 그대로 전체 시험을 한 번 돌려 통과·실패 목록을 baseline-*.txt로 남긴다.
       worktree: ../.worktrees/hejo-telegram-remove-public-20261125(브랜치 같은 이름, 시작 c22e677),
                 ../.worktrees/hejo-telegram-remove-ops-20261125(브랜치 같은 이름, 시작 7617b0d).
       시험 환경: HEJO_PYTHON=~/.hermes/installs/*/test-environment/gen-*/venv/bin/python,
       PYTHONPATH=~/.hermes/installs/*/environments/*/workspace, scan_private는 런타임 venv Python(설치 금지).
   (1) TASK-01 공개판: design 1절 연결점 목록과 2절 판정대로 제거·갱신, HEJO-DISCORD.md·test_discord.py 개정,
       test_telegram_remove.py·앱 시험 작성, AT-HTR-32 전부 실행. 커밋 P(git commit --only <경로>), 깨끗한 트리.
   (2) TASK-02 운영판: 같은 제거를 옮기고 운영판 전용 항목(tasks.md TASK-02 행)도 제거. 공통 파일 중 두 줄에서 원래
       내용이 같던 파일(예: gate/telegram.py 삭제, test_discord.py)은 결과도 같게 한다. 운영판 앱은 AT-HTR-32 (e) 규칙을 따른다. AT-HTR-32 + Google 호환 검사 + 임시 위치 조립
       `install/hejo-release <운영판 worktree>/.build/telegram-remove/release-candidate/hejo`(새 빈 경로) 후 조립본에
       telegram*.py 없음 확인. 커밋 Q.
   (3) REQ-08 개발 main 작업 폴더 정리: 먼저 gate/telegram_comments.py·gate/tests/test_telegram_comments.py·gate/telegram.py가
       7617b0d의 같은 파일과 바이트 동일한지 재확인(다르면 멈추고 보고). 그 뒤 이 5개 경로만 HEAD로 되돌린다:
       gate/adapter.py, gate/README.md, gate/telegram.py, gate/telegram_comments.py, gate/tests/test_telegram_comments.py
       (HEAD에 없는 두 새 파일은 색인에서 빼고 파일 삭제). 결과 `git status --short -- gate/` 비어 있음. 다른 경로의 커밋 안 된
       변경(docs/…, tests/acceptance/HEJO-DISCORD-SECTIONS.md 등)은 건드리지 않는다.
   금지: 운영 홈(~/.hermes) 쓰기·게이트웨이 재시작·hejo-install·hermes config set(TASK-03), 비밀 파일 열람, docs/changes 이력·
   docs/ARCHITECTURE.md·docs/spec/current/ 수정(계획 담당 TASK-04), team-kit·Hermes 본체·ddots 수정, 디스코드 동작 변경,
   gate/buttons.py 번역 키 변경, 메시지 발송, push.
   병렬 갈래: 없음(갈래 3개 미만: 공개판·운영판 두 갈래이고 운영판은 공개판 변경을 옮김).
10. 가정·미확정: [확인] 근거는 design 1절. 운영판 앱 기준선 실패 시 처리는 AT-HTR-32 (e)(릴리스에 app/ 없음 확인). 새 앱 배포 방법은 TASK-04에서 정한다(이번 착수 차단 없음).
11. 사용자 확인: 2026-11-25 브레인스토밍에서 범위·서버 포함·자료 삭제·댓글 코드 폐기 승인. 운영 쓰기는 이 인계서가 허가하지 않는다.

[인계 전 점검]
- 기준 커밋 호환: c22e677 = github/main tip, 7617b0d = 서버 공용 RELEASE(2026-11-25 확인).
- G1~G4: spec REQ·AC, design 판정, AC↔시험 표, 위험도·증거·금지 범위 기재. 계획 검증 결과는 plan-review.md에 기록 예정.
```
