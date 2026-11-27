## 검증 판정: HEJO-EQUIP TASK-05 / 사장 대화 도구 범위와 도구 검색 병행

1. **판정:** 부분 완료. AC-27~34는 충족했다. AC-35(수준 4, 사장 자연 대화에서 실제 일정 생성)는 관측 대기다. 고위험 변경에서 필요한 증거 수준 4에 아직 도달하지 못해 완료로 판정하지 않는다.
2. **검증 조건:** 교차 모델(구현 Sonnet 5.5, 검증 이 대화 Opus 5.5). 설계도 이 대화가 했으므로 4.2를 따로 판정했다. 계획 사전 검토는 다른 모델이 3회 했다(plan-review.md).
   - 검토 대상: 운영 저장소 main 로컬 커밋 `274a2fbce2d259048e95cc91d85e8f4bf5065cd9`(부모 `38ca4843`), 구현 작업 트리 `../.worktrees/hermes-hejo-jino-equip5-20261127`, 실행본 `~/.hermes/plugin-store`.
   - 보고 커밋: hejo 저장소 `486567713c02c60958628947d1208d6d927f1248`.
3. **설계 적합성(4.2):** 적합하다.
   - 범위 계산이 공항 시설 한 곳(`hermes_governance/tool_scope.py` `resolve`)에 있다.
   - 요청 쪽(`owner_context._personal_direct_llm_request` → `restrict`)과 실행 쪽(`approval._tool_execution_guard_inner` 맨 앞 `execution_problem`)이 같은 함수를 부른다.
   - 옛 계산 자리(`owner_context` 허용 목록·위키·카드·`paseo`, `readonly_request` 허용 계산, `approval`의 중복 허용 목록과 위키 검사, `_wiki_direct_llm_request`)는 같은 변경에서 지워졌다(diff 확인).
   - 안내 목록은 본체 공개 함수(`assemble_tool_defs`·`bridge_tool_schemas`)로 다시 만들며 본체는 고치지 않았다.
   - 범위 계산이 실패하면 실행을 막고, 목록 재생성이 실패하면 열쇠만 남긴다(AC-31).
   - 지시서·명부·직원 설정은 바뀌지 않았다.
4. **직접 확인한 것**
   - 수락 시험 `test_tool_scope.py`·`test_tool_scope_off.py`를 직접 다시 실행했다(`run-kit.sh cand verify-scope team-delegation …`): 22 passed, 종료 0. 수준 2.
   - 운영 커밋의 실행본 미러 16개가 실행본과 바이트 동일하다(`cmp`).
   - AT-EQ-34 증거 `.build/equip5/at-eq-34-result.json`: 12곳(직원 6명 × hejo·slack) 모두 같은 집합이고 열쇠가 이름별 1개, problems 0이다.
   - 기준값 `baseline-off.json`(13:16:31)은 보관(13:16:40)과 재시작(게이트웨이 시작 13:16:47) 전에 교체 전 실행본으로 만들었다. 독립 기대값 조건(R2)을 충족한다.
   - 집행 담당 직원 hejo 기준값에는 `personal_work_bundle`·`personal_work_rollback`이 보이는 도구로, `calendar_direct_mutation`이 드문 도구 표로 들어 있다(11/26 동작과 같은 경로). 수준 3.
   - 재시작 뒤 13:10~13:59 게이트웨이 로그의 ERROR는 기준 문장 `hejo_primary_unavailable` 1건뿐이다. 범위 계산 경고 0.
   - 집행 담당 직원 12:18 스레드에는 새 대화가 없다(세션 1개, 메시지 3개). AT-EQ-35는 아직 관측할 수 없다.
   - 구현 보고의 전체 시험 비교(후보에만 있는 실패 0), mutation 6종 검출, `airport-check`·`make-starter --check` 종료 0은 로그 근거로 수용한다.
5. **지적**
   - V-1(비차단, 처분 불필요): `test_single_button_contract` 가짜 환경에서 `tool_scope.execution_problem`을 비운다. 이 시험의 대상은 승인 다리이고, 범위 검사는 `test_tool_scope`가 mutation으로 검증하므로 이 대역은 적절하다. 수락한다.
   - V-2(비차단, 처분 불필요): AT-EQ-29 4~7번(아침 보고·예약 상태·마감 감시·보고 도구)은 처리기 자체의 실행 종류 검사로 막힌다. 이 검사는 처리기 안에 있어 `tool_call` 재진입 경로에서도 같이 걸리므로 갈음은 충분하다. 수락한다.
   - V-3(기술 부채, 기록만): `project_consult`는 열쇠를 남기지만 안내 목록을 범위로 다시 만들지 않는다. 실행은 `project_consult.guard`(사전 도구 훅)가 막으므로 권한 구멍은 아니다. 모델이 범위 밖 이름을 볼 수 있다는 표시 문제만 남는다.
   - V-4(비차단, 수락): 집행 담당 실행 검사가 요청 범위와 같아졌다. 범위 설정이 없는 홈에서는 `calendar_direct_mutation`·`apple_notes_direct_mutation`·연결 앱 도구가 막힌다. 이 도구들은 그 홈의 기준 요청에도 없던 것이라 AC-30 허용 범위 안이다. 운영 6명에는 영향이 없다(AT-EQ-34).
6. **기획설계로 넘긴 것:** 없음.
7. **미검증 범위와 남은 위험**
   - AT-EQ-35(아래 8).
   - 본체 내부 함수(`_get_platform_tools`·`_resolve_active_context_length`)에 기대는 부분은 본체가 바뀌면 열쇠만 남는 형태로 물러난다(AC-31, 경고 1줄). 본체 갱신 뒤 로그의 "could not rebuild the tool_search listing" 경고로 감지한다.
   - 롤백 보관본(0700 임시 폴더, `.build/equip5/backup-location.json`)은 AT-EQ-35 판정 뒤 지운다.
8. **미완료 원인 분류:** 환경·외부 요인. 수준 4 증거는 사장의 자연 대화에 달려 있다.
   - 완료 조건: 사장이 12:18 스레드에 "다시 해"를 보내면 세 가지를 확인한다.
     - (가) 그 턴에 `tool_search`/`tool_call`로 캘린더·개인업무 쓰기 도구가 불렸다.
     - (나) 결과가 생성 완료다(일정 식별자, 쓰기 1회 이상).
     - (다) 사장이 원래 요청과 일시·제목이 같은 일정을 확인했다.
   - 증거에는 제목·참석자·링크를 쓰지 않는다. 통과하면 완료로 바꾸고, 현재 명세 `docs/spec/current/staff-access.md`에 도구 범위 한 곳·실행 차단 계약을 반영한 뒤 푸시 승인으로 간다.
9. **현재 명세 반영 요청:** 완료 판정 뒤에 한다(REQ-EQ-06·07).

---

## 재판정: AT-EQ-35 관측 (2026-11-27)

1. **판정:** 완료. 검증 조건은 교차 모델이며, 앞 판정 2·3·5절은 그대로 쓴다.
2. **관측(읽기 전용, 수준 4):** 사장의 자연 대화(집행 담당 직원 hejo DM 새 스레드, 13:36 세션)를 확인했다. 원래 12:18 스레드가 아니라 새 스레드지만, 자연 대화이고 같은 요청이므로 같은 관측으로 본다.
   - (가) 그 턴에서 `tool_describe` 뒤 `tool_call(calendar_direct_mutation)`을 불렀다.
   - (나) 결과가 생성 완료다: `action` create, `ok` true, `mutation_calls` 1, `approved` true, 결과 `after`에 `eventIdentifier`·`calendarItemIdentifier` 있음, `undo_key` 있음. 같은 세션의 `gmail_direct`는 `tool_call`로 읽기만 했다(`mutation_calls` 0).
   - (다) 사장 확인: "정상작동한다"(2026-11-27).
   - 로그: `offered tools (visible 18, warehouse 57)` INFO, WARNING 없음. `tool scope could not` 경고 0건.
   - 제목·참석자·링크는 기록하지 않았다.
3. 이 관측으로 4단계 AT-EQ-23도 닫는다(4단계 판정 "부분 완료"를 완료로 바꾼다).
4. **현재 명세 반영:** `docs/spec/current/staff-access.md`에 대화별 도구 범위 원본 한 줄과 도구 검색·실행 검사 규칙 두 줄을 넣었다.
5. **정리:** 롤백 보관본 임시 폴더를 지웠다.
6. **남은 것:** 푸시 승인. 지적 V-3(`project_consult` 안내 목록 미축소)은 기술 부채로 남는다.

### 재판정 보충: 원래 스레드 관측 (2026-11-27)
- 재판정 2절은 13:36 새 스레드 세션을 근거로 들었다. 원래 12:18 스레드에도 13:32:47 "다시해" 턴이 있었고, 이 턴도 같은 합격 조건을 충족한다.
  - 경로: `tool_describe(personal_work_bundle, calendar_direct_lookup)` + `skill_view` → `tool_describe(calendar_direct_mutation)` + `tool_call(calendar_direct_lookup)` → `tool_call(calendar_direct_mutation)`.
  - 결과: create, ok, `mutation_calls` 1, approved.
  - 응답 시간 32.5초, 모델 호출 4회.
- 판정(완료)은 바뀌지 않는다. 근거 세션을 이 턴으로 바로잡는다.
