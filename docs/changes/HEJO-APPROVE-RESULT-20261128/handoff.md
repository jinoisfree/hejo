[설계 인계: HEJO-APPROVE-RESULT TASK-01~02 / 승인 결과가 보이게(직원 쪽)]

0. 기준: 운영 저장소 main `836dc77e9d77059c8205d1bc84c8edaf0f8b9ef8`(미러 = 실행 원본, sha256 확인 2026-11-28) / spec 3판 / 2026-11-28 / 사장 범위 결정 "직원 쪽 결과 알림만", 독립 검토 [plan-review.md](plan-review.md) / 연합개발(단일 모델 계획 + 독립 검토)
1. 공식 문서: [spec.md](spec.md)(0절 칸, 1절 현황, 3절 AC, 4절 설계, 5절 운영·롤백), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-APPROVE-RESULT.md](../../../tests/acceptance/HEJO-APPROVE-RESULT.md), 실제 대상 운영 저장소 `docs/changes/HEJO-APPROVE-RESULT-20261128/ops-targets.md`, 적용 선례 [HEJO-BUTTONS handoff](../HEJO-BUTTONS-20261127/handoff.md) TASK-06·07, 운영 저장소 `AGENTS.md`·`docs/흑우.md`, 로컬 worktree 경로 `AGENTS.local.md`
2. 요구와 수락 기준: REQ-AR-01~04, AC-01~12(07b·08b·08c·09b 포함, spec 3판: 알림 시도 표시·강한 참조 정리·게이트웨이 알림 to_thread), NFR-AR-01. 핵심: 승인 하위 프로그램이 올바른 직원 홈에서 돌고, 자리 표시 홈이면 아무것도 쓰지 않고 종료 3으로 끝난다. 종료 코드 약속은 0 = 하위 프로그램이 결과 알림을 시도함, 0이 아님 = 시도 못 함이다. 부모는 0이 아닐 때만 "확인하지 못했어" 알림을 올리며, 시간 한도는 없다. `Popen` 실패는 "시작하지 못했어" 알림과 `skip`이다. 그래서 승인 처리 한 번에 결과 알림은 정확히 하나다. 남는 빈틈은 하나로, 하위 프로그램 실행 중 재시작이 겹치고 하위 프로그램도 알림을 시도하지 못하면 0개다. 보낸 뒤 장부 정리 예외도 알림 하나·종료 0이다. stderr는 직원 로그 파일에 남긴다. 다시 보내는 일은 없다.
3. 유지할 계약: 승인 경계 전부(최신 초안 바로 뒤 승인만, 버튼 묶기·거부 판정, `--show`, 의견·수정, 피드 초안 우선, 자동 답장), 기존 결과 알림 문구(보냄·못 보냄), `_result_notice`·표시 재시도 장부, `_APPROVAL_RUNS`·`_APPROVAL_CHECKS`, 슬랙 갈래, `refuse_button`의 질문 끝 줄·버튼 지우기·닫기, hejo 문·앱·디스코드(바꾸지 않음), 상태 파일 형식, 로그에 고객 id·본문 없음.
4. 흐름: 사전 처리기 → `_approval_command`(명령·환경 구성 함수 하나) → 하위 프로그램 `watch.py --approve/--reject/--show` → 모든 갈래에서 `_result_notice` 한 번(종료 0), 스레드 없음·홈 오류·스레드 찾기 전 예외는 종료 ≠ 0 → 부모 확인 작업(0.5초 `poll`, 한도 없음, 프로세스 기다림의 유일한 자리, `_APPROVAL_RUNS` 정리)이 종료 ≠ 0이면 `outcome_unknown` 결과 알림. `_after_approval_run`은 `_APPROVAL_RUNS` 정리를 기다린다. 원본은 실행 원본 한 벌, 운영 저장소 `hermes/`는 `./sync` 사본.
5. 기존 경로 판정: spec 4.5(DEVNULL stderr → 로그 파일, 조기 종료·거절·show 무알림 → 결과 알림, `_after_approval_run` 직접 poll → 정리 기다림, `Popen` 실패 rewrite → 알림+skip, 질문 끝 줄 유지). 공존 경로 없음.
6. 위험도: 고위험(고객 DM 전송 경로, 중복·무승인·무알림 전송 위험, 재시작). 증거: TASK-01 = 2 + 원인 재현 3, TASK-02 = 3, 사장 관측 = 4. 롤백: spec 5절(보관 파일 복원 + 재시작 1회 추가 허가).
7. 변경 성격: 의미 변경(실패를 알림으로 드러냄). 고객 전송 동작은 보존: 보낼 때·안 보낼 때의 판정은 같다. 비교: AT-AR-11(기존 시험 기준 로그와 같은 결과), AT-AR-12(`_deliver` 0회).
8. 수락 시험: AT-AR-01~13·20·21. 명세 확정, 코드 미작성·미실행, 독립 검토는 plan-review.md. 구현 담당이 `instagram-dm/tests/test_approval_result.py`(새)로 옮기며 기대값을 바꾸지 않는다. 착수 커밋에서 기존 instagram-dm·team-kit 시험을 먼저 돌려 `.build/approve-result/baseline.log`에 남긴다.
9. 작업 범위·금지·선행
   - TASK-01(운영 저장소 HEAD에서 새 worktree, 경로 `AGENTS.local.md`): 이 worktree의 `hermes/`는 미러 사본이므로 여기서 만든 것은 **후보**다. (1) 원인 재현: spec 4.1 첫 항목대로 한다. 실행 중인 게이트웨이 환경은 변수 이름 목록과 지정한 네 값만 뽑는다(다른 값 출력 금지). 그 환경으로 `team_file()`·`roster()` 키·`home_of_access("customers")`·`_WARNED`를 출력한다. 보내기·상태 쓰기는 없다. 결과는 `.build/approve-result/cause.log`. (2) spec 4.1 원칙대로 원인 자리를 고친다(홈 경로 인자 우회 금지). 멈춤 조건(본체·설치본·Python 선택 규칙)에 걸리면 고치지 말고 `result`로 보고한다. 시설을 고치면 spec 5절 team-kit 추가 항목(소비처 목록·team-kit 시험)을 한다. (3) spec 4.2·4.3 구현. (4) AT-AR-01~13 시험 + 기존 시험 + `./airport-check`. 모든 시험은 임시 `HERMES_HOME`으로 돌린다. 실행 전후 실제 문 기록장의 스레드 수가 같은지(새 스레드 0) 로그에 남긴다. (5) worktree 브랜치에 `git commit --only <바꾼 경로>`(운영 저장소 main 아님). 후보 패치와 바뀐 파일별 sha256(전·후)을 `.build/approve-result/candidate/`에 둔다.
   - TASK-02(서버): spec 5절 ①~⑧. 사전 확인에서 실행 원본 sha256이 TASK-01 기준과 다르면 멈추고 보고한다. 재시작은 1회. AT-AR-20은 존재하지 않는 대화 id만 쓴다. 결과·대상 값은 운영 저장소 `docs/changes/HEJO-APPROVE-RESULT-20261128/ops-targets.md`에만 적는다.
   - 금지: Hermes 본체, hejo 문·앱·디스코드, ddots, 금고·`.env`·`auth.json`·`config.yaml`·토큰 파일 열기, 기록장·`sent.jsonl`·`instagram-dm-pending.json` 쓰기(시험 사본 제외), 실제 고객 DM·Slack·hejo 글 보내기(AT-AR-20 무전송 탐침 제외), 오늘 실패한 초안의 재전송, 승인 경계 변경, GAP-AR-01(다른 고객 초안) 처리, 허가 밖 재시작, `--rebaseline`, git push, rebase·force. 커밋은 `git commit --only <경로>`.
   - 병렬 갈래: 없음(갈래 3개 미만, TASK-01 → TASK-02 선행).
10. 가정·미확정: 홈 해석 실패 원인은 [가정](spec 1절 7). TASK-01 (1)에서 확정한다. 멈춤 조건은 spec 4.1이다. 결과 알림이 hejo 섬·카드에서 어떻게 보이는지는 기존 결과 알림과 같다고 본다(문 변경 없음).
11. 사용자 확인: 2026-11-28 사장이 "직원 쪽 결과 알림만"을 골랐다(앱 알약 실제 결과 표시는 범위 밖). 이 계획의 승인으로 허가되는 것은 서버 실행 원본의 고객 응대 플러그인(그리고 원인이면 team-kit 시설 파일) 교체, 게이트웨이 재시작 1회(+롤백 1회), 운영 저장소 main 커밋이다.

[인계 전 점검]
- 기준 커밋 호환: 2026-11-28 운영 저장소 main `836dc77`, 미러와 실행 원본 sha256 일치(`__init__.py`·`watch.py`·`team_registry.py`). 착수 때 다르면 차이가 이 작업 파일에 닿는지 확인하고 보고한다.
- G1: spec 3절, 사장 범위 결정. G2: spec 0·1·4절. G3: 수락 시험 명세, 독립 검토(plan-review.md). G4: 위험도·롤백(spec 5절)·REQ→AC→시험→TASK(tasks.md).
