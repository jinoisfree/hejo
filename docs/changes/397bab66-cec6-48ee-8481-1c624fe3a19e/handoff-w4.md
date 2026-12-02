[설계 인계: 방 작업실 후속 W4 / 방 선반 사장 보기·직접 고정 · hejo 0.2.16 공개 후보] · 1판

근거:
- 결정: [design-followups.md](design-followups.md) 3절
- 운영 계약: 운영 작업본(`AGENTS.local.md`의 TASK-05K worktree) `docs/changes/253f3adb-0845-4547-9a55-f44b544277fe/`의 `w3-room-shelf.md` §3, `05a-catalog-handoff.md` §3(문 계약, 사장 보기 보완판)
- 원 설계: `docs/changes/HEJO-ROOM-WORKSPACE-20261129/design.md` 9·17·23·33행

## 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 선반 항목(도구·가이드북) | 창고·서가·사장 공방 | team-kit 원본(키트가 판정) | 키트·공방 | 원본 규칙 |
| 방 선반 고정 참조 (kind, id) | 기록장 | 방 기록의 선택 필드 `shelf_pins` | 문 단독 | 해제 또는 방 삭제까지 |
| 조회 증명(call_id) | 문 메모리 | 호출마다 생성 | 문 | 한 호출 |
| 고정 단추 | 관제 화면 | `app/Sources/RoomPermissionSettings.swift` 계열 | 개발 | 앱 갱신 때 |

점검표:
1. 새 칸이 없다. 고정은 기존 방 기록의 선택 필드다. 필드가 없으면 빈 목록이다.
2. 사장 칸에 쓰지 않는다.
3. 앱과 문 갱신만 있다. 키트 CLI는 운영 키트가 제공한다.
4. 개인값은 쓰지 않는다. 시험은 가짜 명부와 임시 홈만 쓴다.
5. CLI가 없는 공항에서는 기존처럼 501·빈 선반으로 처리하고, 고정 단추는 숨긴다.

## 0. 기준

- 공개 `github/main` = `686f7effc672a66e973abc81c17533834675f48a`(0.2.15)
- 작업본은 `AGENTS.local.md`의 "W4 작업본"이며 구현 담당이 만든다.
- 시험 도구는 S0 격리 실행기·시간 제약 25노드·짧은 임시 루트다. 공개 기준 실패는 E_PUB 4쌍이다.

## 1. 요구와 수락 기준

### AC-W4-a 사장 보기 조회 호출

- 기존 `GET /v1/rooms/{room}/threads/{thread}/shelf/{employee}`와 `gate/room_catalog.py`의 `RoomCatalogProcess`가 05A §3 계약대로 CLI를 부르게 한다.
  - 호출마다 socketpair를 만들고 자식 끝만 상속한다. 환경 변수 `HEJO_ROOM_CATALOG_AUTHORITY_FD`에 그 FD 번호를 넣는다.
  - stdin의 바이트 일치를 확인한 뒤 증명 JSON 하나를 보내고 `SHUT_WR` 한다.
  - 증명은 `{"version":1,"purpose":"room_catalog_owner","call_id":<uuid4>,"room","profile","thread"}`다.
  - `gate/room_request_service.py`의 `_exchange_authority`·`capture(child_socket, exchange)`를 재사용한다. 복사하지 말고 공유 함수로 만든다.
- 인증·구성원·살아 있는 스레드 확인은 지금처럼 호출 전후 모두 한다.
- 5초·512 KiB 한도, no-store, seq 불변은 유지한다.
- 오류 매핑은 05A §3을 따른다: 정상 빈 결과 200, 403, 501, 503.
- AC-W1-d(CLI가 없으면 실행하지 않음)를 카탈로그 CLI에도 같은 방식으로 적용한다.

### AC-W4-b 고정·해제

- 새 경로를 만든다.
  - `PUT /v1/rooms/{room}/threads/{thread}/shelf/{employee}/pins`
  - `DELETE` 같은 경로
  - 본문: `{"kind":"tool"|"guidebook","id":"…"}`
- 인증은 기존 GET과 같고, 사장 기기·방 편집 권한을 확인한다.
- PUT
  - 직전에 같은 직원으로 사장 보기 조회를 다시 한다. 결과에 있는 항목만 받고, 없으면 403이다.
  - 그다음 문의 방 쓰기 잠금 안에서 최신 방·권한을 다시 확인하고 `shelf_pins`에 추가한다.
- DELETE: 정확한 키만 제거한다. 원본이 사라졌거나 회수됐어도 제거할 수 있다.
- 공통
  - 이미 같은 상태면 쓰기 0이다(seq 불변). 성공은 204다.
  - 잘못된 입력 400, 권한 밖 403, 미지원 501, 조회 장애 503이며, 실패하면 seq는 그대로다.
  - 동시 요청은 기록장 순서로 직렬화한다.
- GET 응답 항목에 `pinned: bool`을 더한다. 키는 (kind, id)이고, 직원과 스레드는 키에 넣지 않는다.
- 기록 방식은 기존 방 기록 쓰기 경로다. 기록장 레코드 종류는 늘리지 않는다. `room_description_preserve`처럼 일반 방 편집이 `shelf_pins`를 지우지 않게 한다. 생략하면 보존한다.
- 다른 기기에서 일반 방 편집을 해도 고정이 사라지지 않음을 시험한다.

### AC-W4-c 방 글 전달 때 고정 참조 붙이기

- 방 글의 수신 직원이 정해진 뒤 `channel_context`를 만들 때(`adapter.py` 1189·1304행 부근), "[방 역할]" 다음에 "[방 선반]"을 붙인다.
  - 내용은 수신 직원 기준 사장 보기 결과와 `shelf_pins`의 교집합이다.
  - 종류와 이름만 붙이고 경로·본문은 넣지 않는다.
- 조회가 실패하거나 CLI가 없으면 선반 줄을 생략하고 전달은 계속한다.
- 고정이 없으면 조회하지 않는다. 프로세스를 띄우지 않는다.
- 시험
  - A는 보이고 B는 안 보이는 항목을 고정한 뒤, A에게 가는 글에는 붙고 B에게 가는 글에는 붙지 않는다.
  - 회수 뒤 다음 글에는 붙지 않는다.

### AC-W4-d 앱

- 방 설정 선반 목록의 각 항목에 고정·해제 단추를 둔다.
- 응답에 `pinned` 필드가 없으면 단추를 숨긴다.
- 누른 뒤에는 목록을 다시 읽어 반영한다. 실패 문구는 기존 안내 문구체를 따른다.
- 방 안내 문구는 "에이전트"라는 용어를 쓴다. 메뉴 이름은 "방 선반"이다.
- 시험
  - AppKit 실제 단추 경로로 PUT·DELETE 프레임을 확인한다.
  - `pinned` 없음이면 단추가 0개다.
  - 실패 응답이면 상태가 그대로다.

### AC-W4-e 가짜 CLI와 회귀

- 시험용 가짜 카탈로그 CLI는 05A 계약을 지켜야 한다. 증명 FD를 실제로 읽고 purpose·필드를 검사하며, 맞지 않으면 종료 1과 `ROOM_CATALOG_CONTEXT_UNAVAILABLE`을 낸다.
- 증명을 안 보내거나 틀리게 보내는 결함 주입에서 503이 나와야 한다.
- 버전 0.2.16/17→18: `Info.plist`, `test_ship.py:218`, `ShelfTests.swift:215`, `PictureCropTests.swift:174·176`(사전 승인)
- 회귀: AC-W1-g와 같은 기준이다.
  - pytest E_PUB 4쌍
  - build 0, test.sh 0
  - scan_private의 686f7ef 대비 diff 0
- P를 만들고(부모 686f7ef) `prepare --output <W4 작업본>/.build/ship-0.2.16`을 실행한다. publish는 하지 않는다.

### AC-W4-f 서버 줄 후보

- W2와 같은 방식으로, 공개 후보 tip 위에 서버 층 8커밋(`hejo-server-line-20261202-w2`의 `686f7ef..97646a8`)을 새 브랜치 `hejo-server-line-20261202-w4`로 다시 얹는다.
- 회귀 비통과가 B_OPS 16쌍이어야 한다.
- 격리 설치 E2E는 W2a 드라이버를 쓴다(97646a8 → 새 후보, 되돌리기).
- 실제 서버는 건드리지 않는다.

## 2. 절차

AC마다 커밋한다(a → b → c → d → e). P와 prepare를 만든 뒤 f를 진행한다. 결과는 impl-report.md의 `W4` 절에 쓰고 그 파일만 `git commit --only`로 커밋한다.

## 3. 금지

- git push, `hejo-ship publish`
- 실제 서버·`<HOME>`·공용 릴리스·게이트웨이 변경
- 운영 키트·운영 저장소 변경(키트는 운영 담당 소유)
- 기존 브랜치 수정
- 실시간 대기
- 턴 보기(`purpose: room_catalog`) 구현. 운영 다음 단계에서 한다.

## 4. 위험도·병렬

- 위험도: 보통. 새 쓰기 경로가 생기지만 참조만 쓰고 실행 권한은 주지 않는다. 인증과 방 편집 권한은 기존 경로를 쓴다.
- 운영 키트 사장 보기 구현과 병렬로 진행한다. 실제 키트와 묶는 결합 시험은 두 후보가 나온 뒤 계획 담당이 따로 지시한다.
