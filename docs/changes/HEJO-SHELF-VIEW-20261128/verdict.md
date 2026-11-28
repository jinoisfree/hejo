## 검증 판정 1: HEJO-SHELF-VIEW-20261128 / TASK-01~05 (2026-11-29)

1. **판정: 부분 완료.** TASK-01~05의 코드·시험은 설계대로이며 차단 구현 결함은 없다. 다만 설계 결함 F1(직원별 도구 정의)이 요구를 충족하지 못한다. 서버 적용 TASK-06(고위험)과 사장 확인(AT-SV-50·51)도 남았다.
2. **검증 조건**: 교차 모델(계획·검증 Claude Opus 5.5, 구현 Claude Sonnet 5.5). 다른 모델이지만 **같은 제공자**다. 같은 대화에서 검토하되 handoff·impl-report·실제 변경을 다시 읽었다. 검토한 코드 상태는 다음과 같다.
   - 운영 team-kit `hermes-hejo-jino-shelf-20261128` `c0f56aca`(TASK-01 `11b00535`)
   - 공개 `hejo-shelf-public-20261128` `4366112`(TASK-03 `f6612a5`, PROFILE-FIX 병합 `3b7147a`)
   - 운영 문 줄 `hejo-shelf-ops-20261128` `392c23f`
3. **설계 적합성(4.2)**
   - 칸·원본은 spec 0절대로다. 쉬운 설명 원본은 각 파일 옆, Hermes 기본 것은 시설 쪽지 `hermes_easy.json` 하나다. 형식 검사는 `easy_text.problems()` 한 곳이고, 문은 검사·투영만, 앱은 메모리만 쓴다. 두 번째 원본은 없다.
   - **결함 F1(설계 오류, 요구 불변)**: spec 1판 REQ-SV-02 AC-01은 직원 도구를 "출입증 중 팩 칸의 도구"로 정했다. 운영 명부는 직원 6명 중 5명이 직책 칸만 가지므로, 직원 카드의 "꺼낼 수 있는 도구"가 비게 된다. 실제 등록은 홈의 팩 설정(없으면 모든 팩)과 `tool_granted`가 정한다(`app_registry.AppContext`·`pack_selection.PackContext`). 사장의 목적인 "직원이 꺼내 쓰는 도구를 본다"를 충족하지 못하므로 spec 2판에서 실행 규칙 그대로로 고쳤다(AT-SV-07b 추가).
   - 설계와 달라진 점 D1~D7은 모두 수락한다.
     - D1: `_skill_catalog`가 직원 홈에 파일을 만드는 사실을 시험으로 발견해, 공개 조각으로 다시 짰다. Hermes 목록과 같은지 비교하는 시험이 있다.
     - D3: 서버 반영 전 `airport-check` 실패를 피하려고 저장소 원본을 기준으로 삼았다.
     - D4: PROFILE-FIX 커밋 병합(추측 합치기 없음).
     - D5: 기존 고정값 갱신은 새 항목·새 판 때문에 필연이고, 수락 시험 기대값이 아니다.
4. **직접 확인한 것**(증거 수준 3)
   - 수락 시험 명세는 기획 커밋 `d41b27b` 뒤 구현 담당이 바꾸지 않았다(`git diff`). 이번 2판 수정은 계획 담당이 했다.
   - 공개 `tests/acceptance/test_shelf.py`·`test_deadlines.py`·`test_deadline_close.py`: 60 통과. 이로써 `gate/command.py` 통합 뒤에도 마감 동작이 보존됨을 확인했다.
   - 운영 문 줄 `test_shelf.py`: 처음 1회는 26 오류(시작 실패)였고, 이어 3회 연속 27 통과. 직전 실행과 겹친 환경 문제로 보며, 미확정 불안정으로 기록한다.
   - team-kit `test_shelf_easy.py`·`test_shelf_list.py`: 29 통과. 시스템 Python으로는 수집이 안 되고 Hermes 런타임 Python과 `.build/shelf/env.sh` 경로가 있어야 한다.
   - 앱 단위 시험: `4366112`에서 다시 빌드했다. `.build/app-tests --shelf`는 `AT-SV-20..28 SHELF PASS`·`APP_TEST_OK`(종료 0)다. 전체 `unit()` 실행은 shelf 시험을 지난 뒤 `AT-PG-08 interruption fixture running`에서 멈췄다. 이 시험(`PostGroupTests.swift`)은 기준 `8d623e3`과 바뀌지 않았고 바깥 Python 보조 프로세스가 뜨지 않은 경우라 이번 변경과 무관하다. 구현 담당 실행에서는 통과했으며 환경성으로 기록한다.
   - 코드 읽기:
     - `gate/shelf.py` `public_document`: 버전·모양·길이·중복·참조·도구의 칸을 검사하고 모르는 키를 버린다. 로그에는 개수와 이유 코드만 남는다.
     - team-kit `shelf.py`: 사본 규칙 없이 기존 함수를 쓴다.
     - 앱 상태 문구·제목·안내 줄이 spec과 글자 그대로 같다.
   - 캡처 `shelf-light.png`·`card-dark.png`를 눈으로 확인했다. 잘림·겹침이 없다.
   - 사장 훑어보기 표 표본: "~해요" 말투, 짧은 문장이다. 공개 저장소에는 없다.
5. **지적**
   - V-1(차단, 기획설계): F1. 위 3절. spec 2판 REQ-SV-02 AC-01, AT-SV-07b. 구현 보완이 필요하다.
   - V-2(비차단, 구현): team-kit `shelf.py` `build`가 `ID`에 맞지 않는 스킬 이름을 조용히 건너뛴다(`continue`). 대체가 조용하다. 보완 때 건너뛴 개수를 오류 없이 셀 수 있게 하거나, 이름 규칙을 문서 규칙과 맞춘 이유를 주석으로 남긴다. 숨긴다면 그 사실을 시험에 둔다.
   - V-3(비차단, 구현): 공개 브랜치는 PROFILE-FIX `d8336b4`만 합쳤다. PROFILE-FIX의 이후 커밋(`1edbdf9`·`8efaf34`, PROFILE-FIX 판정 3의 대상)을 합치고 앱 시험을 다시 돌려야 푸시할 수 있다.
   - 기술 부채: `gate/connection_runtime.py`의 별도 하위 프로세스 실행(D7). `scripts/test.sh`에 짧은 `--basetemp`가 없다.
6. **기획설계로 넘긴 것**: F1은 spec 2판으로 처리했다. F2(조립 장부 보호 해시 `SKILL.md` 5건)는 TASK-06 지시서에 사전 조치로 넣는다(선례 `2894058b`). F3(`employee-google-workspace` 출처 판정)은 TASK-06 확인 항목으로 둔다.
7. **미검증 범위·남은 위험**: AT-SV-40~43(서버 적용·재시작·설치된 문 탐침), AT-SV-50(사장 훑어보기), AT-SV-51(새 앱 확인), F1 보완 후 실제 홈 도구 개수, `_SKILL_LIST`가 앞으로 Hermes 갱신 때 어긋날 위험(비교 시험 하나가 지킴).
8. **미완료 원인 분류**: 설계 오류(요구 불변) — F1. 완료까지 남은 조건은 다음과 같다.
   1. F1 보완 구현과 AT-SV-07b. 기존 AT-SV-07의 도구 기대값도 2판 규칙으로 바꾼다.
   2. V-2·V-3.
   3. 사장 AT-SV-50.
   4. TASK-06(F2 사전 조치 포함)과 AT-SV-40~43.
   5. 앱 릴리스 뒤 AT-SV-51.
9. **현재 명세 반영**: 완료 판정 뒤에 한다.

---

## 검증 판정 2: HEJO-SHELF-VIEW-20261128 / 보완 1 (2026-11-29)

1. **판정: 부분 완료**(구현 쪽 지적 해소). 남은 것은 사장 훑어보기 AT-SV-50, 서버 적용 TASK-06(고위험), 앱 릴리스 뒤 AT-SV-51이다.
2. **검증 조건**: 교차 모델(같은 제공자), 같은 대화 검토. 대상 커밋:
   - 운영 team-kit `457f8d41f5510754684ad777ce51c98b97888b06`
   - 공개 `ab5e6fd173a35cf9563fcb7a5cf6c992cad8dea4`
   - 운영 문 줄 `392c23f`(변경 없음)
3. **설계 적합성**: spec 2판 REQ-SV-02 AC-01을 충족한다. `registered_tools`는 실행 쪽 `scoped_context` → `PackContext`/`AppContext.register_tool`을 그대로 거치고, 규칙 사본이 없다.
   - 실행 쪽 변경은 선택 인자(`home`·`packs`)만 더했고 기본값은 이전 동작이다.
   - 팩 설정이 없을 때 실행 쪽은 거르지 않는다. 목록은 `PackContext(전체)`로 감싸 플랫폼을 거르는데, spec 2판의 "플랫폼에서 못 쓰는 팩 제외"와 같다. darwin 서버에서는 결과도 같다.
   - 두 플러그인 합집합은 실제 등록 경로(둘 다 같은 팩 도구를 등록 시도)와 맞다.
   - 한 직원의 팩 설정이 깨지면 문서 전체가 `invalid_pack_selection`이 된다. AC-05의 부분 문서 금지와 맞는다.
   - `enabled: []`면 도구 0개다(실행과 같음).
4. **직접 확인**:
   - team-kit `test_shelf_easy`·`test_shelf_list`·`test_pack_selection`·`test_app_registry`: 50 통과.
   - team-kit 전체 로그: 11 실패가 기준과 같은 집합이다(메시지 잘림만 다름).
   - `live-shelf-1b.json`의 직원별 도구는 67·21·63·67·17·29개다(이전 0~2). `easy:false`는 직원이 만든 7권뿐이다.
   - 공개 브랜치: `8efaf34` 포함, 판 0.2.13/15, 작업 트리 깨끗. 앱 `--shelf`·`unit()` 로그 `APP_TEST_OK`. 문 로그 736 통과·5 실패(기준 부분집합).
   - V-2: 건너뜀 이유가 주석·시험으로 고정됐다.
5. **지적 처분**: V-1·V-2·V-3 해소(수락). 새 차단 지적 없음.
6. **남은 조건**:
   1. 사장 AT-SV-50.
   2. TASK-06: F2 보호 해시 5건 사전 조치와 F3 확인을 포함해 계획 담당이 별도 지시한다.
   3. 운영 저장소 team-kit 커밋과 공개·운영 문 줄 커밋의 반영 경로를 TASK-06에서 함께 정한다.
   4. 앱 릴리스와 AT-SV-51.
