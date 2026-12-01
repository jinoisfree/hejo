# HEJO-ROOM-SERVER-LINE 계획 검증 기록

## 1회차 · BLOCKED (planHash `e8d63a0d…9c98`, 작업 ID 397bab66)

대상: `design.md`·`handoff-s0.md` 1판(커밋 `188b756`). 지적 5건 모두 차단이다. 다섯 건 모두 근거를 직접 확인했고 전부 수용한다. 보완본은 `handoff-s0.md` 2판과 `design.md` 1·3절 수정이다.

| ID | 처분 | 확인한 근거 | 반영 |
|---|---|---|---|
| R1 후보 추가분·pr12 처분 추적 | 수용 | `git diff --numstat 73f31ef a609eb3`에서 `test_guide_buttons.py`(+80)·`test_guide_split_policy.py`(+30)·`reply_rules.py`(+16) 등 15파일을 확인했다. pr12 패치 4종이 에이전트 관리 round8 산출물에 있고 각 6파일을 건드린다. 1판은 73f31ef→c0fda0d의 삭제 쪽만 봐서 후보가 더한 동작을 놓친다 | AC-00a를 세 비교(① a609eb3→c0fda0d 삭제 쪽, ② 73f31ef→a609eb3 양쪽, ③ pr12 덩어리)로 넓혔다. 행마다 공개 `파일:줄`·시험 노드 ID 또는 이식 대상 연결을 요구한다. (라)는 원본을 보존하고, 3·5절에 S1 처분 전 보존을 명시했다 |
| R2 실시간 대기 시험 | 수용 | 공개 `gate/tests/test_room_request_v2.py`의 승인 시각 복구 시험이 `asyncio.sleep(1.1)`로 시각 변화를 기다린다. 공개 시험 전체에 1초 이상 실제 sleep이 여럿 있다(`time.sleep(20)`, `(30)`, `asyncio.sleep(9)` 등, 시험·고정 장치·대역 CLI). 전체 pytest를 그대로 돌리면 2026-12-01 사용자 제약을 어긴다 | AC-00e를 새로 넣었다. 실행 전에 판정 기준 ⑴~⑶으로 정적 목록을 확정하고 `--deselect`로 뺀다. 빠진 노드는 [미실행·시간 제약]이고 두 기준에서 같이 뺀다. `--durations=0`에서 2초 넘은 미분류 노드를 보고하게 했다. 가짜 시계 전환은 S1 설계 몫이다 |
| R3 격리 실행·완전한 비교 | 수용 | 참조 `run-gd.sh`는 상대 경로 `env.sh`를 source하고, 고정 임시 경로(`<고정 임시 폴더>`)를 지우고, grep으로 집계한다. 두 기준 worktree에는 그 `env.sh`가 없다 | 9절에 새 실행기 요건을 적었다: `mktemp -d`, 자기가 만든 폴더만 삭제, 키트 트리는 복사해서 쓰고 SHA 기록, `--collect-only` → junit XML → `.exit`. AC-00d에 결과 분류 9종과 완전성 등식(수집 = 결과 + 제외, 결과 없음·수집 오류 0)을 넣었다 |
| R4 AC별 기대값·반려 조건·G1~G4 | 수용 | 사전 위임 범위가 없고(`AGENTS.md`), 10-planning 게이트는 읽기 전용이라고 면제되지 않는다 | AC마다 독립 기대값(① 41파일 목록, ② 15파일, ③ 6파일×4, 설치 파일 SHA, GD 참조 12건, 공개 기준선 4건)과 반려 조건을 적었다. 8절에 계획 담당 수동 검사 ⓐ~ⓕ를, 끝에 S0 범위 G1~G4 판정을 넣었다. 위험도를 경미에서 일반으로 올렸다 |
| R5 절대 경로 | 수용 | `design.md:24`에 공용 릴리스 폴더 절대 경로가 있었다. 인계서에도 worktree 상대 경로와 venv 경로가 있었다 | 추적 문서의 경로를 모두 자리표시자(`<HOME>`, `<릴리스 폴더>`, `<S0 산출물>`)와 `AGENTS.local.md` 참조로 바꿨다. 실제 경로는 추적하지 않는 `AGENTS.local.md`에 옮겼다. AC-00f에 보고서·산출물 요약의 공개 기준과 `scan_private` 신규 0 확인을 넣었다 |

## 2회차 · BLOCKED (planHash `16ee5cb9…b3b1`)

대상: `handoff-s0.md` 2판(커밋 `c9e66bb`). 차단 4건과 권고 1건을 모두 직접 확인했고 전부 수용한다. 보완본은 `handoff-s0.md` 3판이다.

| ID | 처분 | 확인한 근거 | 반영 |
|---|---|---|---|
| R6 설치 검증기 차이 기대값 오류 | 수용 | `git diff --numstat 73f31ef 64a20c7 -- install` 결과는 `229 7 install/check_google_compat.py` 한 줄이다. 1판의 "+182 −7"은 상위 작업 impl-report의 이전 시점 수치(V-1 첫 커밋 기준)를 옮겨 적은 것이다 | design.md 1절과 AC-00c를 +229 −7로 고쳤다. 비교 명령 세 개(73f31ef↔64a20c7, 73f31ef↔a609eb3, 64a20c7↔c0fda0d)와 각 기대 출력을 계획 담당 실측값으로 적었다 |
| R7 GD 입력 격리 단위 | 수용 | 73f31ef `test_google_legacy.py`는 `library.parents[3]`에서 지원 선언 `legacy.team.commit`(`8bf1ef46…`)을 `git archive`한다. `test_google_deployment.py`는 `parents[2]/bin`의 실행 파일을 쓴다. 참조 클론은 HEAD `5fc52892`이고 추적하지 않는 `hermes/bin/hermes-room-request` 하나가 있다. 클론에 `8bf1ef46…`가 있고, 저장소에 `legacy.hejo.commit`(`a3df84e4…`)이 있다(계획 담당 `git cat-file -e` 확인) | 9절에서 격리 단위를 "참조 운영 저장소 클론 전체(`.git`·추적 안 하는 파일 포함) `cp -a`"로 정했다. 사전 확인 6항목(`gd-input-check.txt`, 실패 시 실행 중단)과 실행 뒤 원본 무변경 확인을 넣었다 |
| R8 공개 기준선 개수 상한 → 집합 | 수용 | 상한(≤4)은 다른 실패로 바뀌어도 통과시킨다. 상위 작업 impl-report 20절 U1 표에 4건의 이름이 남아 있다. 네 함수가 c0fda0d와 73f31ef 모두에 있는 것을 `git show`로 확인했다 | AC-00d를 노드 ID 집합 정확 일치로 바꿨다(E_GD 12, E_PUB 4, E_OPS = 둘의 합집합, 대상 failed ∪ error ∪ xpassed, 시간 제약 노드는 양쪽에서 제외). 수락 ①~④를 적고, 설명은 수락을 대신하지 않으며 불일치면 멈춰 보고한다고 적었다. 8절 ⓓ도 세 집합 대조로 바꿨다 |
| R9 고정 임시 경로 인용 | 수용 | 1회차 R3 행에 고정 임시 경로 리터럴이 있었다 | 자리표시자 `<고정 임시 폴더>`로 바꿨다. 작업 폴더 전체에 절대 경로 grep 0건 |
| R10 검토 기록 경로 불일치 | 수용 | 호스트 기록 경로는 작업 ID 폴더인데 실제 문서는 `HEJO-ROOM-SERVER-LINE-20261202` 폴더에 있었다 | 중복 작성 대신 작업 문서 폴더를 `git mv`로 `docs/changes/397bab66-cec6-48ee-8481-1c624fe3a19e/`로 옮겼다. 이 폴더가 유일한 원본이며 design.md 머리에 옛 이름을 적었다. 보고서 경로도 이 폴더로 고쳤다 |

## 3회차 · BLOCKED (planHash `06442ab7…99e7`)

대상: `handoff-s0.md` 3판(커밋 `0044487`). 차단 2건과 권고 1건을 모두 직접 확인했고 전부 수용한다. 보완본은 `handoff-s0.md` 4판이다.

| ID | 처분 | 확인한 근거 | 반영 |
|---|---|---|---|
| R11 E_OPS 근거 부족 | 수용 | `gd-tests-ref73f31ef5.log`는 GD 8파일 범위다. 실패 4건 기록은 공개 커밋에서 관측한 값이다. 73f31ef 전체 실행을 같은 범위로 기록한 로그는 없다. 함수가 있다는 사실만으로는 결과를 예측할 수 없다 | E_GD·E_PUB만 확정 기대값으로 두었다. 서버 전체는 가설 H_OPS로 바꿨다. 첫 측정은 S0이 수락·반려하지 않고, 격리·완전성과 차이 전부의 원인 조사를 보고한다. 계획 담당이 S0 판정에서 서버 기준선 B_OPS를 판정 기록으로 확정한다. 격리·완전성이 깨지면 확정하지 않고 재실행을 시킨다 |
| R12 결과 유형 미비교 | 수용 | 3판은 failed ∪ error ∪ xpassed를 합친 뒤 ID만 비교했다. 기대 실패 노드가 fixture 오류(error)로 바뀌어도 합집합은 같아서 수락된다 | 비교 단위를 (노드 ID, 결과 유형) 쌍으로 바꿨다. 기대 노드의 유형이 바뀌는 것과, 기대 밖의 error·xpassed를 각각 차이로 센다. E_GD는 나머지 노드 passed와 skipped·xfailed의 참조 일치까지 요구한다. 8절 ⓓ도 같은 기준으로 고쳤다 |
| R13 짧은 basetemp | 수용 | 상위 작업 impl-report 환경 절에 pytest 기본 경로에서 AF_UNIX 경로 길이 때문에 문 시험이 시작되지 않았고, 짧은 `--basetemp`로 해결한 기록이 있다 | `--basetemp`·`TMPDIR`는 `<짧은 임시 루트>` 바로 아래에 짧은 템플릿으로 실행마다 `mktemp -d`한다. 실제 루트와 템플릿은 `AGENTS.local.md`에 적고, 사용한 경로 길이를 `env.resolved`에 기록한다 |

## 4회차 · BLOCKED (planHash `90a12066…bc03`)

대상: `handoff-s0.md` 4판(커밋 `14ef3bd`). 차단 1건과 권고 1건을 모두 확인했고 전부 수용한다. 보완본은 `handoff-s0.md` 5판이다.

| ID | 처분 | 확인한 근거 | 반영 |
|---|---|---|---|
| R14 XML로는 xpassed를 못 가림 | 수용 | 검토자가 든 pytest junitxml 동작(비엄격 XPASS의 통과 보고서가 `append_pass`로 가서 XPASS 표지가 남지 않음)과 4판 절차(⑤ XML만으로 결과표 계산)를 대조했다. 이 절차로는 "예상 밖 xpassed는 차이" 기준을 판정할 수 없다 | 결과 원본을 실행기의 pytest 플러그인(`-p`, `<S0 산출물>`에 둠, 저장소 시험 무변경)이 남기는 보고 기록 JSONL로 바꿨다. 기록 항목은 nodeid·when·outcome·wasxfail·longrepr 첫 줄과 수집 실패다. 최종 유형 규칙을 명시했다. XML과는 노드별로 대조하고, XPASS로 설명되지 않는 불일치는 실행기 결함으로 보고 멈춘다. 8절 ⓒ도 고쳤다 |
| R15 GD 기대값 출처 표현 | 수용 | 참조 로그 6행이 280노드 수집이다. 맨 끝 요약은 `12 failed, 268 passed`이고, 8파일 밖 `test_google_disconnect.py`가 포함돼 있다. 268 − 11 = 257 passed로 검토자 계산과 같다 | E_GD를 "9파일 참조 실행에서 8파일 노드를 먼저 거른 결과(269노드: passed 257, failed 12), 그다음 시간 제약 제외"로 고쳤다. 추출 결과는 `e_gd.expected`로 남긴다 |

## 5회차 · APPROVED (planHash `2a93df9d…46ad`)

대상: `handoff-s0.md` 5판(커밋 `ed0ec53`). 지적은 0건이다. 계획을 바꾸지 않고 그대로 유지하며, 예약된 구현 담당이 S0을 시작한다. 1~4회차 지적 R1~R15는 모두 수용했고 5판에 반영돼 있다.
