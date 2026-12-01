# HEJO-QUEUED-PROOF 명세·설계

- 3판 · 상태: 초안(계획 검증 1회차 지적 4건 반영, [plan-review.md](plan-review.md)) · 2026-12-01 · 2판: 두 번째 신고(hejo 학습 보고에서 `team_learn_review`가 늘 거부됨, REQ-QP-05)를 같은 작업에 합침
- 결정: 사장이 2026-12-01 브레인스토밍에서 "team-kit 신원 확인 고치기"를 골랐다([brainstorm.md](brainstorm.md)). 같은 날 사장이 두 번째 문제(다른 직원의 학습 보고 승인 실패)를 신고했다. 같은 칸·같은 서버 적용이라 이 작업에 합친다(계획 담당 판단, 계획 승인 때 사장 확인).
- 기준: 운영 저장소 main `666c1c62e3ae905642c8c91b96104a46bf3cc422`. 미러와 서버 실행 원본의 sha256이 같다(2026-12-01 확인): `lib/hermes_owner_chat.py` `f30dae7d…`, `lib/hermes_reply/plugin.py` `2df7390c…`, `lib/hermes_team_services/report_status.py` `3fa1965e…`, `lib/hermes_packs/files_docs/files.py` `8fef7405…`, `tests/test_owner_provenance_hejo.py` `e71a63fa…`, `tests/test_hejo_session_proof.py` `839171ea…`, `lib/hermes_team_services/learning_review.py` `65c9a578…`, `lib/hermes_team_services/learning_report.py` `3aed1015…`, `lib/hermes_team_services/report_review.py` `f544ad11…`, `lib/hermes_team_services/learning.py` `b2f96493…`. hejo 문·앱·Hermes 본체는 바꾸지 않는다.
- 실제 대상(직원 id·방·스레드·로그 시각): 운영 저장소 `docs/changes/HEJO-QUEUED-PROOF-20261201/ops-targets.md`. 이 공개 저장소에는 개인값을 적지 않는다.
- 위험도: **고위험**(공통 4절: 보안·인증·권한). 사장 원본 확인은 학습 승인·스킬 검토·보고 상태·파일 링크·진단 요청·대기 작업 같은 여러 도구의 권한 경계다. 너무 느슨하게 고치면 사장이 하지 않은 요청이 사장 요청으로 통과한다. 너무 좁게 고치면 지금처럼 정당한 승인이 막힌다. 서버 게이트웨이를 다시 시작한다(1회, 롤백 1회 추가 허가).

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| hejo 현재 턴 연결(adapter·event·loop 묶음과 찾기) | 공항 시설(team-kit 공통 라이브러리) | 서버 실행 원본 `<HOME>/plugin-store/team-kit/lib/hermes_reply/plugin.py` | 개발 | 갱신 때 교체 |
| 사장 원본 확인과 실패 진단 줄 | 공항 시설(같은 칸) | 같은 team-kit `lib/hermes_owner_chat.py` | 개발 | 갱신 때 교체 |
| 학습 보고 검토의 사장 판정(REQ-QP-05) | 공항 시설·기본 선반(team-kit) | `lib/hermes_team_services/learning.py`(판정 함수 하나), 호출처 `learning_review.py`·`learning_report.py`·`report_review.py` | 개발 | 갱신 때 교체 |
| 연결을 쓰는 도구(보고 상태·파일 링크) | 공항 시설·기본 선반(team-kit) | `lib/hermes_team_services/report_status.py`, `lib/hermes_packs/files_docs/files.py` | 개발 | 갱신 때 교체(확인 뒤 재조회를 확인 함수의 묶음 사용으로 바꿈, AC-07) |
| 사장 원본 글 | 공용 창고 | `<HOME>/shared/hejo/journal` | 문 단독 | 영구 |
| 세션 사용자 행 | 직원 사물함 | `<직원 홈>/state.db` | 런타임 | 영구 |
| 운영 저장소 미러 | 정비 격납고 | 운영 저장소 `hermes/`(`./sync`가 채움) | 운영자 | 커밋 이력 |

점검표(hejo ARCHITECTURE 8절):
1. 새 칸·두 번째 원본 없음. 연결은 지금도 team-kit 안의 한 자리(`_HEJO_TURN`)에 있다. 이것을 같은 파일의 글 id 기준 등록부 하나로 **교체**한다. 둘을 함께 두지 않는다.
2. 쓰기 주체: 등록부는 게이트웨이 프로세스 메모리에만 있다. 파일·금고·지시서·명부를 쓰지 않는다.
3. 갱신·제거: 파일 교체 + 재시작. 롤백은 보관한 원본 파일 복원 + 재시작(5절). 사물함·기록장은 건드리지 않는다.
4. 개인값: 코드·시험에 직원 id·방·스레드·사장 이름을 넣지 않는다. 시험은 임시 `HERMES_HOME`과 가짜 문·가짜 event만 쓴다.
5. 다른 공항: 직원·방에 관계없이 같은 코드로 동작한다. 설정 키를 만들지 않는다.

## 1. 현황 [확인]

2026-12-01 서버 기록장·로그·`state.db`·코드를 읽어 확인했다(쓰기 없음). 시각·id는 ops-targets.md.

1. **증상:** 학습 보고 스레드에서 사장이 보고 첫 글의 승인과 "전체 검토" 글의 승인을 1~5초 간격으로 눌렀다. 직원은 `instagram_dm_review`·`team_skill_review`를 불렀지만 둘 다 `Current owner message index is unavailable.`로 거부됐다. 같은 날 사장이 글로 "학습 1번 승인, 학습 2번 승인"을 쓰자 같은 도구가 성공했다. 같은 모양의 실패가 11-25·11-30·12-01 세 번 있었다. 세 번 모두 두 번째 누름이 첫 턴 처리 중에 도착했다.
2. **오류 자리:** `learning.hejo_source` → `hermes_owner_chat.current_owner_message_in_session` → `current_owner_message(env)`가 None을 돌려준다. `state.db`에는 두 누름의 사용자 행이 `platform_message_id`와 함께 턴 시작 때 바로 기록돼 있었다. 그러니 행 찾기(`current_owner_message_in_session`의 SQL)가 아니라 `current_owner_message`에서 떨어진 것이다.
3. **연결 방식:** `current_owner_message`는 `hermes_reply.plugin.current_hejo_turn()`(= ContextVar `_HEJO_TURN`)이 준 `(adapter, event, loop)`로 문(`adapter.owner_message`)에 원본을 묻는다. 그 전에 세션 환경 `HERMES_SESSION_PROFILE·CHAT_ID·THREAD_ID·MESSAGE_ID`가 그 event와 같은지 본다. `_HEJO_TURN`은 team-kit이 문 **인스턴스**의 `on_processing_start`를 감싸 넣은 곳에서만 정해지고, `on_processing_complete`에서 None이 된다(`hermes_reply/plugin.py` `processing_start`·`processing_complete`).
4. **대기 턴 실패 원인:** 처리 중에 들어온 글은 Hermes 대기열에 들어갔다가 첫 턴이 끝난 뒤 같은 작업 안에서 이어서 처리된다(`gateway/run_turn.py` 대기 턴 경로, 로그 "Queued follow-up"). 이때 Hermes는 세션 환경을 두 번째 글로 다시 묶는다(`_bind_session_env(next_source, …)`). 처리 시작 훅은 `_followup_processing_hooks_apply`가 참일 때만 부른다. 이 함수는 **`type(adapter)`**의 `on_processing_start`가 기본 클래스와 다른지 본다(`gateway/run_turn_followup_ack.py`). hejo 문 클래스는 이 메서드를 덮어쓰지 않았고 team-kit은 인스턴스에만 붙였으므로, 대기 턴에서는 훅이 불리지 않는다. 그래서 `_HEJO_TURN`은 첫 글 event로 남고 환경의 `MESSAGE_ID`는 두 번째 글이 되어 `MESSAGE_ID != event.message_id`로 None이다. 같은 문제를 겪는 소비처: `answered_employee_message`, `report_status._hejo_status`(코드 주석이 "A queued request can inherit the adapter binding"이라고 이미 적고 있다), `files._hejo_file_link`.
5. **[가정] 첫 턴 실패:** 11-30·12-01에는 대기 턴이 아닌 **첫 턴**의 도구 호출도 같은 오류로 실패했다. 공통점은 두 번째 누름이 도구 호출 **전에** 도착했다는 것이다. 11-25 첫 턴은 두 번째 누름 도착과 거의 같은 순간(약 0.2초 뒤) 도구를 불렀고 성공했다. 코드 읽기로는 두 번째 글 도착이 첫 턴의 `_HEJO_TURN`·세션 환경을 바꾸는 경로를 찾지 못했다. 단서: 서버 게이트웨이는 프로필 여럿을 한 프로세스에서 돌린다(`multiplex_profiles: true`). 루트 설정의 `display.busy_input_mode`는 `steer`, 해당 직원 프로필은 `queue`다. 어느 값이 hejo 대기 처리에 쓰이는지는 확인하지 못했다. 처리 중 글을 끼워 넣는 `steer`·`redirect` 경로(`gateway/run_busy.py`)는 턴 묶음(`turn.event`·`turn.ctx`)을 고친다. 이것이 원인 후보다. TASK-01이 재현으로 확인한다(3.4).
6. 처리 중에 들어온 두 번째 글도 문 `handle_message` → team-kit 감싸개(`hermes_reply/plugin.py` `handle_message`) → Hermes 기본 `handle_message`를 지난다. 문이 여러 프로필을 한 주 문(primary)으로 받을 때도 같다(`gate/adapter.py` `receive` → `deliver` → `self.handle_message`, `source.profile`은 받는 직원).
7. 오류 문구가 "index unavailable" 하나뿐이다. 그래서 어느 검사에서 떨어졌는지 로그로 알 수 없다.
9. **두 번째 문제 — hejo 학습 보고의 `team_learn_review`가 늘 거부됨:** 2026-12-01 사장이 다른 직원의 11-30 학습 보고 스레드에 글로 "1,2 학습승인"과 "학습 1번 승인, 학습 2번 승인"을 썼다. `team_learn_review`(list 1회, keep 2회)가 세 번 모두 `Reviews require the owner's report thread (DM or report room).`로 거부됐다. 버튼 누름도, 대기 턴도 아니다. 원인은 `learning_review.review` 189행 근처의 `src["user_id"] != reports.owner(home)`다. hejo 원천의 `user_id`는 늘 `owner`이고, `reports.owner(home)`(= `learning_report.owner`)는 Slack 허용 사용자 id다. 그래서 hejo에서는 이 검사가 늘 참이 된다. 도구 실패 경로(`learning_report.review` 751행 근처, 학습 스킬 확장이 꺼졌을 때)도 같은 비교다. 같은 판정을 하는 `report_review.find`(68행)는 이미 `'owner' if native else base.owner(home)`로 hejo를 처리한다. 그래서 고객 응대 직원의 `instagram_dm_review`·`team_skill_review`는 이 검사를 통과한다. 보고 기록(`state/team-learning-reports.json`)은 `platform: hejo`, `channel: room:…`, `owner: owner`, `review_version: 2`다. 검사 뒤의 보고 찾기(`thread_ts`·`channel`·`owner` 비교)와 머리글 갱신(`update_status`, `native` 갈래)은 이미 hejo를 지원한다. 영향: hejo로 옮긴 모든 직원의 학습 항목 번호별 승인·수정·삭제(NOTE: "학습 N번만 승인/거절 = team_learn_review")가 막혀 있다. 실제 사례는 ops-targets.md.
8. 범위 밖 관찰: 11-25 첫 턴의 `team_skill_review`는 다른 이유("새 검토 버튼이 있는 원래 보고 스레드에서 사용해 줘")로 거부됐다. 이 작업은 장소 판정을 바꾸지 않는다. 직원 기억(사물함)에 "버튼 승인은 실패한다"는 메모가 있다. 이것도 바꾸지 않는다.

## 2. 요구와 수락 기준

**REQ-QP-01 대기했다가 처리되는 사장 글도 자기 원본으로 확인된다.**
- AC-01(정상, 대기 턴): 첫 사장 글 A의 턴이 처리 중일 때 같은 세션에 사장 글 B(버튼 누름 포함)가 들어와 대기했다가 이어서 처리된다. 이때 Hermes처럼 세션 환경을 B로 다시 묶고 **처리 시작 훅을 부르지 않아도**, B 턴의 도구에서 `current_owner_message(env)`는 B의 원본(msg_id = B)을 돌려준다. 그 세션 `state.db`에 B의 사용자 행이 있으면 `current_owner_message_in_session`도 그 행 id를 돌려준다. 기준 커밋에서는 이 시험이 실패해야 한다(원인 재현, 결과를 기록).
- AC-02(정상, 첫 턴): B가 도착해 대기 중일 때도 A 턴(세션 환경 = A)의 도구는 A의 원본을 받는다.
- AC-03(실패 차단): 다음은 모두 None이다(지금과 같은 결과): 세션 환경의 `PLATFORM`이 hejo가 아님, `USER_ID`가 owner가 아님, 배경·예약·단발 실행 표지(`authenticated_owner` 기존 조건), `PROFILE·CHAT_ID·THREAD_ID·MESSAGE_ID` 중 하나라도 비어 있음, 그 네 값과 일치하는 등록 event가 없음(다른 프로필·방·스레드에 같은 글 id가 있어도 없음으로 본다), 등록 event가 `internal`이거나 사장 글이 아님, 문이 None·다른 msg_id·다른 방·다른 스레드·빈 글을 돌려줌, 문 질의가 예외·5초 초과, 지금 실행 중인 루프가 등록 루프와 같음·루프가 닫힘. `current_owner_message_in_session`은 그 세션에 같은 `platform_message_id`의 사용자 행(압축 요약 행 제외)이 없으면 None이다.
- AC-04(소비처, 정상·실패): 대기 턴 B에서 `answered_employee_message`는 B가 답한 직원 글을 돌려준다. 보고 상태 도구(`report_status._hejo_status`)와 파일 링크 도구(`files._hejo_file_link`)는 B 턴에서 B의 방·스레드로 동작한다. 환경과 맞지 않는 묶음(다른 스레드)은 지금처럼 거부하고, 이때 문으로 보내는 동작(상태 변경·파일 보내기·직원 글 질의)은 0회다.
- AC-05(학습 승인 끝까지): 임시 `HERMES_HOME`과 가짜 문으로, 대기 턴 B(버튼 "승인", `answer_to` 있음)에서 `learning.hejo_source(home, session_id, allow_approval=True)`가 B의 행 id·msg_id로 원천을 돌려준다. 글 하나만 있는 턴과 글로 쓴 승인 턴의 결과는 기준 커밋과 같다.

**REQ-QP-02 현재 턴 연결의 원본은 하나다.**
- AC-06: hejo 현재 턴 연결은 글 id 기준 등록부 하나뿐이다. `_HEJO_TURN` ContextVar와 team-kit이 문 인스턴스에 붙이던 `on_processing_start`·`on_processing_complete` 감싸개는 같은 변경에서 지운다(시험 고정값 포함, 저장소 안 `_HEJO_TURN` 참조 0). 등록은 team-kit의 hejo `handle_message` 감싸개 **한 곳**에서, Hermes 기본 `handle_message`를 부르기 **전에** 한다. 등록 대상은 `event.user_id == 'owner'`, `source.user_id == 'owner'`, `internal`이 아님, `message_id`가 있음, `source.platform`이 hejo인 event다. 열쇠는 `(source.profile, source.chat_id, source.thread_id, message_id)`다. 등록부 크기는 **256개**로 제한하고, 넘으면 가장 오래된 것부터 버린다(근거: 3.2).
- AC-07(한 번 찾고 그 묶음만 씀): 사장 원본 확인과 그 뒤의 동작은 **같은 한 번의 찾기 결과**를 쓴다. `hermes_owner_chat`에 확인과 묶음을 함께 돌려주는 함수(예: `current_owner_turn(env) -> (adapter, event, loop, message) | None`, 세션 행까지 보는 판 `current_owner_turn_in_session(home, session_id, env) -> (turn, row_id) | None`)를 둔다. `current_owner_message`·`current_owner_message_in_session`은 이 함수의 결과에서 기존 반환값만 돌려준다(이름·인자·반환 유지). 확인 뒤 묶음이 필요한 소비처 `answered_employee_message`, `files._hejo_file_link`, `report_status._hejo_status`는 이 함수가 돌려준 묶음을 쓰고, `current_hejo_turn()`을 다시 부르지 않는다. 확인과 동작 사이에 등록부 항목이 축출되거나 같은 열쇠가 새 event로 바뀌어도 예외가 나지 않고, 이미 확인한 묶음의 adapter·loop·source로만 동작한다. `current_hejo_turn()`은 `hermes_owner_chat` 안에서만 부른다(팀킷 다른 모듈의 호출 0).

**REQ-QP-03 확인 실패 이유가 로그에 남는다.**
- AC-08: hejo 사장 턴(`authenticated_owner`가 참이고 플랫폼이 hejo. 이 함수는 `CHAT_ID`가 비면 거짓이므로 빈 `CHAT_ID`는 사장 턴이 아니고 줄을 남기지 않는다)에서 `current_owner_message`가 None을 돌려주면 게이트웨이 로그에 경고 한 줄을 남긴다. 형식은 `hejo_owner_proof_failed reason=<코드>`다. 코드는 `missing_field`(빈 `PROFILE`·`THREAD_ID`·`MESSAGE_ID`), `no_binding`, `event_mismatch`, `loop_unavailable`, `gate_none`, `gate_mismatch`, `gate_error`이다. `current_owner_message_in_session`의 행 없음은 `row_missing`이다. 줄에는 글 id·방·스레드·직원 id·글 내용을 넣지 않는다. 사장 턴이 아니거나(배경·다른 플랫폼·사장 아님) 정상 성공이면 줄을 남기지 않는다.

**REQ-QP-04 서버에 적용된다.**
- AC-09: 서버 실행 원본에 후보를 교체하고 게이트웨이를 1회 다시 시작한다. 그 뒤 모든 플랫폼이 연결되고, `hermes-plugin-store --check`가 종료 0이다. 직원 `errors.log`에 새 줄이 없다(재시작 때마다 나오는 기존 줄은 제외하고 근거를 적는다).
- AC-10(사장 관측): 다음 아침 학습 보고(또는 사장이 정한 버튼 두 개짜리 글)에서 사장이 버튼 두 개를 몇 초 사이에 누른다. 두 누름이 모두 처리되고 `Current owner message index is unavailable`이 나오지 않는다. 실패하면 `hejo_owner_proof_failed reason=…` 줄로 원인 자리를 기록하고 계획 담당에게 돌린다.

**REQ-QP-05 hejo 학습 보고 스레드에서 `team_learn_review`가 사장 요청을 받는다.**
- AC-11(정상): hejo가 전송 스위치인 공항(`delivery.platform(home) == 'hejo'`)에서, 사장 원본이 확인된 hejo 턴(원천 `platform: hejo`, `user_id: owner`)이 학습 보고 스레드(보고 기록의 `thread_ts`·`channel`·`owner: owner`와 일치)에서 `team_learn_review`의 `list`·`keep`·`correct`·`forget`·`reject`·`defer`를 부르면 사장 판정을 통과한다. 이후 동작(보고 찾기, 기록, `update_status`)은 기존 hejo 갈래 그대로다. Slack 호출은 0이다.
- AC-12(실패 차단): (1) 원천 `platform: hejo`인데 공항 전송 스위치가 slack이면 거부한다(`report_review.find`와 같은 뜻). (2) hejo 원천의 `user_id`가 `owner`가 아니면 거부한다. (3) Slack 원천은 지금처럼 `owner(home)`(Slack 허용 사용자)과 비교한다. (4) 보고 장소(`owner_report_place`)가 아니면 지금처럼 거부한다. (5) 다른 스레드면 지금처럼 "Use this tool inside the daily learning report thread."다. 거부 문구는 지금 문구를 유지한다.
- AC-13(판정 한 곳): "검토 요청자가 그 보고의 사장인가"의 판정은 `learning.py`의 함수 하나에 둔다. `learning_review.review`, `learning_report.review`, `report_review.find`가 이 함수를 부른다. 세 곳에 남아 있던 인라인 비교는 지운다. `report_review.find`의 결과·문구는 바뀌지 않는다.

NFR-QP-01: 등록·찾기는 문 이벤트 루프를 막는 입출력을 하지 않는다(메모리 사전만 쓴다). 사장 원본 질의의 5초 한도·스레드 안전 호출(`run_coroutine_threadsafe`)은 그대로다.

## 3. 설계

### 3.1 흐름(바뀐 뒤)
문 `handle_message`(team-kit 감싸개) → 사장 글이면 등록부에 `(profile, chat_id, thread_id, message_id) → (adapter, event, loop)` 등록 → Hermes 기본 `handle_message`(바로 처리 또는 대기). 도구 쪽 `current_hejo_turn()`은 `gateway.session_context.get_session_env`로 지금 턴의 네 값을 읽고, 그 열쇠로 등록부에서 찾는다. `current_owner_message`의 나머지 검사(event·source·환경 일치, 문 원본 질의, 결과 일치)는 그대로다.

### 3.2 등록부
- 위치: `hermes_reply/plugin.py` 모듈 수준 `OrderedDict` 하나. 이 파일의 기존 `_HejoReplyTracking`처럼 크기를 제한한다.
- 크기 256의 근거: 한 항목은 그 글의 턴과 그 턴에서 시작한 배경 작업이 끝날 때까지만 쓰인다. 2026-12-01 서버 기록장(11·12월, 17일치)의 사장 글은 모두 305개, 하루 최대 42개, 10분 최대 12개다. 256이면 프로필 여럿의 대기 글을 다 덮고 메모리는 작다. 값을 바꿀 실제 소비자가 없으므로 설정 키로 만들지 않는다.
- 항목을 턴이 끝날 때 지우지 않는다. Hermes가 대기 턴에 끝 훅을 부르지 않는 경우가 있어서 그 신호에 기대지 않는다. 오래된 항목을 남겨도 안전하다. 찾기에는 세션 환경의 글 id가 필요한데, 이 값은 Hermes가 그 글의 턴(과 그 턴의 복사된 문맥)에서만 묶기 때문이다. 확인은 이어서 문 원본과 `state.db` 행으로 다시 한다.
- 같은 열쇠가 다시 들어오면(문 재전송) 새 event로 바꾸고 순서를 맨 뒤로 옮긴다.

### 3.3 실패 진단
`current_owner_message`를 이유 코드를 함께 돌려주는 내부 함수와, 지금처럼 결과만 돌려주는 공개 함수로 나눈다. 공개 함수가 AC-08 조건에서 경고 한 줄을 남긴다. `current_owner_message_in_session`의 행 없음은 거기서 `row_missing`을 남긴다. 로거는 team-kit의 기존 로거 이름 규칙을 따른다(구현 담당이 정함).

### 3.4 첫 턴 실패의 처리(TASK-01 앞부분)
- 구현 담당은 고치기 전에 기준 커밋에서 두 모양을 재현한다. (가) 대기 턴(AC-01): 가짜 문 클래스로 재현한다. Hermes의 `_followup_processing_hooks_apply`를 실제로 불러 이 문 인스턴스에서 거짓임을 기록한다. (나) 첫 턴(AC-02): 실제 Hermes 기본 어댑터 클래스(`gateway.platforms.base.BasePlatformAdapter`를 상속한 가짜 문)와 실제 바쁜 세션 처리 경로(`_handle_message_while_active`, 대기·`steer` 갈래)로, A 턴 진행 중 B를 넣은 뒤 A 턴 문맥에서 `current_owner_message`가 None이 되는지 본다. 무거워서 실제 경로를 쓸 수 없으면 이유를 적고 가짜 원래 처리기로 대신한다.
- 판정:
  - 첫 턴 실패가 재현되고 원인이 team-kit 연결이면 이 설계(3.1~3.2) 안에서 고친다. AC-02 시험이 증거다.
  - 원인이 Hermes 본체·hejo 문·설정이면 고치지 않는다. 멈추고 원인·선택지를 `result`(보류)로 보고한다.
  - 재현되지 않으면 `[미재현]`으로 적고 대기 턴 수정만 진행한다. 첫 턴 실패가 다시 나면 AC-08 진단 줄이 원인 자리를 남기고, AC-10이 그것을 잡는다.

### 3.4b 학습 검토 사장 판정(REQ-QP-05)
- `learning.py`에 함수 하나를 둔다(예: `report_reviewer(home, src, slack_owner) -> bool`). 내용은 `report_review.find`의 기존 판정 그대로다. 원천이 hejo이면 공항 전송 스위치가 hejo여야 하고 `user_id == 'owner'`여야 한다. 그 밖이면 `user_id == slack_owner(home)`이어야 한다. 그리고 `owner_report_place(home, src)`가 참이어야 한다.
- 이유: 같은 판정을 세 곳에 따로 두다가 한 곳만 hejo로 옮겨져 이번 고장이 났다. 판정 원본을 하나로 합친다(통합).
- `org_review`·`starter_plugins`의 `'owner' if native else R.owner(home)`는 사장 판정이 아니라 기록 주인 값을 정하는 다른 책임이라 이번 범위 밖이다(유지).
- `report_status`의 Slack 갈래(`src.get('user_id') != base.owner(home)`)는 hejo가 이미 `_hejo_status`로 먼저 갈라지므로 유지한다.

### 3.5 대안(기각)
- (가) 문 클래스에 `on_processing_start`를 정의해 Hermes가 대기 턴에도 훅을 부르게 함: Hermes 내부 판정(`type(adapter)` 비교)에 기대고, 공개판 문을 바꿔야 하며, 첫 턴 실패를 못 고칠 수 있다.
- (나) team-kit이 문 **클래스**의 훅을 바꿔 붙임: 같은 클래스의 모든 인스턴스(주 문·프로필별 문)에 영향이 번지고, 역시 Hermes 내부 판정에 기댄다.
- (다) 앱이 처리 중 같은 스레드 버튼을 잠금: 증상만 가린다. 글로 쓴 두 번째 요청에서도 같은 문제가 남는다.
- (라) 세션 환경만 믿고 event 없이 문에 원본을 물음: 지금 검사하는 event 쪽 조건(`internal`·사장 여부·source 일치)이 사라져 경계가 약해진다.

### 3.6 기존 경로 판정
| 경로 | 판정 | 이유 |
|---|---|---|
| `_HEJO_TURN` ContextVar와 `current_hejo_turn()`의 ContextVar 읽기 | 교체 → 글 id 등록부 찾기 | 대기 턴에서 낡은 event를 준다 |
| team-kit의 인스턴스 `on_processing_start`·`on_processing_complete` 감싸개 | 제거 | 하는 일이 `_HEJO_TURN` 설정뿐이다. 원래 훅은 그대로 불린다 |
| `current_owner_message`의 event·환경·문 결과 검사 | 유지 | 권한 경계 |
| `current_owner_message_in_session`의 `state.db` 행 검사 | 유지 + 실패 진단 | 권한 경계 |
| `answered_employee_message`·`_hejo_status`·`_hejo_file_link`의 확인 뒤 `current_hejo_turn()` 재조회 | 교체 → 확인 함수가 돌려준 묶음 사용(AC-07) | 확인과 동작이 다른 묶음을 쓸 수 있음 |
| 그 밖의 소비처(learning·진단·대기 작업 등) | 유지 | 호출 모양이 같다 |
| `learning_review.review`·`learning_report.review`의 Slack 전용 사장 비교 | 통합 → `learning.py` 판정 함수 | hejo에서 늘 거부(1절 9) |
| `report_review.find`의 인라인 사장 판정 | 통합 → 같은 함수(결과 같음) | 판정 원본 하나 |
| 시험의 `_HEJO_TURN.set` 고정값(`test_owner_provenance_hejo.py` 등) | 교체 → 등록부 고정값 | 기대값은 바꾸지 않는다 |

## 4. 운영·롤백(TASK-02)
HEJO-APPROVE-RESULT TASK-02 순서를 따른다.
① 사전 확인: 게이트웨이 유휴, 처리 중인 턴 없음, 직전 시작 뒤 300초 초과, 실행 원본 sha256 = 기준(0절 머리). 다르면 멈춘다.
② 0700 임시 사본에서 롤백 연습(재시작 없음, 바이트 동일 확인).
③ 원본 파일 보관(`<HOME>` 밖, 작업 판정 뒤 삭제).
④ 후보 파일 교체(realpath 실제 파일만, 임시 파일 + 이름 바꾸기, 권한 유지). 파일마다 교체 직후 sha256 = 후보, 권한·소유자 = 교체 전과 같음을 확인한다.
⑤ `bin/hermes-plugin-store --check`.
- **재시작 전 중단(부분 교체 복원):** ④에서 어느 파일이든 교체·해시·권한 확인이 실패하거나 ⑤가 0이 아니면 재시작하지 않는다. 그때까지 바꾼 파일을 모두 ③ 보관본으로 되돌리고(새로 생긴 파일·`__pycache__` 삭제), 파일마다 sha256 = 기준(0절 머리)·권한 = 교체 전임을 확인하고, `--check`를 다시 돌려 종료 0을 확인한 뒤 멈추고 보고한다. 실행 중 게이트웨이는 옛 코드를 메모리에 둔 채 그대로다(재시작 0회). 복원 확인까지 실패하면 재시작하지 않고 즉시 사장에게 알린다.
⑥ 운영 저장소 `AGENTS.md` 절차로 게이트웨이 전체 재시작 **1회**. 새 프로세스 시작 시각이 교체 시각보다 늦은지 확인하고, `gateway.log` 연결·`gateway.error.log` 새 줄을 확인한다.
⑦ AT-QP-20.
⑧ 운영 저장소 main에서 `./sync` → `./airport-check` → `git commit --only <수집된 경로와 ops-targets.md>`.
- 롤백(재시작 뒤): 보관 파일 복원 + 새 파일·`__pycache__` 삭제 + 파일별 sha256 = 기준·권한 확인 + `--check` 종료 0 + 재시작 1회(추가 허가) + 연결 확인. 롤백 조건: 재시작 뒤 플랫폼 연결 실패, team-kit 불러오기 오류, 직원 `errors.log`의 새 team-kit 예외.
- `lib`는 모든 프로필이 함께 쓰므로 영향 범위는 게이트웨이 전체다. 소비처 목록(`grep -rn "current_hejo_turn\|current_owner_message\|answered_employee_message"`)을 증거 폴더에 남긴다.

## 5. 증거 수준(공통 5절)
- TASK-01: 2(가짜 문·임시 홈 대역 통합) + 원인 재현 기록. 실제 Hermes 함수(`_followup_processing_hooks_apply`, 가능하면 기본 어댑터 바쁜 경로)를 부른 부분은 그대로 적는다.
- TASK-02: 3(서버 실제 게이트웨이에 적용·재시작·연결 확인).
- AC-10: 4(사장의 실제 버튼 두 번 누름 관측). 이 관측 전에는 최대 "부분 완료"다.
- REQ-QP-05: TASK-01 = 2(임시 홈·가짜 보고 기록), 사장 관측 = 4(다음 hejo 학습 보고에서 "학습 N번 승인" 글 → 반영). TASK-02 뒤 사장이 원하면 11-30 그 직원의 보고 스레드에서 다시 승인해도 된다(도구가 스레드·항목 상태를 다시 확인하므로 별도 소급 처리 없음).
