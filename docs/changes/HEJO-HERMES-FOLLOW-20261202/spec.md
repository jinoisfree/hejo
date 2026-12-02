# HEJO-HERMES-FOLLOW 명세

- 상태: 승인 대기(사용자 결정은 [brainstorm.md](brainstorm.md), 원칙은 [ADR-0002](../../decisions/ADR-0002-hermes-core-first.md))
- 기준: 공개 `github/main` `3546d2c793a6d51b4a495eacf5e406d88342e979`(hejo 0.2.16) · 기준판 Hermes `ebb026eef8`(운영) · 후보판 Hermes `v0.23.6`(`a6d60eda2aa6`)
- 위험도: 일반(공통 4절). 근거: 버튼 처리·그림 안전 검사의 import 경로와 시험을 바꾸며, 외부 계약(안내판 규격·앱 프레임·설정 키)은 바뀌지 않는다. 실패하면 버튼이나 그림 전송이 동작하지 않지만 되돌릴 수 있다.
- 필요한 증거 수준: 3(두 판 Hermes 실제 소스와 임시 `HERMES_HOME`·가짜 명부에서의 실행). 실물(4)은 범위 밖이다.

## 문제

운영 Hermes를 공식 안정판으로 올리려 할 때, hejo가 그 판에서도 그대로 동작하는지 판단할 방법이 없다. 이전 조사(2026-12-02, hejo `61ff565`)에서 공식판으로 돌린 hejo 문 시험은 120개 통과·10개 실패였다. 그러나 운영판과 비교하지 않아 어느 실패가 업데이트 때문인지 모른다. 실패 원인은 Hermes 정책을 단언하는 시험, Hermes 내부 객체를 직접 만지는 시험, 멈추는 전달 시험이 섞여 있다. 또 hejo 문은 공식판에서 옮겨진 Hermes 모듈 4개를 옛 주소로 부르고 있다. 지금은 공식판의 전달용 모듈 덕에 동작하지만, 그 모듈이 사라지면 버튼과 그림 전송이 깨진다.

## 목표

같은 hejo 커밋을 운영판과 후보판 Hermes에서 같은 조건으로 시험해 차이를 표로 얻는다. 후보판에서만 생기는 실패와 멈춤이 0이 되도록 hejo를 정리한다.

## 범위

- 안: `gate/`의 이동 모듈 주소 찾기, `gate/tests/`·`tests/acceptance/` 시험 정리, `scripts/`의 두 판 비교 도구.
- 밖: Hermes 본체, `~/.hermes` 운영 설정·재시작, team-kit(사용량 "없음" 기록 포함), 운영판 본체 수정 처분, 서버 문 줄로의 포팅·설치, 앱(`app/`) 변경, 실제 메시지 전송.

## 4가지 약속과 이 작업의 관계

| 약속 | hejo 쪽 책임 | 이 작업의 확인 |
|---|---|---|
| 허락된 사람만 들어온다 | 기기 출입증 검사(hejo 자체). Hermes 허용 사용자에는 `owner`를 YAML로 넘기기만 한다 | REQ-HHF-01 |
| 글이 맞는 직원에게 간다 | `source.profile`·`metadata.hermes_profile` 분배(ARCHITECTURE 4절) | REQ-HHF-04 약속 묶음 |
| 중지·완료 표시가 맞다 | 중지 범위, 진행 표시 정리, 결과 알림 판정 | REQ-HHF-04 약속 묶음 |
| 사용량이 주는 대로 적힌다 | 없음(team-kit 장부) | 범위 밖. tasks 후속 F1 |

## 요구와 수락 기준

### REQ-HHF-01 허용 사용자: Hermes 규칙에 맡긴다

hejo는 YAML `platforms.hejo.extra.allowed_users`를 Hermes의 YAML 다리(`apply_yaml_bridge`)에 넘기기만 하고, 값의 우선순위를 직접 정하지 않는다.

- **AC-01(정상, 두 판):** Given 환경에 `HEJO_ALLOWED_USERS`가 없고 YAML `allowed_users: [owner]`. When 설정을 적용한다. Then `apply_yaml_config`의 반환이 `{"allowed_users": ["owner"]}`다.
- **AC-02(경계, 두 판):** Given 환경 `HEJO_ALLOWED_USERS`에 다른 값이 있고 YAML에 `[owner]`가 있다. When hejo의 `apply_yaml_config`와, 같은 입력·같은 종류(`csv`)의 대조 변수에 대한 Hermes `apply_yaml_bridge`를 각각 실행한다. Then 두 환경 변수의 최종 값이 같은 규칙의 결과다(hejo 변수 값 == 대조 변수 값). 시험은 어느 쪽이 이기는지를 상수로 고정하지 않는다.
- **AC-03(정상, 두 판):** Given 가짜 홈, 유효한 기기 출입증, YAML `allowed_users: [owner]`. When 앱이 직원에게 글을 보낸다. Then Hermes가 그 글을 인가해 직원 턴이 실행되고 답장이 앱에 온다.
- **AC-04(실패, 두 판):** Given 출입증이 없거나 틀린 연결. When 글을 보낸다. Then 기존 hejo 동작대로 거부되고 직원 턴이 생기지 않는다(기존 시험 재사용 가능).

### REQ-HHF-02 이동한 Hermes 모듈은 새 주소를 먼저 쓴다

대상: 승인 버튼 처리, 질문 버튼 처리(선택·직접 입력 대기), 명령 확인 버튼 처리, 그림 주소 안전 검사.

- **AC-01(정상, 후보판):** Given 후보판 Hermes에서 옛 주소 4개(`tools.approval`, `tools.clarify_gateway`, `tools.slash_confirm`, `tools.url_safety`)를 import할 수 없게 막는다. When 승인·질문(선택과 "직접 입력")·명령 확인 버튼을 누르고, 안전한 그림 주소와 사설망으로 넘겨지는 그림 주소를 보낸다. Then 버튼이 Hermes의 대기 중인 승인·질문·확인을 해결하고, 안전한 그림은 첨부로, 사설망 대상은 기존과 같은 거부 처리로 끝난다.
- **AC-02(정상, 기준판):** Given 기준판 Hermes(새 주소 없음). When AC-01과 같은 행동. Then 같은 결과.
- **AC-03(구조):** 4개 모듈의 주소 결정은 `gate/` 안 한 곳에만 있다. `gate/`(시험 제외)에서 `from tools.approval`, `from tools.clarify_gateway`, `from tools.slash_confirm`, `from tools.url_safety`가 그 한 곳 밖에 0건이다.

### REQ-HHF-03 두 판 비교 도구

정비 격납고의 비교 도구는 같은 hejo 작업본을 두 Hermes 판에서 같은 조건으로 시험하고 결과를 분류한다.

- **AC-01(정상):** Given 기준판·후보판 Hermes 소스 폴더와 각 판의 Python. When 비교 도구를 실행한다. Then 출력 폴더에 시험별 결과표(`compare.json`, `compare.md`)가 생긴다. 각 시험은 두 판 각각 통과/실패/멈춤 중 하나이고, 분류는 `둘 다 통과`·`둘 다 실패`·`후보판만 실패`·`기준판만 실패`·`멈춤 있음` 중 하나다.
- **AC-02(고정 조건):** 두 실행은 hejo 커밋, 시험 목록, 임시 `HERMES_HOME`(실행마다 새로 만들고 끝나면 지움), 가짜 명부, 지운 환경 변수 목록(`HEJO_*`, `HERMES_HOME`, `HERMES_*` 중 시험이 쓰는 것), `PYTHONDONTWRITEBYTECODE=1`, `HERMES_DISABLE_LAZY_INSTALLS=1`이 같다. 결과표 머리에 두 판의 커밋, Python 버전, hejo 커밋을 적는다.
- **AC-03(멈춤):** 시험 파일 하나 또는 `gate.tests.gateway_delivery` 실행이 제한 시간(기본 600초, 인자로 바꿈)을 넘으면 그 프로세스를 끝내고 해당 시험을 `멈춤`으로 적는다. 비교 도구 자체는 끝난다.
- **AC-04(종료 코드):** 약속 묶음(REQ-HHF-04 표)에 `후보판만 실패` 또는 `멈춤 있음`이 하나라도 있으면 0이 아닌 값으로 끝난다. 없으면 0이다. 약속 묶음 밖의 `후보판만 실패`는 경고로 적는다.
- **AC-05(부작용 없음):** 실행 전후로 두 Hermes 소스 폴더와 `~/.hermes`에 쓰기가 없다(소스 폴더 파일 목록·해시 전후 동일). 임시 폴더는 끝나면 남지 않는다. 출력은 지정한 출력 폴더에만 쓴다.
- **AC-06(공개판):** 도구와 출력 형식에 개인값·절대 경로가 박혀 있지 않다(`scripts/scan_private.py` 통과). 경로는 모두 인자로 받는다.

### REQ-HHF-04 후보판 차이를 없앤다

- **AC-01(측정):** 정리 전 기준 공개 커밋 `3546d2c`에서 비교 도구를 한 번 돌려 결과표를 증거로 남긴다. 이것이 정리 전 실패 목록이다(이전 조사의 10건은 참고만 하고 다시 잰다).
- **AC-02(분류):** 정리 전 결과의 `후보판만 실패`·`멈춤 있음`·`둘 다 실패` 시험마다 원인을 아래 중 하나로 분류해 impl-report에 표로 적는다. 근거는 실패 출력과 두 판의 해당 Hermes 코드 위치다.
  - (가) Hermes 정책 변경을 hejo 시험이 단언함 → 시험을 hejo 계약으로 고친다(ADR-0002 2항)
  - (나) 시험이 Hermes 내부 객체·메서드를 직접 만짐 → 같은 hejo 동작을 공개 연결구(플러그인 계약, 어댑터 공개 메서드, 실제 게이트웨이 실행)로 확인하게 고친다
  - (다) hejo 제품 코드가 옮겨지거나 바뀐 Hermes 내부에 기댐 → REQ-HHF-02 범위면 고치고, 그 밖이면 **멈추고 보고**한다
  - (라) 시험 장치 문제(시간·포트·리스너 검사 등) → 장치를 고친다
- **AC-03(결과, 후보판):** 정리 뒤 커밋에서 약속 묶음과 전체 시험 모두 `후보판만 실패` 0건, `멈춤 있음` 0건이다.
- **AC-04(회귀 없음, 기준판):** 정리 뒤 커밋의 기준판 통과 집합이 정리 전 기준판 통과 집합을 포함한다. 이름이 바뀐 시험은 대응표로 잇는다. 지운 시험은 같은 동작을 확인하는 새 시험을 대응표에 적는다.
- **AC-05(시험 약화 금지):** 고친 시험마다 "무엇을 확인했나 → 지금 무엇을 확인하나"를 대응표에 적는다. hejo 동작 확인을 빼고 통과시키지 않는다. 기대값을 Hermes 정책 결과로 바꾸는 것은 (가) 분류일 때만이다.
- **AC-06(전달 시험):** `gate.tests.gateway_delivery`가 두 판에서 전달 단계까지 가서 끝나고, 출력의 `delivered`가 4다.

약속 묶음(시험 파일 단위, 이름은 기준 커밋 기준):

| 약속 | 시험 |
|---|---|
| 허락된 사람만 | `gate/tests/test_boundaries.py`의 `test_yaml_env_precedence`(REQ-HHF-01로 고침)·`test_unreadable_auth_store_fails_closed`, REQ-HHF-01 AC-03·04 시험 |
| 맞는 직원에게 | `gate/tests/gateway_delivery.py`, `gate/tests/test_delivery_parity.py` |
| 중지·완료 표시 | `gate/tests/test_progress.py`, `gate/tests/test_gateway_progress.py`, `gate/tests/test_result_done.py`, `gate/tests/test_threads.py`의 `test_at76_stop_reaches_real_busy_command_with_thread_scope` |
| 이동 모듈 | REQ-HHF-02 시험 |

### REQ-HHF-05 기존 검사 유지

- **AC-01:** 기준판 환경에서 `bash scripts/test.sh`가 통과한다(앱 시험 포함).
- **AC-02:** `scripts/scan_private.py`가 통과한다.
- **AC-03:** `schemas/`, `app/`, `install/`, `hub/`의 변경이 0이다.

## 실패 후 남는 상태

- 비교 도구가 중간에 끊겨도 두 Hermes 소스 폴더와 `~/.hermes`는 그대로다. 임시 폴더는 정리 처리(trap 등)로 지운다.
- 주소 찾기가 두 주소 모두 실패하면, 기존과 같이 import 오류가 버튼 처리 호출자에게 올라간다(새 오류 처리는 추가하지 않음).

## 따라가기 절차 (검증 뒤 `docs/spec/current/hermes-follow.md`로 반영)

1. 공식 안정판 발표 → 바로 올리지 않는다.
2. 후보판 소스를 `git archive <태그>`로 임시 폴더에 풀고, 그 판의 의존성으로 임시 Python 환경을 만든다(운영 `~/.hermes/installs`에는 설치하지 않음).
3. 비교 도구로 기준판(현재 운영 커밋)과 후보판을 비교한다.
4. 판정: 약속 묶음의 `후보판만 실패`·`멈춤`이 있으면 보류한다. 시험 장치 문제로 확인되면 시험을 고쳐 다시 비교한다. 원인 미상도 보류한다.
5. hejo 쪽 판정은 그 작업의 `verdict.md`에 적는다. 운영 업데이트(사장 승인, 직원 기록 백업, 올리기, 실물 확인, 관찰, 되돌리기)는 운영 저장소 작업 폴더에서 한다.
6. 운영판이 새 주소를 갖게 되면 REQ-HHF-02의 옛 주소 대체를 지운다.
