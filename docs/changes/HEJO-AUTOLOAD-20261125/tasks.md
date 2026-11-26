# HEJO-AUTOLOAD 작업

| TASK | 내용 | REQ/AC | 수락 시험 | 담당 | 선행 | 위험도·증거 | 상태 |
|---|---|---|---|---|---|---|---|
| TASK-01 | 앱: 받는 범위 알림, 조정자 자동 요청·대상별 실패, 버튼 다섯 종류 제거와 로딩/실패 표시, 하네스 시험 | REQ-ALD-01~07 전부 | AT-ALD-01~41 | 구현 | 계획 검증 통과(4회차) | 일반 · 3 | 완료(verdict 7차, 커밋 `5a4b3f7`) |
| TASK-02 | 현재 명세 반영: `docs/spec/current/`에 기록 불러오기 동작을 적고 이 변경 문서를 "적용"으로 바꾼다. 공개판에 문서 커밋 | REQ-ALD-01~06 | 없음(문서) | 기획설계 | TASK-01 검증 완료 | 경미 · 1 | 완료(공개판 `df46dbe` 원격 포함) |

| TASK-03 | 시험 보완: `root-only` 하네스가 화면 생성 뒤 선택이 가라앉은 다음부터 요청 수를 세게 고친다(V-13) | REQ-ALD-01.AC-07 | AT-ALD-13·26 | 구현 | 없음 | 경미 · 3 | 완료(verdict 8차, 커밋 `17b56a4`, 통합 `0a20aff`) |
| TASK-04 | 조사·수정: 앱 시험(`app/scripts/test.sh`)이 실제 `~/Library/Application Support/hejo` 폴더와 `hejo-local.json`을 바꾸는 원인(V-2)을 찾고 시험이 임시 폴더만 쓰게 고친다 | 없음(기존 시험 계약: 실제 설정 보호 검사) | `settings_guard.py` 검사 통과 | 구현 | 없음 | 일반 · 3 | 완료(코드 변경 없음, 원인 확인. verdict 8차) |
| TASK-05 | 조사·수정: 중간 묶음에서 보낸 답글이 서버 확인 뒤 가끔 화면에서 밀림(AT-ALD-41 간헐 실패, V-14) | REQ-ALD-04.AC-08 | AT-ALD-41 | 구현 | 없음 | 일반 · 3 | 완료(verdict 9차, 커밋 `6372f26`) |
| TASK-06 | 제안: 트랙패드가 없을 때 값이 같아도 10초마다 `hejo-local.json`을 다시 저장하는 동작을 값이 바뀔 때만 저장으로 | 없음 | ThreeTapTests 설정 저장 시험 | 구현 | 없음 | 일반 · 3 | 완료(verdict 9차, 커밋 `7540da1`) |

- 병렬 갈래: 없음(파일 겹침: `ConversationView.swift`·`HistoryCoordinator.swift`를 모든 요구가 함께 수정)
- 범위 밖 후속: 새 버전 빌드·배포는 별도 릴리스 작업이다.
