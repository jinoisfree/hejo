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

**적용 성공(증거 수준 3).** 2026-12-03 KST 00:24에 승인된 게이트웨이 재시작 1회를 실행했다. AT-CP-20·21 통과. 복원은 사용하지 않았다.

- 서버 작업본 브랜치 `hejo-server-line-20261202-click`의 커밋은 `4763b7238b6edb261d13d1d2fe6f2693f34f0bca`이다. 서버 기준 `a307916eaad3dc7799ed4f9859dfe94de57713c4` 위에 독립 검토를 통과한 공개 커밋 `3b7593483b69ceaeef9e09c0343a78d5789846ea`를 충돌 없이 이식했다.
- 후보 릴리스는 `<공용 릴리스 폴더>/4763b7238b6e-click-proof/hejo`다. `RELEASE`의 전체 커밋과 표준 도구가 만든 릴리스 목록 76개를 대조했다. 직전 릴리스와 다른 항목은 `RELEASE`, `gate/journal.py`, `gate/adapter.py`였다.
- 사전에는 문 링크 6개와 영수증이 `a307916eaad3-room-w5`를 가리켰고, 게이트웨이는 실행 중이며 처리 중인 작업 0개였다. 운영 서비스와 런타임 프로세스의 종료를 확인한 다음 백업·설치했다.
- 백업은 `<사용자 폴더>/Library/Application Support/hejo-backups/click-proof-4763b7238b6e` (권한 `0700`)에 있다. 문 링크 원래 대상 목록, 설치 영수증, 설치 관여 설정 6개의 사본과 복원 매니페스트를 보관했고 사본의 지문과 모드를 대조했다. 정지 뒤부터 재개 전까지 설치 관여 설정, 키트 지문·동반 파일, 기록장 파일 크기·수정 시각이 같았다.
- 서비스 PID는 `63389 → 85617`, 런타임 PID는 `63601 → 85719`로 바뀌었다. `hejo-install --check` 종료 0이며 문 링크와 영수증은 모두 새 릴리스를 가리킨다. hejo 6개와 Slack·메시지·디스코드가 연결됐다. 텔레그램은 설치 전부터 설정에서 꺼져 있었다.
- 재개 이후 루트의 게이트웨이 로그와 오류 로그, 프로필 오류 로그에서 새 오류 0줄을 확인했다. 설치본의 `Journal.message`로 기록장 사본을 열어 대상 답글 6개 모두에서 해당 수신 직원을 확인했다. 사본 파일 2개의 지문은 검사 전후 일치했고 임시 폴더를 제거했다. 사장 버튼 관측 AT-CP-22는 아직 실행되지 않았다.

### 서버 자체 시험과 적용 증거

서버 작업본의 `.build/click-proof/`에 다음 로그가 있다. 시험은 이전 서버 줄과 같은 시험 인터프리터와 런타임 소스, 임시 홈을 사용했다. 앱 시험에는 기존 지문이 고정된 의존성 사본을 사용했다.

| 실행 | 종료 | 관측 | 로그 |
|---|---:|---|---|
| `bash .build/click-proof/server-tests.sh focus` | 0 | 집중 시험 22개 통과 | `server-focus.log` |
| `bash .build/click-proof/server-tests.sh suite`에서 `bash scripts/test.sh` | 1 | 파이썬 시험 1,573개 통과·16개 실패, 하위 시험 62개 통과. 스크립트가 이 단계에서 종료해 후속 세 단계는 따로 실행했다. | `server-suite.log`, `server-suite.xml` |
| `python3 .build/click-proof/compare-server-suite.py` | 0 | 16개 실패 목록 모두 이전 서버 줄과 일치, 신규 실패 0개 | `server-suite-comparison.log` |
| `bash .build/click-proof/server-tests.sh delivery`, 같은 시험 `baseline-delivery` | 각각 1 | 후보·기준 모두 시험 자식 프로세스의 `yaml` 모듈 누락 | `server-delivery.log`, `baseline-delivery.log` |
| `bash .build/click-proof/server-tests.sh app`과 `button` | 각각 0 | 앱 검증과 버튼 전송 검증 통과. 앱 첫 실행은 AT89 애니메이션 단정과 설정 메타데이터 검사에서 실패했다. 메타데이터에 나타난 운영 앱 파일 수정 시각이 시험 실행 파일 생성보다 앞섰고 재시험에서는 두 검사 모두 통과했다. | `server-app.log`, `server-app-first.log`, `server-button.log` |
| `bash .build/click-proof/check-release-contents.sh` | 0 | 임시 릴리스 목록과 읽기 호환 검사 통과 | `release-rehearsal.log` |
| `bash .build/click-proof/operate.sh --preflight`, `bash .build/click-proof/operate.sh` | 각각 0 | 사전 대조, 정지·백업, 공식 포장·설치·검사, 재개 순서 통과 | `preflight.log`, `apply.log`, 단계별 로그 |
| AT-CP-20·21 | 각각 0 | 활성 플랫폼 연결, 새 오류 0줄, 기록장 사본의 대상 답글 6건 모두 통과 | `at-cp-20.log`, `at-cp-21.log` |

복원점은 설치 전 목록과 일치한 `a307916eaad3-room-w5` 릴리스다. 정지 상태에서 그 릴리스의 `hejo-install --home <HOME>`과 `--check`를 순서대로 실행하고 원래 서비스 설정으로 재개하는 절차를 적용 전에 준비했다. 서버 작업본은 로컬 설치 근거로 보존한다.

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

## TASK-04 · 노션 한도 진단 줄 후보

**구현 및 자체 시험 완료(증거 수준 2).** 인계 5판의 REQ-CP-05 AC-13~16에 따라 작업했다. 운영 기준 커밋은 `5a7aa76f463f9d56bfda4571e826497d0e29822b`, 검토 대상 커밋은 `e01c9c60f3ffdcc73a780068cc9703c75caa9d2c`이다. 작업 폴더와 브랜치는 `AGENTS.local.md`의 TASK-04 줄을 따른다.

기본 선반 노션 코드 `hermes_packs/notion/api.py`에서 호출 한도에 단조 시계 시작 시각, 무작위 8자리 표지, 거부 보고 여부를 넣었다. 기존 한도 잠금으로 첫 거부의 기록 여부와 HTTP 횟수를 정한다. 다섯 거부 지점에서 모듈 로거에 경고를 남기며, 종료 훅이 실행 중인 한도를 먼저 꺼내는 경우 같은 표지로 조기 종료 한 줄을 기록한다. 경고에는 이유, 횟수, 경과 시간, 표지만 담기고 로거 예외는 기존 응답에 영향을 주지 않는다. 호출 한도·오류 응답·기존 추가 작업 진단 파일을 유지했다. 새 시험은 `team-kit/tests/test_notion_budget_diagnostic.py`이며 AT-CP-40~44를 가짜 시계·HTTP 대역과 기존 미들웨어 시험용 등록기로 실행한다.

| 적용 원본 지문 | SHA-256 |
|---|---|
| 기준 및 현재 서버 실행 원본 | `55ece6a2de5e1707eb3b675aa1de86c3d47e1f8a689204977e637160a5e5d40d` |
| 검토 대상 후보 | `e1dd50690cb413e279530a675985c4253bfa2069f174fac475a27303fa63b180` |

### 자체 시험

작업 폴더의 `.build/notion-diag/`에 검증 증거를 보관했다. 운영 지침의 게이트웨이 가상 환경과 두 파이썬 경로를 사용하고 시험별 임시 홈을 종료 시 제거했다. 최초 전체 시험에서 기존 교차 시험 8개가 `gate` 모듈을 가져오지 못했다. 두 최초 로그를 `suite-baseline-no-gate.log`와 `suite-candidate-no-gate.log`로 보관했다. 최종 비교는 검증된 서버 문 작업본 `4763b7238b6edb261d13d1d2fe6f2693f34f0bca`를 시험 경로에 추가해 기준과 후보에 같은 환경을 적용했다. 실행 대상 20파일은 `test-files.txt`에 있다.

| 실행 | 종료 | 관측 | 로그 |
|---|---:|---|---|
| `bash .build/notion-diag/run-tests.sh -q hermes/plugin-store/team-kit/tests/test_notion_budget_diagnostic.py -k at_cp_40` (기준 + 새 시험) | 1 | 다섯 오류 응답은 그대로이며 경고가 없어 5개 실패 | `cause.log` |
| `bash .build/notion-diag/notion-suite.sh` (기준 + 새 시험) | 1 | 698개 통과, 신규 진단 검증 8개만 실패 | `suite-baseline.log` |
| `bash .build/notion-diag/notion-suite.sh` (후보) | 0 | 706개 통과, 실패 0개 | `suite-candidate.log` |
| `python3 .build/notion-diag/compare-suites.py` | 0 | 기준의 실패 8개가 통과로 바뀌었고 신규 실패 0개 | `suite-comparison.log` |
| 게이트웨이 가상 환경에서 `./airport-check` (기준·후보) | 각각 0 | 운영 배치와 조립 검사 통과. 기준선 변경 없음. | `airport-baseline.log`, `airport-candidate.log` |
| `git commit --only`에 포함된 `airport-check --snapshot` | 0 | 커밋 대상 경계 검사 통과, 제품 코드와 새 시험 두 파일만 커밋 | `commit.log` |

현재 실행 원본은 기준과 바이트 단위로 일치한다. 후보 독립 검토 뒤 TASK-05의 서버 적용과 AT-CP-45가 남아 있다.

## TASK-05 · 노션 한도 진단 서버 적용

**적용 성공(증거 수준 3).** 2026-12-03 KST 06:54에 사용자 결정 ‘2번 진행’ 범위의 재시작 1회를 실행했다. AT-CP-45 통과. 복원은 사용하지 않았다.

- 검토를 통과한 `e01c9c60f3ffdcc73a780068cc9703c75caa9d2c`의 `hermes_packs/notion/api.py`를 사용했다. 적용 직전 서버 실행 원본의 SHA-256이 TASK-04 표의 기준과 같았고, 서비스 실행 중·처리 중 작업 0개였다. 정지 직전에도 같은 서비스와 런타임에 처리 중 작업 0개임을 대조했다.
- `<사용자 폴더>/Library/Application Support/hejo-backups/notion-diag-e01c9c60/api.py`에 기존 원본을 모드 `0644` 그대로 보관했다. 백업 디렉터리 권한은 `0700`이다. 교체한 파일의 SHA-256은 TASK-04 표의 후보 지문과 일치하고 소유자·그룹·모드는 유지됐다. 문 링크 6개와 문 설치 영수증 지문도 적용 전후 같다.
- `hermes-plugin-store --check`는 종료 0이며 플러그인 연결 11곳과 원본 2개를 확인했다. 서비스 PID는 `85617 → 71013`, 런타임 PID는 `85719 → 71019`로 바뀌었고 런타임의 본체 커밋은 동일했다.
- 재시작 뒤 런타임에서 hejo 6개가 연결됐다. 슬랙은 루트와 프로필 각각의 시작 로그에서 소켓 연결 6개를 확인했다. 기존 활성 플랫폼도 모두 돌아왔으며 루트·프로필의 시작 뒤 새 오류는 0줄이다.
- 코드 로드는 새 런타임의 시작 시각, 실행 원본의 수정 시각, 시작 구간에 새로 생성된 파이썬 바이트코드로 확인했다. 바이트코드의 소스 경로·타임스탬프·크기가 실행 원본과 일치했고, 코드 객체를 같은 후보 소스의 컴파일 결과와 대조해 일치했다. 실제 노션 호출을 만들지 않았으므로 운영 로그에 거부 사유가 찍히는 것은 다음 자연 발생에서 관측한다.

검증 로그는 TASK-04 운영 작업 폴더의 `.build/notion-diag/deploy/`에 보관한다.

| 실행 | 종료 | 관측 | 로그 |
|---|---:|---|---|
| `bash .build/notion-diag/deploy/run.sh --preflight` | 0 | 기준 바이트, 서비스 실행 중, 처리 중 작업 0 | `preflight.log` |
| `bash .build/notion-diag/deploy/run.sh` | 0 | 검증된 백업과 원본 교체, 종료·재개, 새 프로세스 코드 로드 확인 | `apply.log`, `gateway-stop.log`, `gateway-start.log` |
| `hermes-plugin-store --check` | 0 | 플러그인 연결 11곳 | `plugin-store-check.log` |
| AT-CP-45 | 0 | hejo·슬랙 각 6개 연결, 새 오류 0, 후보 바이트코드 일치 | `at-cp-45.log`, `apply.log` |

복원점은 위 백업의 `api.py`다. 적용기에는 복원본 지문 대조 → 원본 복원 → 플러그인 검사 → 승인된 서비스 재개 절차를 포함했다. 운영 저장소 수집·기본 브랜치 커밋과 푸시는 실행하지 않았다. 사장 화면의 AT-CP-22 관측은 계속 대기 중이다.

## TASK-06 · 노션 붙이기 첨부 검증 후보

**구현 및 자체 시험 완료(증거 수준 2).** 인계 6판의 REQ-CP-06 AC-18~20을 반영했다. 운영 기준 커밋은 `e01c9c60f3ffdcc73a780068cc9703c75caa9d2c`, 검토 대상 커밋은 `c25bd22b15a855bb6471dcc398713726ac7392ac`이다. 작업 폴더와 브랜치는 `AGENTS.local.md`의 TASK-06 줄을 따른다.

기존 노션 기본 선반의 `api.py`에서 단독·일괄 붙이기의 승인·실행 준비와 실행 뒤 검증에 있던 전체 첨부 집계를 뺐다. 기존 삽입 증명이 채택한 새 블록이나 정상 변경 응답의 새 블록에서만 미디어 종류를 센다. 결과는 페이지 전체의 두 집계가 `null`이고, 기대 증가량은 요청 첨부 수다. 새 블록에서 확인한 수와 비교할 수 없으면 일치 여부도 `null`이다. 붙이기는 기존 블록을 삭제하거나 편집할 수 없어 `attachment_loss=false`로 표시한다. 삽입 증명과 수정 시각·삽입 위치 확인, 되돌리기와 기존 진단 파일은 유지했다. 갱신·편집·휴지통의 기존 첨부 집계와 경고 조건도 유지했다.

기존 시험에서 첨부 필드를 직접 단정한 경우는 속성 갱신과 블록 편집이었다. 붙이기의 옛 페이지 전체 수를 직접 요구하는 기존 시험이 없어 기대값을 바꾸지 않았다. 선택 사항인 `notion_budget_closed_early http=0`은 유지했다. 현재 도구 실행 미들웨어의 `next_call` 안에서 호스트의 가드와 실제 실행이 이어진다. 이 파일에서 종료 훅만 보고 가드 거부와 HTTP 호출 전의 실제 중단을 구별할 수 있는 근거를 확인하지 못했다.

| 적용 원본 지문 | SHA-256 |
|---|---|
| 기준 및 현재 서버 실행 원본 | `e1dd50690cb413e279530a675985c4253bfa2069f174fac475a27303fa63b180` |
| 검토 대상 후보 | `c997161a357d957202273b641b9631502ccd4e3888ea315f2d7e46c1d10afa18` |

### 자체 시험

운영 작업 폴더의 `.build/notion-append/`에 증거를 보관했다. 기존 시험 실행기를 재사용했고 시험 대상 21개 파일은 `test-files.txt`에 있다. AT-CP-50 대역은 직접 하위 목록을 201개로 고정하고 그중 하위가 있는 부모를 1·35·200개로 바꿨다. 삽입 증명도 실행하도록 대역의 변경 응답은 블록 목록을 생략했다. 기준의 35·200개 경우는 HTTP 100회·가짜 경과 30.6200초에서 거부됐고 붙이기 요청은 0회였다. 후보는 세 경우 모두 HTTP 47회·가짜 경과 14.3914초, 붙이기 요청 1회로 완료됐다.

| 실행 | 종료 | 관측 | 로그 |
|---|---:|---|---|
| `bash .build/notion-append/run-tests.sh -qs hermes/plugin-store/team-kit/tests/test_notion_append_budget.py -k 'at_cp_50 and (35 or 200)'` (기준 + 새 시험) | 1 | 두 경우 모두 HTTP 한도 오류, 쓰기 전 종료 | `cause.log` |
| `bash .build/notion-append/run-tests.sh -qs hermes/plugin-store/team-kit/tests/test_notion_append_budget.py` (후보) | 0 | 7개 통과. 크기 사례 3개, 미디어 일치·불일치·미확인, 일괄 쓰기에서 갱신만 첨부 수 확인 | `acceptance.log` |
| `bash .build/notion-append/notion-suite.sh` (기준 + 새 시험) | 1 | 기존 706개 통과, 새 시험 7개에서 기대한 실패 | `suite-baseline.log` |
| `bash .build/notion-append/notion-suite.sh` (후보) | 0 | 713개 통과 | `suite-candidate.log` |
| `python3 .build/notion-append/compare-suites.py` | 0 | 신규 실패 0개 | `suite-comparison.log` |
| 게이트웨이 가상 환경에서 `./airport-check` | 0 | 배치와 조립 검사 통과. 기준선 변경 없음. | `airport-check.log` |
| `git commit --only`의 `airport-check --snapshot` | 0 | 경계 검사 통과. `api.py`와 `test_notion_append_budget.py`만 커밋 | `commit.log` |

실행 원본은 기준과 바이트 단위로 일치한다. 후보 독립 검토, TASK-07 서버 적용과 AT-CP-55 사장 재시도가 남아 있다.

## TASK-07 · 노션 붙이기 서버 적용

**적용 성공(증거 수준 3).** 2026-12-03 KST 08:25에 사용자 결정 ‘붙이기는 세기 생략’ 범위의 재시작을 1회 실행했다. AT-CP-54를 통과했고 복원은 필요하지 않았다.

- 후보는 7회차 검토를 통과한 `c25bd22b15a855bb6471dcc398713726ac7392ac`의 `hermes_packs/notion/api.py`다. 적용 전 실행 원본은 `e01c9c60f3ffdcc73a780068cc9703c75caa9d2c`의 파일과 일치했다. 서비스는 실행 중이며 처리 중인 작업은 사전 확인과 정지 직전 모두 0건이었다.
- 복원본은 `~/Library/Application Support/hejo-backups/notion-append-c25bd22b/api.py`에 있다. 백업 디렉터리 모드는 `0700`, 원본과 복원본의 파일 모드는 `0644`다. 원본을 교체한 뒤 소유자·그룹·모드와 후보 SHA-256 `c997161a357d957202273b641b9631502ccd4e3888ea315f2d7e46c1d10afa18`을 대조했다. 적용 뒤 실행 원본과 복원본을 각 커밋의 파일과 다시 바이트 단위로 대조했다.
- 플러그인 검사에서 연결 11곳과 코드 원본 2개를 확인했다. 서비스 PID는 `71013 → 19428`, 런타임 PID는 `71019 → 19434`로 바뀌었다. hejo 문 링크 6개와 설치 영수증 지문은 적용 전후 동일했다.
- 재개 뒤 런타임 상태와 프로필별 시작 로그에서 hejo 6개와 슬랙 6개 연결을 확인했다. 읽은 시작 구간의 새 오류는 0줄이다. 새 런타임이 시작한 뒤 생성된 바이트코드의 소스 경로·타임스탬프·크기를 실행 원본과 대조했고, 코드 객체는 후보를 컴파일한 결과와 일치했다.

증거는 TASK-06 운영 작업 폴더의 `.build/notion-append/deploy/`에 보관했다. TASK-05 적용기에서 대상 커밋·지문·백업 경로·시험 번호를 바꿔 재사용했다.

| 실행 | 종료 | 관측 | 로그 |
|---|---:|---|---|
| `bash .build/notion-append/deploy/run.sh --preflight` | 0 | 기준 원본 일치, 서비스 실행 중, 처리 중 작업 0 | `preflight.log` |
| `bash .build/notion-append/deploy/run.sh` | 0 | 백업, 원본 교체, 게이트웨이 정지·재개 | `apply.log` |
| `hermes-plugin-store --check` | 0 | 플러그인 연결 11곳과 코드 원본 2개 | `plugin-store-check.log` |
| `launchctl bootout` / `launchctl bootstrap` | 0 / 0 | 기존 프로세스 종료, 새 서비스·런타임 PID 확인 | `gateway-stop.log`, `gateway-start.log` |
| AT-CP-54 | 0 | 연결 12개, 새 오류 0줄, 실행 바이트코드 일치 | `at-cp-54.log`, `apply.log` |

실제 노션 붙이기의 성공과 한도 거부 0건은 사장 재시도 AT-CP-55에서 확인한다. 운영 저장소 반영과 푸시는 계획 담당의 후속 단계다.

## TASK-08 · 공개 줄 통합과 운영 시험 수집

**통합과 자체 시험 완료(증거 수준 2).** 공개 작업본 `hejo-click-proof-public-20261202`에서 `github/main`의 `7794445ab14976d2630d49a6033ea4b080978ee2`를 가져와 방 버튼 수정 커밋 `3b7593483b69ceaeef9e09c0343a78d5789846ea`와 충돌 없이 병합했다.

| 변경본 | 전체 커밋 |
|---|---|
| 공개 코드 병합 | `c5d574447f727954c90df0253c4c896d72ced6dc` |
| 공개 문서 | `cc3d1d9303c0ae82ff308e8aa0f293da5654b2dc` |
| 문서 복사 원본(계획 저장소 main) | `c7f1954c868b8387f65d517777e3f67881467d90` |

문서 후보 8개 중 `verdict.md` 167행에서 직원 식별자가 검출돼 그 파일을 제외했다. 나머지 7개의 공개 커밋 내용은 계획 저장소 원본과 바이트 단위로 일치한다. 최종 공개 커밋에는 병합 때 시험한 게이트 코드가 그대로 들어 있다. `ls-remote`에서 확인한 공개 원격 기준은 최종 공개 커밋의 조상이다.

게이트 전체 첫 비교에서 기준은 751개 통과·3개 실패, 통합본은 762개 통과·4개 실패였다. 통합본에서만 실패한 대량 삭제 시험은 웹소켓이 코드 1012로 닫혔다. 그 시험의 단독 재실행은 통과했고, 다른 시험 명령과 겹치지 않게 돌린 통합본 전체에서도 재현되지 않았다. 최종 비교에서 두 쪽에 공통인 실패는 슬랙 승인 버튼 번역 1건과 게이트웨이 진행 시험의 `yaml` 모듈 누락 2건이다.

| 실행 | 종료 | 관측 | 공개 작업본 로그(`.build/click-proof/merge/`) |
|---|---:|---|---|
| `run-gate.sh -q gate/tests/test_click_proof.py gate/tests/test_room_request_guards.py` | 0 | 22개 통과 | `acceptance.log` |
| `run-gate.sh -q gate/tests` · 원격 기준 | 1 | 751개 통과·3개 실패 | `suite-baseline.log` |
| `run-gate.sh -q gate/tests` · 통합본 첫 실행 | 1 | 762개 통과·4개 실패 | `suite-candidate.log`, `suite-comparison-initial.log` |
| 대량 삭제 시험 단독 재실행 | 0 | 1개 통과 | `deletion-retry.log` |
| `run-gate.sh -q gate/tests` · 통합본 단독 재실행 | 1 | 763개 통과·3개 실패 | `suite-candidate-serial.log` |
| `compare-suites.py suite-baseline.log suite-candidate-serial.log` | 0 | 통합본에서만 실패한 노드 0개 | `suite-comparison.log` |
| `scan_private.py` · 코드 병합 / 문서 커밋 | 0 / 0 | 두 지점에서 지적 0개 | `scan-private-merge.log`, `scan-private-docs.log` |

운영 커밋 `c25bd22b15a855bb6471dcc398713726ac7392ac`의 두 시험을 `~/.hermes/plugin-store/team-kit/tests/`에 배치하고, 그 위치에서 운영 지침의 게이트웨이 파이썬과 `PYTHONPATH`로 돌렸다. 종료 0, 16개 통과. 배치 뒤에도 두 시험은 원본 커밋과 바이트 단위로 일치했고 실행 중인 노션 `api.py` 또한 해당 커밋과 일치했다. 로그는 운영 작업본 `.build/notion-append/test-collection/{install-tests,pytest}.log`에 있다.

| 실행 위치에 배치한 시험 | SHA-256 |
|---|---|
| `test_notion_budget_diagnostic.py` | `5880430c32b7e14ff3411442714deca32584e089aba576aa4610d88649f9914b` |
| `test_notion_append_budget.py` | `3fbecad7fbbae06e7a785296c203717792ddaaf8787fda15800b4b9f06f03aef` |

다음 단계는 계획 담당의 독립 검증과 공개 푸시 승인, 운영 자동 수집 뒤 원격 반영 확인이다.

## TASK-08 보완: 최신 main 병합

`hejo-click-proof-public-20261202`에서 `git fetch github main`으로 `5310bd161289346c48ad25689e6b547063715274`를 확인했다. 기존 후보 `dfcd17d10c169632c0a4b2c35ce184779bd75834`에 충돌 없이 병합했다. 새 병합 커밋은 `d6dd2242bc9e69ade5c6c5497f61c8326ecae663`이다. 원격 재조회에서도 같은 `github/main` 해시를 확인했고, 두 부모 커밋이 새 후보의 조상이다. 클릭 수정과 시험 4파일은 병합 전 후보와 동일하다.

Hermes 시험 가상 환경과 본체 `ebb026eef8e800e1b7471ed147b7287e878f8aa4`의 임시 소스, 임시 PyYAML 6.0.3을 사용했다. 앱 시험은 기존 로컬 개발 서명으로 로그인 세션에서 실행했다. 운영 Hermes 경로 쓰기 시도는 실행 로그에서 0건이었다.

| 실행 | 종료 | 통과·실패 | 공개 작업본 로그(`.build/click-proof/merge-5310bd1/`) |
|---|---:|---|---|
| `git fetch github main` 및 `git merge --no-ff github/main` | 0 / 0 | 지정 해시 일치, 충돌 0 | `fetch.log`, `remote-main.log`, `merge.log`, `commit.txt` |
| `bash scripts/test.sh` 첫 실행 | 1 | 파이썬 1,266개 통과·1개 실패, 하위 단언 62개 통과. Discord 상태 프레임 개수 단정에서 중단 | `full.log` |
| Discord 실패 시험 단독 재실행 | 0 | 원격 기준 2회·병합본 2회 각각 1개 통과, 실패 0 | `discord-remote-{1,2}.log`, `discord-merged-{1,2}.log` |
| `bash scripts/test.sh` 재실행 | 1 | 파이썬 1,267개·하위 단언 62개 통과, Hermes 게이트웨이 전달과 앱 빌드·서명 확인 통과. Swift 창 포커스 AT92 한 건에서 중단 | `full-retry.log` |
| 같은 Swift 시험 바이너리 단독 재실행 | 0 | AT92를 포함한 Swift 시험 통과(`APP_TEST_OK`) | `app-core-retry.log` |
| 앱 연동 중단 지점 이후 실행 | 1 | 연결·방 승인·알림·버튼 호버 등 통과. 의견 응답 AppKit 시험 2개 통과·1개 실패(협상 모드) | `app-continuation.log` |
| 의견 응답 AppKit 시험 단독 재실행 | 0 / 0 | 같은 앱 바이너리로 원격 기준 3개·병합본 3개 통과, 실패 0 | `opinion-remote.log`, `opinion-merged.log` |
| 남은 서랍·연결 해제 및 최종 버튼 전송 시험 | 0 / 0 | 단계별 통과 | `app-drawer-tail.log`, `button-wire.log` |
| `pytest -q gate/tests/test_click_proof.py gate/tests/test_room_request_guards.py` | 0 | 22개 통과·실패 0 | `focused.log` |
| `python3 -B scripts/scan_private.py` | 0 | 지적 0 | `scan-private.log` |

전체 명령 두 번의 종료 코드는 모두 1이다. 각 중단 지점은 별도로 재실행해 통과했고, 중단으로 건너뛴 단계도 이어서 시험했다. 계획 담당이 분리 검증 증거와 전체 실행 실패 기록을 검토한 뒤 새 푸시 후보를 판정한다.

## TASK-08 보완 2: a475f51 병합

공개 작업본 `hejo-click-proof-public-20261202`에서 `git fetch github main`으로 `a475f51b35f90821b703751c1befff5629cddf09`를 확인했다. 기존 후보 `d6dd2242bc9e69ade5c6c5497f61c8326ecae663`와 충돌 없이 병합해 `8d1c09e734568d3592b8bece3dd8135cbd5e55d7`를 만들었다. 기존 클릭·방 요청 변경과 원격의 DM 버튼 변경은 각각 병합 전 내용과 일치한다.

직전 검증과 같은 Hermes 시험 가상 환경, 임시 Hermes 본체 소스 `ebb026eef8e800e1b7471ed147b7287e878f8aa4`, PyYAML 6.0.3을 사용했다. 앱 시험은 로그인 세션에서 기존 로컬 개발 서명으로 실행했다.

| 실행 | 종료 | 통과·실패 | 공개 작업본 로그(`.build/click-proof/merge-a475f51/`) |
|---|---:|---|---|
| `git fetch github main` 및 `git merge --no-ff github/main` | 0 / 0 | 지정 원격 해시 일치, 충돌 0 | `fetch.log`, `merge.log`, `commit.txt` |
| `pytest gate/tests/test_click_proof.py gate/tests/test_room_request_guards.py tests/acceptance/test_dm_sent_buttons.py` | 0 | 27개 통과·실패 0, 하위 단언 5개 통과 | `focused.log` |
| `pytest gate/tests` | 0 | 768개 통과·실패 0, 하위 단언 62개 통과 | `gate.log` |
| `bash scripts/test.sh` | 0 | 게이트·수락 1,272개 통과·실패 0, 하위 단언 67개 통과·경고 1개. Hermes 전달, 앱 빌드·서명·Swift 및 앱 연동, 마지막 버튼 전송 통과 | `full.log` |
| `python3 -B scripts/scan_private.py` | 0 | 지적 0 | `scan-private.log` |

전체 스크립트 안의 추가 파이썬 시험은 4개·21개·3개 묶음이 각각 모두 통과했다. Discord AT-HD-46, Swift 창 포커스 AT92, 의견 응답 협상 모드도 전체 실행에서 통과했다. 시험의 보호 경로 쓰기 감지 0건과 운영 설정·다운로드 메타데이터 일치를 확인했다.

보고 직전 `git ls-remote github refs/heads/main`은 종료 0이며 `a475f51b35f90821b703751c1befff5629cddf09`를 반환했다(`remote-main-final.log`). 이 원격 커밋은 새 병합 후보의 조상이다. 공개 작업 트리는 깨끗하다. 새 후보는 계획 담당의 독립 검증과 별도 푸시 승인이 남아 있다.
