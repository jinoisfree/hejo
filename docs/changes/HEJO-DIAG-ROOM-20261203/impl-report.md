# HEJO-DIAG-ROOM 구현 보고

## TASK-01 · 등록 조건 진단

**보류(AC-05 멈춤 조건).** 기준 `9ba92feeff62ea2e906f3cef998c160545a66835`의 실행 원본과 현재 서버의 읽기 전용 자료를 대조했다. 고객 담당의 등록 블록 안 조건은 모두 참이다. 등록 블록이 호출하는 `PackContext.register_tool`에서 도구 묶음 설정에 따라 전달 조건이 거짓이다.

| 현재 서버에서 대조한 조건 | 고객 담당 | 업무 담당 | 근거 |
|---|---|---|---|
| 게이트웨이가 프로필을 제공함 | 참 | 참 | 런타임 상태의 활성 프로필 목록 |
| 고객·업무 역할 중 하나에 해당 | 참 | 참 | `team_registry.py:184`와 읽기 전용 명부 판정 |
| 진단 요청을 켬 | 참 | 참 | 플러그인 설정의 `diagnosis_request.enabled`, `__init__.py:1440` |
| 요청자 목록에 포함 | 참 | 참 | 역할 목록을 그대로 순회하는 `diagnosis_requests.py:65–69`, `__init__.py:1445` |
| 도구 묶음 필터가 적용됨 | 참 | 거짓 | `pack_selection.py:57–68`, `app_registry.py:171–180` |
| 도구 등록을 다음 단계로 전달할 조건을 충족함 | 거짓 | 참 | `pack_selection.py:45–51`, `diagnosis/pack.yaml:30–31` |

실제 설정·명부에서 위 조건의 참·거짓만 출력했다. 실제 금고는 열지 않았다. 등록 블록과 진단 요청 모듈, 역할·도구 묶음 판정에 쓰인 설치본 등 7개 파일이 기준 바이트와 일치했다. 도구 검색의 일치 항목 0개는 현상 기록으로 사용했다. 차단 근거는 도구 묶음 필터다.

임시 홈, 가짜 명부와 가짜 금고에서 기준의 등록 블록을 실제 `scoped_context`를 거쳐 실행했다. 두 역할 모두 유효한 가짜 hejo 방이 있고 Slack 방 값이 비어 있다. 고객 담당에 진단 묶음이 없을 때 미등록을 재현했다. 같은 가짜 고객 담당에 진단 묶음만 추가하면 등록됐고, 필터 없는 가짜 업무 담당은 등록됐다. 역할과 진단 요청 설정, 요청자 목록은 세 경우 모두 참이었다.

| 실행 | 종료 | 증거 |
|---|---:|---|
| 실제 설정·명부·런타임 상태 읽기 전용 대조 | 0 | `.build/diag-room/runtime-readonly.log` |
| 게이트웨이 파이썬으로 `.build/diag-room/reproduce-registration.py` 실행 | 0 | `.build/diag-room/cause.log`, 기준 미등록과 두 대조군 확인 |
| 실행 원본과 기준 파일 7개 `cmp` | 0 | `.build/diag-room/executed-source.log` |

증거 위치는 지정된 운영 작업본의 `.build/diag-room/`다. 등록 조건의 재현은 수준 2다. AC-05에 따라 설정에서 원인을 확인한 시점에 구현을 멈췄다. AC-01·02 문구 구현, 최종 수락 시험 작성, 후보 비교와 `airport-check`는 미실행이다. 운영 작업본에는 추적 파일 변경이나 후보 커밋이 없다. 계획 담당이 진단 묶음 설정을 변경할지 결정받고, 문구 보완을 이어갈 범위를 지정해야 한다.

### TASK-01 · 2판 안내 문구와 가짜 공항 검증

**구현과 자체 시험 완료(증거 수준 2).** 기준 `9ba92feeff62ea2e906f3cef998c160545a66835`에서 시작해 운영 작업본 `hermes-hejo-jino-diag-room-20261203`의 `da8381aa2c8e63e360538b9146d22275edb0baea`에 두 파일만 커밋했다.

- `diagnosis_requests.py`는 직원 홈의 `delivery.platform`이 hejo일 때 `request_channels(profile, 'hejo')`가 정한 한 곳을 안내한다. 제목은 기존 로컬 읽기 경로에서 얻을 수 없어 명부의 `team.name_of`를 써서 ‘직원 표시 이름의 기본 방’으로 표시한다. 목적지가 직원으로 직접 지정돼 있으면 그 직원의 표시 이름을 쓴다. 방 식별자를 안내에 넣지 않는다. 설명문에는 다른 방에서 진단 요청을 제안하지 말라는 안내를 넣었다. 방 밖이나 사장 원본 확인이 안 될 때는 동일한 표시 이름을 넣은 한국어 `ValueError`를 반환한다.
- `contracts.log`에서 Slack 설명문 원문과 직원별 변환 함수가 기준과 일치함을 확인했다. `request_channels`, `handle`, `night_batch`와 `authorize_request`의 거부 조건, 등록 원본 `team-kit/__init__.py`도 대조했다.
- 새 `test_diagnosis_hejo_room.py`는 AT-DR-01~05를 실행한다. AT-DR-05는 가짜 설정으로 두 플러그인의 실제 등록 함수를 실행했다. 고객 담당의 `team-kit` 묶음에 `diagnosis`를 더했을 때 `team_diagnosis_request`만 추가됐다. `diagnosis_*_read`는 0개였고 고객 담당의 다른 도구와 업무 담당의 등록 목록은 설정 전후 일치했다.

증거는 운영 작업본 `.build/diag-room/`에 있다. 게이트웨이 파이썬으로 진단 관련 시험 파일 33개를 기준과 후보에서 비교했다.

| 실행 | 종료 | 결과 | 로그 |
|---|---:|---|---|
| AT-DR-05 · 기준 등록 코드 | 0 | 설정 대조 1개 통과 | `at-dr-05-baseline.log` |
| AT-DR-01~05 · 후보 | 0 | 9개 통과 | `acceptance.log`, `candidate-team-kit.log` |
| `team-kit` · 기준과 새 수락 시험 | 1 | 962개 통과, 새 설명문·거부 문구 4개 기대 실패 | `baseline-team-kit.log` |
| `team-kit` · 후보 | 0 | 966개 통과 | `candidate-team-kit.log` |
| `team-delegation` · 기준 / 후보 | 1 / 1 | 각각 458개 통과. 설치 경로 전제 시험 1개 공통 실패 | `baseline-team-delegation.log`, `candidate-team-delegation.log` |
| `team-delegation` · 설치 경로 전제 보완 | 0 | 459개 통과. 해당 시험 실행 중에만 진단 루트를 작업본 설치 구조로 지정 | `delegation-installed-layout.log` |
| 기준 대비 실패 노드 비교 | 0 | 후보 신규 실패 0개 | `suite-comparison.log` |
| `./airport-check --snapshot` / 커밋 훅 | 0 / 0 | 경계·문서·목록 검사 통과 | `airport-check.log`, `commit.log` |

기존 시험 파일의 기대값은 모두 유지했다. 실제 설정과 실행 원본 배치, 재시작, 실제 도구 목록 확인은 TASK-02에 남아 있다.

## TASK-02 · 진단 요청 안내와 고객 담당 도구 서버 적용

**적용 성공(증거 수준 3).** 2026-12-03 10:33 KST에 후보 `da8381aa2c8e63e360538b9146d22275edb0baea`를 적용하고 승인된 게이트웨이 재시작을 한 번 실행했다. 복원은 사용하지 않았다.

- 적용 전 서비스 PID는 `19428`, 런타임 PID는 `19434`였고 처리 중인 작업은 0건이었다. 문 링크 6개는 모두 `4763b7238b6e-click-proof`였고, 실행 원본은 기준 `9ba92feeff62ea2e906f3cef998c160545a66835`와 같았다. 고객 담당 설정의 SHA-256 앞 16자리는 `3113b6860e1b0e18`이었다. 별도 서버 적용은 진행 중이지 않았다.
- 복원점은 `~/Library/Application Support/hejo-backups/diag-room-da8381aa/`의 `diagnosis_requests.py`와 `config.yaml`이다. 디렉터리 모드는 `0700`이며 두 백업의 파일 모드는 교체 전 원본과 같다. 실행 원본과 설정 교체 뒤에도 기존 모드·소유자·그룹을 유지했다.
- 고객 담당의 `plugins.entries.team-kit.settings.packs.enabled`에 기존 들여쓰기로 `- diagnosis` 한 줄을 추가했다. 적용 전후 바이트와 줄 단위 차이를 대조했다. 새 260행을 빼면 나머지 설정은 모두 일치한다. 실행 위치의 `test_diagnosis_hejo_room.py`와 `diagnosis_requests.py`는 후보 커밋의 바이트와 같다. 문 링크 6개와 설치 영수증도 적용 전후 일치했다.
- 서비스 PID는 `94274`, 런타임 PID는 `94284`로 바뀌었다. hejo·슬랙은 각각 6개 프로필에서 연결됐고, 시작 구간의 새 오류는 0줄이었다. 새 런타임 시작 뒤 생성된 바이트코드를 후보 소스의 컴파일 결과와 대조했다.
- 등록 확인은 설치된 두 플러그인과 적용 후 실제 역할·도구함 관련 설정을 읽어 임시 홈에서 재현했다. 명부의 표시 이름과 금고는 가짜 값으로 채웠다. 고객 담당에게 `team_diagnosis_request`가 등록되고 `diagnosis_*_read`는 0개였다. 고객·업무 담당 설명문에는 `#`와 `-world`가 없었다. 실행 중 레지스트리 덤프 대신 명세가 허용한 설정 재현을 사용했다. 실제 도구 호출이나 메시지를 만들지 않았다.

| 실행 | 종료 | 결과 | 운영 작업본 로그(`.build/diag-room/deploy/`) |
|---|---:|---|---|
| `bash run.sh --preflight` | 0 | 기준 파일·설정·PID·문 링크 일치, 작업 0건 | `preflight.log` |
| `bash run.sh` | 0 | 백업 및 적용, 설정 한 줄, 런타임 바이트코드 대조 | `apply.log`, `config-diff.log` |
| `hermes-plugin-store --check` | 0 | 플러그인 연결 11곳·코드 원본 2개 | `plugin-store-check.log` |
| `launchctl bootout` / `launchctl bootstrap` | 0 / 0 | 재시작 1회, 연결 12개·새 오류 0줄 | `gateway-stop.log`, `gateway-start.log`, `apply.log` |
| 적용 후 등록 재현 | 0 | 고객 담당 요청 도구 있음, 전용 읽기 도구 0개, 두 설명문 검사 통과 | `registry-replay.log` |

운영 적용본 SHA-256은 소스 `e610b6b6db651bf2af67d3fd958245a66abfbc01afe5c3de8bd20eec2fc1b3ef`, 설정 `dccfc6eead8109dc4dbf9205c5aa6eabf1925c9f876bdcaf1eaa7eee3dacac10`, 시험 `e1006ad876a90d68b8ddf1fdd2f692fdc0a20f4952690bd33d1b52e7a197a9ae`다. 운영 저장소 수집은 다음 자동 기록에서 확인한다.
