## 검증 판정: HEJO-HERMES-FOLLOW-20261202 / 1회차

1. **판정: 미완료.** TASK-01(비교 도구와 정리 전 측정)은 충족했다. 핵심 요구 REQ-HHF-04 AC-03(후보판 차이 0)과 TASK-02~04는 미실행이다. 구현 담당은 인계서 6·10절의 멈춤 조건에 따라 멈췄고, 그 판단은 맞다.
2. **검증 조건:** 교차 모델(구현 codex/gpt-6.2-sol, 검증 Claude). 검토한 코드 상태는 worktree `../.worktrees/hejo-hermes-follow-public-20261202`, 브랜치 `hejo-hermes-follow-public-20261202`, 커밋 `8eaed114cb763be471acf9d619b74cfa5c15b178`(기준 `3546d2c`)이다.
3. **설계 적합성(4.2): 설계 결함.** 설계는 공식판 차이를 "모듈 주소 4개 + 시험 정리"로 보았다. 그러나 후보판은 앱→보조 직원 수신 경로를 거부한다. 따라서 이 설계만으로는 REQ-HHF-01 AC-03과 약속 "글이 맞는 직원에게 간다"를 충족할 수 없다.
   - [확인] 후보판 `gateway/session_ingress_context.py` `_binding`: 기본 프로필 처리기(`_make_default_profile_message_handler`, `profile=None`)로 들어온 글은 runtime 프로필을 `profile_routes`·`/p/<profile>/` 생산자(`webhook`·`api_server`·`msgraph_webhook` 고정 목록)·relay로만 바꿀 수 있다. 그 밖에서 `source.profile`이 기본과 다르면 `profile_mismatch`로 거부한다.
   - [확인] 공식판이 보조 프로필 글을 받는 길은 그 프로필 어댑터의 처리기다(`gateway/run_adapters.py` `_make_profile_message_handler`·`_make_profile_busy_session_handler`, `native_callback(..., profile_name)`). 이 길에서는 인가도 그 프로필의 허용 목록으로 한다.
   - [확인] 공개 설치 도우미의 보조 프로필 블록은 `FORWARDER = {"enabled": True, "extra": {"role": "forwarder"}}`(`install/hejo-install:62`)이고, 허용 목록이 없다.
   - 결론: 공식판 계약 안에서 해결하려면 수신 분배 구조(`gate/adapter.py` 수신 3곳)와 설치 블록이 바뀐다. 이는 ARCHITECTURE 4절 "앱이 보낸 글은 대상 직원 id를 `source.profile`에 찍어 그 직원 홈에서 처리한다"의 실제 방법 변경이다. 또 승인 범위 밖(`install/`)이고 권한 경로라서 사용자 결정이 필요하다.
4. **직접 확인한 것:**
   - `scripts/test_hermes_compare.py -v`(후보판 venv): 종료 0, 4개 통과. 로그는 `/tmp/hhfv/tool-tests.log`이며 판정 뒤 지운다.
   - 정리 전 결과표 `.build/hermes-follow/measured-before/compare.md`를 읽었다(종료 1, 보류 15건, 경고 5건).
   - 수신 거부 증거 `.build/hermes-follow/ingress-confirmed/{probe.json,candidate-000.log}`: `AuthorityRefusal: profile_mismatch`, 기준판은 `delivered: 4`·종료 0.
   - 위 공식판 코드 위치를 직접 읽었다.
   - 도달 증거 수준: 3(두 판 실제 Hermes 실행, 모델 응답만 대역)을 TASK-01 범위에서 확인했다.
   - 커밋 `8eaed11`의 변경은 `scripts/` 3개 파일과 impl-report뿐이다. `gate/`·`schemas/`·`app/`·`install/`·`hub/`·`tests/acceptance/` 변경 0은 보고와 일치한다.
5. **지적:**
   - V-1 · 위치: 설계 전체(design 2·4절, spec 범위) · 기준: REQ-HHF-01 AC-03, 약속 "맞는 직원에게" · 근거: 위 3절 · 등급: 차단 · 보낼 곳: 기획설계.
   - V-2 · 위치: `scripts/hermes_compare.py` `comparison()` · 기준: REQ-HHF-03 AC-04 "약속 묶음 목록의 시험이 결과에 없음 → 관측 못함" · 근거: 파일 단위 약속(`PROMISE_FILES`)은 기대 노드 목록이 없다. 그래서 파일 안 일부 시험이 사라지거나 이름이 바뀌어도 남은 시험이 통과하면 보류되지 않는다(파일 전체 수집 실패는 잡힌다) · 등급: 비차단 · 보낼 곳: 구현(약속 파일의 기준판 노드 집합을 기대 목록으로 쓰기 등).
   - V-3 · 위치: `tests/acceptance/test_discord.py` 두 시험 · 기준: REQ-HHF-04 AC-03(전체 `후보판만 실패` 0) · 근거: 원인 미확정 · 등급: 차단(최종 판정 때) · 보낼 곳: 구현(다음 계획의 TASK-03에서 원인 분류).
6. **기획설계로 넘긴 것:** V-1. 수신 분배 방식 선택, 설치 블록 변경, 위험도 재분류, ARCHITECTURE 4절 표현 갱신.
7. **미검증 범위와 남은 위험:**
   - 보조 프로필 어댑터 처리기로 넘기는 방식이 기준판 `ebb026eef8`에서도 같은 결과를 내는지는 미확인이다.
   - 기존 설치(보조 프로필 블록에 허용 목록 없음)의 갱신 경로는 미설계다.
   - Discord 두 차이의 원인은 미확정이다.
   - `scripts/test.sh`(앱 포함)는 미실행이다.
8. **미완료 원인 분류:** 설계·계약 오류(요구 불변). 공식판의 수신 인가 계약 변경을 설계가 놓쳤다. 완료까지 남은 조건: 사용자 결정 → 설계 3판(수신 분배·설치 블록·위험도 고위험) → 계획 검증 → TASK-02~04 → 재검증.
9. **현재 명세 반영 요청:** 없음(미완료).
