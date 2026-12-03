# HEJO-DIAG-REQUEST 수락 시험

명세: [docs/changes/HEJO-DIAG-REQUEST-20261203/spec.md](../../docs/changes/HEJO-DIAG-REQUEST-20261203/spec.md). 코드 시험은 운영 team-kit `tests/test_pack_liaison.py`(가짜 목록표·가짜 명부·임시 `HERMES_HOME`)에 둔다.

| ID | AC | 시험 | 기대 |
|---|---|---|---|
| AT-DR-01 | AC-03 | 가짜 목록표에 팩 A(`tools: [a_req, a_read]`, `liaison_tools: [a_req]`)와 팩 B를 두고 켜진 팩을 `[B]`로 해서 `PackContext.register_tool(name='a_req')`를 부른다 | 아래 문맥의 `register_tool`이 1번 불린다. 기준 커밋에서는 0번(실패)이다 |
| AT-DR-02 | AC-04 | 같은 문맥에서 `a_read`, 그리고 B에 없는 다른 팩의 창구 아닌 도구를 등록한다 | 둘 다 None, 아래 문맥 호출 0번 |
| AT-DR-03 | AC-04 | `unavailable=True` 문맥에서 `a_req`를 등록한다. 비-macOS로 꾸민 플랫폼에서 기존 플랫폼 제외 도구도 등록한다 | 둘 다 None |
| AT-DR-04 | AC-01 | `read_packs`에 `liaison_tools`가 목록이 아닌 경우, 문자열이 아닌 원소, `tools`에 없는 이름, 중복을 각각 준다 | 각각 `ValueError` |
| AT-DR-05 | AC-02 | 실제 `hermes_packs/`를 `read_packs`로 읽는다 | 진단 팩 `liaison_tools == ['team_diagnosis_request']`, 그 밖의 팩에는 `liaison_tools`가 없다. `generate_catalog()` == `catalog.json` 바이트 |
| AT-DR-06 | AC-05 | 가짜 명부·설정으로 team-kit 등록부의 진단 요청 등록을 돌린다(켜진 팩에 진단 없음). 경우는 넷이다: (가) 고객 응대 출입증 + 사용 설정 + 요청자 목록, (나) 출입증 없음, (다) 사용 설정 false, (라) 요청자 목록에 없음 | (가)만 `team_diagnosis_request` 등록, (나)~(라)는 미등록 |
| AT-DR-10 | AC-07·08 | 서버 적용 뒤 실행 원본 코드·각 프로필 설정으로 등록 필터를 재현한다(실행 원본 `catalog()`·`selected()`·`PackContext`, 쓰기 없음). 적용 전 `before.json`과 비교한다 | 고객 응대 직원 `team_diagnosis_request` True. 업무 직원 True(그대로). 그 밖의 도구 집합 차이는 고객 응대 직원의 이 도구 하나뿐 |
| AT-DR-11 | AC-07 | 재시작 뒤 `hermes-plugin-store --check`, 연결 줄, gateway·errors·고객 응대 직원 로그를 확인한다 | 검사 0. 모든 플랫폼 연결. 새 오류 0. `diagnosis request registration failed` 0 |
| AT-DR-12 | AC-10·11 | 기억 교체 대본 실행(MEMO-TIDY 방식) | 사전 해시 일치. 교체 뒤 22항목, 바뀐 index [11, 13, 20], 권한 600, 결과 sha256 = ops-targets 기대값 |
| AT-DR-13 | AC-11 | 교체 뒤 파일 검사 | "진단 요청 제안" 0건. 새 문장 각 1번. 잠금 파일 형식·권한·inode 그대로. history.jsonl 해시·수정 시각 그대로(바뀌면 독립 변경으로 보고) |
| AT-DR-20 | REQ-DR-05 | 사장 관측(선택) | 다음 예상 밖 도구 오류 때 직원이 묻지 않고 진단을 요청한다 |
