# HEJO-OWNER-PROFILE 수락 시험 (1판, 2026-11-25)

명세: `docs/changes/HEJO-OWNER-PROFILE-20261125/spec.md`. 기대값 출처는 명세 AC와 사용자 결정(brainstorm). 구현 코드에서 기대값을 가져오지 않는다.
상태: 명세 확정 / 코드 미작성(구현 담당이 문 시험은 `gate/tests/test_owner_profile.py`, 앱 시험은 `app/Tests/OwnerProfileTests.swift`로 옮김) / 실행 전 / 독립 검토는 계획 검증.

공통 조건: 임시 `HERMES_HOME`, 가짜 명부(직원 `alpha` 이름 `알파`), 가짜 이름 `길동`·`가나다라마바사아자차카타파하가나다라마바`(20자)·그 뒤에 `사`를 붙인 21자. 실제 Slack·텔레그램·디스코드 전송 없음(기존 시험의 가짜 송신자 사용).

## 문 (pytest, 실제 aiohttp loopback 문)
| ID | AC | 절차 | 기대 |
|---|---|---|---|
| AT-OP-01 | REQ-OP-01.AC-01 | 출입증으로 `PUT /v1/owner {"name":"길동"}` → 문 객체 새로 만들어 `GET /v1/owner` | 200, 둘 다 `owner.name=="길동"`. `shared/hejo/owner.json` 모드 0600 |
| AT-OP-02 | REQ-OP-01.AC-02 | `"  길동  "` 저장, 이어서 `null`, `""`, `"   "` 각각 | 첫째 `길동`. 나머지 200이고 `name is None` |
| AT-OP-03 | REQ-OP-01.AC-03 | 20자 저장 성공 뒤 21자, `"a\nb"`, `"\u0007"`, `123`, `[]`, 본문 `not json` 각각 | 20자는 200. 나머지 400 본문 `invalid_name`, 그 뒤 `GET`은 20자 값 그대로 |
| AT-OP-04 | REQ-OP-01.AC-04 | 출입증 없이, 다른 회원 출입증으로 PUT | 401, 저장값 그대로 |
| AT-OP-05 | REQ-OP-01.AC-05 | 유효 PNG `PUT /v1/pictures/owner/owner` → GET → DELETE → GET. `PUT /v1/pictures/owner/x`. 잘못된 PNG, 512 KiB 초과 | 200·같은 바이트·200·404. 다른 id 404. 415 `invalid_picture`, 413. 파일 `shared/hejo/pictures/owner.png` 0600 |
| AT-OP-06 | REQ-OP-01.AC-06 | `owner.json`에 `{` 저장, 다른 경우 심볼릭 링크로 바꿈 → 문 시작·welcome·`GET /v1/owner` → `PUT {"name":"길동"}` | 시작·연결 성공, `name is None`. PUT 뒤 일반 파일로 `길동`(링크 대상 파일은 바뀌지 않음) |
| AT-OP-07 | REQ-OP-02.AC-01 | 설정 안 됨·`길동`+사진 각각에서 WS 연결 | welcome `owner`가 `{"name":null,"avatar":null}` / `{"name":"길동","avatar":"/v1/pictures/owner/owner?v=…"}` |
| AT-OP-08 | REQ-OP-02.AC-02 | 기기 둘 연결, 한쪽에서 이름 PUT, 사진 PUT, 사진 DELETE, 직원 사진 PUT | 두 기기 모두 매번 `roster` 받음. 앞 셋은 `ref=="owner"`, 모두 `owner` 포함하며 값이 바뀐 상태 |
| AT-OP-09 | REQ-OP-02.AC-03 | AT-OP-07·08의 실제 프레임을 `schemas/hejo-wire-v1.json`으로 검사 | 통과. `owner` 없는 기존 welcome 예시도 통과 |
| AT-OP-10 | REQ-OP-03.AC-01 | 텔레그램·디스코드 가짜 송신으로 사장 글 거울 전송, 설정 안 됨 / `길동` | 텔레그램 글이 `[사장] `·`[길동] `으로 시작. 디스코드 표기도 `사장`·`길동` |
| AT-OP-11 | REQ-OP-03.AC-02 | 사장 글·직원 글이 있는 스레드에서 답글 맥락, 방 놓친 글 맥락 생성(설정 안 됨 / `길동`) | 사장 줄이 `나: …` / `길동: …`. 직원 줄 `알파: …` 그대로 |
| AT-OP-12 | REQ-OP-03.AC-03 | 앱 프레임으로 사장 글 보냄, Hermes `handle_message` 가짜로 받은 이벤트 확인(설정 안 됨 / `길동`) | `source.user_name` None / `길동`. 두 경우 `user_id=="owner"`, `chat_id`·`thread_id` 같음 |
| AT-OP-13 | REQ-OP-03.AC-04 | clarify 버튼 결정 문구 생성(설정 안 됨 / `길동`) | Hermes 문구의 사용자 자리가 `나` / `길동` |
| AT-OP-14 | REQ-OP-03.AC-05 | 텔레그램으로 사장 글 1 보낸 뒤 이름 변경, 사장 글 2 보냄 | 글 1의 기록 텍스트·보낸 글 대응표 변화 없음, 글 2만 새 이름 |

## 앱 (swiftc 시험, 실제 앱 코드)
배치 시험은 `NativeThreadCard`의 배치 결과(조각별 frame·text·bubble·aside·time 사각형)를 읽는다. 폭은 600pt·360pt 두 가지.

| ID | AC | 절차 | 기대 |
|---|---|---|---|
| AT-OP-20 | REQ-OP-04.AC-01·05 | 설정 창 생성(연결됨 / 안 됨) | "내 프로필" 영역과 사진 고르기·지우기·이름·저장·안내 문구 둘 있음. 연결 안 됨이면 저장·사진 버튼 비활성 |
| AT-OP-21 | REQ-OP-04.AC-02 | 내 글 사진 위치에서 우클릭 메뉴 생성 | "내 프로필…" 항목, 실행하면 설정 창이 열리고 이름 입력이 첫 응답자 |
| AT-OP-22 | REQ-OP-04.AC-03 | 모델에 `roster{owner:{name:"길동"}}` 적용 | 다시 연결 없이 내 글 머리줄 이름 `길동` |
| AT-OP-23 | REQ-OP-04.AC-04 | 가짜 HTTP가 400·401·연결 끊김 | 입력값 남음, 오류 문구 보임, 모델 이름 이전 값 |
| AT-OP-24 | REQ-OP-02.AC-03 | `owner` 없는 welcome 적용 | 연결 정상, 표시 이름 `사장` |
| AT-OP-25 | REQ-OP-05.AC-01 | 직원 글 여섯 종류(첫 글, 짧은 답글, 이어 쓴 답글, 스트리밍 중, 첨부 있음, 300자+제목+목록) 배치 | 모두 bubble 사각형이 비지 않고 본문 text 사각형을 안쪽 여백만큼 감쌈 |
| AT-OP-26 | REQ-OP-05.AC-02 | 3열 표(긴 칸 글)·코드 줄 200자 글, 폭 360pt | 본문 너비 ≤ bubble 너비 − 좌우 여백, bubble 오른쪽 끝 ≤ 카드 안쪽 오른쪽 끝, 표 칸 글이 여러 줄 |
| AT-OP-27 | REQ-OP-05.AC-03 | 내 글·직원 글 그리기 | 같은 모서리 반지름·같은 안쪽 여백(상수 하나). 내 말풍선 색 = `UserBubblePalette` |
| AT-OP-28 | REQ-OP-05.AC-04 | 첨부·버튼·더 보기가 있는 직원 글 | 첨부·버튼 조각 y ≥ bubble 아래끝. 더 보기 사각형은 bubble 안 |
| AT-OP-29 | REQ-OP-06.AC-01 | 이름 `길동`, 사진 있음, 내 글 | 사진 오른쪽 끝 = 카드 안쪽 오른쪽 끝, 사진 34×34. 이름 오른쪽 끝 < 사진 왼쪽, 시간 오른쪽 끝 < 이름 왼쪽(시간이 가장 바깥쪽), bubble 위끝 > 머리줄 아래끝 |
| AT-OP-30 | REQ-OP-06.AC-02 | 같은 스레드 연속 내 글 2개, 그 사이 직원 글 있는 경우 | 연속이면 둘째는 사진·머리줄 없음. 사이에 직원 글이 있으면 둘 다 있음 |
| AT-OP-31 | REQ-OP-06.AC-03 | 보내는 중 내 글, 중단된 내 글 | 머리줄 시간 자리 `보내는 중`. 중단 문구는 bubble 아래. 말풍선 아래 시간 줄 없음 |
| AT-OP-32 | REQ-OP-06.AC-04 | 사진 없음, 이름 `길동` / 설정 안 됨 | 아바타 글자 `길` / `사` |
| AT-OP-33 | REQ-OP-06.AC-05 | 채팅 모양 미리보기 그리기 | 내 말풍선 위 머리줄 있음, 두 말풍선 반지름 같음 |
| AT-OP-34 | REQ-OP-07.AC-01 | 사장 글 검색 결과·스레드 복사·작업 공간 보기(이름 `길동` / 설정 안 됨) | 화자 `길동` / `사장` |

## 기존 회귀 시험의 기대값 변경
- 말풍선 조건(`isConversational`)을 단언하는 기존 시험이 있으면, 그 기대값을 "직원 글은 항상 말풍선"으로 바꾸는 것만 허용한다. 바꾼 시험 이름과 전·후 기대값을 impl-report에 표로 적는다.
- 내 글 아래 시간 줄 위치를 단언하는 기존 시험도 같은 방식으로 머리줄 기준으로만 바꾼다.
- 그 밖의 기존 단언은 그대로 둔다.

## 눈으로 보는 증거
구현 담당이 시험 하네스에서 실제 앱 그리기 코드로 그린 PNG 두 장(밝게·어둡게, AT-OP-25·26·29·30이 한 화면에 나오는 가짜 스레드)을 증거 폴더에 남긴다. 합격 판정은 위 수치 단언이고 그림은 사용자 확인용이다.
