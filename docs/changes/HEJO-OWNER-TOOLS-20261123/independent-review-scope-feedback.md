# HEJO-OWNER-TOOLS scope-feedback 제품 delta 독립 추가 검토

- 날짜: 2026-11-23. 요청: 릴리즈 총괄(작업 4170ef93). 기존 [독립 검토](independent-review.md)는 그대로 둔다.
- 검토자: Claude Opus 5.5(`claude-opus-5-5`), HEJO-TELEGRAM 계획·검증 대화. 읽기 전용(비밀 파일·금고·운영 변경·제품 변경·커밋·푸시 없음). 시험은 다시 실행하지 않았다(소스·패치·로그 대조).
- 독립성: 이 delta(handoff·구현·시험)의 작성에 참여하지 않았다. 앞선 결합 후보 검토의 R3 권고가 이 delta의 계기다.
- 대상 해시(직접 계산):
  - `patches/task02-teamkit.patch` `5b5f3a5a1cfb0e7b9a3d440241745932a30f408083e6b1b7ad5d6acc2d7be017`
  - `patches/task03-teamkit.patch` `92acae77372fd74d5cf0022c21e049b36e51e6938c6e623b9e755e77159a5585`
  - `patches/review-tests.patch` `55abf9b361f910d0dd9ee00a09ed7d081f2722659ae176ad27a2367c2cbc4b7b`
  - `patches/scope-feedback.patch` `c8f73373dbde0bfe2586a48d7d3518c9dfbfb95273d7696becfcd566a6e6ffb0`
  - `handoff-scope-feedback.md` `6103e7dffcb8c900735d4e229df140704280d2f4248baa7dea066ae7080d6599`
  - `impl-report-scope-feedback.md` `2bea81ecf1369c42223b41cbafb39510b28b902b66f4638a9756a7af0f022c05`
  - `deployment-plan.md` `d2e1954779eec4962b68adbac70ac07d291728c1694d10eedb8d43f84e1e7601`
- 대조한 원본: 운영 저장소 team-kit `lib/hermes_facility/app_connect.py`의 `run`(checkpoint 정의 575-579행, 자격 단계 638-652행, scope 단계 676-718행, 예외 처리 751-759행), hejo 앱 `ConnectionsWindow.swift` `submit()`(193-198행).

## 판정

**통과(차단 지적 없음), 확인 요청 2건.**

## 확인한 점

1. **Notion만 checkpoint를 매핑 판정 뒤로.** 원래 checkpoint는 scope 목록 조회 전에 모든 서비스에서 불렸다(652행). 패치는 Notion에서만 이 호출을 건너뛰고, 목록 조회 → 매핑 완전성 판정 뒤에 부른다. 불완전하면 checkpoint 없이 SCOPE_INVALID + input_error + hint로 돌아간다. 다른 서비스는 호출 위치·조건이 같다. `selected_options` 계산을 위로 올린 것은 부작용 없는 순수 계산이라 다른 서비스 결과를 바꾸지 않는다(원래 안쪽 계산과 같은 입력).
2. **오류 전 저장 없음.** checkpoint는 `supplied and not change and not reuse_saved`일 때만 draft를 쓴다(575-579행). 새 반환은 checkpoint·commit 앞이라 자격·journal·config가 그대로다. 자격 실패 경로의 checkpoint(647행)는 바뀌지 않았다(원래 동작 유지).
3. **명시 scopes 제출.** 새 분기는 `scopes is None`일 때만 작동한다. 사용자가 목록에서 고른 scopes를 보내면 기존 검증(SCOPE_INVALID·트랜잭션)으로 간다.
4. **동반 제출.** 앱의 `submit()`은 단계 사이에 `values`를 비우지 않고(응답 오류 catch에서만 비움) scope 선택을 같은 `values`에 더해 보낸다. 따라서 자격을 넣은 뒤 이 오류를 받고 목록에서 고르면 자격과 scopes가 함께 다시 온다.
5. **resume·부분 누락.** `record.phase=='choosing'`이면 selected가 draft에서 오고, 불완전하면 draft를 건드리지 않고 같은 설명을 돌려준다. 부분 누락에서 `selected`(응답)는 매핑된 것만, 저장 범위는 그대로다.
6. **증거.** PASS 83(R3 36 포함 matrix 76·명시 scopes 4·자격 동반 2·격리 1), 설명 제거·checkpoint 원위치 mutant가 각각 FAIL 38·2로 검출(보고·로그 일치). 네이티브 모델이 `input_error`를 소비함(창 검증 아님).
7. **적용·복원.** 순서 TASK-02 → TASK-03 → review-tests → scope-feedback, 네 패치 해시 기록, 새 패치는 기존 11개 파일 안(`app_connect.py`)만 바꾸므로 archive·복원 대상 11개 유지 — 맞다.

## 확인 요청

- **S1.** Notion 새 연결(change 없음)에서 사용자가 새 토큰을 넣었고 기존 범위가 없거나 완전한데 `adapters.scopes`가 예외(네트워크 등)를 내면, 원래는 그 전에 토큰이 draft로 저장됐지만 이제는 저장되지 않는다(예외는 751-759행에서 NETWORK 등으로 응답). 앱이 `values`를 유지하므로 다시 누르면 같이 가지만, 앱을 닫았다 열면 토큰을 다시 넣어야 한다. 의도된 "오류 전 저장 없음"의 범위로 받아들일지 처분해 달라(차단 아님).
- **S2.** 4번의 `values` 유지는 소스 읽기로만 확인했다. 실제 연결 창에서 "기존 범위 확인 불가" 안내 뒤 목록 선택 → 제출 때 토큰이 함께 가는지 수준 3 확인 때 같이 봐 달라.

## 미검증 범위

시험·mutant 재실행, 실제 관제 창, 운영 Notion 계정·선택값, 운영 적용·재시작·복원 실행, `test_app_connect.py` 전체.
