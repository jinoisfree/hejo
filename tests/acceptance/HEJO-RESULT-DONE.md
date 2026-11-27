# HEJO-RESULT-DONE 수락 시험

- 1판(spec 1판과 짝) · 상태: 명세 확정 / 코드 미작성(구현 담당이 `gate/tests/test_result_done.py`, `app/Tests/ResultDoneTests.swift`로 옮김. 기대값 소유는 기획설계) / 실행: 미실행 / 독립 검토: 계획 검증 대기
- 가짜 명부(`alpha`)·가짜 글만 쓴다. 글 만들기는 `gate/tests/test_history_queries.py`의 `post`·`make_context` 방식과 같다. 버튼은 `{'id':…, 'label':…, 'kind':'reply', 'style':'default'}`.
- 기준 비교(AT-RD-04·05·07c)는 기준 커밋 `63e7bf9`의 `assess`를 시험 안에 고정 사본으로 두지 않고, 같은 입력의 기대값을 표로 적는다. 기대값 출처: spec 3절과 기준 커밋 코드의 현재 동작(기준본에서 실행해 확인).
- 시험 명령: Hermes venv 파이썬으로 `HEJO_PYTHON=<venv python> bash scripts/test.sh`(시스템 python3로는 실패함).

약어: Q = 직원 `asked`+[승인, 거절], R = 직원 `asked`+[확인, 되돌리기](결과 알림), O = 사장 일반 글(`answer_to` 없음), E = 버튼·상태 없는 직원 글.

| 시험 | AC | 입력 | 기대값 | 기준본 기대 |
|---|---|---|---|---|
| AT-RD-01 | AC-01 | Q(1) → O(2) → R(3) | `assess`: `requestID`=R, `pendingID`=null, `settled`=true, `working`=false, `approved`=false. `summary`: `notice`=null, `bell`=null, `waitingButtonIDs`=[R], `waitingButtonCount`=1. `HistoryQueries.notices([summary])`=[] | 실패(`pendingID`=R) |
| AT-RD-01b | AC-01 | AT-RD-01과 같은데 R의 라벨이 `:white_check_mark: 확인`, ` 되돌리기 ` | AT-RD-01과 같음(접두·공백 제거) | 실패 |
| AT-RD-02 | AC-02 | R(1) 하나, `now` = R 시각 + 60초 | `pendingID`=null, `settled`=true, `requestID`=R, `notice`=null, `waitingButtonIDs`=[R] | 실패 |
| AT-RD-03 | AC-03 | Q(1) → R(2) | `pendingID`=Q, 질문 `notice`(id=Q, `questions`=true) 있음, `waitingButtonIDs`=[Q, R] | 실패(`pendingID`=R) |
| AT-RD-04 | AC-04 | 각각: (a) 직원 `asked`+[확인] (b) `asked`+[확인, 되돌리기, 수정] (c) Q (d) `asked`·버튼 없음 (e) 상태·버튼 없이 "승인해 줘" (f) Q(1) → O(2) → E(3) | `assess` 세 반환값이 기준 커밋과 같음. (a)~(e) `pendingID`=그 글, (f) `settled`=true. `waitingButtonIDs`: (a)(b)(c) [그 글], (d)(e) [그 글](기준 `waiting` 규칙: 2개 미만이면 `{pendingID}`), (f) [] | 통과 |
| AT-RD-05 | AC-05 | (a) Q(1) → O(2) → R(3) → 사장 "되돌리기"(4, `answer_to`=R) (b) (a) 뒤 E(5) | (a) `pendingID`=null, `waitingButtonIDs`=[] , `working`·`settled`·`approved`는 기준 커밋 결과와 같음 (b) `settled`=true, `waitingButtonIDs`=[] | 통과 |
| AT-RD-06 | AC-06 | 방 `alpha`에 스레드 둘: 하나는 AT-RD-01, 하나는 Q 하나 | `questions()` 결과 id 집합 = {첫 스레드 Q(1), 둘째 스레드 Q}. 첫 스레드 Q(1)는 기준처럼 남는다(`asked`이고 `confirm:` 없음). R은 없다 | 실패(R 포함) |
| AT-RD-07 | AC-07·08 | AT-RD-01·03·04(c) 요약 세 개와, 같은 요약에서 `waitingButtonIDs`를 지운 사본 | 여섯 개 모두 `schemas/hejo-history-v1.json` `$defs.summary` 검사 통과(`Draft202012Validator`). 필드 값 순서는 seq 오름차순 | 실패(필드 거부) |
| AT-RD-08 | AC-09 | 앱 시험: 이력 모드 모델에 AT-RD-01 요약(JSON, `waitingButtonIDs`=[R])과 글 3개를 넣음 | `assessment(key).buttons`=[R], `.color`=`#2EB67D`, `pendingID`=nil. 카드 그리기에서 R 글 아래 버튼 2개(확인·되돌리기) 보기 있음, Q 글 아래 버튼 없음 | 실패(버튼 0) |
| AT-RD-09 | AC-10 | 앱 시험: `waitingButtonIDs` 없는 요약 JSON | 해석 성공, `assessment(key).buttons` 빈 집합, 버튼 보기 0 | 통과 |
| AT-RD-10 | AC-10 | 정적: `HistoryThreadSummary`에 `init(from:)` 사용자 정의가 없음(0.2.9와 새 앱 모두) | grep 결과 0줄 | 통과 |
| AT-RD-11 | AC-11 | 운영 문 줄 후보와 공개판 후보의 `git diff <각 기준> -- gate/history_queries.py schemas/hejo-history-v1.json` | 두 diff의 변경 줄(+/−)이 같음. 다르면 그 줄과 이유를 보고 | 해당 없음 |
| AT-RD-12 | AC-12 | 서버 기록장을 0700 임시 폴더에 읽기 사본으로 복사 → 기준 커밋과 후보 커밋의 `HistoryQueries`로 전체 스레드 요약 비교 | 대응표의 실제 스레드: `settled`=true, `pendingID`=null, `notice`=null, `waitingButtonIDs`=[그 결과 알림]. 바뀐 스레드 목록 전부 결과 알림이 들어 있는 스레드임. 임시 폴더는 판정 뒤 삭제 | 해당 없음 |
| AT-RD-13 | AC-13 | 운영 적용(handoff 5단계) | 링크 RELEASE = 후보, 재시작 1회, 연결 줄 수 = 적용 전, 기준 밖 새 오류 줄 0 | 해당 없음 |
| AT-RD-14 | AC-14 | 사장이 앱에서 그 스레드를 봄 | 초록, 빨간 띠 없음, 답 요청 카드 없음(0.2.9). 새 앱에서는 확인·되돌리기 버튼 보임 | 해당 없음(사장 관측) |
| AT-RD-15 | AC-15 | `bash app/scripts/build.sh`, `tests/acceptance/test_ship.py` | 빌드 종료 0, `CFBundleShortVersionString`=0.2.10, `CFBundleVersion`=12, 시험 통과 | 해당 없음 |
