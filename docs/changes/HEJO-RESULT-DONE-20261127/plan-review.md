# HEJO-RESULT-DONE 계획 검증 기록

## 1회차 · 2026-11-27 · BLOCKED (planHash `fca87b5b…f39fe9a`)

| 지적 | 등급 | 처리 | 이유와 반영 |
|---|---|---|---|
| RD-01 | 차단 | 수용 | [확인] 기준본 `summary`에는 `waitingButtonIDs`가 없다(공개 `63e7bf9` `gate/history_queries.py:188`은 `waitingButtonCount`만 보냄). 그래서 AT-RD-04·05를 "기준본 통과"로 두면 정상 기준본에서 착수가 멈춘다. 수락 시험 2판에서 (가) 판정 부분(`assess` 반환값·`notice`·`bell`·`questions()`·`waitingButtonCount`)과 (나) 새 필드 부분(`waitingButtonIDs`·앱 버튼)으로 나눴다. 기준본 기대 열은 (가)에만 적용한다. handoff 8번의 착수 실행 범위도 (가)로 좁혔다. |
| RD-02 | 차단 | 수용 | [확인] 앱 시험은 `app/scripts/test.sh`가 `.build/app-tests`를 fixture 스크립트와 모드로 실행하는 구조다(같은 파일 15행 컴파일, 이어서 `*_fixture.py` 실행). 새 Swift 파일은 컴파일만 되고 본문이 실행되지 않을 수 있다. handoff TASK-01에서 다음 세 가지를 허용했다: `test.sh` 실행 줄 한 줄, 새 fixture `result_done_fixture.py`, 모드 연결. 수락 시험 끝에 실행 증거 절을 더했다. 증거는 AT별 PASS 줄이 든 `.build/result-done/app-tests.log`와 pytest `-v` 로그다. 컴파일 성공은 통과로 보지 않는다. |
| RD-03 | 차단 | 수용 | [확인] 버튼 누름 가능 여부는 `ReplyButtonPolicy.pressable`(공개 `ThreadTools.swift:165`)이 정한다. 실제 라벨 [확인, 되돌리기]는 본문에 "앱 쓰기 결과" 문구가 없어도 `script`의 `확인 \| 되돌리기` 규칙으로 누를 수 있다. 다만 기존 1판 시험은 버튼 수만 셌다. 그래서 비활성 버튼이나 다른 글을 가리키는 클릭을 잡지 못했다. 2판에서 AT-RD-08은 실제 라벨·본문으로 `isEnabled`를 확인하고, 되돌리기 누름의 `click` 프레임(`msg_id`=R, 되돌리기 버튼 id) 1건과 `send` 0건을 본다. 새 AT-RD-08b는 AC-03 상황에서 다음을 같은 시험으로 확인한다: 앞 질문의 빨간 띠와 답 요청 카드 1장(Q), 두 글 버튼의 활성, 각 클릭 대상. spec AC-09에 이 조건을 적었다. |
| RD-04 | 권고 | 수용 | AC-13은 "같다", 롤백 조건은 "감소"라서 증가했을 때의 처리가 비어 있었다. 이제 AC-13·5.3·AT-RD-13·handoff TASK-03 (5)가 모두 같은 기준이다: 플랫폼별 연결 줄 수가 적용 전과 모두 같아야 하고, 늘거나 줄면 실패 → 롤백. 롤백 뒤 회복 판정도 같은 기준을 쓴다. |

반영 문서: spec 2판, 수락 시험 2판, handoff(spec 2판 기준), tasks(AT-RD-08b).
