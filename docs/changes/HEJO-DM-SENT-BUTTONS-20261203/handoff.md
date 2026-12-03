# HEJO-DM-SENT-BUTTONS 설계 인계 2판

## 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 승인 버튼 표시 | 시설 | 문이 공용 창고의 글 상태를 투영하는 기존 경로 | 문 | 해당 이력 개정까지 |

[목표와 AC](spec.md) · [선택 근거](brainstorm.md) · [2판 기준 시험](baseline-v2.log) · [독립 검토 처리](plan-review.md) · [수락 시험](../../../tests/acceptance/test_dm_sent_buttons.py) · [근간](../../ARCHITECTURE.md) · [현재 계약](../../spec/current/hejo-thread-status.md). 계획 검증 켬, [2판 재검증 승인](../3d50e17f-3e92-4f75-9a9a-ccd01cf33d99/plan-review.md). 위험도 일반, 증거 2(격리된 통합)·3(실제 문 계산 및 AppKit에서 가짜 기록 재생). 기준 해시는 목표 명세 첫 절에 있다.

1. TASK-01 / REQ-DSB-01 AC-01~04. 제품 기준 커밋에서 별도 worktree를 사용하고 작업 문서와 수락 시험만 가져간다. 기준이 바뀌면 관련 변경을 먼저 대조한다. gate/history_queries.py의 자동 기본 버튼 판정에서 closed를 제외하고 기존 조회·실시간 투영에서 같은 결과를 쓰게 한다. 기존 문이 합성한 버튼과 생산자가 명시한 버튼을 구분한다. gate/history.py의 button_change, gate/server.py의 project, AppKit의 상태 프레임 적용 및 이력 표시를 실제 경로로 확인한다. 현재 경로가 빈 배열을 누락하는 경우에만 그 자리에서 수정한다. 문장·계정·앱별 예외, 과거 글 재작성, 생산자 변경은 범위 밖이다.
2. TASK-02 / AC-01~04. 임시 HERMES_HOME과 가짜 명부로 수락 시험 다섯 건을 실행한다. 운영 관측과 같은 순서(원글, 별도 성공 결과, 원글 편집, 같은 원글 closed)로 합성한 입력을 쓴다. 2판 수정 전 결과는 3건 실패·2건 통과다. 추가로 같은 합성 기록을 앱이 열린 상태와 재접속 뒤에 재생해 원글과 발송 결과 본문, 다른 미결 요청, 버튼 소거를 확인한다. 실패·부분·불명은 원글 상태가 그대로인 입력으로 각각 확인한다. 실제 고객 전송·운영 게이트웨이 재시작 권한 없음.
3. TASK-03 / AC-04. 실제 대기 초안의 승인·거절·의견, 명시된 결과 알림, 보류/다시 열기 회귀 시험과 기존 bash scripts/test.sh, bash app/scripts/build.sh, python3 scripts/scan_private.py를 실행한다. 임시 홈의 실제 AppKit 관측·로그와 명령·종료 코드·대상 커밋을 impl-report.md에 적는다. 정상 미결 요청이 사라지면 인계 전 상태로 복구하고 보고한다. 사용자에게 발송하거나 운영 앱을 교체하지 않는다.
4. 최종 검토에서 AC별 증거·변경 범위를 확인하고 현재 명세에 버전 없는 닫힌 글의 기본 버튼 예외를 반영한다. 승인 전 직접 푸시하지 않는다.

## 2판 검증과 적용 경계

- AC-04는 수락 시험의 test_explicit_draft_and_result_labels 및 test_reopening_restores_live_defaults와 공개 기준의 다음 시험을 함께 쓴다. gate/tests/test_guide_buttons.py의 test_explicit_version_suppresses_defaults_and_preserves_legacy_click, gate/tests/test_result_done.py의 test_at_rd_02_waiting_ids_lone_result_notice_keeps_its_buttons, gate/tests/test_defer_contract.py의 test_gate_negotiation_legacy_confirm_and_final_receipts에서 각각 버전 호환·결과 알림·회원 보류를 확인한다. TASK-03에서 app/Tests/ConversationTests.swift의 conversationUnitTests도 확인한다. 명시 버튼이 있는 글에 버튼 필드 없는 closed 상태 프레임을 적용한 뒤 같은 글·버튼 식별자로 클릭을 만드는 기존 단언(기준본 28~30행)이 AC-04에 대응한다.
- TASK-03에서 app/Tests/Fixtures/HejoPerf/README.md의 hejo_perf.py check를 새 증거 디렉터리로 실행해 동결된 expected.json과 대조한다. 차이가 있으면 해당 단계·필드·AC와의 관계 및 원인을 보고한다. 구현 결과로 기준을 재생성하지 않는다.
- 코드 롤백은 해당 수정 커밋의 revert다. 저장 형식을 바꾸지 않아 기록 복원 없이 이전 표시로 돌아간다.
- 이번 인계는 공개 코드와 격리 검증까지다. 서버 문의 배포 계열은 별도이므로 공개판 반영만으로 운영 화면은 바뀌지 않는다. 실제 반영은 별도 승인된 운영 작업에서 검증된 수정을 서버 문에 이식하고 릴리스·설치한 뒤 같은 원글을 다시 열어 확인한다. 설치 시에는 직전 문 릴리스로 되돌릴 수 있게 한다.
