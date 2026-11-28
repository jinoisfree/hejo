# HEJO-BOOKING-UA 명세: 예약 화면 조회가 다시 되게

- 작업 ID: HEJO-BOOKING-UA-20261128 · 1판 · 2026-11-28
- 사용자 요청: hejo 고객 스레드에서 "예약을 왜 못 찾는지 확인해봐" → 원인 보고 → "고치자"
- 위험도: 일반(공통 4절). 버그 수정이다. 고객 DM 전송 경로·승인 경계·저장 구조는 건드리지 않는다. 다만 서버 실행 원본 교체와 게이트웨이 재시작이 따르므로 롤백 계획을 둔다(5절).
- 진행: 연합개발(계획 = 기획설계·검증, 구현 = 별도 대화)
- 실제 대상 값(직원 id, 실제 경로, 스레드 id): 운영 저장소 `docs/changes/HEJO-BOOKING-UA-20261128/ops-targets.md`

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 예약 화면 읽기(`_booking_get`과 그 요청 머리글 상수) | 도구 창고(고객 응대 칸, 아직 직원 플러그인 자리에 있음) | 서버 실행 원본 `<직원 홈>/plugins/instagram-dm/__init__.py` | 개발 | 갱신 때 교체 |
| 예약 사업자 번호 | 금고 | 사장 금고 `business.naver_booking_business_id`(읽기만) | 사장 | 영구 |
| 조회 증거 기록 | 직원 사물함 | `<직원 홈>/state/instagram-dm-availability.json` | 시설 런타임 | 영구(바꾸지 않음) |
| 운영 저장소 미러 | 정비 격납고 | 운영 저장소 `hermes/`(`./sync`가 채움) | 운영자 | 커밋 이력 |

점검표(hejo ARCHITECTURE 8절, 운영 저장소 ARCHITECTURE 5절):
1. 새 칸·두 번째 원본이 없다. 지워진 상수 하나를 원래 자리(`BOOKING_ITEMS_URL` 바로 아래)에 되살린다.
2. 원본은 서버 실행 원본 한 벌이다. 운영 저장소 `hermes/`는 `./sync` 사본이다. 후보는 운영 저장소 worktree에서 만들고, 실행 원본에 교체한 뒤 `./sync`로 맞춘다(HEJO-APPROVE-RESULT와 같은 방식).
3. 쓰기 주체: 코드가 금고를 쓰지 않는다. 사업자 번호는 지금처럼 읽기만 한다.
4. 수명: 갱신은 파일 교체 + 재시작이다. 롤백은 보관 파일 복원 + 재시작이다. 사물함은 건드리지 않는다.
5. 개인값: 머리글 값은 일반 휴대폰 브라우저 문자열이라 개인값이 아니다(금고 대상 아님, 11-27 이전에도 코드 상수였음). 시험에는 실제 사업자 번호·직원 id·경로를 넣지 않는다.

## 1. 현황 [확인]

1. 2026-11-28 22:39:49와 22:39:51에 고객 응대 직원의 `instagram_dm_availability` 도구가 두 번 다 0.01초 만에 `Availability lookup failed: NameError`로 끝났다(직원 `logs/errors.log`). 예약 서버에 연결하기 전에 멈췄다.
2. 원인: `__init__.py`의 `_booking_get`이 `BOOKING_USER_AGENT`를 쓰는데 파일 어디에도 정의가 없다. 운영 저장소 커밋 `55b305f6`(2026-11-27 16:11, "인스타·톡톡 제자리 설정 원본 정리")이 사업자 번호를 금고로 옮기면서 상수 줄 `BOOKING_USER_AGENT = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"`까지 같이 지웠다.
3. 실행 원본과 운영 저장소 main `bd34ee39`의 미러는 sha256 `fbc8d88abe0b6b856393e513edb85c4cbbb16b3aaf71769c8540b05e4c6bdca5`로 같다.
4. `_booking_get`을 쓰는 곳은 셋이다. (가) `_availability_result`(고객 예약 가능 답, 이번 실패) (나) `_booking_facts`(안내자료 수정 때 예약 화면 대조. 예외를 삼키고 `error: NameError`로 "확인 불가"가 됨) (다) `_booking_opens_lookup`(items 없이 부를 때. 지금은 (가)가 items를 넘기므로 거치지 않음). 셋 다 11-27 오후부터 고장이다.
5. 시험이 못 잡은 이유: 예약 시험(`test_instagram_dm.py`·`test_guide_edit.py`) 5곳이 모두 `_booking_get` 자체를 가짜로 바꿔 끼운다. 고장 난 줄이 시험에서 한 번도 실행되지 않는다.
6. 같은 파일들(instagram-dm 8개 모듈 + 톡톡 `bridge.py`)을 AST로 훑었을 때 정의 없이 쓰는 이름은 이것 하나다(`__file__` 제외).
7. 첫 알림 카드의 "조회 도구가 없음"은 고장이 아니다. 톡톡 초안 실행은 일부러 도구 없이 돈다(`naver-talk-none`). 범위 밖이다.
8. 같은 `__init__.py`를 HEJO-APPROVE-RESULT TASK-01 후보(`0e75b258`, base `836dc77`)가 바꾸며 서버 적용(TASK-02)을 기다린다. 후보가 바꾸는 곳은 2700줄 이후이고, 이 작업은 500줄 근처라 겹치지 않는다.

## 2. 요구

- REQ-BA-01: 예약 화면 조회(`_booking_get`)가 다시 동작한다. 요청 머리글은 11-27 이전과 같은 휴대폰 브라우저 문자열이다.
- REQ-BA-02: 시험이 실제 `_booking_get` 본문을 거쳐서, 같은 종류의 고장(정의 없는 이름, 머리글 빠짐)을 잡는다. 네트워크는 시험에서 가짜다.
- NFR-BA-01: 고객 전송, 승인 경계, 조회 결과의 뜻(`예약 가능`/`마감`/`일정 없음`, 실패 때 "추측하지 말라" 문구), 사물함 형식은 바뀌지 않는다.

## 3. 수락 기준

- AC-01(REQ-BA-01): 후보 `__init__.py`에서 `_booking_get(url)`이 `urllib.request.urlopen`에 넘기는 요청의 `User-Agent`가 2절의 문자열과 정확히 같다. 응답 JSON을 그대로 돌려준다.
- AC-02(REQ-BA-01): `URLError`·`TimeoutError`·잘못된 JSON이면 지금처럼 `InstagramError`("…could not be read (…). Availability is unknown; do not guess…")가 나고 `NameError`는 나지 않는다.
- AC-03(REQ-BA-02): `urlopen`만 가짜로 바꾸고 `_availability_result({"date": <미래 날짜>})`를 실제 `_booking_items_url`·`_booking_get`으로 돌리면 `ok: true`이고 rooms·summary가 가짜 응답과 맞다. 상수를 다시 지운 파일에서는 이 시험이 실패한다(돌연변이 확인).
- AC-04(NFR-BA-01): 기존 instagram-dm 시험 전체가 기준과 같은 통과·실패 목록이고, `./airport-check`가 종료 0이다.
- AC-05(REQ-BA-01, 실제 환경): 서버 교체·재시작 뒤 게이트웨이 Python으로 실행 원본을 불러 `_availability_result({"date": <7일 뒤>})`를 부르면 `ok: true`이고 rooms가 1개 이상이다(실제 예약 화면 읽기만. 사물함 쓰기 없음, 사업자 번호 출력 없음). 새 게이트웨이 프로세스가 파일 교체 뒤에 시작됐고, `errors.log`에 새 `NameError`가 없다.
- AC-06(사장 관측): 사장이 hejo에서 직원에게 예약 확인을 다시 시키면 조회 결과(가능/마감/일정 없음)가 답에 나온다.

## 4. 설계

- 고칠 자리: `__init__.py` `BOOKING_ITEMS_URL` 바로 아래에 상수 한 줄을 되살린다. 다른 코드는 바꾸지 않는다.
- 대안 1(채택 안 함): 머리글 값을 금고·지시서로 옮긴다. 사장이 정할 값이 아니고 개인값도 아니라 코드 상수가 맞다(운영 저장소 AGENTS "값은 금고"는 사장·사업 값에 대한 규칙).
- 대안 2(채택 안 함): 정의 없는 이름을 잡는 정적 검사(pyflakes 같은 것)를 새로 들인다. 새 도구·새 검사 칸이 생기고 서버 Python에 pyflakes가 없다. 이번 범위는 실제 본문을 거치는 회귀 시험으로 충분하다(REQ-BA-02).
- 기존 경로 판정: `_booking_get` 유지(상수만 복원). 기존 가짜 `_booking_get` 시험 5곳은 유지한다(다른 것을 시험함). 새 시험은 `urlopen` 층에서 가짜로 바꾼다.
- 변경 성격: 버그 수정(11-27 이전 동작으로 복원). 동작 비교 기준은 `55b305f6^`의 같은 상수다.

## 5. 운영·롤백

- 적용(TASK-02)은 HEJO-APPROVE-RESULT spec 5절 순서를 줄여 따른다. ① 사전 확인: 게이트웨이 유휴(처리 중인 턴 없음), 직전 시작 뒤 300초 초과, 실행 원본 sha256 = 1절 3의 값. 다르면 멈추고 보고한다. → ② 원본 파일 보관(`<HOME>` 밖, worktree `.build/booking-ua/backup/`, 작업 판정 뒤 삭제) → ③ 후보 파일 교체(realpath 실제 파일, 임시 파일 + 이름 바꾸기) → ④ `bin/hermes-plugin-store --check` → ⑤ 운영 저장소 `AGENTS.md` 절차대로 게이트웨이 전체 재시작 **1회**(새 프로세스 시작 시각 > 교체 파일 수정 시각, `gateway.log` 연결·`gateway.error.log` 새 줄 확인) → ⑥ AT-BA-05 → ⑦ 운영 저장소 main에 `./sync` → `./airport-check` → `git commit --only`.
- 롤백: 보관 파일 복원 + `__pycache__` 삭제 + 재시작 1회(추가 허가). 사물함은 되돌리지 않는다.
- HEJO-APPROVE-RESULT와의 순서: 이 작업이 먼저 서버에 들어간다(고객 예약 답이 지금 막혀 있음). 그러면 HEJO-APPROVE-RESULT TASK-02의 사전 sha256 확인값이 바뀐다. 그 작업은 후보 `0e75b258`을 이 작업이 만든 운영 저장소 main 커밋 위로 cherry-pick하고 새 "전" sha256으로 확인해야 한다(그 작업 tasks.md에 적어 둠).

## 6. 증거 수준(공통 5절)

- TASK-01: 2(임시 `HERMES_HOME`, 가짜 `urlopen`)
- TASK-02: 3(실제 서버 Python, 실제 예약 화면 읽기 탐침, 게이트웨이 로그). 4(AC-06)는 사장이 확인한다.
