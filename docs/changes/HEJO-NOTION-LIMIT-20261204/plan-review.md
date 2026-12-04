# HEJO-NOTION-LIMIT-20261204 계획 검증 기록

## 1회차 (2026-12-04)
- 대상 planHash `21759a48f5ebe48ac5089a8133ec63c006ba9612d5eda1fe42f9c3d99b239830`(spec·handoff·수락 시험 1판, 커밋 `8befd52`)
- 판정: BLOCKED(차단 4건). 처리: 4건 모두 수용, 2판으로 고침.

| 지적 | 판단 | 근거(계획 담당 확인) | 고친 곳 |
|---|---|---|---|
| NL-R1-01 메모가 조상 깊이 제한(읽기 20·쓰기 10)을 잃음 | 수용 | `app_scope.py` `member`가 `range(20 if read_request else 10)`로 단계 수를 제한한다[확인]. (종류, id)만 메모하면 읽기로 확인한 깊은 대상이 쓰기 한도를 우회하고, children 승계가 끝없이 이어진다 | spec AC-02 (바)(사)(아), 3.1 메모 열쇠에 단계 수. 수락 시험 AT-NL-06b·06c·06d. handoff TASK-01 (2) |
| NL-R1-02 AT-NL-15가 PATCH 응답과 행 조회를 구분하지 않음 | 수용 | `verification`은 `block_count = len(paragraphs)`(최상위)로 `block_ids`를 하나씩 GET해 대조하고(`api.py` 1603~1613, 1925), 되돌리기 `block_ids`는 PATCH 응답 id다(1830~1845)[확인]. 1판의 "appended = 4(표 1 + 행 3)"는 이 셈과 어긋났고, 행 누락을 잡는 대조가 없었다. `append_content_matches`는 `TEXT_BLOCKS` 밖 종류를 false로 돌려 삽입 증명도 실패한다[확인] | spec AC-10(최상위 셈 유지, 표마다 행 GET 대조, 되돌리기 = 표 id 하나, 삽입 증명에 표). 수락 시험 AT-NL-15 고침, 15b(누락·초과·칸 불일치·읽기 실패), 15c(삽입 증명) |
| NL-R1-03 AC-13의 `vision_analyze`가 시험에 없음 | 수용 | `files.py` `_path_problem`의 `VIEW_TOOL` 갈래도 `hejo_attachment`를 쓴다[확인] | spec AC-13·14(세 도구 모두 `_path_problem` 경유). 수락 시험 AT-NL-20b(이미지 NFC/NFD 양방향), AT-NL-21(세 도구 × 다른 직원 NFC·NFD), AT-NL-32(사진 포함) |
| NL-R1-04 429 재시도 시험이 쓰기를 지정하지 않음 | 수용 | AT-NL-09~11이 GET만으로 통과할 수 있었다. 쓰기 재전송은 같은 본문·한도 2회 차감·실제 변경 1회를 관측해야 하고, 429가 아닌 쓰기 오류의 재전송 0회도 지금 동작(`unknown`·`UnknownChange`) 보존으로 확인해야 한다 | spec AC-06(같은 본문, 429 아닌 오류 재전송 0). 수락 시험 AT-NL-09b(PATCH 429→200), 09c(500·409·시간 초과 재전송 0), AT-NL-10(GET·PATCH 각각) |

## 2회차 (2026-12-04)
- 대상 planHash `3009f08740015dfe999707b0f246ed6802d6cc15172106d3d0cb364a956628f5`(2판, 커밋 `55404dd`)
- 판정: BLOCKED(차단 1건). 처리: 수용, 3판으로 고침.

| 지적 | 판단 | 근거(계획 담당 확인) | 고친 곳 |
|---|---|---|---|
| NL-R2-01 삽입 증명이 표 외형만으로 id를 확정함 | 수용 | `execute_change`의 append는 PATCH 응답 id 수가 입력과 다르면 `appended_children_proof`·`response_prefix_proof`의 결과로 `inverse['block_ids']`를 확정한다(`api.py` 1838~1851)[확인]. 증명이 실패하면 `incomplete`·`ok` false·`status` `unknown`으로 간다(1852~1854)[확인]. 2판의 외형 대조로는 같은 자리의 다른 내용 표를 내 블록으로 잘못 확정할 수 있다 | spec AC-10(두 증명 경로에서 표 후보는 행 수·순서·칸 글까지 맞을 때만 인정, 아니면 기존 불완전 갈래). 수락 시험 AT-NL-15c 고침(행까지 맞는 성공), 15d(칸 글·순서·행 수 다름·행 읽기 500 → 미확정·되돌리기 0회), 15e(`response_prefix` 경로). handoff TASK-01 (2) |

## 3회차 (2026-12-04)
- 대상 planHash `bf7b7755e018088cd8203e703fdcc13b7e92ff7a8e57fe885b1423ab6b30145c`(3판, 커밋 `4256be9`)
- 판정: APPROVED(권고 1건). 처리: 계획 본문은 3판 그대로 두고, 권고를 시험 작성 지침으로 받아들인다.

| 지적 | 판단 | 근거·처리 |
|---|---|---|
| NL-R3-01 AT-NL-15e의 음성 사례만으로는 행 대조 때문에 실패했는지, 앞선 검사(작성자·시각 등)에서 일찍 실패했는지 구별할 수 없음 | 수용(시험 작성 지침) | `response_prefix_proof`(`api.py` 1711행~)는 행 대조 전에 다른 검사를 한다[확인]. 구현 담당은 AT-NL-15e를 코드로 옮길 때 **같은 입력 조건으로 양성 대조**도 함께 둔다. 행 내용이 맞으면 `response_prefix`가 성공(`verification.method` = `response_prefix`)해야 한다. 칸 글 하나만 바꾸면 표 행 GET이 일어난 **뒤에** 실패해야 한다(가짜 노션 기록으로 행 GET 1회를 확인). 기대값(15d와 같은 실패 결과)은 바뀌지 않으므로 수락 시험 본문은 고치지 않는다. 검증 때 이 양성 대조가 있는지 확인한다 |
