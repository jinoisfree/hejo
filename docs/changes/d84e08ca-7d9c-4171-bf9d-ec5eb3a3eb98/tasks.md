# HEJO-HISTORY 작업 v4

상태: 최근 우선 수신과 상단 추가 로딩의 제품 경로 및 개발 main 통합을 마쳤다. [인계](handoff.md) 체크포인트 45가 현재 기준이다. TASK-05 성능 계측·맥북 관측·독립 검토와 원격 반영은 남아 있다.

| 작업 | 범위·파일·산출물 | 요구·시험 | 선행/완료 조건 |
|---|---|---|---|
| TASK-01 | 격리 기준 하네스 6파일·동결 의미·소비자 표 | AT-HH-00 | 수락. 55fb8a5, V-HH-01 해소, 부하 한계 보존 |
| TASK-02 | 기획 담당 spec v2/design v3/protocol v1/수락 v3/인계 v4 | HH-01~05, AT-HH-01~09 | 작성 완료, 계획 검증·승인 대기 |
| TASK-03 | gate/history.py, gate/server.py, gate/journal.py, schemas/hejo-history-v1.json·hejo-wire-v1.json, gate/tests/test_history*.py. 필요시 진단 companion | HH-01/03/04/05, AT-HH-03/05/06/08/09의 서버 범위 | 승인 후 실행. 실제 HTTP/WS·독립 의미 비교·기존 gate 회귀 통과, 보고 후 기획 검토 |
| TASK-04 | LocalStore/GateClient/Controller/Model/View와 소비자 표의 app/Sources, 관련 app/Tests | HH-01~05, AT-HH-01~06/09의 작은 기능 범위 | TASK-03 검토 및 후속 실행 인계 후. 부분 cache/스크롤/모든 소비자 전환·이전 앱 계산 제거 |
| TASK-05 | 제품 통합·계측 안전성 검토·승인된 부하·맥북·독립 최종 검토·현재 명세 | 전체 AT/NFR | 부하/운영 인계 별도. 기준 통합 재검증·맥북 관측·현재 명세 반영 및 푸시 승인/원격 확인 |

서버→앱은 동일 schema와 의미 결과에 의존하므로 순차 검토한다. 병렬 갈래 없음(독립 갈래 3개 미만, 공통 schema 및 projection 의미 비교에 의존). TASK-03 실행에서 TASK-04나 TASK-05로 자동 확대하지 않는다.
