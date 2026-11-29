# HEJO-LINK-TALK 검증 판정

## 1회차 (2026-11-29) — TASK-00 계획 독립 검토: 통과, 작업 전체는 미완료(구현 전)

- 대상: hejo 커밋 `2014dd5b048956c3cd593340c7725db90e648ffa`, 바뀐 파일 `docs/changes/HEJO-LINK-TALK-20261129/plan-review.md` 1개(118줄). 플러그인 수집 변경 통계와 보고가 같다. 작업 트리의 다른 미추적 파일(`docs/changes/4170ef93…/logs/`)은 다른 작업의 것이다.
- TASK-00 완료 조건(코드 대조 검토를 문서로 남김, 코드·상태·원본 무변경)을 충족했다. 커밋 범위가 문서 하나다.

### 직접 확인
- `plan-review.md` 전체를 읽었다. 막힌 곳 B-1~B-4, 빠진 저장소 M-1~M-4·S2, 순서 S-1~S-9, 디스코드 Select 선택 읽기, 7절 요청이 근거 행 번호와 함께 있다.
- 실행 원본과 미러의 바꿀 파일 sha256 일치(`link_decisions.py` `c31d47f0`, `button_policy.py` `7f7f4ae7`)를 다시 확인했다. 운영 저장소 HEAD `ee4ab72b`.
- 검토의 가짜 입력 실험(엄격 모드 거부, 🟡이면 대기 집합 비어 있음)은 임시 복사본에서 했다고 적혀 있다. 로그 파일은 남기지 않았다. 결론이 코드 구조(두 겹 거름망, `presentation`의 표식→`reply_state`)와 맞아 수용한다.

### 설계 적합성(4.2)
- 검토는 spec 3판의 설계 결함을 정확히 짚었다. 그대로 구현하면 체크 목록이 글로 나가거나(B-1) 앱에 안 그려지고(B-3), 제출 이름은 규격에 실리지 않는다(B-2). 계획 쪽 결함이다.
- 처분: spec 4판 2a절(D4-1~D4-8)에 모두 반영했다. B-4는 사장이 "체크 제출 = 승인"으로 정했다(2026-11-29). 수락 시험도 4판에 맞게 고쳤다(AT-LT-05·08·09·13·13b~d·17·22~24·30).

### 지적
| # | 등급 | 내용 | 원인 분류 | 처분 |
|---|---|---|---|---|
| V1-01 | 차단(계획) | spec 3판 B-1~B-4 | 설계 결함 | spec 4판 2a절 반영 완료 |
| V1-02 | 보완(계획) | 저장소 M-1·M-2 누락, S2 처리 방향 반대, 순서·이어 하기 충돌 | 설계 결함 | D4-5·D4-6 반영 |
| V1-03 | 정보 | 방법 A 실서버 상호작용 [미실행] | — | TASK-02 가짜 상호작용 시험, 실서버는 사장 관측(AT-LT-30) |

### 판정
- TASK-00: 완료. 작업 전체: 미완료(구현 전). 다음: TASK-01(team-kit)·TASK-02(문) 착수.

## 2회차 (2026-11-29) — TASK-01·02 후보: 통과, 작업 전체는 미완료(서버 적용 전)

- 대상: team-kit 운영 저장소 worktree 브랜치 `hermes-hejo-jino-link-talk-20261129` 커밋 `0d4995ef8fbc53912052b4af438a8cc7b0844839`·`8e7a65934ab832a9fa974dfed990858f42c3b228`(시작 `ee4ab72b`, 24파일 +1966/−75). hejo 문 공개 `40ca6cc6c58d41de27fb24feb95af9fc9797025a`(시작 `f85f205`, 4파일 +318/−2), 운영 문 줄 `73f31ef5c9382ef3498767f92cecf248656fd412`(시작 `392c23f`, 같은 4파일). 보고서 hejo `e46e8dc`. 플러그인 수집 변경(hejo main = 보고서 1개)과 보고가 맞다. 코드 커밋은 worktree 브랜치에 있다.

### 직접 확인
- team-kit `tests/test_link_talk.py`+`tests/test_button_policy.py`를 빈 임시 `HOME`으로 다시 돌렸다: 65 passed(34+31).
- 기준·후보 실패 목록(`baseline-team-kit.failed`/`after-team-kit.failed`) diff 없음. 공개 문 후보 실패에 기준에 없는 새 실패 없음. 실제 데이터 해시 `real-before.txt`=`real-after.txt`.
- 공개·운영 줄 `gate/discord.py` 바이트 동일(`cmp`). 공개 후보는 `github/main` 위 빨리 감기 가능.
- 코드 읽음: `work_forget.forget` — 첫 실행만 재확인, 원본(a) → 장부(c, (a) 뒤 사본) → 저장소(b) → 진단(d) → 쓸기(e), 단계 전 사본·`done` 저장, 원본 실패 시 장부 이하 진행 안 함. 디스코드 `checklist_interaction` — 짝 확인이 `on_interaction` 맨 앞에서 먼저 돌고, 선택은 `edit_message`로 `default`를 다시 그리며, `작성`은 메시지의 `default`를 읽어 앱과 같은 `선택: …`을 `adapter.receive`로 넣는다. `component_signature`가 Select를 따로 처리한다.
- 원본 삭제 길(`default_call_tool`): `model_tools.handle_function_call(..., skip_pre_tool_call_hook=True)`. 건너뛰는 것은 플러그인 `pre_tool_call` 전부다. team-kit에서는 `app_tools.register`의 `gate`(= `write_policy.gate`: 소유자 확인 + 삭제 승인 요구)와 `_personal_mutation_approval`(개인 업무 승인)이다. 둘 다 소유자·승인 관문이다. 실행 미들웨어 `execution`은 그대로 돌아 `owner_chat`을 다시 확인하고 `native` 문맥으로 처리 함수를 부른다. 호스트도 승인 뒤 실행에서 같은 인자를 쓴다(`agent/tool_executor.py` 1694행). 사장 결정 "체크 제출 = 승인"(D4-4)과 맞고, 호출마다 `owner_ok()`를 따로 확인하며 승인 요약을 `rows`에 남긴다.

### 설계 적합성(4.2)
- 칸: 조정자는 저장소 목록만 갖고, 저장소별 찾기·지우기·되살리기는 각 기존 모듈에 있다(두 번째 형식 원본 없음). 새 상태 파일 없음. 운영 정책 파일 무변경. 문은 기록장 레코드 종류·통신 규격 무변경. spec 2a절 D4-1~D4-8과 맞다.
- 보고된 계획 차이(`td` 대신 호스트 공식 진입, 디스코드 시험 위치, 재확인 비교 범위, S6 되살리기를 취소 상태로)는 모두 수용한다. 원본 삭제 길이 실서버에서 맞지 않으면 원본만 실패하고 업무 기록은 그대로 남는 안전한 실패다.

### 지적
| # | 등급 | 내용 | 원인 분류 | 처분 |
|---|---|---|---|---|
| V2-01 | 정보 | 원본 삭제 실호출·디스코드 실제 `edit_message`(웹후크 글) [미실행] | 환경(실제 삭제·실제 상호작용 금지) | TASK-03에서 도구 등록 이름만 읽기 확인, 실제 동작은 사장 관측 AT-LT-30 |
| V2-02 | 정보 | `scripts/test.sh` 전체는 기준부터 첫 단계 실패로 끝까지 못 감 | 환경(기준 실패) | 같은 pytest 단계를 기준과 비교한 것으로 갈음 |

### 판정
- TASK-01·02: 통과(증거 수준 2). 작업 전체: 미완료. 남은 것: TASK-03(서버 적용), TASK-04(공개 푸시 대상), 사장 관측.

## 3회차 (2026-11-29) — TASK-03 서버 적용: 통과. 남은 것은 푸시 승인과 사장 관측

- 대상: 운영 저장소 main `5fc52892650f064b6c699181bee941e25bc350c9`(24파일, 부모 `ee4ab72b`), 서버 문 새 릴리스 `/Users/Shared/hejo-releases/73f31ef5c938-link-talk`, 보고서 hejo `9bc7ec0`(impl-report 7절). 플러그인 수집 변경(hejo main = 보고서 1개)과 보고가 맞다.

### 직접 확인
- 문 링크 `~/.hermes/plugins/hejo` → `73f31ef5c938-link-talk/hejo/gate`, 릴리스 `RELEASE` = `73f31ef5…`, 설치된 `gate/discord.py` = 커밋 `73f31ef`의 파일(`cmp` 같음).
- team-kit 실행 원본 = 운영 main `5fc52892` 미러(`link_decisions.py` `5cfddd88…`, `work_forget.py` `bd648a14…`, `button_policy.py` `621d92d8…` 각각 일치).
- 게이트웨이 pid 48343, 시작 17:39:33(파일 교체 뒤, 재시작 1회).
- ops-targets 적용 결과 표: 사전 확인, 보관·롤백 연습, 연결 확인(hejo 6·slack·photon·discord), AT-LT-21 읽기 전용 찾기(체크 이름 `업무 기록`·`진단 기록`, 원본 0, 해시 96줄 전후 같음), `./sync` 수집 = 후보 21개, `./airport-check` 종료 0. 실제 삭제·글·되살리기 0회.

### 설계 적합성(4.2)
- 적용이 spec 5절·HEJO-BUTTONS 문 릴리스 방식과 같다. 이전 릴리스를 남겨 롤백 길이 있다. 칸 변경 없음.
- 현재 명세 반영: `docs/spec/current/hejo-discord.md`에 REQ-HD-09(디스코드 체크 목록)와 실물 미확인 한계를 더했다. team-kit 쪽 현재 설명은 운영 저장소 `docs/작은하마.md`·`docs/학습과-알림.md`(커밋 `5fc52892`에 포함)가 원본이다.

### 지적
| # | 등급 | 내용 | 원인 분류 | 처분 |
|---|---|---|---|---|
| V3-01 | 정보 | 실행 중 게이트웨이에서 `notion` 삭제 도구가 보이는지 미확인 | 환경(실호출 금지) | 사장 관측. 안 보이면 원본만 실패하고 안내(안전한 실패) |
| V3-02 | 정보 | `launchd/ai.hermes.gateway.plist` 미커밋 변경은 이 작업 전부터 있던 것 | — | 이 작업 범위 밖, 손대지 않음 |

### 판정
- TASK-03: 통과(증거 수준 3). 작업 전체: **부분 완료** — 서버에는 반영됐고, 남은 것은 ① 푸시 승인(운영 main `5fc52892` → origin/main, 공개 `40ca6cc` → github/main, 둘 다 빨리 감기) ② 사장 관측 AT-LT-30(디스코드·앱에서 지시 → 체크 → `작성`). 둘 다 사장 몫이라 추가 구현 지시는 없다.
