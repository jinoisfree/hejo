## 검증 판정: HEJO-DISCORD TASK-03a (작업 ca0a8db5) — 검증 1회 (2026-11-25)

1. 판정: **미완료(보류)**. TASK-03a는 사장 결정 D-04(main `84f685a`, [tasks.md](../HEJO-DISCORD-20261124/tasks.md))로 중단됐다. 구 기준(`632d090`) 이식본은 운영 반영에 쓰지 않는 증거로만 보존한다.
2. 검증 조건: 교차 모델(계획·검증 Claude, 구현 Codex), 다른 대화. 검토 대상: worktree `hejo-discord-ops-20261125`, P `582067b81170967272fc19cb2753bc0739a43ee6`(부모 `5f64379` → `632d090`). 구현 보고: main 작업 폴더의 `.build/discord-ops/impl-report-task03a.md`(추적 제외).
3. 설계 적합성(4.2): 이식 절차는 인계서 2판과 맞는다. cherry-pick 두 번 → 깨끗한 트리에서 P 확정 → P 이후 커밋 없음, README 충돌 1곳 정리, 운영 쓰기 없음. 그러나 설계의 **기준 자체**가 D-04로 무효가 됐다. 이식 기준은 HEJO-HISTORY-OPS TASK-01에서 검증된 운영판 커밋 C2로 바뀐다. 따라서 이 P는 설치 후보가 아니다.
4. 직접 확인한 것(읽기, 수준 1):
   - `git status --porcelain` 빈 출력. HEAD = P. 경로 집합 `git diff --name-only 632d090 P`가 검증본 `236b017..f6ec800`의 19개 경로와 같다(`diff` 종료 0). 변경은 19 files, +2003 −12.
   - 구현 로그: `at-hd-60.exit`가 있다. 보고서상 test_discord 48개·test_telegram 38개는 통과했다. 전체 pytest·텔레그램 댓글 단독·`scripts/test.sh`는 처음에 telegram 모듈 수집 오류(종료 2)가 났다. 환경을 보완한 뒤 다시 돌린 전체 실행은 D-04로 중단했다(종료 143). AT-HD-62·63은 미실행이다. 시험은 직접 다시 실행하지 않았다(기준이 바뀌어 의미 없음).
   - 운영 무변경: 공용 릴리스 폴더는 round21 하나, `~/.hermes/plugins/hejo` 링크도 round21 그대로, `shared/hejo/discord` 없음.
5. 지적과 처분:
   - V-03a-1 / 기준 커밋 / REQ-HD-09.AC-04 기준 변경(D-04) / 등급: 차단 / 보낼 곳: 기획설계 — C2 검증 뒤 handoff-task03.md를 3판으로 고친다(기준을 C2로, AT-HD-60 비교 기대: `C2..P′` 차이 = 디스코드 19개 경로. 단 C2가 바꾼 `gate/server.py`·`schemas/hejo-wire-v1.json`·`gate/README.md`·`test_slack_move_gate.py`의 겹침 정리 규칙과 AT-SM-02 해시 재계산을 새로 정한다).
   - V-03a-2 / AT-HD-61 환경 / 기본 Hermes 시험 환경으로는 telegram 모듈 수집이 실패한다 / 등급: 환경 요인 / 보낼 곳: 기획설계 — 3판에 시험 환경 구성(읽기 경로 보완 방법)을 명시한다.
   - 메모: 보고서 33행에 따르면 링크 루프 뒤 단계 실패의 자동 롤백이 호출부(`hejo-install` 907~911행)에 보이지 않는다. 03b 롤백 설계 때 반영한다(HEJO-HISTORY-OPS TASK-03과 같은 설치 경로).
6. 원인 분류: **요구·범위 변경**(사장 결정 D-04로 이식 기준이 바뀜). 구현 오류는 아니다.
7. 미검증 범위: 새 기준에서의 AT-HD-60~63 전부, 03b, 실물 M1~M10·M6b.
8. 다음 조건: HEJO-HISTORY-OPS TASK-01의 C2가 검증 완료되면 계획 담당이 handoff-task03.md 3판을 쓰고 계획 검증을 받은 뒤 새 worktree에서 다시 이식한다. 그 전에는 이 작업을 진행하지 않는다.
