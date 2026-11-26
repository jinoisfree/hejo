# HEJO-CARD-DONE TASK-01 구현 인계

## 받은 설계와 판단

[인계서 2판](handoff.md), [설계](design.md), [명세](spec.md), [수락 시험 2판](../../../tests/acceptance/HEJO-CARD-DONE.md)을 대조했다. 일반 위험도, 필요한 증거 수준 2, 교차 모델 연합개발이다.

**보류.** 공개 착수 커밋은 `018036cbf24678ea3a29f826926531e8ab4d370b`다. `git fetch github` 후 추적 ref와 `ls-remote`에서 같은 tip을 확인했다. 호스트에서 쓰기를 허가한 브랜치 `role-workflow/53-17c39527`의 HEAD는 `a1a7d4c601f801c8dd6705aa9e88085d56caf88d`다. 두 커밋에 공통 조상이 없다.

| 확인 지점 | 공개 착수본 | 배정된 구현 브랜치 |
| --- | --- | --- |
| `app/Sources/ConversationController.swift` | 137행에서 영수증을 받고 813–840행에서 기록 모드의 쓰기 시작 뒤 오류를 미확정으로 유지한다. | 632행의 `transmit`은 쓰기 오류를 기존 실패 경로로 보내며 영수증 연결점이 없다. |
| `gate/history_queries.py` | AT-CD-11(a)의 판정 원본이 있다. | 경로가 없다. |
| `app/Tests/HistoryTransportHarness.swift` | AT-CD-09(c)(d)의 기록 모드 시험 경계가 있다. | 경로가 없다. |

REQ-CD-03의 ③과 ④는 공개판에 이미 있는 결과 판정 자리를 연결하는 설계다. 배정 브랜치에서 이 판정을 구현하려면 기록 모드와 영수증 처리까지 들여와야 한다. 배정 경로 한정 지시와 인계서 9절의 공개판 제품 커밋 지시를 충족할 수 있도록 호스트가 공개 착수본을 가리키는 구현 배치를 확정해야 한다. **권고**는 공개 tip 기반 구현 worktree를 별도로 배정하고 계획 문서의 개발 이력을 보존하는 것이다. 개발 worktree를 유지하려면 기록 모드 없는 코드 대상으로 요구사항과 수락 기준을 기획설계부터 다시 확정해야 한다.

## 변경 범위와 남은 작업

- 제품, 추적되는 수락 시험, 브랜치 이력을 변경하지 않았다. 구현·시험 커밋은 없다.
- 지정된 구현 폴더 아래의 `.build/card-done/public-baseline/`에 공개 착수 커밋의 detached 검증본을 두고 기준 시험을 수행했다. 반복용 시험 파일은 `.build/card-done/baseline-fixtures/`에 있다.
- 작업 문서 변경은 이 구현 인계 보고 한 건이다.
- 배치가 확정되면 AT-CD 수락 시험을 등록하고, 앱 ✓와 공용 되돌리기 대기를 구현한 뒤 기준본과 비교한다. 09(c)(d)는 공개 기록 모드의 실제 전송과 수신 경로에서 확인한다. 현재 명세 반영과 공개 푸시 승인 대상은 이후 단계에 남아 있다.
- 기능 동작의 증거 수준 2는 아직 확보하지 못했다. 제품 변경이 없어 mutation check와 화면 PNG도 미실행이다.
- 검토 우선순위는 브랜치 기준과 REQ-CD-03의 기존 연결점이다. 공항 운영, 실제 메시지 전송, 앱 설치, 원격 쓰기는 수행하지 않았다.

## 검증

검증 로그는 배정된 구현 worktree의 `.build/card-done/`에 있다. 표의 실행본은 모두 공개 착수 커밋이다.

| 기준 | 실행 명령 또는 실행기 | 종료·결과 | 로그 |
| --- | --- | --- | --- |
| AT-CD-11(a) | `python -m pytest ../baseline-fixtures/test_history_assessment.py -q -p no:cacheprovider` | 0, 통과. `assess`와 실제 `HistoryQueries.summary`에서 사장 일반 글로 답 요청이 사라지고 직원 최종 답 뒤 완결 | `baseline-at11a.log` |
| AT-CD-11(b) | `bash .build/card-done/compare-bases.sh assessment` | 0, 통과. 앱 소스로 빌드한 `ThreadAssessment.assess`가 해당 순서에서 같은 판정 | `baseline-at11b.log` |
| 묶음 N의 새 진입점 확인 | `bash .build/card-done/compare-bases.sh entry` | 1, 예상대로 기준본에 `ConversationController.completeCard` 없음. 묶음 N 본 시험은 미작성 | `baseline-entry.log` |
| AT-CD-14 개인값 | `python scripts/scan_private.py` (Hermes 실행 Python, 임시 `HERMES_HOME`) | 0, 통과 | `baseline-scan.log` |
| AT-CD-14 기존 앱 시험 | 공개 착수본의 `app/Sources`와 `app/Tests`를 `xcrun swiftc`로 컴파일한 후 `baseline-app-tests --todo-drawer`, `baseline-app-tests --drawer-inline` 실행 | 빌드·두 시험 모두 0. `TodoDrawerTests`의 마감 닫기와 `DrawerHeaderTests` 헤더·필터 통과 | `baseline-drawer-build.log`, `baseline-todo-drawer.log`, `baseline-drawer-inline.log` |
| AT-CD-14 전체 스크립트 | `bash scripts/test.sh` (Hermes Python, 기존 시험 의존성, 시스템 기본 임시 홈) | 1. Python 단계 327 통과·10 실패·257 설정 오류. 게이트 연결 설정 오류와 `psutil` 의존성 누락이 확인됐다. 이후 단계 미실행 | `baseline-suite.log` |
| AT-CD-14 Python 재실행 | `python -m pytest gate/tests tests/acceptance -q --basetemp=<짧은 임시 경로> -o asyncio_default_fixture_loop_scope=function -p no:cacheprovider` (기존 시험 모듈 경로 보충) | 1. 592 통과, 2 실패. `test_gate_foundation.py::test_at_hf_08[True]` 모듈 누락, `test_install.py::test_at_hf_27_install_twice_and_check` 영수증 수정 시각 불일치 | `baseline-gate-short.log` |

`baseline.log`에 기준 시험 요약과 예상 컴파일 진단 첫 줄을 남겼다. 브랜치·파일 비교 원본은 `branches.log`다. 묶음 N의 기능 시험과 AT-CD-13/15의 변경본 검증은 미실행 상태다. 약 73 MiB의 로컬 기준 checkout·빌드·로그는 검토를 위해 보존하고, 검토가 끝난 뒤 detached worktree를 등록 해제하고 빌드·로그를 정리할 수 있다.
