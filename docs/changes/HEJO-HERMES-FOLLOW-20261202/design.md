# HEJO-HERMES-FOLLOW 설계

- 상태: 승인 대기, 2판(계획 검증 1회차 반영) · 기준 공개 커밋 `3546d2c793a6d51b4a495eacf5e406d88342e979` · 명세 [spec.md](spec.md) · 원칙 [ADR-0002](../../decisions/ADR-0002-hermes-core-first.md)

## 1. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 이동 모듈 주소 결정 | 공항 시설·탑승교 | `gate/` 안 한 파일(이름은 구현 담당이 정함, 예: `gate/hermes_modules.py`) | 개발 | 운영판이 새 주소를 가지면 옛 주소 대체 철거 |
| 비교 도구 | 정비 격납고 | `scripts/`(예: `scripts/hermes_compare.py`) | 개발 | 갱신 때 교체 |
| 약속 묶음 목록 | 정비 격납고 | 비교 도구 안 한 곳(명세 REQ-HHF-04 표가 기대값 원본) | 개발 | 시험 이름이 바뀌면 함께 |
| 비교 결과 | 작업 증거 | 실행한 worktree `.build/hermes-follow/`(추적 안 함) | 구현·검증 | 판정 뒤 정리 |

점검표 답: (1) 새 칸 없음. 두 번째 원본 없음(약속 묶음의 원본은 명세 표, 도구는 사본이 아니라 집행). (2) 사장 칸 쓰기 없음. (3) 갱신 때 시설·격납고와 함께 교체되고, 제거 때 남는 것 없음. (4) 경로·커밋은 모두 인자, 개인값 없음. (5) 다른 공항에서도 인자만 바꿔 같은 방식으로 동작.

## 2. 자료·호출 흐름

- **버튼·그림:** `gate/buttons.py`의 `resolve()`와 `gate/adapter.py`의 질문·그림 경로가, 직접 `tools.*`를 import하지 않고 주소 결정 함수에 "새 주소, 옛 주소"를 넘겨 모듈을 받는다. 결정 함수는 새 주소를 먼저 import한다. `ModuleNotFoundError`의 `name`이 **새 주소 자신이거나 그 상위 패키지**(점 경계로 앞부분이 같음: `name == 새주소` 또는 `새주소.startswith(name + ".")`)일 때만 옛 주소를 쓴다. 그 밖의 import 오류(새 모듈 내부 의존성 부재 등)는 그대로 올린다. 이렇게 하면 진짜 고장이 옛 주소 사용으로 가려지지 않는다. [확인] 운영판 `ebb026eef8`에는 `approval` 패키지가 없고(`name == "approval"`), `utils`는 패키지가 아닌 `utils.py` 모듈이다(`import utils.url_safety`가 `name == "utils.url_safety"`로 실패). 두 경우 모두 위 규칙으로 옛 주소를 쓴다.
- **대응표:** `approval.gate`←`tools.approval`, `approval.clarify_gateway`←`tools.clarify_gateway`, `approval.slash_confirm`←`tools.slash_confirm`, `utils.url_safety`←`tools.url_safety`. 함수 이름은 두 판이 같다([확인] v0.23.6 `gateway/platforms/base.py:487,650,2815`, `gateway/relay/prompt_resolvers.py:78`, `agent/managed_worker.py:267`).
- **허용 사용자:** 흐름은 바뀌지 않는다. `gate/__init__.py`의 `apply_yaml_config`는 지금처럼 `apply_yaml_bridge`에 넘긴다. 바뀌는 것은 시험이 단언하는 내용뿐이다.
- **비교 도구:** 인자로 두 판의 (Hermes 소스 폴더, Python)과 출력 폴더, 제한 시간을 받는다 → 판마다 새 임시 `HERMES_HOME`과 정리된 환경으로 `pytest`를 시험 파일 단위로 실행(결과는 JUnit XML 등 기계 판독)하고, `python -m gate.tests.gateway_delivery`를 실행 → 시험별로 두 판 결과를 합쳐 분류 → `compare.json`·`compare.md` 작성 → 약속 묶음 판정으로 종료 코드 결정(약속 시험이 후보판에서 `통과`로 관측될 때만 0. 실패·멈춤·관측 못함은 보류). 자식 프로세스는 `HOME`·`HERMES_HOME`을 임시 폴더로 두고, 시험 프로세스에만 적용되는 쓰기 감시(audit hook)를 켜서 실제 Hermes 홈과 두 소스 폴더로의 쓰기 시도를 기록한다. Hermes 소스는 `PYTHONPATH`로만 쓰고 그 폴더에 쓰지 않는다(`PYTHONDONTWRITEBYTECODE=1`, pytest `-p no:cacheprovider`).

## 3. 유지할 계약

- 안내판 규격(`schemas/`), 앱 프레임, 버튼 메타데이터 형식(`native_metadata`), 설정 키(`platforms.hejo.extra.allowed_users`, `HEJO_ALLOWED_USERS`), 플러그인 등록 인자(`gate/__init__.py` `register`).
- `scripts/test.sh`의 기존 실행 내용(비교 도구는 별도 명령이고 test.sh에 넣지 않는다. 후보판 Python이 없는 환경에서도 test.sh는 그대로 돈다).

## 4. 기존 경로 판정

| 경로 | 판정 | 내용 |
|---|---|---|
| `gate/buttons.py`·`gate/adapter.py`의 `from tools.*` 5곳 | 교체 | 주소 결정 함수 호출로 바꾼다. 같은 변경에서 직접 import를 지운다 |
| 옛 주소 대체 | 임시 공존 | 권위 경로 = 새 주소. 대상 = 새 주소 모듈이 없는 Hermes(현재 운영판). 중복 부작용 없음(한 번에 한 모듈만 import). 종료 조건 = 운영 Hermes가 새 주소를 가진 판으로 올라간 뒤 다음 hejo 갱신에서 철거(tasks 후속 F5) |
| `test_yaml_env_precedence` | 교체 | 환경 값 유지 단언을 지우고 REQ-HHF-01 AC-01·02로 바꾼다 |
| (나)·(라)로 분류된 시험 | 교체 | 같은 hejo 동작을 공개 연결구로 확인. 대응표 필수 |
| `gate.tests.gateway_delivery` 리스너 검사 | 유지 또는 교체 | 원인 확인 뒤 결정. "기본 프로필만 포트를 연다"(ARCHITECTURE 4절) 확인은 유지해야 한다 |

## 5. 변경 성격

동작 보존 리팩토링(제품 코드)과 시험 정리. 비교 방법: 기준판에서 정리 전·후 통과 집합 비교(REQ-HHF-04 AC-04), 후보판에서 차이 0(AC-03).

## 6. 대안

| 대안 | 판단 |
|---|---|
| 호출 지점마다 try/except로 두 주소 시도 | 기각: 5곳에 흩어져 철거가 어렵고 고장 가림 규칙이 지점마다 달라질 수 있음 |
| 공식판 전달용 모듈(shim)에 계속 기대기 | 기각: 생성된 임시 모듈이라 언젠가 사라짐. 그때 버튼이 한꺼번에 깨짐 |
| Hermes 쪽 모듈을 hejo로 복사 | 기각: 두 번째 원본, 본체 우선 원칙 위반 |
| 운영판만 지원(후보판 무시) | 기각: 목적에 어긋남 |
| 비교 도구 대신 문서 절차만 | 기각: 매번 같은 조건을 사람이 맞추기 어렵고 멈춤 처리가 없음 |

## 7. 위험과 되돌리기

- 위험도 일반. 실패하면 버튼·그림 경로가 import 오류를 낸다. 두 판의 수락 시험(REQ-HHF-02 AC-01·02)으로 막는다.
- 되돌리기: 이 작업 커밋을 되돌리면 이전 동작이다. 운영 설치는 이 작업 밖이므로 운영 되돌리기 계획은 필요 없다.
