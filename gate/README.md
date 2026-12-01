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
`expected_revision`으로 보내야 한다. 일반 방 편집은 구성원이 한 명 이상이어야
한다. 에이전트 관리 삭제로 생긴 빈 방은 보관 상태로 읽을 수 있으며 다시 열려면
구성원을 먼저 추가한다. 로컬 방 생성도 같은 쓰기 설정이 켜지면 한 명을 허용한다.

방 편집에서 `description`을 생략하면 저장된 방 역할이 그대로 남는다. 문은 이를
`rooms`를 광고한 연결의 `welcome.features`에 `room_description_preserve`로 알린다
(`membership`·`agent_management` 목록과 같은 자리). 앱은 이 기능이 있을 때만 역할을 생략한
편집을 보낸다. `gate_version`은 문 자신의 버전일 뿐 이 판단에 쓰지 않는다.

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

일반 플러그인 시작은 공방 의뢰 제공자를 등록한다. 제공자는 공항 홈의 `bin/hermes-room-request`를
인자 없이 실행하고 [CLI v1 규격](../schemas/hejo-room-request-v1.json)의 JSON을 주고받는다.
호출마다 별도 Unix 스트림 socketpair를 만들고 `HEJO_ROOM_REQUEST_AUTHORITY_FD`로 자식 끝의
파일 디스크립터 번호만 넘긴다. 설치 CLI는 stdin에서 읽은 요청 바이트를 이 소켓에 그대로 쓰고
쓰기 방향을 닫는다. 문은 한 요청의 바이트와 끝을 대조한 후 최신 기록장과 살아 있는 원글을
다시 확인해 UTF-8 JSON 한 건을 보낸다. 응답은 EOF까지이며 v1 메시지 바이트 한도의 두 배 이하다.
`version`, `method`, 원 요청 `request`, `effect_key`, `effect`, `phase`, `approval`, `referral`,
`prepared_revision`, `prepared_workshop_item`으로 구성된다. 승인된 집행 기록이 아직 없으면
해당 효과·승인 필드는 null이다. stdin과 stdout에는 기존 v1 메시지만 흐른다. 소켓 교환을 끝내지
못한 자식의 stdout은 채택하지 않는다.

새 요청은 먼저 `version`으로 판을 협상한다. v2 CLI는 [CLI v2 규격](../schemas/hejo-room-request-v2.json)을 쓰며
v1에 에이전트 제안, 회수(`revoke_referrals`), 승인된 초안 바이트(`dispatch.change`), 시작 승인 시각
(`start_approved_at`)을 더한다. v1 CLI와는 v1로만 동작한다. 흐름과 어댑터 공개 메서드
(`propose_room_request`, `current_delivery`, `wake_room_request`, `deliver_start`, `room_turn_finished`)는
[방 작업실 명세](../docs/spec/current/hejo-room-workspace.md)가 원본이다.

각 효과 전 읽기 전용 판 확인을 통과해야 집행을 요청한다. CLI 누락, 미지원 판 또는 권위 조회 실패 시
대기 중인 효과를 보류한다. 집행 이후 응답이 불명확하면 같은 키의 결과만 조회한다.
재시작한 문은 최신 기록의 미결 효과 키로 새 조회 채널을 연다. 결과 불명 상태의 기록은
조회만 허용한다. 실제 권한·준비 판의 재확인과 효과 집행은 게이트웨이의 운영 집행기가 맡는다.
원래 글을 받은 에이전트의 전달 문맥에서 의뢰를 제안하며, 소유자 응답은 기존 인증 WS의 `click`으로 받는다.
승인 전이와 외부 효과 키를
기존 방 journal의 내부 메타에 함께 기록한다. 재생 시 공개 프레임에는 내부 메타가 보이지 않는다.
수임 서비스는 현재 권한, 키별 결과 조회 및 멱등 호출을 제공해야 한다. 결과가 불명확하면 같은
원 스레드에 보류 상태를 알리고 기존 키의 결과를 대조하며 새 효과를 발행하지 않는다.
일반 방 전달이 끝나면 서비스의 선택적 `discover`가 원글 ID로 신뢰 가능한 막힘과 수임
계획을 확인한다. 입력 글의 문구로 능력을 추정하지 않는다. 권위 조회와 외부 집행은 문 쓰기
잠금 밖에서 수행하고, 기록 전에는 살아 있는 원글과 최신 상태를 다시 대조한다. 집행은 서비스가
승인된 대상·준비 리비전·키를 현재 권위와 대조해야 한다. 확정 실패 뒤 선택적 `alternative`가
후보를 돌려주면 새 승인 질문을 같은 스레드에 올린다. 미해결 키를 주기적으로 조회하고,
완료된 별개의 같은 방·단계·능력 기록은 상시 도구 제작을 제안하는 데만 사용한다.

공방·관리실을 지원하는 수임 서비스는 `referral_routes`에 지원 경로를 명시한다.
`SUBMIT_REFERRALS` 호출 한 건은 승인된 수신자와 자료 범위·버전을 가진 `referral` 하나를 받는다.
영수증의 `DONE`은 해당 의뢰의 준비가 완료됐다는 뜻이다. 필요한 모든 의뢰가 끝나면 현재 권위로
실사용 준비를 다시 확인하고 원 스레드에서 시작 승인을 묻는다. `RUN_ORIGINAL`은 그 승인과
준비 리비전을 사용한다. 반복 위임에서 선택적 `workshop_option`이 제시한 제작 계획은 기존
일회 위임 승인을 대체하는 새 승인 질문에 묶인다.

작업실 설정의 미리보기는 `POST /v1/rooms/{room}/permission-preview`를 쓴다. 이 세 경로와 방 선반 경로의
요청·응답·상태 코드는 [방 HTTP 규격](../schemas/hejo-room-http-v1.json)이 원본이다.
기존 Bearer 인증과 활성 방을 확인하고 JSON `{"prompt": "…"}`를 받는다.
프롬프트는 UTF-8 8192바이트까지다. 응답은 `status`(`preview`, `rewrite`, `unavailable`)와
화면에 표시할 `detail`이다. 저장된 정책에서 바뀔 범위를 보여주며 기본 권한은 ‘수정 불가’다.
개별 이름은 공방 원본 조회에서만 확인한다. 원본 이름이 고유하면 안정 ID와 수정 범위를
표시한다. 중복에는 재작성을, 공급자 누락·미지원·실패에는 미확인을 표시한다.
저장한 초안에서 개별 원본 절을 그대로 두면 현재 정책의 ID를 유지한다. 같은 이름의 다른
원본을 선택하려면 `원본 ID “<안정 ID>” 가이드북만 수정할 수 있다`처럼 적는다. 변경 시
이전 ID와 새 ID를 모두 표시하고 공방 목록에서 새 ID를 확인한다.
`prepare: true`를 함께 보내면 명확한 미리보기 결과에 현재 방·기기·기록 순번·초안·정책에
묶인 `approval`이 추가된다.

공방 소유 서비스는 문에 읽기 전용 `workshop_originals(room_id, kinds)`를 주입할 수 있다.
인증된 활성 방 ID와 필요한 종류 집합을 받아 종류별 `안정 ID → 표시 이름` 맵을 반환한다.
이 공급자는 방 선반을 조회하는 `room_catalog(room, employee, thread)`와 독립이다. 문은
저장 전 원본을 재조회하고 승인 후보의 ID가 달라지면 방 기록과 행동 기록을 쓰지 않는다.
운영 공급자가 연결되기 전에는 기본 문이 개별 원본 이름을 확인할 수 없다.

`GET /v1/rooms/{room}/permission-policy`는 같은 인증으로 방의 `revision`, 마지막 승인
`prompt`, `scopes`를 읽는다. 미리보기는 저장한 원문의 지침을 그대로 둔 권한 편집에서
현재 방 역할을 유지한다. 지침을 새로 적으면 현재와 변경 후의 내용을 함께 보여준다.
`PUT`은 사장 재확인을 거친 앱에서 `prompt`, `approval`,
`reauth: true`를 보낸다. 문은 현재 기기 인증과 승인을 다시 확인한다. 방에 새 기록이
생기거나 문이 재시작되면 이전 승인은 사용할 수 없다. 성공하면 정책을 기존 방 기록의
내부 메타데이터로 저장하고, 일반 방 재생에는 기존 공개 프레임을 사용한다. 저장된 정책의
실제 도구·가이드북 수정 권한 집행은 운영 연동에서 담당한다.

관리실의 기존 위임은 검증된 원글 전달 중 `delegated_room_policy(target_room_id, prompt)`에서
대상과 효과별로 미리 본다. 기원 방·직원·스레드·원글은 문이 전달한 문맥으로 확인한다.
사장이 승인한 규칙의 원본은 기원 방 기록의 내부 `room_delegations`다. 해당 규칙은 대상
방·행위·항목·직원 범위와 직접/제안 모드를 담는다. 이 호출은 규칙 자체를 바꿀 수 없다.
직접 적용 결과의 `approval`을 같은 전달에서 사용하면 원글·기원과 대상의 리비전·현재
구성원·위임·변경 효과를 다시 검증한다. 제안 전용과 거부에는 승인 토큰과 대상 쓰기가 없다.

사장은 그 규칙을 기원 방의 기존 권한 프롬프트에서 저장한다.

```text
위임 등록: “작업 방” / 업무 지침 편집 / 직접 적용
위임 등록: “작업 방” / 도구 전체 수정 권한 회수 / 제안 전용
```

대상은 따옴표로 감싼 고유 이름, `ID <방 ID>`, 또는 명시된 `다른 방 전체`다. 종류의 `전체`
대신 `ID <공방 원본 ID>`를 쓰면 대상 방 하나의 공방 공급자가 해당 ID를 확인해야 한다.
`위임 회수:`는 같은 대상·효과·방식의 규칙을 없애고 `위임 모두 회수`는 기원 방의 규칙을 비운다.
미리보기는 기존 규칙과 변경 후 규칙을 함께 표시한다. 승인과 본인 재확인 뒤 원문과 규칙이
같은 방 기록에 저장되며 기존 규칙이 있는 방의 설정 조회는 `delegation_detail`도 제공한다.
저장 원문을 다시 편집할 때 그대로 둔 위임 절은 기존 규칙을 유지한다. 같은 이름을 다른 방이
쓰게 된 뒤 그 방에 새로 위임하려면 새 대상의 `ID <방 ID>`를 적고 미리보기에서 확인한다.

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

선반을 읽는 길은 둘이고 원본은 하나다. 직원 선반은 웹소켓 `shelf` 프레임이 `hermes-shelf --json`
결과를 읽어 직원별로 보여 주고, 방 선반은 `GET /v1/rooms/{room}/threads/{thread}/shelf/{employee}`가
`hermes-room-catalog`(JSON v1)로 같은 공용함 항목 중 그 방·스레드·구성원이 볼 수 있는 것만 읽는다.
문은 어느 쪽도 항목 사본을 두지 않고, 두 길 모두 `gate/command.py` 하나로 자식 프로세스를 실행한다.
