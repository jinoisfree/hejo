# HEJO-LINK-TALK 계획 독립 검토 (TASK-00, spec 3판)

검토일 2026-11-29 · 읽기만(코드·상태·원본·정책 파일을 바꾸지 않음) · 결론: **spec 3판 그대로는 구현하면 안 된다. 막힌 곳 4건(B-1~B-4)을 계획 담당이 먼저 정해야 한다.** 나머지는 보완 항목(S)과 확인 결과(OK)다.

사실 표기: `[확인]` 코드·실행으로 본 것, `[미확인]` 못 본 것, `[미실행]` 하지 않은 것.

## 0. 대조한 기준

| 대상 | 기준 | 비고 |
|---|---|---|
| team-kit 실행 원본 | `~/.hermes/plugin-store/team-kit/lib` | 읽기만 |
| 운영 저장소 미러 | `hermes/plugin-store/team-kit/lib`, HEAD `ee4ab72b` | `link_decisions.py` `c31d47f0…`, `common_work_links.py` `b2ddcee8…`, `button_policy.py` `7f7f4ae7…`, `reply_buttons.py` `afcbe0cf…`, `linked_work/__init__.py` `ed87396e…` 모두 실행 원본과 sha256 앞 12자리 일치 [확인] |
| hejo 공개 | `github/main` `f85f205` | `git show`로 읽음 |
| hejo 운영 문 줄 | `392c23f` | 공개와 이력이 이어지지 않음(공통 조상 없음) [확인] |
| 두 줄 차이 | `gate/discord.py` 바이트 동일, `app/Sources/ThreadTools.swift` 의 `answer`·`작성`·`건너뛰기` 동일 | 다른 곳은 `gate/history_queries.py`(생각 중 판정·미리보기)·`adapter`·`connection*`. 이 작업이 쓰는 부분은 같다 [확인] |
| 실행에 쓴 것 | 공개 `gate`를 임시 폴더에 풀어 `history_queries.assess`·team-kit `delivery.presentation`·`reply_buttons.extract_checklist`를 가짜 입력으로 돌림 | 실제 홈·장부·상태·기록장에 쓰지 않음. 임시 파일은 시스템 임시 폴더에만 |

## 1. 막힌 곳 (구현 전에 정해야 함)

### B-1. 운영 정책 파일이 엄격 모드라 새 체크 목록이 글로만 나간다 [확인]
- `<HOME>/shared/reply-buttons.json`: `"policy": "strict"`, `checklists`는 정확히 두 문자열(`일정 | 제출: lv1 | lv2 | 확인`, `전체 | 노션 | 일정 | 메모`). 파일은 열기만 했고 고치지 않았다.
- hejo로 보내는 길(`slack_report.post_thread` → `delivery.presentation`)에는 거름망이 **두 겹**이다. ① `button_policy.guard`(고정 `CHECKLISTS`와 정확히 같은 문자열만 허용) ② `reply_buttons.extract_checklist`(엄격 모드면 정책 파일 `checklists`에 정확히 있어야 허용). 가짜 본문 `[[체크: 업무 기록 | 진단 기록 | 제출: 삭제 실행 | 취소]]`로 실행하니 ①에서 "버튼으로 만들지 않은 선택지: …" 글로 바뀌고 체크 목록이 없었다. 정책 파일에 그 문자열을 임시 복사본에 넣어 ②만 따로 돌리면 통과하고, 부분집합(`업무 기록` 하나 뺀 것)은 거부됐다.
- spec 5의 "정책 파일을 고치지 말고 멈춰 보고" 조건에 **해당한다.** 항목이 부분집합이라 문자열이 최대 31가지(최소 1개~5개 조합 × 순서 고정)이고, 정확 일치 규칙이라 파일에 31줄을 넣거나 코드를 바꿔야 한다.
- 선택지(계획 담당·사장 결정 필요): (가) 정책 파일에 31개 문자열 추가(운영 설정 변경, 사장 지시서 칸) (나) team-kit 코드에서 스크립트 소유 체크 목록 규칙을 `SCRIPT_PENDING` 방식으로 두고 `delivery.presentation`이 스크립트 이름을 `extract_checklist`까지 넘겨 엄격 모드도 통과하게 함(정책 파일 무변경, 코드 2곳: `button_policy.py`, `reply_buttons.py`). **권고 (나).** (가)는 항목이 늘 때마다 파일을 고쳐야 하고 미러 정책 원본 규칙("원본 규칙은 button_policy.py와 같게")과 어긋난다.
- REQ-LT-05 문구 보정 필요: "button_policy만 고치면 된다"가 아니라 두 겹을 함께 고친다.

### B-2. 제출 이름(`삭제 실행 | 취소`)은 hejo 통신 규격에 실리지 않는다 [확인]
- team-kit이 hejo에 보내는 체크 목록은 `{items, selected, can_skip}` 세 칸뿐이다(`delivery.presentation` 208행, `hermes_reply/plugin.py` 388행). `can_skip = not 제출이름이 있음`. 게이트 `adapter._checklist`는 `set(value) != {"items","selected","can_skip"}`이면 거부한다. 규격 변경은 금지(handoff 9 금지).
- 따라서 `제출: 삭제 실행 | 취소`를 마커에 넣어도 **앱·디스코드 어디에도 그 이름이 보이지 않는다.** 앱은 항상 `작성`(체크가 하나도 없으면 비활성)이고, 제출 이름이 있으면 `can_skip=false`라 `건너뛰기`도 안 보인다. 즉 앱에서는 **취소 버튼이 없다.** 앱이 보내는 답은 `선택: 업무 기록, 진단 기록`(제출 이름 없음). `ThreadTools.answer`는 체크가 없으면 보내지 않는다(`작성` 비활성) [확인: 공개·운영 문 줄 동일].
- spec 3의 "옛 앱 답"은 사실 **앱의 현재 답**이다. AC-LT-13(`취소`)·AT-LT-13·AC-LT-20a의 "제출 버튼들(삭제 실행·취소)"은 지금 규격으로는 성립하지 않는다.
- **권고**: 마커에서 `제출:` 부분을 빼고 `[[체크: 업무 기록 | 진단 기록 …]]`로 한다. 그러면 앱·디스코드 모두 `작성`+`건너뛰기`가 되고 답은 `선택: …`(= 삭제 실행) / `건너뛰기`(= 취소)로 오직 두 문장뿐이다. Slack 갈래는 같은 규격으로 `선택: …`(제출 이름 없음)이 온다. 이 경우 B-1 문자열에서도 `| 제출: …`가 빠진다. 대안(`제출:` 유지)은 앱 취소 불가·이름 미표시를 받아들이는 것이라 권하지 않는다.
- 옛 팀킷 `checklist_reply`는 제출 이름이 있는 Slack 클릭에서 `선택: 삭제 실행, 업무 기록`(제출 이름이 맨 앞)을 만든다(`reply_buttons.py` 301행). 권고대로 `제출:`을 빼면 이 형식은 이 스크립트에서 나오지 않는다. 그래도 파서는 `선택:` 뒤 쉼표 목록에서 다섯 이름 외 낱말(`삭제 실행`)을 무시하도록 만든다.

### B-3. 질문 제목 표식이 🟡이면 앱이 체크 목록을 보여주지 않는다 [확인, 실행으로]
- spec 3의 질문 제목은 `*🟡 <제목> — 관련 기록 삭제 선택*`. `delivery.presentation`은 제목의 🔴→`asked`, 🟡→`answered`, 🟢→`closed`로 `reply_state`를 정한다. 공개 `history_queries.assess`를 가짜 글(항목 2개 → 사장 글 → 체크 목록 질문)로 돌리면 🔴일 때 `pendingID`=그 글·대기 집합={그 글}, 🟡일 때 `pendingID`=None·`working`=true·대기 집합 공집합이다. 앱은 대기 집합에 든 글에만 체크 목록을 그린다(`ConversationView` 1616행: `assessment(key).buttons.contains(message.id)`). 즉 🟡이면 **체크 목록이 앱에 안 나온다.**
- 보정: 질문 제목은 🔴(`*🔴 <제목> — 관련 기록 삭제 선택*`). 기존 `item_text`도 🔴를 쓴다. 지운 뒤 결과 글은 🟢.
- 같은 실험에서 사장 글이 없이 항목 질문 2개가 대기 중이고 체크 목록이 더해지면 대기 집합이 항목 2개로만 잡혀 체크 목록이 빠진다(앞 사장 글이 있으면 일반 답으로 앞 질문들이 닫혀 문제없음). 삭제 흐름은 항상 사장 글 뒤라 괜찮지만 `취소` 뒤 "원래 항목 질문 다시 올림"이 2개 이상 겹치는 경우를 TASK-01 시험(AT-LT-13)에 넣는다.

### B-4. 원본 삭제의 승인 전달: 인자는 없고 문맥 신호가 있다. 단 spec의 "공식 인자" 전제는 맞지 않는다 [확인]
- `write_policy` 머리말: `approved=True` 같은 인자는 권한을 주지 않는다. `gate`는 삭제에서 인자 `approved`·`request_plan`을 지우고 승인 단추를 요구한다. 삭제 처리 함수(`calendar_undo.execute`의 삭제 갈래)는 `app_tools.authorized(tool,args)`가 참이어야 한다.
- 그 참은 `ContextVar _NATIVE == sha256([tool,args,conversation()])`, 즉 `with app_tools.native(tool,args):` 안에서만 성립한다. `conversation()`은 세션 환경 `HERMES_SESSION_{PLATFORM,SCOPE_ID,CHAT_ID,THREAD_ID,USER_ID}`에서 읽고 `write_policy.owner_chat`도 같은 환경으로 사장(hejo는 `user=='owner'`)을 확인한다. 게이트웨이 앞단 처리기(`link_decisions.dispatch`)는 세션이 없어 그대로는 `APP_OWNER_CHAT_REQUIRED`가 된다.
- 선례가 있다: 되돌리기 버튼 처리기 `app_results.dispatch/decide`가 같은 상황에서 `app_tools.source(<event.source로 만든 환경>)` 안에서 `owner_chat`을 확인하고 각 `restore`를 부른다. 승인 뒤 실행 쪽(`approval.py` 315·328·333행)은 `with app_tools.native(tool, payload)`로 실제 삭제 처리 함수를 부른다.
- 결론: "승인 전달 공식 인자"는 없다(멈춤 조건 문구상 "없으면 멈춤"). 그러나 **공식 문맥 장치**(`source` 로 사장 대화 묶음 + `native`로 이 호출은 승인된 것)가 있고 같은 모양의 선례가 있다. 이를 "사장이 체크 목록을 제출 = 승인 단추"로 쓰는 것이 승인 우회인지 아닌지는 계획 담당·사장이 정해야 한다. 쓴다면 TASK-01에 다음을 명시해야 한다: (1) `source` 환경은 이벤트 `source`(채널·스레드·사장 id)로만 만든다 (2) 호출 직전에 `owner_chat`을 확인하고 실패하면 원본 삭제를 하지 않는다 (3) 삭제 요청 인자와 승인 요약(원본 제목·종류)을 `deleted_rows`에 남긴다(승인 기록이 별도로 남지 않음).
- 실제 삭제 처리 함수는 `td`(team-delegation 서비스 객체)로 접근한다(`services.host`). `link_decisions.dispatch`에는 `td`가 없다. 어디서 얻을지(등록된 도구 핸들러 호출 vs. 각 팩 직접 호출)는 TASK-01 착수 전에 정해야 한다 [미확인: 어느 쪽이 승인 뒤 실행 미들웨어(`calendar_undo.execute`가 `td`를 받음)를 통과하는지].
- 삭제 갈래별 되돌리기 [확인]: 캘린더 삭제는 되돌리기 장부를 만들지 않음(`execute`의 삭제 갈래가 장부 없이 `next_call`), `apple_notes_direct_mutation`(Apple 메모·Obsidian) 삭제와 Notion `trash`는 각 `*_undo`가 기록한다. spec 1절 4와 일치. 미리 알림 삭제는 `mac_app` 삭제로만 가능하나 spec은 기능이 제거됐다고 함 [미확인].

## 2. 빠진 저장소 (spec 1절 3 표 대조)

표 S1~S10·D1·D2는 코드와 맞다. 단 아래를 고치거나 더해야 한다.

| # | 저장 위치 | 쓰는 곳 | 내용 | 조치 |
|---|---|---|---|---|
| M-1 | 직원 `state/conflict-decisions.json` `asks[<common_id>]`(`common_id`·`title`·`status`·질문 글 `message_ts`) | `conflict_decisions.py` 39·110행 | 업무 원본 충돌 질문. 승인 단추가 남음 | **추가** (사장이 나중에 누르면 `ledger['works'].get` 없음) [확인] |
| M-2 | 직원 `state/work-scope-transitions.json` `works['scope:<id>']` | `work_capture.py` 358·439·452행(`content.ledger`) | 업무 등급 전환 기록. `pending`·`running`이면 `inspect_transitions`가 "되돌리기 관문"에 걸림 | **추가**. spec이 S2에 쓴 `scope:<id>`는 `work-capture.json`이 아니라 이 파일의 키다 [확인] |
| M-3 | `state/app-undo.json`(및 옛 `notion-rollback.json`·`personal-work-rollback.json`) 항목 `arguments`에 `common_id`가 들어갈 수 있음 | `app_undo`, `calendar_undo` 등 | 앱 쓰기 되돌리기 장부 | **지우지 않음**. 고아 항목이 남아도 되돌리기는 `rollback_unlink_source`를 쓰고 `_skip_common_work`라 장부 행을 만들지 않는다 [확인]. 결과 보고에 "남김"으로 적는다 |
| M-4 | 공용 `shared/common-router-claims.sqlite3` | `owner_context` | 인바운드 라우터 기록 | `common_id` 열 없음, 대상 아님 [확인: 읽기용 조회만] |

- S2(`state/work-capture.json`): 키는 메일 지문(`work['common_id']`는 값). 지우면 **같은 메일을 다시 등록하는 순간 새 업무와 새 원본(캘린더·메모)을 또 만든다.** 남기면 `result`가 있는 기록은 `replayed`로 답만 하고 장부 행을 다시 만들지 않는다(`work_capture.py` 173~175행), `result`가 없는 미완료 기록만 `native.store.create(common_id=cid)`로 같은 id의 행을 되살린다. 즉 AC-LT-15의 기대("지운 뒤 재수집해도 행이 다시 생기지 않음")는 **S2를 지우는 쪽이 아니라 `result` 있는 기록은 남기고 미완료만 지우는 쪽**이다. 계획 담당이 정해야 한다(권고: 완료 기록은 남기고 미완료·`pending` 기록만 제거, AC-LT-15를 그에 맞게 바꿈).
- 나머지(S1·S3·S4~S8·S10, D1·D2)는 키 형태까지 코드와 맞는다. 세부 형태 [확인]: S1·S2·M-2는 `work_content.ledger(home,name)`가 같은 모양 `{'version':1,'works':{…}}`·같은 잠금이다(저장소별 함수가 이 도우미를 쓰면 형식을 두 곳에서 알지 않는다). S8 `gap_review` `offered`의 키는 `"<gap>:<common_id>"`라 접두어가 있다. S6 `waits/<id>/wait.json`은 `kind=="work_done"`일 때만 `common_id`가 의미 있다. S10은 Obsidian 본문 앞머리 속성 `common_id`.
- 장부 `personal_bundle_executions`는 `common_id` 열이 없다. 영수증 `receipt_json` 문자열 안에서 찾아야 한다(부분일치). id가 충분히 길어 오탐 가능성은 낮지만 `payload_digest`·`bundle_key`는 건드리지 않고 영수증 행 전체를 지울지(재실행 막이 사라짐) 정해야 한다 [확인: 스키마 `common_work_links.py` 140행].
- 장부 FK: `source_links`·`common_work_events`·`knowledge_refs`는 `ON DELETE RESTRICT`, `source_health`는 기본 규칙(막음)이다. 트리거는 없다 [확인]. 자식 먼저 지우면 된다. 연결은 `foreign_keys=ON`(`_connect` 216행), 쓰기는 `BEGIN IMMEDIATE`로 한다.

## 3. 순서·실패·이어 하기 (REQ-LT-03 대조)

- S-1 **재확인과 이어 하기가 충돌한다.** "실행 직전에 같은 찾기를 다시 하고 질문 때와 대상이 다르면 새 선택지를 다시 묻는다"와 "중간에 멈추면 다음 실행이 남은 단계만 이어 한다"가 같은 입력에서 부딪친다. 원본을 먼저 지운 뒤 실패하면 다음 찾기에서 그 원본이 사라져 있어 "대상이 다름"이 되고 AC-LT-11이 성립하지 않는다. 규칙을 고친다: 재확인은 **저장된 진행 상태(`deleted_rows`)에서 이미 끝난 단계를 뺀 질문 대상**과 비교한다. 진행 상태가 있으면 새 찾기 없이 남은 단계만 이어 한다. 진행 상태의 열쇠는 결정 키 + `common_id`, 질문 글 id가 아니다(앱의 새 제출은 새 글 id).
- S-2 **S4 제거가 질문 항목 자신을 지우면 안 된다.** `deleted_rows`는 결정 항목 안에 저장되고(spec 0·REQ-LT-03) 지운 뒤 항목은 `deleted`로 남는다. S4 "그 id의 항목 제거"는 그 `common_id`의 **다른** 항목(다른 묶음·같은 id의 다른 `domain/source_id`)만 지우고, 질문 항목·묶음은 남기되 필요한 칸만 비운다고 명시해야 한다.
- S-3 **같은 파일 이중 잠금.** `Decisions.handle`은 `locked(home)`(link-decisions flock)을 잡은 채로 처리한다. S4 제거를 별도 `locked()`로 다시 열면 같은 프로세스에서 교착한다. S4는 이미 쥔 `state`/`save`로만 고친다. 또 원본 삭제(애플스크립트·EventKit·네트워크)가 이 잠금 안에서 길게 걸리면 같은 파일을 쓰는 다른 처리(`request`, 크론)가 그만큼 기다린다. 원본 삭제는 잠금 밖에서 하고 진행 표시만 짧게 잠그는 쪽을 권한다 [제안].
- S-4 **크론이 끼어들 수 있다.** `work_sync`·`notion_completion_sync`는 별도 프로세스가 각자의 잠금으로 같은 `works`를 쓴다. (b) 상태 정리 → (c) 장부 삭제 사이에 크론이 아직 `active`인 장부 행을 보고 S1·S3 기록을 다시 만들 수 있다. 순서는 spec대로(a→b→c→d)여도 (c) 뒤에 (b)를 한 번 더 쓸어 담는 마무리 단계를 두거나, 장부 행을 먼저 `completed`가 아니라 지워 두고(c→b) 고아가 무해한 저장소만 뒤로 보내야 한다. 계획 담당이 정한다 [제안].
- S-5 원본 삭제 도중 **장부가 스스로 바뀐다.** 캘린더 쓰기는 `common_work_domain='' if _skip_common_work else 'calendar'`(`google_calendar_accounts.py` 198행)처럼 쓰는 경로가 장부를 건드릴 수 있다. `deleted_rows`는 (a) 끝난 뒤에 장부를 다시 읽어 저장해야 한다(되살리기가 지우는 순간의 장부를 되돌리도록). 각 단계는 "단계 전 저장" 원칙에 더해 "단계 뒤 저장"도 한다.
- S-6 **원본이 일부만 지워진 뒤 선택이 달라질 때**: 원본 삭제 중 앞의 것은 지워지고 뒤가 실패하면 장부에서 그 연결이 이미 풀렸을 수 있다(`rollback_unlink_source`와 같은 기존 경로). 결과 답에 "지운 원본 n개·실패 n개"를 반드시 적고, 항목은 waiting이어도 다음 질문에는 남은 것만 나오게 한다.
- S-7 질문 글 고치기: `delivery.edit`은 체크 목록이 사라지거나 `reply_state`가 없어지면 마지막 조각을 **지우고 새 글로 다시 올린다**(`delivery.py` 352~395행). 그래서 "질문 글을 🟢로 고친다"는 실제로는 새 글 id가 생기고 기록장 끝에 다시 올라온다. 결과 답은 별도 글로 올리고 질문 글은 같은 경로로 닫는다고 쓰는 편이 정직하다. `d['message_ts']`가 바뀌므로 이후 단추 대조(`button['message_ts']`)가 새 id를 보도록 `post_record`/`paint_record`가 이미 갱신하는지 TASK-01 시험에 넣는다.
- S-8 체크 목록 답에는 `button` 정보가 없다(글로 옴). 지금 `handle`은 단추가 없으면 자유 글 갈래로 들어가 `answer_state='waiting'`이 되고 항목 2개면 고정 답을 낸다. 열린 삭제 체크 목록 판정은 **자유 글 갈래보다 앞**에 와야 한다(spec 3 REQ-LT-01 "기존 갈래 뒤"와 순서 확인: `의견`·단추 갈래 뒤, 번호 묶음 판정 앞이 안전). `answer_state`도 처리 결과에 따라 done/failed로 정한다.
- S-9 `handle`은 대기·실패 항목만 대상으로 한다(`active`). 삭제가 끝난 항목(`deleted`)은 `active`에서 빠지므로 AC-LT-14("이미 지웠습니다")는 `active`가 아닌 상태 판정을 따로 둬야 한다.

## 4. 체크 목록 답 문장·제출 이름 (앱·team-kit)

| 위치 | 코드 | 결과 |
|---|---|---|
| 앱 `ThreadTools.answer`(공개·운영 줄 동일) | 선택된 이름을 항목 순서대로 `선택: a, b`; `전체`가 있으면 `선택: 전체`; 선택 없으면 보내지 않음(작성 비활성) | 제출 이름 없음 |
| 앱 `ReplyChecklistView` | 버튼 `작성`·`건너뛰기`(`canSkip`일 때만) 고정 | 제출 이름 미표시 |
| team-kit `reply_buttons.checklist_reply`(Slack 클릭) | 제출 이름이 있으면 `선택: <제출 이름>, a, b`(`확인`이면 이름 생략, 선택 없으면 `건너뛰기`) | `제출:` 마커를 Slack 갈래에만 의미 있게 함 |
| team-kit `hermes_reply/plugin.py` 답 판정(hejo) | `건너뛰기`는 `can_skip`일 때만, `선택: …`의 모든 이름이 `items` 안일 때만 "답함"으로 표시 | `제출:` 마커를 쓰면 `can_skip=false`이고 `선택: 삭제 실행, …`는 items 밖이라 답함 표시도 안 됨. 단 이 표시 코드는 에이전트 응답 경로(`prepare`)에만 걸리고 `link_decisions`가 직접 올린 글은 그 추적에 안 들어간다 |

권고 답 문법 [제안]: 열린 삭제 체크 목록이 있을 때 (1) `선택: ` 뒤 쉼표 목록 중 다섯 이름에 속한 것만 체크로 본다(그 밖의 낱말은 무시, 하나도 없으면 "체크 없음"으로 쓰기 0) (2) `건너뛰기`·`취소`는 취소 (3) 그 외 글은 열린 질문이 있어도 기존 판정(REQ-LT-01·04)으로 간다. 체크 없는 `삭제 실행` 같은 글 답은 디스코드·앱 어디서도 나오지 않으므로 AC-LT-13의 "체크 없이 삭제 실행"은 문 시험(AT-LT-24) 쪽 "고른 것이 없음" 안내로 옮긴다.

## 5. 디스코드 Select 제출 때 선택 읽기 (discord.py 2.7.1 기준)

- 설치 버전: 게이트웨이 환경(`~/.hermes/installs/*/environments/*/venv`) 5곳 모두 `discord_py-2.7.1`, `hermes-agent/pyproject.toml`도 `discord.py[voice]==2.7.1` [확인]. 공개·운영 `gate/discord.py`는 바이트 동일해 이식은 복사다.
- **제출 버튼 상호작용에는 Select의 현재 선택이 실려 오지 않는다.** 선택 값은 Select 자신의 상호작용 `data['values']`에만 있고(`ui/select.py` `_handle_submit`), 버튼 상호작용의 `interaction.message.components`는 서버가 가진 메시지 구성(옵션 `default` 표식은 봇이 마지막으로 보낸 값)일 뿐 사용자의 클릭 선택을 되돌려 주지 않는다.
- 방법 A(권고) [제안, 실서버 상호작용 `[미실행]`]: Select 선택 상호작용에서 `interaction.response.edit_message(view=…)`로 같은 메시지를 **고른 옵션에 `SelectOption(default=True)`를 켠 구성**으로 다시 그린다. 그러면 선택이 디스코드 메시지에 남아(재시작에도 유지), 제출 버튼 때 `interaction.message.components`의 `SelectMenu.options[].default`로 읽는다. 문은 아무것도 보관하지 않아 spec "선택은 디스코드 메시지 상태로만" 원칙에 맞는다. 상호작용 응답은 3초 안(edit_message가 곧 응답)이다.
- 방법 B(spec의 대안): `(msg_id → 선택)` 메모리 사전. 재시작하면 사라져 "다시 골라 주세요". A가 실패하면 B.
- **문 코드의 걸림돌** [확인]: (1) `component_signature`는 `b.label`·`b.style`을 읽는데 `SelectMenu`에는 두 속성이 없어(`__slots__`에 없음) Select가 달린 메시지에서 `AttributeError`가 난다(`gate/discord.py` 143행, `update()`의 `changed_view` 비교 1419~1425행). Select용 서명(`custom_id`·옵션 라벨 목록·min/max)을 따로 두고 **`default`는 서명에서 뺀다**(넣으면 주기적 갱신이 고른 상태를 지운다). (2) `question_display`·`waiting_card`는 `card['buttons']`가 있어야 대기 카드로 본다. 체크 목록 글은 `buttons`가 비어 있어 지금은 컴포넌트가 만들어지지 않는다(`history_queries.question_buttons`도 체크 목록이면 `[]`). (3) `on_interaction`의 짝 확인(`mapped`·`message.components`에 같은 `custom_id`)은 Select의 `custom_id`가 `hejo:<tag>:<mid>:<id>` 4조각이면 그대로 쓸 수 있다. 제출은 기존 `adapter.click`이 단추 id를 찾는 방식이라 체크 목록용 입구(`adapter.receive`로 `선택: …` 글을 사장 글로 넣음)를 따로 두어야 한다. 새 레코드 종류는 필요 없다(`click`의 `receive`와 같은 호출) [확인]. (4) 디스코드는 Select 옵션 수 25·라벨 100자, `custom_id` 100자 제한이다. 이 작업은 최대 5개라 문제없다. `min_values=0`은 허용된다 [확인: `discord.ui.Select` 시그니처].
- 제출 버튼 이름: B-2에 따라 문은 항목 이름을 `작성`·(`can_skip`이면) `건너뛰기`로만 그릴 수 있다. spec의 "제출 이름마다 버튼"은 지금 규격에서 입력이 없다.
- 시험 [미실행 이유]: 이 검토는 읽기만이라 문 시험을 돌리지 않았다. TASK-02가 `gate/tests`(`scripts/test.sh`)에서 가짜 상호작용으로 한다.

## 6. 그 밖에 확인한 것 (문제 없음)

- OK-1 `Decisions.handle`·`dispatch`의 입구: hejo 플랫폼에서 사장 글은 `button=None`으로 와 자유 글 갈래로 간다. 스레드·채널로 묶음 1개를 찾는 현재 조건은 그대로 쓸 수 있다.
- OK-2 `D.post`가 `presentation`(제목 표식으로 `reply_state` 결정)을 거쳐 `checklist` 규격을 만든다. 규격은 `adapter._checklist`가 검증한다(`selected ⊆ items`, `can_skip` 불리언).
- OK-3 앱 체크 목록은 이미 `pending`일 때 그려지고 `selected: []`로 시작한다. 앱 변경 없음 [확인].
- OK-4 공개와 운영 줄 `gate/discord.py` 동일, 다른 `gate` 파일 차이(`adapter`·`connection*`·`history_queries`)는 이 변경과 겹치지 않음. 두 줄에 같은 패치를 적용할 수 있다.
- OK-5 `config.yaml`의 `link_decisions` 사용 설정(`enabled()`)은 열지 않았다([미실행], 금지 항목). TASK-03 적용 때 지금 켜져 있는지 `./airport-check`·서버 응답으로만 확인한다.

## 7. 계획 담당에게 요청 (spec 4판 전에 정할 것)

1. B-1 정책 파일 엄격 모드: (가) 파일에 31개 추가 / (나) 스크립트 소유 규칙을 코드에 두고 정책 파일은 그대로. 권고 (나). 선택은 사장 지시서 칸.
2. B-2 마커에서 `제출:` 제거(권고) → 답 문법 `선택: …`·`건너뛰기`, AC-LT-05·13·17·20a·AT-LT-05·13·13b·17·22 문구 수정(수락 시험 수정은 기획설계 몫).
3. B-3 질문 제목 🔴 확정, AC-LT-05에 제목 표식 단언 추가.
4. B-4 `app_tools.source`+`native`를 "체크 목록 제출 = 삭제 승인"으로 쓰는 것을 승인할지, 승인 요약을 `deleted_rows`에 남기는 규칙. 승인하지 않으면 TASK-01은 원본 삭제 없이 "업무 기록·진단 기록"만 지우는 1단계로 줄인다.
5. S2 처리(완료 기록 남김), M-1·M-2 추가, M-3 남김 표기.
6. S-1~S-4 순서·재확인·잠금 규칙(위 권고 중 택일), S-7 질문 글 닫기 방식.
7. REQ-LT-07: 선택 읽기는 방법 A(권고) 또는 B, 제출 이름은 `작성`·`건너뛰기`.

## 8. 하지 않은 것

- 코드·상태·원본·정책 파일 변경, 재시작, 실제 글 발송, 실제 장부·상태 파일 읽기(TASK-01 (1)에서 한다), `config.yaml`·`.env`·`auth.json` 열기, git push: 모두 하지 않았다.
- 실제 디스코드·hejo 연결 시험, `scripts/test.sh`·team-kit `./airport-check`: 실행하지 않았다([미실행], 읽기 전용 검토).
- 가짜 입력 실험은 시스템 임시 폴더의 복사본·압축 해제본에만 했고 커밋에 포함하지 않는다.
