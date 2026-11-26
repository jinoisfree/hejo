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
