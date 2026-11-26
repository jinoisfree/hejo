# HEJO-REF-PHOTO 구현 인계

설계는 [handoff.md](handoff.md)와 [spec.md](spec.md) 2판이다. 위험도는 고위험이며 이번 인계에 필요한 증거 수준은 2다. 계획 검증 2회차 승인 이후 TASK-01~04를 받았다. 운영 적용과 실물 관측은 TASK-05 별도 인계다.

## 진행과 범위

- 공개 문 기준 `018036c`, 운영 문 기준 `d0336c8`, team-kit 기준 `24773f6`에서 각각 작업 트리를 만들었다. 실행본 여섯 파일과 기준본 SHA-256이 인계서와 일치했다.
- 공개 및 운영 문은 사장 글의 기존 권한 검증을 마친 뒤 기록장 `_meta.files`의 `path`, `mime`, `name`만 등록 순서로 돌려준다. 첨부 없는 글은 빈 목록이다.
- TASK-04 등록은 보류다. `hermes_facility/pack_selection.py`의 `PackContext.register_tool`은 `hermes_packs/catalog.json`의 도구 목록으로 팩을 찾는다. 승인 범위의 `cctv/pack.yaml`에는 반영해도 카탈로그는 그대로다. cctv 팩을 끈 가짜 등록 대역에서 기존 `cctv_reference`와 `cctv_now`는 걸러지고 미등록 이름 `cctv_zoom`만 통과했다. `generate_catalog()`도 현재 cctv 선언을 갱신하지 않는다. 근거는 team-kit 작업 트리의 `.build/ref-photo/pack-ownership-probe.log`다.
- 검토 요청: 기존 팩 카탈로그의 cctv 도구 원소를 반영하는 방식을 확정하고, 명세 AC-16 및 5.5와 TASK-05 적용·백업·복원 목록에 해당 기존 파일을 명시한다. 팩 선택 규칙을 호스트에 별도로 두면 기존 책임을 중복한다.

## 구현과 변경본

- TASK-01 공개 문 `hejo-ref-photo-public-20261126`의 `a05c456040f0f2471782e9a2e875c12298069e1e`. `gate/adapter.py`, `gate/tests/test_owner_query.py`, `gate/tests/test_owner_query_attachments.py`.
- TASK-02 운영 문 `hejo-ref-photo-ops-20261126`의 `8f6315c2659521ac7231355c91626ec0ff17e19e`. 공개 문 변경과 안정 patch ID가 같다.
- TASK-03 운영 문 통합 시험은 같은 작업 트리의 `f7fdc1a6a43e04a34dc90385fe3193427d393414`. `gate/tests/test_reference_photo_integration.py`는 실제 문으로 방 글과 첨부를 기록하고, 게이트웨이 세션 및 team-kit의 현재 턴 결합을 거쳐 원본과 복사본 바이트를 비교한다.
- TASK-03 team-kit `hermes-hejo-jino-ref-photo-20261126`의 `6a933f478812cd485371466391128f27939eb183`. `learning.hejo_source`가 문에서 증명한 이미지 경로를 `media`로 넘긴다. `reference.Authority`의 출처가 hejo이고 고른 경로가 그 목록에 있으면 `reference._image`에서 공용 창고 파일을 검사한다. 일반 파일, 심볼릭 링크가 없는 실제 경로, 허용 확장자, 10 MiB 이하가 모두 필요하다. 본문 표시 경로와 Slack의 기존 보관함 검사를 유지한다. 추가 시험은 사진 선택, 인용·방·사장 권한, 파일 유효성, 구버전 문의 결과와 기존 Slack 결과를 다룬다.
- TASK-04 세 실행 파일의 SHA-256을 다시 확인했다. 등록 계약 불일치로 확대 모듈 및 등록을 구현하기 전에 멈췄다. 원본 좌표 잘라내기의 가짜 PNG 예비 검사는 기존 `vision.crop`이 요청한 크기와 위치의 픽셀을 돌려줌을 확인했다.

## TASK-05 파일 목록

문 후보는 운영 문 커밋 `8f6315c2659521ac7231355c91626ec0ff17e19e`와 뒤의 통합 시험 커밋이다. team-kit 파일은 `hermes/plugin-store/team-kit/` 기준이다. 적용본과 롤백 대상의 최종 해시는 TASK-04 검토 승인 후 확정한다.

| 구분 | 파일 | 상태 |
|---|---|---|
| 기존 | `lib/hermes_team_services/learning.py` | TASK-03 후보 |
| 기존 | `lib/hermes_packs/cctv/reference.py` | TASK-03 후보 |
| 기존 | `__init__.py` | TASK-04 등록 보류 |
| 기존 | `lib/hermes_packs/cctv/pack.yaml` | TASK-04 선언 갱신 보류 |
| 기존 | `lib/hermes_packs/cctv/README.md` | TASK-04 도구 설명 보류 |
| 기존 | `lib/hermes_packs/catalog.json` | 설계 변경 승인 필요. 기존 등록 경계 적용과 롤백에 필요 |
| NEW_FILES | `tests/test_learning_hejo_media.py` | TASK-03 후보 |
| NEW_FILES | `lib/hermes_packs/cctv/tests/test_hejo_reference_photo.py` | TASK-03 후보 |
| NEW_FILES | `lib/hermes_packs/cctv/zoom.py` | TASK-04 모듈 예정 경로 |
| NEW_FILES | `lib/hermes_packs/cctv/tests/test_zoom.py` | TASK-04 시험 예정 경로 |

## 자체 검증

각 작업 트리의 `.build/ref-photo/`가 로그 기준이다. 문 시험은 게이트웨이 Python, 기존 로컬 시험 의존성과 고정 Sparkle 사본을 사용했다. team-kit과 통합 시험은 임시 홈, 가짜 명부와 가짜 사진을 사용했다.

| 변경본 | 명령 및 실제 결과 | 로그 |
|---|---|---|
| 공개 문 | `bash scripts/test.sh` 종료 1. Python 596개와 게이트웨이 전달, 앱 단위·연동 시험 통과. 이어서 실행되는 소유자 프로필 시험의 임시 경로가 앞 pytest 정리 때 삭제됨 | `task01-complete.log` |
| 공개 문 | `bash app/Tests/OwnerProfileTransport.sh` 종료 0, 임시 경로 교체 후 4개 통과 | `task01-owner-transport.log` |
| 공개 문 | `bash .build/ref-photo/run-wait-jitter.sh` 종료 1. 기존 앱 가짜 입력 하네스의 사이드바 이동 4건. 공개 문 변경은 앱 시험 실행 파일과 입력을 바꾸지 않는다. 추적 분석기 단위 시험과 추적 끄기 하위 시험은 각각 종료 0 | `task01-wait-jitter.log`, `task01-wait-jitter-analyzer.log`, `task01-wait-jitter-no-trace.log` |
| 공개 문 | `scan_private.py` 종료 0. 방 수신자 검사를 지운 복사본의 첨부 조회 시험은 기대한 종료 1 | `task01-scan.log`, `task01-authority-mutation.log` |
| 운영 문 | `bash scripts/test.sh` 종료 1. Python 833개 통과와 Google 연결·배포 시험 7개 실패. 연쇄 실행은 Python 단계에서 멈춰 앱 단계 미실행 | `task02-suite.log` |
| 운영 문 실패 재시험 | 전체 실행 실패 노드 7개를 기준 `d0336c8`과 후보에서 재실행했다. 양쪽 종료 1, 같은 6개 실패와 1개 통과. 전체 실행에서만 실패한 expiry 변이의 원인은 미확정 | `task02-base-failures-final.log`, `task02-candidate-failures.log` |
| 운영 문 게이트웨이 | `python -m gate.tests.gateway_delivery` 단독 실행 종료 0, 공식 전달 시험 통과 | `task02-gateway.log` |
| 운영 문 | `pytest gate/tests/test_owner_query.py gate/tests/test_owner_query_attachments.py` 종료 0, 5개 통과. `scan_private.py` 종료 0 | `task02-target.log`, `task02-scan.log` |
| 운영 문 통합 | `pytest gate/tests/test_reference_photo_integration.py` 종료 0, 1개 통과. 기준 team-kit은 종료 1과 `CCTV_REFERENCE_IMAGE_REQUIRED`, 후보 라이브러리 변수가 없는 실행은 종료 0과 1개 스킵. `scan_private.py` 종료 0 | `task03-integration.log`, `task03-integration-base-final.log`, `task03-integration-no-kit.log`, `task03-integration-scan.log` |
| team-kit 새 시험 | `pytest tests/test_learning_hejo_media.py lib/hermes_packs/cctv/tests/test_hejo_reference_photo.py` 종료 0, 14개 통과. 입증된 첨부 목록 조건을 지운 사본의 위조 경로 시험은 기대한 종료 1 | `task03-new.log`, `task03-provenance-mutation.log` |
| team-kit 전체 | `pytest tests` 기준·후보 모두 종료 1. 기준 5329개 통과, 후보 5332개 통과. 각각 실패 74개·오류 1개·건너뜀 63개. 실패·오류 노드 집합 동일 | `task03-baseline-team.log`, `task03-candidate-team.log`, `task03-node-delta.log` |
| CCTV 전체·보존 계약 | `pytest lib/hermes_packs/cctv/tests` 기준·후보 모두 종료 0, 577 → 588개 통과. `test_learning*.py`의 기존 파일들과 `test_hejo_session_proof.py`, `test_cctv.py`는 기준·후보 모두 종료 0, 515개 통과·2개 스킵 | `task03-{baseline,candidate}-{cctv,contract}.log` |
| team-kit 정적 검사 | 가짜 홈의 `./airport-check --fast` 기준·후보 종료 0. 커밋 훅의 인덱스 사본 검사도 종료 0. 훅은 경계 검사 입력으로 인덱스 사본의 금고를 읽었으며 값은 출력하지 않았다 | `task03-{baseline,candidate}-airport.log`, 커밋 출력 |
| TASK-04 사전 근거 | 분리된 가짜 팩 컨텍스트의 등록 전달과 기존 crop을 가짜 PNG에서 검사했다. 실제 확대 도구 검증 AT-RP-18~26은 미실행 | `task04-input-hashes.log`, `pack-ownership-probe.log`, `crop-coordinate-probe.log` |

이번 결과는 사진 저장의 가짜 홈 통합 증거 수준 2다. 확대 도구 등록 검토, 운영 적용, 롤백 연습, 실물 저장·확대 관측은 남아 있다. TASK-05에서 RP-04를 반영해 같은 턴의 마지막 사용자 표시 답을 사용한다. 이 작업의 커밋은 지정한 작업 트리에 있고 푸시 대상은 아직 확정하지 않았다.

## TASK-04 후속 구현 · 명세 3판

앞 절의 TASK-04 보류 상태와 예정 목록은 이 후속 기록으로 갱신한다. team-kit 작업 트리 `hermes-hejo-jino-ref-photo-20261126`에 `f94048324427b8f75a1c547f75cbfa50fe55c294`을 커밋했다. 기반은 TASK-03 `6a933f478812cd485371466391128f27939eb183`이다.

- `cctv_zoom`은 기존 `reference.Authority`로 대화 권한을 확인한다. 첨부와 최근 확인 캡처는 저장 도구와 같은 선별 함수를 쓰고, 참고 사진 ID는 기존 원자적 장부를 읽기 전용으로 조회한다. 수집 전용 `비`·`비아님` 참고 사진은 기존 판독 제외 규칙을 적용했다.
- `vision.crop`과 `vision.model_caller`로 한 장을 판독한다. 질문 원문을 모델에 전달하고, 답은 최대 1500자로 반환한다. 영역을 생략하면 원본 전체를 판독한다. 자르기 앞에서 비율 및 최소 픽셀 크기를 확인한다. 반올림으로 사진 밖으로 한 픽셀 넘는 경우 시작 좌표를 안쪽으로 보정한다. 성공·실패 후 임시 사진과 상태 변화가 없다.
- `_register_cctv`에서 기존 도구 다음에 등록한다. 선언과 카탈로그의 순서는 둘 다 `[cctv_reference, cctv_now, cctv_zoom]`이다. 변경은 기존 팩 필터를 통과하며 `generate_catalog()`, 팩 선택 구현, 배경 판독 코드에 변경이 없다.

### TASK-04 자체 시험

로그는 team-kit 작업 트리의 `.build/ref-photo/` 기준이다. 모델은 대역으로 실행했고, 사진 자르기는 실제 `vision.crop`을 가짜 PNG에 실행해 원본 픽셀과 비교했다.

| 명령 또는 검사 | 실제 결과 | 로그 |
|---|---|---|
| 착수 SHA-256 대조 | 실행본과 작업 트리 기준본 4개가 인계서와 일치, 종료 0 | `task04-v3-input-hashes.log` |
| `pytest lib/hermes_packs/cctv/tests/test_zoom.py` | AT-RP-18~25와 AT-RP-26 (가)(나) 포함 36개 통과, 종료 0. 실제 `PackContext`의 팩 켬에서 CCTV 도구 3개, 팩 끔에서 0개 | `task04-acceptance-final.log` |
| `pytest lib/hermes_packs/cctv/tests` | 624개 통과, 종료 0 | `task04-cctv-final.log` |
| `pytest tests` | 종료 1, 5332개 통과·74개 실패·오류 1개·63개 스킵. `24773f6` 및 TASK-03과 실패·오류 노드 집합 일치. `compare-task04.py` 종료 0 | `task04-team-final.log`, `task04-node-delta.log` |
| 카탈로그에서 확대 이름만 제거한 사본의 팩 끔 시험 | 확대 도구가 등록되어 해당 단언이 기대대로 실패, pytest 종료 1 | `task04-catalog-mutation.log` |
| 가짜 홈 `./airport-check --fast`, staged 사본 `./airport-check --snapshot`, `git diff --check` | 모두 종료 0. 커밋 한 번에만 같은 staged 사본 검사를 실행하는 임시 훅을 지정했다. 실제 명부·금고 대신 가짜 입력을 넣었다. 검사한 트리와 커밋 트리가 일치한다 | `task04-airport.log`, `task04-commit.log`, `task04-verified-tree.txt` |
| `python3 .build/ref-photo/rollout-hashes.py` | 종료 0. 기존 team-kit 파일 6개의 실행본 일치, 새 파일 4개의 실행본 부재, 커밋의 변경 파일 전체와 후보 해시 확인 | `task04-rollout-sha256.json` |

TASK-04 가짜 홈 증거는 수준 2다. AT-RP-26 (다) 운영 등록 덤프, 적용·롤백 연습, 실물 관측은 TASK-05에 남아 있다.

### TASK-05 최종 후보 파일 SHA-256

team-kit 기준 경로는 `hermes/plugin-store/team-kit/`다. 후보는 `f94048324427b8f75a1c547f75cbfa50fe55c294`의 Git blob이다. 적용 직전에 기존 파일과 신규 파일 부재를 다시 확인한다.

| 구분 | 파일 | 적용 전 SHA-256 | 후보 SHA-256 |
|---|---|---|---|
| 기존 | `__init__.py` | `4ca0e6a3c0fe80a23e97daa9b777fc5097d44bd0039f5a3242b92b2d93c63c63` | `2c3e2ed478a4ebd97edd38ab337b1d275ff74eff3737c73ad822c919bf364ba2` |
| 기존 | `lib/hermes_team_services/learning.py` | `c031a239be7045101fa2ab7d4680c1992fdfe1d3ab3afde9854e04614d126848` | `b2f96493f396d8ca8a11c62ec1c576ef11691e3779780b65fc2ca7089a356b90` |
| 기존 | `lib/hermes_packs/cctv/reference.py` | `a9c008b5948182ea20ce07f8a9bbe17349ebf6392a9b724951bd312fa921c235` | `9d5eb6fc64e98d9ed9c25866dd925347264a4b49a5a2e19da8eeb64459de0927` |
| 기존 | `lib/hermes_packs/cctv/pack.yaml` | `703925826b15a5ac6be8eb64011dae278875e5d81bfbddace320e4d7ae65ff2f` | `73e3c2b5348acea416a857b9878c6dd3d290c446fdc860ba1458b78e1114f584` |
| 기존 | `lib/hermes_packs/cctv/README.md` | `4458893adcdeb942ab4372692b9fad914d60324e1339058fe9e1a87b6e03b6db` | `ca4f211febf23500e301d33036365de2b27d19309c7bc66874ab4e104891730e` |
| 기존 | `lib/hermes_packs/catalog.json` | `cfb1a1f7bf3e20b5ecb6deff4fb4424801d18670ce935974971d11e03ae15f71` | `723087d9f2fe57ff2c4e26149037b205aeb6917d4921e12d1549b26d4f0d6c60` |
| NEW_FILES | `tests/test_learning_hejo_media.py` | 없음 | `d1b273fc0504449e0a7688923bc2c5f3d32a51d473182818938f93c40c7c0847` |
| NEW_FILES | `lib/hermes_packs/cctv/tests/test_hejo_reference_photo.py` | 없음 | `1067809ca647bb43848d45a51eff0f369dae8f4a4f8d3d9ca28e0d5fd263d5af` |
| NEW_FILES | `lib/hermes_packs/cctv/zoom.py` | 없음 | `4234d358842873068394860c6a7a971f2a075768a37f343777e0877243c2f0b6` |
| NEW_FILES | `lib/hermes_packs/cctv/tests/test_zoom.py` | 없음 | `c9fb88456a5dc28d152267d8a058864d3dbbd622979ff93ec3a82c4c44bfe03d` |

운영 문 후보는 `f7fdc1a6a43e04a34dc90385fe3193427d393414`이다. 아래 값은 소스 후보 해시다. 운영 릴리스 생성과 링크 전환은 TASK-05에서 수행한다.

| 파일 | 후보 SHA-256 |
|---|---|
| `gate/adapter.py` | `e14e368686b3c3173c65aacda3481aa94d19192d65497d147db929804a9817d1` |
| `gate/tests/test_owner_query.py` | `d8c5d9903a889d7fe02d7bbda40b9dc91478897d4faf8ef443101bb37179ca4c` |
| `gate/tests/test_owner_query_attachments.py` | `502a310993fbb982c1101a6a378f5c667827b4e27f7db689ec97e0ab2c3134ee` |
| `gate/tests/test_reference_photo_integration.py` | `3a213030b43f187157bc50c55476abb354bd685591b92fe44fa442340f0cc914` |

## TASK-05 운영 적용 착수 점검 · 2026-11-26

사용자가 승인한 `handoff-task05.md`의 후보를 확인했다. 운영 문은 `f7fdc1a6a43e04a34dc90385fe3193427d393414`, team-kit은 `f94048324427b8f75a1c547f75cbfa50fe55c294`다. 단계 (1)의 읽기 점검과 단계 (2)의 임시 사본 롤백 연습을 실행했다. 운영 변경은 단계 (3) 전에 보류했다.

- 착수 조건 중 런타임: 진행 중 턴 0, 진행 작업 없음, 게이트웨이 시작 뒤 22877초. 문 링크 및 RELEASE는 승인된 이전 릴리스였다. team-kit 적용 전 파일 6개와 후보 10개, 운영 문 후보 4개의 SHA-256이 표와 일치했고 NEW_FILES 4개는 실행본에 각각 없었다.
- 중단 조건: 운영 저장소의 변경 대상 밖에 이미 추적 파일 7개의 미커밋 변경이 있었다. team-kit 경로의 저장소 변경은 0개였다. 운영 저장소 `AGENTS.md` 149행은 재시작 전에 다른 작업의 미커밋 변경이 없는지 확인하도록 한다. 기본 `./sync`는 `hermes`·`launchd`·`local-bin`을 삭제한 뒤 다시 수집하므로, 이번 AC-16 범위 밖 변경의 보존을 보장할 수 없다. `git commit --only`는 커밋의 경로는 제한하지만 그보다 앞선 수집의 덮어쓰기를 막지 못한다.
- 수집 대안 확인: 현재 `./sync --code-plan`의 입력은 확장자가 `.py`, `.json`, `.yaml`인 파일이고 양쪽에 기존 일반 파일이 있어야 한다. 이번 `cctv/README.md`와 신규 파일 4개는 해당 실행 경로로 수집할 수 없다. 기본 `./airport-check`와 기본 커밋 훅의 검사기는 금고를 입력으로 사용하므로, 승인된 보호 파일 범위 안에서 실행할 검사 방식도 재인계에 명시해야 한다.
- 검토 요청: 범위 밖 변경을 보존하면서 기존 6개와 신규 4개를 수집할 구체적인 경로를 정한다. 범위 제한 수집을 기존 코드 변경 없이 대체하도록 인계서를 갱신하거나, 별도 작업에서 수집 도구를 보완하고 검증한다. 재개 직전에 유휴·300초·해시·링크를 다시 확인한다.

| 검증 | 실제 결과 | 증거 |
|---|---|---|
| 읽기 전용 Python 착수 대조 및 운영 저장소 `git status --porcelain=v1` | 종료 0. 운영 후보 해시와 초기 릴리스 일치. 범위 밖 추적 변경 7개 관측 | `.build/ref-photo/task05/preflight-readonly.json` |
| `python3 .build/ref-photo/task05/rollback-rehearsal.py` | 종료 0. 0700 임시 사본에서 기존 6개 파일의 해시와 모드, 이전 문 링크와 RELEASE 해시 복원. 새 파일·캐시 각 4개 삭제 확인. 임시 사본 삭제 완료 | `.build/ref-photo/task05/rollback-rehearsal.json` |
| 읽기 전용 최종 상태 확인 | 종료 0. 실행본 6개 기존 해시 일치, 새 파일 4개 부재, 이전 문 릴리스 유지, 새 공용 릴리스 부재 | `.build/ref-photo/task05/final-readonly.json` |

AT-RP-28은 임시 사본 증거 수준 2다. 운영 보관·덤프, 서비스 내림과 올림, 운영 전환, 수집·검사·커밋은 미실행이다. AT-RP-15·16·26(다)는 미실행이며, AT-RP-17·27은 운영 전환 뒤 사장 요청 관측이 필요하다.

## TASK-05 보완 1회 재개 결과 · 2026-11-26

운영 후보 `f7fdc1a6a43e04a34dc90385fe3193427d393414`와 team-kit 후보 `f94048324427b8f75a1c547f75cbfa50fe55c294`를 적용했다가 수락 조건 실패로 두 쪽 모두 되돌렸다. 게이트웨이 적용 재기동 1회와 롤백 재기동 1회를 사용했다. 현재 문은 `7a5ef64b19555282a878dc9516be5007cb06ee26`이고 기존 실행본과 도구 등록이 복원됐다.

### 적용과 판정

- 재개 시 유휴·300초·실행본 SHA-256·신규 파일 부재·문 링크를 확인했다. 대상 밖 plugin-store Git 변경은 0개였고 실행 원본 설정 및 게이트웨이 plist 수정 시각은 시작 이전이었다. 후보와 적용 전 SHA-256이 같아 기존 롤백 연습을 재사용했다.
- 기존 실행본 6개를 0700 작업 문서 밖에 보관했다. 첫 덤프 확인에서 예전 도구함이 없는 프로필도 모두 설치돼 있을 것이라 잘못 가정해 중단했다. 이전 서비스에 변경을 가하기 전에 그 프로필의 실제 등록 상태를 확인하고 기준 덤프를 완성했다.
- 메일 신호 → 게이트웨이 순서로 내렸다. 새 문 릴리스 조립과 import, 기본 `hejo-install` 1회 및 team-kit 10개 교체가 성공했다. 설정·금고·admin의 해시와 모드는 같았다. 게이트웨이 → 메일 신호 순서로 올렸고 보호 파일 내용은 보관하지 않았다.
- 기동 중 Hermes가 자동으로 의존성 설치를 마치면서 실행 중인 Python 환경을 교체했다. 적용 절차의 등록 확인이 전환 전 환경을 고정해 `RUNTIME_SELECTION_CHANGED`로 종료됐다. 새 환경을 읽기 전용으로 찾아 추가 확인한 결과 hejo 6·Slack 6·photon 1이 연결됐고, 6개 프로필 중 해당 프로필에 `cctv_zoom`만 추가됐다. 같은 기동의 초기 진단에서는 기준 목록 밖 Discord HTTP 요청 제한 경고 3줄이 있어 AT-RP-15 로그 기준도 충족하지 못했다.

### 실제 롤백과 남은 항목

- 적용 뒤 유휴와 300초를 확인하고 메일 신호 → 게이트웨이를 내렸다. team-kit 6개를 보관본으로 복원하고 신규 파일·캐시를 제거했다. 이전 릴리스의 기본 설치기로 문 링크를 복구했다. 게이트웨이 → 메일 신호를 한 번 다시 올렸다.
- 롤백 기동도 다른 Python 환경을 만들어 자동 절차의 등록 확인은 같은 사유로 종료 1이었다. 실제 프로세스의 환경을 다시 찾아 별도 읽기 전용 확인을 수행했다. 이전 RELEASE와 링크·영수증 6개, 기존 파일 6개 SHA-256, 신규 파일 및 캐시 각 4개 부재, 등록 덤프 6개 일치, hejo 6·Slack 6·photon 1 연결을 확인했다. 복구 기동 이후 오류 로그에는 기준 문장 1줄이 있었고 기준 밖 줄은 0개였다. AT-RP-28 실제 복구의 증거 수준은 3이다.
- 운영 저장소는 기존 HEAD 그대로다. `./sync`, `./airport-check`, 커밋은 미실행이다. 실패한 후보 릴리스는 재사용하거나 수정하지 않고 별도 공용 폴더에 보존했다. AT-RP-17·27의 사장 요청 관측은 실행하지 않았다.
- 다음 인계에서는 매 기동 뒤 연결된 프로세스가 쓰는 Python 환경을 다시 선택하도록 검사를 갱신한다. Discord HTTP 요청 제한 경고는 수락 기준의 판정 범위를 검토한 뒤에만 재적용 절차를 확정한다.

| 검증 | 실제 결과 | 근거 |
|---|---|---|
| 읽기 전용 사전 확인과 보완 (가)(나)(다) | 종료 0. 전환 직전 시작 뒤 23,300초, 유휴 및 해시와 링크 조건 충족 | `.build/ref-photo/task05/resume-preflight-short.json`, `resume-operations.jsonl` |
| `python3 -B .build/ref-photo/task05/rollout.py` | 종료 1. 릴리스 생성·import와 양쪽 설치기 각 종료 0. 적용과 롤백의 게이트웨이·메일 신호 재기동 명령 모두 종료 0. 런타임 재선택 전 등록 확인은 실패 | `.build/ref-photo/task05/rollout.exit`, `resume-operations.jsonl` |
| `python3 -B .build/ref-photo/task05/check-running.py candidate-diagnostic` | 종료 0. 읽기 전용 증거 수집 성공. 기존 연결 수 일치·`cctv_zoom` 하나만 추가·초기 기준 밖 로그 3줄 | `.build/ref-photo/task05/candidate-diagnostic.json`, `candidate-diagnostic.exit` |
| `python3 -B .build/ref-photo/task05/check-running.py restored-confirmation` 및 복구 링크·영수증 최종 대조 | 종료 0. 원래 파일·신규 파일 부재·이전 문·등록·연결 모두 확인. 기준 밖 복구 로그 0줄 | `.build/ref-photo/task05/restored-confirmation.json`, `restored-confirmation-fresh.exit`, `resume-final.json` |

## TASK-05 보완 2회 재적용 결과 · 2026-11-26

사용자 재승인 기록 `cbd6871`에 따라 운영 문 `f7fdc1a6a43e04a34dc90385fe3193427d393414`과 team-kit `f94048324427b8f75a1c547f75cbfa50fe55c294`을 운영에 적용했다. 기존 후보 릴리스의 RELEASE 및 실행용 gate 25개 파일을 후보 커밋과 대조해 재사용했다. 유휴 조건, 직전 기동 뒤 620초, 두 플러그인 경로의 미러 변경 0개, 실행 원본 설정·plist의 수정 시각 및 실행본 기준 해시를 확인했다. 롤백 연습은 기존 해시가 같아 재사용했다.

- 기존 team-kit 6개를 0700 별도 폴더에 보관했다. 사전 등록표 및 로그 기준을 고정한 뒤 메일 신호 → 게이트웨이를 내렸다. 후보의 기본 `hejo-install`은 한 번 성공했고 설정·금고·admin 해시는 같았다. 실행본 10개를 원자적으로 교체했다.
- 게이트웨이 → 메일 신호를 올렸다. 새 프로세스의 시작이 교체 이후이며 허브 PID와 문 capability가 정상임을 확인했다. Hermes가 기동 중 Python 환경을 바꿨고, 새 프로세스의 열린 파일과 설치 메타데이터로 활성 환경을 다시 선택했다. 적용 재기동 1회, 롤백 재기동 0회다.
- AT-RP-15 4판에서 hejo 6개·Slack 6개·photon 1개가 기준과 같았다. 기준 경고 1줄, 허용된 Discord 글 참여자 재시도 0줄, `discord_follow_failed` 0건, 기준 밖 오류 0줄이었다. AT-RP-26 (다)는 6개 프로필 중 담당 프로필에 `cctv_zoom` 하나만 추가됐다. 이전 도구와 스키마, 기타 등록은 같다. 후보 RELEASE와 설치 링크·영수증 6개를 확인했다.
- 기본 `./sync`와 기본 `./airport-check`는 종료 0이었다. 대상 10개는 실행본과 미러 모두 후보 SHA-256과 일치했다. 운영 저장소 `main`의 `2c4ca7e2f76dc253cc7055d5a9cbe158f5b446f3`에 미러 10개와 이 작업의 운영 문서 1개만 커밋했다. 대상 밖 미러 변경 7개는 작업 트리에 남아 있다.
- AT-RP-17·27은 관측 대기다. 기동 뒤 담당 프로필의 hejo 요청 행 및 두 도구 실행 흔적은 각각 0건이었다. 소유자의 사진 요청이 발생한 뒤 실제 저장과 같은 턴의 마지막 사용자 표시 답을 확인한다.

| 검증 | 실제 결과 | 증거 |
|---|---|---|
| `python3 -B .build/ref-photo/task05/reapply/rollout.py` | 종료 0. 승인 기준 사전 확인, 릴리스 대조, 기본 설치, 재기동, 활성 환경 재선택, AT-RP-15·26 (다) 통과 | `.build/ref-photo/task05/reapply/reapply-operations.jsonl`, `apply-log-check.json`, `after-registration.json`, `rollout.exit` |
| AT-RP-15 로그 판별 확인 | 합성 단언 7개 통과 및 직전 실제 재시도 5줄을 제한된 허용 형식으로 인식 | `.build/ref-photo/task05/reapply/log-criterion-test.log` |
| 기본 `./sync`, 기본 `./airport-check`, `git commit --only` | 각각 종료 0. 토큰 경고 0. 커밋 경로 11개 확인 및 후보 미러 해시 10개 대조 통과 | `.build/ref-photo/task05/reapply/sync.exit`, `airport-check.exit`, `ops-commit.exit`, `collection-result.json` |
| 담당 프로필의 DB·에이전트 로그 읽기 전용 확인 | 종료 0. 기동 뒤 hejo 요청 행·대상 도구 결과·대상 도구 로그 각 0건 | `.build/ref-photo/task05/reapply/observation-readonly.json` |

이번 적용의 운영 증거는 수준 3이다. 실물 요청 관측과 최종 검토 및 푸시 승인은 남아 있다.
