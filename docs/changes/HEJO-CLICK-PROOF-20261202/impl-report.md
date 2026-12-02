# 구현 인계 · HEJO-CLICK-PROOF-20261202

[인계 4판](handoff.md) · [수락 기준](spec.md) · [수락 시험](../../../tests/acceptance/HEJO-CLICK-PROOF.md). 연합개발 고위험 작업. 구현·자체 시험은 한 실행 담당이 직접 수행했다.

## TASK-01 · 공개 줄

**구현 및 자체 시험 완료(증거 수준 2).** 1회차 V-1은 승인된 4판 보완으로 처리했다. 공개 작업본의 검토 대상 커밋은 `3b7593483b69ceaeef9e09c0343a78d5789846ea`이다. 독립 검토와 서버 적용이 남아 있다.

기준은 공개 `3546d2c793a6d51b4a495eacf5e406d88342e979`이고 `hejo-click-proof-public-20261202` 브랜치와 같은 이름의 지시된 worktree에 후보가 있다. `gate/journal.py`의 `Journal.message`에서 행의 일반 필드를 접은 뒤 `_meta`만 키 단위로 합친다. 같은 키의 값은 다음 행이 통째로 대체한다. 이어서 기존 `buttons == []` 처리로 연결표를 제거한다. 새 원본은 없고, 변경은 기존 공항 시설의 기록장 읽기 경로에 있다. 새 파일 `gate/tests/test_click_proof.py`가 승인된 수락 시험을 실행한다. 변경본의 Git blob은 각각 `f7b71d297555dbedb26c700a7867e42454de03f6`, `92570099950c4ee2fa8728865f2fe8f1a54326f0`이다.

### 1회차 검증 기록

공개 worktree의 `.build/click-proof/`에 전체 로그와 시험 실행기를 보관했다. `run-gate.sh`는 Hermes 시험 venv, 해당 설치의 런타임 workspace와 임시 홈을 사용하고 종료 시 임시 디렉터리를 지운다. 로그는 이 작업의 독립 검증과 판정까지 보관한다.

| 검증 | 변경본 | 종료 | 관측 | 로그 |
|---|---|---:|---|---|
| `bash .build/click-proof/run-gate.sh -q gate/tests/test_click_proof.py -k 'at_cp_01 or at_cp_07'` | 기준 + 새 시험 | 1 | AT-CP-01에서 `delivered`만 남고 AT-CP-07에서 사장 원본 조회가 `None`. 이 실행이 메타 접기 퇴행 검출을 확인했다. | `cause.log` |
| `bash .build/click-proof/run-gate.sh -q gate/tests` | 기준 + 새 시험 | 1 | 761 통과, 5 실패, 하위 시험 62 통과 | `suite-baseline.log` |
| `bash .build/click-proof/run-gate.sh -q gate/tests/test_click_proof.py` | 후보 | 0 | AT-CP-01~09 및 08b, 05의 세 가지 삭제 범위 포함 12 통과 | `acceptance.log` |
| `bash .build/click-proof/run-gate.sh -q gate/tests` | 후보 | 1 | 763 통과, 3 실패, 하위 시험 62 통과 | `suite-candidate-round1.log` |
| `python3 .build/click-proof/compare-suites.py` | 기준·후보 로그 | 1 | AT-CP-01·02·07이 통과로 바뀌고 방 요청 가드에서 실패 1건 추가 | `suite-comparison-round1.log` |
| `bash .build/click-proof/run-gate.sh -q gate/tests/test_room_request_guards.py::test_a_click_on_an_edited_room_request_prompt_is_never_an_owner_answer` | 후보 | 1 | 독립 실행에서도 68행 단정 실패 | `guard-conflict.log` |
| 런타임 venv Python으로 `scripts/scan_private.py` | 후보, 새 시험도 인덱스에 등록 | 0 | 지적 없음 | `scan-private.log` |
| `git diff --check`, `git diff --cached --check` | 후보 | 0 | 공백 오류 없음 | 명령 출력 없음 |

공통 실패 2건은 네이티브 확인 버튼에서 한국어 대신 번역 키가 반환된 `test_native_labels_outcome_and_repeat_are_idempotent`와, 게이트웨이 시험 자식 프로세스에서 `yaml`을 가져오지 못한 `test_real_gateway_progress`다.

### AC-07 소비처 점검

기준의 제품 호출 38곳을 따라 사용 필드와 위임 호출을 확인했다. 줄 번호는 기준과 후보가 같은 파일 위치다.

| 위치 | 접은 `_meta` 키 또는 함께 확인한 경로 | 분류와 근거 |
|---|---|---|
| `gate/adapter.py:673` 사장 원본 | `recipients` | 버그가 고쳐짐. 전달 표시 뒤에도 실제 수신 직원을 확인한다. AT-CP-07·08·08b·09에서 수신자, 전달 예외의 정확한 문맥, 다른 범위를 확인했다. |
| `gate/room_management.py:20`, `gate/room_request_flow.py:386` | `recipients` | 버그가 고쳐짐. 원 요청의 수신 출입증을 확인하며, 별개 내부 키를 갱신해도 원 수신자 검사가 가능하다. |
| `gate/room_request_flow.py:541` | `room_request_v1` | 버그가 고쳐짐. 대기 질문의 요청 식별값을 다른 키에서 덮어쓰지 않고, 같은 키의 후속 상태는 통째로 대체한다. |
| `gate/adapter.py:557` 및 583행, 889·1067행에서 `_deliver_answer`로 전달하는 질문 | `buttons` 연결표 | 버그가 고쳐짐. 다른 내부 키 갱신 뒤에도 연결표가 남는다. 새 연결표는 기존 연결표를 교체하고 빈 버튼 편집은 연결표를 없앤다. |
| `gate/adapter.py:805,889,1067` 인계 제안 조회·클릭·답 변경 | `project_referral` | 바뀜 없음. 현재 생산 경로는 제안 식별값을 최초 질문에 쓰고 편집으로 취소하지 않는다. 클릭은 현재 투영 버튼으로 판정하며 대상 제안 상태와 지문도 검증한다. 취소로 해석되는 `_meta` 키 삭제 계약은 발견하지 못했다. |
| `gate/adapter.py:889` 방 요청 클릭 분기 및 `gate/local.py:216`에서 이어지는 편집 가드 | 최초 행의 `room_request_v1` 우선 | 바뀜 없음. 판정은 최초 행을 우선한다. 1회차에 확인한 시험 선행 단정의 충돌은 4판 허가로 처리했다. |
| `gate/adapter.py:142,379,452,503,614,634,698,717,743,757,772,830,916,1057,1061,1273` | 해당 없음 | 바뀜 없음. 소유·존재·범위, 일반 글 필드, 표시 버튼, 첨부 목록, 글 요약을 읽는다. 717행의 사장 확인은 앞서 673행에서 검사한다. 답 변경·중복 응답의 `undo`는 원본 행 또는 `HistoryIndex`에서 읽는다. |
| `gate/discord.py:431,724,1070,1085,1096,1465,1544` | 해당 없음 | 바뀜 없음. 존재·표시·범위·공개 첨부 목록을 읽는다. |
| `gate/local.py:168,243,271`, `gate/room_request_flow.py:381,628,937` | 해당 없음 | 바뀜 없음. 유효한 행 존재, 공개 버튼·요청 본문을 읽는다. |
| `gate/files.py:165–173,193–195` | 원본 행의 `files` | 바뀜 없음. `Journal.message`를 호출하지 않고 원본 행에서 등록과 수명을 검사한다. |

1회차에는 옛 접기 동작을 전제로 편집 뒤 `room_request_v1`이 사라져야 한다는 시험의 선행 단정에서 멈췄다. 그때는 뒤따르는 클릭 동작까지 관측하지 못했다. [검증 1회차 V-1](verdict.md)은 이 단정을 옛 접기의 부수 효과로 판정했고, [4판 수락 기준](spec.md)의 AC-07이 단정 교체를 허가했다.

### 4판 보완과 재검증

`gate/tests/test_room_request_guards.py:56,68`에서 접힌 값에 방 요청 표시가 남는다는 단정과 설명으로 고쳤다. 편집 버튼을 누른 뒤 새 줄과 `answer_to`가 없다는 안전 단정은 그대로 실행해 통과했다. `gate/adapter.py:894`의 주석은 최초 행이 질문의 흐름 소유 여부를 결정한다고 정리했다. 어댑터의 구문 구조와 앞서 검토한 기록장 수정·새 수락 시험의 파일 지문은 같다. 공개 커밋의 변경 범위는 이 두 파일과 `gate/journal.py`, `gate/tests/test_click_proof.py`다.

| 검증 | 종료 | 관측 | 로그 |
|---|---:|---|---|
| `bash .build/click-proof/run-gate.sh -q gate/tests/test_click_proof.py gate/tests/test_room_request_guards.py` | 0 | 22 통과. 편집 버튼 클릭 뒤 새 기록과 사장 답이 생기지 않음. | `acceptance-round2.log` |
| `bash .build/click-proof/run-gate.sh -q gate/tests` | 1 | 764 통과, 2 실패, 하위 시험 62 통과. 두 실패는 1회차 기준과 같은 번역 키·자식 프로세스 `yaml` 환경 문제. | `suite-candidate.log` |
| `python3 .build/click-proof/compare-suites.py` | 0 | 1회차 기준의 AT-CP-01·02·07이 통과로 바뀌었고, 신규 실패는 0개. | `suite-comparison.log` |
| 런타임 venv Python으로 `scripts/scan_private.py` | 0 | 지적 없음. | `scan-private-round2.log` |
| 어댑터 구문 비교, 기존 시험 변경 줄과 파일 지문 대조 | 0 | 어댑터 코드 동일. 시험의 56·68행만 변경. 새 수락 시험과 기록장 수정의 파일 지문 동일. | `scope-round2.log` |

독립 검토에서는 공개 커밋의 네 파일, 4판 허가 범위, 전체 실패 목록 비교를 확인하면 된다.

## TASK-02 · 서버 적용

[미실행] 별도 지시 대기. AT-CP-20·21과 사장 관측 AT-CP-22는 이 구현 인계 범위 밖이다.

## TASK-03 · 노션 한도 진단

**진단 수행 · [미확정].** 지시된 운영 진단 worktree 기준은 `dcd13621af24a80eeacb36a71b8f32e3e69ff742`이며 제품 변경·커밋은 없다. `hermes/plugin-store/team-kit/lib/hermes_packs/notion/api.py`는 설치본과 바이트 단위로 일치했다. 대역은 해당 원본과 Hermes 런타임의 `tool_call` 해석기·실행 미들웨어를 실행했다. 외부 HTTP는 가짜 opener만 받고, 운영 프로필은 로그·DB 읽기 대조에만 사용했다. 요청·응답 본문, 실제 도구 호출 ID·페이지 ID·토큰은 재현 스크립트와 로그에 옮기지 않았다.

### AC-12 실제 호출 판별

대상은 2026-11-30 17:10:26 KST에 끝난 단일 `append`다. 직원 홈은 운영용 `ops-targets.md`에서 찾는다. 직원 `state.db`의 `messages.id=11630`은 17:09:56.350 KST에 기록된 `tool_call` 한 건이다. `messages.id=11631`은 같은 호출 ID로 짝지어져 있고 17:10:26.982 KST에 `index=1`, `status=failed`, `approval_required=false`, `NOTION_BUDGET_EXCEEDED`를 남겼다. `logs/agent.log:15307–15308`의 모델 응답과 도구 실패 시간은 각각 17:09:56.348, 17:10:26.979 KST이고 실행 경과는 30.62초다.

| 갈래 | 실제 호출 근거 | 대역 보조 결과 |
|---|---|---|
| 시간 60초 | **제외.** DB 11630→11631은 30.631초이고, `agent.log:15307–15308`도 모델 응답 직후부터 실패까지 30.631초다. DB 11620의 앞선 페이지 읽기는 호출 ID가 다르고 11630의 도구 인자에 `_approval_snapshot`이 없다. 같은 소스 `api.py:99–108,120–130,793–798,852–857`에서 실행 미들웨어가 이 호출의 한도를 만들고, 그 호출 안의 가드와 핸들러가 공유한다. | 가짜 지연 0.75초로 80회째 응답 읽기에서 60초 도달. `remaining` 152행. 같은 응답 형태. |
| HTTP 100회 | **근거 없음.** 실제 `agent.log:15300–15334`, 직원 `logs/errors.log:2466`, 루트 `logs/gateway.error.log:14873`, DB 11631에 HTTP 횟수나 경로가 없다. 직원 `state/notion-append-diagnostics.jsonl:1–16`은 마지막 기록이 11-20이고 대상 시각의 기록이 없다. | 가짜 기존 하위 블록 부모 35개, 고정 지연 0.3062초에서 HTTP 100회·30.62초. `_request` 330행이 다음 요청을 막았다. 같은 응답 형태. |
| 열쇠 중복 | **제외.** 해당 DB 세션에 이 assistant tool call ID가 한 번 기록됐다. `agent.log:15308`은 30.62초 경과 후 내부 작업의 `index=1,status=failed,approval_required=false`까지 기록했다. `api.py:120–130`의 중복 또는 등록 용량 초과는 `next_call` 전에 `ok,error`만 즉시 반환한다. | 같은 인자를 같은 실행 키로 겹쳐 호출하니 0회·0초에 `ok,error`를 반환했다. |
| 닫힌 한도 | **근거 없음.** `agent.log:15300–15334`, 직원 `errors.log:2466`와 루트 `gateway.error.log:14873`에 중간 정리·취소가 없었으나, 정상 훅 호출 또는 한도를 닫은 이유는 이 경로에서 기록하지 않는다(`api.py:134–144`, 런타임 `model_tools.py`의 `_emit_post_tool_call_hook`). DB 11631은 작업 실패만 담고 있다. | 같은 호출의 `post_tool_call`을 인위적으로 보내면 12회·3.6744초에 `remaining` 150행에서 같은 응답 형태를 얻는다. |

HTTP 한도와 닫힌 한도를 가를 실제 호출 근거가 남아 있지 않다. 다음 발생에서 해당 호출의 한도 생성·종료 시각, 최초 거부 갈래, 누적 HTTP 횟수, 정리 사유를 같은 비식별 호출 표지로 연결하는 진단 한 줄을 남기는 방안을 제안한다. 닫기 훅이 실행 중 도착했는지 확인할 수 있도록 종료 기록에도 같은 표지를 쓴다. 요청 본문·토큰·페이지나 직원 식별자는 필요하지 않다.

### AC-11 대역 재현과 증거

호출 인자가 가진 상위 10블록(heading_2 1개, heading_3 3개, bulleted_list_item 6개), 그중 세 목록의 자식 3·2·2개, 두 자식의 색 필드, `after`·`seen_last_edited`, 한 항목짜리 `tool_call.calls`를 가짜 값으로 재현했다. 실제 페이지의 기존 블록 수와 요청별 지연은 알려져 있지 않아 대역에서 바꾸어 실행했다. 1개 하위 부모를 둔 대조군은 53회·16.2286초, PATCH 1회로 성공했다. HTTP 100회 시나리오는 사전 검사에서 39회, 실행에서 61회였다. 합계는 페이지 GET 6, 단일 블록 GET 3, 루트 하위 목록 GET 3, 중첩 하위 목록 GET 88로 구성됐다. 실행에서 첨부 조사 중 먼저 한도에 걸렸고 이어진 추가 전 조회와 PATCH도 opener에 도달하기 전에 막혔다. 이 결과는 실제 호출의 횟수·지연·쓰기 여부에 대한 증거가 아니다.

운영 진단 worktree `.build/notion-budget/`의 증거는 독립 판정까지 보관한다. 두 실행기 모두 임시 홈을 종료 시 정리하거나 DB를 읽기 전용으로 열었다.

| 명령 | 종료 | 결과 | 로그 |
|---|---:|---|---|
| `bash .build/notion-budget/run.sh` | 0 | 성공 대조군과 네 갈래의 대역 실행. 호출 단계·경로별 수·경과·첫 실패 위치 기록. 증거 수준 2. | `reproduce.log` |
| `python3 .build/notion-budget/observe.py` | 0 | 실제 호출의 DB 짝, 인자 모양, 운영 로그 시간 창 대조 | `observations.log` |
| `cmp` (운영 worktree와 설치본의 `lib/hermes_packs/notion/api.py`) | 0 | 코드 일치 | 명령 출력 없음 |

1차 대역 기동에서는 가짜 도구 검색 설정이 빠졌고, 그 다음 실행에서는 닫기 주입이 사전 검사 중 실행됐다. 해당 설정과 주입 시점을 재현 스크립트에서 바로잡은 뒤 위 전체 시나리오를 검증했다. 제품이나 서버 설정은 이 과정에서 수정하지 않았다.
