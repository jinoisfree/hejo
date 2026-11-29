[설계 인계: HEJO-LINK-TALK TASK-01~02 / 원본 연결 확인 스레드에서 사장 문장 알아듣기 + 업무 장부 기록 지우기]

0. 기준: 운영 저장소 main `d9903a46678c1fb0c6ec6e2e96b3434f21074e7d`(미러 = 실행 원본, sha256 일치 확인 2026-11-29: `link_decisions.py` `c31d47f0…`, `common_work_links.py` `b2ddcee8…`, `button_policy.py` `7f7f4ae7…`) / spec 1판 / 2026-11-29 / 사장 결정 2건(장치가 더 알아듣게, 업무 장부에서도 삭제) / 연합개발
1. 공식 문서: [spec.md](spec.md)(0절 칸, 1절 현황, 3절 REQ·AC, 4절 설계, 5절 적용·롤백), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-LINK-TALK.md](../../../tests/acceptance/HEJO-LINK-TALK.md), 실제 대상 운영 저장소 `docs/changes/HEJO-LINK-TALK-20261129/ops-targets.md`, 적용 선례 [HEJO-APPROVE-RESULT handoff](../HEJO-APPROVE-RESULT-20261128/handoff.md) TASK-02와 운영 저장소 같은 이름 ops-targets, 운영 저장소 `AGENTS.md`·`docs/작은하마.md`, 로컬 worktree 경로 `AGENTS.local.md`
2. 요구와 수락 기준: REQ-LT-01(제목+삭제/거절 뜻 알아듣기, 정확히 한 항목일 때만), REQ-LT-02(삭제는 `삭제 | 취소` 버튼 확인 뒤, 조건 검사, 사본 저장 뒤 한 트랜잭션 삭제, 원본 앱 쓰기 없음), REQ-LT-03(못 알아들으면 항목 ID·제목 목록과 쓸 말 안내), REQ-LT-04(버튼 허용), NFR-LT-01. AC-LT-01~11.
3. 유지할 계약: 기존 버튼 말(번호·거절·의견·확인·옛 말), `다 연결해`·번호 묶음, `<항목ID> <제목>`, 한 항목 제목 찾기, 연결은 확인 버튼 뒤에만, `dispatch` 판정(사장·플랫폼·홈), 상태 파일 위치·잠금·0600, 장부 표 구조와 제약(바꾸지 않음), 삭제 전파 금지, Slack 갈래, 로그에 본문 없음.
4. 흐름: 사장 글 → `dispatch` → `Decisions.handle` 자유 글(기존 갈래 먼저 → 새 판정) → 삭제 확인 질문 → `삭제` 버튼 → `decide` → `CommonWorkStore`의 새 지우기 메서드(조건 검사+삭제 한 트랜잭션) → 결과 답. 지운 행 사본은 결정 상태의 그 항목 `deleted_rows`에만 둔다.
5. 기존 경로 판정: 고정 답 문장 교체(REQ-LT-03). 나머지 유지. 공존 경로 없음.
6. 위험도: 일반(운영 장부 행 삭제가 생기지만 사장 버튼 확인 뒤에만, 사본 보관·조건 검사, 재시작 1회). 증거: TASK-01 = 2(자동 시험), TASK-02 = 3(실서버 적용 확인), 사장 관측 = 4. 롤백: spec 5절.
7. 변경 성격: 의미 변경(새 문장 판정·삭제 기능, 고정 답 문장 교체). 비교: AT-LT-04(기존 시험 기준 로그와 같은 결과).
8. 수락 시험: AT-LT-01~12·20. 명세 확정, 코드 미작성·미실행. 독립 사전 검토는 하지 않음(일반 위험, 삭제는 버튼 확인·조건 검사·사본으로 통제). 착수 커밋에서 기존 team-kit 시험을 먼저 돌려 `.build/link-talk/baseline.log`에 남긴다.
9. 작업 범위·금지·선행
   - TASK-01(운영 저장소 HEAD에서 새 worktree, 경로 `AGENTS.local.md`, 여기서 만든 것은 **후보**):
     (1) 장부 밖 소비자 조사: team-kit에서 `common_id`를 상태 파일(`notion-completion-sync.json`, `task-reminders-sync.json` 등)·진단 기록에서 읽어 장부를 다시 찾는 코드를 모두 찾아, 장부에 없는 `common_id`를 만나면 무엇을 하는지(건너뜀/예외/다시 만듦) 코드 근거로 `.build/link-talk/consumers.md`에 적는다. 예외로 멈추거나 장부 행을 다시 만드는 소비자가 있으면 **고치지 말고 멈춰 `result`로 보고**한다(설계 재검토). 모두 건너뛰면 그 근거를 REQ-LT-02 조건으로 확정한다.
     (2) spec 3·4절 구현. 장부 지우기는 새 메서드 하나, `common_work` 표 제약은 바꾸지 않는다.
     (3) AT-LT-01~12를 `tests/test_link_talk.py`로 옮기고 기존 시험과 함께 실행, `./airport-check`. 실행 전후 실제 장부(`common_work` 행 수, 읽기 전용 연결)와 실제 `link-decisions.json` sha256이 같음을 로그에 남긴다.
     (4) worktree 브랜치에 `git commit --only <바꾼 경로>`. 후보 패치와 파일별 sha256(전·후)을 `.build/link-talk/candidate/`에.
   - TASK-02(서버): spec 5절 순서. 사전 확인에서 실행 원본 sha256이 0번 기준과 다르면 멈추고 보고. 처리 중 턴이 없을 때 재시작 1회. 적용 뒤 실제 스레드에 글을 쓰거나 장부를 지우지 않는다(사장 관측 몫). 결과·대상 값은 운영 저장소 ops-targets에만 적는다.
   - 금지: Hermes 본체, hejo 문·앱·디스코드, ddots, 금고·`.env`·`auth.json`·`config.yaml`·토큰 파일 열기, 실제 장부·`link-decisions.json` 쓰기(시험 사본 제외), 실제 Slack·hejo·디스코드 글 보내기, 원본 앱(캘린더·메모·할 일·Notion) 쓰기, "마감테스트" 등 다른 항목 처리, 장부 표 구조 변경, 허가 밖 재시작, `--rebaseline`, git push, rebase·force. 커밋은 `git commit --only <경로>`.
   - 병렬 갈래: 없음(갈래 3개 미만, TASK-01 → TASK-02 선행).
10. 가정·미확정: 장부 밖 소비자의 동작은 [미확인] → TASK-01 (1)이 확정하며, 문제 소비자가 있으면 TASK-02는 시작하지 않는다. 제목 부분 일치는 공백·대소문자만 무시한다(맞춤법 차이는 안내로 처리).
11. 사용자 확인: 2026-11-29 사장이 "장치가 더 알아듣게"(그 밖의 문장은 장치가 안내)와 "업무 장부에서도 삭제"를 골랐다. 이 계획 승인으로 허가되는 것: 서버 team-kit 실행 원본 3파일과 새 시험 파일 교체, 게이트웨이 재시작 1회(+롤백 1회), 운영 저장소 main 커밋.

[인계 전 점검]
- 기준 커밋 호환: 2026-11-29 운영 저장소 main `d9903a46`, 미러와 실행 원본 sha256 일치(3파일). 착수 때 다르면 차이가 이 작업 파일에 닿는지 확인하고 보고한다.
- G1: spec 2·3절. G2: spec 0·1·4절(소비자 동작은 TASK-01 (1) 멈춤 조건으로 통제). G3: 수락 시험 명세. G4: 위험도·롤백(spec 5절)·REQ→AC→시험→TASK(tasks.md).
