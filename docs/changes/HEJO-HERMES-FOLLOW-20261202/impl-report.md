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

## TASK-07 다중 홈 플러그인 등록 수정

대상은 공개 기준 `7794445ab14976d2630d49a6033ea4b080978ee2` 위의 검증 대상 `db740131cf608de05c5d38f54d71dab726efdfbb`다. 8회차 판정 V-10·V-11과 REQ-HHF-06 AC-08을 적용했다. 증거는 `.build/hermes-follow/task07/`에 있다.

### 실제 적재 경계

- 두 Hermes 소스는 각각 `git archive ebb026eef8`, `git archive v0.23.6`으로 풀었다. 기준판 `hermes_cli/plugins_loader.py`의 153·655·674행과 후보판의 156·840·859행에서 같은 흐름을 확인했다. 이름은 플러그인 이름을 줄인 접두사와 적재를 맡은 `PluginManager.scope_key`로 결정된다. 첫 scope만 기본 이름을 쓰고, 다른 scope는 키를 SHA-256으로 해시한 앞 12자리를 붙인다. 파일 적재 전 해당 이름과 하위 모듈을 제거하고, 적재 실패 때도 그 이름 아래의 부분 적재를 제거한다.
- 두 판에서 scope는 `hermes_cli/plugins.py`의 `get_plugin_manager` 및 `hermes_constants.hermes_home_key`를 거친 홈 키다. 같은 확정 홈 경로로 귀결되는 두 이름은 같은 digest를 쓰고, 서로 다른 홈 키는 같은 플러그인 파일을 가리켜도 별도 digest가 생긴다. 한 scope에서 만들어진 어댑터 여러 개도 각 객체의 프로필 이름과 무관하게 같은 모듈 이름으로 기록된다. 두 판의 격리 검증에서 첫 scope의 기본 이름, 별도 홈의 서로 다른 digest, 같은 홈을 가리키는 별칭의 같은 digest를 확인했다(`scopes-{base,cand}.log`).
- 운영 로그에서 보조 쪽에 나온 한 digest는 그 로그를 낸 코드가 같은 적재 scope에서 왔음을 보여준다. 이 로그만으로 전체 보조 프로필 5개의 manager 또는 적재가 같은 scope였는지는 확인할 수 없다. 운영 홈의 별칭 관계나 factory 선택을 가정할 필요 없이, 기본 문과 보조 전달자가 같은 이름 또는 서로 다른 이름으로 적재되는 경우를 모두 처리했다.
- 기존 `gateway_delivery`는 Hermes가 두 홈의 얇은 진입점을 적재해도 양쪽에서 같은 `gate.register`를 가져왔다. 따라서 어댑터 클래스와 전역값이 모두 `gate.adapter`에 있었다. 공용 pytest 및 AppKit 시험 대역도 `gate.adapter.HejoAdapter`를 직접 만들어 연결한다. 새 전달 시험에서는 실제 패키지를 임시 릴리스에 두고 두 홈에 설치기와 같은 링크를 만들었다. 기존 다른 시험의 관찰용 진입점은 계속 제공한다.

### 코드와 수락 시험

`gate/registrations.py`는 Hermes 적재기가 지우는 패키지 접두사 밖의 고정 `sys.modules` 슬롯을 쓴다. 슬롯에서 판 번호를 확인하고, 등록을 잠금으로 보호한다. 객체는 약한 참조로 두며 등록 모듈이 교체된 경우 이전 객체를 조회에서 제거한다. 옛 객체가 나중에 해제되어도 현재 객체와 같을 때만 항목을 지운다. 판 번호가 다르면 등록과 조회를 닫고 `hejo_registry_version_mismatch` 종류 이름만 남긴다. 수신 문이 설정한 프로젝트·방 요청의 턴 컨텍스트도 보조 전달자가 같은 값을 읽도록 공유 슬롯에 두었다. Hermes의 runner나 적재기 내부 속성은 제품 코드에서 사용하지 않는다.

| 수락 시험 | 확인 |
|---|---|
| AT-HHF-35 | 두 판에서 이름이 다른 두 실제 적재 모듈과 같은 릴리스 링크를 먼저 단언했다. 앱→보조 직원 턴·답장 각 1건, 보조 자발 발신 1건, 방 글·방 요청 시작·기본 직원 글 각각 턴·답장 1건. 전달자 부재에서는 턴 0건, 앱 오류 1건. 보조 턴 중지와 입력 중 표시 정리 뒤 기본 직원이 답장했다. 기준판 후속 글 `debounced`, 후보판 `queued`. 기준판 프로젝트 1건, 후보판은 기존 F7 거부만 관찰했다. |
| AT-HHF-36 | 두 이름으로 import한 등록 함수가 같은 객체를 찾고, 한 이름을 지워 다시 적재하면 옛 객체 조회가 실패한다. 새 객체 등록 뒤 옛 객체 해제가 새 등록을 지우지 않는다. 판 번호 불일치 시 등록과 조회가 모두 거부되고 로그에 종류 이름만 나온다. |
| AT-HHF-37 | 시험을 제외하고 `_primary`·`_forwarders` 직접 조회 0건. Discord 이벤트와 양방향 전달이 같은 등록 함수를 사용한다. |

새 시험을 수정 전 코드에 붙이면 두 모듈 이름 확인을 통과한 뒤 발신에서 `hejo_primary_unavailable`, 별도로 수신 단계만 실행했을 때 `hejo_profile_unserved`를 재현했다. 해당 기록은 `gateway-before.log`, `gateway-before-inbound.log`다. 수정 뒤 전체 전달 시험은 양쪽 모두 종료 0이다(`gateway-{base,candidate}-final.log`).

첫 전체 비교에서 로컬 삭제와 Discord·Slack 시험이 가져오는 `gate.adapter._delivery_scope` 이름이 빠져 양쪽에서 같은 세 건이 실패했다. 그 이름을 공유 컨텍스트의 별칭으로 되살렸다. 최종 비교에는 이전 판 비교에 쓰던 읽기 전용 시험용 키트 라이브러리도 제공했다. 첫 비교의 네 번째 실패는 그 입력이 필요했던 설치 수락 시험이었다(`compare-final/compare.json`).

최종 두 판 비교는 `scripts/hermes_compare.py`의 파일별 격리·분류를 사용했다. `comparison/compare.json`에 기록된 구현 커밋은 `db740131cf608de05c5d38f54d71dab726efdfbb`다. 두 판 통과 1,264건, 알려진 막힘 F7 한 건, 경고·다른 약속 미입증·격리 실패 0건이다. Hermes 아카이브 지문은 실행 전후 같다. 종료 1은 F7에서만 나왔다. 짧은 임시 홈으로 다시 실행한 로컬 전송·Discord·Slack 및 등록표 확인 4건은 통과했다(`focused.log`).

로그인 세션의 `bash scripts/test.sh`는 종료 0이었다. Python 1,254건과 하위 단언 62건이 통과했고 기존 asyncio 경고 1건이 나왔다. 실제 적재기를 쓴 전달 시험, 앱 서명, 앱 연동, 설정·다운로드 메타데이터 검사와 마지막 `RESULT_DONE_WIRE_PASS`까지 확인했다. Python 쓰기 감시가 활성화됐고 보호 경로 쓰기 기록은 0건이다. 로그는 `full.log`와 `login-final-command.log`다. 개인값 검사와 `git diff --check`는 종료 0이다. 시험용 아카이브·후보 venv와 로그는 독립 검토를 위해 남겼다.

## TASK-07c 강제 재탐색 뒤 활성 등록 유지

9회차 판정 V-12·V-13과 개정 AT-HHF-36을 적용했다. 기준 코드 `db740131cf608de05c5d38f54d71dab726efdfbb`, 수정 코드 `2457c1082e55a740c4b88877826647bdc95087d9`다. 증거는 `.build/hermes-follow/task07c/`에 있다.

`gate/registrations.py`에서 가져온 모듈의 세대 표식을 제거했다. 재탐색으로 모듈이 교체돼도 기존과 새 모듈이 같은 공유 등록표에서 연결된 어댑터를 찾는다. 죽은 약한 참조는 조회 때 제거하고 새 연결은 같은 프로필의 등록을 교체한다. 해제는 자기 자신이 등록돼 있을 때만 지운다. 항목 형식이 바뀌어 공유 슬롯 판 번호는 2로 올렸다. 다른 판이 등록이나 조회를 시도하면 거부하고 로그에 `hejo_registry_version_mismatch`만 남긴다.

| AT-HHF-36 | 관측 |
|---|---|
| (가) 두 이름과 재적재 | 옛 모듈 두 개와 재적재한 모듈에서 모두 기존 기본·보조 어댑터 및 같은 턴 컨텍스트를 찾았다. |
| (나) 객체 수명 | 새 연결이 이전 등록을 교체했다. 이전 객체의 해제는 새 등록을 보존했다. 연결 종료 및 객체 소멸은 조회에서 빠졌다. |
| (다) 슬롯 판 불일치 | 슬롯 판 1을 넣었을 때 판 2 코드의 등록과 조회가 거부됐고 이름만 기록됐다. |
| (라) 실제 두 판 게이트웨이 | 설치기 방식의 두 링크로 연결한 뒤 기본 홈과 보조 홈 범위 각각에서 `discover_plugins(force=True)`를 실행했다. 두 패키지의 모듈 객체가 교체되고 두 어댑터는 같은 객체로 계속 연결된 것을 먼저 단언했다. |

개정 시험을 수정 전 코드 아카이브에 적용했을 때 기준판·후보판 모두 종료 1이었다. 두 홈 모두 모듈 교체·연결 유지까지 관측됐고, 그 뒤 기본·보조 수신 턴과 답장은 각 0건, 보조 발신도 0건이었다. 전달 시점의 `hejo_profile_unserved`는 각 판 2건, `hejo_primary_unavailable`은 각 판 1건이었다(`red-{base,candidate}.log`). 수정 뒤 같은 시험에서 두 판 모두 기본·보조 턴과 답장이 각각 1건, 보조 자발 발신 1건, 지정 오류 두 종류 0건이었다. 전체 전달 시험도 양쪽 종료 0이다(`gateway-{base,candidate}.log`).

두 판 비교는 TASK-07에서 보존한 `ebb026eef8`·`v0.23.6` Git 아카이브와 같은 시험 의존성을 사용했다. 종료 1, 두 판 통과 1,266건, 기존 F7 보류 1건이다. 양쪽 실제 게이트웨이 로그에 재탐색과 이후 전달이 기록됐다. 경고·추가 약속 미입증·격리 실패는 0건이며 Hermes 소스 지문은 실행 전후 일치했다. 증거는 `comparison/compare.json`과 그 결과의 게이트웨이 로그다.

로그인 세션의 `bash scripts/test.sh`는 종료 0이었다. Python 1,256건과 하위 단언 62건, 양방향 전달, 앱 서명·통합, 설정과 다운로드 메타데이터 검사, 마지막 `RESULT_DONE_WIRE_PASS`가 통과했다. 기존 asyncio 경고 1건이며 보호 경로 쓰기 감시 기록은 0건이다(`full.log`, `login-command.log`). `check-evidence.py`는 수정 전 재현, 수정 뒤 두 판의 재탐색과 전달, F7만 남은 비교 결과 및 전체 실행 종료 코드를 대조해 종료 0이었다. 개인값 검사와 `git diff --check`도 종료 0이다.

## TASK-07d 공개 main 통합

공개 기준 `72ad59c15d41c59f1b66158215e54133ccb509a1`에서 새 브랜치 `hejo-hermes-follow-integrate-20261204`를 만들었다. 코드 `5be62bd`·`db74013`·`2457c10`과 기존 보고 `691e8a1`·`7d6eeda`는 충돌 없이 이식했다. THREAD-VIEW의 라이브 응답 연결 필드를 보존했다. CLICK-PROOF 기존 시험이 가져오는 `gate.adapter._project_delivery`는 프로세스 공유 컨텍스트의 별칭으로 유지했다. 기존 CLICK-PROOF·스레드 시험 파일, 기록장·첨부 처리 및 앱·허브·스키마·설치 코드의 통합 단계 차이는 0건이다. 검증 코드는 `8d8c0bb8a81f6a26769085444c3b5d79fb4818a6`이다.

AT-HHF-37의 옛 `_primary`·`_forwarders` 제품 코드 직접 조회는 0건이다. 증거는 `.build/hermes-follow/task07d/`에 있다. 기존 TASK-07·07c의 `ebb026eef8`·`v0.23.6` 아카이브와 시험 Python, 임시 PyYAML 6.0.3을 재사용했다. 공개 시작점과 통합 후보의 전체 검사는 같은 로그인 세션과 짧은 임시 홈에서 순차로 실행했다.

| 검증 | 결과 |
|---|---|
| AT-HHF-35·36 실제 게이트웨이 | 양쪽 `python -m gate.tests.gateway_delivery` 종료 0. 서로 다른 실제 적재 모듈과 같은 릴리스 링크를 단언한 뒤 기본·보조 홈을 강제 재탐색했다. 기존 어댑터가 유지됐고 기본·보조 턴과 답장이 각각 1건, 보조 자발 발신 1건, 재탐색 구간 지정 오류 0건이었다. 기존 인가·방 요청·중지 결과도 통과했다. 기준판 프로젝트 1건과 후보판 F7을 각각 관측했다. |
| 두 판 비교 | 첫 실행은 양쪽 통과 1,284건, 기준판만 실패한 Discord AT-HD-46 1건, F7 1건이었다. 같은 입력으로 비교 실행기의 동시 파일 수를 5에서 3으로 줄여 재실행했을 때 양쪽 통과 1,285건, F7 1건이었다. 두 실행 모두 종료 1은 F7에서만 났고 경고·다른 약속 미입증·격리 실패 0건이었다. 재비교에서 AT-HD-46 실패는 재현되지 않았다. |

비교 결과는 `comparison/compare.json`과 `comparison-repeat/compare.json`, 전체 전달 기록은 `gateway-{base,candidate}.log`다.

로그인 세션의 `bash scripts/test.sh`는 공개 시작점과 최종 통합 후보에서 각각 종료 0이었다. 시작점 Python 1,272건, 후보 1,275건, 양쪽 하위 단언 67건을 통과했다. 후보 최초 전체 실행은 AppKit의 AT89 삽입 행 애니메이션 단언에서 종료 1이었다(`full-first.log`). 해당 앱 코드·시험·실행 스크립트는 시작점과 같다. 같은 후보로 전체 재실행했을 때 AT89, 서명, 실물 게이트웨이, 앱 연동, 설정·다운로드 감시 및 최종 버튼 시험까지 통과했다. 최종 비교에서 후보만 실패한 항목은 0건이다. 로그는 `public-baseline.log`, `full.log`, `login-command.log`다.

증거 대조, 빈 임시 홈에서의 개인값 검사 및 `git diff --check`는 종료 0이었다.

## TASK-07e 공개 main 병합과 재검증

14회차 V-14(`568e8c5`)에 따라 통합 전 `c660d7d51203ac5a8df5416a18cea4e771df94d5` 위에 `git fetch github main`으로 확인한 `8c0cbe6c93290e1e84a5071bf88318a3a9e69caf`를 병합했다. `git merge --no-ff github/main`은 충돌 없이 `ed1aca1262024f618bbe211b095fc03c517b2f8a`를 만들었다. 병합 전 대비 STATE-RETRY의 앱 파일 6개만 변경됐으며, 병합한 `app/` 트리는 가져온 공개 main과 같다. `gate/` 변경이 0건이라 별도 게이트웨이·두 Hermes 판 비교는 TASK-07d 증거를 적용했다. 이번 실행의 증거는 `.build/hermes-follow/task07e/`에 있다.

병합본에서 TASK-07d와 같은 로그인 세션·짧은 임시 홈·PyYAML 사본으로 `bash scripts/test.sh`를 한 번 실행해 종료 0을 확인했다. Python 1,275건과 하위 단언 67건, STATE-RETRY 앱 시험 13건, 앱 통합과 최종 `RESULT_DONE_WIRE_PASS`가 통과했다. Python 쓰기 감시에서 보호 경로 쓰기 기록은 0건이었다. 전체 로그는 `full.log`, 종료와 감시 상태는 `login-command.log`다.

빈 임시 홈에서 개인값 검사와 `git diff --check`는 종료 0이다. 가져온 `github/main`을 통합 브랜치의 조상으로 확인했다.
