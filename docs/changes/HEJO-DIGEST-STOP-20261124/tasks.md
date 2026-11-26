# 작업

| 작업 | 범위 | 연결 | 상태 |
|---|---|---|---|
| TASK-01 | 대상 확인, 지속 비활성화·등록 해제, 전용 plist·활성 목록 항목 철거와 수집본 반영, 세 운영 안내(직원 안내·백그라운드 작업 목록·docs/보고-운영.md) 갱신, 소비자 회귀 및 실제 상태 검증 | REQ-DS-01, AC-01~04, AT-DS-01~06 | 운영 적용·검증 완료, 커밋 4bbc16dd, 푸시 승인 대기 |
| TASK-02 | 변경·증거 직접 검토, verdict 작성, 현행 운영 문서 반영 확인 | 위 수락 기준 전체 | 최종 검토 완료(호스트 작업 ID 폴더 verdict.md), 푸시 대기 |

병렬 갈래: 없음(갈래 3개 미만; 한 서비스의 변경 전후 상태를 순차 검증).

TASK-01 검사는 design의 AT-DS-01~06과 기존 doctor/report_inventory/owner_vault_values 관련 시험을 가짜 홈에서 수행한다. 운영 airport-check는 기준선 증가 없이 실행한다. 개인정보 검사는 handoff의 Hermes Python 및 임시 문서 검사 저장소 절차를 따르고 실제 로그를 저장한다.

AT-DS-05·06 신규 스크립트는 공개 작업 저장소의 `.build/digest-stop-checks/check_consumers.py`에만 작성하고 커밋하지 않는다. team-kit 시험 파일은 변경하지 않는다. 구현 직전 대상 경로의 동시 변경을 재확인하고 운영 변경 커밋은 handoff의 명시적 경로·`git commit --only` 절차를 따른다.
