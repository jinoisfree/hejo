[설계 인계: HEJO-CLICK-PROOF-20261202 / 방 안 버튼 답의 사장 확인 실패 + 노션 한도 진단] · 7판(TASK-08 공개 줄 통합·운영 수집 추가)

## 칸·원본·쓰기 주체·수명

[spec.md 0절](spec.md#0-칸원본쓰기-주체수명)을 따른다. 새 칸 없음. 고칠 원본은 `gate/journal.py` `Journal.message` 하나다.

0. **기준**
   - 공개 `github/main` `3546d2c793a6d51b4a495eacf5e406d88342e979`
   - 서버 문 줄 `a307916eaad3dc7799ed4f9859dfe94de57713c4`(현재 서버 설치본 `a307916eaad3-room-w5`)
   - 운영 저장소 main `dcd13621af24a80eeacb36a71b8f32e3e69ff742`(TASK-03만)
   - spec 4판 · 2026-12-02 · 승인: 계획 검증(교차 모델) 통과 뒤 사용자 화면 계획 승인. 화면 승인은 TASK-02의 게이트웨이 재시작 1회와 롤백 1회에 대한 **운영 작업 허가**다 · 운영 모드: 연합개발(교차 모델)
1. **공식 문서:** [spec.md](spec.md), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-CLICK-PROOF.md](../../../tests/acceptance/HEJO-CLICK-PROOF.md), [docs/ARCHITECTURE.md](../../ARCHITECTURE.md). 실제 대상: 운영 저장소 `docs/changes/HEJO-CLICK-PROOF-20261202/ops-targets.md`. 앞선 작업: [HEJO-QUEUED-PROOF](../HEJO-QUEUED-PROOF-20261201/spec.md).
2. **요구와 수락 기준:** REQ-CP-01(접기 `_meta` 열쇠별 합치기, AC-01~04), REQ-CP-02(방 안 버튼 답 사장 확인, AC-05~07), REQ-CP-03(서버 적용, AC-08~10), REQ-CP-04(노션 진단, AC-11·12).
3. **유지할 계약:** 기록장 파일 형식·줄 내용, `page`·`replay`·`public` 출력, `Journal.message` 이름·인자·반환 형태, `owner_message`의 판정 규칙 전부(인계 전달 문맥 `carried`일 때 방 구성원 허용 예외 포함, spec AC-06), edit `buttons == []`의 연결표 삭제, team-kit 쪽 코드 전부.
4. **흐름(바뀐 뒤):** 버튼 답 → 글 줄(`recipients`·`undo`) + 전달 표시 state 줄(`delivered`) → `Journal.message`가 `_meta`를 열쇠별로 합쳐 셋 다 가짐 → `owner_message`가 수신 직원을 확인해 원본을 돌려줌 → team-kit 사장 확인 통과.
5. **기존 경로 판정:** `Journal.message` 접기 교체(공존 없음). 나머지 유지.
6. **위험도:** 고위험(권한 판정이 읽는 값, 데이터 무결성, 운영 게이트웨이 재시작). 증거 수준: TASK-01 = 2, TASK-02 = 3, 사장 관측 = 4, TASK-03 = 2. 롤백: spec 3.4.
7. **변경 성격:** 의미 변경(버그 수정). 비교: 기준 커밋과 후보에서 같은 시험을 돌려 AT-CP-01·02·07만 실패→통과로 바뀌고 나머지 gate 시험의 실패 노드가 같거나 줄어야 한다.
8. **수락 시험:** AT-CP-01~09(자동, 코드 미작성 → 구현 담당이 `gate/tests/test_click_proof.py`로 작성), AT-CP-20·21(서버), AT-CP-22(사장), AT-CP-30(진단). 기대값 출처는 spec 1절의 실제 기록장 줄 모양. 기대값·합격 기준을 바꾸지 않는다.
9. **작업 범위**

   **TASK-01 (공개 줄)**
   - worktree `../.worktrees/hejo-click-proof-public-20261202`(브랜치 같은 이름, 시작 `3546d2c`)를 만든다. 증거 = 그 worktree의 `.build/click-proof/`.
   - (1) 기준 커밋에서 AT-CP-01·07을 먼저 써서 실패를 기록한다(`cause.log`).
   - (2) `gate/journal.py` `Journal.message`를 spec 3.1대로 고친다.
   - (3) AT-CP-01~09 전부 통과. gate 전체 시험을 기준·후보 양쪽에서 돌려 실패 노드 비교(`suite-comparison.log`). 시험 환경: Hermes 시험 venv + 런타임 workspace를 `PYTHONPATH`에(값은 서버 `~/.hermes/installs/…`에서 찾는다. 설치하지 않는다).
   - (4) AC-07 소비처 점검표: `journal.message(` 호출마다 위치·읽는 `_meta` 열쇠·분류(바뀜 없음 / 버그가 고쳐짐 / 의도 확인 필요). "의도 확인 필요"가 있으면 커밋 전 멈추고 보고.
   - (5) 개인값 검사(`scripts/scan_private.py`, 런타임 venv python) 종료 0.
   - (5b) 4판 보완(verdict 1회차 V-1): spec AC-07의 4판 허가대로 `gate/tests/test_room_request_guards.py` 68행 단정·주석과 `gate/adapter.py` `click`의 주석만 고친다. 그 밖의 기존 시험 기대값은 바꾸지 않는다.
   - (6) 고친 파일·새 시험만 `git commit --only`로 커밋.

   **TASK-02 (서버 적용, TASK-01 계획 담당 검증 뒤에만)**
   - worktree `../.worktrees/hejo-click-proof-server-20261202`(브랜치 `hejo-server-line-20261202-click`, 시작 `a307916`)에서 TASK-01 커밋을 cherry-pick. 충돌이 나면 멈추고 보고.
   - 그 worktree에서 TASK-01의 시험과 서버 줄 시험(`bash scripts/test.sh` 범위)을 돌린다.
   - 적용 순서는 [397bab66 handoff-w5](../397bab66-cec6-48ee-8481-1c624fe3a19e/handoff-w5.md) "절차"의 1·2·3·5·6·7을 따르되 다음이 다르다.
     - 사전 대조: 문 링크 전부 = `a307916eaad3-room-w5`, 서비스 running, 처리 중 작업 0. 다르면 멈춤.
     - 백업 이름 `click-proof-<후보 짧은 해시>`(0700). 키트는 바꾸지 않으므로 4(키트 갱신)는 하지 않는다.
     - 문 설치: 후보 커밋에서 `hejo-release` → `hejo-install --home <루트 홈>` → `--check` 0.
     - 실물 확인: AT-CP-20·21. 기록장은 임시 폴더 사본으로만 읽는다.
     - 실패 시: `a307916eaad3-room-w5`로 `hejo-install` → `--check` → 재시작.
   - 사장에게 보낼 실제 Slack·hejo 메시지를 만들지 않는다. AT-CP-22는 사장이 한다.

   **TASK-03 (노션 진단, TASK-01과 독립, 운영 저장소)**
   - worktree = `AGENTS.local.md`의 HEJO-CLICK-PROOF 노션 진단 줄(<운영 저장소> `dcd13621`에서, 구현 담당이 생성). 증거 = 그 worktree의 `.build/notion-budget/`.
   - ops-targets.md의 실패 호출 모양(블록 구성·개수·하위 블록·`after`·`seen_last_edited`, `tool_call` 감싸개)을 가짜 opener로 재현한다. 실제 노션·토큰·직원 홈을 쓰지 않는다. 직원 `state.db`는 읽기 전용으로 호출 인자 모양만 확인해도 된다(내용을 증거 파일에 옮기지 않는다).
   - spec AC-12 판별 표를 갈래마다 '실제 호출 근거: 있음/제외/근거 없음'으로 채운다(운영 로그·`state.db` 읽기, 근거의 파일·줄·값). 대역 재현 결과는 옆 칸에 보조로만 적는다. 한 갈래 '있음' + 나머지 전부 '제외'일 때만 '확정'이고, 하나라도 '근거 없음'이면 [미확정]과 추가 관측 제안을 적는다. 확정이면 고칠 자리 후보 1~2개(장단점)를 함께 impl-report `TASK-03` 절에 적는다. 제품 코드·시험 파일은 커밋하지 않는다(재현 스크립트는 `.build/` 안에만).

   **TASK-04 (노션 진단 줄 후보, 운영 저장소)**
   - worktree = AGENTS.local.md의 HEJO-CLICK-PROOF TASK-04 줄(<운영 저장소> `5a7aa76f`에서, 브랜치 같은 이름, 구현 담당이 생성). 증거 = 그 worktree의 `.build/notion-diag/`. 2026-12-03 확인: `notion/` 폴더는 `dcd13621..5a7aa76f` 차이 0, 서버 실행 원본 `api.py`와 바이트 같음.
   - spec REQ-CP-05(AC-13~16)대로 `hermes/plugin-store/team-kit/lib/hermes_packs/notion/api.py`만 고친다: 한도 사전에 시작 시각·`mark`·보고 여부를 두고, 거부 다섯 자리에서 첫 거부 한 줄, `finished`가 먼저 꺼낼 때 한 줄. 모듈 로거를 쓴다.
   - 수락 시험 AT-CP-40~44를 `team-kit/tests/test_notion_budget_diagnostic.py`로 작성(기대값 변경 금지). 기준 커밋에서 AT-CP-40이 실패함을 먼저 기록(`cause.log`).
   - 시험 실행은 운영 저장소 AGENTS.md 146행(게이트웨이 환경 Python + `PYTHONPATH=~/.local/share/hermes-pytest:$HOME/.hermes/hermes-agent`)을 따른다. notion 관련 시험 전부 기준·후보 비교(`suite-comparison.log`). 운영 `./airport-check`가 이 worktree에서 돌면 실행해 결과를 적는다(`--rebaseline` 금지).
   - 고친 파일과 새 시험만 그 worktree 브랜치에 `git commit --only`. 운영 저장소 main·실행 원본은 건드리지 않는다.

   **TASK-05 (서버 적용, 계획 담당이 TASK-04를 검증한 뒤에만)**
   - 사전 대조: 실행 원본 `api.py` sha256 = 기준(`5a7aa76f`의 같은 파일), 서비스 running, 처리 중 작업 0. 다르면 멈춤.
   - 백업 `~/Library/Application Support/hejo-backups/notion-diag-<짧은 해시>/`(0700)에 실행 원본 `api.py` 보관 → 후보로 교체(모드 보존) → `~/.hermes/bin/hermes-plugin-store --check` 0 → 게이트웨이 정지·시작 1회(TASK-02와 같은 launchd 방식) → AT-CP-45.
   - 실패 시: 백업 복원 → `--check` → 재시작.
   - 운영 저장소 `./sync`·main 커밋은 하지 않는다(매일 자동 기록이 실행 원본을 모으므로 푸시 단계에서 계획 담당이 정리한다).
   - 사용자 결정 '2번 진행'(2026-12-03)이 이 재시작 1회·롤백 1회를 허가한다.

   **TASK-06 (노션 append 고침 후보, 운영 저장소)**
   - worktree = AGENTS.local.md의 'HEJO-CLICK-PROOF TASK-06' 줄(운영 진단 브랜치 커밋 `e01c9c60f3ffdcc73a780068cc9703c75caa9d2c`에서 새 브랜치, 구현 담당이 생성). 기준을 `e01c9c60`으로 두는 이유: 운영 main(`5a7aa76f`)은 아직 진단 줄을 모으지 않았고, 서버 실행 원본은 `e01c9c60`과 같다(2026-12-03 확인). 증거 = 그 worktree의 `.build/notion-append/`.
   - spec REQ-CP-06(AC-18~20)대로 `hermes/plugin-store/team-kit/lib/hermes_packs/notion/api.py`만 고친다. 선택 정리(`closed_early` 소음)는 spec의 조건을 따른다.
   - 수락 시험 AT-CP-50~53을 `team-kit/tests/test_notion_append_budget.py`로 작성한다(기대값 변경 금지). 기준에서 AT-CP-50의 35·200 경우가 실패함을 먼저 `cause.log`에 기록한다.
   - notion·hna 관련 시험 전부를 기준·후보로 비교한다(TASK-04의 `notion-suite.sh` 방식). AT-CP-53의 멈춤 조건을 지킨다. `./airport-check`도 돌린다(`--rebaseline` 금지).
   - 고친 파일과 새 시험만 그 worktree 브랜치에 `git commit --only`.

   **TASK-07 (서버 적용, 계획 담당이 TASK-06을 검증한 뒤에만)**
   - TASK-05와 같은 절차다. 사전 대조 기준은 실행 원본 sha256 = `e01c9c60`의 같은 파일이다. 백업은 `notion-append-<짧은 해시>`, 이어서 교체 → `--check` → 재시작 1회 → AT-CP-54. 실패하면 백업을 복원한다.
   - 운영 `./sync`·main 커밋·푸시는 하지 않는다.

   **TASK-08 (마무리: 공개 줄 통합과 운영 시험 수집)**
   - (가) 공개 줄. 작업본은 `../.worktrees/hejo-click-proof-public-20261202`(브랜치 같은 이름, 현재 `3b75934`)다.
     - `github` 원격을 fetch한 뒤 `github/main`(2026-12-03 확인 `7794445ab14976d2630d49a6033ea4b080978ee2`)을 이 브랜치에 **merge**한다(rebase·force 금지). 사전 시험에서 cherry-pick 충돌은 없었다. 충돌이 나서 의도 판단이 필요하면 멈추고 보고한다.
     - 합친 결과에서 `test_click_proof.py`·`test_room_request_guards.py`를 돌린다.
     - gate 전체를 `github/main` 단독과 합친 결과로 비교한다. 합친 결과의 실패 노드는 `github/main` 단독의 실패 노드에 포함돼야 한다(`.build/click-proof/merge/`).
     - `scan_private.py` 종료 0을 확인한다.
   - (나) 같은 브랜치에 문서 커밋을 하나 더 한다. 계획 저장소 main(`f5dce0f`)의 다음 파일을 그대로 복사해 `git commit --only`로 커밋한다.
     - `docs/changes/HEJO-CLICK-PROOF-20261202/`의 spec·tasks·handoff·plan-review·verdict·impl-report
     - `tests/acceptance/HEJO-CLICK-PROOF.md`
     - `docs/spec/current/hejo-journal-fold.md`
     - 복사 뒤 `scan_private.py` 종료 0. 개인값이 걸리면 그 파일을 빼고 보고한다.
   - (다) 운영 시험 수집. 새 시험 `team-kit/tests/test_notion_budget_diagnostic.py`·`test_notion_append_budget.py`(운영 커밋 `c25bd22b`의 바이트 그대로)를 실행 원본 `~/.hermes/plugin-store/team-kit/tests/`에 둔다.
     - 실행 원본 위치에서 두 시험을 돌린다(운영 AGENTS.md 146행 방식).
     - `./sync`·운영 main 커밋은 하지 않는다. 다음 04:30 자동 기록이 `api.py`와 함께 모은다.
     - 실행 원본의 다른 파일은 건드리지 않고, 재시작도 하지 않는다.
   - 보고: impl-report `TASK-08` 절에 합친 커밋·문서 커밋의 전체 해시, 비교 결과, 수집한 시험 파일 sha256을 적는다. git push 금지.

   **병렬 갈래: 없음(갈래 3개 미만: TASK-02는 TASK-01에 선행 의존, 독립 갈래는 TASK-01·03 두 개)**

   **금지:** git push, `hejo-ship publish`, 앱 설치·교체, team-kit 설치본 변경, `~/.hermes` 비밀 파일 열기, 실제 기록장 쓰기, 실제 사장·고객 메시지 보내기, 운영 저장소 main 커밋.
10. **가정·미확정:** 노션 실패 갈래 [미확정](TASK-03이 확정). 그 밖에 착수 차단 없음.
11. **사용자 확인:** 고위험이므로 사용자 화면 계획 승인이 필요하다(사전 위임 범위 없음).

## 보고
- impl-report.md(이 폴더)에 `TASK-01`·`TASK-02`·`TASK-03` 절로 적는다: 결과, 커밋, 로그 경로, 기준 대비 시험 결과, 소비처 점검표, 백업 위치(TASK-02), 진단 결론(TASK-03).
- impl-report.md만 이 저장소 main에 `git commit --only`.

## 인계 전 점검
- 2026-12-02 확인: 서버 문 링크가 `a307916eaad3-room-w5`이고, 이 릴리스의 `gate/journal.py` 접기 줄이 `3546d2c`와 같다. 운영 저장소 notion `api.py`가 서버 실행 원본과 같다.
- G1~G4: 요구·AC·시험·TASK 연결, 기준 커밋, 롤백 있음.
- 사전 독립 검토(30-verification 3.1 계약7): 1회차 BLOCKED(차단 2·권고 1) → 2판, 2회차 BLOCKED(차단 2) → 3판. 모두 수용([plan-review.md](plan-review.md)). 3회차 판정을 받은 뒤 G3를 통과한다. → 3회차 APPROVED, G3 통과. 사용자 화면 승인은 검토가 아니라 운영 작업 허가로 기록한다.
