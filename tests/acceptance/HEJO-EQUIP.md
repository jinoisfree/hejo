# HEJO-EQUIP 수락 시험 명세(1단계)

- 대상: [spec](../../docs/changes/HEJO-EQUIP-20261126/spec.md) 1판. 상태: 명세 / 코드 미작성 / 미실행.
- 조건: 생성·검사 시험은 team-kit 작업 트리 사본에서. AT-EQ-06만 실행본을 읽기 전용으로 본다.

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-EQ-01 | AC-01 | 가짜 `hermes_packs`(선언 2개 + 선언 없는 옛 항목 1개가 든 목록표) | 생성 결과에 선언 2개만 있음 |
| AT-EQ-02 | AC-02 | 기준 목록표 사본, 1단계 뒤 생성 결과 | JSON 비교에서 `packs` 키·값 모두 같음(diagnosis `requires.services`만 AT-EQ-03 판정대로) |
| AT-EQ-03 | AC-03 | `requires.services` 소비자 검색 결과(파일:줄) | 정한 값과 근거가 impl-report에 있음. 소비자가 두 값을 다르게 읽으면 멈춤 보고 |
| AT-EQ-04 | AC-04 | 7개 `pack.yaml` | 각 `tools` = 기준 목록표의 같은 팩 `tools`(순서 포함) |
| AT-EQ-05 | AC-05 | (가) 그대로 (나) `pack.yaml` 하나에서 도구 하나 삭제한 사본 (다) 목록표를 손으로 고친 사본 | (가) 검사 통과 (나)(다) 검사 실패 |
| AT-EQ-06 | AC-06 | 적용 전후 6개 직원 등록 덤프, team-kit 전체 시험 기준·후보 | 덤프 동일. 후보에만 있는 실패 노드 0 |
