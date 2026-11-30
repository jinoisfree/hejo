# hejo 문

### 에이전트 카드

`hello.features`와 `welcome.features`의 `agent_management`는 관리 프레임
지원 여부다. 읽기 명부는 기존대로 제공한다. `agent_manage`의 `inspect` 응답이
`ready`일 때만 문서의 `can_create`와 에이전트별 `revision`으로 쓰기를 열고,
모델·추론 조합은 `models`에서 고른다. `brain: null`은 공항 기본값 상속이다.
사진은 기존 인증된 프로필 사진 URL과 요청을 사용한다.

문은 선택적으로 `hermes_facility.agent_management.open_service(home)`을 불러온다.
서비스가 없거나 현 공항을 지원하지 않으면 생성과 이름·두뇌 변경을 거부한다.
서비스는 다음 두 동기 함수를 제공하며 서로 다른 문 작업이 병행 호출할 수 있다.

- `snapshot()`은 지원하지 않는 공항에서 `None`을, 지원하는 공항에서
  wire의 `agent_management_document`를 반환한다. 제공자의 조합 목록과 명부 기준
  버전에 비밀값을 포함하지 않는다.
- `save(request_id, action, profile, revision, name, brain)`은 이름·두뇌 선택과 기존
  에이전트 기준 버전을 원본 소유자에서 검증하고 조립과 런타임 반영을 맡는다.
  생성 ID는 서비스가 발급한다. 성공은 `{"status":"saved","profile":...}`이다.
  생성된 프로필이 실제로 요청을 받을 수 있을 때까지 `pending`을 사용한다.
  같은 ID와 같은 내용은 재시작 후에도 같은 작업을 재개하거나 같은 결과를 돌려준다.
  같은 ID에 다른 내용은 `request_conflict`, 이전 기준 버전은 `conflict`,
  미지원 조합은 `invalid_brain`을 원본 변경 전에 반환한다.

문은 인증을 재확인하고 요청과 결과를 기존 행동 기록에 남긴다. 성공 후에만 기존
명부를 갱신해 보낸다. 서비스는 적용을 마치기 전 프로필이 일반 명부 조회에
노출되지 않도록 상태를 관리한다.

### 방 구성원 변경

문은 기본적으로 기존 방 쓰기만 받는다. 호환 읽기판의 격리 검증이 끝난 공항에서
`extra.room_membership_writes: true`를 설정하면, `hello.features`에 `rooms`와
`room_membership`을 알린 연결에만 `welcome.features`로 구성원 쓰기를 허용한다.
기존 방의 쓰기는 `welcome.rooms[].revision` 또는 최신 `room` 기록의 `seq`를
`expected_revision`으로 보내야 한다. 마지막 구성원을 빼려면 기존 방 ID에 빈
구성원 목록과 `lead: null`을 보낸다. 보관된 빈 방은 읽을 수 있고 다시 열려면
구성원을 먼저 추가한다.

첫 1인 방이나 0인 보관 방 기록 전에 구앱 연결을 종료한다. 이후 구앱은 재접속해도
방 기록을 받지 않는다. 구앱에 전용 문구가 없으면 hejo 메뉴의 ‘업데이트 확인’을
사용한다. 복귀할 때는 새 형식을 읽을 수 있는 판에서 쓰기 설정을 끈다. 새 형식
기록이 생긴 공항을 이전 형식 전용 문으로 되돌리지 않는다.

Hermes 플랫폼 플러그인. 시설 코드는 이 폴더, 프레임 계약 원본은
[hejo-wire-v1.json](../schemas/hejo-wire-v1.json), 권한·기록장 계약은
[승인 설계](../docs/changes/HEJO-FOUNDATION-20261114/design.md)를 따른다.
운영 설치는 TASK-07·09에서 한다.

Hermes Python 환경에서 저장소를 현재 폴더로 두고 실행한다.

```sh
python -m gate.cli pair
python -m gate.cli devices
python -m gate.cli revoke DEVICE_ID
python -m gate.cli status
python -m pytest gate/tests tests/acceptance/test_gate_foundation.py \
  tests/acceptance/test_gate_extensions.py tests/acceptance/test_gate_delivery.py -q
```

`HERMES_HOME`은 Hermes의 홈 해석을 따른다. `pair`는 일회용 코드만 터미널에 출력한다.
`status`는 저장된 기기 개수와 취소 여부 요약이며 리스너 생존을 보증하지 않는다.
인증 파일은 홈의 `hejo/`에 잠금·원자적 교체로 저장한다. 인증 원문은 저장·로깅하지 않는다.

기본 프로필만 리스너·기록장·출입증 파일을 연다. `extra.listen`, `extra.port`,
`extra.allowed_users`를 읽으며 허용 사용자는 기존 YAML 브리지로 Hermes 권한 검사에 전달한다.
허용 사용자 값은 config에만 두고 `.env`를 설정하거나 열지 않는다.
보조 프로필은 `set_owner_profile`로 식별하며 `extra.role: forwarder`로 설치한다.
시작 순서와 무관하게 연결됨으로 표시하고, 송신마다 모듈 허브의 현재 기본 문을 찾는다.
기본 문이 없으면 `hejo_primary_unavailable` 실패와 로그로 끝난다.
전달자의 직원 신원은 `_owner_profile`로 고정되어 호출자의 chat_id·메타로 바뀌지 않는다.

예약 기본 대상은 각 프로필의 `platforms.hejo.home_channel`에
`{platform: hejo, chat_id: <그 직원 id>}`로 둔다. 스레드 값은 넣지 않는다.
그래서 예약 보고마다 문이 새 UUID 스레드를 만든다. 대상 문법은 `hejo:<직원 id>` 또는 `hejo:room:<방 UUID>`이며
`parse_target_ref_fn`·`validate_target_ref_fn`으로 프로필 id와 방 UUID 문법을 검사한다.
방 글에 직원 표시가 없으면 기본 프로필 자신이 글쓴이다. 방 대표로 대체하지 않으며
구성원이 아니면 `room_member_required`로 거절한다. 파일·그림과 입력 중 표시도 같은 작성자 계산을 쓴다.
방에서 사장 글을 받을 직원은 멘션, 스레드 주인, 대표 순으로 정한다. 스레드 주인은
첫 직원 글의 작성자 또는 첫 사장 글의 수신자이며 현재 구성원·명부에 남은 직원만 선택한다.
다른 직원을 부른 글 뒤에도 주인은 유지된다. 1:1과 직접 고른 수신자는 기존 규칙을 따른다.
등록의 `cron_deliver_env_var="HEJO_DELIVERY_TARGET"`는 Hermes가 예약 플랫폼을 인식하는
공개 등록 키다. 본 플러그인은 해당 환경 값을 만들거나 읽지 않고 config의 home_channel을 쓴다.
별도 단독 발신자나 다른 플랫폼으로의 대체 송신은 없다.

team-kit 확장은 `send(..., metadata=...)`,
`edit_message(..., *, finalize=False, metadata=None)`,
`await set_reply_state(msg_id, state)`, `register_click_handler("reply", handler)`를 사용한다.
`set_reply_state`는 fsync 완료 뒤 반환하고 기록 실패에는 `HejoJournalError`를 던진다.
버튼 해석 자료는 내부 메타에만 보관한다. Hermes 기본 승인·질문·슬래시 확인은 공개
resolver로 넘기며 만료되면 `button_expired`다. 답장 버튼 메타가 없는 글의 `[[버튼: A | B]]`는
`A / B`로 표시한다. Slack과 hejo 대화를 동기화하지 않는다.

첨부 POST는 Bearer 출입증과 `employee` 쿼리, multipart의 단일 `file` 필드를 받는다.
파일 이름은 1~255자이며 점 경로·구분자·NUL을 거부하고, 데이터는 50 MiB까지다.
응답은 `{file_id, name, mime, size}`다. MIME은 검증된 이름의 확장자에서 판단하며
알 수 없는 형식은 `application/octet-stream`이다. 대기 칸은 재시작 뒤에도 남는다.
사장 글의 files id를 모두 확인한 뒤 이동하고, 그 message 행 메타에 소유를 등록한다.
없거나 다른 직원의 id는 `unknown_file`이며 아무 글·차례도 생성하지 않는다.
기록 실패 시 파일 이동을 되돌린다. 직원 파일·로컬 이미지는 동일한 저장·등록 경로를 쓴다.
다운로드는 등록된 직원과 id가 일치해야 하며, 대기 칸·경로 탈출·심볼릭 링크는 내주지 않는다.
시작·하루 한 번 24시간 넘은 대기 항목과 미등록 목적지 항목을 정리한다.
1단계 근간의 직원 avatar는 null이고 사진 HTTP는 항상 404다.

AT-HF-22의 실행기는 `gate.tests.gateway_delivery`다. 기존 탐침을 제거하고 실제 제품 플러그인을
임시 홈의 실제 게이트웨이에 등록한다. HOME과 HERMES_HOME을 서로 다른 임시 경로로 두어
Hermes의 운영 DB 보호 검사를 유지한다. 실제 Slack·모델·예약 시간 트리거는 실행하지 않는다.
Unix 소켓용 짧은 임시 위치는 `HEJO_GATE_TEST_TMPDIR`로 지정할 수 있다.
Hermes 게이트웨이 의존성 및 소켓 관측용 psutil이 필요하고 자동 설치는 끈다.

```sh
HERMES_DISABLE_LAZY_INSTALLS=1 python -m gate.tests.gateway_delivery
```

스레드 제어는 인증된 같은 WS 연결의 `thread_delete`·`thread_branch`로 요청한다.
삭제는 기존 delete 기록의 scope로 확정하고, 재전송은 같은 seq의 delete로 치환한다.
분기는 문이 새 스레드를 만들며 첫 사장 글에만 이전 대화 문맥을 붙인다.
Hermes `/branch`나 세션 DB를 우회하지 않으므로 도구 호출 기록·`/resume` 계보는 복제하지 않는다.
`metadata.hejo_checklist`는 message/edit의 선택 checklist 필드로 전달한다.
정확한 필드와 한도는 [통신 규격](../schemas/hejo-wire-v1.json)을 따른다.

`deadlines`는 team-kit의 `hermes-deadlines list --json`을 읽기 전용으로 실행하며, 문 전체의 진행 중 실행 하나를 공유한다.

`shelf`는 team-kit의 `hermes-shelf --json`(직원마다 어떤 가이드북과 도구를 쓸 수 있는지, 5세 말 설명 포함)을 읽기 전용으로 실행한다.
20초 안에 끝나야 하고 출력은 1 MiB 이하여야 하며, 문 전체의 진행 중 실행 하나를 공유한다. 문은 결과를 담아 두지 않는다.
문서의 모양은 규격 `shelf_status.document`가 원본이다. 문은 길이·개수·참조를 엄격히 검사하고 모르는 키를 버리며, 문이 서비스하지 않는 직원은 뺀다.
실패는 이유 코드로만 답한다: `unavailable`(명령 없음), `failed`(종료 코드 0 아님), `timeout`, `invalid_response`. 문서 글과 직원 이름은 기록에 남기지 않는다.

서버 안 전용 전송은 기본 프로필 문이 여는 `<HOME>/hejo/post.sock`의 HTTP JSON을 쓴다.
같은 공항의 team-kit·보고·감시 프로그램이 사용하는 입구이며 TCP에는 등록하지 않는다.
소켓 권한은 0600이다. 사장 글·임의 메타를 받지 않고, 직원 글의 작성자와 방 구성원 자격을
검사하며 고치기·지우기는 작성자만 할 수 있다.

주소는 메시지·스레드·방의 세 자원으로 나뉜다. 정확한 요청·응답 필드, 한도와 중복·충돌
규칙의 원본은 [hejo-local-v1.json](../schemas/hejo-local-v1.json)의 `x-routes`·`x-semantics`다.

| 자원 | HTTP 주소 |
|---|---|
| 메시지 | `POST /local/v1/messages`, `PATCH`·`DELETE /local/v1/messages/{msg_id}` |
| 스레드 읽기 | `GET /local/v1/threads/{thread}` |
| 방 만들기·재사용 | `POST /local/v1/rooms` |

스레드 읽기는 `employee`와 `room` 중 하나만 지정한다. 요청·권한·방 충돌의 거절은 4xx,
기록 실패는 `503 journal_write_failed`다. 거절을 성공으로 간주해 다음 처리를 진행하지 않는다.
`client_id`는 직원별 요청 열쇠로 기록장 내부 메타에 남는다. 같은 열쇠의 재전송은 원래 글과
스레드를 반환하고 삭제된 글을 되살리지 않는다. 긴 글의 분할과 조각별 열쇠·재시도 상태는
호출자가 보존한다. 별도 중복 장부를 두지 않는다.

입구 시험을 포함한 전체 pytest에는 짧은 임시 기본 경로를 지정한다(예: `PYTEST_ADDOPTS`의 `--basetemp`).

## 디스코드 보조 창

따라 하는 설정 순서는 [디스코드 연결 방법](../docs/discord-setup.md)에 있다.

디스코드는 기록장을 비추는 양방향 보조 창이다. 앱 설정의 디스코드 구역에서
연결 코드를 받아 서버 안 채널에 입력하고 연결을 켜면, `hejo` 분류 아래 방마다
포럼 채널이 생긴다. 포럼 글 하나가 hejo 스레드 하나에 대응한다. 보관·삭제한
방의 채널은 `hejo 보관`으로 옮긴다. 채널이나 포럼 글이 지워지면 다음 발신이
새 대응을 만든다. 꺼진 동안의 글은 나중에 보내지 않는다.

봇의 Message Content Intent, 커뮤니티 서버, 채널 보기·메시지 보내기·공개
스레드에서 메시지 보내기·첨부·메시지 기록 보기·채널 관리·웹후크 관리 권한이
필요하다. Hermes 디스코드는 hejo 전용 닫힘 운영이어야 한다: 허용 사용자·역할·
채널·짝 승인 없이 전체 허용을 끄고 봇 글 허용은 `none`으로 둔다. 문은 글마다
이를 확인하며 열려 있으면 기록하지 않고 앱에 상태를 알린다. 원래 처리기를
감싸거나 Hermes 본체를 변경하지 않는다. 토큰은 Hermes만 읽으며 hejo는 저장하지
않는다. 실제 설정·설치·재시작은 별도 운영 인계서 승인 후에만 한다.

금고 `hejo/discord.json`은 짝 정보와 코드 해시를, 공용 창고
`shared/hejo/discord/`는 켜짐·채널·보낸 글 대응을 보존한다(0600).
웹후크는 메모리에만 보관하고 멘션은 모두 해제한다. 파일 발신 한도는 보수적으로
8 MiB이며 큰 파일은 앱에서 여는 안내로 남긴다.

체크 목록 질문(`checklist`)은 디스코드에서 여러 개 고르기 메뉴 하나와 `작성`·(건너뛸 수 있으면)
`건너뛰기` 버튼으로 나간다. 메뉴에서 고르면 문이 같은 글을 고른 항목이 켜진 채로 다시
그릴 뿐 기록장에는 아무것도 쓰지 않는다(고른 값은 디스코드 글이 들고 있어 문이 보관하지 않는다).
`작성`을 누르면 앱과 같은 문장(`선택: 항목, 항목`)을, `건너뛰기`는 `건너뛰기`를 사장 글로 그
스레드에 넣는다. 짝이 아닌 사용자·이미 답한 질문·고른 것이 없는 `작성`은 글을 만들지 않고 안내만 한다.

## 에이전트 삭제 계약

`extra.agent_deletion_writes: true`와 앱의 `agent_management`, `agent_cleanup`, 방 기능 협상이 필요하다.
조립 서비스가 삭제 계약을 제공하지 않으면 조회·사진은 기존 경로를 사용하며 삭제 요청은 `unsupported`다.
기본 프로필에는 보존·영구 삭제 모두 적용할 수 없다. 문은 승인된 요청 UUID·기기·대상·기준 버전·삭제 종류를
`<HOME>/hejo/agent-operations/` 영수증에 저장한 뒤 대상 전송을 차단한다.

기존 조립 서비스는 다음 호출을 제공한다.

- `deletion_check(profile, revision, mode)`는 영향과 소유 범위를 검사하고 `ready`, `conflict`, `unsupported` 중 하나를 반환한다.
- `quiesce(request_id, profile, revision, mode)`는 대상 홈에 비활성 표지를 저장하고 실제 프로필 재탐색과 예약·실행 중지를 확인한 뒤 `stopped`를 반환한다.
- `purge(request_id, profile)`는 Hermes 프로필 관리기와 외부 기억·예약의 소유자가 대상 자료를 제거한 뒤 `purged`를 반환한다.
  이 호출은 영구 삭제에서만 실행한다.

변경 호출은 같은 UUID로 재시도할 수 있어야 한다. 문은 확인이 필요한 응답에 `pending`을 반환한다.
내구 저장된 요청은 원 기기와 별개로 문이 이어서 처리한다. 신규 쓰기 스위치를 꺼도 수락된 영수증은
같은 UUID로 재개하며, 앱을 통한 요청 내용 변경과 다른 기기의 영수증 조회는 거부한다.

영구 삭제가 끝나면 문은 정리 세대를 전달한다. 현재 세대인 기기는 세대만 받는다. 뒤처진 기기가
`agent_cleanup_pages`를 광고하면 `welcome.cleanup_paged` 뒤에 순서가 있는 `cleanup_page`를
보낸다. 앱은 먼저 캐시를 비우고, 마지막 페이지까지 저장한 뒤 0부터 재생한다. 구 세대 앱은 기존
단일 프레임에 맞는 범위에서 호환되고, 프레임 한도를 넘으면 업데이트 안내를 받는다.
연결된 허브도 정리 정보를 분할하여 마지막 페이지까지 수신한 뒤 세대를 확정한다. 재생을 마친 기기가
문을 통해 세대를 확인한 뒤에 상태 변경을 받으며, 삭제된 키의 재생성은 계속 차단한다.
