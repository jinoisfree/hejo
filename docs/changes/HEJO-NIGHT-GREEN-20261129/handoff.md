[설계 인계: HEJO-NIGHT-GREEN TASK-01~02 / 새벽 작업 결과 확인 뒤 아침 시스템 보고 🟢 종결]

0. 기준: 운영 저장소 main `c3ee23e9f62a0fd43e22eb16f5e6e634a7790cca`(미러 = 실행 원본 sha256 일치 2026-11-29: `paseo_autofix.py` `d09e7d0c…`, `report_status.py` `4d62083a…`, 전체 값은 ops-targets) / spec 1판 / 2026-11-29 / 사장 결정 1건(확인으로 처리됐으면 🟢 종결) / 연합개발
1. 공식 문서: [spec.md](spec.md)(0절 칸, 1절 원인 A·B·C, 3절 REQ·AC, 4절 설계, 5절 적용·롤백), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-NIGHT-GREEN.md](../../../tests/acceptance/HEJO-NIGHT-GREEN.md), 실제 대상 운영 저장소 `docs/changes/HEJO-NIGHT-GREEN-20261129/ops-targets.md`, 적용 선례 [HEJO-APPROVE-RESULT handoff](../HEJO-APPROVE-RESULT-20261128/handoff.md) TASK-02, 운영 저장소 `AGENTS.md`, 로컬 worktree 경로 `AGENTS.local.md`
2. 요구와 수락 기준: REQ-NG-01(확인·되돌리기·보류 확인 뒤 origin_pending), REQ-NG-02(보류 확인은 결정 필요 아님), REQ-NG-03(hejo 글 첫 표식 바꾸기, `report_status.retitle` 한 곳), REQ-NG-04(11-28·11-29 1회 바로잡기), NFR-NG-01. AC-NG-01~09.
3. 유지할 계약: 2026-11-05 규칙(결정할 것이 남으면 빨강, 다른 새벽 작업이 진행 중이면 기다림), 결과 보고 전 아침 보고 칠하지 않음, 조직개편안·진단 작업은 아침 보고를 칠하지 않음, Slack 갈래 동작, `mark_hejo` 동작, 버튼·답 상태 규칙, 상태 파일 구조·잠금, 확인 게시 규칙(미반영분만, 강제 푸시 없음).
4. 흐름: 사장 `확인`/`되돌리기` → 게이트웨이 `request()`(보류면 바로 `nothing`+`origin_pending`) → tick `confirm()`/`rollback()` 성공 → `origin_pending=True` 저장 → 같은 tick 끝 `settle_origin()` → `needs_decision` 전부 거짓이면 `paint_origin('done')` → `paint_hejo` → `retitle`로 첫 줄 🟢 + 버튼 없음 + `closed` → 디스코드 문이 첫 줄로 스레드 이름을 맞춤.
5. 기존 경로 판정: `paint_hejo` 본문 그대로 → 교체. `mark_hejo` 인라인 표식 코드 → `retitle`로 이동. 나머지 유지. 공존 경로 없음.
6. 위험도: 일반(글 고치기·상태 표식만, 원격·장부 쓰기 없음, 재시작 1회). 증거: TASK-01 = 2(자동 시험), TASK-02 = 3(실서버 기록장 확인), 사장 관측 = 4. 롤백: spec 5절.
7. 변경 성격: 의미 변경(확인 뒤 🟢). 비교: AT-NG-05·08(착수 기준 로그와 같은 결과).
8. 수락 시험: AT-NG-01~08·10·20. 명세 확정, 코드 미작성·미실행. 독립 사전 검토 안 함(일반 위험). 착수 커밋에서 기존 team-kit 시험(`test_paseo_autofix.py`, `test_report_status.py`, `test_button_policy.py`, `test_night_schedule.py`, `test_org_review.py`)을 먼저 돌려 `.build/night-green/baseline.log`에 남긴다.
9. 작업 범위·금지·선행
   - TASK-01(운영 저장소 HEAD에서 새 worktree, 경로 `AGENTS.local.md`, 여기서 만든 것은 **후보**):
     (1) spec 3·4절 구현. 바꾸는 파일은 `hermes/plugin-store/team-kit/lib/hermes_team_services/paseo_autofix.py`, `report_status.py`, 두 시험 파일뿐.
     (2) AT-NG-01~08·10을 기존 시험 파일로 옮기고 기존 시험과 함께 실행, `./airport-check`. 실행 전후 실제 `paseo-autofix.json` sha256이 같음을 로그에 남긴다.
     (3) worktree 브랜치에 `git commit --only <바꾼 경로>`. 후보 패치와 파일별 sha256(전·후)을 `.build/night-green/candidate/`에.
     (4) REQ-NG-04 바로잡기 명령(파이썬 한 덩어리: 보관 → 잠금 안에서 두 키 `origin_pending=True` → 두 작업 `paint(…,'done','결과 확인')`)을 임시 홈 사본에서 한 번 연습하고 ops-targets "적용 절차"에 적는다.
   - TASK-02(서버): spec 5절 순서. 사전 확인에서 실행 원본 sha256이 0번 기준과 다르면 멈추고 보고. 진행 중 턴이 없을 때 게이트웨이 재시작 1회. launchd autofix 작업은 다시 불러오지 않는다(다음 120초 실행이 새 파일을 읽음). 바로잡기 뒤 다음 tick을 기다려 기록장에서 네 글 첫 줄을 읽어 확인한다. 결과·대상 값은 운영 저장소 ops-targets에만 적는다.
   - 금지: Hermes 본체, hejo 문·앱·디스코드 코드, ddots, 금고·`.env`·`auth.json`·`config.yaml`·토큰 파일 열기, 실제 상태 파일 쓰기(REQ-NG-04 두 키 제외), 새 글 올리기·Slack·디스코드 직접 보내기, 원격 git 쓰기, Paseo 보내기, 다른 새벽 작업·조직개편안 처리, 허가 밖 재시작, `--rebaseline`, git push, rebase·force. 커밋은 `git commit --only <경로>`.
   - 병렬 갈래: 없음.
10. 가정·미확정: 디스코드 문이 기록장 고치기를 받아 스레드 이름을 바꾸는 것은 코드 근거로 [확인](`discord.py` `rename`→`post_title`), 실제 반영은 AT-NG-20 사장 관측으로 확정.
11. 사용자 확인: 2026-11-29 사장 지시 "확인으로 종결 처리됐으면 빨간색이 초록으로". 이 계획 승인으로 허가되는 것: 서버 team-kit 실행 원본 2파일과 시험 2파일 교체, 게이트웨이 재시작 1회(+롤백 1회), 실제 상태 파일의 두 키 `origin_pending` 쓰기와 두 결과 보고·두 아침 보고 글 고치기, 운영 저장소 main 커밋.

[인계 전 점검]
- 기준 커밋 호환: 2026-11-29 운영 저장소 main `c3ee23e9`, 미러와 실행 원본 sha256 일치(2파일). 운영 저장소 작업 트리에 이 작업과 무관한 `launchd/ai.hermes.gateway.plist` 변경이 있다 — 건드리지 않는다.
- G1: spec 2·3절. G2: spec 0·1·4절. G3: 수락 시험 명세. G4: 위험도·롤백(spec 5절)·REQ→AC→시험→TASK(tasks.md).
