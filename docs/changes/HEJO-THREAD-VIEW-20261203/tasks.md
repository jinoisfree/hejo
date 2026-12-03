# 구현·검증 순서
| 작업 | 대상 | 완료 기준 |
|---|---|---|
| TV-T1 | Controller, View의 전송·수신·기록 창 경로. 공개판 기준 재현 후 로컬 새 글의 단일 이동과 실패 복구 구현 | TV-01, TV-04 |
| TV-T2 | View, NativeThreadList와 필요 시 카드 레이아웃. T1의 목적지·읽기 앵커로 배경 갱신과 카드 전체 표시 처리 | TV-02, TV-03 |
| TV-T3 | 격리된 AppKit 창에서 수락 시나리오, 기존 회귀, 빌드와 개인값 검사 | [수락 기준](../../../tests/acceptance/HEJO-THREAD-VIEW.md)의 프레임 관측·명령·종료 코드·커밋과 로그를 impl-report.md에 연결 |

TV-T1~T3의 검토와 [현재 명세](../../spec/current/hejo-room-workspace.md) 반영을 마쳤다. 수락 결과와 기존 회귀의 실패 처분은 [검증 판정서](verdict.md)에 있다.
