[설계 인계: HEJO-QUEUED-PROOF TASK-01~02 / 버튼 연달아 눌러도 사장 확인 통과]

0. 기준: 운영 저장소 main `666c1c62e3ae905642c8c91b96104a46bf3cc422`(미러 = 실행 원본 sha256, 2026-12-01 확인) / spec 1판 / 2026-12-01 / 사장 방향 결정 "team-kit 신원 확인 고치기"(brainstorm.md), 계획 검증 대기 / 연합개발(+계획 검증)
1. 공식 문서: [spec.md](spec.md)(0절 칸, 1절 현황, 2절 AC, 3절 설계, 4절 운영·롤백), [tasks.md](tasks.md), [brainstorm.md](brainstorm.md), 수락 시험 [tests/acceptance/HEJO-QUEUED-PROOF.md](../../../tests/acceptance/HEJO-QUEUED-PROOF.md), 실제 대상 운영 저장소 `docs/changes/HEJO-QUEUED-PROOF-20261201/ops-targets.md`, 적용 선례 [HEJO-APPROVE-RESULT handoff](../HEJO-APPROVE-RESULT-20261128/handoff.md) TASK-02, 운영 저장소 `AGENTS.md`, 로컬 worktree 경로 `AGENTS.local.md`
2. 요구와 수락 기준: REQ-QP-01~04, AC-01~10, NFR-QP-01. 핵심: 처리 중에 들어와 대기했다가 처리되는 사장 글(버튼 누름 포함)도 그 글의 원본으로 사장 확인이 통과한다. 첫 턴도 두 번째 글 도착과 무관하게 통과한다. 그 밖의 실패 조건(spec AC-03)은 지금처럼 None이다. 실패하면 값 없는 이유 코드 한 줄을 로그에 남긴다.
3. 유지할 계약: `current_owner_message`·`current_owner_message_in_session`·`current_owner_message_for_preparation`·`answered_employee_message`·`authenticated_owner`의 이름·인자·반환과 모든 거부 조건, `current_hejo_turn()`의 호출 모양, 문의 `owner_message`·`employee_message` 계약(문은 바꾸지 않음), 오류 문구 "Current owner message index is unavailable."(learning), 5초 한도·`run_coroutine_threadsafe`, team-kit 응답 버튼 추적(`_HejoReplyTracking`)·클릭 처리·체크리스트 처리.
4. 흐름: 문 `handle_message`(team-kit 감싸개) → 사장 글 등록부 `(profile, chat_id, thread_id, message_id) → (adapter, event, loop)` 등록(크기 256) → Hermes 기본 처리(바로 또는 대기). 도구의 `current_hejo_turn()`은 세션 환경 네 값으로 등록부에서 찾고, `current_owner_message`는 기존 검사 + 문 원본 질의를 한다.
5. 기존 경로 판정: spec 3.6. `_HEJO_TURN`은 교체, 인스턴스 `on_processing_start/complete` 감싸개는 제거, 확인 검사는 유지, 시험 고정값은 교체(기대값 유지). 공존 경로 없음.
6. 위험도: 고위험(보안·인증·권한 경계, 게이트웨이 재시작). 증거: TASK-01 = 2 + 원인 재현 기록, TASK-02 = 3, 사장 관측 AC-10 = 4(그 전까지 최대 부분 완료). 롤백: spec 4절(보관 파일 복원 + 재시작 1회 추가 허가, 조건: 연결 실패·team-kit 불러오기 오류·새 team-kit 예외).
7. 변경 성격: 의미 변경(대기 턴에서 거부되던 정당한 사장 요청이 통과). 그 밖의 결과는 보존. 비교: AT-QP-05b(기준 커밋 결과와 같음), AT-QP-09(기존 시험 기대값 diff 0).
8. 수락 시험: AT-QP-00~09·20·21. 명세 확정, 코드 미작성·미실행, 독립 검토는 계획 검증. 구현 담당이 team-kit `tests/test_hejo_queued_proof.py`(새)로 옮기며 기대값을 바꾸지 않는다. 착수 커밋에서 team-kit 시험 전체를 먼저 돌려 `.build/queued-proof/baseline.log`에 남긴다.
9. 작업 범위·금지·선행
   - TASK-01(운영 저장소 HEAD에서 새 worktree, 경로 `AGENTS.local.md`): 이 worktree의 `hermes/`는 미러 사본이므로 여기서 만든 것은 **후보**다. (1) 기준 커밋에서 AT-QP-00·01(실패해야 함)·02·02b를 돌려 `.build/queued-proof/cause.log`에 남긴다. 첫 턴 실패 판정은 spec 3.4대로 한다. 원인이 Hermes 본체·hejo 문·설정이면 고치지 말고 `result`(보류)로 보고한다. (2) spec 3.1~3.3 구현. (3) AT-QP-01~09 + team-kit 시험 전체(게이트웨이 Python, 임시 `HERMES_HOME`) + `./airport-check`. 시험 전후 실제 문 기록장의 스레드 수가 같은지(새 스레드 0) 로그에 남긴다. (4) 소비처 목록 `grep -rn "current_hejo_turn\|current_owner_message\|answered_employee_message"`을 `.build/queued-proof/consumers.txt`에 남긴다. (5) worktree 브랜치에 `git commit --only <바꾼 경로>`(운영 저장소 main 아님). 후보 패치와 바뀐 파일별 sha256(전·후)을 `.build/queued-proof/candidate/`에 둔다.
   - TASK-02(서버): spec 4절 ①~⑧. 사전 확인에서 실행 원본 sha256이 기준과 다르면 멈추고 보고한다. 재시작은 1회. 결과·대상 값은 운영 저장소 `docs/changes/HEJO-QUEUED-PROOF-20261201/ops-targets.md` "적용 결과"에만 적고 같은 커밋에 넣는다.
   - 금지: Hermes 본체(`~/.hermes/hermes-agent`), hejo 문(`~/.hermes/plugins/hejo`, 공개 저장소 `gate/`)·앱, ddots, 금고·`.env`·`auth.json`·`config.yaml` 쓰기·토큰 파일 열기, 기록장·`state.db` 쓰기(시험 사본 제외), 실제 Slack·hejo 글 보내기, 직원 기억 수정, 학습 승인 도구의 장소 판정 변경, 지난 승인 소급 처리, 허가 밖 재시작, `--rebaseline`, git push, rebase·force. 커밋은 `git commit --only <경로>`.
   - 병렬 갈래: 없음(갈래 3개 미만, TASK-01 → TASK-02 선행).
10. 가정·미확정: 첫 턴 실패 원인은 [가정](spec 1절 5). TASK-01 (1)에서 확정하거나 `[미재현]`으로 적는다. 미재현이면 AC-08 진단 줄과 AC-10 사장 관측으로 남은 위험을 잡는다.
11. 사용자 확인: 2026-12-01 사장이 방향 "team-kit 신원 확인 고치기"·연합개발·계획 검증 켜기를 골랐다. 이 계획의 승인으로 허가되는 것은 서버 실행 원본 team-kit 파일(spec 0절의 lib 두 파일과 시험, 필요하면 소비처 두 파일) 교체, 게이트웨이 재시작 1회(+롤백 1회), 운영 저장소 main 커밋이다.

[인계 전 점검]
- 기준 커밋 호환: 2026-12-01 운영 저장소 main `666c1c62`, 미러와 실행 원본 sha256 일치(ops-targets.md). 착수 때 다르면 차이가 이 작업 파일에 닿는지 확인하고 보고한다.
- G1: spec 2절, 사장 방향 결정. G2: spec 0·1·3절(첫 턴 원인은 [가정]으로 표시하고 TASK-01 (1)에 확인 절차와 멈춤 조건을 둠). G3: 수락 시험 명세, 독립 검토 = 계획 검증(대기). G4: 위험도·롤백(spec 4절)·REQ→AC→시험→TASK(tasks.md).
