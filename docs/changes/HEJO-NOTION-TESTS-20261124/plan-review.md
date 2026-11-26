# 계획 검증 기록

## 1회차

- 대상: [handoff.md](handoff.md) 첫 판(planHash `125860cd26b8071eca44cb3ac57ba784ae9bcf6497da64f248ab63aac2774d7a`)
- 결과: BLOCKED(차단 2, 권고 1)

| 지적 | 처분 | 이유 | 반영 |
|---|---|---|---|
| PR-01 (차단) `test_hna_r1.py`가 `parents[2]/swift-options.json`에 써서, 실행본에서 돌리면 `~/.hermes/plugin-store/swift-options.json`이 생긴다 | 수용 | [확인] `tests.patch:891`. 실행본 `tests`의 `parents[2]`는 `plugin-store/`다. 2026-11-24 현재 그 파일은 없다. 허가한 5파일 밖 쓰기이고 롤백에도 없었다. pytest·Python 캐시 쓰기도 같은 문제다 | 시험은 링크 보존 임시 사본 `T/plugin-store/team-kit`에서만 돌린다. 사본은 실행본 목록 A와 같아야 하고(시험 캐시 제외) 5파일 해시도 `afterSha256`과 같아야 한다. 통과 뒤에만 5파일을 실행본에 복사한다. 실행본 A↔B 차이가 정확히 5파일인지와 `swift-options.json`이 없는지를 AC-02·AC-03으로 확인한다. 승인된 패치와 기대값은 바꾸지 않는다 |
| PR-02 (차단) 가짜 명부·가짜 HTTP로 돌리는 pytest를 증거 수준 3으로 지정했다 | 수용 | [확인] 공통 5절: 대역 통합(2)을 실제 실행(3)으로 보고하지 않는다. 같은 후보의 이전 판정도 수준 2로 수락했다(`../HEJO-NOTION-API-20261123/verdict.md`의 TASK-03D-1-R1). 실행본 코드와 같은 파일이라는 점만으로는 실제 실행 환경 증거가 아니다 | 필요·도달 증거 수준을 2로 바꿨다. 해시·목록 대조, 커밋, airport-check는 증거 수준과 별도로 기록한다 |
| PR-03 (권고) AC-03의 "5파일 외 변경 없음"과, `./sync`가 모은 다른 변경은 그대로 두라는 참고가 서로 맞지 않는다 | 수용 | 판정 대상을 둘로 나누지 않아 모순이었다 | AC-03은 실행본 team-kit의 A↔B 대조로 한정했다. AC-04는 이 작업의 커밋 diff가 정확히 5파일인지로 판정한다. `./sync`가 함께 모은 다른 변경은 1단계 `git status`와 비교해 목록으로만 보고하고 판정에서 뺀다 |

반박·보류는 없다.

## 2회차

- 대상: 1회차 보완 뒤 [handoff.md](handoff.md)(planHash `7839b01a75e92471c7012b30c6d02516c5d7effd4e93fb4494282792bc4a458f`)
- 결과: APPROVED, 지적 없음.
- 처분: 처리할 지적이 없어 계획을 그대로 유지한다. 인계서는 바꾸지 않았다.
