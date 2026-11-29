## 검증 판정: HEJO-BOOKING-UA-20261128 / 예약 화면 조회가 다시 되게 (1회차)

1. 판정: **부분 완료**
2. 검증 조건: 교차 모델(계획·검증 = Claude Opus 5.5, 구현 = Claude Sonnet 5.5의 별도 대화). 설계를 한 대화가 검증했다(30-verification 2절). 검토한 코드 상태: 운영 저장소 main `43f0ee2a3d858196810f06abfe5efeefde7d5cb5`, 후보 브랜치 `hermes-hejo-jino-booking-ua-20261128` `e0189e1d`, 서버 실행 원본 sha256 `8f4d2917…3153`. 플러그인이 수집한 "변경 없음"은 hejo 구현 worktree 기준이다. 실제 변경은 운영 저장소에 있어서 직접 확인했다.
3. 설계 적합성(4.2): 고친 자리·값은 요구를 충족한다. `bd34ee39..43f0ee2a`의 `__init__.py` 차이는 `BOOKING_ITEMS_URL` 바로 아래 상수 한 줄뿐이고, 값은 `55b305f6^`과 글자 그대로 같다(REQ-BA-01). **설계 결함 1건(V-1):** handoff 9절이 서버 쓰기를 `__init__.py` 한 파일로 묶었다. 그런데 운영 저장소 `hermes/`는 `./sync`가 서버에서 다시 채우는 사본이다. 그래서 새 시험 파일이 다음 `./sync`(04:30 자동 기록)에서 main에서 지워지고, REQ-BA-02("시험이 같은 고장을 잡는다")가 오래 유지되지 않는다.
4. 직접 확인한 것:
   - `git show --stat 43f0ee2a`: 경로 3개(`__init__.py` +1, `tests/test_booking_request.py` 새 파일, `ops-targets.md`). 보고에 없는 변경 없음. 다른 미커밋 변경(tiny-hippo 학습, APPROVE-RESULT 문서, black-cow MEMORY.md)은 커밋에 없음.
   - 실행 원본 sha256 = 미러 sha256 = `8f4d2917462ebb6f8c88b2f2714339000c93897f902683ec565f23c362383153`.
   - 시험 파일을 읽었다. 기대 머리글은 시험 안에 그대로 적혀 있고(제품 상수에서 가져오지 않음), `urlopen`만 가짜이며 `_booking_get`·`_booking_items_url`은 실제 코드다. AT-BA-01~03 기대값이 수락 시험 명세와 같다. 요청 3개 단정은 룸 2개 + 목록 1개와 맞고, `_booking_opens_lookup`에 items를 넘기므로 요청이 더 생기지 않는다.
   - 검증자 실행(게이트웨이 Python, 임시 `HERMES_HOME`, main `43f0ee2a`): `test_booking_request.py` + `test_instagram_dm.py` + `test_guide_edit.py` **404 passed**, live guard 0.
   - 돌연변이: 구현 담당의 `mutation.log`(5개 모두 `NameError`)를 읽었고 다시 하지 않았다.
   - 서버(증거 3): `at-ba-05.log` ok True·rooms 7. 직원 `errors.log`에서 교체(22:50:21) 뒤 새 `NameError` 0줄(검증자가 다시 셈). `agent.log`의 `Availability lookup failed`는 교체 전 2줄뿐.
   - 도달한 증거 수준: TASK-01 = 2, TASK-02 = 3(요구 수준 도달). 4(AT-BA-06)는 미실행.
5. 지적 목록:
   - V-1. 위치: handoff.md 9절 TASK-02, 서버 `<직원 홈>/plugins/instagram-dm/tests/`. 위반 기준: REQ-BA-02, 공통 6.2(원본 한 벌). 근거: impl-report 10절, 운영 저장소 AGENTS("`hermes/`는 `./sync`가 매번 비우고 다시 채우는 사본"), 서버에 `tests/test_booking_request.py`가 없음(ls 확인). 등급: 차단. 보낼 곳: 기획설계(이 판정의 보완 계획). 처분: 2026-11-29 사장이 서버 tests 폴더 복사를 허가했다. 보완 TASK-03으로 처리한다.
   - 비차단·기술 부채: 없음(정적 검사 없음은 spec 4절 대안 2로 결정된 범위 밖).
6. 기획설계로 넘긴 것: V-1(보완 TASK-03, 아래 8절).
7. 미검증 범위와 남은 위험: `_booking_facts`(안내자료 대조) 경로는 실제 서버에서 따로 부르지 않았다. 같은 `_booking_get`을 거치고 기존 시험이 덮는다. AT-BA-06은 사장 관측이다. 운영 저장소 main은 `origin/main`보다 2커밋 앞선다(`bd34ee39` HEJO-PROFILE-FIX 기록 + `43f0ee2a`). 푸시하면 둘 다 올라간다.
8. 미완료 원인: **설계 오류**(서버 쓰기 범위가 사본 구조를 반영하지 않음). 완료까지 남은 조건: TASK-03. 서버 `<직원 홈>/plugins/instagram-dm/tests/test_booking_request.py`에 main `43f0ee2a`의 같은 파일을 복사한다(sha256 같음, 재시작 없음). 그다음 운영 저장소에서 `./sync` 뒤 `git status`에 이 시험 파일 변경이 없는지 확인한다. 04:30 자동 기록이 이미 지웠다면 그 커밋과 경로를 보고한다.
9. 현재 명세 반영 요청: 완료 판정 때 결정한다. hejo 현재 명세 영향은 없다고 본다(운영판 플러그인 동작 복원).

## 검증 판정: HEJO-BOOKING-UA-20261128 (2회차, 2026-11-29)

1. 판정: **완료**
2. 검증 조건: 교차 모델(1회차와 같음). 검토한 상태: 운영 저장소 main `c0f142df668690f29b46e343e4a8d4bb898e706d`(= `origin/main`), 서버 실행 원본 `__init__.py` sha256 `7e9690b9…482c`(HEJO-APPROVE-RESULT `ffba5e3f` 적용 뒤).
3. 설계 적합성: 1회차 3절과 같다. V-1의 결과(시험 파일이 사본에서 사라짐)는 실제로 일어나지 않았다(아래 4절).
4. 직접 확인한 것:
   - 서버 `<직원 홈>/plugins/instagram-dm/tests/test_booking_request.py`가 있다(2026-11-28 23:03). sha256 `b81eda6a…db44` = main `43f0ee2a`의 파일 = 04:30 자동 기록 뒤 main `c0f142df`의 파일. 이 시험 파일의 이력은 `43f0ee2a` 하나뿐이라 자동 기록이 지우지 않았다.
   - 뒤에 적용된 HEJO-APPROVE-RESULT 실행 원본에도 `BOOKING_USER_AGENT`가 498줄에 그대로 있다. 미러 sha256 = 실행 원본.
   - 검증자 실행: main의 `test_booking_request.py` 5 passed(임시 `HERMES_HOME`, 게이트웨이 Python, live guard 0).
   - 직원 `errors.log`의 11-28 이후 예약 `NameError`는 고치기 전 2줄(22:39)뿐이다.
   - `git merge-base --is-ancestor 43f0ee2a origin/main` = 포함. `ls-remote origin refs/heads/main` = `c0f142df`.
5. 지적 처분: V-1은 **해결됨**. 서버 tests 폴더에 같은 파일이 이미 들어가 있어서 TASK-03은 할 일 없이 닫는다. 남은 차단 지적은 없다.
6. 기획설계로 넘긴 것: 없음.
7. 미검증 범위: AT-BA-06(사장 관측)은 [미실행]이다. 요구한 증거 수준 3은 도달했다. 보관본 `.build/booking-ua/backup/`은 이 판정으로 지워도 된다.
8. 미완료 원인: 해당 없음.
9. 현재 명세 반영: hejo 현재 명세 영향 없음(운영판 플러그인 동작 복원). 운영 저장소 `docs/흑우.md`에 남길 내용 없음.
