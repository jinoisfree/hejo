# HEJO-EQUIP 수락 시험 명세(1단계)

- 대상: [spec](../../docs/changes/HEJO-EQUIP-20261126/spec.md) 1판. 상태: 명세 / 코드 미작성 / 미실행.
- 조건: 생성·검사 시험은 team-kit 작업 트리 사본에서. AT-EQ-06만 실행본을 읽기 전용으로 본다.

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-EQ-01 | AC-01 | 가짜 `hermes_packs`(선언 2개 + 선언 없는 옛 항목 1개가 든 목록표) | 생성 결과에 선언 2개만 있음 |
| AT-EQ-02 | AC-02 | 기준 목록표 사본, 1단계 뒤 생성 결과 | JSON 비교에서 `packs` 키·값 모두 같음(diagnosis `requires.services`만 AT-EQ-03 판정대로) |
| AT-EQ-03 | AC-03 | `requires.services` 소비자 검색 결과(파일:줄) | 정한 값과 근거가 impl-report에 있음. 소비자가 두 값을 다르게 읽으면 멈춤 보고 |
| AT-EQ-04 | AC-04 | 7개 `pack.yaml` | 각 `tools` = 기준 목록표의 같은 팩 `tools`(순서 포함) |
| AT-EQ-05 | AC-05 | (가) 그대로 (나) `pack.yaml` 하나에서 도구 하나 삭제한 사본 (다) 목록표를 손으로 고친 사본 | (가) 검사 통과 (나)(다) 검사 실패 |
| AT-EQ-06 | AC-06 | 적용 전후 6개 직원 등록 덤프, team-kit 전체 시험 기준·후보 | 덤프 동일. 후보에만 있는 실패 노드 0 |

## 2단계

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-EQ-07 | AC-07 | 가짜 명부 (가) `access: [work]` (나) `roles: [work]`만 (다) 둘 다 | (가) `has_role(x,'work')` 참 (나) 출입증 0, 경고 1회, airport-check 실패 (다) 출입증 0(옛 키가 남은 항목은 `access`가 있어도 닫힘), 경고 1회, airport-check 실패 |
| AT-EQ-08 | AC-08 | 가짜 지시서 `routing.default_responder` = 명부 직원 / 없음 / 명부에 없는 id | 첫째는 그 직원이 기본 담당. 나머지는 기존 대체 순서(default → 첫 직원) |
| AT-EQ-09 | AC-09 | 1절 2·3의 파일 목록 검색 | 명부 `roles`를 직접 읽는 줄 0(남은 줄은 근거 목록) |
| AT-EQ-10 | AC-10 | 이관 전후 실행본 새 프로세스 탐침(직원 × 칸 이름 × 함수 7개 + `default_responder` + `app_registry`) | 결과 JSON 동일 |
| AT-EQ-11 | AC-11 | 등록 덤프 6개, 조립기 3개 `--check` | 덤프 동일, 조립 차이 0 |
| AT-EQ-12 | AC-12 | 기준·후보 team-kit·team-delegation 전체 | 후보에만 있는 실패 노드 0, AT-EQ-07 새 시험 포함 |
| AT-EQ-13 | AC-13 | `make-starter --target hermes-hejo-p --check` | 종료 0, 생성 틀의 명부에 `roles` 없음 |
| AT-EQ-14 | AC-14 | 운영 명부·지시서 이관 전후(파싱 비교, 내용 출력 없음), 재시작 전후 로그 | `roles` 0개, `access` 값 = 기존 roles − responder, 기본 담당 id 동일, 연결 수 동일, 기준 밖 새 오류 0 |

## 3단계

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-EQ-15 | AC-15 | 선언 파일 6개 + `pack.yaml` `core_toolsets` | 칸별 합이 spec-stage3 1절 표와 같음(집합) |
| AT-EQ-16 | AC-16 | 가짜 홈: 출입증 [work], slack 목록에 플러그인 2개 + 기본 도구 일부·여분 1개 | 기본 도구 = 선언 합, 플러그인 자리·순서 보존, 여분 제거, hejo 복사 일치. 선언 없는 칸 이름이면 오류 |
| AT-EQ-17 | AC-17 | 실행본 `hermes-config-assemble --check`(6명) | 차이 0. 아니면 쓰기 0, 차이 표 보고 후 멈춤 |
| AT-EQ-18 | AC-18 | (가) 그대로 (나) 선언 사본에서 도구 1개 삭제 (다) 직원 설정 사본에서 기본 도구 1개 추가 | (가) PASS (나)(다) FAIL |
| AT-EQ-19 | AC-19 | 적용 전후 photon·cron·cli 목록, `tools.tool_search`, 전체 시험, 설치 시험 14개 | 값 동일, 후보 전용 실패 0, 설치 시험 통과(또는 원인 보고) |
| AT-EQ-20 | AC-20 | `make-starter --target hermes-hejo-p --check` | 종료 0 |

## 4단계

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-EQ-21 | AC-21 | 가짜 홈 지시서 (가) `auto` (나) 값 없음 (다) 직원 설정만 손으로 `off`로 바꾼 사본 | (가) 직원 설정 6개에 `auto` (나) 직원 설정 불변 (다) `--check`와 airport-check 실패 |
| AT-EQ-22 | AC-22 | 운영 적용 전후 직원 설정 6개 파싱 비교, 재시작 전후 로그 | 바뀐 키 = `tools.tool_search.enabled` 하나. 연결 수 동일, 기준 밖 새 오류 0 |
| AT-EQ-23 | AC-23 | 재시작 뒤 자연 대화의 `gateway.log`·`agent.log` | 문턱을 넘는 직원의 `Tool Search (tier` 줄, 이후 `tool_search`/`tool_call` 오류 없음. 대화 전이면 관측 대기 |
| AT-EQ-24·25 | AC-24·25 | 이름 검색(mini-maintenance·직원 플러그인 포함) | 옛 함수·상수 이름 0건. 예외는 서비스 `role_roster`와 응답 키 문자열 `"role_hint"`뿐. 응답 키는 기존 문 허용 목록과 같음 |
| AT-EQ-26 | AC-26 | 새 이름 탐침 vs 2단계 적용 뒤 기준, 등록 덤프, 전체 시험, make-starter | 탐침 동일, 도구 이름·스키마 동일, 후보 전용 실패 0, make-starter 종료 0 |

## 5단계

- 대상: [spec-stage5](../../docs/changes/HEJO-EQUIP-20261126/spec-stage5.md) 1판. 상태: 명세 / 코드 미작성 / 미실행.
- 조건: AT-EQ-27~33은 운영 저장소 작업 트리 사본과 임시 `HERMES_HOME`·가짜 명부만 쓴다. 본체 `model_tools`·`tools.tool_search`는 실행본을 읽기 전용으로 import한다. 범위 밖 시험용 도구는 가짜 플러그인 도구로 등록한다. 임시 폴더는 `trap`으로 지운다. AT-EQ-34는 실행본을 새 프로세스로 읽기만 한다. 어느 시험도 메시지를 보내거나 모델을 부르지 않는다.
- 기대값 출처: 사장 대화 범위 = 기준 커밋의 허용·제외 계산(도구 검색 `off`에서 보이던 집합). 4단계 이전의 검증된 동작이다(11/26 집행 담당 직원 75개).

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-EQ-27 | AC-27 | 가짜 홈(도구 검색 `auto`, 출입증 `work`, hejo 사장 대화 세션 환경), 본체 조립을 거친 요청(보이는 도구 + 열쇠 3개), 범위 밖 가짜 플러그인 도구 1개 | 미들웨어 전부를 거친 결과: 열쇠 이름마다 1개, 보이는 도구 ⊆ 범위, 안내 목록 이름 ⊆ 범위이고 `calendar_direct_mutation`·`personal_work_bundle` 포함, 가짜 도구는 없음 |
| AT-EQ-28 | AC-28 | 같은 홈에서 본체 `handle_function_call`로 (가) `tool_call(calendar_direct_mutation, 미리보기 인자)` (나) `tool_call(범위 밖 가짜 도구)` (다) 범위 밖 가짜 도구 직접 호출 | (가) 처리기 도달(승인 단계는 기존대로) (나)(다) 처리기 호출 0, 장부 쓰기 0, 오류에 도구 이름과 "이 대화에서 쓸 수 없음" 뜻 |
| AT-EQ-29 | AC-29 | `llm_request` 등록 검색 결과(team-kit·team-delegation, 파일:줄) | impl-report에 지점별 판정 표. 요청에서 빼는 플러그인·MCP 도구마다 `tool_call` 차단 시험 1개 이상(위키 웹 플러그인 도구, 의사 담당 `paseo`, 카드 탐색 제외 도구, `readonly_request` 범위 밖 포함). 목록에 빠진 등록 0 |
| AT-EQ-30 | AC-30 | 도구 검색 `off` 가짜 홈, 고정 입력 묶음(집행 담당·읽기 전용 개인·위키·카드·의사 담당, hejo·slack·cron) | 기준 커밋과 후보의 요청 결과 `tools`(이름·순서·스키마)와 안내문이 같음(5절 문장 변경만 비교표에 별도 기재). 실행 검사가 막는 호출 집합 = 기준 요청에 없던 도구 |
| AT-EQ-31 | AC-31 | (가) 범위 계산이 예외를 내도록 바꾼 대역 (나) 안내 목록 재생성이 예외를 내는 대역 | (가) 실행 차단, 처리기 호출 0 (나) 열쇠 3개는 안내 목록 없이 남고 범위 밖 `tool_call` 차단. 둘 다 경고 1줄, 값·인자 출력 없음 |
| AT-EQ-32 | AC-32 | `tool_tiers` 켬 + 도구 검색 `auto` 가짜 홈, 드문 도구로 분류된 범위 안 도구 1개·범위 밖 1개 | 최종 요청에 열쇠 이름별 1개, 드문 도구 표 ⊆ 범위, 표의 범위 안 도구 `tool_call` 성공, 범위 밖 차단 |
| AT-EQ-33 | AC-33 | AT-EQ-27 실행 로그, 범위에서 `personal_work_rollback`을 뺀 변형 | 로그에 보이는 수·창고 수, 변형에서만 WARNING |
| AT-EQ-34 | AC-34 | 재시작 뒤 6명 새 프로세스 탐침(그 직원의 사장 대화 문, 모델 호출 없음): 같은 코드로 도구 검색 `auto` 계산과 `off` 덮어쓰기 계산 | 직원마다 (보이는 ∪ 범위 안 창고) 이름 집합 = `off` 보이는 집합. 연결 수 동일, 기준 밖 새 오류 0 |
| AT-EQ-35 | AC-35 | 사장 자연 대화 뒤 집행 담당 직원 홈의 `agent.log`·`state.db`(읽기 전용) | `tool_search`/`tool_call`로 캘린더·개인업무 도구 호출, 도구 오류 없음. 대화 전이면 관측 대기 |
