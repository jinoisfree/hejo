# HEJO-BOOKING-UA 수락 시험 명세

- 상태: 명세 확정(spec 1판) · 코드 미작성 · 미실행
- 기대값 출처: [spec.md](../../docs/changes/HEJO-BOOKING-UA-20261128/spec.md) 3절
- 코드 위치(구현 담당이 옮김): 고객 응대 플러그인 시험 폴더 `instagram-dm/tests/test_booking_request.py`(새 파일). 기대값을 바꾸지 않는다.
- 공통 조건: 기존 `tests/conftest.py`의 임시 `HERMES_HOME`·가짜 금고 구성을 쓴다. 가짜 사업자 번호는 숫자로 된 가짜 값이다. 실제 네트워크 연결 0회(`urllib.request.urlopen`을 가짜로 바꿈). 실제 사물함·기록장 쓰기 금지.
- 기대 머리글 값 `UA` = `Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1`

| AT | AC | 입력 | 기대 |
|---|---|---|---|
| AT-BA-01 | AC-01 | 가짜 `urlopen`이 받은 `Request`를 기록하고 `b'[{"bizItemId": 1}]'`을 돌려줌. `_booking_get("https://example.invalid/x")` | 반환 `[{"bizItemId": 1}]`. 기록한 요청의 `User-Agent` 머리글 = `UA`. 시간 한도 인자 = 모듈의 `TIMEOUT_SECONDS` |
| AT-BA-02 | AC-02 | 가짜 `urlopen`이 (1) `URLError` (2) `TimeoutError` 발생 (3) `b'not json'`을 돌려줌 | 셋 다 `InstagramError`, 문구에 `could not be read`와 각 예외 이름이 있음. `NameError` 없음 |
| AT-BA-03 | AC-03 | 가짜 `urlopen`이 URL에 따라 응답: biz-items → 룸 2개, hourly-schedules → 그 날짜의 판매 슬롯(룸1은 남음, 룸2는 다 참). `_availability_result({"date": <오늘+3일>})`. `_booking_get`·`_booking_items_url`은 바꾸지 않는다 | `ok: true`, rooms = [룸1 `예약 가능`, 룸2 `마감`], summary가 `예약 가능한 룸이 있다.`로 시작. 가짜가 받은 모든 요청의 `User-Agent` = `UA`, URL에 가짜 사업자 번호 포함 |
| AT-BA-03m | AC-03 | 돌연변이: 후보 파일에서 상수 줄만 지운 사본으로 AT-BA-01·03 실행(시험 파일 밖 일회성 확인, 결과만 로그에 남김) | 둘 다 실패(`NameError`). 원래 후보로 되돌리면 통과 |
| AT-BA-04 | AC-04 | 착수 커밋에서 instagram-dm 시험 전체 기준 실행 → 후보에서 다시 실행. `./airport-check` | 기존 시험의 통과·실패 목록 변경 0, 늘어난 것은 새 파일 시험뿐. `./airport-check` 종료 0 |
| AT-BA-05 | AC-05 | 서버(교체·재시작 뒤): 게이트웨이 Python(`gateway_python.newest`)과 실제 `HERMES_HOME`으로 실행 원본 `__init__.py`를 불러 `_availability_result({"date": <오늘+7일>})`만 호출. `_availability`(사물함 쓰기)는 부르지 않는다 | `ok: true`, rooms ≥ 1, 각 status가 `예약 가능`/`마감`/`일정 없음` 중 하나. 출력은 ok·룸 수·status 집합·summary 첫 문장만(사업자 번호·URL 출력 금지). 새 게이트웨이 시작 시각 > 교체 파일 수정 시각. 직원 `errors.log`의 새 `NameError` 0줄. 사물함 `instagram-dm-availability.json` 수정 시각 그대로 |
| AT-BA-06 | AC-06 | 사장이 hejo에서 직원에게 예약 확인을 다시 시킴 | 답에 조회 결과가 나옴(도구 오류 문구 없음). 사장 관측 |
