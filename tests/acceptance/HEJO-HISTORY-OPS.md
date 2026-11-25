# 수락 시험 — HEJO-HISTORY-OPS

명세: [spec](../../docs/changes/HEJO-HISTORY-OPS-20261125/spec.md). 상태: 명세 작성(계획 담당), 코드 = 아래 표시대로, 실행 전.
Python은 Hermes 시험 환경(test-environment venv + runtime workspace를 PYTHONPATH)과 Hermes 실행 환경(runtime venv)을 읽기 전용으로 쓴다. 꾸러미를 설치하지 않는다.

| 시험 | AC | 방법 | 기대값 출처 |
|---|---|---|---|
| AT-HO-01 | AC-01 | `git diff 632d090 C1 -- <경로>`와 `git diff 27e0e95 5958959 -- <같은 경로>`를 경로별로 비교(경로 집합 = `gate/ schemas/ tests/acceptance/test_slack_move_gate.py`). 그 밖 경로 `git diff --stat 632d090 C1`이 비어 있음. `gate/telegram_comments.py`·`install/check_google_compat.py`·`install/google-connection-support.json`이 C1에서 `632d090`과 바이트가 같음 | `5958959`(검증된 기록 전송) |
| AT-HO-02 | AC-02 | `git grep -n "regex" C2 -- gate README.md`에서 import·요구 검사·requirements 줄이 없음(시험 문자열 속 단어 "regex"는 제외 목록으로 기록). `check_requirements`의 이름 목록이 `("aiohttp","jsonschema")` | spec AC-02 |
| AT-HO-03 | AC-03 | 구현 담당이 만드는 `gate/tests/test_grapheme_parity.py`: 시험 중 임시 폴더에서 `swiftc`로 작은 Swift 프로그램을 만들어 고정 문자열 묶음의 `count`와 N=0..count+1의 `prefix(N)`를 JSON으로 출력하고, 문의 분리 함수 결과와 전부 비교. 문자열 묶음은 spec AC-03의 아홉 종류를 모두 포함 | 같은 Mac의 Swift 표준 라이브러리 |
| AT-HO-04 | AC-04 | (가) 실행 환경 Python: `python -I -B -c "import sys; sys.path.insert(0, '<C2 트리>'); import gate; assert gate.check_requirements(); import gate.server"`(PYTHONPATH에 runtime workspace) 종료 0. (나) 시험 환경: `python -m pytest gate/tests tests/acceptance -q -p no:cacheprovider`를 C2와 `632d090`에서 각각 실행해 실패 집합 비교, 새 실패 0. `gate/tests/test_history_*.py`·`test_telegram_comments.py`는 따로도 실행 | spec AC-04 |
| AT-HO-05 | AC-05 | 구현 담당이 만드는 앱 시험: `IslandModel` 입력 status=`.updateRequired` → activity kind problem, text = `GateClient.Status.updateRequired.text`, action nil, tone red. 서랍 Snapshot에서 그 상태면 warning = 같은 문장. 기존 `revoked·wrongCode·storageError·tooLarge`·연결 끊김 표시 시험은 그대로 통과 | spec AC-05 |
| AT-HO-06 | AC-06 | 공개 새 브랜치 최종 트리에서 `bash scripts/test.sh`, `bash app/scripts/build.sh`, Hermes 실행 환경 Python으로 `scripts/scan_private.py`. 같은 명령을 `570c611`에서도 실행해 실패 집합 비교(기존 설정 보호 검사 단독 실패는 선례대로 기록) | 기준 `570c611` |
| AT-HO-07 | AC-07 | TASK-03 인계서에서 정한다(운영 쓰기) | — |
