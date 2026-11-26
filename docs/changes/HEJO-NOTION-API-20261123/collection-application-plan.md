# TASK-04C — 실제 반영 전 대상·보존 계약

이번은 읽기 확인과 문서 준비다. 운영 수집·공개판·서비스·커밋·푸시는 실행하지 않았다. [CAS 목록](logs/collection-plan/code-plan.json)은 승인된 외부 격리 worktree의 현재 대상13파일에만 유효하다. 운영 checkout에 사용할 목록이 아니다.

## 쓰기 대상과 조건

- 제품11파일·기존 회귀2파일: 각 team-kit 상대 경로/source SHA-256·mode/target SHA-256·mode를 CAS 목록에 확정했다. 원본은 설치된 수락 코드, 대상은 외부 격리 worktree의 hermes/plugin-store/team-kit이다. 실제 수집을 시작할 때 모두 재확인해야 한다. 한 파일이라도 다르면 쓰기 전에 중단한다.
- 수집기·공개 CLI 설치 보완7파일: logs/task04a-r1/candidate-hashes.json의 격리 변경본을 유지한다. 이미 구현된7파일을 다시 복사/덮어쓰지 않는다. 운영 checkout으로 직접 전파하지 않는다.
- 공개판은 생성 결과다. 기존 manifest/build/findings 책임을 유지하며 손으로 고치지 않는다. prepare/publish는 커밋/원격 부작용 때문에 이번 범위에서 실행하지 않는다.

## 새로 확인한 수집 원본 차이

[현재 차이](logs/collection-plan/collection-drift.json): 운영 수집 checkout의 대상5파일이 격리 기준과 다르다. 이5개가 전부 수락 source와 같지는 않다. 변경 주체·의도는 조사하지 않았으므로 타 작업일 가능성을 보존한다. 과거 ‘수집13개 모두 이전 기준’ 판단을 현재 운영 checkout에 재사용하지 않는다.

- lib/hermes_facility/app_connect.py: 수락 source와 상이.
- lib/hermes_packs/mac_apps/app_catalog.json: 수락 source와 상이.
- lib/hermes_packs/mac_apps/catalog.py: 수락 source와 상이.
- lib/hermes_packs/mac_apps/discovery.py: 수락 source와 상이.
- __init__.py: 수락 source와 상이.

운영 checkout의 status 해시는 관측 기록일 뿐 비대상 보존 증거가 아니다. 과거 미보존7항목을 현재 개수로 단정하거나 백업 완료라고 표현하지 않는다. 전체 sync·rmtree·일괄 restore·clean·stash로 해결하지 않는다. 현재 작업은 격리 대상에 한정할 수 있으나 이후 기준 통합에는 이5파일의 코드 의도 대조가 필요하다.

## 다른 작업 보존과 실패 복구

실행 전 타 작업 쓰기가 없는 작업 경계를 확보하고 대상13개 source/target·부모 링크·모드를 재확인한다. index는 read-only 해시로 비교하며 이번 작업은 stage하지 않는다. 비대상은 쓰기 목록에 포함하지 않는다. 기존 비대상 사용자 자료를 공개 문서나 archive로 복사하지 않는다. 실제 실행 후 target13개만 수락 바이트로 바뀌었는지 확인하고 index/status 차이를 보고한다. status만으로 바이트 보존을 주장하지 않는다.

실패 시 수집기는 이번에 바꾼 대상 중 아직 자기 after 바이트·모드인 것만 before로 복구한다. 외부 변경이 있으면 보존하고 실패를 보고한다. 코드 수집 복구가 운영 연결·사용자 scope 복구로 확장되지 않는다. 승인 전 실행 readiness는 만들지 않는다.

## 추가 개발 시험5파일 보존

[정확한 목록](logs/collection-plan/test-preservation.json)에 수락 후보 경로·해시·모드와 보존 목적지를 기록했다. 세 파일은 수집 사본에 없고 두 파일은 기존 시험이다. 현재 collect_code는 신규 파일 생성 입력을 지원하지 않으므로 목록을 억지로 통과시키거나 운영 team-kit에 시험을 심지 않는다.

우선 지정 hejo 개발 worktree의 docs/changes/HEJO-NOTION-API-20261123/evidence/accepted-tests/ 아래 각 파일을 원본 바이트 그대로 .py.txt 증거로 보존하는 범위를 제안한다. 아직 복사하지 않았다. 목적지가 없음을 전제하고 충돌 시 중단한다. 이는 실행 가능한 새 시험 원본이 아니라 수락 증거이며 기존 pytest 수집과 이름 충돌을 만들지 않는다. 실행용 임시 경로는 기존 후보 kit의 tests 구조를 유지한다. test_hna_r1은 test_hna와 실제 Hermes middleware 계약을, hna_connections는 hejo gate와 임시 HERMES_HOME을 요구한다. 본체를 고치거나 단순 파일 이동으로 자동 실행 가능하다고 주장하지 않는다.

후속 개발 시험 통합은 기존 시험 소유 경로에서 별도로 결정한다. 공개 manifest의 tree는 tests를 제외하지만 airport 경계 시험은 명시 항목으로 배포하므로 ‘모든 시험이 항상 제외된다’는 일반화는 하지 않는다. 이번5파일을 공개 manifest에 추가할 필요는 없다.

## 남은 결정과 순서

1. 현재 수집 원본5파일을 관련 코드 범위에서 읽기 대조하여 격리 후보와 충돌 여부·의도를 확인한다. 필요하면 합칠 범위를 제안하고 동시 작업을 덮어쓰지 않는다.
2. 시험 증거 보존과 격리 대상13파일의 코드 한정 수집에 대한 구체 실행 범위를 확정한다. 운영 수집 원본이나 서비스 변경은 포함하지 않는다.
3. 변경된 최종 입력으로 필요한 시험·공개 생성 통합과 독립 최종 검토를 마친 뒤 각 저장소 전체 커밋/기준 포함 조건을 검증한다. Git 반영과 플러그인 푸시는 현재 미승인·미실행이다.

현재 사용자 정상 Notion 사용 확인은 유지한다. 미래 하위 실제 발견·A/B 보존 확인·독립 사용자 실환경은 별도 완료 조건으로 남는다.
