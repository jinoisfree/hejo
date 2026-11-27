## 검증 판정: HEJO-EQUIP 1단계 TASK-01 (2026-11-27)

1. 판정: **완료(비차단 1건 이월)**. 다음 단계로 진행한다.
2. 검증 조건: 교차 모델(구현 codex, 검증 이 대화). 검토 대상: 작업 트리 후보 `3e2c9f8c`, 운영 저장소 main `0a2f933da9421f608f9fb86baf7ef1dc1bd90454`, team-kit 실행본.
3. 설계 적합성(4.2): 목록표의 원본이 칸 선언 하나로 줄었고(REQ-EQ-01), 어긋나면 기계 검사가 잡는다. 근간 2판 4절과 맞다.
4. 직접 확인한 것(게이트웨이 Python)
   - 실행본 `generate_catalog()` 출력 = 실행본 `catalog.json`(바이트 동일).
   - 기준 `39c2a393`의 목록표와 실행본 목록표의 `packs` JSON 값이 12개 모두 같다. 차이 0, `version` 1 동일(AT-EQ-02). diagnosis `requires.services`는 목록표 값 `source_adapters`로 정했고, 그 값을 읽어 동작을 정하는 소비자가 없다는 구현 근거를 수용한다(AT-EQ-03).
   - 운영 저장소 기본 `./airport-check` 종료 0, 새 `PASS pack-catalog count=0` 포함.
   - 작업 트리 `pytest tests/test_pack_selection.py tests/test_pack_contracts.py`: 7 passed.
   - 운영 커밋 파일 12개 = 바꾼 미러 9개 + `airport-check` + 근간 1줄 + 운영 기록(`git show --stat`). 재시작 0회.
5. 지적
   - V-1(비차단): AT-EQ-01 새 시험(`tests/test_pack_selection.py`의 `test_generated_catalog_uses_every_declaration_and_ignores_stale_output`)이 작업 트리 커밋에만 있고 실행본·운영 저장소에는 없다. 처분: 2단계 TASK-02의 첫 단계로 실행본에 반영한다(handoff-stage2 9번).
6. 미검증 범위: 없음(1단계 범위).
