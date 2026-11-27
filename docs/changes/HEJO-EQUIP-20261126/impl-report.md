# HEJO-EQUIP TASK-01 구현 인계

## 적용 결과

명세 1판의 1단계를 운영에 적용했다. 기준 운영 소스는 `e9f3cbb5d11eda0881de2d3402344087e5e9f64f`였다. 명세의 실행본·미러 세 기준 SHA-256 및 변경할 선언 7개의 원본·작업 트리 일치를 착수 때 확인했다. 구현 후보는 `3e2c9f8c33707eb943d0f89c57cd5bc2c007cbc2`, 운영 저장소 `main` 커밋은 `0a2f933da9421f608f9fb86baf7ef1dc1bd90454`이다.

- 도구 창고의 12개 `pack.yaml`에서 카탈로그 전체를 만들도록 `generate_catalog()`를 바꿨다. 이전 카탈로그를 입력으로 읽는 방식과 선언 없는 항목 유지 동작을 제거했다.
- diagnosis, ego-browser, linked-work, native-tools, notes, notion, sns의 선언에 기존 카탈로그와 같은 순서로 `tools`를 넣었다. 생성 결과는 기존 카탈로그와 JSON 값 전체가 같다.
- AC-03은 기존 카탈로그의 `source_adapters`를 diagnosis 선언에 반영했다. `lib/hermes_facility/pack_selection.py:21,29`는 `requires.packs`를, 46행은 `tools`를 읽는다. 저장소의 카탈로그·팩 선언 소비자 검색에서 `requires.services`로 동작을 결정하는 곳은 없었다. `tests/test_pack_contracts.py:9,14`도 선언을 읽어 팩 의존성만 검사한다.
- `airport-check`는 실제 운영 경로와 커밋 스냅샷 각각의 카탈로그가 생성 출력과 같은지 검사한다. 근간 6절에 이 검사 한 줄을 추가했다.
- 새 자동 시험은 구현 후보의 `tests/test_pack_selection.py`에 있다. 운영 교체와 최종 수집은 승인된 실행본 9개로 한정해, 새 시험은 운영 미러 대신 작업 트리 커밋에 남겼다. 기존 생성기 대조 시험은 수정하지 않았다.

## 검증과 적용

증거는 `hermes-hejo-jino-equip-20261127` 작업 트리의 `.build/equip/`에 있다.

| 기준 | 실행 및 실제 결과 | 로그 |
|---|---|---|
| AT-EQ-01·관련 계약 | `pytest tests/test_pack_selection.py tests/test_pack_contracts.py tests/google_disconnect/test_native_workspace.py::test_catalog_is_generated_from_changed_pack_declarations` 종료 0, 8개 통과. 선언 없는 기존 항목을 제거하는 새 시험 포함 | `targeted.log` |
| AT-EQ-02·04 | 운영과 기준 JSON 전체 값 12개 및 보완한 도구 목록 7개 일치. 후보가 기존 도구·팩 선택 규칙을 바꾸지 않음 | `catalog-acceptance.log`, `verified-application.json` |
| AT-EQ-05 | 실제 `airport-check --snapshot`의 정상 사본 종료 0. 선언에서 도구 제거 및 카탈로그 단독 편집 사본은 각각 종료 1이며 카탈로그 검사만 실패 | `airport-equal.log`, `airport-manifest-drift.log`, `airport-catalog-drift.log` |
| AT-EQ-06 시험 묶음 | 동일 격리 환경의 `pytest tests` 기준·후보 모두 종료 1. 각각 5333·5334개 통과, 양쪽 모두 실패 74·오류 1·건너뜀 63. 실패·오류 노드 75개가 동일하며 비교 종료 0 | `baseline-team.log`, `candidate-team.log`, `full-node-delta.log` |
| AT-EQ-06 운영 등록 | 0700 보관 뒤 유휴 상태에서 9개를 임시 파일과 이름 바꾸기로 교체했다. PATH-NFC 방식의 새 프로세스 덤프 6개가 적용 전후 전체 JSON으로 동일하다. 게이트웨이 PID·시작 시각은 같으며 재시작 0회 | `operations.jsonl`, `before-registration.json`, `after-registration.json`, `verified-application.json` |
| 원본 수집과 커밋 | 기본 `./sync` 및 적용 전후 기본 `./airport-check` 종료 0. `git commit --only` 종료 0. 운영 커밋은 대상 미러 9개, `airport-check`, `docs/ARCHITECTURE.md`, 운영 기록 1개로 총 12개 | `sync.exit`, `airport-default-baseline.log`, `airport-default-applied.log`, `ops-commit.exit`, `verified-application.json` |

수집 직후의 확인 절차가 처음에는 plugin-store에 이번 경로만 변경된다고 잘못 가정해 종료 1이었다. 이번 파일 9개가 전부 수집됐고 다른 작업의 미러 2개가 추가로 모였음을 확인했다. 승인된 커밋 목록을 기준으로 후속 검사를 바로잡아 수집과 실행본 교체를 반복하지 않고 커밋했다. 다른 두 미러는 운영 작업 트리에 남겼다.

최종 카탈로그 SHA-256은 `1be55036d01ca11e6e49f230b1f262e40cc3e8987d5185cb81411f613c532521`, 생성기 SHA-256은 `a7bd241c35254fa0aab4c0eda4509c9cf9d380b9030d4a04204c8cf03d5c974f`, 검사기 SHA-256은 `369d70c8c16826b927f10d81195403aaa27a27f22e8e54d046d29c9adbd2cd3f`다. 실행본 9개 최종 해시와 검증 근거는 `verified-application.json`에 있다. 실제 등록 증거 수준은 3이다. 1단계 독립 검토와 그 뒤 단계는 남아 있다.

## TASK-02 · 2단계 착수 및 보류

작업 트리 `hermes-hejo-jino-equip2-20261127`의 기준은 운영 저장소 `9e208f776110865caaf5f8db860b20545a850ded`다. 적용 전에 설계와 수락 시험의 권한 판정이 충돌해 제품 코드와 운영 이관은 보류했다.

### 차단 근거

- `spec-stage2.md:26`의 AC-07은 옛 `roles` 키가 있는 항목의 출입증을 비우도록 한다. `tests/acceptance/HEJO-EQUIP.md:19`의 AT-EQ-07 (다)는 `roles`와 `access`가 함께 있을 때 `access`를 사용하도록 한다.
- 예를 들어 한 항목에 `roles: [personal]`과 `access: [work]`가 있으면, 명세대로는 `has_role(profile, 'work')`가 거짓이고 수락 시험대로는 참이다. 양쪽 모두 `airport-check`의 실패를 요구하지만, 검사 전이나 이후에 그 항목으로 도구 권한이 실제 열리는지가 달라진다.
- 검토 요청은 혼합 항목의 런타임 기대값을 한 가지로 확정하는 것이다. 폐쇄 기본값을 유지한다면 AT-EQ-07 (다)에 출입증 0을 명시한다. 반대 선택이라면 AC-07의 폐쇄 조건을 옛 키만 있는 경우로 좁히고 혼합 항목의 예외를 명시한다. 결정 이후 등록 경계와 검사를 함께 구현한다.

### 준비 결과

- 명세의 `team_registry.py`·`owner/team.yaml`·`owner/policy.yaml` 세 기준 SHA-256은 실행본과 작업 트리에서 모두 일치했다. 운영 저장소 plugin-store 미커밋 변경은 0이었다.
- `app_connect.py:418–426,448`은 기존 직원 dict에서 `apps`만 갱신하고 같은 명부 전체를 직렬화한다. 새 키 `access`는 그 경로에서 보존된다.
- V-1의 1단계 카탈로그 회귀 시험을 작업 트리의 `hermes/plugin-store/team-kit/tests/test_pack_selection.py`에 옮겼다. 5개 시험이 통과했다. 운영 실행본과 운영 main에는 아직 반영하지 않았다.
- AT-EQ-10 이관 전 탐침을 실제 활성 게이트웨이 환경과 실행본에서 새 프로세스로 실행했다. 직원 6개와 칸 질문 8개에 대해 7개 질의, 기본 담당, 앱 등록 결과를 9개 구획으로 기록했다. 개인별 응답 원문 대신 비교용 HMAC만 보관한다. 같은 명부와 실행본 해시가 유지되면 후속 실행에서 이 기준을 다시 쓸 수 있다.

| 검증 | 실제 결과 | 증거 |
|---|---|---|
| 기준 해시 읽기 전용 대조 | 종료 0, 실행본과 작업 트리 3개 일치 | `.build/equip2/pinned-inputs.json` |
| 활성 Python 환경 재확인 및 `registry-probe.py before` | 종료 0, AT-EQ-10 이관 전 기준 생성. 이관 후 대조는 미실행 | `.build/equip2/registry-before.json`, `registry-before.exit` |
| 격리 `pytest tests/test_pack_selection.py` | 종료 0, 5개 통과 | `.build/equip2/stage1-v1.log`, `stage1-v1.exit` |
| 작업 트리 `git diff --check` | 종료 0 | 변경 파일은 V-1 시험 1개 |

운영 명부·지시서, 조립기, 등록 필터와 게이트웨이는 초기 상태다. 재시작·수집·운영 커밋은 미실행이다. AT-EQ-07 판정 정합화 뒤 V-1 변경과 이관 전 기준을 이어 쓴다.
