# HEJO-REF-PHOTO 계획 검증 기록

## 1회차 (2026-11-26)
- 대상 계획 해시: `b72ee7670ef7079485cf1732eff731712afbf073783a22bb9a2125df8546b237`(spec 1판, 문서 커밋 `b4d8d1e`)
- 판정: BLOCKED(차단 3건)

| 지적 | 내용 | 처리 | 이유와 반영 위치 |
|---|---|---|---|
| RP-01 | TASK-04까지 포함한 운영 파일 전체를 AC-16·AT-RP-16·롤백에 반영. 기존 파일 복원, 새 모듈 제거, 등록 상태 회복 확인 | 수용 | 1판은 "두 파일"만 적어 TASK-04의 `__init__.py`·`pack.yaml`·`README.md`·새 모듈이 빠졌다. spec AC-16에 기존 파일 5개·그 시험과 `NEW_FILES`를 적고 후보 커밋과 sha256 일치를 요구했다. 롤백(spec 5.5)에는 기존 파일 복원, `NEW_FILES`와 캐시 삭제, 재시작 뒤 회복 확인을 넣었다. AC-28·AT-RP-28을 새로 만들어 기존 파일 sha256, 새 파일 0개, 문 링크 복귀, 등록 덤프 = 적용 전을 확인하게 했다. 롤백을 실제로 하지 않을 수도 있어 적용 전 임시 사본 홈에서 연습하게 했다. handoff 9번에는 impl-report에 적용 대상 전체 목록을 적게 했다 |
| RP-02 | AC-24의 예약·단발 실행 거절 입력 없음 | 수용 | AT-RP-24가 AT-RP-13 조합(방·인용·사장 아님)만 재사용해 예약·단발 경로가 빠졌다. 코드 근거(`hermes_governance/write_policy.py:58-65`, background면 `owner_chat` 거절 → `room_problem`이 `CCTV_REFERENCE_OWNER_CHAT_REQUIRED`)로 기대 코드를 정했다. 사장 hejo 방 환경에 `HERMES_CRON_SESSION=1`, `HERMES_SINGLE_QUERY_SESSION=1`을 각각 더한 입력을 AT-RP-24 (나)(다)로 넣고, 모델 대역 호출 0을 확인하게 했다 |
| RP-03 | 실물 확대 시험이 직원 답변을 관측하지 않음 | 수용 | 1판 AT-RP-27은 도구 오류가 없는지만 봐서, 직원이 판독을 전하지 않아도 통과했다. AC-27·AT-RP-27을 같은 턴의 (가) 도구 결과 `ok: true`·`answer` 있음, (나) 최종 답변이 그 판독을 전달하고 "확대할 도구가 없다" 같은 문장이 없음으로 바꿨다. 근거는 `state.db`(읽기 전용)의 tool 결과 행과 다음 assistant 행을 짝지어 증거 파일로 남긴다 |

반영 결과: spec 2판, 수락 시험 명세 2판(AT-RP-28 추가), tasks·handoff 갱신. 2회차 검증을 요청한다.
