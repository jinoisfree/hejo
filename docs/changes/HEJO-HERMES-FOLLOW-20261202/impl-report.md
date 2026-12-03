# HEJO-HERMES-FOLLOW 구현 인계

- 받은 설계는 개발 기록의 `HEJO-HERMES-FOLLOW-20261202/handoff.md` 2판이다. 계획 검증 2회차는 `678566c`에 기록됐다.
- 기준 공개 hejo는 `3546d2c793a6d51b4a495eacf5e406d88342e979`다. 작업 브랜치는 `hejo-hermes-follow-public-20261202`다.
- 위험도 일반, 요구 증거 수준 3, 운영 모드 연합개발이다.

## 판단과 멈춤 근거

**부분 구현, 제품 변경 보류.** 비교 도구와 정리 전 시험을 준비했다. 후보판의 실제 게이트웨이에서 유효한 기기 출입증으로 허용된 사용자가 보조 프로필 직원에게 보낸 글이 `AuthorityRefusal: profile_mismatch`를 반환했다. 기준판에서는 같은 글로 직원 턴과 답장이 각각 1건 생겼다. 이 실패는 REQ-HHF-02의 버튼·그림 모듈 주소와 별개인 분류 (다)다. 구현 인계서 6절과 10절의 멈춤 조건에 해당한다.

- 두 판에 공개 기준 hejo의 `gate/`와 `schemas/`를 그대로 풀었다. 시험 모듈에서만 TCP 소켓 관찰 범위를 hejo로 좁히고, 같은 가짜 모델을 연결해 출입증과 YAML 목록을 거친 WebSocket 글을 보냈다. 실제 Hermes 시작·프로필 분배·인가·세션 수락·hejo 앱 통신 경로를 실행했다.
- hejo `gate/adapter.py:1304`는 앱이 고른 직원을 `source.profile`에 넣고 기본 프로필 어댑터의 처리기로 보낸다. 후보판 `gateway/run_adapters.py:1722`는 처리 경로에 기본 프로필 전송 출처를 기록한다. 이어 `gateway/session_ingress_context.py:114` 및 `:170`의 세션 수락 경계는 수신 어댑터가 증명한 프로필과 글에 찍힌 런타임 프로필이 일치하는지 확인한다. 이 실행에서는 불일치가 거부됐다.
- 범위 밖 결정은 후보판 공식 계약으로 단일 hejo 리스너의 보조 프로필 전송을 표현할 수 있는지부터 확인하는 것이다. 그 계약을 확인한 뒤 기존 분배 경로에서 구현할지, 후보판 운영 적용을 보류할지 계획 담당이 판단한다. 운영 적용에는 기존 F1 사용량 증거도 별도로 필요하다.

## 비교 환경

| 판 | Hermes archive 커밋 | Python |
|---|---|---|
| 운영 기준 | `ebb026eef8e800e1b7471ed147b7287e878f8aa4` | 3.14.7, 기존 시험 venv를 읽기 전용으로 사용 |
| 공식 후보 v0.23.6 | `a6d60eda2aa6d0bf59189a79647ca8e35600a141` | 3.14.8, 새 임시 venv |

Hermes 두 판은 지정된 저장소에서 `git archive <커밋> | tar -x -C <임시 소스 폴더>`로 풀었다. 후보판은 `uv sync --locked --python python3.14 --no-install-project --group dev --group test`로 아카이브의 잠금 파일을 사용해 설치했다. 기존 hejo 전달·진행 시험이 가져오는 PyYAML은 두 환경에 기본 설치돼 있지 않아, 후보판 잠금 파일의 `PyYAML==6.0.3`을 `uv pip install --target <임시 시험 의존성 폴더>`로 준비하여 두 판에 공통으로 제공했다. 운영 시험 venv에는 추가 설치를 하지 않았다. 설치 증거는 `.build/hermes-follow/{candidate-install,test-deps-install}.log`다.

## 시험 분류

| 시험 | 기준판 → 후보판 | 원인 | 근거 |
|---|---|---|---|
| `test_yaml_env_precedence` | 통과 → 실패 | (가) YAML 다리 정책을 상수로 고정 | 기준판 `gateway/platforms/_shared.py:151`, 후보판 같은 파일 `:367`. 후보판은 프로세스 환경과 운영자가 비밀 공급원으로 명시한 값을 구별한다 |
| `gate.tests.gateway_delivery` | 통과 → 실패 | (라) Hermes 자체 TCP 포트까지 hejo 포트로 셈 | `.build/hermes-follow/probes/binds.log`. 후보판 `gateway/run_api.py:241`의 자체 API와 hejo `gate/server.py:197`의 소켓이 별도다. 원래 전달 시험은 두 소켓이 모두 있는 시점에 종료됐다 |
| `test_real_gateway_progress` | 통과 → 실패 | (나) 실제 실행 전에 지워진 내부 메서드에 관찰기를 설치 | 기준판 `gateway/run_turn.py:4182`의 정리 메서드는 후보판에서 분리됐다. 후보판 `gateway/run_turn_bubble_cleanup.py` 참고 |
| `test_official_successful_turn_cleans_progress_after_delivery` 2개, `test_ingress_final_delivery_cleans_edited_progress_on_owning_adapter` 4개 | 통과 → 실패 | (나) 시험이 같은 내부 메서드와 내부 턴 객체를 직접 호출 | `.build/hermes-follow/probes/compact-candidate-004.log`, 위 Hermes 위치 |
| `test_at76_stop_reaches_real_busy_command_with_thread_scope` | 통과 → 실패 | (나) 시험이 직접 만든 Busy 객체에 후보판의 실행 상태가 없음 | 후보판 `gateway/run_busy.py:1188`에서 `_running_agents`를 읽는다. `.build/hermes-follow/probes/compact-candidate-001.log` |

| `test_receive_exposes_same_message_id_in_real_gateway_context` | 통과 → 실패 | (나) 시험용 `SimpleNamespace`에 후보판 컨텍스트 필드가 없음 | 후보판 `gateway/run.py:3758`, `.build/hermes-follow/measured-before/candidate-023.log` |
| `test_at_hf_22` | 통과 → 실패 | (라) 같은 전달 시험의 외부 실행 | `.build/hermes-follow/measured-before/candidate-067.log`. 같은 리스너 단정에서 종료 |
| `test_at_hd_31_32_33_37_38_settling_names_titles_and_mentions`, `test_at_hd_46_follow_once_per_post_and_retry_after_failure` | 통과 → 실패 | 미확정. (라) 타이핑 정리 시점과 프레임 타이밍 가설 | 선택 재실행도 같았다. 기준판 `gateway/platforms/base.py:4661`은 타이핑 시작을 기다릴 수 있지만 후보판 `:4342`는 갱신 태스크를 시작한 뒤 바로 핸들러를 부른다. 외부 Discord 전송 없이 가짜 연결에서만 재현했다. `.build/hermes-follow/discord-rerun/` |
| `test_at_hf_08[True]` | 실패 → 실패 | (라) 공개 격리 환경에 선택 사항인 team-kit `hermes_facility`가 없음 | `tests/acceptance/test_gate_foundation.py:168`. 두 판 모두 같은 모듈을 가져오지 못한다 |
| 보조 프로필 직원에게 보내기(AT-HHF-03) | 통과 → 실패 | (다) 후보판의 세션 수락과 기존 hejo 분배 계약이 맞지 않음 | 위 멈춤 근거 및 `.build/hermes-follow/ingress-confirmed/` |

## 구현 대응표

| 항목 | 변경 전 확인 | 이번 작업에서 관찰한 확인 |
|---|---|---|
| 전체 시험 | 공개 기준 hejo에는 같은 작업본을 두 판에 실행한 결과표가 없었다 | 비교 도구가 판별 시험 상태, 약속 미입증, 소스 목록·해시, 쓰기 감시 기록을 남긴다 |
| 리스너 검사 | 프로세스의 TCP 포트 전체에서 hejo 한 개를 기대 | 격리 조사본이 hejo 바인딩 1개, 기본 포트 리스닝, 보조 프로필의 리스너·기록장 미소유를 확인했다. 추적 제품 시험은 교체 대기 |
| 허용된 사용자의 직원 턴 | 기존 전달 시험은 직원→앱 흐름만 확인 | 별도 격리 조사에서 앱→보조 직원 흐름과 역방향 답장을 관찰했다. 후보판에서 동일 입력이 거부됐다 |
| 허용 목록 밖 사용자 | 기존 전달 시험에 없음 | 별도 격리 조사에서 유효 출입증을 사용하고 Hermes의 거부 기록, 직원 턴과 답장, 앱 프레임을 확인했다 |
| 나머지 시험과 모듈 주소 | 기존 확인을 그대로 유지 | 차단 판정 뒤 추적 제품·수락 시험 파일 변경 없음. 회귀 대응은 후속 계획 필요 |

## 변경본과 검증 범위

- `scripts/hermes_compare.py`는 파일별 시험 실행과 결과표를 맡는다. `scripts/hermes_compare_audit.py`는 각 Python 시험 실행의 운영 홈·두 소스 쓰기 시도를 기록하고 차단한다. `scripts/test_hermes_compare.py`는 약속 누락·건너뜀·수집 오류·멈춤과 쓰기 차단 및 자식 프로세스 정리를 확인한다.
- 주소 변경 시제품과 게이트웨이 조사본은 `.build/hermes-follow/` 증거에만 있다. 제품·수락 기준·운영 인가 정책의 변경을 기다리는 동안 자동 적용되지 않는다.
- Hermes 본체·운영 설정·게이트웨이·team-kit에 대한 운영 변경은 미실행이다. 실제 외부 메시지 전송 없이 임시 홈과 가짜 명부로만 실행했다.
- 실제 Hermes 실행(수준 3)까지 도달했다. 모델 응답만 대역이다. 최종 동등성, `scripts/test.sh` 및 앱 시험, 운영 환경 검증은 미실행이다.
- 임시 소스·홈·의존성 사본·설치 캐시는 치웠다. 약 208 MiB인 후보판 venv만 다음 검토용으로 남겼다. 상위 경로는 `.build/hermes-follow/local-sandbox`에 있으며, 재현 확인 후 치운다.

## 증거 결과

### 정리 전 전체 비교

`zsh .build/hermes-follow/run-compare.sh measured-before` 종료 1, 판정 `보류: 약속 미입증`. `.build/hermes-follow/measured-before/{compare.json,compare.md}`에 정리 전 기준 공개 커밋의 판별 결과가 있다. 실행 결과표는 양쪽 통과 1,235건, 후보판만 실패 14건, 양쪽 실패 1건, 관측 못함 5건, 제한 시간 초과 0건이다. 정리 전 코드에 아직 없는 새 수락 시험의 이름도 약속 목록에서 빠지지 않고 관측 못함으로 남았다.

판별로 81개 프로세스 실행을 기록했다. 쓰기 감시 기록, 감시 시작 누락, 도구 임시 홈 잔류가 각 0건이며, 두 Hermes 아카이브의 파일 목록·내용 해시는 각각 실행 전후 동일하다. 앞선 도구 조정 중 기존 시험 대역이 작업 트리의 무시 경로에 남긴 Python 바이트코드 한 파일은 정리했다. 쓰기 감시는 Python 프로세스의 감사 이벤트를 관찰한다.

TASK-01의 도구와 정리 전 측정을 인계한다. TASK-02의 시제품은 추적 변경에 넣지 않았다. TASK-03의 분배 문제는 범위 재설계가 필요하다. TASK-04의 최종 두 판 비교와 기존 전체 검사(앱 포함)는 차단 상태에서 미실행이다.

### 보조 프로필 재현 결과

실행은 `PYTHONDONTWRITEBYTECODE=1 python3 .build/hermes-follow/check-ingress.py`다. 추적 제품 코드가 공개 기준과 동일한 격리 사본을 썼다. 두 게이트웨이는 각 시험에 필요한 임시 홈에서 기동 및 종료했다. 소켓 관찰 범위를 조정한 시험 코드는 `.build/hermes-follow/ingress-probe/gate/tests/gateway_delivery.py`에 있다.

| 입력 | 기준판 | 후보판 |
|---|---|---|
| 보조 직원의 즉시 발신·예약 발신, 접속 중·재접속 후 | 4건 전달. hejo TCP 리스너 1개 | 4건 전달. hejo TCP 리스너 1개 |
| 허용 목록의 `owner`가 유효 출입증으로 보조 직원에게 발신 | 직원 턴 1, 답장 1 | 직원 턴 0, 답장 0. 세션 수락 중 `profile_mismatch` |
| 목록에서 `owner`를 뺀 상태에서 유효 출입증으로 같은 직원에게 발신 | Hermes 인가 거부. 직원 턴 0, 답장 0. 앱 프레임 `message, typing, message, typing` | Hermes 인가 거부. 직원 턴 0, 답장 0. 앱 프레임 `message, message` |

판별 하위 종료 코드는 0/1이며 쓰기 감시 기록은 각각 0건이다. 원본은 `.build/hermes-follow/ingress-confirmed/{probe.json,base-000.log,candidate-000.log}`다.

### 도구 자체 검증

- `python scripts/test_hermes_compare.py -v`(후보판 Python) 종료 0, 시험 4개 통과. `.build/hermes-follow/tool-tests-final.log`.
- `python3 scripts/scan_private.py --home <임시 빈 홈>` 종료 0. 트리 구조 검사를 수행했다. `.build/hermes-follow/private-scan.log`.
- 변경 체크에서 `gate/`, `schemas/`, `app/`, `install/`, `hub/`, `tests/acceptance/`의 추적 변경 0.

## 3판 구현 인계

**판단: 부분 구현, AT-HHF-20 프로젝트 이어 보내기에서 보류.** 기준 커밋은 1회차 구현 `8eaed114cb763be471acf9d619b74cfa5c15b178`이다. 계획 3판은 개발 기록 `5c7afbd`다. 위험도 고위험, 요구 증거 수준 3. 공개 작업 트리 안에서 구현했고 Hermes 저장소는 지정 두 커밋의 `git archive`로만 다시 풀었다. 같은 운영 시험 Python 3.14.7을 읽기 전용으로 썼으며, 앞서 공식 잠금 파일로 만든 임시 후보 venv의 Python 3.14.8을 재사용했다. 두 판에서 기존 시험 대역용 PyYAML 6.0.3 임시 사본을 공통으로 제공했다.

### 변경과 보호 계약

| 단계 | 변경 | 보호 계약 |
|---|---|---|
| TASK-01b | `scripts/hermes_compare.py`와 자체 시험에서 파일 단위 약속의 기준판 수집 노드를 기대 목록에 명시 | 같은 약속 파일의 일부가 후보판 결과에서 빠져도 관측 못함과 종료 1 |
| TASK-02 | `gate/hermes_modules.py`에서 네 Hermes 모듈 주소 선택, `gate/buttons.py`·`gate/adapter.py`의 직접 import 다섯 곳 교체 | 기존 버튼과 그림 동작. 새 주소 또는 그 상위 모듈 부재 때만 이전 주소로 전환 |
| TASK-03 수신 | `gate/adapter.py`에 연결된 전달자 등록과 수신 분배 추가. 주소를 고른 어댑터가 `build_source`를 호출하고 동일 어댑터에 이벤트를 넣는다 | 후보판은 `build_source`가 붙인 실제 전송 어댑터 출처도 대조한다. 이 경계 때문에 메시지를 기본 어댑터에서 만든 뒤 전달자로 넘기는 구현은 거부됐다. 프로젝트 바쁨 판정·응답 후 진행 정리 콜백은 받는 어댑터에 귀속한다. 전달자가 없을 때는 기록장을 보존하고 기존 WebSocket 오류 프레임으로 `hejo_profile_unserved`를 보낸다 |
| TASK-03 설치 | `install/hejo-install`과 설치 수락 시험에 보조 블록 허용 목록, 옛 값 갱신·제거, 사장 값 보존 추가 | 기존 설치 영수증의 제거용 원본과 갱신 직전 블록을 함께 보존한다. 재시도와 제거는 옛 값·새 값을 모두 hejo 값으로 인식한다. 기존 설치 시험의 복원 입력은 새 정책이 허용하는 옛 보조 블록으로 바꿨고 그대로 복원한다는 단언은 유지했다 |
| 실제 게이트웨이 시험 | `gate/tests/gateway_delivery.py`는 기존 전달·재접속 4건, 기본 리스너 하나를 유지하고 수신·인가·분배 사례를 추가 | Hermes 자체 API의 TCP 소켓과 hejo의 실제 바인딩을 구별한다. 임시 게이트웨이와 가짜 모델만 사용 |

### 관측과 변경 전후 대조

- AT-HHF-19에서 두 판 모두 유효한 출입증으로 보조 직원 턴 1건과 해당 직원 표시 답장 1건이 발생했다. 같은 시험에서 무효 출입증 두 경우는 직원 턴 0이었다. 두 판 모두 직원 발신·예약 발신 4건, hejo TCP 리스너 1개, 전달자 리스너·기록장 0이었다.
- AT-HHF-20 기준판은 방 글, 방 요청 시작, 기본 직원 글, 프로젝트 이어 보내기까지 모두 실제 턴과 답장으로 확인했다. 후보판은 앞의 세 경로를 통과했다. 프로젝트 이어 보내기는 보조 직원 어댑터 경로에 들어간 뒤 `Native admission refused: invalid_params (metadata)`가 기록됐고, 직원 답장 대기 단정에서 실패했다. 전체 출력을 두 판의 `.build/hermes-follow/v3-ingress-paths/`에 보존했다.
- AT-HHF-22에서 전달자 미연결로 사장 글 기록 뒤 앱 오류 1건이 생겼으며 직원 턴·답장은 0건이었다. AT-HHF-26에서 기본 프로필의 허용 목록을 둔 상태로 보조 설정의 허용 목록만 빼자 두 판 모두 Hermes가 거부했고 직원 턴·답장은 0건이었다. `gate/`의 보조 허용 목록 기본값은 추가하지 않았다.
- 업그레이드·제거는 가짜 홈에서 검증했다. 실제 운영 적용의 롤백은 기존 영수증 제거 및 이전 판 재설치이며, 운영 작업 F4에서 실물과 함께 검토한다.

### 멈춘 근거

후보판 `gateway/session_envelope.py:30–48,119–133`은 기본 네이티브 이벤트의 메타데이터를 닫힌 목록으로 판정한다. `gate/adapter.py`의 `deliver_project`는 이전부터 `project_continuation`과 `project_delivery`를 보내며 `allow_gateway_control=False`로 원문이 승인·정지 같은 게이트웨이 제어에 쓰이지 않도록 한다. 후보판에서도 제어 금지 필드 자체는 보존 대상이지만, 프로젝트 메타데이터가 별도로 거부됐다. 분배 적용 이후 새로 확인한 호환 범위 밖 경계다. 후속 설계는 공식 경로에서 기존 프로젝트 이어 보내기의 제어 금지, 원래 대화로 답장, 보조 직원 실행, 재시도 의미를 함께 보존할 수 있는지 확인해야 한다. 이 상태로 운영 승인하기에는 근거가 부족하다.

### 자체 시험과 두 변이

- 비교 도구 자체 시험 5건 종료 0. `.build/hermes-follow/v3-tool-tests.log`.
- 모듈 주소 수락 시험 판별 5건 종료 0/0. `.build/hermes-follow/v3-modules/`.
- 기존 전달 및 허용·허용 목록 제외·전달자 부재·보조 목록 부재 시험 종료 0/0. `.build/hermes-follow/v3-ingress-cases/`. AT-HHF-20까지 포함한 후속 시험 종료 0/1. `.build/hermes-follow/v3-ingress-paths/`.
- 설치 시험 판별 56건 종료 0/0. `.build/hermes-follow/v3-install/`.
- 변이 1. 격리 복사본에서 보조 어댑터 선택을 기본 어댑터로 되돌렸다. 후보판 게이트웨이 종료 1, AT-HHF-19에서 `profile_mismatch`, 직원 턴·답장 0/0. 추적 변경본에는 변이를 적용하지 않았다. `.build/hermes-follow/v3-mutation-routing-000.log`.
- 변이 2. 시험에서 보조 허용 목록만 빼자 기본 프로필 목록을 둔 상태에서도 두 판 모두 Hermes 인가 거부 및 직원 턴·답장 0/0. 정상을 입증한 시험과 별개인 실행으로 확인했다. `.build/hermes-follow/v3-ingress-cases/`의 `forwarder_allowlist_missing`.
- 도달한 증거 수준 3은 위 실험에서 실제 소스의 게이트웨이·설치 경로를 실행한 범위다. AT-HHF-21의 두 동시 턴·중지 시험은 미실행이다. TASK-04 시험 정리와 TASK-05 전체 비교·기준판 기존 시험·앱 시험은 미실행이며, 비교 도구에 신규 세부 약속 결과를 연결하는 작업도 남았다. 운영 설정, 실제 설치와 외부 메시지 전송은 수행하지 않았다.

## 3.2판 구현 인계

3.2판 계획은 개발 기록 `ebf502c`이며 시작 커밋은 `4a8b30cc047a5d0e0fb3ad3770c2d3af627dcd79`다. 위험도 고위험, 필요한 증거 수준 3. 운영 갱신의 F7 보류를 유지한다.

### 변경과 대응

| 항목 | 변경 전 확인 | 변경 뒤 확인 |
|---|---|---|
| V-4, AT-HHF-24·25 | 새 설치와 설치 뒤 변경 모두 기존 보조 블록 충돌로 처리했다 | 새 설치에서는 이전 값을 영수증에 남기고, 재설치에서는 설치 뒤 변경을 보존한다. 기존 AT-HF-27·28·38의 설치 전 입력을 복원했고, 새 보조 블록과 제거 후 원본을 확인한다 |
| V-5, AT-HHF-14·20·27 | 프로젝트 이어 보내기 거부로 수신 시험 전체가 중단됐다 | 두 판에서 실제 이어 보내기를 시도한다. 알려진 메타데이터 거부가 실제 로그에 나온 경우에만 프로젝트 사례에 기록한다. 비교 도구가 이 사례를 F7로 표시하고 운영 보류를 유지한다. 프로젝트 메모와 제품 경로는 이전 구현과 같다 |
| AT-HHF-21, 기존 `test_at76_stop_reaches_real_busy_command_with_thread_scope` | 가짜 Busy 객체에 내부 정지 메서드를 직접 호출했다 | 실제 WebSocket에서 두 직원 턴을 열고, 보조 턴의 후속 글 수락과 `/stop`을 실행한다. 같은 보조 스레드만 멈추고 기본 직원 답장은 이어지는지 확인한다 |
| 허용 정책, `test_yaml_env_precedence` | 실행 환경이 항상 YAML보다 우선한다고 단언했다 | 같은 입력에서 hejo와 Hermes YAML 다리의 결과가 같은지 확인한다. 환경값 없는 YAML 정상 경로도 별도 확인한다 |
| 소유자 질의, `test_receive_exposes_same_message_id_in_real_gateway_context` | 내부 세션 메서드에 불완전한 임시 객체를 넣었다 | 기존 셀프 테스트는 기록장 메시지 ID, 실제 어댑터 이벤트, 삭제 후 배제를 확인한다. 실제 모델 경계의 message ID·스코프·스레드 값은 gateway_delivery의 허용 사례에서 확인한다 |
| `test_real_gateway_progress`, `test_official_successful_turn_cleans_progress_after_delivery` 2건과 `test_ingress_final_delivery_cleans_edited_progress_on_owning_adapter` 4건 | 제품 진행 정리 계약을 Hermes 내부 정리 메서드와 임시 컨텍스트로 확인했다 | `test_real_gateway_progress[accumulate]`에서 편집 진행과 최종 전달, 실패 때 유지, 두 어댑터의 세션 소유권을 확인한다. `[separate]`에서 같은 실제 경로에 여러 진행 글을 만들어 완료 뒤 삭제와 실패 때 유지 여부를 확인한다 |
| 격리 게이트 시험 대역 | 기본 문 한 개에 가짜 직원의 모든 턴을 넣었다 | 공통 시험 준비 함수가 가짜 프로필의 실제 전달자를 켜고 기존 시험의 가짜 턴 핸들러만 전달한다. 연동 시험은 두 Hermes 판의 운영 코드를 그대로 실행한다 |
| V-3 Discord 정착 및 게시글 구독 | 매우 짧은 가짜 턴의 시작·종료 타이밍과 브리지 시작 상태를 한 시점으로 가정했다 | 첫 시험은 가짜 턴이 끝난 뒤에 타이핑 유지를 실험한다. 둘째 시험은 실제 타이핑 프레임까지 턴을 유지하고 브리지 재생성 상태를 별도 단계에서 관찰한다. 기록과 전송, 구독 원본 단언은 유지한다 |

### AT-HHF-21 관측

확인 명령 `python3 .build/hermes-follow/run-selected.py v32-r4 gate/tests/gateway_delivery.py …`의 `v32-r4/{baseline,candidate}-000.log`. 기준판은 보조 어댑터의 텍스트 대기 버퍼에 후속 글을 넣었고 후보판은 보조 프로필의 영속 대기열에서 수락했다. 두 판 모두 보조 턴 중지와 대화의 타이핑 해제, 기본 직원의 지속된 턴 및 답장을 관측했다. 첫 시험 조정 중 가짜 모델이 먼저 시작 신호를 내는 경우를 발견했다. 현재 시험은 Hermes가 그 모델을 턴 슬롯에 등록한 다음 중지한다.

### 범위

운영 설정 및 설치, 게이트웨이 재시작, 외부 메시지 전송은 수행하지 않았다. 연동 시험은 임시 홈과 가짜 모델을 사용했으며 입출력 경계에 실제 게이트웨이를 사용했다. 후보판의 F7 프로젝트 거부로 운영 승인을 보류하는 결정은 유지한다.

### TASK-04 최종 원인 분류와 대응표 보충

| 시험 | 분류와 근거 | 변경 뒤에도 확인하는 동작 |
|---|---|---|
| V-3 정착·이름·제목·멘션 (`test_at_hd_31_32_33_37_38_settling_names_titles_and_mentions`) | (라) 후보판 가짜 턴의 타이핑 종료가 시험이 만든 타이핑 상태와 겹쳐 답장이 예상보다 먼저 전송됐다. 비교 근거는 두 판의 `gateway/platforms/base.py`와 `.build/hermes-follow/discord-rerun/candidate-000.log`의 호출 2건이다 | 실제 게이트 이벤트의 턴 종료 뒤에 타이핑을 시작하고, 정착 전 전송 보류와 이후 답장·이름·제목·멘션을 그대로 확인한다 |
| V-3 게시글 구독·실패 뒤 재시도 (`test_at_hd_46_follow_once_per_post_and_retry_after_failure`) | (라) 짧은 가짜 턴이 후보판 타이핑 태스크보다 먼저 끝났고 브리지 재생성 상태가 발신 관찰에 섞였다. 같은 Hermes 파일과 `.build/hermes-follow/discord-rerun/candidate-001.log`의 타이핑·상태 프레임 차이가 근거다 | 타이핑 시작까지 가짜 턴을 열고, 재생성 상태를 별도 확인한다. 전송·기록, 타이핑 짝, 구독 1회·실패 뒤 재시도 단언을 유지한다 |
| Discord 스키마 구조 `test_at_dk_22_discord_schema_structure` | (라) 이전 작업이 기준 정착·구독 시험 파일의 바이트 전체를 고정해 이번 V-3의 두 본문 변경을 잡았다 | 스키마 구조, V-3의 두 함수 선언·데코레이터, 기존 시험 파일의 다른 모든 바이트를 확인한다. 두 본문의 수락 동작은 해당 시험에서 직접 확인한다 |
| 공용 버튼 턴 대역과 방 요청 전달 실패 | (라) 관찰과 실패 주입이 기본 어댑터에만 걸려 실제로 호출되는 수신 어댑터를 놓쳤다 | 공용 버튼 대역은 명부의 어댑터에서 동일한 이벤트를 받는다. 방 요청 실패는 실제 수신 어댑터에서 주입해 기록을 남기고 안전 한도까지 스레드를 잡지 않는지 확인한다 |
| 프로필·방·요청·Telegram 기존 시험의 연결 대역 | (라) 커스텀 게이트 대역에 필요한 보조 전달자가 없었다 | 프로필 변경, 방 목록·요청의 기록 및 재연결, 옛 Telegram 데이터 무시와 원본 보존 단언을 유지한다. 보조 전달자를 임시 프로필에 연결하는 시험 준비만 추가했다 |
| Slack 방 스케줄러 `test_at_sm_10_11_12_actual_gateway_scheduler` | (라) 실제 게이트웨이 시험의 새 호출 방법에 맞지 않았다 | 동일 스케줄링 시나리오와 대역을 실제 다중 프로필 게이트웨이에서 실행하고 기록장, 다른 플랫폼 발신 0건, 중복 검사, 정상 종료를 유지한다 |
| 기존 team-kit 장부 경계 `test_at_hf_08[True]` | (라) 정리 전 공통 실패는 선택 시험 라이브러리 `hermes_facility` 미공급에서 생겼다 | 최종 두 판에 같은 기존 라이브러리를 읽기 전용으로 공급한다. 시험 코드와 단언은 그대로다. 운영 저장소·team-kit 코드에는 변경이 없다 |

AT-HHF-20 (다)의 기준판에는 `beta` 홈에서 턴이 1회 실행되고 원래 `default` 1:1 스레드에 답장이 온다. 이 답장 주소는 3판 공용 게이트웨이 시험에서도 같았다. 후보판은 같은 원문과 메모를 받아들이지 않아 턴과 답장이 각각 0건이다. `gate/adapter.py`의 프로젝트 이어 보내기 메모와 제어 금지, 답장 주소 규칙은 3.2판 구현에서 보존했다.

### TASK-05 두 판 최종 비교

시험 대상은 `52170d5d1b086764d980883ba23d469a5b484541`이다. 정리 전 `3546d2c` 및 정리 뒤의 hejo와, Hermes 기준판 `ebb026eef8` 및 후보판 `a6d60eda2aa6`를 구별했다.

| 기준 | 결과 |
|---|---|
| AT-HHF-14 판별 비교 | 양쪽 통과 1,263건, 알려진 막힘 F7 1건. 그 외 후보판만 실패, 멈춤, 공통 실패, 관측 못함, 약속 미입증 및 경고 모두 0건 |
| AT-HHF-14 종료 | 비교 도구 1. 판정 `보류: 알려진 막힘`. 후보판 프로젝트 메타데이터 거부만 보류 원인이다 |
| AT-HHF-15 기준판 회귀 | 정리 전 기준판 통과 1,249건, 정리 뒤 1,264건. 위 대응표로 연결한 사례를 포함해 정리 전 통과에서 빠진 동작 0건 |
| AT-HHF-14·23 실제 전달 | 두 판 각각 전달 4건, hejo TCP 리스너 1개. 보조 전달자 리스너·기록장 0개 |
| AT-HHF-21 실제 중지 | 기준판 `debounced`, 후보판 `queued`. 두 판 모두 보조 턴 중지와 타이핑 해제, 기본 직원의 답장을 확인했다 |
| AT-HHF-11 격리 | 각 판 81개 파일 실행에 쓰기 감시 적용. 보호 경로 쓰기 시도·임시 홈 잔류 0건. 두 아카이브의 목록·내용 해시가 각각 실행 전후 같다 |
| AT-HHF-24·25 설치 | 두 판에서 설치 수락 시험 전체 각각 56건 통과, 종료 0. 새 설치·옛 블록 갱신·설치 뒤 사용자 변경·새 설치 전 임의 블록을 구별한다 |
| AT-HHF-27 도구 판정 | 도구 자체 시험 6건, 종료 0. F7만 실패, F7 해소, F7과 별도 약속 실패를 각각 확인했다 |

비교는 `zsh .build/hermes-follow/run-compare-parallel.sh v32-final-r3 --test-dependencies <시험 라이브러리>`로 실행했다. 로컬 실행기는 파일 순서만 병렬화했다. 추적 도구의 격리, 파일별 실행, 결과 분류 및 종료 판정을 사용했다. 원본은 `.build/hermes-follow/v32-final-r3/{compare.json,compare.md,baseline-000.log,candidate-000.log}`이고, 정리 전후 집합·격리·전달·보류 판정 확인은 `python3 .build/hermes-follow/check-v32-final-r3.py` 종료 0, 로그 `.build/hermes-follow/v32-final-r3-criteria.log`다. 설치와 도구 로그는 각각 `.build/hermes-follow/v32-install/`, `.build/hermes-follow/v32-final-tool.log`다.

### TASK-05 기준판 전체 스크립트와 앱 시험 범위 충돌

| 실행 | 종료 | 관측 |
|---|---:|---|
| `bash scripts/test.sh` | 1 | Python 시험 1,253건과 하위 단언 62건 통과. 기존 허브 시험의 asyncio 표기 경고 1건. 실제 게이트웨이 전달 통과(`AT99_OFFICIAL_DELIVERY_PASS`). 임시 홈에서 앱 코드 서명 인증서를 찾지 못해 앱 단계 중단. `.build/hermes-follow/v32-existing-final-r3.log` |
| `bash app/scripts/test.sh` 별도 실행 | 1 | 앱·시험 바이너리 서명, 번들 확인 `AT-HF-23`, Swift 자체 시험 `APP_TEST_OK` 통과. 로그인 세션의 기존 로컬 개발 인증서는 서명 명령에만 제공하고 앱에는 임시 홈을 유지했다. 자체 루프백 `network_fixture.py`는 자격 증명 저장에 실패했다. 임시 키체인으로도 같은 증상이 재현됐다. `.build/hermes-follow/v32-app-direct.log`, `.build/hermes-follow/v32-app-network-fixture-keychain.log` |
| 방·방 멤버십·직원 관리 AppKit 연동을 개별 재실행 | 정리 전 각각 0, 현재 각각 1 | 같은 앱 바이너리와 기준판 Hermes로 비교했다. 세 시험 모두 현재 코드의 게이트 로그에 `hejo_profile_unserved`가 남았다. 시험 장치가 가짜 보조 직원을 만들고 기본 어댑터에만 처리기를 달아 보조 전달자를 연결하지 않는다. 직원 관리 시험은 실행 중 만든 직원도 연결해야 한다. `.build/hermes-follow/v32-app-{rooms,rooms-membership,agents}-{before,current}.log` |
| 방·방 멤버십의 메모리 내 대역 진단 | 각각 0 | 추적 앱 파일을 편집하지 않고 시험 실행 시 임시 보조 전달자만 연결했다. 동일 앱, 게이트, 기존 단언으로 두 시험이 모두 통과했다. `.build/hermes-follow/v32-app-rooms{,-membership}-forwarders.log` |

보조 전달자 없이 기본 어댑터로 대신 넣지 않는 동작은 AT-HHF-22의 약속이다. 기존 앱 연동 대역의 변경에는 `app/Tests/rooms_fixture.py`와 `app/Tests/agent_management_fixture.py`가 필요하다. 이번 작업은 이 경로를 변경 금지로 지정했으므로 AT-HHF-16의 전체 스크립트 종료 0은 미충족이다. 독립 검토에서 앱 시험 대역 범위와 임시 자격 증명 저장 환경을 확정해야 한다. 이 앱 검증 보류와 별개로 두 Hermes 판 비교 도구의 종료 1은 F7 한 건에서만 발생했다.

### 공개판 범위 확인

`git diff --name-only 3546d2c..HEAD -- app schemas hub` 출력 0건. 3.2판에서 `gate/adapter.py` 변경도 0건이다. 수신 `handle_message` 호출은 `gate/adapter.py` 분배 한 곳이고, 보조 허용 목록은 설치 블록에서 공급한다. 개인값 검사는 빈 임시 홈으로 `python3 scripts/scan_private.py --home <임시 홈>`을 실행해 종료 0을 확인했다.

실행용 아카이브 사본과 공통 시험 의존성 사본을 정리했다. 독립 검토를 위한 임시 후보 venv와 작업 트리의 증거 로그를 남겼다.

## 3.3판 TASK-06 구현 인계

3회차 판정 `dde46eb`의 V-6·V-7을 검증했다. 변경 전은 `55dd31c`, 시험 대상은 `c18f2dbd1c8fc652fe7112c93b76f12ffdaf1baa`다. 위험도 고위험이다. 작업의 실제 게이트웨이 경계 증거 수준 3은 위의 두 판 검증과 별도로 유지한다.

- `app/Tests/rooms_fixture.py`는 기존 공용 시험 지원의 `use_fixture_ingress`로 가짜 명부의 보조 전달자를 연결한다.
- `app/Tests/agent_management_fixture.py`는 같은 지원으로 초기 프로필을 연결한다. 직원 생성 요청 처리 뒤 대역 명부를 확인해 새 프로필을 해당 어댑터에 연결한다. 생성 후 응답을 잃는 기존 시험 경로도 포함한다. 새 어댑터는 시험 종료 시 해제한다.
- 앱의 나머지 Python 연동 대역을 확인했다. 직원 턴을 사용하는 기존 방 요청·기록·카드 시험은 공용 대역을 이미 쓴다. 방 설명 호환 대역은 두 버전의 방 설정 변경 프레임만 주고받는다.
- AST 비교로 기존 단언 46개를 모두 보존했음을 확인했다. 새 단언 1개는 전달자 연결 실패를 시험 준비 단계에서 검출한다. `.build/hermes-follow/v33-assertions.log`.

| 앱 연동 대역 | 공개 기준 `3546d2c` | 3.2판 `55dd31c` | 3.3판 로그인 세션 |
|---|---:|---:|---:|
| 방 일반 | 0 | 1 | 0, 전달 14건 |
| 방 멤버십 | 0 | 1 | 0 |
| 직원 관리 | 0 | 1 | 0, 새 직원·기존 직원 턴 및 삭제 경로 확인 |

정리 전 로그는 `.build/hermes-follow/v32-app-{rooms,rooms-membership,agents}-{before,current}.log`다. 3.3판은 직전 빌드와 같은 Swift 바이너리로 `rooms_fixture.py`, `rooms_fixture.py --membership`, `agent_management_fixture.py`를 각각 실행했다. 로그는 `.build/hermes-follow/v33-{rooms,rooms-membership,agents}.log`다.

기준판 `ebb026eef8`의 소스는 `git archive`로 다시 풀었다. 기존 시험 venv는 읽기 전용으로 제공했다. 실제 로그인 `HOME`과 GUI 세션의 키체인을 사용하고 Hermes 홈과 실행 임시 파일은 분리했다. 앱 빌드의 `HEJO_SIGNING_IDENTITY`에는 그 세션에 이미 등록된 로컬 개발 인증서를 지정했다. 같은 로그인 세션에서 `network_fixture.py`가 페어링, 키체인 저장·재개, 연결 장애 복구를 통과했다. 로그는 `.build/hermes-follow/v33-network.log`다.

### AT-HHF-16 결과

GUI 로그인 세션에서 `bash scripts/test.sh`를 실행해 **종료 0**을 확인했다. 실행기는 `.build/hermes-follow/run-task06.py`이며 전체 로그는 `.build/hermes-follow/v33-full.log`다.

- 기준판 Python 시험 1,253건과 하위 단언 62건 통과. 기존 허브 시험의 asyncio 표시 경고 1건.
- 실제 게이트웨이 전달 `AT99_OFFICIAL_DELIVERY_PASS`, 앱 빌드·서명 `AT-HF-23 PASS`, 루프백 키체인 페어링·재접속, 방·방 멤버십·직원 관리, 마지막 버튼 연동 `RESULT_DONE_WIRE_PASS` 확인.
- Python 쓰기 감시 활성화, 보호 경로 쓰기 시도 0건. 앱 설정과 다운로드의 실제 메타데이터 검사 통과.
- `3546d2c` 이후 `app/`·`schemas/`·`hub/` 범위의 추적 변경은 `app/Tests/rooms_fixture.py`와 `app/Tests/agent_management_fixture.py`다. 3.3판의 `gate/`, 설치, 와이어, 스크립트 변경 0건. 개인값 검사와 `git diff --check` 종료 0.

아카이브 소스와 공통 시험 의존성의 임시 사본은 정리했다. 최종 비교의 F7 운영 업데이트 보류는 계속 적용된다.

## F4a 서버 줄 후보 자체 시험

서버 설치본과 같은 커밋 `4763b7238b6edb261d13d1d2fe6f2693f34f0bca`에서 시작해 공개판 `8eaed11`부터 `7794445`까지 8개 커밋을 순서대로 이식했다. 시험한 후보는 `453057ef925eaf4bf393c4a80590ee01c326324b`다. 증거는 이 작업 트리의 `.build/hermes-follow-f4/`에 있다. 원본과 후보 커밋 대응은 `cherry-picks.log`에 기록했다.

설치기의 재설치 경로 한 곳에서 충돌했다. 보조 프로필의 기존 블록을 확인하고 갱신한 뒤 서버 줄의 릴리스 링크 갱신을 수행한다. 임시 릴리스 두 개로 실제 이전 설치기와 후보 설치기를 차례로 실행했다. 옛 블록이면 기본·보조 링크가 모두 후보로 옮겨지고 영수증에 옛 블록이 남았다. 사장이 블록을 고친 경우에는 종료 2로 충돌을 알렸고, 두 링크가 이전 릴리스를 가리키며 설정 파일도 바이트 단위로 보존됐다.

| AT-HHF-30 확인 항목 | 관측 결과 | 증거 파일 |
|---|---|---|
| 설치 수락·배포·CLICK-PROOF | 설치 수락 AT-HHF-24·25를 포함해 142건 통과. 이전 릴리스에서 후보로 넘어가는 두 사례도 통과 | `install.log`, `release-upgrade.log` |
| 게이트웨이 인가와 전달 | 임시 홈의 실제 기준판 게이트웨이에서 허용 사장 글은 턴 1·답장 1. 허용 목록 밖·전달자 부재·보조 허용 목록 부재는 각각 턴 0·답장 0. 기본 전달 시험 4건, 다른 플랫폼 발송 0건 | `gateway.log` |
| 프로젝트와 중지 | 기준판 프로젝트 이어 보내기 턴 1. 보조 직원의 후속 글이 대기 중일 때 중지가 그 턴을 끊고 입력 중 표시를 정리했으며 기본 직원은 응답했다 | `gateway.log` |
| 서버 줄 기록장 접기 | 시작점과 후보의 `gate/journal.py` Git 객체가 동일하다. CLICK-PROOF와 관련 게이트 시험 15건 통과 | `cherry-picks.log`, `journal.diff`, `server-gate.log` |

전체 시험은 로그인 세션의 기존 Hermes 시험 Python으로 실행했다. Hermes 소스는 기준판 `ebb026eef8`의 아카이브를 사용했다. 별도의 짧은 임시 경로에 가짜 Hermes 홈과 PyYAML 6.0.3을 두었다. 첫 실행에서 시험용 키트의 직원 관리 구현이 가짜 직원 삭제 시험에 개입해 중단했다(`full.log`, 첫 실패를 따로 확인한 `diag.log`). 재실행에는 해당 구현이 없는 시험용 키트 사본(`ec449e95`)과 서버 줄 시험용 아카이브 두 개를 읽기 전용 입력으로 제공했다.

**AT-HHF-30 판정은 미충족이다.** 로그인 세션에서 `bash scripts/test.sh`는 Python 단계 종료 1로 멈췄다. 1,582건 및 하위 단언 62건 통과, 11건 실패, 경고 1건이다(`full-r2.log`). 동일 환경에서 서버 시작 커밋 `4763b72`의 관련 시험 44건을 실행했을 때 33건 통과·11건 실패였다(`server-baseline.log`). 실패 시험 식별자 집합은 정확히 일치했다(`failures-compared.log`). 두 실행에서 Python 쓰기 감시가 활성화됐고 보호 경로 쓰기 시도는 0건이었다.

| 양쪽에서 실패한 시험 | 수 | 관측 |
|---|---:|---|
| `test_google_bundle.py` | 6 | 옛 명부의 역할을 시험용 키트가 비활성으로 처리했다. Google 매뉴얼·도구가 적용된다는 단언과 그 경로에 대한 쓰기 실패 주입 단언이 실패했다. 등록 시험 두 건은 매니페스트에서 `provides_hooks`를 찾지 못했다. |
| `test_google_legacy.py` | 1 | 옛 릴리스 갱신 뒤 키트 묶음 배포가 거부됐다. |
| `test_google_legacy_disconnect.py` | 4 | 기본·보조 프로필과 복원 여부의 네 조합에서 키트 묶음 배포가 거부됐다. |

세 시험 파일과 배포 호환성 검사기는 서버 시작점과 후보에서 동일하다. 다른 시점의 키트 사본으로 대표 사례도 확인했다. 해당 사본에는 방 요청 CLI가 없어 묶음 시험을 준비할 수 없었고 CCTV 사진 입력 시험도 실패했다(`kit-probe.log`). 기존 실패 11건을 허용 목록에 넣거나 단언을 바꾸지 않았다. 전체 종료 0을 충족하려면 서버 줄의 Google 배포 시험과 키트 입력 계약을 계획 담당이 먼저 확인해야 한다.

전체 스크립트가 도달하지 못한 앱 단계는 같은 로그인 세션에서 따로 실행했다(`app-remaining.log`). 코드 서명, 방·직원 연동, 서버 줄의 연결 해제 루프백까지 통과했다. 종료 시 `settings_guard.py`가 로그인 사용자의 설정 메타데이터 차이를 감지해 `bash app/scripts/test.sh`는 종료 1이었다. 다운로드 메타데이터 검사는 통과했다. 검사기는 변경 항목과 작성자를 출력하지 않으므로 원인과 설정 내용 변경 여부는 미확정이다. 앱 단계 다음의 최종 버튼 호출은 실행되지 않았다.

빈 임시 홈을 사용한 개인값 검사와 서버 시작점 대비 `git diff --check`는 종료 0이다(`private.log`, `diff-check.log`). F4b는 보류한다.

### 5회차 보강 시험 V-8·V-9

판정 기준은 계획 커밋 `7cc0857`의 AT-HHF-30이다. 서버 시작점 `4763b7238b6edb261d13d1d2fe6f2693f34f0bca`와 후보 `453057ef925eaf4bf393c4a80590ee01c326324b`를 별도 임시 작업본에 풀었다. 증거 위치는 `.build/hermes-follow-f4/review-5/`다.

**V-8 입력.** 로컬 지침에 적힌 원래 `env.sh`와 참조 클론은 해당 위치에 없었다. 보존된 서버 줄 S0의 `env.resolved`·`ops-full.gd-input-check.txt` 및 기존 방 전이 시험 기록으로 입력을 재구성했다. 두 작업본에 같은 읽기 전용 키트 트리와 방 묶음 아카이브 두 개를 제공했다. 키트 커밋은 `5fc52892650f064b6c699181bee941e25bc350c9`, 키트 내용 지문은 `028a2ac0…1526e`다. 추가한 방 요청 CLI는 보관된 v6 아카이브에서 꺼냈으며 SHA-256 `b4118abc…fe25`, 모드 `0755`를 확인했다. 이전 배포 시험이 참조하는 Git 객체 `8bf1ef46`도 확인했다. 재구성한 시험 입력의 지문은 `input.json`에 있다. 원본 클론 전체 지문과의 직접 대조는 미확인이다.

두 판의 Python은 같은 로그인 세션의 기존 시험 venv, 기준판 Hermes `ebb026eef8`의 Git 아카이브, 임시 PyYAML 6.0.3을 사용했다. 각 실행은 짧은 임시 경로와 별도 가짜 Hermes 홈을 사용했다.

**V-9 진단.** 앱 스크립트 사본에서 설정 검사 두 호출을 진단 사본으로 연결했다. 원래 검사의 메타데이터 수집 함수를 그대로 사용하고, 전후가 달라진 최상위 항목 이름만 로그에 남겼다. 별도로 시험 Python의 쓰기 요청과 네이티브 프로세스의 쓰기 가능 파일 핸들을 관찰했다. 열린 핸들만으로 작성자를 확정할 수 없고, 네이티브 표본 사이에 열린 뒤 닫힌 파일은 관찰에서 빠질 수 있다.

| V-9 관측 | 시작점 | 후보 |
|---|---|---|
| 앱 단계 / 별도 최종 버튼 호출 | 종료 0 / 0 | 종료 0 / 0 |
| 설정 메타데이터가 달라진 항목 | 없음 | 없음 |
| 감시 항목의 시험 Python 쓰기 요청 / 네이티브 시험 쓰기 관측 | 없음 / 없음 | 없음 / 없음 |
| 실제 앱·에이전트 | 실제 hejo 앱의 `hejo` 항목 쓰기 가능 핸들 관찰 | 동일 |

두 앱 단계에서 기존 설정 감시 실패는 재현되지 않았다. 변경 항목이 없어 이번 실행에서 작성자를 지정할 항목도 없다. 두 판 모두 서버 줄 연결 해제 루프백과 마지막 `RESULT_DONE_WIRE_PASS`까지 확인했다. 진단기의 검출 능력은 가짜 홈에서 별도로 확인했다. Python의 쓰기 요청과 네이티브 시험 프로세스의 파일 위치·크기 증가가 모두 기록됐다. 로그는 `{baseline,candidate}-app.{log,categories,native}`, `{baseline,candidate}-buttons.log`, `control.log`다. 이전 실패 때 바뀐 항목이나 작성자는 여전히 미확인이다.

**Python 첫 비교.** 같은 시험 venv와 키트 입력으로 `scripts/test.sh`의 pytest 명령 전체를 각 판에서 한 번씩 실행했다. 두 Python 실행은 순차였고 별도 앱 시험과 일부 시간이 겹쳤다. 후보 1,573건 통과·20건 실패, 시작점 1,577건 통과·12건 실패로 모두 종료 1이었다. 공통 실패 11건, 후보에서만 9건, 시작점에서만 1건이었다(`compare-first.json`). 두 판 모두 하위 단언 62건 통과, 경고 1건이다.

- 공통 11건은 Google 묶음 6건·옛 릴리스 1건·연결 해제 4건이다.
- 후보만 실패한 9건 중 8건은 Google 연결 해제 변이 시험이다. 대표 사례의 실제 검사 예외는 `WORKER_STATE_UNKNOWN`이었다. 같은 시점에 프로세스 목록의 명령 문자열 하나가 검사기가 사용하는 방식으로 해석되지 않았다. 이 확인에는 명령 내용이나 프로세스 식별자를 기록하지 않았다(`candidate-reasons.log`, `process-shape.log`). 나머지 1건은 가이드북 재개 시험의 재연결 응답 대기 3초 초과였다. 같은 단언·시간 제한의 개별 재실행은 두 판 모두 종료 0이었다(`{baseline,candidate}-reconnect.log`).
- 시작점만 실패한 시험은 Discord AT-HD-08이다. 첫 비교의 실패 집합 기준은 미충족이며, 개별 시험 재실행 결과를 이 집합에서 빼지 않았다.

**Python 순차 재검증.** 앱과 마지막 버튼 시험을 양쪽 모두 끝낸 뒤 같은 입력과 명령으로 후보 전체, 시작점 전체 순서로 다시 실행했다. 제외한 시험은 없다.

| 판 | 통과 | 실패 | 하위 단언 통과 | pytest 종료 |
|---|---:|---:|---:|---:|
| 후보 `453057e` | 1,582 | 11 | 62 | 1 |
| 시작점 `4763b72` | 1,577 | 12 | 62 | 1 |

후보의 11건은 시작점에서도 모두 실패했다. **후보만 실패 0건**, 시작점만 실패 1건(Discord AT-HD-46)으로 보강한 AT-HHF-30의 실패 집합 기준을 충족했다. 두 실행 모두 경고 1건이다. 후보에서만 관찰됐던 9건은 이번 후보 전체 실행에서 모두 통과했다. 실행 순서를 바꿔 재현 여부를 확인했으며 첫 비교의 9건 모두에 대해 특정 프로세스가 원인이라고 단정할 근거는 없다. S0에 남은 GD 참조 실패 12건과 비교하면 새 GD 실패는 없고, 묶음 전환 뒤 프로세스 종료를 다루는 기존 실패 1건이 이번 두 판에서 통과했다.

전체 명령은 `python -m pytest gate/tests tests/acceptance -q -o asyncio_default_fixture_loop_scope=function -p no:cacheprovider`다. 두 Python 원로그는 `{baseline,candidate}-python-serial.log`, 시험 식별자별 차집합은 `compare-serial.json`이다. 비교 도구는 첫 비교 종료 1, 순차 재검증 종료 0이었다. 시험 뒤 입력 지문이 실행 전과 같고 Python 감시기의 보호 경로 쓰기 기록은 0건이다. 앱과 설정 진단까지 합친 이번 자체 시험 결과를 독립 검토로 넘긴다. F4b 운영 적용은 보류한다.

## F4b 서버 적용

대상은 F4a에서 시험한 커밋 `453057ef925eaf4bf393c4a80590ee01c326324b`다. 직전 설치 릴리스는 `4763b7238b6e-click-proof`였다. 운영 승인은 계획 커밋 `305d3a1`의 인계서 0절에 있다. 사용자가 추가로 허용한 정식 설치기·검사기의 관리 파일 내부 대조도 이 범위에서 수행했다. 증거는 `.build/hermes-follow-f4/f4b/`의 `preflight.json`과 `operations.json`이다.

| 항목 | 서버 관측 |
|---|---|
| 정지 직전 | 서비스 실행, 문 링크 6개가 직전 릴리스를 가리킴. 처리 중인 에이전트 0, 진행 작업 없음. 연결 프로필 6개, 보조 프로필 5개의 블록이 모두 옛 값과 일치 |
| 백업 | `~/Library/Application Support/hejo-backups/hermes-follow-453057ef/`, 모드 `0700`. 문 링크 대상과 설치 영수증, 각 프로필 설정의 hejo 키를 보관하고 원본과 대조 |
| AT-HHF-31 | 지정 커밋에서 릴리스 생성·설치·`--check` 모두 종료 0. 문 링크 6개와 영수증의 링크 대상이 후보 릴리스와 일치. 보조 블록 5개에 `allowed_users: [owner]`가 있고 영수증의 각 갱신 전 값이 옛 블록과 일치. 변경 대상 밖 설정 값 대조 통과 |
| 재시작 | 기존 plist로 `bootout`·`bootstrap` 각 1회, 종료 0. 서비스 PID 94274 → 21358, 런타임 PID 94284 → 21521. 연결 프로필 6 → 6 |
| AT-HHF-32 | 재연결을 확인한 뒤 600초를 관찰했다. 재시작 뒤 추가된 `gateway.log`의 `profile_mismatch`·`hejo_profile_unserved`·`hejo_start_failed`는 각각 0건이었다. 관찰 종료 시 같은 서비스·런타임 PID와 연결 프로필 6개를 확인했다. |

서버 적용 결과는 성공이다. 롤백 조건은 발생하지 않아 AT-HHF-33 복원은 실행하지 않았다. AT-HHF-34는 사장이 앱에서 보조 직원 한 명과 기본 직원에게 각각 글 한 건을 보내고 두 답장을 확인하는 관측으로 남아 있다.

### F4b 롤백

AT-HHF-34에서 사장이 보조 직원에게 글을 보낸 뒤 답장을 받지 못했다. 조사에서 보조 프로필의 플러그인이 별도 모듈로 적재됐고, 기본 문에서 그 프로필의 전달자를 찾지 못한 `hejo_profile_unserved`가 확인됐다. 승인된 AT-HHF-33 롤백을 한 번 수행했다.

| 검사 | 관측 |
|---|---|
| 정지 직전 | 서비스 실행, 처리 중인 에이전트 0, 진행 작업 없음, 연결 프로필 6개. `launchctl bootout` 종료 0 |
| 이전 릴리스 설치 | `4763b7238b6e-click-proof`의 `hejo-install --home`과 첫 `--check` 종료 0. 실제 문 링크 6개가 이전 릴리스를 가리킴 |
| 백업 대조 및 복원 | 보조 블록 5개와 설치 영수증을 백업 값으로 복원. 최종 `hejo-install --check` 종료 0. 그 밖의 프로필 설정 값 대조 통과 |
| 재개 | 원래 plist로 `bootstrap` 1회, 종료 0. 서비스 PID 929 → 4579, 런타임 PID 1109 → 4888, 연결 프로필 6 → 6 |

백업은 `~/Library/Application Support/hejo-backups/hermes-follow-453057ef/`에 모드 `0700`으로 보존했다. 증거는 `.build/hermes-follow-f4/rollback/`의 `preflight.json`과 `operations.json`에 있다.

재연결 뒤 600초 관찰을 마쳤다. 재시작부터 추가된 `gateway.log`에서 `hejo_profile_unserved`, `profile_mismatch`, `hejo_start_failed`는 각각 0건이었다. 관찰 종료 시 동일 PID와 연결 프로필 6개를 재확인했다. AT-HHF-33은 통과했다. 복원 후 실제 대화는 이 롤백 검증에 포함하지 않았다.

## TASK-07b 서버 줄 이식과 AT-HHF-30 재측정

서버 작업 트리 `hejo-server-line-20261203-hhf`의 `b4a90eb9a1f3595a6abf70ebd35d1be369490270` 위에 공개 코드 `5be62bd` → `db74013` → `2457c10`을 순서대로 이식했다. 대응 커밋은 `6e9e54a`, `d5a328f`, `7516bcf`다. 실제 시험 후보는 `62b0ec1122edcf24c5082526fc272a8e6ab486c7`다. 증거는 `.build/hermes-follow-f4/task07b/`에 있다.

설치본의 `owner_message`는 첨부 메타데이터를 반환한다. 충돌을 해결할 때 이 동작을 살리고 프로젝트 턴 컨텍스트를 프로세스 공유 슬롯에서 가져오게 했다. 첫 Python 실행에서 서버 줄 CLICK-PROOF 시험이 `gate.adapter._project_delivery`를 import한다는 점을 확인했다. 후보에 공유 컨텍스트의 별칭을 되살려 기존 단언을 보존했다(`candidate-python-collection.log`). Google 해제 연결 코드와 설치·앱 파일은 이식 전과 같고, 기록장 `gate/journal.py`의 Git 객체는 시작점 `4763b72`와 같다. 시험을 뺀 `gate/`에서 옛 `_primary`·`_forwarders` 모듈 전역 조회는 0건이다.

첫 cherry-pick 계속 명령에서 활성화한 개인값 훅이 홈 지정 없이 실행돼 운영 홈의 소유자 입력을 읽은 뒤 YAML 모듈 누락으로 멈췄다. 검사기는 오류 종류 지문만 출력했다. 빈 임시 홈을 지정해 훅을 통과시켰으며 이후 개인값 검사도 같은 조건으로 실행했다.

기준 Hermes `ebb026eef8`은 Git 아카이브로 풀었다. 같은 로그인 세션, 읽기 전용 Hermes 시험 venv, 짧은 임시 홈, 임시 PyYAML 6.0.3을 사용했다. 비교용 GD 입력은 F4a 때 복구한 키트 `5fc52892`와 동일 CLI 사본 및 방 전이 아카이브다. 새 실행 전의 키트·CLI·두 입력 아카이브 지문이 F4a 기록과 일치했다. Python·게이트웨이·앱·최종 버튼 명령은 서로 겹치지 않게 순차 실행했다. 앱 설정 진단은 F4a와 같은 방식으로 변경된 최상위 감시 항목 이름만 기록했다.

| Python 실행 | 통과 | 실패 | 하위 단언 통과 | 종료 |
|---|---:|---:|---:|---:|
| 시작점 `4763b72` | 1,578 | 11 | 62 | 1 |
| 후보 `62b0ec1` | 1,585 | 11 | 62 | 1 |

두 판의 실패 시험 식별자 집합은 같다. Google 묶음 6건, 옛 릴리스 1건, 연결 해제 4건이며 후보만 실패 0건이다. Python 단계는 `python -m pytest gate/tests tests/acceptance -q -o asyncio_default_fixture_loop_scope=function -p no:cacheprovider`로 실행했다. 종료 0인 실패 집합 비교는 `compare-python.json`에 기록했다.

기준 Hermes의 `python -m gate.tests.gateway_delivery`는 두 작업본 모두 종료 0이었다. 후보는 실제 적재기의 다른 모듈 이름과 동일 릴리스 링크를 확인했다. 두 홈 강제 재탐색으로 모듈이 교체된 뒤에도 기본·보조 턴과 답장이 각각 1건, 보조 자발 발신이 1건이었다. 허용 사례는 턴 1, 허용 목록 밖·전달자 부재·허용 목록 부재는 각각 턴 0이었다. 기준판 프로젝트 턴 1과 보조 턴 중지·입력 중 표시 정리, 기본 직원의 답장까지 확인했다. 로그는 `{baseline,candidate}-gateway.log`다.

두 작업본의 앱 단계와 최종 버튼 연동은 각각 종료 0이었다. 서버 줄 Google 연결 해제 루프백이 두 작업본에서 통과했고 설정·다운로드 감시 항목의 차이는 없었다. 시험 뒤 입력 지문은 실행 전과 일치하며 Python 보호 경로 쓰기 로그는 0건이다. 개별 증거를 대조한 `check-evidence.py`, 개인값 검사, `git diff --check`는 종료 0이었다. 이번 서버 줄 자체 시험에서 AT-HHF-30을 충족했다.

## F4b 재시도

11회차 판정 `e6021d5` 뒤 받은 재시도 승인(`1bce8af`)으로 진행했다. 깨끗한 별도 체크아웃의 후보 `62b0ec1122edcf24c5082526fc272a8e6ab486c7`에서 릴리스 `62b0ec1122ed-hermes-follow`를 만들었다. 증거는 `.build/hermes-follow-f4/f4b-retry/`의 `preflight.json`과 `operations.json`이다.

| 항목 | 관측 |
|---|---|
| 사전 대조 | 문 링크 6개는 `4763b7238b6e-click-proof`, 보조 블록 5개는 옛 값. 서비스 실행, 연결 프로필 6개, 처리 중 에이전트·작업 0. 정지 직전에 재대조 |
| 백업 | `~/Library/Application Support/hejo-backups/hermes-follow-62b0ec11/`, 모드 `0700`. 문 링크 대상, 영수증과 각 프로필의 hejo 키를 대조. 1차 백업도 보존 |
| AT-HHF-31 | 릴리스 생성·설치·`--check` 모두 종료 0. 문 링크 6개와 영수증이 새 릴리스를 가리킴. 보조 허용 목록 5개는 `[owner]`, 영수증에 옛 블록 보존. 변경 범위 밖 설정 값 대조 통과 |
| 재개 | `bootout`과 기존 plist의 `bootstrap` 각 1회, 종료 0. 서비스 PID 4579 → 12293, 런타임 PID 4888 → 12400, 연결 프로필 6 → 6 |
| AT-HHF-32 | 연결을 확인한 뒤 600초 관찰. 새 로그의 `profile_mismatch`, `hejo_profile_unserved`, `hejo_start_failed`, `hejo_primary_unavailable`, `hejo_registry_version_mismatch`는 각각 0건. 종료 시 같은 서비스·런타임 PID와 연결 프로필 6개 확인 |
| 모듈 이름 | 새 로그에서 기본 `hermes_plugins.hejo` 1줄, 보조 `hejo__home_*` 0줄. 이 관찰로 보조 모듈 적재는 확인되지 않았다. |

설치와 재시작 검증을 통과했다. 롤백 조건은 발생하지 않았다. 관찰 중 추가 정지 이벤트가 없어 `hejo_primary_unavailable`의 정지 알림 경로는 관측 기회가 없었다. AT-HHF-34는 사장이 앱에서 보조 직원 한 명과 기본 직원에게 한 건씩 보내 각 답장을 확인한 뒤 판정한다.
