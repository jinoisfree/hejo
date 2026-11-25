# HEJO-DISCORD-SECTIONS 수락 시험 명세

- 소유: 기획설계. 1판(2026-11-25). 기대값 근거: [spec](../../docs/changes/HEJO-DISCORD-SECTIONS-20261125/spec.md) 사용자 결정 D-01~D-05와 요구, [design](../../docs/changes/HEJO-DISCORD-SECTIONS-20261125/design.md) 3~4절.
- 상태: 모두 "명세 완료 · 코드 미작성 · 미실행 · 독립 검토 없음(일반 위험, 사전 별도 검토 불필요 판단 — 외부 영향은 문이 만든 분류·채널 배치뿐이고 롤백으로 복구)". 코드는 구현 담당이 문 시험을 새 파일 `tests/acceptance/test_discord_sections.py`(기존 `test_discord.py`의 가짜 객체·러너를 가져다 씀)에, 앱 시험을 `app/Tests/`에 옮긴다. 기대값·합격 기준은 바꾸지 않는다. 바꿔야 하면 멈추고 보고한다.
- 공통 환경: [HEJO-DISCORD 수락 시험](HEJO-DISCORD.md)의 공통 환경 그대로(임시 `HERMES_HOME`, 가짜 명부 `default`/`Main`·`alpha`/`Alpha`·`beta`/`Beta`, 단체방 `G`/`Team`, 가짜 어댑터 `F`, 가짜 봇 `N`, 서버 `S`=`gld-A`, 정착 0.05초). **활성 준비** = 짝짓기 → 켜기 → 동기화 끝(분류 `hejo`=`cat-1`, 방 4개 채널).
- **가짜 확장(구현 담당이 더함, 기대값 아님):** 분류·채널에 `position`(만든 순서로 증가)과 부모(`category`)를 두고, `S`가 분류의 자식 채널을 셀 수 있게 한다. 분류·채널 `edit(name=, category=, position=)`, `delete()`(기록 `('delete', id)`), `create_category(name, position=None)`. 실패 주입: 다음 n번 호출에 `RateLimited(retry_after)` 또는 `status == 429`인 `HTTPException`(본문 `retry_after`), 또는 `OSError`. 문 모듈의 대기 함수를 기록·즉시 반환하도록 바꿔 대기 초를 관측한다(시험 안에서만).
- **배치 L1:** `discord_layout{id:"l1", sections:[{id:"1",name:"Work",rooms:["G"]},{id:"2",name:"Ops",rooms:["beta"]}], stack:{name:"DM",rooms:["alpha","default"]}}`.
- **분류 순서 관측:** 문이 만든 분류만 `position` 오름차순으로 나열한 이름 목록. **채널 순서 관측:** 한 분류의 자식 채널을 `position` 오름차순으로 나열한 이름 목록.

## 자동 시험 — 문

| 시험 ID | AC | 절차 | 합격 기준 |
|---|---|---|---|
| AT-DK-01 | 02.AC-01, 03.AC-01, 03.AC-03 | 활성 준비 → 앱1(기능 `discord`) L1 | 앱1에 `discord_status{ref:"l1"}` 1개. `layout.json` = L1의 `sections`·`stack`(그 밖 키 없음), 0600. `create_category` 정확히 3회(`Work`·`Ops`·`DM`), `create_forum` 0회. 부모: `G`→`Work`, `beta`→`Ops`, `alpha`·`default`→`DM`. `hejo`(`cat-1`) 삭제 1회, `channels.json.category` = `null`, `channels.json.sections` 키 = {`1`,`2`,`~stack`}. `channel_problem:false` |
| AT-DK-02 | 03.AC-02 | AT-DK-01 뒤 L1에서 섹션 `1` 이름만 `Projects` | `Work` 분류(같은 id) 이름 바꾸기 1회, `create_category` 0, 채널 이동 0, 삭제 0 |
| AT-DK-03 | 03.AC-02 | AT-DK-01 뒤 `G`를 섹션 `2`로(섹션 `1` rooms 빈 배열) | `G` 채널 부모 `Ops` 이동 1회, `Work` 분류 삭제 1회, `sections`에서 `1` 빠짐, `create_category` 0 |
| AT-DK-04 | 03.AC-02 | AT-DK-01 뒤 섹션 `2`를 없애고 그 방 `beta`를 섹션 `1`로(= 앱의 섹션 삭제 결과) | `beta` → `Work` 이동, `Ops` 삭제 1회, `sections` 키 = {`1`,`~stack`} |
| AT-DK-05 | 03.AC-02 | AT-DK-01 뒤 `alpha`를 `stack.rooms`에서 섹션 `1`로(고정) | `alpha` → `Work` 이동 1회, `DM` 분류 유지(자식 `default`) |
| AT-DK-06 | 02.AC-01 | AT-DK-01 뒤 같은 L1을 `id:"l2"`로 다시 | `discord_status{ref:"l2"}` 1개. `layout.json` 바이트·수정 시각 불변, 디스코드 호출 0 |
| AT-DK-07 | 03.AC-03 | 사본 없이 활성 준비, 앱 보고 없음 | 분류는 `hejo` 하나, 네 채널 모두 그 아래, `layout.json` 없음, `channels.json.sections` 없음 또는 `{}` (AT-HD-12와 같은 결과) |
| AT-DK-08 | 03.AC-03 | AT-DK-01 뒤 새 단체방 `H`(제목 `Zed`) 생성(사본에는 없음) → 그 뒤 L1에 `H`를 섹션 `1`에 넣어 보고 | 첫 동기화: `hejo` 분류 새로 만들기 1회, `Zed` 채널이 그 아래. 보고 뒤: `Zed` → `Work`, `hejo` 다시 삭제, `category` = `null` |
| AT-DK-09 | 03.AC-03 | AT-DK-01 뒤 `G` 보관 → 보관 해제 | 보관: `G` → `hejo 보관`(새로 만듦), `Work` 자식 0이 되어 삭제. 해제: `Work` 분류 새로 만들기 1회, `G` → 새 `Work`. `hejo 보관`은 남음(삭제 0) |
| AT-DK-10 | 03.AC-04 | 활성 준비 전에 `S`에 사장 분류 `Mine`(`cat-x`)과 그 아래 채널 `txt-9`. AT-DK-01 뒤 `S`에서 채널 `txt-8`을 `Ops` 아래로 옮겨 둠 → AT-DK-04의 보고 | `Mine`·`txt-9`·`txt-8`에 대한 호출(이름·이동·위치·삭제) 0. `Ops`는 자식(`txt-8`)이 남아 삭제 0, `channels.json.sections`에 `2` 그대로 |
| AT-DK-11 | 04.AC-01·03 | AT-DK-01 직후 관측 → 섹션 순서를 바꾼 보고(`2` 먼저) → 같은 보고 다시 → `alpha` 직원 글 1개 발신 | 첫 관측 분류 순서 [`Work`,`Ops`,`DM`] (`hejo 보관` 있으면 맨 뒤). 순서 바꾼 뒤 [`Ops`,`Work`,`DM`]. 같은 보고 다시: 위치 변경 호출 0. 글 발신 동안 위치 변경 호출 0 |
| AT-DK-12 | 04.AC-02·03 | AT-DK-01 직후 `DM` 분류 채널 순서 관측 → `alpha` 직원 이름을 `Zulu`로 바꿔 동기화 → 다시 동기화 | 처음 [`Alpha`,`Main`]. 이름 바꾼 뒤 [`Main`,`Zulu`]. 마지막 동기화의 위치 변경 호출 0 |
| AT-DK-13 | 03.AC-05 | 명부를 직원 52명(이름 `E01`~`E52`)으로 하고 모두 `stack.rooms`인 보고 | `DM` 아래 `E01`~`E50`, `hejo` 아래 `E51`·`E52`(그리고 사본에 없는 방), `channel_problem:true` 방송 |
| AT-DK-14 | 02.AC-02 | (a) 기능 `discord` 없는 앱3이 L1 (b) `stack` 빠진 L1 (c) 같은 방 id가 두 섹션에 (d) 섹션 id `~stack` (e) 섹션 id 중복 | (a) `error{code:"unexpected_frame"}` (b) 기존 규격 위반과 같은 오류 응답 (c)(d)(e) `error{ref, code:"bad_layout"}`. 모두 `layout.json` 불변, 디스코드 호출 0, 방송 0 |
| AT-DK-15 | 02.AC-03 | AT-DK-01 뒤 해제 → 다시 짝짓기(새 표지) → 켜기 | `layout.json` 바이트 불변. 새 표지로 채널 4개 새로 만들기, 부모는 L1대로(`Work`·`Ops`·`DM` 새로 만듦) |
| AT-DK-16 | 05.AC-01 | 활성 준비 뒤 다음 2회 `create_category`에 `RateLimited(retry_after=0.25)` 주입 → L1 | 대기 기록 [0.25, 0.25], 같은 이름 `create_category` 시도 3회 중 마지막 성공. 최종 상태 AT-DK-01과 같음, `channel_problem:false` |
| AT-DK-17 | 05.AC-01 | 같은 시험을 `status == 429`, 본문 `retry_after: 0.5`인 `HTTPException` 1회로 | 대기 기록 [0.5], 최종 상태 AT-DK-01과 같음 |
| AT-DK-18 | 05.AC-02 | (a) 다음 3회 채널 이동에 `RateLimited(retry_after=0.25)` → L1 (b) 같은 시험에서 `retry_after=90` | (a) 같은 호출 3번 시도 뒤 중단, 그 뒤 디스코드 호출 0, `channel_problem:true` 방송, 재예약 지연 60초 1개(대기 함수 또는 예약 함수의 인자로 관측). 주입 해제 뒤 예약된 동기화가 돌면 최종 상태 AT-DK-01과 같고 `channel_problem:false`. (b) 재예약 지연 90초. 예약은 동시에 1개 이하(재예약 중 또 실패해도 2개가 되지 않음). 문 `close()` 뒤 예약 작업 취소됨 |
| AT-DK-19 | 05.AC-03 | `create_category`에 `RateLimited(retry_after=0.5)` 1회(이번 시험만 실제로 0.5초 기다림) → L1 보내자마자 `alpha` 직원 글 기록 | 웹후크 `send`(그 글)가 동기화 완료보다 먼저 기록됨 |
| AT-DK-20 | 05.AC-03 | `edit`(채널 이동) 한 방에 `OSError` 1회 → L1 | 그 방 이동 시도 1회(재시도 0), 다른 방 이동 성공, `channel_problem:true`, 재예약 0 |
| AT-DK-21 | 06.AC-01 | 위 시험 전부의 로그 수집 | 서버·채널·분류 id(`gld-`·`cat-`·`ch-`), 방 이름(`Work`·`Ops`·`Team`), 짝 표지가 로그 0건 |
| AT-DK-22 | 06.AC-02 | 규격 파일을 `c22e6774604398f84351d69dd926ba3510d31aa2`의 것과 JSON으로 비교 | 차이 = `$defs.discord_layout` 추가, `clientFrame.oneOf`·루트 `oneOf` 끝에 그 참조 추가뿐. AT-SM-02(`tests/acceptance/test_slack_move_gate.py`)의 해시 한 줄만 새 값으로(이 시험 근거 주석 한 줄 허용) |
| AT-DK-23 | 06.AC-01 | `pytest tests/acceptance/test_discord.py tests/acceptance/test_telegram.py tests/acceptance/test_slack_move_gate.py tests/acceptance/test_discord_sections.py` | 종료 0. `test_discord.py`·`test_telegram.py` 수정 0줄 |

## 자동 시험 — 앱 (`app/Tests/`)

공통: 섹션 `[{id:"1",name:""},{id:"2",name:"Ops"}]`, 스택 이름 없음, `zone:G`=`2`, `zone:H`=`9`(없는 섹션), `pin:beta`=`1`, `zone:beta`=`2`, `hide:alpha`=`1`. 방: 직원 `default`·`alpha`·`beta`, 단체방 `G`·`H`, 보관한 단체방 `K`, 홈 방.

| 시험 ID | AC | 절차 | 합격 기준 |
|---|---|---|---|
| AT-DK-50 | 01.AC-01 | 위 상태에서 보낼 배치 계산 | `sections` = [{`1`,`section 1`,[`H`]}, {`2`,`Ops`,[`G`,`beta`]}], `stack` = {`DM`,[`alpha`,`default`]}. 각 `rooms`는 id 오름차순. `K`·홈 방 없음. 모든 방 id 한 번씩 |
| AT-DK-51 | 01.AC-01·03 | 가짜 문 연결. (a) `discord_status` 받기 전 (b) 허브 계정 있음·`hasFetched` 거짓 상태에서 `discord_status` 받음 (c) 허브에서 받음 (d) 허브 계정 없음 상태의 새 연결에서 `discord_status` 받음 | (a)(b) `discord_layout` 0개. (c) 1개(내용 = AT-DK-50). (d) 1개 |
| AT-DK-52 | 01.AC-02 | (c) 뒤 아무 변경 없이 회원 상태 갱신 알림 → `zone:H`=`2` → 연결 끊고 다시 연결해 `discord_status` 받음 | 갱신 알림: 0개. `zone` 변경: 1개(`H`가 섹션 `2`). 재연결: 1개 |
| AT-DK-53 | 01.AC-03 | (c) 뒤 문이 그 요청 `ref`로 `error{code:"unexpected_frame"}` → `zone` 변경 | 오류 뒤 `discord_layout` 0개, `DiscordState.problem` = `""`, 상태 문구 불변 |
| AT-DK-54 | 06.AC-01 | 기존 앱 디스코드·텔레그램 시험 | 수정 없이 통과, `hello.features` = [`rooms`,`telegram`,`discord`] 그대로 |

## 실물 확인 (증거 수준 4)

| ID | 누가 | 절차 | 합격 기준 |
|---|---|---|---|
| M1 | 구현 담당 | 운영 문 설치(TASK-03) 직후, 앱 갱신 전 | `layout.json` 없음, `channels.json` 바이트 설치 전후 같음, 새 ERROR 0, discord·hejo·telegram 연결 |
| M2 | 사장 | 새 앱 실행 뒤 휴대폰 디스코드 | 앱 섹션 이름·순서대로 분류, 그 뒤 `DM`, 맨 뒤 `hejo 보관`. 각 방 포럼이 앱과 같은 섹션(고정 DM은 그 섹션, 나머지 DM은 `DM`). 분류 안 채널 이름 순. 모든 방이 배치됐으면 `hejo` 분류 없음 |
| M3 | 사장 | 앱에서 섹션 이름 바꾸기 → 방 하나 다른 섹션으로 → DM 하나 고정 → 섹션 하나 삭제 | 각 1분 안에 디스코드 반영(분류 이름, 채널 이동, 빈 분류 사라짐). 속도 제한 로그가 있으면 그 대기 뒤 반영 |
| M4 | 구현 담당 | M2·M3 동안 문 로그 | 새 ERROR 0, 경고는 종류 이름만, 속도 제한 뒤 끝내 `channel_problem:false` |
