# HEJO-HISTORY-OPS 계획 검증 기록

## 1회차 (2026-11-25) — BLOCKED, planHash `ebdfc38a…0b00`

| 지적 | 등급 | 내용 | 처리 | 근거·반영 |
|---|---|---|---|---|
| R1 | 차단 | CoreFoundation이 없을 때 실제 capabilities HTTP 응답이 503인지 확인하는 수락 시험이 없다 | **수용** | 직접 확인: `5958959` `gate/server.py:215-221`에서 `history_search_available()`가 거짓이면 503 `unavailable`을 돌려준다. spec AC-02는 이 동작을 요구하는데, 시험은 regex가 없는지만 봤다. C2가 분리 함수를 바꾸면 이 경로가 깨질 수 있다. 반영: **AT-HO-04b** 추가(CF 부재를 흉내 내 aiohttp 시험 클라이언트로 503·`unavailable`·`history-v1` 광고 없음, 다른 알고리즘으로 조용히 대체하지 않음, CF가 있으면 200). handoff 9-(2)(4) |
| R2 | 차단 | 공개 후보에서 AT-HO-05 앱 시험을 따로 실행해 통과했다는 요구가 없다. 앞쪽 pytest가 기준과 같은 이유로 실패하면 앱 시험이 아예 돌지 않은 것이 가려질 수 있다 | **수용** | 직접 확인: `570c611` `scripts/test.sh`는 `set -eu`이고 pytest → gateway_delivery → `app/scripts/test.sh` 순서다. 앞이 실패하면 앱 시험은 실행되지 않는다. "기준과 실패 집합이 같다"만으로는 AT-HO-05 미실행을 잡지 못한다. 반영: **AT-HO-06b** 추가(`bash app/scripts/test.sh` 단독 실행, 로그에 AT-HO-05 통과. 기존 설정 보호 단계만 실패하면 그 앞 진입점을 하나씩 실행해 종료 0. 증명이 없으면 불합격). AT-HO-06에 이유 명시, handoff 9-(9) |
| R3 | 차단 | `python -I`는 PYTHONPATH를 무시하는데 import 시험이 PYTHONPATH에 기대고 있다. 그러면 후보 트리나 runtime workspace를 실제로 읽지 않은 채 통과·실패할 수 있다 | **수용** | 사실 확인: `-I`는 `PYTHON*` 환경 변수를 무시한다. 1판 AT-HO-04(가)는 runtime workspace를 PYTHONPATH로만 넣었다(`5958959` `gate/server.py:24`의 Hermes `gateway` import에 필요). 반영: AT-HO-04(가) 명령을 `sys.path[:0]=[후보 트리, runtime workspace]`(명령 인자)로 바꾸고, 출력한 `gate.__file__`이 후보 아래인지 확인한다. 소스 트리와 조립본 모두 같은 방식. handoff 9-(5) |

반박·보류 없음. 수정 문서: `tests/acceptance/HEJO-HISTORY-OPS.md`(AT-HO-04 수정, 04b·06b 추가), `handoff.md` 2판.

## 2회차 (2026-11-25) — APPROVED, planHash `2bb45f4a…f6320`

지적 없음. 계획(handoff 2판, AT-HO-01~06b)을 그대로 유지한다.
