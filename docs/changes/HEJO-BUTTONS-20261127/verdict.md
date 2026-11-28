# HEJO-BUTTONS 판정

## 1회차 (2026-11-28) — 미완료

- 대상: TASK-04(team-kit 호환 확인, 코드 변경 없음)만 실행됨. 운영 저장소 확인용 worktree(경로 `AGENTS.local.md`), 기준 `ba3aa47fe501efdb1faaa964b5834e652e237a57`, 증거 그 worktree `.build/buttons/`(`base.txt`·`teamkit-check.py`·`teamkit-check.log`·`report.md`). TASK-01~03·05·06은 착수 전.
- 검증 조건: 교차 모델(계획·검증 Claude, 구현 Codex). 고위험.

### 직접 확인한 것
| 확인 | 결과 |
|---|---|
| 착수 조건 | `github/main` = `db5a446`, FOLLOW 공개 `3fcf5d3` 미포함(구현 보고의 `merge-base` 종료 1과 같음). 운영 설치는 FOLLOW 운영 릴리스를 가리킨다는 보고. 따라서 TASK-01 착수 불가가 맞고, TASK-04만 한 것이 handoff 9번과 맞다 |
| 확인용 worktree | `git status --short` 출력 없음, HEAD `ba3aa47f`. 제품 변경·커밋 없음 |
| `teamkit-check.log` | 일반 스레드 8개 입력은 모두 통과(hook 없음). 새 누름(`std:approve`·`std:confirm`·의견·`std:comment`)에는 질문 맥락이 붙고 본문이 유지된다 → spec 1절 가정 중 "기본 버튼·의견 누름 호환"은 일반 스레드에서 성립. 등록 보고 스레드 8개는 옛 답·대조 글 포함 **모두** `skip`(starter_plugins_thread) |
| 코드 읽기 `starter_plugins.py` `skip_report_thread`·`collect` | 보고 스레드는 사장 글을 LLM에 보내지 않고 막는다. 그 대신 `collect()`가 기록장(`read_thread`)을 폴링해 사장 글을 처리하고 `processed`에 seq를 남긴다. 취소 알림 이벤트는 기록장에 없으니 폴러가 볼 수 없다. 폴러가 이미 처리한 답을 뒤에 지워도 `decision`은 그대로 남는다 |
| 더 넓은 범위(`__init__.py` 1142-1188·1507, `hermes_execution/__init__.py` 2780-2788, `app_results.py` 31, `proposal_decisions.py` 404) | `pre_gateway_dispatch` 소비자가 더 있다: org_review, starter_plugins, reviews, handler, opinion, app_results, proposal_decisions, link_decisions, conflict_decisions, video_job. 기록장 폴러도 더 있다: learning_report, paseo_autofix, org_review, proposal_decisions, native_tools. 구현 담당은 첫 불일치에서 멈췄으므로 이들은 미판정이다 |
| 본체 busy 기본값(보고 인용 `run_config_loaders.py`·`run_busy.py`) | 기본은 interrupt다. 하위 작업·압축 중이면 queue로 강등된다. 사전 처리기가 소비한 글은 busy 처리에 닿지 않는다. 계획 담당은 본체를 다시 읽지 않았다(보고 인용 수준) |

### 설계 적합성(4.2)
- 코드 변경이 없어 적합성 판정 대상이 없다. 확인용 스크립트·보고는 추적 제외 `.build/`에 있다(규칙 준수).

### 원인 분류: 설계 가정 오류(요구 불변)
- spec 1절·4.4가 가정한 것: "답은 `MessageEvent`로 직원(LLM)에게 가고, 취소 알림도 같은 길로 가면 된다."
- 실제 직원 쪽의 소비 경로는 셋이다.
  - (1) LLM 턴.
  - (2) `pre_gateway_dispatch` 사전 처리기. 누름을 바로 실행하고 LLM에 보내지 않는다(skip).
  - (3) 기록장 폴러. 스레드 글을 나중에 읽어 처리한다.
- (2)(3)에서는 취소 알림이 닿지 않는다. (2)에서는 원래 답이 LLM에 가지 않았는데 알림만 LLM에 갈 수도 있다. (3)에서는 이미 처리한 답을 지워도 결정이 남는다.
- 사장 결정("모두 먼저 보내기", 이미 한 일은 되돌리지 못하고 알림으로만 알린다)은 바뀌지 않는다. 바뀌는 것은 **알림을 어디로 어떻게 보내느냐**라는 계약 세부다.
- 경로별 사실이 모이기 전에는 설계를 정하지 않는다(추측 설계 금지).

### 수정 계획
1. TASK-04를 이어서 한다(조사 확장, 코드 변경 없음, 같은 확인용 worktree).
   - 위 사전 처리기 10곳과 기록장 폴러 5곳마다, 같은 가짜 이벤트·임시 홈 방식으로 표 한 줄씩 만든다. 각 줄에 적을 것:
     - (a) 기본 승인·확인·의견·`std:comment` 누름을 소비하는가(skip/통과), 소비하면 바로 실행하는가.
     - (b) 취소 알림 이벤트가 그곳에서 어떻게 되는가.
     - (c) 폴러라면 처리 전 취소(기록 `delete`)와 처리 뒤 취소에서 각각 무엇이 남는가.
     - (d) 그 소비자가 다루는 스레드·버튼 묶음.
   - 결과는 `.build/buttons/consumers.md`와 로그에 남긴다.
   - 불일치가 나와도 멈추지 않고 표를 끝까지 채운다.
   - 이번 조사 지시에 한해 handoff 9번 TASK-04의 "첫 차이에서 멈춤"을 대신한다.
2. 계획 담당은 표를 받아 취소 알림 계약을 다시 정해 spec 5판을 쓰고 계획 검증을 다시 받는다. 후보:
   - 원래 답이 간 경로로만 알림을 보낸다.
   - 사전 처리기·폴러가 처리했으면 문 쪽 알림 대신 그 소비자가 `delete`를 읽어 대응한다(team-kit 변경, 범위 확대).
   - 위 둘이 모두 안 되면 그 스레드 종류에서는 취소를 내보이지 않는다.
   - 범위가 team-kit 변경으로 넓어지면 사장에게 알린다.
3. TASK-01 착수 조건(FOLLOW 공개 반영)은 그대로다.

- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 미완료, condition 교차 모델.

## 2회차 (2026-11-28) — 미완료(조사 확장 완료, 설계 재결정 대기)

- 대상: TASK-04 조사 확장. 같은 확인용 worktree, 기준 `ba3aa47f`. 증거 `.build/buttons/consumers.md`·`consumers-check.py`·`consumers.log`(76줄, 끝 `PASS`). 제품 변경·커밋 없음(`git status --short` 출력 없음, 계획 담당 직접 확인).

### 직접 확인한 것
| 확인 | 결과 |
|---|---|
| 표 범위 | 사전 처리기 10곳 + `read_thread` 사용처 5곳, 행마다 승인·확인·의견·`std:comment`·취소, 처리 전·후 delete 결과가 있다. 1회차 지시 범위와 같다 |
| 로그 대조 | `deleted-before`: org_review·starter_plugins 결정 0. `visible`/`deleted-after`: org 결정 1·processed `['2']`, starter `public` 유지 → 처리 뒤 delete는 되감지 않는다. `link retract → skip`. `quoted-opinion retract: decision calls [('1','1'),('2','1')]` |
| 인용 재해석 재현(`consumers-check.py` 161-167, `link_decisions.py` `handle`) | 시험은 취소 글의 인용 라벨을 `'모두 연결'`로 바꿔 넣었다. 버튼 없는 사장 글로 들어가자 `handle`의 자유 글 경로가 묶음 결정을 다시 실행했다. **취소 알림 본문에 원래 답 글자를 인용하면 새 명령이 될 수 있다**는 것이 확인됐다 |
| 즉시 실행 처리기 | app_results·proposal_decisions·link_decisions·conflict_decisions·report_review는 누름을 바로 실행하고 따로 장부에 남긴다. 답 delete로 되돌아가지 않는다(사장 결정 "이미 한 일은 되돌리지 못함"과 같은 성질) |
| 영향 없음 | vault_backup_approval·opinion_reply·video_job은 hejo에서 모두 통과. learning_report·paseo_autofix·proposal parent·native_tools 조회는 결정 장부가 없다 |

### 설계 적합성(4.2)
- 코드 변경 없음. 조사 도구는 추적 제외 `.build/`에만 있다.

### 판정
- 이번 배정(조사 확장)은 완료다. 작업 전체는 미완료다. 원인 분류는 1회차와 같은 설계 가정 오류다.
- 조사로 정해진 사실:
  1. 취소 알림 본문에 답 글자를 인용하면 안 된다(재해석).
  2. 폴러(org_review·starter_plugins)는 처리 전에 delete되면 취소가 온전히 된다. 처리 뒤면 남는다.
  3. 즉시 실행 처리기 5곳은 알림을 skip하거나 안내 답을 보내며, 결정은 남는다.
- 취소 알림을 직원 쪽 자동 처리기에서 어떻게 다룰지는 team-kit 변경 여부에 달려 있다. 이는 범위 확대이므로 사장 결정이 필요하다(remember 제약). 결정을 받은 뒤 spec 5판을 쓰고 계획을 다시 검증받는다.
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 미완료, condition 교차 모델.

## 3회차 (2026-11-28) — 미완료(착수 보류 정당, 계획 재검증 진행)

- 대상: TASK-07 착수 보류 보고. 구현 담당은 5판에 재검증 통과 기록이 없음을 확인하고 worktree 생성·코드 수정·커밋 없이 멈췄다(사전 `grep`만, 읽기). 계획 담당 확인: 마지막 APPROVED는 4판 `1244409`이다(plan-review 4회차). 5판 `220bfda`에는 재검증 기록이 없었다. 보류는 handoff·규칙에 맞다.
- 설계 적합성(4.2): 코드 변경 없음.
- 원인 분류: 계획 절차 누락(계획 담당이 승인 뒤 변경분 재검증을 거치지 않고 plan을 냄). 그 뒤 계획 담당이 5판 변경분 독립 검토를 돌렸고 결과는 BLOCKED였다(HB-R5-01~07, 차단 3: 직원 쪽 반영 방향, 처리 함수 범위, 시험이 가짜 구현을 못 거름). 6판에 모두 반영했다(plan-review 5회차). 다음은 6판 재검증 통과 뒤 TASK-07이다.
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 미완료, condition 교차 모델.

## 4회차 (2026-11-28) — 미완료(착수 보류 정당, 6판 승인 완료)

- 대상: TASK-07 착수 보류 보고(읽기만, 변경·커밋 없음). 보류 이유는 6판 승인 기록이 없다는 것이었고, 맞다(호스트 기록 round 4 = 4판).
- 조치: 계획 담당이 6판을 독립 검토에 넘겼고, 결과는 APPROVED(plan-review 6회차)다. 권고 6건은 표기·절차만 고쳤다. 이제 TASK-07 선행 조건(계획 재검증 통과)이 충족됐다.
- 설계 적합성(4.2): 코드 변경 없음.
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 미완료, condition 교차 모델.

## 5회차 (2026-11-28) — 부분(TASK-07 후보 통과, 커밋만 남음) · 작업 전체 미완료

- 대상: TASK-07. 운영 저장소 확인용 worktree(경로 `AGENTS.local.md`), 기준 `ba3aa47f`, 브랜치 `hejo-buttons-kit-20261128`, 미커밋 15개 파일(+188줄). 증거는 그 worktree `.build/buttons/`.

### 직접 확인한 것
| 확인 | 결과 |
|---|---|
| `git status`·`git diff --stat` | 보고와 같은 15개 파일. 공통 함수 `delivery.is_retract_event` 하나를 두고, 11개 처리 함수(project_dispatch `capture`, org_review·starter_plugins `skip_report_thread`, report_review·vault_backup_approval·opinion_reply·app_results·proposal_decisions·link_decisions·conflict_decisions·video_job `dispatch`)와 instagram-dm 2개 함수 맨 앞에서 `None`을 돌려준다. 다른 줄은 바뀌지 않았다 |
| `hooks.txt` | spec 4.9 `grep` 결과와 realpath로 정리한 실제 함수 13개. team-delegation `__init__.py`는 `hermes_execution`을 가리키는 링크이고, yaml은 선언이라 함수가 아니다. spec 목록과 같다 |
| `test_retract_dispatch.py` | 11개 함수 × (알림만 / 알림+버튼 / 승인 버튼+취소 표시)를 시험한다. 기대값: 결정 경계 함수 호출 0(spy), 원천(`source`) 조회 전에 반환, 임시 홈 파일 0. `capture` 뒤 `admitted`에서 `record_request` 0. AST로 모든 등록처를 모아 시험 목록과 1:1로 비교한다(빠뜨리면 실패). instagram-dm 2개는 `test_draft_review.py`에서 `_facility_owns` 호출 0과 명령 0으로 확인한다. AT-HB-42 (가)와 목록 조건을 충족한다 |
| `comparison.log` | 표시 없는 대조 입력에서 13개 처리기 결과가 `consumers-fixed-before.log`와 같다. 전후 파일 해시 15개 확인. AT-HB-42 (나)(다) 충족 |
| team-kit 전체 시험 | 기준 7 실패·5497 통과, 후보 같은 7 실패·5532 통과. 새 실패 0, 고쳐진 실패 0. 7개는 모두 `test_all_profile_prompt_budget.py`(실제 프로필 설정을 읽는 예산 시험)이고, 임시 홈 격리 때문에 기준본에서도 똑같이 실패한다. 회귀 아님 |
| instagram-dm 687 통과, AT-HB-42 35 통과, `./airport-check` 두 방식 종료 0, `git apply --reverse --check`·`git diff --check` 0 | 보고와 같다 |
| `threads.log` | 실제 문 기록장 스레드 수 전후 275 → 275, 새 스레드 0(HB-R6-04) |
| 후보 산출물 | `candidate/task07.patch`, `sha256.json`(15개 파일) 있음 |

### 설계 적합성(4.2)
- spec 4.9와 맞다. 공통 함수는 team-kit 공용 라이브러리 한 곳에 있다. instagram-dm은 기존 `_delivery()` 경로로 같은 함수를 쓴다(두 번째 원본 없음). 각 처리 함수 맨 앞에서 반환하므로 "통과 = 첫 줄 `None`, 부수효과 0" 정의대로다. 새 칸·새 저장 없음. 실행 원본·운영 main은 손대지 않았다(4.9 반영 방향 준수).

### 판단
- 구현 담당은 handoff TASK-07 (4)의 "기존 시험 통과 뒤 커밋"을 엄격하게 읽고 커밋을 보류했다. 실패 7건은 기준본과 같은 환경성 실패이고 이 작업과 무관하므로 커밋해도 된다(규칙 30: 기준본과 같은 실패는 회귀가 아님). 커밋 메시지나 보고에 그 7건과 `comparison.log`를 적는다.
- 착수 조건 변화: 계획 담당이 확인한 결과 `github/main` = `6fdb0e0`이고 FOLLOW 공개 `3fcf5d3`을 포함한다(`merge-base --is-ancestor` 0). FOLLOW verdict는 판정 완료다(AC-23 사장 관측만 대기, 부분 완료 사유 아님). 공개 TASK-01을 시작할 수 있다.
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 미완료(작업 전체), condition 교차 모델.

## 6회차 (2026-11-28) — 미완료(TASK-07 커밋 완료, TASK-01 설계 결함 보고)

- TASK-07: 운영 저장소 확인용 worktree 브랜치 `hejo-buttons-kit-20261128`에 커밋 `b2ebd21595deaa962890707331a5c4a063afb3af`(계획 담당이 `git log -1`로 확인, 커밋 훅의 airport 검사 통과 보고). 후보 확정.
- TASK-01: 공개 worktree(`github/main` `6fdb0e0`)를 만들고 기준본을 기록했다. 제품 변경 없음(`git status --short` 출력 없음, 계획 담당 확인). 기준본 상태: `scripts/test.sh` Python 657 통과·1 실패(`test_at_htr_02_tracked_sources`, 기준본에서 이미 실패), 앱 시험은 임시 경로 소실로 끊겨 새 basetemp로 남은 부분을 다시 돌려 통과, `scan_private` 0.
- 구현 담당의 설계 보고(`notice-contract.md`, `check-notice-size.py`, `notice-size.log`): 6판 4.2의 "한 `notices` 행 안 `asks` 전체 목록"은 질문 수에 따라 커지는데, `HistorySession.rows`는 행 사이에만 커서를 두고 페이지가 `PAGE_BYTES`(512 KiB)를 넘으면 413을 낸다(`gate/history.py` 143·325-379, 계획 담당이 코드로 확인). 질문 774개 행은 549,057바이트이고 limit=1에서도 413이었다. 맞는 지적이다.
- 설계 적합성(4.2): 제품 변경 없음.
- 원인 분류: 설계·계약 오류(요구 불변). 화면 요구(AC-20·21: 질문 줄, 남은 수, 답한 질문 접기)는 그대로 두고 자료 계약만 바꾼다. 사용자 결정 범위 밖의 세부라 사용자 재확인은 필요 없다.
- 수정(spec 7판 4.2·4.5·AC-20, 수락 시험 AT-HB-14·14b·35): `notices` 행은 크기가 정해진 미리보기(`asksPreview` 최대 3, `asksWaiting`, `asksAnswered`, 글 240바이트 이하)만 둔다. 전체 질문은 새 조회 `asks{key, cursor, limit}`가 기존 rows 페이지 규칙으로 질문 하나 = 행 하나로 준다. 앱은 "질문 N개 더"·답한 질문 펼치기·모아서 보내기 때 그 조회를 쓴다. 승인 뒤 계약 변경이므로 계획 재검증을 받는다.
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 미완료, condition 교차 모델.

## 7회차 (2026-11-28) — 부분 완료(TASK-01 구현, 차단 1·권고 5 수정 필요)

- 대상: 공개 worktree 브랜치 `hejo-buttons-public-20261127`, 커밋 `c68a9c1a2a3eadf4ebaade42ec9d2fb332667ae1`(기준 `6fdb0e0`), 13개 파일(+1314/−100). 구현 보고 [impl-report.md](impl-report.md).
- 검증 조건: 교차 모델. 계획 담당이 코드를 직접 읽었다(`reply_rules.py`, `adapter.py` click·_deliver_answer·change_answer·receive). 별도 독립 코드 검토자(하위 에이전트)가 diff·명세·임시 사본 시험으로 결함을 찾았고, 계획 담당이 그중 TK1-01·03·04를 코드로 다시 확인했다.

### 직접 확인한 것
| 확인 | 결과 |
|---|---|
| 시험 | 수락 19개 통과(`acceptance-final.log`). 전체 `scripts/test.sh`는 기준 657 → 후보 676 통과이고, 같은 1건(`test_at_htr_02_tracked_sources`, 기준본에서도 실패)만 실패한다. 새 실패 0(`comparison-task01.log`). scan 0, delivery 0. 앱 시험은 basetemp를 바꿔 다시 돌려 통과 |
| 기존 시험 기대값 변경 3건 | `test_boundaries`·`test_delivery_parity`·`test_gate_extensions`의 프레임 순서가 AT-HB-08·12의 새 순서(기록 → 전달 → 표시 → ack)로 바뀌었다. AT 번호 주석이 있고, 회귀를 가리지 않는다. wire 해시 갱신에도 AT-HB-15 주석이 있다 |
| 잠금·최대 한 번 전달·취소 판정·옛 답·크기 상한·`asks` 모양 | 명세와 맞다(독립 검토와 계획 담당이 같은 결론) |

### 결함
| ID | 심각도 | 내용 | 확인 |
|---|---|---|---|
| TK1-01 | 차단 | 갈래 없는 일반 사장 글이 앞 질문 전부의 `answer`가 되어, **원래 버튼(Hermes 승인 요청 등)을 더 누를 수 없다**(`adapter.py` `click`의 `projected["answer"] and not repeat`). Hermes 승인 대기가 시간 초과까지 묶인다. 원인은 명세 4.3·4.4의 모호함(계약 결함)이다 | 계획 담당이 코드로 확인. 독립 검토가 임시 시험으로 재현 |
| TK1-02 | 권고→수정 | `receive`가 falsy를 돌려주면(처리 중 방 구성원 변경, 스레드 삭제 등) `click`이 `click_ack`도 요청 id가 달린 오류도 보내지 않는다. `retract`는 `delete` 뒤 `retract_ack`가 빠져 앱이 "확인 중"에 머문다 | 코드(`_deliver_answer`, `change_answer` 끝) |
| TK1-03 | 권고→수정 | 방에서 답 글을 `recipients:[직원]`로 **먼저** 기록한 뒤 `receive`가 `room_context`를 계산한다. 그래서 놓친 방 글 맥락이 0이 된다(`rooms.py` 97-99는 recipients가 있는 마지막 글 이후만 본다). 회귀다 | 계획 담당 확인 |
| TK1-04 | 권고→수정 | `notices` 종 조건에서 `posts[-1]['role'] != 'owner'`를 지워, 사장이 목표 답을 한 직후 남은 질문의 종이 다시 켜진다 | 계획 담당 확인(diff 194-195) |
| TK1-05 | 권고→수정 | 기본 4개 버튼이 `message` 프레임을 만들 때만 붙는다. 나중에 질문이 되는 글(스트리밍 `edit`로 승인 요청 문구 완성, 뒤에 오는 `state{asked}`)은 실시간 프레임에 기본 버튼이 없다(AC-03 실시간 불일치) | 독립 검토 |
| TK1-06 | 권고→수정 | AT-HB-13·06·08·12·14b 시험이 행의 요구를 다 확인하지 않는다(Q1 `answer.label`·Q2 `text` 미확인, "다른 방"을 방 구성원이 아니라 기능 검사로 시험, 취소 뒤 레코드 수·같은 버튼 재누름 미확인, 원래 버튼 취소 뒤 버튼 없음 미확인, 라벨 제어 문자 제거 미확인) | 독립 검토 |

### 설계 적합성(4.2)
- 칸·원본은 명세와 같다. 규칙은 `gate/reply_rules.py` 한 곳에 있고, 기록장 레코드 종류는 그대로이며, 새 저장은 없다. 기존 `_native_click_lock`은 질문별 잠금으로 대체됐다(4.4 의도와 같음).
- TK1-01은 구현이 명세를 따랐는데 명세 자체가 원래 버튼을 고려하지 않은 것이다. 명세 4.3·4.4·AC-15를 정정했다: 목표 답이 일반 답보다 우선하고, 해결 전 원래 버튼 질문은 일반 글을 답으로 보지 않는다. AT-HB-11c를 더했다.

### 원인 분류
- TK1-01: 설계·계약 오류(정정함). TK1-02~05: 구현 결함. TK1-06: 시험 약함.

### 수정 계획(같은 공개 worktree, TASK-01 이어서)
1. TK1-01: 명세 4.3 (1)~(3)(목표 답 우선, 해결 전 원래 버튼 질문은 일반 글을 답으로 보지 않음, 취소 뒤 다른 살아 있는 답이 있으면 그 답)을 `history_queries`(질문 `answer`·waiting·`asksPreview`/`asksWaiting`)와 `click` 막음에 적용한다. 원래 버튼 해결이 실패하면 직원 글 버튼도 지운다(4.4). AT-HB-11c (가)~(사)를 구현한다.
2. TK1-02: `_deliver_answer`·`change_answer`의 모든 실패 경로에서 요청 `id`가 달린 오류(`button_expired`/`journal_write_failed` 등)를 보낸다. 취소는 `delete`를 쓴 뒤 알림 전달이 실패해도 `retract_ack`를 보낸다(취소 자체는 됐으므로). 실패 사례 시험을 더한다.
3. TK1-03: 방 답은 `room_context`를 기록 **전에** 계산해 `receive`에 넘긴다(예전 경로와 같은 맥락). 방 질문과 누름 사이에 다른 직원 글이 있는 시험을 더한다.
4. TK1-04: 종 조건을 예전처럼 "마지막 글이 사장 글이면 다시 울리지 않음"으로 되돌리되, 질문 행은 남긴다(AT-HB-14). 시험을 더한다.
5. TK1-05: 질문 판정이 바뀌는 `edit`·`state` 프레임에도 기본 버튼(모양 값 포함)을 같이 실어 보낸다(투영 한 곳에서 계산). 시험을 더한다.
6. TK1-06: AT-HB-13·06·08·12·14b 시험을 행 기대값대로 보강한다.
7. 전체 `scripts/test.sh`(기준본과 비교), scan, delivery를 다시 돌리고 `git commit --only`.

- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료, condition 교차 모델.

## 8회차 (2026-11-28) — 부분 완료(TASK-01 수정 통과, 명세 보강 2건 구현 남음)

- 대상: 공개 worktree 커밋 `5e3b57e`(부모 `c68a9c1`), 9개 파일(+409/−77). 구현 보고 impl-report 8회차 덧붙임.
- 검증 조건: 교차 모델. 독립 코드 재검토자(하위 에이전트)가 diff와 Hermes 해결기 원본을 읽었고, `git archive` 임시 사본에서 수락·관련 시험 59개를 다시 돌려 통과했다(사본에 `.git`이 없어 생긴 AT-DK-22·27 실패는 구현 담당 로그에서 통과, 회귀 아님). 구현 담당 증거: 수락 33 통과, 전체 690 통과 + 기준과 같은 1 실패, 앱 시험 종료 0, 변이 검사에서 AT-HB-11c 3건이 실패를 잡음.

### TK1 해소 확인
| ID | 결과 |
|---|---|
| TK1-01 | 해소. `answer_positions`: 목표 답 우선, 해결 전 원래 버튼 예외, 취소 뒤 남은 일반 답, `click` 막음도 같은 답. 해결기 False → 답 삭제 + 버튼 `[]`, 예외 → 버튼 유지. Hermes 해결기 원본에서 False가 "요청 없음"일 때만임을 확인(approval·clarify) |
| TK1-02 | 해소. 실패 경로마다 요청 ref가 달린 오류를 보냄 |
| TK1-03 | 해소. 방 맥락을 답 기록 전에 계산, 다시 보내기는 `before=answer.seq` |
| TK1-04 | 해소. 종 조건 복원 + 시험 |
| TK1-05 | 해소. 실시간·재생 `edit`/`state`에 기본 버튼(규격·해시 갱신 포함) |
| TK1-06 | 해소. AT-HB-13·06·08·12·14b 보강 |

### 새로 나온 것(TK2)과 처리
- **TK2-01(명세 공백)**: Hermes가 승인 시간 초과 때 카드를 `hejo_buttons` 없이(`finalize=False`) 고쳐서 원래 버튼이 남는다. TK1-01 규칙 때문에 그 질문이 계속 기다림으로 남는다. → 명세 4.4 보강: `hejo_buttons` 키가 없는 고침이면 원래 버튼을 지운다(미뤄 쓰는 경로 포함). 4.3 (2)에 예외가 끝나는 경우 셋을 적었다. 고르기·슬래시처럼 Hermes가 고치지 않는 카드는 사장이 누를 때까지 기다림으로 남는 것을 받아들인다(누르면 만료 정리). 독립 재확인에서 900초 시간 한도안은 Hermes clarify 기본 3600초와 어긋나 기각됐다. 최종 재확인 APPROVED.
- **TK2-03(명세 공백)**: 취소 뒤 알림 실패 때 같은 ref에 오류와 `retract_ack`가 함께 가서 앱이 오판할 수 있다. → 4.4 2b: `delete`가 기록되면 `retract_ack` 하나만 보내고 뒤 실패는 로그. `delete` 실패면 `journal_write_failed` 하나. AC-16b에 `journal_write_failed`를 추가했다.
- **TK2-02(기존부터 있던 한계, 범위 밖)**: slash 해결기는 명령 결과가 문자열이 아니면 None을 돌려준다. 그래서 실행됐는데도 "만료"로 보인다. 이번 수정 전부터 같았고, Hermes 본체 반환값 문제라 이 작업에서 고치지 않는다(기록만).

### 설계 적합성(4.2)
- 명세 7판 정정본과 맞다. 새 칸·저장 없음. 질문별 잠금, 기록 → 전달 → 표시 순서 유지.

### 수정 계획(같은 공개 worktree)
1. 4.4 TK2-01: 원래 버튼 질문 글에 `hejo_buttons` 키 없는 고침(즉시·미뤄 쓰기 모두)이 오면 원래 버튼과 `_meta` 매핑을 지운다. AT-HB-12b (가)(다).
2. 4.4 2b TK2-03: `change_answer`에서 `delete` 기록 뒤에는 `retract_ack` 하나만 보내고, 상태 되돌리기·알림 실패는 로그(종류만). AT-HB-12b (나), AT-HB-33b는 TASK-03.
3. 수락·전체 시험(기준 비교), scan, delivery 다시 실행 → `git commit --only`.
4. 끝나면 TASK-01 완료 판정 뒤 TASK-02(디스코드)로 간다.

- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료, condition 교차 모델.

## 9회차 (2026-11-28) — TASK-01 완료 · 작업 전체 미완료(TASK-02·03·05·06 남음)

- 대상: 공개 worktree 커밋 `1ecbc94`(부모 `5e3b57e`), 6개 파일(+176/−13). 계획 담당이 diff 전체를 직접 읽었다.

### 직접 확인한 것
| 확인 | 결과 |
|---|---|
| TK2-01 | 즉시 고침 경로: `hejo_buttons` 키가 없고 원래 버튼 글이면 `frame["buttons"]=[]`. 미뤄 쓰기·분할 경로: 마지막 조각 기준으로 `hejo_buttons=[]`. `journal.message`는 `buttons==[]` 고침이면 `_meta.buttons` 매핑도 숨긴다(재생·복구 일치). 판별은 `reply_rules.has_native_buttons` 한 곳에서 한다(history·history_queries 공용). 4.4와 맞다 |
| TK2-03 | `delete` 기록 실패이고 기록장에 실제로 지워지지 않았을 때만 `journal_write_failed`. 기록은 됐고 방송만 실패하면 로그로 남기고 계속한다. 상태 되돌리기·알림 실패는 로그(종류만). 끝에 `retract_ack` 하나만 보낸다. 4.4 2b와 맞다 |
| 시험 | 수락 41 통과(`revision8-buttons.log`). 전체 698 통과 + 기준본과 같은 1 실패, 새 실패 0(`revision8-comparison.log`). scan 0, delivery 0, 앱 시험 0 |
| 변이 검사 | 6개 중 5개가 실패를 잡았다. 살아남은 1개(`delete` 실패 경우)는 수정 전에도 `journal_write_failed`를 보내던 경로라 변이와 차이가 없는 게 맞다 |
| 부작용 점검 | `_meta.buttons` 숨김은 `buttons==[]` 고침 전체에 적용된다(답 버튼 포함). 답 버튼 전달은 매핑을 쓰지 않고, 다시 보내기 경로는 원 레코드를 훑으므로 영향 없음 |
| 공개 worktree | `git status --short` 출력 없음. `github/main`에 미포함(작업 브랜치, 푸시 대상 아님 — 공개 반영은 TASK-02·03 뒤 일괄) |

### 설계 적합성(4.2)
- 명세 7판 정정본(4.3·4.4·2b)과 맞다. 새 칸·저장 없음. 원래 버튼 판별 규칙이 세 곳에 흩어져 있던 것을 `reply_rules` 한 곳으로 모은 것은 0절(규칙 원본 = 문 한 곳)과 맞다.

### 판정
- **TASK-01 완료**(공개 문, AT-HB-01~16과 05b·10b·10c·11b·11c·12b·14b). 남은 한계 TK2-02(Hermes slash 해결기 반환값)는 범위 밖으로 기록돼 있다.
- 다음: TASK-02(디스코드 문, 같은 공개 worktree).
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 미완료(작업 전체), condition 교차 모델.

## 10회차 (2026-11-28) — 부분 완료(TASK-02 미커밋, 출처 표시 2건 실패)

- 대상: 공개 worktree 미커밋 변경 `gate/discord.py`(+268/−31)와 새 `tests/acceptance/test_discord_buttons.py`. 기준 `1ecbc94`. 구현 담당은 시험 2건 실패 때문에 커밋을 보류했다(올바른 판단).
- 확인: `task02-comparison.log`에서 새 실패 2건은 모두 `test_discord_buttons`(AT-HB-21·22 디스코드 출처, AT-HB-23 모달 의견)이고, 나머지는 기준과 같다. 기존 디스코드·섹션·FOLLOW 117 통과, `test_discord.py` 바이트 변경 없음(AT-DK-22), scan·delivery 0, discord.py 2.7.1 오프라인 View·Modal 검사 통과. `discord.py` 903행은 `_meta.undo.source == 'discord'`를 읽지만, `adapter.click`이 그 값을 기록하지 않아 언제나 "hejo에서"가 나온다.
- 원인 분류: 계획 범위 누락. 명세 4.6은 "문 `click`(디스코드 출처 표시)"라고 했지만, 출처를 어디에 기록하는지와 handoff TASK-02의 파일 범위(`adapter.py`)를 정하지 않았다.
- 결정(4.6 보충, 계약 변경 아님): 출처는 문 내부 호출 인자로만 넘기고 답 글의 비공개 `_meta.undo.source`에 기록한다. wire 프레임에는 출처 필드가 없어 앱이 지정할 수 없다. handoff TASK-02 범위에 `gate/adapter.py`(이 인자 하나)를 넣었다.
- 설계 적합성(4.2): 미커밋 diff는 판정을 보류한다(수정 뒤 커밋본으로 판정한다). 구현 담당 보고 기준으로 문 이력의 기다림 판정을 쓰고 FOLLOW 고침 경로를 재사용하므로 방향은 맞다.

### 수정 계획
1. `gate/adapter.py` `click(frame, conn, *, origin=None)`(이름은 구현 재량): 문 내부 호출만 쓰고 `_meta.undo.source`에 기록한다(`None`이면 기록하지 않음 = hejo). 다시 보내기·취소 경로는 그대로 둔다.
2. `gate/discord.py`: 버튼·모달 처리에서 그 인자로 `discord`를 넘긴다.
3. 시험: AT-HB-21·22·23 통과. 추가로 (가) 문 재시작 뒤에도 결과 줄이 "디스코드에서" (나) 앱 wire `click`에 `origin`/`source` 필드를 넣으면 규격 거부(`invalid_frame`)되고 출처가 기록되지 않음.
4. 전체 시험(기준 비교), scan, delivery를 다시 돌리고 TASK-02를 `git commit --only`로 커밋한다.

- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료, condition 교차 모델.

## 11회차 (2026-11-28) — 부분 완료(TASK-02 커밋됨, 차단 1·권고 5 수정 필요)

- 대상: 공개 worktree 커밋 `8edd63e`(디스코드 문)·`147d929`(출처 보완), 기준 `1ecbc94`. 구현 담당 증거: `test_discord_buttons` 9 통과, 전체 707 통과 + 기준과 같은 1 실패, scan·delivery 0.
- 검증 조건: 교차 모델. 독립 코드 검토자(하위 에이전트)가 diff·명세·임시 사본 시험(디스코드 4개 파일 124 통과, 사본에 `.git`이 없어 생긴 AT-DK-22·27 실패만 있음)으로 검토했다. 계획 담당이 TK3-01(`discord.py` 117-119 `GLYPHS`)과 TK3-02·05(`post_states` 735-743)를 코드로 다시 확인했다.

### 문제없음
- 누름 권한(현재 짝 `guild_id`·`user_id`·표지와 `active()`, 지연 응답 뒤와 모달 제출 때 다시 확인), `hejo:`가 아닌 누름 무시, 듣기 등록 멱등, 마지막 본문 통에만 버튼 ≤5, custom_id 100자를 넘으면 옛 줄, 출처 `_meta.undo.source`, 버튼 답 미발신·의견 발신, FOLLOW 고침 경로 재사용, 로그 위생, wire로 출처 지정 불가.

### 결함
| ID | 심각도 | 내용 |
|---|---|---|
| TK3-01 | 차단 | 버튼 앞 글자가 명세 4.2 표와 다르다(메모 `▤`·메모+노션 `▣`, 표는 `✎`. 제작해 `▷`, 표는 `▶`. 표에 없는 라벨에 `•`, 표는 글자 없음). AT-HB-20이 접미어만 봐서 놓쳤다 |
| TK3-02 | 권고→수정 | 시작 맞추기 때 모든 질문 글을 고친 글로 표시한다. 그래서 첫 설치 직후 답한 옛 질문 글 전부가 결과 줄로 고쳐지고, 통마다 `fetch_message`를 부른다(디스코드 호출 몰림) |
| TK3-03 | 권고→수정 | 기록은 됐지만 전달 확인이 안 될 때(`unknown`) 디스코드 안내가 "처리할 수 없어요"라 틀리다 |
| TK3-04 | 권고→수정 | 답 직후 직원이 입력 중이면 FOLLOW 정착 규칙 때문에 버튼 줄 제거가 미뤄져, 다시 눌릴 수 있다 |
| TK3-05 | 권고→수정 | `post_states`가 고침 작업마다 기록장 전체에 질문 판정(정규식)을 돌린다(NFR-HB-01 위험) |
| TK3-06 | 권고→수정 | 시험 공백: 조작한 custom_id, 옛 표지 모달, 일반 글 답 결과 줄, 원래 버튼 `primary`, 전달 실패 |

### 설계 적합성(4.2)
- 칸·원본은 명세대로다(디스코드 문은 `gate/discord.py`에 있고, 판정은 문 이력에서 하며, 새 저장은 없다). TK3-02·04·05는 명세 4.6이 시작 맞추기 범위·입력 중 기다림·판정 원천을 정하지 않은 데서 왔다. 그래서 4.6을 보충했다(시작 때는 기다림 질문만 고침, 질문 글 고침은 입력 중 기다림 생략, 판정은 이력 투영을 재사용, 전달 확인 못 함 안내 문구). 계약 변경이 아니라 디스코드 문 안의 세부라 사용자 재확인은 필요 없다.

### 원인 분류
- TK3-01 구현 결함(명세 표 미준수). TK3-02·04·05 계획 세부 누락. TK3-03 구현 결함. TK3-06 시험 약함.

### 수정 계획(같은 공개 worktree)
1. `GLYPHS`를 4.2 표대로 고친다(메모·메모+노션 ✎, 제작해 ▶, 표에 없는 라벨은 글자 없음). AT-HB-20의 라벨 단언을 정확한 값으로 바꾼다.
2. 시작 맞추기는 지금 기다림인 질문의 글만 버튼 줄 고침 대상으로 넣는다. 답한 옛 질문은 넣지 않는다. 결과 줄 고침은 새로 기록된 답·취소·상태 변화가 있는 질문에만 한다.
3. 답·취소로 생긴 질문 글 고침은 입력 중 기다림을 건너뛰고 정착 시간만 지킨다.
4. 질문 판정은 `HistoryIndex`/`history_queries` 결과를 재사용하고, 기록장 전체 재판정을 없앤다.
5. 전달 확인 못 함 안내를 4.6 문구로 바꾼다.
6. AT-HB-27b (가)~(바)를 `test_discord_buttons.py`에 추가한다.
7. 전체 시험(기준 비교), scan, delivery를 실행하고 `git commit --only`.

- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료, condition 교차 모델.

## 12회차 (2026-11-28) — TASK-02 완료 · 작업 전체 미완료(TASK-03·05·06 남음)

- 대상: 공개 worktree 커밋 `c39ebb5`(부모 `147d929`), `gate/discord.py`·`tests/acceptance/test_discord_buttons.py` 2개 파일(+221/−57). 계획 담당이 diff 전체를 직접 읽었다.
- 직접 실행: `.build/buttons/env.sh` 환경에서 디스코드 시험 4개 파일 → 132 통과, 종료 0. 구현 담당 로그와 대조함: 변경 전 `147d929`에서 AT-HB-27b 6개 실패(`task02-r11-before-final.log`), 전체 `scripts/test.sh`는 713 통과·1 실패이며 실패 1건은 기준과 같은 `test_at_htr_02_tracked_sources`이고 새 실패 0(`task02-r11-comparison.log`), scan·delivery 종료 0.

### 11회차 결함 처리
| ID | 결과 | 근거 |
|---|---|---|
| TK3-01 | 해결 | `GLYPHS`: 메모·메모+노션 `✎`, 제작해 `▶`. 표에 없는 라벨은 `discord_label`에서 글자 없이 라벨만 쓴다. AT-HB-20은 `['○ 승인','✕ 거절','✎ 의견','✓ 확인']`를 정확히 단언하고, 27b(가)는 `['✎ 메모','✎ 메모+노션','▶ 제작해','선택6','○ 승인']`과 승인만 primary임을 단언한다. `•`·`▤`·`▣`·`▷`는 `gate/`에 남아 있지 않다 |
| TK3-02 | 해결 | 시작 맞추기 `update`는 질문 글이면 `waiting_card`일 때만 고치고, 답한 옛 질문은 건너뛴다. 27b(나)는 `fetch_message`와 `edit_message`가 기다림 질문 1개에만 일어남을 본다 |
| TK3-03 | 해결 | 누름 결과가 `error`이고 그 질문의 답이 `delivery: unknown`이면 4.6 문구를 보낸다(`_deliver_answer` 실패 → 답은 남고 전달 표시 없음 경로와 맞음). 27b(바) |
| TK3-04 | 해결 | 질문 고침은 `question` 작업으로 따로 줄에 서고, 자기 정착 시각만 지킨다. 입력 중이면 큐 앞의 흘려 쓰는 글보다 먼저 처리된다. 흘려 쓰는 글의 보내기는 입력 중이면 다시 큐에 넣는다. 27b(다)는 입력 중에 버튼 제거 → 취소 뒤 버튼 복원 → 입력이 끝난 뒤에만 흘려 쓰는 글이 보내지는지를 본다 |
| TK3-05 | 해결 | `post_states`의 기록장 전체 `question()` 재판정을 없앴고, 판정은 `history.resolve`(갈래 투영 캐시)와 `ask_row`를 쓴다. `question` import가 빠졌다 |
| TK3-06 | 해결 | 27b(라): 그 글에 없는 버튼 id, 다른 질문 글의 버튼, 글을 바꿔 끼운 같은 버튼 모두 거절되고 기록 0이다. 표지가 바뀐 뒤 옛 모달을 제출하면 안내만 나온다. 27b(마): 일반 글 답 뒤 결과 줄 고침은 1회다 |

### 새로 본 점(결함 아님)
- 누름 확인이 강해졌다: 누른 custom_id가 실제 그 디스코드 글의 버튼인지 보고, `sent.jsonl` 대응(표지·스레드·글 id)과 맞는지 보고, 지금 기다림 질문의 버튼 목록에 그 id가 있는지 본다. `self.sent`는 시작 때 `sent.jsonl`에서 다시 읽으므로, 재시작한 뒤에도 기존 글의 버튼이 거절되지 않는다.
- 받아들인 한계: 디스코드가 끊긴 동안 hejo에서 답한 질문은 다시 연결해도 디스코드 글에 버튼이 남는다(4.6 '시작 때는 기다림 질문만'의 결과). 누르면 `waiting_card`가 거짓이라 "지금은 처리할 수 없어요"만 나오고 기록은 0이라 안전하다. 같은 이유로, 끊긴 동안 고쳐진 답한 질문 글은 시작 맞추기에서 다시 고치지 않는다.
- `_send_message`의 대기 반복을 큐 되돌리기로 바꿨다. 방 삭제·짝 바뀜 확인은 함수 앞쪽 검사와 `current(tag)`로 유지된다.

### 설계 적합성(4.2)
- 칸·원본은 명세대로다. 디스코드 문 변경은 `gate/discord.py` 안에 있고, 질문·갈래 판정은 문 이력 투영(`HistoryIndex.resolve`·`history_queries.ask_row`)을 쓴다. 새 저장 파일이나 두 번째 원본은 없다. 결과 고침은 FOLLOW 고침 경로(`PostFollow` `update` 단계)를 그대로 쓴다.

### 판정
- TASK-02 **완료**. 작업 전체는 **미완료**다(TASK-03 앱 → TASK-05 운영 문 줄 → TASK-06 서버 적용 → 사장 앱 설치·관측이 남음). 실제 디스코드 실물 확인은 TASK-06의 AT-HB-40에서 한다.
- 다음: TASK-03(같은 공개 worktree, `c39ebb5` 위).
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료(작업 전체 기준), condition 단일 모델(이번 회차는 계획 담당이 직접 검토).

## 13회차 (2026-11-28) — TASK-03 부분 완료

- 대상: 공개 worktree 커밋 `f1c4160`(부모 `c39ebb5`), 27개 파일(+1024/−344). 독립 코드 검토 1회(다른 대화, 시험 재실행 포함)와 계획 담당의 직접 확인(스냅숏, 핵심 경로 grep, 시험 대조)을 했다.
- 시험: 구현 담당 로그는 전체 713 통과·기준과 같은 1 실패, 앱 시험 종료 0, 빌드·서명 종료 0, scan·delivery 종료 0이다. 독립 검토자가 `result_done_fixture.py … buttons`를 다시 돌려 AT-HB-30~38 PASS를 확인했다. `app/scripts/test.sh`의 카드 알림 전송 시험 21개 설정 오류는 `env.sh`의 `--basetemp` 상위 폴더가 없어서 생긴 환경 문제이고, 새 basetemp로 다시 돌리면 통과한다(코드 결함 아님).

### 문제없음
- SwiftUI 없음, 개인값 없음. `ReplyButtonPolicy`의 묶음·정규식·아이콘 대응은 `HEJO_LEGACY_REFERENCE` 안으로 들어갔다. 모든 누름은 `click{msg_id, button_id[, text]}`이고 일반 `send`는 0이다. 갈래를 고르면 `std:comment`가 그 질문 id로 가고, 풀면 일반 글이다.
- 취소는 `answer_id` 하나만 대상으로 한다. 끊긴 뒤 자동 재전송은 없다. 다시 연결하면 이력으로 "취소했어요/취소되지 않았어요"를 정하고, 다른 창의 답 B를 덮지 않는다. 실패 코드 3종이면 답이 유지된다.
- `redeliver`는 `delivery=="unknown"`일 때만, 확인 창을 거쳐서 간다. `asksPreview`가 없는 옛 문에는 `asks`를 부르지 않는다. `asks`는 409에서 한 번만 다시 읽고, `revision`이 바뀌면 처음부터 다시 읽는다. 모아서 보내기는 고른 순서대로 보내고, 취소 막대를 누르면 받은 id마다 `retract`를 보낸다.
- 0.2.11/13. 채움 아래 그림자는 AC-27 값 범위이고 테두리 발광은 없다. 가운데 창의 "1/1"은 날짜다(질문 번호 아님). ReadNotice·ResultDone 기대값 변경에는 AT 번호 주석이 있다.

### 결함
| ID | 심각도 | 내용 |
|---|---|---|
| TK4-01 | 차단 | 마감 카드 회귀 단언이 근거 없이 빠졌다(`CardDoneTests.swift` 177-205). 빠진 단언은 올리기 전 `completionRect==nil && trailingTextRect!=nil`, 올린 뒤 `trailingTextRect==nil && statusTextRect.maxX<=216`, 접근성 이름 `["완료로 닫기"]`다. 질문 카드 띠 단언 삭제는 정당하지만(AT-HB-35) 마감 카드는 AC-22·AT-HB-37 "그대로"에 해당한다 |
| TK4-02 | 차단 | 수락 시험이 기대값을 확인하지 않는 행이 있다. 가짜 문의 질문 5개가 모두 표준 4버튼이다. 31(나) 모양 값 없는 옛 버튼·(다) 기본 4개 각각의 `click`, 32 결과·메모·체크리스트 질문의 갈래와 의견 없는 묶음, 33 결과 버튼을 실제로 눌러 `retract`(지금은 `requestReply` 직접 호출)·승인함 초록·메모 파랑·원래 모양 복귀, 33b "확인 중"·남은 2초 파이, 34 질문 번호 0, 35 막대 색·"▸ 답한 질문 N개"·모두 답한 카드 사라짐, 37 카드 아래·펫·알림 말풍선·섬, 38 주된 버튼 파란 테두리·아이콘 픽셀이 빠졌다. 다크 스냅숏은 배경이 투명해 흰 글자가 안 보인다 |
| TK4-03 | 차단 | 대화창 결과 알약에서 5초 파이가 알약 가운데의 작은 원으로 그려져 "의견 보냄" 글자를 덮는다(`HejoButton.swift` 77-80, `workspace-dark.png`). AC-16은 "알약이 초록으로 채워졌다가 파이처럼 줄어든다" |
| TK4-04 | 권고→수정 | 입력창에서 Esc를 눌러도 갈래가 풀리지 않는다(`ConversationView.swift:1186`은 검색 칸에서만 처리하고, `PetWindow.sendEvent`가 Esc를 먼저 가져간다). AC-08 |
| TK4-05 | 권고→수정 | 옛 문(`click_ack` 없음)에서 원래 버튼을 누르면 줄이 "확인 중"으로 남고, 같은 질문의 다음 누름이 조용히 무시된다(`ConversationController.swift` 639·970, 시간 제한 없음). AC-05·5.3 롤백 |
| TK4-06 | 권고→수정 | 모아서 보내기 일부 실패가 줄마다 보이지 않는다. 대화창 아래 공통 알림 한 줄만 뜨고 마지막 것만 남는다(`ConversationController.swift:1000`). AC-25 |
| TK4-07 | 권고→수정 | `undoEnd`가 문의 `undo_until`과 앱 시계를 직접 비교하고, 비율은 `/5` 고정이다(`ConversationController.swift:940`, `HejoButton.swift:121`, `TodoDrawerView.swift:239`). 시계가 어긋나면 파이·취소가 사라진다 |
| TK4-08 | 권고→수정 | `ReplyButtonPolicy.split`이 출시 경로에 남았다(`ConversationView.swift:1639`). spec 231 "split은 갈래 그리기로 대체" |
| TK4-09 | 권고→수정 | 평소 테두리가 `labelColor` 16%라 라이트 모드에서 어두운 테두리가 된다(`HejoButton.swift:75`). AC-27 "옅은 흰 안쪽 테두리" |
| TK4-10 | 권고(확인) | `BubbleActionButton`의 `.byTruncatingTail`이 빠져 긴 동작 이름이 넘칠 수 있다. 스냅숏으로 확인할 것 |

### 설계 적합성(4.2)
- 칸·원본은 명세대로다. 앱은 문이 준 `icon·primary·accent·repeat`와 이력 `answer`만으로 그리고, 버튼 규칙 사본은 출시 경로에서 지웠다. 새 저장 파일도 없다. 남은 위반은 `split` 하나(TK4-08)이고 두 번째 원본 여지가 있어 함께 지운다. 그 밖의 결함은 구현·시험 문제이며 계약 변경은 없다.

### 원인 분류
- TK4-01·02 시험 약함. TK4-03·04·05·06·07·09·10 구현 결함(명세 AC 미준수). TK4-08 명세 표 미준수.

### 수정 계획(같은 공개 worktree, `f1c4160` 위)
1. CardDoneTests에 마감 카드 단언(올리기 전·후 사각형, "완료로 닫기" 이름)을 되돌린다.
2. 가짜 문 질문을 섞는다: 표준 4개, 모양 값 없는 옛 버튼, 메모 묶음, 결과 묶음, 체크리스트. AT-HB-31~38에서 빠진 기대값을 위 TK4-02 목록대로 단언한다. 33은 결과 알약을 실제로 누른다. 38은 픽셀(파란 테두리·아이콘)로 확인한다. 다크 스냅숏은 불투명 창 배경 위에서 찍는다.
3. 알약 파이: 알약 모양 전체를 채움색으로 채우고, 남은 비율만큼 왼쪽에서 오른쪽으로 줄어들게 하거나 알약 모양으로 잘라 그린다. 글자는 늘 위에, 읽히게 그린다.
4. 입력창 Esc(펫 창의 Esc 가로채기보다 먼저)와 갈래 ✕로 갈래를 푼다.
5. 옛 문 대비: `click_ack`가 일정 시간(예: 10초) 오지 않으면 "확인 중"을 풀고 이력으로 다시 맞춘다. 다음 누름을 막지 않는다.
6. 모아서 보내기 실패는 그 줄 옆 이유 풍선으로 보이고, 나머지 줄은 그대로 둔다.
7. 남은 시간은 `click_ack` 받은 순간의 앱 시계 + `undo_seconds`로 잡는다. 다시 연결 뒤 이력의 `undo_until`을 쓸 때는 문 시각과 앱 시각의 차를 보정한다. 비율 분모는 `undo_seconds`다.
8. `split` 사용을 지우고 갈래 그리기만 쓴다(`split`은 `HEJO_LEGACY_REFERENCE` 안으로).
9. 평소 테두리를 옅은 흰색으로 바꾸고(다크·라이트), `BubbleActionButton` 말줄임을 되살린다.
10. `env.sh`의 basetemp를 실행마다 새로 만든다(로컬 파일, 커밋 안 함). 전체 시험(기준 비교), 앱 시험, 빌드, scan, delivery, 스냅숏 다크·라이트를 다시 실행하고 `git commit --only`한다.

- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료, condition 교차 모델.

## 14회차 (2026-11-28) — TASK-03 완료 · 작업 전체 미완료(TASK-05·06 남음)

- 대상: 공개 worktree 커밋 `6b03e8d`(부모 `f1c4160`), 14개 파일(+350/−81). 계획 담당이 소스 diff 전체와 시험 추가분을 직접 읽었다.
- 직접 실행: `.build/buttons/env.sh` 환경에서 `result_done_fixture.py app/.build/app-tests buttons` → "AT-HB-31/32/33/33b/33c/34/35/36/37/38 PASS", `APP_TEST_OK`, 종료 0. 구현 담당 로그와도 대조했다: 전체 713 통과·1 실패(기준과 같은 `test_at_htr_02_tracked_sources`, 새 실패 0, `r13-comparison.log`), 앱 시험·빌드·서명·scan·delivery 모두 종료 0, 스냅숏 25장.

### 13회차 결함 처리
| ID | 결과 | 근거 |
|---|---|---|
| TK4-01 | 해결 | 마감 카드 단언(올리기 전, 사각형, `완료로 닫기` 이름)을 되살렸다(`AT-CD-01 deadline before hover`, `AT-CD-12 deadline action name`) |
| TK4-02 | 해결 | 가짜 문에 옛 버튼·메모·결과·체크리스트 질문을 섞었다. 31 기본·옛·실제 click, 32 갈래 문구·체크리스트·의견 끼워 넣기 없음, 33 결과 알약 실제 누름·승인 초록·메모 파랑·원래 모양 복귀, 33b "확인 중"·다시 연결 뒤 남은 파이(1.6~2.2초), 34 질문 번호 없음, 35 막대 색·"▸ 답한 질문 1개"·초록 요약·옛 문, 36 실패한 줄 옆에만 오류, 37 카드 아래·섬·알림·펫 접근성 이름, 38 주된 버튼 파란 테두리·아이콘 픽셀을 단언한다. 다크 스냅숏은 불투명 배경이다 |
| TK4-03 | 해결 | 알약은 알약 모양으로 잘라 남은 비율만큼 왼쪽부터 채우고(55% 채움), 글자는 위에 그린다. 동그라미는 같은 잘라내기 안에서 파이로 그린다. `workspace-dark.png`에서 "의견 보냄"·"승인함"이 읽힌다 |
| TK4-04 | 해결 | `PetPanel.cancelOperation`이 서랍 닫기보다 먼저 `cancelComposerBranch`를 부른다(입력창에 포커스가 있고 갈래 표시가 보일 때). 시험은 Esc 키 이벤트와 ✕를 쓴다 |
| TK4-05 | 해결 | `click`이 10초 넘게 응답이 없으면 요청을 풀고 이력으로 다시 맞춘다. 시험 "legacy button accepts next press" |
| TK4-06 | 해결 | 모아서 보내기 실패는 `batchFailures[질문]`으로 그 줄 옆에 주황 글로 보인다. 공통 알림은 쓰지 않는다 |
| TK4-07 | 해결 | 남은 시간은 `click_ack` 받은 때의 앱 시계 + `undo_seconds`(연결 세대가 같을 때)다. 다시 연결한 뒤에는 이력 `undo_until`에서 HTTP `Date`로 잰 문·앱 시각 차를 뺀다. 분모는 `undo_seconds` 또는 `until−at`이다 |
| TK4-08 | 해결 | `ConversationView`의 `split` 사용을 지웠고, `split`은 `HEJO_LEGACY_REFERENCE` 안으로 들어갔다 |
| TK4-09 | 해결 | 평소 테두리는 흰색 22%, 말줄임(`truncatesTitle`)은 `BubbleActionButton`에서 되살렸다 |
| TK4-10 | 해결 | TK4-09와 같은 변경 |

### 받아들인 한계(결함 아님)
- 다시 연결한 뒤의 파이 길이는 이력의 `undo_until`(문 기준 6초 여유)까지라서 화면 5초보다 최대 1초 길 수 있다. 그 사이 취소는 문이 받으므로 동작은 맞다.
- 시각 차는 HTTP `Date`(초 단위)로 재므로 ±0.5초 오차가 있다.

### 설계 적합성(4.2)
- 칸·원본은 명세대로다. 앱은 문이 준 모양 값과 이력 `answer`·`asks*`만 그린다. 버튼 규칙 사본은 출시 경로에 없다(`split` 포함). 시각 차 보정값은 메모리에만 두고 저장하지 않는다. 새 저장 파일이나 두 번째 원본은 없다.

### 판정
- TASK-03 **완료**. 작업 전체는 **미완료**다. 남은 순서: TASK-05 운영 문 줄 → TASK-06 서버 적용 → 사장 앱 0.2.11 게시·설치·관측 → 계획 담당의 현재 명세 반영 → 푸시 승인.
- TASK-05 선행 확인: FOLLOW 운영 문 `9acf0567694a4bbfebb5b248fb937975624d7acd`가 서버에 설치돼 있다(FOLLOW verdict 재적용 회차, `readlink` 결과 `9acf0567694a-discord-follow`).
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료(작업 전체 기준), condition 단일 모델(이번 회차는 계획 담당이 직접 검토, 직전 회차는 교차 검토).

## 15회차 (2026-11-28) — TASK-05 부분 완료

- 대상: 운영 문 worktree 커밋 `0047c03`(부모 `9acf056` = 서버에 설치된 FOLLOW 운영 문, 설치 링크 이식 전후 같음), 17개 파일(+2507/−183). 공개 `c39ebb5`까지의 TASK-01·02 문 변경만 옮겼고 `app/`은 0개다.
- 계획 담당 확인: `git show --stat`, `parity.log`(gate/·schemas/ 편차 경로 집합 25개가 이식 전후 같음), 공개 `c39ebb5`와 운영 `history_queries.py` diff, 운영·공개 AT-HTR-04 본문 대조, `htr04-retest.log`, `schema-audit.log`.
- 구현 담당 시험: 버튼·디스코드 버튼 56 통과, 운영 호환 4 통과, scan·delivery 종료 0이다. 전체는 기준 893 통과·11 실패에서 후보 948 통과·12 실패가 됐고, 새 실패는 1건(AT-HTR-04)이다.

### 문제없음
- 운영 줄의 사장 이름표 차이(`owner_label("나")`)가 새 `click` 경로의 원래 버튼 결정 글에도 그대로 이어졌다. `history_queries.py`에서 새로 다른 줄(`bounded_preview(first_line, …)`)은 운영 줄에 원래 있던 미리보기 차이(언급만 있는 첫 줄 처리 없음)의 변수 이름을 이어 쓴 것이라 새 편차가 아니다.
- 이식 범위가 handoff 9번 TASK-05와 맞는다(gate/·schemas/·문 시험, 앱 제외).

### 결함
| ID | 심각도 | 내용 |
|---|---|---|
| TK5-01 | 차단 | 운영 줄에만 남은 AT-HTR-04가 와이어 스키마 전체를 텔레그램 제거 기준(`7617b0d`)과 통째로 비교한다(`discord_layout`만 빼고). 그래서 명세 4.2·4.4가 정한 새 와이어 정의(`click_ack`·`retract`·`retract_ack`·`redeliver`)와 `click.text`를 더하면 반드시 실패한다. 공개판은 `1ca2cbb`(공개 정리)에서 이미 이 시험을 "텔레그램 정의·참조 없음" 검사로 바꿨다 |

### 원인 분류
- TK5-01 계획 세부 누락. 운영 줄에만 있는 고정 스키마 비교 시험을 handoff에 적지 않았다. handoff 9번은 "필요한 기존 문 시험의 바뀐 기대값(AT 번호 주석)"을 허용하므로 계획 변경 없이 같은 범위에서 고친다.

### 설계 적합성(4.2)
- 칸·원본은 명세대로다. 운영 문 줄은 공개 문과 같은 코드에 운영 전용 차이(이름표, 첨부·참조 사진, 소유자 정의)만 둔다. 새 칸이나 두 번째 원본은 없다.

### 수정 계획(같은 운영 worktree, `0047c03` 위)
1. 운영 `tests/acceptance/test_telegram_remove.py`의 AT-HTR-04는 첫 텔레그램 제거 때의 1회성 비교다. 이를 공개판과 같은 "텔레그램 정의·참조 없음" 검사로 바꾸고, `# AT-HTR-04 / HEJO-BUTTONS: 새 와이어 정의(spec 4.2·4.4)로 고정 기준 전체 비교를 공개판과 같은 부재 검사로 바꿈` 주석을 단다. 제거 시점 비교의 목적은 `schema-audit.log`(텔레그램 정의·참조 0, 공개판과 같은 결과)로 이번 증거에 남긴다.
2. 운영 전체 pytest를 다시 돌려 기준(893/11)과 비교하고, 새 실패 0을 `comparison.log`에 남긴다. scan·delivery는 코드 변경이 없으면 다시 돌리지 않아도 된다.
3. `git commit --only`(시험 파일 1개). impl-report에 덧붙인다.

- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료, condition 단일 모델.

## 16회차 (2026-11-28) — TASK-05 완료 · 작업 전체 미완료(TASK-06 남음)

- 대상: 운영 문 커밋 `d97e47d`(부모 `0047c03`), `tests/acceptance/test_telegram_remove.py` 1개(+1/−14). 계획 담당이 diff 전체를 읽었다.
- TK5-01 해결: AT-HTR-04가 공개판과 같은 "텔레그램 정의·참조 없음" 검사가 됐고, 주석에 AT 번호와 이유가 있다. 그 시험에서만 쓰던 `BASELINE`·`LEGACY_DEFINITIONS`도 지웠다(남은 사용 0, grep 확인). 구현 담당이 임시 스키마에 텔레그램 정의·참조를 각각 되살려 두 경우 모두 잡히는지 확인했다(`r15-test-scope.log`).
- 시험: 운영 전체는 기준 893 통과·11 실패에서 949 통과·11 실패가 됐다. 실패 노드가 기준과 같고 새 실패는 0이다(`comparison.log`, 계획 담당이 요약 줄을 확인함). 제품 코드 변경이 없어 scan·delivery는 15회차 결과(종료 0)를 쓴다.

### 설계 적합성(4.2)
- 시험 기대값만 바뀌었다. 칸·원본 변화는 없다.

### 판정
- TASK-05 **완료**(운영 문 줄 `0047c03`→`d97e47d`). 작업 전체는 **미완료**다. 남은 순서: TASK-06 서버 적용(handoff 9번 ①~⑧, TASK-07 후보 `b2ebd21` 함께, 재시작 1회) → 사장 앱 0.2.11 게시·설치·AT-HB-41 → 계획 담당의 현재 명세 반영 → 푸시 승인.
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료(작업 전체 기준), condition 단일 모델.

## 17회차 (2026-11-28) — TASK-06 사전 확인에서 정당하게 멈춤 · 미완료

- 실행 결과: ① 사전 확인에서 직원 쪽 실행 원본 1개(team-kit `org_review.py`)의 해시가 TASK-07 후보가 전제한 적용 전 값과 달라 멈췄다. 파일 교체·설치·재시작·롤백·동기화·커밋은 모두 0회다(코드 변경 없음, 플러그인 변경 증거도 "변경 없음"). 문 설치 대상(`readlink`)은 FOLLOW 운영 릴리스로 기대값과 같다. 후보 파일 15/15는 매니페스트와 같고, 적용 전 조건은 14/15가 맞는다. 결과 값은 운영 저장소 `docs/changes/HEJO-BUTTONS-20261127/ops-targets.md`(미커밋)에 있다.
- 계획 담당 확인:
  - 실행 원본 해시는 운영 저장소 main의 미러와 같다(`79871152…`). 차이의 원인은 TASK-07 기준 뒤에 들어온 운영 저장소 야간 자동 개편 커밋 `da3485f6`("hejo 자동 수정 확인 훅이 게이트웨이 루프를 멈추지 않게 함")이다.
  - TASK-07 기준(`b2ebd21^`) 뒤로 team-kit·플러그인에서 바뀐 파일은 `org_review.py`와 `tests/test_org_review.py` 두 개뿐이다.
  - 바뀐 곳은 `autofix_thread_reply`(1113행)다. 이 함수는 등록된 처리기 `skip_report_thread`(hooks.txt 22번) 안에서만 불린다. TASK-07 후보는 `skip_report_thread` 맨 앞에서 `is_retract_event`이면 `None`을 돌려주므로, 취소 알림은 바뀐 경로에 닿지 않는다. 두 변경은 서로 다른 함수라 충돌이 없고, 새 `pre_gateway_dispatch` 처리기도 생기지 않았다.

### 판단
- 구현 결함이 아니다. 인계서의 불일치 중단 조건이 의도대로 동작했다. 원인은 운영 환경 변화(후보 기준이 낡음)다.
- 계획 변경도 아니다. 같은 TASK-07 변경을 새 기준에 다시 올리고, 매니페스트를 다시 만든 뒤 TASK-06을 처음(①)부터 다시 한다. 절차·범위·재시작 횟수는 그대로이므로 계획 재검증이 필요 없다.

### 설계 적합성(4.2)
- 변화 없음(칸·원본 그대로). 직원 쪽 공통 검사는 처리기 맨 앞 한 줄 규칙을 그대로 따른다.

### 수정 계획
1. 운영 저장소 현재 HEAD(`da3485f6` 이후, 미러 = 실행 원본)에서 새 확인용 worktree `../.worktrees/hermes-hejo-jino-buttons-kit2-20261128`(로컬 경로는 `AGENTS.local.md`에 계획 담당이 적음)을 만들고, `b2ebd21`을 cherry-pick한다(rebase·force 금지). 충돌이 나면 멈추고 보고한다.
2. spec 4.9 `grep`으로 `hooks.txt`를 다시 만들어 이전 목록과 같은지 본다(새 처리기가 있으면 멈추고 보고). AT-HB-42와 team-kit 시험(`test_org_review.py`의 새 시험 포함), instagram-dm 시험, `./airport-check`를 돌린다. 기준 비교에서 허용되는 것은 이미 알려진 `test_all_profile_prompt_budget` 7건뿐이다.
3. `.build/buttons/candidate/`에 패치와 파일별 sha256(적용 전 = 지금 실행 원본, 적용 후 = 새 후보)을 다시 만든다.
4. TASK-06을 ①부터 다시 한다(handoff 9번 ①~⑧, 재시작 1회). ①에서 다시 불일치가 나면 또 멈추고 보고한다.

- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 미완료, condition 단일 모델.

## 18회차 (2026-11-28) — TASK-06 완료 · 작업 전체 미완료(사장 앱 확인·현재 명세 반영·푸시 남음)

- 실행: ①~③(사전 확인·롤백 연습·원본 보관)을 마친 뒤 AT-HB-40 요청 방법이 정해지지 않아 멈췄다. plan-review 9회차 정정(AT-HB-40을 (가)·(나)·(다)로 나눔, 독립 검토 반영)을 받은 뒤 ④~⑧을 했다. 재시작은 1회, 롤백은 0회다. 운영 저장소 main 커밋은 `836dc77`(미러 15개 + `ops-targets.md`, 16개 경로, 원격 미반영)이다.
- 계획 담당 확인(읽기만):
  - `readlink ~/.hermes/plugins/hejo` → `d97e47dc37b5-buttons` 릴리스(운영 문 후보 `d97e47d`).
  - 실행 원본 직원 쪽 파일 15개의 sha256이 새 후보 매니페스트(기준 `8402e9ce`, 후보 `c202d54`)의 적용 후 값과 15/15 같다.
  - 게이트웨이 로그: 16:27:13 시작, `✓ hejo connected`, `✓ discord connected`. 시작 맞추기는 `edited=4 failed=0`으로, 4.6에 따라 기다림 질문만 고쳤다. 재시작 뒤 errors·gateway.error 로그에 hejo·처리기 관련 줄은 0이다. 디스코드 401 줄은 11월 25일 다른 프로필의 옛 기록이다.
- 구현 담당 증거(직원 후보 worktree·운영 문 worktree의 `.build/buttons/`):
  - preflight-resume·release·install·replace·store-check·restart 모두 종료 0.
  - `live-at40.log`: 경고·오류 0, 등록 오류 0, 디스코드 맞추기 실패 0, 문 포트 ESTABLISHED 0(관측 시점에 사장 앱 미접속 → AT-HB-41로 넘김).
  - `at40-temp-final.log`: 설치본 `gate`가 실제로 로드됐는지 확인했다. 0.2.10 규격과 새 규격 모두 welcome 1·messages 3행·notices 7행·asks 1행이다. 첫 실행은 `sys.path` 첫 항목 검사가 너무 엄격해 요청 전에 멈췄고, 실제 로드된 모듈 경로를 확인하도록 고쳐 통과했다.
  - sync·airport-check·ops-commit 종료 0.

### 설계 적합성(4.2)
- 칸·원본은 명세대로다. 문은 공용 릴리스 폴더의 새 릴리스로 링크만 바꿨고, 직원 쪽은 실행 원본 실제 파일만 교체한 뒤 미러를 `./sync`로 맞췄다. 새 저장소나 두 번째 원본은 없다.

### 판정
- TASK-06 **완료**. 작업 전체는 **미완료**다. 남은 일:
  1. 푸시 승인(사용자 화면): 공개 `hejo-buttons-public-20261127` `6b03e8d`, 운영 문 `hejo-buttons-ops-20261127` `d97e47d`, 운영 저장소 main `836dc77`.
  2. 사장: 앱 0.2.11 게시·설치, AT-HB-41 실물 확인(질문 하나 승인 → 5초 안 취소 → 다시 승인, 모아서 보내기 2개, 디스코드 승인·의견). 디스코드 누름은 짝지은 사장만 한다.
  3. 계획 담당: 판정 뒤 ARCHITECTURE·`docs/spec/current` 반영.
- verdict: path `docs/changes/HEJO-BUTTONS-20261127/verdict.md`, judgement 부분 완료(작업 전체 기준), condition 단일 모델.

## 19회차 (2026-11-28) — 앱 0.2.11 릴리스 준비(사용자 지시로 계획 담당이 직접)

- 사용자 지시("릴리즈도 진행하자", "너가 직접 진행해 릴리즈")로 계획 담당이 릴리스 준비를 직접 했다. 원격 쓰기(main 반영, GitHub 릴리스 게시)는 하지 않았다. main 반영은 플러그인 푸시 승인으로, 게시는 사장의 `hejo-ship publish`로 한다.
- 절차 독립 검토: APPROVED(다른 대화, `install/hejo-ship`·`build_info.py` 대조). 0.2.10 선례(버전 올림 커밋, `refs/heads/public`, 분리 worktree 준비)와 같다. 차이는 하나다. 작업 브랜치 끝 `6b03e8d`의 부모가 이미 0.2.11이어서, 원격 main `6fdb0e0`(0.2.10/12) 위에 `--no-ff` 병합 커밋을 릴리스 커밋으로 만들었다(첫 부모 = `6fdb0e0`).
- 결과:
  - 릴리스 커밋 `8d623e3`. 부모는 `6fdb0e0`·`6b03e8d`이고, 트리 `9381068`은 `6b03e8d`의 트리와 같다.
  - `refs/heads/public`을 `740f3af`에서 `8d623e3`으로 옮겼다.
  - 깨끗한 빌드: BuildInfo tree = 커밋 트리, dirty false, codesign 통과, 0.2.11/13.
  - 시험: `scripts/test.sh` 713 통과·1 실패(기준과 같은 `test_at_htr_02_tracked_sources`), `app/scripts/test.sh` 종료 0, scan·delivery 종료 0. worktree 상태는 깨끗하다.
  - `hejo-ship prepare` 종료 0: `hejo-0.2.11-arm64.zip`, 6971365 B, sha256 `d8572cda…`, 서명 확인.
- 남은 순서:
  1. 푸시 승인: github main `6fdb0e0`→`8d623e3`(빨리감기), 운영 저장소 main `836dc77`.
  2. 사장 `publish`(원격 main = `8d623e3`일 때만 통과).
  3. 앱 업데이트·AT-HB-41 확인.
  4. 계획 담당의 작업 문서·현재 명세 공개 커밋(publish 뒤에 push).
