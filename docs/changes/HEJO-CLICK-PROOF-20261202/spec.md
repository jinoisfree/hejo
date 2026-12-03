# HEJO-CLICK-PROOF 명세·설계

- 6판(2026-12-03: 노션 append 고침 REQ-CP-06 추가, 사용자 결정 '붙이기는 세기 생략') · 5판(2026-12-03: 노션 관측 보강 REQ-CP-05 추가, 사용자 '2번 진행') · 4판 상태: 승인(계획 검증 3회차 APPROVED) + 검증 1회차 V-1 반영(AC-07 허가 추가) · 계획 검증 1·2회차 지적 반영( [plan-review.md](plan-review.md)) · 2026-12-02
- 신고: 사장이 두 스레드를 "해결하자"로 넘겼다. (가) 학습 보고 스레드에서 `승인` 버튼을 눌렀는데 직원이 "학습 승인 실패 — Current owner message index is unavailable"을 두 번 보고했다. (나) 다른 직원의 메일 보고 스레드에서 `승인` 버튼을 누른 뒤 노션 이어 붙이기가 `NOTION_BUDGET_EXCEEDED`로 실패했고, 같은 턴의 `team_work` 시작도 같은 "index unavailable"로 거부됐다.
- 실제 대상(직원 id·방·스레드·글 id·로그 시각·노션 페이지): 운영 저장소 `docs/changes/HEJO-CLICK-PROOF-20261202/ops-targets.md`. 이 공개 저장소에는 개인값을 적지 않는다.
- 기준 커밋
  - 공개 `github/main` `3546d2c793a6d51b4a495eacf5e406d88342e979`
  - 서버 문 줄(현재 설치본) `a307916eaad3dc7799ed4f9859dfe94de57713c4`(브랜치 `hejo-server-line-20261202-w4`, `github/main`을 조상으로 포함, `gate/journal.py` 차이 0)
  - 운영 저장소 main `dcd13621af24a80eeacb36a71b8f32e3e69ff742`(노션 진단용. 서버 실행 원본 `lib/hermes_packs/notion/api.py`와 같음, 2026-12-02 확인)
- 위험도: **고위험**(공통 4절: 보안·인증·권한, 데이터 무결성). 고칠 자리는 사장 원본 확인이 읽는 기록장 접기 규칙이고, 이 값은 권한 판정(수신 직원 확인)에 쓰인다. 서버 게이트웨이를 1회 다시 시작한다.
- 관계: HEJO-QUEUED-PROOF-20261201(team-kit 쪽 대기 턴 연결 교체, 서버 적용됨)의 **남은 실패 갈래**다. 그 작업의 AC-08 진단 줄(`hejo_owner_proof_failed reason=…`)로 이번 원인 자리를 찾았다.

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 기록장 접기(글 하나의 최신 모습 만들기) | 문(공항 시설) | `gate/journal.py` `Journal.message` | 개발 | 갱신 때 교체 |
| 사장 원본 질의(수신 직원 확인) | 문(공항 시설) | `gate/adapter.py` `owner_message` | 개발(이번에 바꾸지 않음) | 갱신 때 교체 |
| 사장 글·버튼 답·전달 표시 줄 | 공용 창고 | `<HOME>/shared/hejo/journal/*.jsonl` | 문 단독 | 영구(이번에 형식·내용 바꾸지 않음) |
| 서버 문 설치본 | 문 | 공용 릴리스 폴더 + 각 프로필 문 링크 | `hejo-release`·`hejo-install` | 설치 때 교체, 직전 릴리스 보존 |
| 노션 호출 한도(진단만) | 공항 시설·기본 선반(team-kit) | 운영 저장소 `hermes/plugin-store/team-kit/lib/hermes_packs/notion/api.py` | 개발(이번엔 읽기·대역 재현만) | — |

점검표(ARCHITECTURE 8절):
1. 새 칸·두 번째 원본 없음. 접기 규칙은 `Journal.message` 한 곳에서 고친다. 소비처마다 보정하지 않는다.
2. 쓰기 주체 변화 없음. 기록장 줄을 새로 쓰거나 고쳐 쓰지 않는다(읽기 접기만 바뀜).
3. 갱신·제거: 문 릴리스 교체 + 재시작. 롤백은 직전 릴리스(`a307916eaad3-room-w5`)로 `hejo-install` + 재시작. 공용 창고·사물함은 건드리지 않는다.
4. 개인값: 코드·시험·이 문서에 직원 id·방·스레드·사장 이름을 넣지 않는다. 시험은 임시 `HERMES_HOME`과 가짜 기록장만 쓴다.
5. 다른 공항: 같은 코드로 동작한다. 설정 키를 만들지 않는다.

## 1. 현황 [확인]

2026-12-02 서버 기록장·로그·코드를 읽어 확인했다(쓰기 없음. 기록장은 임시 폴더 사본으로 재현).

1. **증상 범위:** HEJO-QUEUED-PROOF 적용(12-01 11:41 재시작) 뒤에도 실패가 났다. 12-02 09:26 학습 보고 스레드의 `승인` 두 번 → `instagram_dm_review` 두 번 거부. 12-02 23:16 다른 방의 `확인` 버튼 → 거부(도구는 안 불렸지만 준비 단계에서 같은 실패). 진단 줄은 모두 `reason=gate_none`이다. 같은 시기에 **글로 쓴** 사장 글은 문 확인을 통과했다(`row_missing`만 났고 이는 배경 검토 턴처럼 세션 행이 없는 경우다).
2. **공통점:** 실패한 사장 글은 모두 **방 안의 버튼 답**이다. 버튼 답은 문 `click` → `_record(message, {"undo":…, "recipients":[직원]})` → `_deliver_answer` → `_reply_event`(직원에게 전달) → `_record(state, {"delivered": 시각})` 순서로 기록된다(`gate/adapter.py` `_deliver_answer`). 실제 기록장에도 버튼 답마다 `{"type":"state", …, "_meta":{"delivered": …}}` 줄이 뒤따른다(56줄).
3. **원인:** `Journal.message(msg_id)`(`gate/journal.py` 340행 근처)는 글 줄 뒤의 같은 글 id 줄(state·edit 등)을 `result.update({k: v …})`로 얕게 덮는다. 그래서 state 줄의 `_meta`(`{"delivered": …}`)가 글의 `_meta`(`recipients`·`undo`)를 **통째로 바꾼다**. `owner_message`(`gate/adapter.py` 668행 근처)는 방 글이면 `profile in _meta.recipients`를 요구하므로 None을 돌려준다 → team-kit `_verified_turn`의 `gate_none` → `learning.hejo_source`의 "Current owner message index is unavailable."
4. **재현:** 기록장 사본을 서버 릴리스 `a307916` 코드의 `Journal`로 열었다. 버튼 답 2건은 `found=True`인데 `recipients=None`, 같은 방의 글로 쓴 사장 글은 `recipients=['<직원>']`였다.
5. **시간 순서가 맞는다:** 전달 표시 줄은 `_reply_event`가 돌아온 직후(수십 ms) 기록되고, 직원 턴의 첫 확인은 그 뒤(수백 ms)에 일어난다. 그래서 버튼 답은 거의 늘 실패한다. 1:1 대화(방 아님)의 버튼 답은 수신 직원 검사가 없어서 통과한다.
6. **같은 접기를 쓰는 다른 소비처**(`journal.message(` 호출 38곳 중 `_meta`를 읽는 곳): `room_management.py` 23행·`room_request_flow.py` 393행(수신 직원), `adapter.py` 896·950·1010·1068행(방 요청·인계 제안·버튼 연결), `files.py`. 버튼 답 뒤 state 줄이 붙은 글에서는 이들도 `_meta`를 잃는다. 방 요청 흐름의 state 줄(`_meta.room_request_v1`)은 같은 열쇠를 바꾸려는 의도다.
7. **두 번째 스레드의 노션 실패:** 같은 턴에서 `notion` `append`(제목·하위 목록이 있는 블록 여러 개, `after`·`seen_last_edited` 지정)가 30.6초 뒤 `NOTION_BUDGET_EXCEEDED`로 실패했다. 그 전 `page` 읽기는 각각 14.9초·20.6초 걸렸다. 한도는 호출 하나당 60초·HTTP 100회이고(`notion/api.py` `read_budget`·`request`), 호출 열쇠 중복·닫힌 한도도 같은 문구를 낸다(`register_budget`). 어느 갈래였는지는 **[미확정]**이다. 직원은 사장에게 "원인을 알 수 없다"고 보고했다.

## 2. 요구와 수락 기준

**REQ-CP-01 기록장 접기는 뒤 줄의 `_meta`를 열쇠별로 합친다.**
- AC-01(정상): 글 줄 `_meta = {recipients:[A], undo:{…}}` 뒤에 state 줄 `_meta = {delivered:t}`가 있으면 `message()`의 `_meta`는 `recipients`·`undo`·`delivered`를 모두 가진다.
- AC-02(같은 열쇠는 바꿈): 뒤 줄이 같은 열쇠를 가지면 그 열쇠 값은 뒤 줄 값으로 **통째로** 바뀐다(안쪽까지 합치지 않는다). 예: state 줄의 `room_request_v1`, edit 줄의 `buttons` 연결표.
- AC-03(기존 예외 유지): edit 줄이 `buttons == []`이면 `_meta.buttons`를 지운다. delete 줄 뒤에는 None, 숨긴 글(지운 글·스레드·방)은 None. `_meta` 밖 필드의 접기는 지금과 같다.
- AC-04(형식 불변): 기록장 파일에 새 줄·새 필드를 쓰지 않는다. `page`·`replay`·`public`의 출력(앱이 받는 것)은 바뀌지 않는다.
- 기준 커밋 `3546d2c`에서 AC-01 시험은 실패해야 한다(원인 재현, 결과 기록).

**REQ-CP-02 방 안 버튼 답도 사장 원본으로 확인된다.**
- AC-05(정상): 임시 홈·가짜 문에서 방 글에 버튼을 누르는 흐름(`click` → `_deliver_answer`, 전달 표시 줄까지 기록)을 돈 뒤, **인계 전달 문맥(`_project_delivery`)이 없는 상태에서** `owner_message(<수신 직원>, "room:<방>", <스레드>, <답 글 id>)`는 답 글 dict를 돌려준다(`msg_id`·`text`·`answer_to` 일치). 즉 통과 근거는 `carried` 예외가 아니라 복원된 `_meta.recipients`다.
- AC-06(기존 판정 유지): `owner_message`의 판정 규칙은 바꾸지 않는다. (가) 전달 문맥이 없을 때 수신 직원이 아닌 프로필은 None. (나) 같은 `(프로필, 방, 스레드, 글 id)`의 인계 전달 문맥(`_project_delivery`, `carried`)이 있으면 수신 목록에 없어도 **그 방 구성원**이면 dict(지금처럼 허용). 구성원이 아니면 None. (다) 다른 스레드, 다른 방 문자열, 지운 방·지운 글, 사장 글이 아닌 글이면 None.
- AC-07(소비처 점검): 구현 담당은 `journal.message(` 호출 전부를 훑어 `_meta`를 읽는 곳마다 "바뀜 없음 / 버그가 고쳐짐 / 의도 확인 필요"로 분류해 impl-report에 표로 남긴다. "의도 확인 필요"가 하나라도 있으면 멈추고 보고한다.
  - 4판 허가(검증 1회차 V-1): `gate/tests/test_room_request_guards.py`의 `test_a_click_on_an_edited_room_request_prompt_is_never_an_owner_answer` 68행 `assert META not in merged["_meta"]`는 옛 접기의 부수 효과를 묘사한 선행 단정이다. 이것을 `assert META in merged["_meta"]`로 바꾸고 주석을 "합친 보기에도 방 요청 표시가 남지만, 판정은 흐름의 첫 줄이 한다"는 뜻으로 고친다. 그 시험의 안전 단정(클릭 뒤 새 줄 0, `answer_to` 줄 0)은 바꾸지 않는다. `gate/adapter.py` `click`의 "a later edit replaces the merged _meta" 주석도 사실에 맞게 고친다(코드 변경 없음). 이 밖의 기존 시험 기대값은 바꾸지 않는다.

**REQ-CP-03 서버에 적용된다.**
- AC-08: 서버 문 줄 후보(= `a307916` + 이번 고침)를 공식 `hejo-release`로 만들고 `hejo-install` → `--check` 종료 0. 게이트웨이를 1회 다시 시작하고 모든 플랫폼이 연결된다. 재시작 뒤 gateway.log·errors.log에 새 오류가 없다(재시작 때마다 나는 기존 줄은 근거와 함께 제외).
- AC-09(실물, 읽기만): 재시작 뒤 기록장 사본을 설치본 코드로 열어 이번 신고의 버튼 답 글들의 `_meta.recipients`가 살아 있음을 확인한다(기존 줄을 그대로 다시 읽는 것이므로 고친 접기의 실제 효과다).
- AC-10(사장 관측): 사장이 신고한 학습 보고 스레드의 마지막 직원 글에서 `승인`을 누른다. 직원이 `instagram_dm_review`를 성공하고 "index unavailable"이 나오지 않는다. 같은 시각 `hejo_owner_proof_failed reason=gate_none` 줄이 없다. 실패하면 그 줄의 reason으로 자리를 기록하고 계획 담당에게 돌린다.

**REQ-CP-04 노션 `NOTION_BUDGET_EXCEEDED`의 원인을 확정한다(진단만).**
- AC-11(재현): 임시 홈·가짜 노션(호출 수·지연을 기록하는 opener)으로 실패한 `append` 호출과 같은 모양(블록 수·하위 블록·`after`·`seen_last_edited`, `tool_call` 감싸개 경유)을 재현한다. 어느 검사(시간 60초 / HTTP 100회 / 열쇠 중복 / 닫힌 한도)가 오류를 냈는지, 그때 HTTP 횟수·경과 시간과 그 HTTP 호출들이 어떤 경로였는지를 보고한다. 실제 노션·실제 토큰은 쓰지 않는다.
- AC-12(운영 관측과 연결하는 판별 기준): 대역 재현과 추정 지연은 **보조 자료**일 뿐 어느 갈래도 '맞음'으로 만들지 못한다. '확정'에는 **실제 실패 호출**(2026-11-30 17:10:26 그 호출)에서 나온 직접 근거가 필요하다. 직접 근거는 운영 로그·`state.db`의 도구 결과·호출 인자·타임스탬프처럼 그 호출에 대해 이미 남은 기록이다.
  1. 갈래마다 '실제 호출 근거'를 **있음 / 반대 근거 있음(제외) / 근거 없음** 중 하나로 적고, 근거의 파일·줄·값을 단다.
     | 갈래 | 실제 호출 근거의 예 | 제외 근거의 예 |
     |---|---|---|
     | 시간 60초 | 그 호출의 한도가 앞선 호출에서 물려받았거나 감싸개보다 먼저 시작됐음을 보이는 그 턴의 로그·인자 + 그 경로의 코드 | 한도가 그 호출 시작에 새로 만들어지는 코드 경로이고, 관측 경과가 30.62초 |
     | HTTP 100회 | 그 호출의 HTTP 횟수가 남은 기록(로그 줄 수, 응답의 횟수 필드 등) | 그 호출의 HTTP가 100회 미만임을 보이는 기록 |
     | 열쇠 중복 | 같은 `session_id·turn_id·tool_call_id`로 겹친 호출 기록 | 오류가 즉시 반환되는 갈래인데 관측 경과가 30.62초 |
     | 닫힌 한도 | 그 호출이 끝나기 전 같은 턴의 `post_tool_call` 정리·취소 로그 | 그 사이 정리·취소 기록이 없음을 로그 범위로 보임 |
  2. '확정' = 정확히 한 갈래가 '있음'이고, **나머지 갈래가 모두 '제외'**다. 다른 갈래 중 하나라도 '근거 없음'이면 결론은 **[미확정]**이다. 대역 재현 결과(같은 입력에서 어느 검사가 먼저 걸리는지, HTTP 횟수, 실패 응답 모양 `index:1`·`status:failed`·`approval_required:false`의 일치)는 각 행 옆에 따로 적되 판정에 넣지 않는다.
  3. [미확정]이면 남은 후보 갈래와, 다음 발생 때 갈래를 가를 추가 관측(예: 한도 오류에 갈래 코드·HTTP 횟수·한도 시작 시각을 남기는 진단 줄)을 제안한다. 이 제안은 고침 계획의 입력이다.
  4. 확정이면 고칠 자리 후보 1~2개(장단점)를 적는다. 어느 경우든 제품 코드는 고치지 않는다. 계획 담당이 이 보고로 다음 계획을 낸다.

**REQ-CP-05 노션 한도 거부의 갈래를 운영 로그로 가른다(관측 보강, 사용자 결정 2026-12-03 "2번 진행").**
배경: TASK-03 결론 [미확정](HTTP 100회·닫힌 한도를 가를 실제 기록 없음). 고침이 아니라, 다음 발생 때 갈래를 확정할 기록을 남긴다. 노션 호출의 동작·결과·오류 문구는 바꾸지 않는다.
- AC-13(거부 줄): 한 노션 호출 한도(`read_budget`가 만든 사전)에서 `NOTION_BUDGET_EXCEEDED`가 처음 나올 때 게이트웨이 로그에 경고 한 줄을 남긴다. 형식 `notion_budget_exceeded reason=<deadline|http|closed|duplicate|capacity> http=<그 한도의 누적 HTTP 수> age_ms=<한도 시작부터 경과 ms> mark=<한도마다 무작위 8자리 16진수>`. 갈래 대응: `remaining`의 닫힘 → closed, 시간 → deadline, `request`의 100회 → http, `register_budget`의 열쇠 중복 → duplicate, 128개 초과 → capacity. 같은 한도에서 두 번째 이후 거부는 줄을 남기지 않는다.
- AC-14(일찍 닫힘 줄): `post_tool_call` 정리(`finished`)가 아직 실행 중인 호출의 한도를 닫을 때(즉 `execution`의 `finally`보다 먼저 꺼낼 때) `notion_budget_closed_early http=<n> age_ms=<n> mark=<같은 값>` 한 줄을 남긴다. 정상 종료(`finally`가 먼저 꺼냄)는 줄을 남기지 않는다.
- AC-15(개인값 없음): 두 줄에는 위 필드만 있다. 페이지·블록 id, 요청·응답 본문, 토큰, 세션·턴·도구 호출 id, 직원 id를 넣지 않는다. `mark`는 이 프로세스 안에서만 두 줄을 잇는 무작위 값이다.
- AC-16(동작 불변): 성공한 호출은 줄 0이다. 반환값·예외 문구·`SAFE_ERRORS`·한도 수치(60초·100회·128개)·기존 append 진단 파일은 바뀌지 않는다. 로그 쓰기 실패는 호출 결과를 바꾸지 않는다.
- AC-17(서버 적용): 서버 실행 원본 `<HOME>/plugin-store/team-kit/lib/hermes_packs/notion/api.py`를 후보로 바꾸고(백업 0700), `hermes-plugin-store --check` 0, 게이트웨이 1회 재시작, 모든 플랫폼 연결, 새 오류 줄 0. 롤백 = 백업 복원 + 재시작.
- 칸: 공항 시설·기본 선반(team-kit) 한 파일, 쓰기 주체 개발, 새 원본·새 파일·설정 키 없음. 로그는 기존 게이트웨이 로그(새 저장소 아님). 기존 append 진단 파일(`state/notion-append-diagnostics.jsonl`)은 append 쓰기 전용 측정이라 한도 거부(모든 동작에서 남)와 다른 사실이다 → 유지, 겹치지 않음.
- 위험도: 일반(동작 불변 관측 줄) + 운영 게이트웨이 재시작 1회. 증거: 코드 2, 서버 3.

**REQ-CP-06 노션 append는 페이지 크기와 관계없이 HTTP 한도 안에서 끝난다(사용자 결정 2026-12-03 "붙이기는 세기 생략").**
근거([확인], verdict 6회차): 12-03 06:57 실제 재시도가 `notion_budget_exceeded reason=http http=100`으로 실패했다. HTTP를 쓴 곳은 `attachment_count`(페이지 전체 블록 트리 훑기)다. 이 함수는 append 한 번에 승인 전 준비·실행 준비(`prepare`, `api.py` 1471~1472행)와 실행 뒤 검증(1921~1931행)에서 불린다. append 승인 문구는 이 값을 쓰지 않는다(1501행, 휴지통 문구만 씀).
- AC-18(정상): `action == 'append'`(단독·batch 안 모두)일 때 `prepare`와 실행 뒤 검증은 `attachment_count`를 부르지 않는다. 결과 검증 필드는 다음과 같다.
  - `attachments_before`·`attachments_after` = null(문서화된 "확인 불가" 값)
  - `attachments_expected_increase` = `image_count(op)`
  - `attachments_increase_matches` = 새로 붙인 블록(`append_insertion_proof`가 확인한 새 블록, 또는 PATCH 응답의 새 블록) 가운데 `MEDIA_TYPES` 개수가 `image_count(op)`와 같은지. 새 블록을 확인하지 못하면 null.
  - `attachment_loss` = false. append는 기존 블록을 지우거나 고치지 않는 API라서다. 코드 주석에 이 근거를 적는다.
  - 경고 문구 조건은 바뀌지 않는다.
- AC-19(크기 무관): TASK-03 대역과 같은 입력(상위 10블록, 하위 3·2·2)에서 기존 중첩 부모 수를 1·35·200으로 바꿔도 append가 성공한다. 세 경우의 HTTP 수가 같거나, 기존 중첩 부모 수에 따라 늘지 않는다. 35개 경우의 HTTP 수와 경과를 기록한다.
- AC-20(다른 동작 불변): `update`·`edit`·`trash`는 지금처럼 `attachment_count`를 부르고, 결과·경고·승인 문구가 같다. append의 삽입 증명(`appended_children_proof`)·`seen_last_edited` 확인·`after` 확인·되돌리기 기록은 바뀌지 않는다.
- AC-21(서버 적용): TASK-05와 같은 방식으로 실행 원본 `notion/api.py`를 교체한다(백업 0700, `hermes-plugin-store --check` 0, 재시작 1회, 연결·새 오류 0). 사용자 결정이 재시작 1회·롤백 1회를 허가한다.
- AC-22(사장 관측): 사장이 노션 실패 스레드에서 다시 `승인`을 누르면 append가 성공한다. 직원이 노션 반영 완료를 보고하고, 그 시각 `notion_budget_exceeded` 줄이 0이어야 한다.
- 칸: 공항 시설·기본 선반(team-kit) `notion/api.py` 한 파일. 새 원본·설정 없음. 위험도 일반(append 검증 의미 변경. 기존 첨부 손실은 append로 생길 수 없음). 증거: 코드 2, 서버 3, 사장 4.
- 함께 정리(선택, 같은 파일): 작업 가드로 거부된 호출에서 남는 `notion_budget_closed_early http=0` 소음. 원인을 확인해 `execution`이 `next_call` 전에 끝난 경우를 일찍 닫힘으로 세지 않게 할 수 있으면 고친다. 확인이 어려우면 그대로 두고 보고한다.

NFR-CP-01: `Journal.message`의 비용은 지금과 같은 차수다(같은 줄 훑기, 사전 합치기만 추가).

## 3. 설계

### 3.1 고칠 자리
`Journal.message`의 비-message·비-delete 줄 처리에서, `_meta`만 따로 합친다. 개념:

```
later = {k: v for k, v in row.items() if k not in {"v","type","seq","_meta"}}
result.update(later)
if "_meta" in row: result["_meta"] = {**result.get("_meta", {}), **row["_meta"]}
(기존 edit buttons == [] 예외는 그대로 뒤에 둔다)
```

함수 이름·인자·반환 형태는 그대로다. 구현 담당은 동등한 표현을 골라도 된다(AC가 기준).

### 3.2 대안
- **대안 A(채택): 접기 한 곳에서 `_meta`를 열쇠별로 합친다.** 원인 자리를 직접 고치고, 같은 접기를 쓰는 모든 소비처(1-6)가 함께 고쳐진다.
- 대안 B(기각): `owner_message`가 수신 직원을 첫 글 줄에서 따로 읽는다. 소비처 하나만 고치는 덧대기이고, 방 요청·파일·버튼 연결 소비처는 계속 `_meta`를 잃는다.
- 대안 C(기각): 전달 표시를 `_meta`가 아닌 다른 필드로 쓴다. 기록장 형식이 바뀌고 이미 쓰인 56줄은 그대로 남아 고쳐지지 않는다.

### 3.3 기존 경로 판정
- `Journal.message` 접기: **교체**(얕은 덮기 → `_meta` 열쇠별 합치기). 공존 경로 없음.
- `owner_message`·team-kit 사장 확인: **유지**(바꾸지 않음).
- 진단 줄(`hejo_owner_proof_failed`): **유지**.

### 3.4 롤백
- 서버: 게이트웨이 정지 → 직전 릴리스 `a307916eaad3-room-w5`로 `hejo-install --home <루트 홈>` → `--check` 0 → 재시작. 기록장은 바뀌지 않았으므로 되돌릴 자료가 없다.
- 공개 저장소: 커밋 되돌리기.

## 4. 범위 밖
- team-kit 사장 확인(`hermes_owner_chat`)·HEJO-QUEUED-PROOF 결과물은 바꾸지 않는다.
- 직원 사물함 기억("버튼 승인은 실패한다" 메모)은 바꾸지 않는다. 고친 뒤 사장 관측이 성공하면 별도로 정리를 제안한다.
- 노션 한도 **고침**은 REQ-CP-05 진단 줄로 갈래가 확정된 뒤 따로 계획한다.
- 앱 릴리스·공개 게시(`hejo-ship`)는 하지 않는다.
