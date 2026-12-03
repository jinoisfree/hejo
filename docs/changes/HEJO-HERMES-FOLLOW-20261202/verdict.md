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

## 검증 판정: HEJO-HERMES-FOLLOW-20261202 / 2회차

1. **판정: 부분 완료.** TASK-01b·02와 TASK-03(수신 분배·설치)이 구현됐다. 남은 것: 차단 2건(V-4·V-5), AT-HHF-21, TASK-04·05.
2. **검증 조건:** 교차 모델(구현 codex/gpt-6.2-sol, 검증 Claude). 대상은 worktree 브랜치 `hejo-hermes-follow-public-20261202` 커밋 `4a8b30cc047a5d0e0fb3ad3770c2d3af627dcd79`(이전 `8eaed11`)이다.
3. **설계 적합성(4.2):**
   - 수신 분배 설계(3판 2a)는 후보판 계약에 맞는다. 받는 어댑터가 `build_source`부터 만들어야 한다는 점은 구현 담당이 찾아 반영했다(후보판은 출처 어댑터도 대조한다).
   - 설계 결함 두 가지를 확인했다.
     - (가) 후보판의 닫힌 메타데이터 계약(V-5).
     - (나) AT-HHF-24 "사장이 고친 값"이 새 설치(영수증 없음)에도 적용되는 것처럼 읽혀, 기존 AT-HF-28·38(설치 전 보조 블록을 영수증에 남기고 제거 때 되돌림)과 충돌했다(V-4).
4. **직접 확인한 것:**
   - 후보판·기준판 각각 임시 아카이브와 짧은 `--basetemp`로 `gate/tests/test_hermes_modules.py`와 `tests/acceptance/test_install.py`를 실행했다. 각각 61개 통과(수준 3: 실제 Hermes 소스, 대역 모델 없음).
   - `scripts/test_hermes_compare.py`: 5개 통과.
   - `gate/` 직접 `tools.*` import 0건, `handle_message(` 호출 한 곳(`gate/adapter.py:131`), `gate/hermes_modules.py`의 상위 패키지 규칙을 코드로 확인했다.
   - 증거 로그 확인: 후보판 `Native admission refused: invalid_params (metadata)`, 변이 실행의 `profile_mismatch`.
   - 임시 폴더는 지웠다.
5. **지적:**
   - V-1(1회차): 해소. 보조 직원 수신이 두 판에서 동작한다(AT-HHF-19, 구현 증거 `.build/hermes-follow/v3-ingress-cases/`).
   - V-2: 해소(TASK-01b, 자체 시험 5개).
   - V-3: 미처리(TASK-04).
   - **V-4** · 위치: `install/hejo-install` `plan()`의 새 `owner forwarder configuration` 거부, `tests/acceptance/test_install.py` `seed_existing`·AT-HF-28·38 입력 변경 · 기준: ARCHITECTURE 6절(설치는 hejo 키만 바꾸고 바꾸기 전 값을 영수증에 남긴다), 30-verification 4.5(수락 시험 입력 변경) · 근거: 새 설치(영수증 없음)인데 보조 블록이 옛 값·새 값이 아니면 설치를 거부한다. 기존 시험은 그 경우의 덮어쓰기·되돌리기를 확인하던 입력을 옛 블록으로 바꿔 통과시켰다. 원인은 계획의 AT-HHF-24 문장 모호성이다 · 등급: 차단 · 보낼 곳: 기획설계(AT-HHF-24·REQ-HHF-07 AC-03 문장 수정, 이 회차에 함께 고침) → 구현(새 설치 거부 제거, 기존 시험 입력 원복).
   - **V-5** · 위치: `gate/adapter.py` `deliver_project`의 `metadata={"project_continuation", "project_delivery"}` · 기준: REQ-HHF-06 AC-02(프로젝트 이어 보내기) · 근거: 후보판 `gateway/session_envelope.py` `_native_metadata`는 WhatsApp이 아닌 플랫폼 이벤트의 메타데이터를 모두 거부한다(닫힌 목록). 이 두 키는 운영 team-kit `project_dispatch.py`·`project_referral.py`도 읽고 쓰는 hejo·team-kit 공용 표지다 · 등급: 차단 · 보낼 곳: 기획설계 → 사용자 결정(범위가 team-kit에 걸침).
6. **기획설계로 넘긴 것:** V-4 문장 수정(완료), V-5 범위 결정(사용자).
7. **미검증 범위:** AT-HHF-21(바쁜 대화·중지), TASK-04 시험 정리와 Discord 두 시험, TASK-05 전체 비교·`scripts/test.sh`(앱 포함)는 미실행이다. 실물(4)은 F4 몫이다.
8. **부분 완료 원인 분류:** 설계·계약 오류(요구 불변). V-5는 공식판 메타데이터 계약을 설계가 놓쳤고, V-4는 수락 시험 문장의 모호성이다. 완료까지 남은 조건: V-5 사용자 결정 → V-4 구현 수정 → AT-HHF-21 → TASK-04·05 → 재검증.
9. **현재 명세 반영 요청:** 없음.

## 검증 판정: HEJO-HERMES-FOLLOW-20261202 / 3회차

1. **판정: 부분 완료.** 두 Hermes 판 비교의 결과는 다음과 같다.
   - 1,263건 양쪽 통과, 알려진 막힘 F7 1건(그 밖의 실패·멈춤·관측 못함·경고 0).
   - 기준판 회귀 0, 쓰기 감시 0, 소스 해시 동일.
   - 남은 것: 기존 전체 검사 `bash scripts/test.sh`(AT-HHF-16)의 앱 단계.
2. **검증 조건:** 교차 모델(구현 codex/gpt-6.2-sol, 검증 Claude). 대상은 worktree 브랜치 `hejo-hermes-follow-public-20261202`이다. 구현 검증 커밋은 `52170d5d1b086764d980883ba23d469a5b484541`, 보고 커밋은 `55dd31c90a07d65c45f37479e29f25581458096e`이다.
3. **설계 적합성(4.2):** 3.2판 설계(전달자 수신, 보조 허용 목록, 알려진 막힘으로 운영 보류)는 요구와 AC를 충족한다. 설계 결함 하나를 확인했다.
   - 계획이 `app/` 전체를 변경 금지로 묶었다. 그런데 `app/Tests/`의 Python 연동 대역(`rooms_fixture.py`, `agent_management_fixture.py`)은 시험 장치이면서 가짜 보조 직원을 기본 어댑터 처리기로만 받는다. 새 수신 계약(AT-HHF-22: 전달자 없으면 기본 어댑터로 대신 넣지 않음)에서는 이 대역이 실패한다(V-6).
   - 제품(Swift 앱) 변경은 여전히 필요 없다.
4. **직접 확인한 것:**
   - 두 판 각각 임시 아카이브로 `python -m gate.tests.gateway_delivery`를 실행했다. 둘 다 종료 0, `delivered 4`, TCP 리스너 1, 다른 플랫폼 발신 0.
   - 같은 실행의 사례별 결과(수준 3):

     | 사례 | 기준판 | 후보판 |
     |---|---|---|
     | `owner_allowed` 턴 | 1 | 1 |
     | `owner_excluded`·`forwarder_missing`·`forwarder_allowlist_missing` 턴 | 0 | 0 |
     | `project` 턴 | 1 | 0(F7) |
     | `stop` | 동작(`debounced`) | 동작(`queued`) |

   - `.build/hermes-follow/v32-final-r3/compare.json`: 분류 카운트 `둘 다 통과` 1263 · `알려진 막힘(F7)` 1, 미입증·경고 없음, `known_blockers` 1항목.
   - `v32-final-r3-criteria.log`: 회귀·차이 없음, 해시 동일, 전달 4/4.
   - `tests/acceptance/test_install.py`는 `3546d2c` 대비 단언 추가만 있고 입력(`seed_existing`·AT-HF-28·38)은 원본이다(V-4 해소).
   - `gate/adapter.py`는 3.2판에서 변경 0. 수신 `handle_message` 호출 한 곳. `app`·`schemas`·`hub` 변경 0.
   - 이 Mac 로그인 세션에 코드 서명 인증서 1개가 있음을 읽기 명령으로 확인했다. 앱 단계 실패는 시험을 임시 `HOME`으로 돌려 로그인 키체인을 못 찾은 환경 차이로 보인다([가정], V-7).
5. **지적:**
   - V-3·V-4·V-5: 해소. V-3은 Discord 두 시험을 (라)로 분류하고 동작 단언을 유지했다. V-5는 알려진 막힘 F7로 보류를 유지한다.
   - **V-6** · 위치: `app/Tests/rooms_fixture.py`, `app/Tests/agent_management_fixture.py`(그리고 같은 방식으로 게이트를 띄우는 다른 `app/Tests/*.py` 대역) · 기준: AT-HHF-16, REQ-HHF-06 AC-04 · 근거: 구현 보고의 정리 전 0 → 현재 1 비교, 게이트 로그 `hejo_profile_unserved`, 임시 전달자를 붙인 진단에서 0 · 등급: 차단 · 보낼 곳: 기획설계(범위 허가, 이 회차에 함) → 구현.
   - **V-7** · 위치: AT-HHF-16 실행 환경 · 기준: AT-HHF-16 · 근거: 임시 `HOME`에서 서명·자격 증명 저장 실패, 로그인 세션에는 서명 인증서 있음 · 등급: 차단 · 보낼 곳: 구현(기존 hejo 작업들과 같은 로그인 세션 방식으로 실행. 실패하면 같은 환경에서 `3546d2c`로도 실행해 이전부터 있던 실패인지 비교).
6. **기획설계로 넘긴 것:** V-6 범위. 이번 3.3판에서 `app/Tests/`의 Python 연동 대역만 고칠 수 있게 허가한다. Swift·제품 코드는 그대로 금지한다.
7. **미검증 범위:** `bash scripts/test.sh` 앱 단계 전체(V-6·V-7). 실물(4)은 F4다. F7은 범위 밖이다.
8. **부분 완료 원인 분류:** 설계·계약 오류(요구 불변, 계획이 시험 장치까지 금지 범위에 넣음)와 환경 차이(V-7). 완료까지 남은 조건: V-6 대역 수정 → 로그인 세션에서 `bash scripts/test.sh` 종료 0 → 바뀐 대역의 범위 검토.
9. **현재 명세 반영 요청:** 없음.

## 검증 판정: HEJO-HERMES-FOLLOW-20261202 / 4회차 (최종)

1. **판정: 완료**(이 작업 범위: hejo가 Hermes 공식 안정판을 따라가기 위한 정리). 운영 Hermes 업데이트(F3)는 범위 밖이다. F3는 F7(프로젝트 이어 보내기)과 F1(사용량 증거)이 끝나기 전까지 보류이며, 비교 도구가 알려진 막힘으로 이 보류를 자동 유지한다.
2. **검증 조건:** 교차 모델(구현 codex/gpt-6.2-sol, 검증 Claude). 대상은 worktree 브랜치 `hejo-hermes-follow-public-20261202`이다. 코드 커밋은 `c18f2dbd1c8fc652fe7112c93b76f12ffdaf1baa`, 최종 `7794445ab14976d2630d49a6033ea4b080978ee2`(보고서만 추가)이며 작업 트리는 깨끗하다. 공개 `github/main` `3546d2c`에서 빨리 감기로 이어진다.
3. **설계 적합성(4.2):** 3.3판 설계는 REQ-HHF-01~07과 AC를 충족한다. 프로젝트 이어 보내기(REQ-HHF-06 AC-07)는 사용자 결정대로 F7로 분리했고, 알려진 막힘 한 항목으로만 남는다. ADR-0002(Hermes 본체 우선)에 맞는다. Hermes 본체 수정은 0이다.
4. **직접 확인한 것(검증자 실행):**
   - 로그인 세션, 구현 담당과 같은 조건(짧은 임시 경로, 기준판 `ebb026eef8` archive, PyYAML 임시 사본, 임시 Hermes 홈)으로 `bash scripts/test.sh`를 실행했다. **종료 0**: Python 1,253 통과·하위 단언 62, `AT99_OFFICIAL_DELIVERY_PASS`, `APP_TEST_OK`, `RESULT_DONE_WIRE_PASS`. 로그는 worktree `.build/hermes-follow/verify/v4-full-login.log`이고, 임시 폴더는 지웠다.
   - 앞선 회차의 직접 실행: 두 판 `gateway_delivery` 사례별 결과(3회차), 두 판 모듈·설치 시험 61/61(2회차), 비교 도구 자체 시험.
   - 비교 결과 `v32-final-r3/compare.json`: 둘 다 통과 1263, 알려진 막힘 F7 1.
   - 범위: `app/` 변경은 `app/Tests/agent_management_fixture.py`·`rooms_fixture.py`(전달자 연결만, 단언 유지)이고, `schemas/`·`hub/` 변경은 0이다. 제품 변경은 `gate/adapter.py`·`gate/buttons.py`·`gate/hermes_modules.py`·`install/hejo-install`이고, 도구는 `scripts/hermes_compare*.py`다.
   - 검증자 첫 두 실행(긴 기본 TMPDIR, PyYAML 누락)은 환경 차이로 무효이며 판정에 쓰지 않았다.
   - 도달 증거 수준: 3. 실물(4)은 F4다.
5. **지적:** V-1~V-7 모두 해소. 미해결 차단 없음.
6. **기획설계로 넘긴 것:** 현재 명세 반영(F6): `docs/spec/current/hermes-follow.md`(따라가기 절차·비교 도구·알려진 막힘), ARCHITECTURE 4절 수신 문장(전달자 처리기)과 6절 보조 블록. 이 반영은 공개 반영(푸시) 뒤에 한다.
7. **남은 위험:** 운영 서버 문 줄에는 아직 적용되지 않았다(F4). 서버에 설치하기 전에는 보조 프로필 블록 갱신을 실물로 확인해야 한다. F7·F1·F2·F5는 후속이다.
8. **해당 없음**(완료).
9. **현재 명세 반영 요청:** REQ-HHF-01~07, 비교 도구 사용법, 알려진 막힘 규칙, ADR-0002 링크 → tasks F6.

## 검증 판정: HEJO-HERMES-FOLLOW F4a(서버 줄 후보) / 5회차

1. **판정: 부분 완료.** 이식·게이트웨이·설치 확인은 충족했다. AT-HHF-30의 "`bash scripts/test.sh` 종료 0"은 미충족이고, 원인이 이번 변경인지 판별할 근거가 아직 부족하다. F4b(서버 적용)는 시작하지 않는다.
2. **검증 조건:** 교차 모델. 대상은 worktree `../.worktrees/hejo-hermes-follow-server-20261203`, 브랜치 `hejo-server-line-20261203-hhf`이다. 시험 후보 `453057ef925eaf4bf393c4a80590ee01c326324b`, 보고 커밋 `329bba8`, 작업 트리는 깨끗하다.
3. **설계 적합성:** 이식 설계(F4a→F4b)는 REQ-HHF-08을 충족할 수 있다. 다만 AT-HHF-30이 서버 줄의 기존 실패(키트 입력에 기대는 Google 배포 시험)와 로그인 세션 공유 환경(실제 hejo 앱 실행 중)을 고려하지 않았다(GAP, 이 회차에 수정 계획).
4. **직접 확인한 것:**
   - `git log 4763b72..HEAD`: 이식 8개와 보고 1개이며, 작업 트리는 깨끗하다.
   - 보고서와 증거 목록을 읽었다.
   - `app/Tests/settings_guard.py`는 실제 홈의 `~/.codex`·`~/.claude` 설정 파일과 `~/Library/Application Support/hejo`, 시험 앱 환경설정의 lstat 메타데이터를 시험 전후로 비교한다. 이 파일은 `4763b72`와 후보에서 같다(최근 변경 커밋 `7db94ee`).
   - 실제 hejo 앱 프로세스가 실행 중이다(`/Applications/hejo.app`). 같은 세션에서 구현·검증 에이전트도 동작 중이다.
5. **지적:**
   - **V-8** · 위치: AT-HHF-30, `scripts/test.sh` Python 단계 · 근거: 실패 11건(`test_google_bundle` 6, `test_google_legacy` 1, `test_google_legacy_disconnect` 4)이 같은 환경에서 서버 시작점 `4763b72`에서도 같은 집합으로 실패한다(`failures-compared.log`). 원인은 시험용 키트 입력 사본 차이로 보인다. 서버 줄 S0~S2는 별도 GD 시험 키트 트리를 썼다(로컬 기록) · 등급: 차단(근거 보강 필요) · 보낼 곳: 구현(서버 줄이 원래 쓰던 GD 시험 키트 입력으로 두 커밋 모두 다시 실행).
   - **V-9** · 위치: `app/Tests/settings_guard.py` 단계 · 근거: 실제 앱·에이전트가 감시 대상 메타데이터를 바꿀 수 있는 환경이고, 바뀐 항목 이름이 기록되지 않았다 · 등급: 차단(근거 보강 필요) · 보낼 곳: 구현(추적 파일을 고치지 않고 `.build/` 진단 사본으로 달라진 **항목 이름만** 기록, 내용·값 출력 금지. 같은 세션에서 `4763b72` 앱 단계도 실행해 비교).
6. **기획설계로 넘긴 것:** AT-HHF-30 수정(아래 계획).
7. **미검증:** 위 두 비교, 앱 단계 뒤 최종 버튼 호출.
8. **원인 분류:** 시험 오류·환경 차이(요구 불변). 완료까지 남은 조건: V-8·V-9 비교 근거 → AT-HHF-30 판정 → F4b 사용자 승인.

## 검증 판정: HEJO-HERMES-FOLLOW F4a(서버 줄 후보) / 6회차

1. **판정: 완료(F4a).** AT-HHF-30(보강판)을 충족했다. F4b(서버 적용)는 사용자 승인 대기다.
2. **검증 조건:** 교차 모델. 대상은 worktree `hejo-hermes-follow-server-20261203`의 후보 `453057ef925eaf4bf393c4a80590ee01c326324b`(보고 커밋 `40aec91`, 그 사이 `gate`·`install` 변경 0, 작업 트리 깨끗)이다.
3. **설계 적합성:** 이식 결과가 REQ-HHF-08 AC-01을 충족한다. CLICK-PROOF 서버 줄 변경이 유지된다(`gate/journal.py` 시작점과 같음).
4. **직접 확인한 것:**
   - 서버 후보에서 기준판 `ebb026eef8` archive로 `python -m gate.tests.gateway_delivery`를 실행했다. 종료 0, 리스너 1, 전달 4, 다른 플랫폼 0.
   - 사례별 결과:

     | 사례 | 턴 | 답장 | 앱 프레임 |
     |---|---|---|---|
     | `owner_allowed` | 1 | 1 | |
     | `owner_excluded` | 0 | 0 | |
     | `forwarder_missing` | 0 | 0 | `error` |
     | `forwarder_allowlist_missing` | 0 | 0 | |
     | `project` | 1 | | |

   - 중지 사례는 구현 보고·공개판 3회차 직접 실행으로 확인했다(이번 실행 로그에서 따로 추출하지 않음).
   - `review-5/compare-serial.json`: 후보 실패 11 ⊆ 시작점 실패 12, 후보만 0. 첫 비교의 후보만 9건(Google 연결 해제 변이 8건 `WORKER_STATE_UNKNOWN`, 재연결 3초 초과 1건)은 동시 실행 프로세스 영향으로 보았고, 순차 재검증에서 모두 통과했다. 관련 검사기 파일은 두 커밋에서 같다.
   - 앱 단계·최종 버튼 호출은 두 커밋 모두 종료 0, 설정 메타데이터 변경 항목 없음.
5. **지적:** V-8·V-9 해소. 비차단 기록: 시험 키트 입력은 S0 원본 클론이 없어 보존 기록으로 재구성했다(원본 전체 지문 대조는 미확인). 두 커밋에 같은 입력을 썼으므로 비교 판정에는 영향이 없다.
6. **남은 것:** F4b(서버 적용) — 운영 작업이라 사용자 명시 승인 뒤 handoff-f4.md 4절대로 진행한다.

## 검증 판정: HEJO-HERMES-FOLLOW F4b(서버 적용) / 7회차

1. **판정: 부분 완료(사장 관측 대기).** AT-HHF-31·32를 충족했고 롤백은 없다. 남은 것은 AT-HHF-34(사장 관측)다.
2. **검증 조건:** 교차 모델. 설치 커밋은 `453057ef925eaf4bf393c4a80590ee01c326324b`, 보고 커밋은 `0aa030d`이다. 사용자 허가 범위(설치·보조 블록 갱신·재시작 1회) 안에서 실행됐다.
3. **설계 적합성:** handoff-f4 4절 절차대로 진행됐다(사전 대조 → 백업 → release/install/check → bootstrap → 로그 관찰).
4. **직접 확인한 것(읽기만):**
   - 기본·보조 문 링크 6개 모두 `453057ef925e-hermes-follow`
   - 기본 프로필 hejo `enabled=True`·`allowed_users=['owner']`
   - 보조 프로필 5개 hejo 블록 = `{'enabled': True, 'extra': {'role': 'forwarder', 'allowed_users': ['owner']}}`
   - `ai.hermes.gateway` 실행 중, 런타임 시작 12:29:16
   - 그 뒤 `gateway.log`에서 ERROR·`profile_mismatch`·`hejo_profile_unserved`·`hejo_start_failed` 0줄
   - 구현 증거 `operations.json`: bootout·bootstrap 0, 연결 프로필 6→6, 600초 관찰
   - 백업: `~/Library/Application Support/hejo-backups/hermes-follow-453057ef/`. 작업 판정 뒤 지운다.
5. **지적:** 없음.
6. **남은 것:**
   - AT-HHF-34: 사장이 앱에서 보조 직원 1명·기본 직원 1명에게 글 1건씩 보내고 답을 받는다. 그 뒤 검증자가 로그·기록장 사본으로 턴·답장을 확인한다.
   - 거부되면 롤백한다(AT-HHF-33).

## 검증 판정: HEJO-HERMES-FOLLOW F4b(서버 적용) / 8회차

1. **판정: 미완료(F4b 실패, 롤백 완료).** AT-HHF-34에서 사장이 보조 직원에게 보낸 글에 답이 없었다. 승인된 롤백 1회(AT-HHF-33)는 통과했다.
2. **검증 조건:** 교차 모델. 롤백 보고 커밋은 `b4a90eb9a1f3595a6abf70ebd35d1be369490270`이고, `0aa030d`에서 바뀐 것은 impl-report 15줄뿐이다(코드 변경 0, 작업 트리 깨끗).
3. **설계 적합성: 부적합(설계 오류).**
   - 원인: 공식판과 기준판의 플러그인 적재기는 홈마다 다른 모듈 이름으로 플러그인을 불러온다. 처음 홈은 `hermes_plugins.hejo`, 다른 홈은 `hermes_plugins.hejo__home_<digest>`다([확인] v0.23.6 `hermes_cli/plugins_loader.py:842-849` `_directory_module_name`, `ebb026eef8` 같은 파일 `:657-664`).
   - 그 결과 `gate/adapter.py:35-36`의 모듈 전역 `_primary`·`_forwarders`가 모듈마다 따로 생긴다.
     - 기본 문은 보조 전달자를 찾지 못한다: `hejo_profile_unserved`, 12:29 설치 뒤 4건.
     - 보조 전달자는 기본 문을 찾지 못한다: `hejo_primary_unavailable`.
   - 시험 대역과 `gateway_delivery`는 한 모듈만 쓰는 환경이라 이 차이를 재현하지 못했다. 설계(2a)와 시험 설계(AT-HHF-19~23) 모두의 누락이다. 계획 담당 검증도 이를 놓쳤다.
   - 기존 결함도 드러났다. `hejo_primary_unavailable`는 이전 설치본(`4763b72`)에서도 기동·종료 때마다 나왔다(2026-12-02 22:44부터 2026-12-03 20:47까지 매 재시작). 그래서 보조 직원이 먼저 보내는 알림(예: `gateway_shutdown` 알림)이 앱에 닿지 않았다. 이전 설치본은 앱→보조 수신을 기본 처리기 경로로 받아서 답장은 동작했다.
4. **직접 확인한 것(읽기만):**
   - 문 링크 6개 모두 `4763b7238b6e-click-proof`
   - 보조 프로필 5개 config에 `role: forwarder`가 있고 `allowed_users`는 없음(옛 블록)
   - `ai.hermes.gateway` PID 4579, 20:47:40 재시작
   - 그 뒤 `gateway.log`에서 `hejo_profile_unserved`·`profile_mismatch`·`hejo_start_failed`·`hejo_primary_unavailable` 0줄
   - `rollback/operations.json`: bootout·install·check·bootstrap 모두 0, 보조 블록 5개 복원, 관찰 600초, `AT_HHF_33: true`
   - 백업은 보존돼 있다.
5. **지적:**
   - **V-10(설계 오류):** 프로필 사이 등록표가 플러그인 모듈 안에 있어서 실제 다중 홈 적재에서 공유되지 않는다. 공개 main `7794445`도 같은 코드라 다중 프로필 사용자에게 같은 결함이 있다.
   - **V-11(시험 누락):** 실제 Hermes 적재기로 홈마다 다른 모듈 이름이 생기는 조건을 재현하는 시험이 없다.
6. **남은 것:**
   - TASK-07(공개 수정 + 재현 시험) → TASK-07b(서버 줄 이식·비교)
   - F4b 재시도는 사용자의 새 승인이 있어야 한다.
   - 복원 뒤 기본 직원·보조 직원 실제 대화는 사장 관측으로 확인한다.

## 검증 판정: HEJO-HERMES-FOLLOW TASK-07(다중 홈 등록) / 9회차

1. **판정: 부분 완료.** AT-HHF-35·37은 충족했다. AT-HHF-36은 조건대로 구현됐지만, 그 조건(계획 담당 작성)이 Hermes의 실제 재적재 동작과 맞지 않아 회귀 위험이 생겼다.
2. **검증 조건:** 교차 모델. 대상은 공개 worktree 브랜치 `hejo-hermes-follow-public-20261202`다. 코드 커밋은 `db740131cf608de05c5d38f54d71dab726efdfbb`, 보고 커밋은 `691e8a1`(impl-report만)이다. 작업 트리는 깨끗하다.
3. **설계 적합성: 부분 부적합(설계 오류, 계획 담당).**
   - 맞는 부분:
     - 적재기가 지우지 않는 고정 `sys.modules` 슬롯 한 곳에 공유 등록을 두었다.
     - 판 번호를 확인하고, 해제는 등록한 객체 자신일 때만 한다.
     - 턴 컨텍스트(`delivery_scope`·`project_delivery`)도 공유한다.
     - Hermes 내부 속성에 기대지 않는다.
   - 어긋난 부분: `gate/registrations.py`의 `available()`·`connected()`는 등록 모듈이 다시 적재되면(`_GENERATION` 교체) 옛 객체를 조회에서 빼고, 옛 모듈의 조회도 닫는다. 그런데 Hermes는 강제 재탐색(`discover_plugins(force=True)`) 때 다음과 같이 동작한다.
     - 플러그인 모듈을 지우고 다시 import한다(`_evict_modules`).
     - 이미 연결된 어댑터 객체는 그대로 두고 처리기만 다시 연결한다([확인] v0.23.6 `gateway/run_plugin_rewire.py` 모듈 설명·`_rewire_plugin_handlers`, 기준판 같은 파일 109행). 강제 재탐색은 `reload-plugins` 제어 명령, `hermes plugins install/enable`, Desktop, 도구가 일으킨다.
     - 기준판에는 플랫폼 재구성(`run_platform_reconcile.py`)이 없다.
     - 후보판의 빌드 기록은 플러그인 등록 여부만 비교한다.
   - 그래서 재탐색 뒤에도 기존 어댑터가 계속 살아 있지만, 새 코드에서는 기본 문을 포함한 모든 조회가 `None`이 된다. 재시작 전까지 앱 글이 모두 `hejo_profile_unserved`가 될 수 있다(코드 읽기로 추론, 실행 확인 안 함).
   - 이전 코드(모듈 전역)는 옛 모듈 안에서 서로를 계속 찾았으므로 이것은 새 회귀다.
   - 원인은 내가 쓴 AT-HHF-36의 "다시 적재 뒤 옛 객체가 남지 않는다"이다. 살아 있는 객체는 남아야 했다.
4. **직접 확인한 것:**
   - `git diff 7794445 db74013`: `gate/adapter.py`·`discord.py`의 모듈 전역 참조가 모두 `registrations`를 거친다. 새 파일 `gate/registrations.py`, 시험 2개.
   - `gate/tests/gateway_delivery.py:569`는 보조 모듈 이름이 `hermes_plugins.hejo__home_<12자리>.adapter`임을 먼저 단언한다(재현 조건 충족).
   - `gateway-{base,candidate}-final.exit` = 0/0
   - `comparison/compare.json`의 hejo 커밋은 `db74013`이고 두 판 통과 다수다. 보류는 F7 한 건(구현 보고 대조).
   - `full.log` 끝: `APP_TEST_OK`, `RESULT_DONE_WIRE_PASS`
   - `test_registrations.py`는 "다시 적재 뒤 옛 객체 조회 실패"를 단언한다. 이 단언이 고칠 대상이다.
5. **지적:**
   - **V-12(설계 오류, 계획 담당 AT-HHF-36):** 모듈 재적재를 이유로 살아 있는 등록 객체를 버리지 않는다. 등록의 수명은 객체 자신이 정한다: 약한 참조가 살아 있고 `is_connected`이며, 등록한 객체의 해제(연결 끊김) 전까지다. 같은 프로필에 새 객체가 연결되면 교체한다. 판 번호 불일치 차단은 유지한다.
   - **V-13(시험 누락):** 실제 게이트웨이에서 연결 뒤 강제 재탐색을 한 다음 양방향 전달을 확인하는 시험이 없다.
6. **남은 것:** TASK-07c(V-12·V-13) → TASK-07b(서버 줄 이식). F4b 재시도는 사용자 새 승인 뒤에 한다.

## 검증 판정: HEJO-HERMES-FOLLOW TASK-07c(재탐색 유지) / 10회차

1. **판정: 완료(TASK-07·07c).** AT-HHF-35·36(9회차 개정)·37을 충족한다. 다음 단계는 TASK-07b(서버 줄 이식)다.
2. **검증 조건:** 교차 모델. 대상은 공개 브랜치 `hejo-hermes-follow-public-20261202`다. 코드 커밋은 `2457c1082e55a740c4b88877826647bdc95087d9`, 보고 커밋은 `7d6eedacde08164b2be7b711f333e71c9c515930`(impl-report만)이다. 작업 트리는 깨끗하다.
3. **설계 적합성: 적합.**
   - `gate/registrations.py`(판 2)의 등록 수명은 객체가 정한다: 약한 참조가 살아 있고 `is_connected`여야 한다. 같은 프로필은 교체되고, 해제는 등록한 객체 자신일 때만 된다.
   - 모듈 재적재 무효화를 제거했다(V-12 해소).
   - 공유 슬롯 판 번호 불일치 때 차단하고 종류 이름만 로그에 남기는 동작은 유지된다.
   - Hermes 본체·runner 내부 속성은 제품 코드에서 쓰지 않는다. 시험만 `runner.adapters`·`_profile_adapters`를 관찰한다.
   - ADR-0002에 맞는다: Hermes의 홈별 적재와 재탐색 동작에 hejo가 맞춘다.
4. **직접 확인한 것(`.build/hermes-follow/task07c/`):**
   - 수정 전 재현(`red-{base,candidate}`): 종료 1/1. 두 홈 모듈이 교체되고 어댑터는 유지된 뒤 `RELOADED_DELIVERY_RESULT`가 턴 0·답장 0·보조 발신 0이었다. 9회차의 코드 읽기 추론이 실행으로 확인됐다.
   - 수정 후(`gateway-{base,candidate}`):
     - 종료 0/0
     - `PLUGIN_MODULES_RESULT distinct`
     - 기본·`beta` 재탐색 `module_reloaded`·`adapter_retained`
     - 재탐색 뒤 기본·`beta` 각각 턴 1·답장 1, 보조 발신 1
     - 남은 `hejo_profile_unserved` 1줄씩은 의도한 `forwarder_missing` 사례다(`AUTHORIZATION_RESULT` 바로 앞).
   - `comparison/compare.json`:
     - hejo `2457c10`, 기준 `ebb026eef8`, 후보 `a6d60eda2aa6`
     - 미입증 약속·경고·격리 실패 0
     - 알려진 막힘은 F7 `project` 한 건, 판정 "보류: 알려진 막힘"
   - `full.log` 끝: `APP_TEST_OK`, `RESULT_DONE_WIRE_PASS`
5. **지적:** 없음. V-10~V-13 해소.
6. **남은 것:**
   - TASK-07b: 서버 줄 이식과 AT-HHF-30 재측정.
   - 공개 수정(`7d6eeda`)의 github 반영은 사용자 푸시 승인 뒤에 한다. 현재 github main `7794445`에는 V-10 결함이 있다.
   - F4b 재시도는 사용자 새 승인 뒤에 한다.

## 검증 판정: HEJO-HERMES-FOLLOW TASK-07b(서버 줄 이식) / 11회차

1. **판정: 완료(TASK-07b).** AT-HHF-30(새 후보)·35·36·37을 서버 줄에서 충족했다. 서버 적용(F4b 재시도)은 사용자 새 승인을 기다린다.
2. **검증 조건:** 교차 모델. 대상은 worktree `hejo-hermes-follow-server-20261203`, 브랜치 `hejo-server-line-20261203-hhf`다. 새 후보는 `62b0ec1122edcf24c5082526fc272a8e6ab486c7`, 보고 커밋은 `9290db0`(impl-report만), 시작점은 `4763b72`다. 작업 트리는 깨끗하다.
3. **설계 적합성: 적합.**
   - 공개판 `registrations`(판 2)를 그대로 이식했다.
   - 서버 줄 동작은 보존된다: CLICK-PROOF 첨부 메타데이터, Google 연결 해제, `gate/journal.py`가 시작점과 같다.
   - `_project_delivery`는 공유 컨텍스트의 별칭이다. 서버 줄 시험의 import를 보존하려는 것이라 새 상태를 만들지 않는다.
4. **직접 확인한 것(`.build/hermes-follow-f4/task07b/`):**
   - `compare-python.json`:
     - 후보 실패 11 = 시작점 실패 11, 후보만 0, 시작점만 0
     - GD 후보 11 ⊆ S0 12, 새 실패 0
   - `candidate-gateway.log`(기준판, 종료 0):
     - `PLUGIN_MODULES_RESULT distinct`
     - owner_allowed 턴 1·답장 1, owner_excluded·forwarder_missing·forwarder_allowlist_missing 턴 0
     - 방·시작·기본·프로젝트 각 턴 1
     - 중지 정리
     - 기본·`beta` 재탐색 뒤 턴 1·답장 1, 보조 발신 1
     - `GATEWAY_EXIT clean`
   - 앱·버튼 단계: 양쪽 종료 0
   - `candidate-python-collection.exit=2`: 별칭 복원 전 중간 실행의 import 오류 기록이다. 최종 후보 실행은 수집 오류 없이 1585건 통과·11건 실패다.
   - 시험을 뺀 `gate/`에서 `_primary`·`_forwarders` 0건(직접 grep)
   - `git diff 4763b72 62b0ec1 -- gate/journal.py` 없음
5. **지적(비차단):**
   - 개인값 훅이 처음 한 번 홈 지정 없이 운영 홈의 소유자 입력(비밀 파일 아님)을 읽은 뒤 멈췄다. 출력은 오류 종류 지문뿐이었다. 이후에는 빈 임시 홈으로 실행했다. 앞으로 훅 실행 때는 임시 홈을 지정한다.
6. **남은 것:**
   - (가) F4b 재시도: 새 후보 `62b0ec1`, handoff-f4 4절 절차, 롤백 대상 `4763b7238b6e-click-proof`. 사용자 새 승인이 필요하다.
   - (나) TASK-07d: 공개 github main이 `7794445`에서 `72ad59c`로 앞서갔다(다른 작업의 THREAD-VIEW·CLICK-PROOF 통합, `gate/` 20개 파일). 공개 수정 `7d6eeda`는 그 위에 통합하고 다시 검증한 뒤 푸시 승인을 받는다. 지금 브랜치 그대로는 빨리 감기가 아니다.

## 검증 판정: HEJO-HERMES-FOLLOW F4b 재시도 / 12회차

1. **판정: 부분 완료(사장 관측 대기).** AT-HHF-31·32는 충족했고 롤백은 없었다. AT-HHF-34(사장 관측)가 남았다.
2. **검증 조건:** 교차 모델. 설치 후보는 `62b0ec1122edcf24c5082526fc272a8e6ab486c7`, 보고 커밋은 `5487b65`(impl-report만)다. 사용자 재시도 허가(`1bce8af`) 범위 안에서 재시작 1회를 사용했다. 이 허가는 소진됐다.
3. **설계 적합성:** handoff-f4 4절과 0절 재시도 조건대로 진행됐다.
4. **직접 확인한 것(읽기만, 2026-12-04 00:10):**
   - 문 링크 6개 모두 `62b0ec1122ed-hermes-follow`
   - 설치본의 `gate/adapter.py`가 후보와 같고, `registrations.py`는 판 2다.
   - 보조 5개 블록에 `role: forwarder`와 `allowed_users: [owner]`가 있다.
   - `ai.hermes.gateway` PID 12293, 2026-12-03 23:59:07 시작
   - 그 뒤 `gateway.log`에서 `profile_mismatch`·`hejo_profile_unserved`·`hejo_start_failed`·`hejo_primary_unavailable`·`hejo_registry_version_mismatch` 0줄
   - 백업 `hermes-follow-453057ef`·`hermes-follow-62b0ec11` 보존
   - 정지 알림 경로는 관측 기회가 없었다(재시작 뒤 정지 없음).
5. **지적:** 없음.
6. **남은 것:**
   - AT-HHF-34: 사장이 보조 직원 1명·기본 직원 1명에게 글 1건씩 보내 답을 받는다. 그 뒤 검증자가 로그·기록장 사본으로 확인한다.
   - 실패하면 승인된 롤백 1회를 쓴다.
   - 그 뒤 TASK-07d를 진행한다.

## 검증 판정: HEJO-HERMES-FOLLOW F4b 재시도 / 13회차(사장 관측)

1. **판정: 완료(F4b, 보조 직원 수신).** 사장이 "잘된다 답이옴"으로 확인했다. 검증자가 기록장 사본으로도 확인했다.
2. **검증 조건:** 교차 모델 + 사장 관측(증거 수준 4). 설치본은 `62b0ec1`이다.
3. **설계 적합성:** 적합. 8회차 결함(V-10)이 운영에서 재현되지 않는다.
4. **직접 확인한 것(읽기만, 기록장은 임시 사본, 본문 미출력):**
   - 2026-12-04 00:11(KST), 같은 방 안에서 두 건이 오갔다.
     - 사장 글 → `tiny-hippo` 답장, 5초 뒤
     - 사장 글 → `dark-jarvis` 답장, 5초 뒤
   - 두 직원 모두 보조 프로필이다. 서로 다른 두 전달자로 방 수신 경로가 동작했다.
   - `gateway.log`: 00:11:28·00:11:46 `Sending response` 2건. 23:59:07 이후 지정 오류 5종 0줄. 재시작 때 보조 5개 `hejo connected`.
5. **지적(비차단):**
   - AT-HHF-34 중 기본 직원(`default`) 1:1 글은 이번 관측에 없다.
   - 기본 프로필 수신 경로(기본 문 처리기)는 이번 수정의 영향 밖이다. 기준판 실제 게이트웨이 시험(11회차 `candidate-gateway.log` default 턴 1·답장 1)으로 대신 확인했다.
   - 사장이 평소 사용 중 기본 직원 답이 없다고 알리면 그때 다시 연다.
6. **남은 것:**
   - TASK-07d(공개 통합과 푸시 승인)
   - 백업 `hermes-follow-453057ef`·`hermes-follow-62b0ec11` 삭제는 TASK-07d 판정 뒤에 한다.
   - 롤백 허가 1회는 쓰지 않은 채 이 판정으로 닫는다.

## 검증 판정: HEJO-HERMES-FOLLOW TASK-07d(공개 통합) / 14회차

1. **판정: 부분 완료(푸시 전 기준 이동).** 통합 내용과 검증은 충족했다. 다만 검증 중 github main이 `72ad59c`에서 `8c0cbe6`(HEJO-STATE-RETRY, `app/` 6개 파일)으로 앞서가서, `c660d7d`는 빨리 감기 푸시가 안 된다.
2. **검증 조건:** 교차 모델. 브랜치는 `hejo-hermes-follow-integrate-20261204`, 코드 커밋은 `8d8c0bb8a81f6a26769085444c3b5d79fb4818a6`, 보고 커밋은 `c660d7d51203ac5a8df5416a18cea4e771df94d5`다. 작업 트리는 깨끗하다.
3. **설계 적합성: 적합.**
   - 공개 수정(registrations 판 2)을 그대로 이식했다.
   - `72ad59c` 동작은 유지된다: CLICK-PROOF 프로젝트 컨텍스트 별칭 보존. `72ad59c..c660d7d`의 변경은 `gate/`·`docs/`뿐이다.
   - 시험을 뺀 `gate/`에서 `_primary`·`_forwarders` 0건(직접 grep)
4. **직접 확인한 것(`.build/hermes-follow/task07d/`):**
   - `gateway-{base,candidate}.exit` 0/0. `PLUGIN_MODULES_RESULT distinct`. 재탐색 뒤 기본·`beta` 턴 1·답장 1, 보조 발신 1.
   - `comparison-repeat/compare.json`: hejo `8d8c0bb`, 미입증·경고·격리 실패 0, 알려진 막힘 F7 `project` 한 건.
     - 첫 비교의 기준판 전용 AT-HD-46 1건은 동시 실행 5→3 재비교에서 재현되지 않았다.
     - 후보판 결과가 아니라 기준판 쪽 실패라 회귀 판단에 영향이 없다.
   - `public-baseline.exit` 0, `full.exit` 0(`APP_TEST_OK`·`RESULT_DONE_WIRE_PASS`).
     - `full-first.exit` 1은 AppKit AT89 애니메이션 단언 하나다.
     - 이 범위에서 `app/` 변경은 0이라 시간 의존 변동으로 본다(비차단).
5. **지적:**
   - **V-14(기준 이동, 환경):** github main `8c0cbe6`이 `72ad59c`를 포함하고, 추가 변경은 `app/` 6개 파일이다(`AppDelegate.swift`, `MemberState.swift`, 앱 시험·`app/scripts/test.sh`). `gate/` 겹침은 없고 `git merge-tree` 결과 충돌이 없다.
   - 푸시하려면 이 위에 병합하고 로그인 전체 시험을 한 번 더 돌려야 한다.
6. **남은 것:**
   - TASK-07e: `github/main` 병합 → `bash scripts/test.sh` 1회 → 푸시 승인 요청.
   - `gate/`가 바뀌지 않으므로 gateway_delivery·두 판 비교는 다시 돌리지 않는다.

## 검증 판정: HEJO-HERMES-FOLLOW TASK-07e(main 병합) / 15회차

1. **판정: 완료(푸시 승인 대기).** V-14를 해소했다. 공개 반영은 사용자 푸시 승인 뒤에 한다.
2. **검증 조건:** 교차 모델. 브랜치는 `hejo-hermes-follow-integrate-20261204`, 병합 커밋은 `ed1aca1262024f618bbe211b095fc03c517b2f8a`, 최종 커밋은 `eb1d7eef84818ed7baa789abd92a9076a4b1665d`(병합 뒤 impl-report만 추가)다. 작업 트리는 깨끗하다.
3. **설계 적합성: 적합.**
   - 병합으로 들어온 것은 `app/` 6개 파일(STATE-RETRY)뿐이다.
   - `8d8c0bb`(검증된 gate 코드) 대비 `ed1aca1`의 `app/` 밖 차이는 impl-report뿐이다. 그래서 TASK-07d의 게이트웨이·두 판 비교 증거가 그대로 유효하다.
4. **직접 확인한 것:**
   - `git ls-remote github refs/heads/main` = `8c0cbe6`
   - `git merge-base --is-ancestor github/main HEAD` 0: 빨리 감기 푸시가 가능하다.
   - `task07e/full.exit` 0, `full.log` 끝 `APP_TEST_OK`·`RESULT_DONE_WIRE_PASS`
5. **지적:** 없음.
6. **남은 것:**
   - 푸시 승인: `github` `main` ← `eb1d7ee`
   - 푸시 확인 뒤 서버 백업 `hermes-follow-453057ef`·`hermes-follow-62b0ec11`을 삭제하고 최종 판정한다.

## 검증 판정: HEJO-HERMES-FOLLOW TASK-08(0.2.17 릴리스 준비) / 16회차

1. **판정: 완료(준비).** 푸시 승인과 사장 게시를 기다린다.
2. **검증 조건:** 교차 모델. worktree는 `hejo-release-0.2.17`, P = `05ac10a132ea69e0b3240cdb361ca90c890e3c0d`(부모 `eb1d7ee` = 현재 github main)다. 작업 트리는 깨끗하다.
3. **설계 적합성: 적합.**
   - P는 0.2.16 절차대로 버전 값 6줄(4개 파일)만 바꿨다.
   - 문서 밖에 `0.2.16` 참조가 남지 않았다.
   - 서명 공개키는 0.2.16과 같다.
4. **직접 확인한 것:**
   - `git diff eb1d7ee 05ac10a`: Info.plist 0.2.17/19와 시험 기대값 3곳
   - `prepared.json`: commit = P, version 0.2.17, build 19
   - ZIP `shasum` = `81847cbe…87fa`로 prepared 값과 일치
   - ZIP 안 앱: `CFBundleShortVersionString` 0.2.17, `CFBundleVersion` 19, 식별자 `io.github.hermes-hejo.hejo`
   - `release-logs`: build·full·prepare·appcast 종료 0, `full.log` 끝 `APP_TEST_OK`·`RESULT_DONE_WIRE_PASS`
5. **지적:** 없음.
6. **남은 것:**
   - 푸시 승인: `github` `main` ← P
   - 사장 게시: `install/hejo-ship publish --prepared <worktree>/.build/ship-0.2.17/prepared.json --approve-commit 05ac10a132ea69e0b3240cdb361ca90c890e3c0d`
   - 게시 확인 뒤 최종 판정과 서버 백업 삭제

## 검증 판정: HEJO-HERMES-FOLLOW 최종 / 17회차

1. **판정: 완료.** F4(서버 적용), TASK-07~07e(다중 홈 등록 수정과 공개 반영), TASK-08(0.2.17 릴리스)이 모두 끝났다.
2. **검증 조건:** 교차 모델 + 사장 관측(13회차).
3. **직접 확인한 것(2026-12-04):**
   - `git ls-remote github`: `refs/heads/main` = `refs/tags/v0.2.17` = `05ac10a132ea69e0b3240cdb361ca90c890e3c0d`. 사장이 직접 빨리 감기로 푸시했다.
   - `gh release view v0.2.17`: draft 아님, 대상 `05ac10a`, 자산 `hejo-0.2.17-arm64.zip`(7,322,687 bytes = prepared size)·`appcast.xml`, Latest. 사장이 `hejo-ship publish`로 게시했다.
   - 서버 설치본은 `62b0ec1`(F4b 완료)이다.
   - 백업 `hermes-follow-453057ef`·`hermes-follow-62b0ec11`을 내용 확인 뒤 삭제했다. 내용은 링크·hejo 키·영수증 사본뿐이었다(AGENTS: 작업 판정 뒤 삭제).
   - 이전 릴리스 폴더 `/Users/Shared/hejo-releases/4763b7238b6e-click-proof`는 남아 있다.
4. **남은 것(범위 밖 후속, tasks.md):**
   - F7: 프로젝트 이어 보내기. 운영 Hermes 업데이트 보류 사유다.
   - F1: team-kit 사용량 "없음"
   - F2: 운영판 수정 처분
   - F3: 운영 Hermes 업데이트(F7·F1 뒤)
   - F5: 옛 모듈 주소 대체 철거
   - 기본 직원 1:1 관측은 비차단으로 남긴다(13회차).
