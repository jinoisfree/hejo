# 판정 1회 — HEJO-HISTORY-OPS TASK-01·02 (2026-11-25)

검토 대상: 운영 worktree 브랜치 `hejo-history-ops-20261125`, HEAD C1 `542e3aceb3d0d78c9734ebf11a0ac9e0efc647b5`(부모 `632d090`), 미커밋 C2 후보 6파일. 구현 보고는 `.build/history-ops/impl-report.md`(추적 제외)에 있다. 운영 모드: 교차 모델.

## 직접 확인
- C1: `git log` 결과 `542e3ac` → `632d090`이다. 보고서의 AT-HO-01 비교 로그(`ops-c1-diff.log`, 22개 경로가 원본과 일치하고 지정 3파일은 바이트가 같음)를 확인했다. 운영 쓰기 흔적은 없다.
- C2 후보 diff는 `history_search.clusters`를 CoreFoundation `CFStringGetRangeOfComposedCharactersAtIndex`로 바꾸고 regex import를 없앴다. 인계 9-(2) 그대로다.
- AT-HO-03 실패는 재현된다. 계획 담당이 24개 문자열로 더 넓게 조사한 결과(`.build/history-ops/planner-probe-*`), CoreFoundation 합성 문자 범위는 Swift와 **6종에서 다르다**:
  - CRLF, `\r\r\n\n`
  - 제어문자+결합 부호(`\t́`)
  - 태국어 SpacingMark(`กำ`)
  - Prepend(`؀١`)
  - 일반 글자 사이 ZWJ(`a‍b`)
  
  즉 CoreFoundation은 확장 표시 문자(UAX #29) 분리가 아니다.
- 같은 24개를 macOS 기본 라이브러리 `/usr/lib/libicucore.A.dylib`의 `ubrk_open(UBRK_CHARACTER)`로 나누면 Swift와 **24/24 일치**한다(시스템 Python `-I`, macOS 27.2).
- AT-HO-04b의 설정 오류는 코드 결함이 아니다. 진단 플러그인으로 잡은 최초 예외는 `gate/local.py:88` `socket.bind`의 `OSError: AF_UNIX path too long`이다. pytest 기본 임시 경로가 길어서 생긴 일이다. `--basetemp`를 짧은 `/tmp` 아래로 주자 `gate/tests/test_history_transport.py`가 **13개 모두 통과**했다(새 503 시험 포함, C2 후보 트리).

## 원인 분류
설계 오류(계획 담당). D-02는 "CoreFoundation 합성 문자 범위 = Swift 표시 문자"라고 가정했는데 이 가정이 틀렸다. 구현은 인계서의 중단 조건을 지켜 멈췄다. 시험 임시 경로 길이는 인계서에 없던 환경 조건이다(계획 보완).

## 설계 적합성(4.2)
C1은 범위·금지 사항을 지켰다. C2 후보도 지시된 방식대로 만들었고, 대체 알고리즘을 덧대지 않고 멈췄다. 적합하다.

| 기준 | 판정 |
|---|---|
| AC-01 | 통과(C1) |
| AC-02~04 | 미충족 — 분리 방식 교체 필요 |
| AC-05·06 | 미착수(TASK-02) |

## 결론
미완료. 보완 계획 3판: 분리 함수를 ICU 글자 경계(`libicucore`)로 바꾸고, 시험 문자열 묶음을 넓히고, pytest 임시 경로를 짧게 고정한다. [handoff.md](handoff.md) 3판, [tasks.md](tasks.md) D-03을 따른다.
