# Git 문서·증거 반영 목록

[확인] 이번 목록은 TASK-04 배포 변경의 Git 후보 범위를 고정한다. 공개 승인이나 전체 작업 완료 판정이 아니다. 실제 복사·stage는 하지 않았다. 파일별 SHA-256과 기존 파일의 제외 목록은 [inventory](logs/git-document-scope/inventory.json)에 있다.

## 포함 후보 — 계획 담당 문서 폴더에서 hejo 개발 worktree의 같은 상대 경로로

- `collection-drift-review.md`
- `distribution-audit.md`
- `distribution-plan.md`
- `distribution-targets.md`
- `final-scope-review.md`
- `impl-report-task04a-r1.md`
- `impl-report-task04b-r1.md`
- `impl-report-task04c.md`
- `logs/collection-drift-review/evidence.json`
- `logs/distribution-audit/evidence.json`
- `logs/distribution-audit/target-comparison.json`
- `logs/final-scope-review/audit.json`
- `logs/final-scope-review/disposition.json`
- `logs/task04a-input-review/dependencies.json`
- `logs/task04a-r1/candidate-hashes.json`
- `logs/task04a-r1/checks.json`
- `logs/task04a-r1/input-inventory.json`
- `logs/task04a-r1/integration.stderr`
- `logs/task04a-r1/integration.stdout`
- `logs/task04a-r1/tests.stderr`
- `logs/task04a-r1/tests.stdout`
- `logs/task04b-r1/checks.json`
- `logs/task04b-r1/fixture-attempt01.json`
- `logs/task04b-r1/fixture-result.json`
- `logs/task04b-r1/integration-result.json`
- `logs/task04b/build-result.json`
- `logs/task04c/tests.stderr`
- `logs/task04c/tests.stdout`
- `logs/task04c/verification.json`
- `logs/user-confirmation/evidence-audit.json`
- `public-input-plan.md`
- `user-confirmation.md`

## 공개 제외 — hejo 개발 worktree의 로컬 시험 증거 5파일

- `evidence/accepted-tests/hna_connections.py.txt`
- `evidence/accepted-tests/test_app_scope.py.txt`
- `evidence/accepted-tests/test_hna.py.txt`
- `evidence/accepted-tests/test_hna_r1.py.txt`
- `evidence/accepted-tests/test_notion.py.txt`

위 경로는 이 작업 문서 폴더 기준이다. 독립 검토 V-IR-02에 따라 공개 Git에서 제외한다. 원본은 로컬에 바이트/해시 그대로 보존하고 stage하지 않는다. 외부 개발 저장소의 제품/도구20파일과도 구분한다. 외부 저장소에는 이 문서 묶음을 중복 복사하지 않는다.

## 제외와 보존

- inventory의 excludedExistingFiles는 이번 묶음에서 전부 제외한다. 삭제·이동·덮어쓰기 없이 기존 자리에서 보존한다. 누락 파일을 글롭으로 추가하지 않는다.
- 모든 비추적 .build, private 원문, paths/maintenance 명령, archive, runtime identity, 사용자 설정·명부·금고·자격, 임시 생성401파일 및 설치 홈은 공개 Git 대상이 아니다.
- spec.md/design.md/tasks.md/handoff.md/verdict.md 및 기존 운영/설계 이력은 독립 검토자가 로컬 원본으로 읽는다. 현재 누적 원문 전체를 이 묶음에 복사하지 않는다. 최종 판정과 현행 명세 반영이 필요하므로 이 제외를 전체 배포 문서 완료로 해석하지 않는다.

## 증거 해석·재현성

- TASK-04A-R1의134시험 stdout과 두 홈 대역 통합 원문을 포함한다. 실제 connections 최종 성공은 task04b-r1/fixture-result.json이다. 같은 폴더 integration-result.json 및 fixture-attempt01.json은 실패 이력으로 함께 보존하며 성공으로 표기하지 않는다.
- 개인값 고정 패턴 검사와 JSON 구문·Markdown 링크 존재 검사 통과. 실제 owner 고유값 사전 검사·독립 공개 심사는 아직 하지 않았다.
- private 통합 실행기는 공개 목록에서 제외한다. script SHA와 결과만으로 누구나 재실행 가능하다고 주장하지 않는다. 독립 검토자는 원래 로컬 실행기를 읽어 검증하고, 공개 재현이 필요하면 별도 비개인 fixture로 정리한 뒤 추가 검증해야 한다.
- 보고서의 미실행 표기는 해당 작성 시점의 이력이다. 이후04B-R1/04C 결과가 보강한 항목과 현재 미완료 조건을 구분한다.

## 유지되는 Git 조건

[final-scope-review](final-scope-review.md)의 독립 검토·hejo 기준 브랜치 포함 조건을 유지한다. 최신 로컬 기준과 원격 추적 tip을 검증된 개발 커밋에 포함하기 전 pushTargets를 만들지 않는다. snapshot 공개 이력이면 개발/공개 이력을 임의 병합하지 않는다. 이번에는 merge·fetch·커밋·푸시·운영 변경을 하지 않았다.

이 목록 자체와 inventory는 계획 기록이다. 실제 Git 반영 시 두 파일을 포함하려면 최종 목록으로 재고정해야 한다. 전체 폴더 복사나 stage를 허가하지 않는다.
