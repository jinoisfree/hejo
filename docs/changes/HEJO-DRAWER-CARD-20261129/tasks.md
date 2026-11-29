# HEJO-DRAWER-CARD 작업

| TASK | 내용 | REQ/AC | 수락 시험 | 담당 | 선행 | 위험도·증거 | 상태 |
|---|---|---|---|---|---|---|---|
| TASK-01 | 시험 먼저: AT-DW-01~10을 `app/Tests/`에 쓰고 기준본 `f85f205`에서 돌려 실패·통과 기록과 기준 픽셀을 남긴다 | REQ-DW-01·02 | AT-DW-01~10(기준본) | 구현 | 없음 | 일반 · 2 | 완료(`737adde`, [verdict.md](verdict.md) 1회차) |
| TASK-02 | `TodoDrawerView` 배치(P-1), 질문 묶음 선택 테두리(P-2) 수정 | REQ-DW-01·02 | AT-DW-01~10 | 구현 | TASK-01 | 일반 · 2 | 완료(`737adde`, 1회차) |
| TASK-03 | 전체 회귀, 개인값 검사, 보고(`impl-report.md`) | NFR-DW-01 | AT-DW-11 | 구현 | TASK-02 | 일반 · 2 | 완료(1회차) |
| TASK-05 | 세로 막대 기준(P-3, D-02): AT-DW-12~14를 먼저 쓰고 `737adde`에서 기준을 기록한 뒤 `TodoDrawerView` 수정, AT-DW-01~14·전체 회귀·개인값 검사, impl-report 2회차 | REQ-DW-03 | AT-DW-11~14 | 구현 | TASK-03 | 일반 · 2 | 완료(`96a54d1`, [verdict.md](verdict.md) 2회차) |
| TASK-04 | 현재 명세 반영(가운데 창 카드 높이·선택 표시·막대 기준), 이 문서를 "적용"으로 | 전체 | 없음(문서) | 기획설계 | TASK-05 검증 완료 | 경미 · 1 | 완료(`docs/spec/current/hejo-thread-status.md`) |

- 병렬 갈래: 없음(파일 하나 `TodoDrawerView.swift`와 시험 파일, 갈래 3개 미만).
- 사전 별도 검토: 없음. 위험도 일반이고 저장·계약·보안 영향이 없다. 최종 검토는 계획 담당이 한다.
- 범위 밖 후속: 새 앱 버전 빌드·배포·설치는 별도 릴리스 작업이다. 그 전에는 설치된 앱 화면이 바뀌지 않는다.
