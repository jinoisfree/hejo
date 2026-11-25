# HEJO-DISCORD-SECTIONS 설계

1판, 2026-11-25. 요구: [spec.md](spec.md). 근간: [ARCHITECTURE](../../ARCHITECTURE.md) 3절(허브·공용 창고), 4절(디스코드 문). 칸 배치는 spec 첫 절.

## 1. 현황 (근거는 공개 줄 `c22e677`)

- [확인] `gate/discord.py:282` `rooms()` = 명부 직원(id→이름) + 보관·삭제 안 한 단체방(id→제목). 1:1 방 id = 직원 id.
- [확인] `gate/discord.py:324` `sync_channels()`: `_channel_lock` 안에서 분류 `hejo`(없으면 만듦) → 방마다 채널 만들기/이름 바꾸기/보관이면 `hejo 보관`으로 이동. 실패는 종류만 경고 로그 + `channel_problem`. 재시도 없음. `channels.json` = `{tag, category, archive, channels:{방:{channel,name,closed}}}`, `channels()`가 모양을 검사하고 틀리면 빈 값.
- [확인] `_channel_lock`을 잡는 곳은 `sync_channels`뿐(`grep _channel_lock`), 웹후크 발신 경로는 이 잠금을 쓰지 않는다.
- [확인] `gate/server.py:706` 디스코드 프레임 4종을 `adapter.discord.command`로 보낸다. `server.py:34,605` 클라이언트 프레임은 규격 `clientFrame.oneOf`로 검사한다. 규격에 없는 종류는 오류로 답한다(`server.py:600` 주석).
- [확인] 앱 섹션 규칙은 `app/Sources/SidebarLayout.swift`: 기본 섹션 id `1`·`2`·`3`(62행), 표시 이름 `name(_:)`(이름 없으면 `section N`, 68행), `zone(_:)`(기록 없거나 없는 섹션이면 첫 섹션, 70행), `stacked`(고정 안 한 DM, 71행), 스택 표시 이름 `stackName`(기본 `DM`, 69행). 값은 `ConversationModel.sidebar`(318행~)가 허브 회원 상태 `layout:sections`·`zone:`·`pin:`·`layout:stack`에서 읽는다.
- [확인] `app/Sources/MemberState.swift`: `hasFetched`(이번 허브 연결에서 받은 적 있음), `connected`, 허브 계정 없으면 `store.settings.stateAccount == nil`.
- [확인] `app/Sources/DiscordState.swift`: `discord_status`를 받으면 `support = .supported`. `GateClient.swift:246-248`에서 연결 때 `discord.query()`, 프레임 분배. `ConversationController.swift:482,495`에서 모델·디스코드 변경을 알린다.
- [확인] 운영판 Q와 공개 줄의 문·규격 파일 동일(spec 기준 절).

## 2. 자료 흐름

```
허브 회원 상태(원본) ──앱 MemberState──▶ 앱 SidebarLayout(규칙 한 곳)
   └─ 앱: 보낼 내용 계산(SidebarLayout의 새 함수) ──discord_layout──▶ 문
        문: layout.json(사본) 저장 → request_sync()
        sync_channels: rooms() × layout.json × channels.json → 디스코드 분류·채널
```

- 규칙은 앱 `SidebarLayout` 한 곳. 문은 받은 목록을 그대로 배치할 뿐 섹션 판정·이름 계산을 하지 않는다.
- 앱은 `SidebarLayout`에 "디스코드로 보낼 배치" 계산 함수 하나를 더한다. 입력은 `sections`·`zones`·`pins`·`stack`과 방 목록(`ConversationModel.rooms`의 id·종류·보관 여부, 홈 방 제외). 화면용 `items`(정렬·검색·숨김을 거친 값)는 쓰지 않는다 — 숨긴 방도 넣어야 하고 순서가 대화로 바뀌기 때문이다.

## 3. 프레임 `discord_layout` (앱 → 문, 규격 정의 추가)

```json
{"v":1,"type":"discord_layout","id":"<요청 id>",
 "sections":[{"id":"1","name":"section 1","rooms":["<방 id>",...]}, ...],
 "stack":{"name":"DM","rooms":["<직원 id>",...]}}
```

- `additionalProperties:false`. `id` 1~200자. `sections` 1~100개, 각 `id` 1~64자, `name` 1~100자, `rooms` 문자열(1~200자) 배열. `stack.name` 1~100자. 방 id 전체 2000개 이하(규격은 배열마다 `maxItems` 2000). 방 id 중복·섹션 id 중복은 문이 검사해 `error(bad_layout)`로 거절(규격으로 표현 못 함).
- 기존 정의는 바꾸지 않는다. `clientFrame.oneOf`와 루트 `oneOf` 끝에 참조 추가. 서버 프레임은 추가 없음(성공 답은 기존 `discord_status{ref}`).
- 앱 보내기 조건: 이 연결에서 `discord_status`를 받았고(`support == .supported`), (`stateAccount == nil`) 또는 (`memberState.connected && memberState.hasFetched`). 계산 결과가 이 연결에서 마지막으로 보낸 것과 다를 때만 보낸다(연결이 바뀌면 `reset()`에서 지움 → 새 연결마다 한 번). 같은 판정에서 연속 변경은 마지막 것만 보내도 된다(지연·묶기는 구현 자유, 1초 이하).
- 오류 답(`unexpected_frame` 또는 그 밖의 오류, `ref` = 이 요청)을 받으면 이 연결에서 더 보내지 않는다. 화면 문구(`problem`)는 바꾸지 않는다 — 옛 문에서도 앱이 조용히 동작해야 한다.

## 4. 문: 사본과 동기화

### 4.1 사본 `layout.json`

- `{"sections":[...],"stack":{...}}`(받은 그대로, `v`·`type`·`id` 제외). 쓰기는 `settings_store.locked()` + `write`(기존 0600 쓰기). 읽기 함수는 `channels()`처럼 모양을 검사하고 틀리거나 없으면 `None`(= 사본 없음).
- 순서 판정 없이 마지막 보고가 이긴다. 근거: 앱은 허브에서 받은 뒤에만 보내므로 모든 앱이 같은 허브 상태로 계산한다. 판번호를 두지 않는 이유: 허브 복원 등으로 판번호가 작아지면 영원히 무시되는 실패가 생긴다.
- 내용이 저장된 것과 같으면 파일을 다시 쓰지 않고 동기화 요청도 하지 않는다(답은 한다).

### 4.2 `channels.json` 추가 항목

- `sections: {"<섹션 id>": {"category": "<분류 id>", "name": "<마지막으로 맞춘 이름>"}}`, 스택은 섹션 id 자리에 예약 키 `"~stack"`(앱 섹션 id는 숫자 문자열이라 겹치지 않음 [확인] `ConversationModel.swift:388-390` 새 섹션 id = 숫자 문자열. 그래도 문은 받은 섹션 id가 `~stack`이면 `bad_layout`).
- `channels()` 검사에 `sections`(없으면 `{}`)를 더한다. 기존 키(`category` = `hejo`, `archive` = `hejo 보관`)는 의미 그대로. `hejo`를 지우면 `category`를 `null`로 쓴다.
- 롤백 호환: 이전 문은 모르는 키 `sections`를 무시하고 기존 키만 쓴다([확인] `channels()`는 추가 키를 거절하지 않음). 이전 문은 `closed`가 바뀔 때만 채널을 옮기므로 섹션 분류에 있는 채널을 되돌리지 않는다. `category`가 `null`이면 `hejo`를 다시 만든다.

### 4.3 `sync_channels` 목표 계산

`desired = rooms()`(보관 안 한 방), `layout = 사본 또는 None`, 방마다 목표 분류 키:
1. 보관·삭제(= `desired`에 없음) → `hejo 보관`(기존 동작).
2. 사본 없음 → `hejo`.
3. 사본의 어느 섹션 `rooms`에 있으면 그 섹션 키, `stack.rooms`에 있으면 `~stack`.
4. 그 밖(사본에 없는 방) → `hejo`.
5. 한 분류에 보관 안 한 방이 50개를 넘으면 (채널 이름, 방 id) 순 51번째부터 `hejo`, `channel_problem`.

필요한 분류만 만든다: 목표 방이 하나라도 있는 섹션·스택 분류. 목표 방이 없는 섹션은 분류를 만들지 않는다(빈 섹션). 기록된 섹션 분류가 디스코드에서 사라졌으면(`get_channel` 없음) 새로 만든다.

### 4.4 적용 순서 (한 번의 동기화)

1. 필요한 분류 확보: 없으면 만들기, 기록 이름 ≠ 목표 이름이면 분류 이름 바꾸기. 섹션 분류 이름 = 사본 섹션 `name`, 스택 = `stack.name`, 고정 `hejo`·`hejo 보관`.
2. 방마다 채널 만들기/이름 바꾸기/분류 이동(기존 루프, 목적지만 4.3으로). 이동은 기록 분류가 아니라 디스코드 채널의 실제 부모(`channel.category_id` 또는 `channel.category`)와 비교한다 — 이전 문이 만든 채널도 옮기기 위해서다.
3. 순서: 문 분류들의 실제 위치 순서가 D-04와 다르면 위치를 고친다. 각 문 분류 안 방 채널 순서가 이름 순과 다르면 고친다. 이미 맞으면 호출 0. 구현은 discord.py의 `edit(position=...)`이든 한 번의 일괄 위치 호출이든 자유이나, 문이 만들지 않은 분류·채널의 상대 순서는 바꾸지 않는다.
4. 정리: 기록된 문 분류(`sections`의 분류, `category`) 중 이번 목표에 없고 디스코드 자식 채널이 0개인 것을 지우고 기록에서 뺀다. `hejo 보관`은 지우지 않는다. 자식이 남은 분류(사장이 넣은 채널 등)는 지우지 않고 기록만 유지한다.
5. 매 단계 뒤 `current(tag)` 확인과 `channels.json` 쓰기(기존 방식).

### 4.5 속도 제한 (F-03b-2)

- 4.4의 디스코드 호출 하나를 감싸는 문 내부 도우미 하나(예: `_call(fn)`)로 처리한다. `RateLimited`(속성 `retry_after`) 또는 `HTTPException`이면서 `status == 429`(대기 초는 응답의 `retry_after`, 없으면 재예약 하한과 같은 60초)면 `asyncio.sleep(retry_after)` 뒤 같은 호출을 다시 한다. 최대 3번 시도.
- 3번 모두 속도 제한이면 그 호출을 실패로 기록하고 남은 단계는 계속 시도하지 않고 끝낸다(남은 호출도 같은 제한에 걸리므로). `channel_problem:true`를 알리고 `max(마지막 retry_after, 60)`초 뒤 `request_sync()`를 한 번 예약한다(이미 예약돼 있으면 하나만). 예약 작업은 `close()`에서 취소한다.
- 속도 제한이 아닌 예외는 기존과 같이 그 방만 실패 처리하고 다음 방으로 간다(재시도·예약 없음).
- 로그: 기존처럼 종류 이름만. `retry_after` 값은 로그에 남겨도 된다(개인값 아님). 서버·채널 id는 남기지 않는다.
- 잠금을 쥔 채 기다리지만 `_channel_lock`은 동기화 전용이라 발신은 막히지 않는다(1절). 기다리는 동안 새 `request_sync()`는 이벤트로 쌓였다가 이번 동기화가 끝난 뒤 한 번 더 돈다(기존 `_sync_worker`).

## 5. 대안과 판정

| 안 | 판정 | 이유 |
|---|---|---|
| 앱이 결과를 보냄(채택, D-01) | 채택 | 규칙 한 곳(앱), 허브 무변경, 허브 없는 공항도 동작 |
| 문이 허브에서 직접 읽기 | 기각(D-01) | 허브·문 두 곳 변경, 규칙 사본 |
| 앱이 원본 키(`layout:*`·`zone:*`·`pin:*`)를 그대로 보내고 문이 계산 | 기각 | 문에 앱 규칙 사본(빈 섹션 대체, 이름 대체, 고정 DM) — 두 번째 규칙 원본 |
| 분류 안 순서를 앱 순서로 | 기각(D-04) | 대화마다 위치 변경 호출, 속도 제한 |

## 6. 기존 경로 판정

| 경로 | 판정 | 내용 |
|---|---|---|
| `sync_channels`의 `hejo` 단일 분류 | 교체(공존 없음) | 목적지 계산을 4.3으로. 사본 없을 때의 `hejo`는 같은 계산의 한 경우이며 별도 경로가 아니다 |
| `hejo 보관` 이동 | 유지 | 보관이 사본보다 우선 |
| 채널 만들기·이름 바꾸기 | 유지 | 목적지 인자만 바뀜 |
| 실패 처리(`channel_problem`) | 유지 + 속도 제한 재시도 추가 | 4.5 |
| 앱 `DiscordState` | 유지 + 배치 보내기 | 같은 객체가 연결별 상태를 가지므로 여기 둔다 |

## 7. 변경 성격과 비교

의미 변경(디스코드 채널 배치). 사본이 없을 때는 동작 보존: 기존 test_discord 시험 무수정 통과로 비교한다. 운영 적용 직후(앱 갱신 전)도 사본이 없으므로 디스코드 변화 0이어야 한다(TASK-03 확인 항목).

## 8. 롤백

- 문: 직전 릴리스 `7617b0d76dd3-discord-follow`의 `hejo-install` 루트 1회(handoff-task05 9(4)와 같은 방식). 채널은 섹션 분류에 남고 새 방만 `hejo`에 생긴다(4.2 롤백 호환). 섹션 분류를 손으로 정리할 필요는 없다.
- 앱: 이전 앱 버전에서는 `discord_layout`을 보내지 않으며, 문은 마지막 사본으로 계속 배치한다. 섹션 배치를 멈추려면 문 롤백.
- `layout.json`을 지우면 다음 동기화에서 모든 방이 `hejo`로 돌아간다(앱이 다시 보내기 전까지).

## 9. SwiftUI

쓰지 않는다(화면 변경 없음).
