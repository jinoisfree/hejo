# 새 스레드 표시 구현·자체 시험

기준은 공개판 `5310bd161289346c48ad25689e6b547063715274`이며 작업 브랜치는 `role-workflow/thread-view-public-9faad5f5`다. [수락 시험](../../../tests/acceptance/HEJO-THREAD-VIEW.md)과 [계획 검증](plan-review.md)의 요구를 따랐다.

새 글·수락 시험 커밋은 `7bd78be75a7fa87486e643ad472278670182c2dc`, 앱 회귀 보완을 포함한 최종 제품 커밋은 `7769fbfc12ab2ffc21c3fa40ee66c8cbcbe41882`다. 뒤의 보고서 커밋은 문서만 담는다.

## 실제 변경

- Controller는 메인 입력창에서 새 글을 접수할 때 대기 등록과 화면 선택을 한 번의 갱신으로 전달한다. View는 기존 기록 창과 펼침 상태를 재설정하고 받는 방과 스레드에 답글 입력 대상을 맞춘다. 인덱스가 늦게 오는 동안에는 로컬 첫 글의 전송 ID로 기록장 메시지와 카드를 연결한다. 실패하면 기존 되살리기에서 글과 첨부를 복구한다.
- 목록은 펼친 카드에서 보이는 메시지를 읽기 기준으로 잡는다. 현재 읽던 답변 끝이 화면 안에서 자랄 때 그 끝의 오프셋을 보존한다. 새 카드 위치는 실측한 행과 clip 높이로 정한다. AppKit이 뒤늦게 행 높이를 반영하는 동안 clip 원점을 유지하고 리더 입력이 도착하면 위치 고정을 해제한다.
- 분기 요청은 원본 스레드, 요청 ID, 연결 세대로 식별한다. 문은 기존 메시지 규격의 선택 필드 `client_msg_id`에 요청 ID를 담아 실시간 분기 생성과 같은 요청의 재응답에 돌려준다. 기록장 저장 형식은 기존 것을 사용한다. 이전 문 버전은 이 응답 필드를 보내지 않으므로 새 앱에서 직접 요청한 분기의 자동 열기는 갱신된 문과 함께 사용할 때 검증됐다.
- 적용 명세는 [방 작업실](../../spec/current/hejo-room-workspace.md)에 반영했다. 설치 앱 교체나 운영 연결 작업은 수행하지 않았다.

기존 AT-WJ-02는 펼친 카드가 없을 때 목록 끝에서 0pt 또는 1.5pt 떨어진 독자의 끝 간격도 검사한다. 첫 구현에서 행 높이 44pt의 증감을 따라가지 못한 표본을 확인했다. 마지막 제품 커밋은 화면 안에 펼친 카드가 있으면 메시지 앵커를 사용하고, 펼친 카드가 없는 목록 끝에서는 기존 끝 간격을 복원한다. 수정 전 로그는 `.build/thread-view/app-verified.log`다.

## 프레임 관측

격리한 가짜 방과 루프백 문, 실제 AppKit 창에서 측정했다. 기록 위치는 작업본 기준 `.build/thread-view/`다. `restored/<경우>/frames.jsonl`에 레이아웃을 마친 표시 표본이, `layout.jsonl`에 이동 및 행 높이 이벤트가, `requests.json`에 기록 조회가 있다. 표의 y와 높이는 pt다.

| 수락 시험 | 관측 |
|---|---|
| TV-01 | 기준판 일반 방에서 카드 상단 1958, clip 하단 1896으로 62pt 차이가 났다. 카드 한 개가 선택·펼침·입력 대상으로 연결되지 않았다. 수정 후 일반 방의 접수 프레임은 카드 y=1774, 높이 134, clip y=1308, 높이 600이었다. 홈과 과거 구간에서도 전송·기록 조회를 보류한 채 대기 본문과 목적지를 확인했다. 확인 이후 표시가 안정될 때까지 30개 표본을 추가 검사했고 새 글 이동 명령은 한 번이었다. |
| TV-02 | 목록 끝까지 80pt 남은 곳에서 중간 답글을 읽는 경우와 과거 답글에서 각각 60프레임을 관측했다. 별도 스레드의 스트리밍, 첨부, 원격 분기와 새 글이 들어오는 동안 기준 문장의 최대 y 편차는 두 경우 모두 0pt였다. 수동으로 아래 구간을 읽을 때 새 카드와 업데이트된 답글·첨부가 각각 한 건임을 확인했다. 별도 양성 대조에서 현재 답변 높이가 20pt 넘게 자랄 때 끝 위치의 편차가 1pt 이내였다. |
| TV-03 | 일반 clip 800×600, 작은 clip 616×298에서 측정했다. 세 줄 글의 카드와 clip을 각각 높이 168로 맞췄을 때 상하단이 일치했다. 1222pt 카드의 첫 프레임에서 카드와 clip 상단은 y=1774였다. PNG 첨부 카드는 대기 중 172pt, 실측 후 309pt였다. 작은 창에서 첫 줄을 볼 수 있었고 수동 스크롤 후 마지막 내용까지 도달했다. 카드 내부 배치와 clip은 대기·확인·안정화 표본에 기록했다. |
| TV-04 | 접수 전 크기 제한 거절, 접수 후 서버 거절, PNG를 포함한 초안 복구와 재시도를 실행했다. 실패·재시도 요청 두 건 중 기록된 첫 글은 한 건이었다. A로 돌아가 초안을 작성한 뒤 B 확인과 다른 기기 글·직원 답장·분기를 전달하고 재연결했다. 현재 화면과 초안을 보존했고 직접 요청한 분기는 해당 부모에서 만든 카드를 열었다. |

## 재현 명령과 증거

시험용 Python과 고정 Sparkle 프레임워크를 사용했다. 게이트웨이 시험에는 Hermes 의존성, pytest, pytest-asyncio, PyYAML 및 선택적 명부 읽기 모듈을 제공했다. 각 pytest 실행은 짧은 시스템 임시 경로에 별도 홈을 만들었다. 개인값 검사는 임시 홈의 가짜 명부와 Git에 추가한 파일을 포함한다. 빌드에는 호스트의 기존 개발 서명 인증서를 지정했고 공개 빌드에서 Google 비밀값 주입을 껐다.

| 명령 | 종료 | 결과와 상대 로그 |
|---|---:|---|
| `bash app/Tests/HistoryTransport.sh` 및 AppKit 하네스의 병렬 컴파일 | 0 | Swift 컴파일과 링크. `base-compile.log`, `restored/compile.log`. 병렬 컴파일에는 같은 스크립트의 swiftc 인수에 `-j 6`을 추가했다. |
| `THREAD_VIEW_CASE=room python -m pytest -q app/Tests/HistoryChatEntryFixture.py` (변경 전) | 1 | 예상한 재현 실패. `base.log`, `base/frames.jsonl`. |
| `THREAD_VIEW_CASE=<경우> python -m pytest -q app/Tests/HistoryChatEntryFixture.py` | 0 | 일반 크기 11경우(room, home, past, long, boundary, attachment, failure, background, past-background, current, reject) 및 `THREAD_VIEW_SMALL=1` 4경우(room, long, boundary, attachment). `CHAT_ENTRY_EVIDENCE`로 경우별 폴더를 지정했다. 각 종료 코드와 pytest 결과는 `restored/<경우>.exit`, `restored/<경우>.log`에 있다. |
| `python -m pytest -q app/Tests/HistoryChatEntryFixture.py` | 0 | 기존 방 진입·위치 복구·검색·계정 전환·재시작 회귀. `restored/chat-entry.log`, `restored/chat-entry/`. |
| `python -m pytest -q app/Tests/HistoryAutoloadFixture.py -k jump` | 0 | 36 통과. `restored/jump.log`. |
| `bash app/scripts/build.sh` | 0 | 첫 제품 커밋의 독립 빌드는 `build-verified.log`, 최종 제품의 같은 빌드 스크립트 실행과 서명 검증은 `app-restored.log`의 BUILD_OK에 있다. |
| `bash scripts/test.sh` | 1 | 첫 제품 커밋에서 마지막으로 실행한 gate·수락 pytest가 1,254 통과, 1 실패였다. `complete-suite.log`와 `complete-suite.exit`. 이 실행은 실패에서 멈췄다. 앞선 실행에서 같은 gate 검사 1,255개가 통과했고 실제 격리 게이트웨이 전달 AT-HF-22도 통과했다. 당시 시험 하네스 편집과 겹쳐 Swift가 입력 변경을 검출해 종료한 로그는 `full-final.log`다. |
| `python -m pytest -q tests/acceptance/test_discord.py` | 1 | 기준판과 변경본 모두 파일 단위로 47 통과, AT-HD-46 한 건 실패. 상태 프레임 수를 기대한 단언이다. 기준판에서 같은 사례만 실행하면 통과한다. `reference-discord-file.log`, `discord-file.log`, `reference-discord.log`. |
| `bash app/scripts/test.sh` | 1 | 최종 제품에서 빌드·앱 단위 시험 후 기존 결과 버튼 사례 `padded`가 대기 시간 초과로 중지됐다. `app-restored.log`. |
| `bash -c "$(sed -n '1,8p;28,$p' app/scripts/test.sh)" app/scripts/test.sh` | 0 | 같은 최종 제품 바이너리에서 실패했던 결과 버튼 시험부터 원래 스크립트 끝까지 재실행했다. padded, 방 작성·실패 복구, AT-WJ-02의 0·1.5pt 두 사례(각 종점 오차 0pt), 공개 문 연결 해제까지 통과했다. `app-retry.log`, `app-retry.exit`. |
| `python app/Tests/result_done_fixture.py app/.build/app-tests buttons` | 0 | 전체 스크립트 마지막 버튼 검사도 별도 통과했다. `buttons-final.log`. |
| `python3 scripts/scan_private.py` | 0 | 작업 문서·수락 시험·제품 코드를 Git에 추가한 뒤 임시 홈과 가짜 명부로 검사했다. `scan-final.log`. |

## 공개 main 통합과 재검증

사용자의 통합 지시에 따라 공개 main `a475f51b35f90821b703751c1befff5629cddf09`와 작업 보고 커밋 `37b30eb93e3de86b543867e2f8208245051a5e07`을 병합했다. 통합 제품 커밋은 `4526c69bf6005355847059c429195b48a6e3b6c4`다. 양쪽에서 같은 파일을 고친 경우는 없었다. 들어온 제품 변경은 기록 조회에서 종료된 질문에 기본 승인 버튼을 합성하지 않는 조건이다.

아래 로그는 `.build/thread-view/integrated/` 기준이다. 통합 전후 `app/`의 Git 변경이 없어 같은 소스로 컴파일된 AppKit 하네스를 사용했다. 실제 문은 통합본을 임시 홈과 가짜 명부로 실행했다.

| 명령 | 종료 | 관측과 로그 |
|---|---:|---|
| `bash app/scripts/build.sh` | 0 | 앱 빌드·서명 검증. `build.log` |
| `THREAD_VIEW_CASE=<경우> python -m pytest -q app/Tests/HistoryChatEntryFixture.py` | 0 | 일반 11개와 작은 창 4개 모두 통과. 목록 끝과의 간격 80pt·1336pt에서 각각 60프레임을 측정했고 두 경우 모두 기준 답글의 최대 y 편차가 0pt였다. `<경우>.log`, `<경우>/frames.jsonl`, `<경우>/layout.jsonl` |
| `python -m pytest -q app/Tests/HistoryChatEntryFixture.py` | 0 | 기존 방 진입과 재시작. `chat-entry.log` |
| `python -m pytest -q tests/acceptance/test_dm_sent_buttons.py gate/tests/test_{guide_buttons,result_done,defer_contract}.py` | 0 | 원격에서 통합한 버튼 동작과 기존 버튼 회귀 42건, 하위 검사 5건 통과. `dm.log` |
| `python -m pytest -q app/Tests/HistoryAutoloadFixture.py -k jump` | 0 | 기존 이동 회귀 36건 통과. `jump.log` |
| `bash scripts/test.sh` | 1 | gate·수락 검사 1,259건과 하위 검사 67건 통과. AT-HD-46에서 기대한 Discord 상태 프레임이 없어 1건 실패하고 스크립트가 중단됐다. `full.log`, `full.exit` |
| `python -m pytest -q tests/acceptance/test_discord.py::test_at_hd_46_follow_once_per_post_and_retry_after_failure` | 1 | 같은 상태 프레임 단언이 통합본의 단독 실행에서도 실패했다. 기존 기준판에서 파일 단위로 재현한 결과는 위 표에 있다. `discord.log` |
| `python -m gate.tests.gateway_delivery` | 0 | 중단된 전체 스크립트의 다음 단계인 격리 게이트웨이 전달 검사 통과. `delivery.log` |
| `bash -c "$(sed -n '1,8p;19,$p' app/scripts/test.sh)" app/scripts/test.sh` | 1, 1 | 통합 전후 동일한 소스의 앱 시험 바이너리로 서명 확인과 회귀를 실행했다. 첫 실행은 AT-CS-02 확인 창의 키 입력에서 멈췄다(`app.log`). 이동 회귀가 끝난 뒤 단독 실행에서 해당 창과 결과 버튼 검사를 통과했다. AT-WJ-02의 일반·과거 구간 8경우 모두 종점 오차가 0pt였다. 이후 휠 입력 대상 창의 포커스 검사에서 멈췄다(`app-serial.log`). |
| `python app/Tests/result_done_fixture.py app/.build/app-tests buttons` | 0 | 전체 스크립트 마지막 버튼 회귀 통과. `buttons.log` |
| `bash -c "$(sed -n '1,8p;64,$p' app/scripts/test.sh)" app/scripts/test.sh` | 0 | 입력·스크롤 검사부터 마지막 단계까지 단독 재실행했다. AT-WJ-05의 휠·클릭·키 입력은 각각 30pt 이동 뒤 추가 편차가 0pt였다. 버튼 호버 11건, 기록 질문·의견 3건, 서랍 카드와 공개 문 연결 해제가 통과했다. `app-tail.log`, `app-tail.exit` |
| `python3 scripts/scan_private.py` | 0 | 통합 코드와 갱신된 보고서를 임시 홈·가짜 명부로 검사했다. `scan.log`, `scan.exit` |

남은 실패는 전체 시험의 Discord AT-HD-46이다. 스레드 보기 TV-01~04는 모두 통과했다. AppKit 회귀는 앞선 중단 지점도 재실행으로 통과했다. 통합 제품 이후의 커밋은 이 재검증 보고서만 갱신한다.

## 방 버튼 변경을 포함한 공개 main 재통합

검토 대상 제품 커밋은 `d93085aeade9022c788eb5c36bbede37e0c6e991`이다. 첫 부모는 기존 후보 `20f7316adc3a45dbbfb1f28e92fb870531904ee5`, 둘째 부모는 조회·fetch한 공개 main `8d1c09e734568d3592b8bece3dd8135cbd5e55d7`이다. 수동 충돌 해결은 없었다. 양쪽이 수정한 `gate/adapter.py`에서 스레드 보기는 로컬 분기 요청 ID를 실시간 응답에 싣고, 공개 main은 방 버튼 소유권 판정의 주석을 정정했다. `gate/journal.py`는 공개 main 그대로다. 메시지 상태를 합칠 때 기존 수신자·되돌리기 정보를 보존하고 새 버튼 정보로 같은 키를 교체한다.

이번 로그는 아래의 모든 경로에 대해 작업본 기준 `.build/thread-view/main-8d1c09e/`에 있다. 각 명령의 종료 코드는 로그 옆 같은 이름의 `.exit`에 보관했다. 별도 임시 홈과 가짜 명부를 사용했다. 통합 전후 `app/`의 소스가 일치하여 직전 통합본에서 컴파일한 AppKit 시험 하네스로 실창을 열고, 게이트는 새 통합본에서 실행했다.

| 명령 | 종료 | 관측과 상대 로그 |
|---|---:|---|
| `bash app/scripts/build.sh` | 0 | 통합본에서 다시 빌드하고 앱 서명을 확인했다. `build.log` |
| `THREAD_VIEW_CASE=<경우> python -m pytest -q app/Tests/HistoryChatEntryFixture.py` | 0 | 일반 창 11경우, 작은 창 4경우 모두 통과. 작은 창에는 `THREAD_VIEW_SMALL=1`을 사용했다. 각 경우의 `<경우>.log`, `<경우>/frames.jsonl`, `<경우>/layout.jsonl` |
| `python -m pytest -q gate/tests/test_click_proof.py gate/tests/test_room_request_guards.py tests/acceptance/test_dm_sent_buttons.py` | 0 | 방 버튼 전달 뒤 소유자 확인, 편집·만료된 요청, DM 버튼을 포함해 27건과 하위 검사 5건 통과. `room-buttons.log` |
| `python -m pytest -q app/Tests/HistoryChatEntryFixture.py` | 0 | 기존 방 진입·위치 복구와 재시작 통과. `chat-entry.log` |
| `bash scripts/test.sh` | 1 | gate·수락 검사 1,271건, 하위 검사 67건 통과. AT-HD-46 한 건이 실패해 뒤 단계는 별도로 실행했다. `full.log` |
| `python -m gate.tests.gateway_delivery` | 0 | 격리한 게이트웨이의 실제 전달과 종료 확인. `delivery.log` |
| `python -m pytest -q app/Tests/HistoryAutoloadFixture.py -k jump` | 1 | 35건 통과. 기록이 준비되기 전 클릭의 스크롤 궤적과 대조군 간 최대 차이가 89pt였다. `jump.log` |
| `python -m pytest -s -q app/Tests/HistoryAutoloadFixture.py::test_history_autoload[jump-input-cold-click]` | 0 | 동일 커밋·같은 하네스에서 실패 사례만 다시 실행했다. 대조군과의 최대 차이는 0pt였다. 첫 실행에서 차이가 생긴 원인은 미확정이다. `jump-cold-click.log` |
| `bash app/scripts/test.sh` | 0 | 앱·시험 바이너리 재빌드, 방 작성·실패 복구, 사용자 휠·클릭·키 입력, 기록과 연결 해제까지 스크립트 끝까지 통과. AT-WJ-05의 3가지 입력 모두 30pt 이동 후 추가 편차 0pt. `app.log` |
| `python app/Tests/result_done_fixture.py app/.build/app-tests buttons` | 0 | 전체 스크립트의 마지막 버튼 검사 통과. `buttons.log` |
| `python3 scripts/scan_private.py` | 0 | 임시 홈과 가짜 명부로 통합본의 추적 파일과 갱신한 보고서를 검사했다. `scan.log` |

**실창 측정.** 일반 방의 첫 대기 카드 높이는 134pt였고 600pt 표시 영역에 위·아래 테두리가 함께 들어왔다. 배경 갱신 전 목록 끝까지 80pt 및 1,336pt 남은 두 위치에서 각각 60프레임 동안 기준 답글의 최대 y 편차는 0pt였다. 작은 창에서 높이 168pt인 경계 카드와 표시 영역의 상하단이 정확히 일치했다. 긴 글(1,222pt)은 표시 영역(298pt) 상단에서 시작해 수동 이동 후 하단이 일치했다. 첨부 카드는 172pt에서 309pt로 자랐고 마지막 첨부까지 도달했다. 경우별 원본에서 추출한 값은 `measurement.log`에 있다.

**AT-HD-46 대조.** 공개 기준과 통합본을 각 커밋의 `git archive`로 꺼내 동일 Python·의존성, 가짜 Discord 전송, 동일 pytest 입력으로 실행했다. 기준과 통합본에서 `gate/discord.py`, 수락 시험 및 공통 클라이언트 코드는 같다.

| 명령·입력 | 공개 기준 | 통합본 | 상대 로그 |
|---|---|---|---|
| `python -m pytest -vv tests/acceptance/test_discord.py::test_at_hd_46_follow_once_per_post_and_retry_after_failure` | 3회 모두 종료 0 | 3회 모두 종료 0 | `discord-public-{1,2,3}.log`, `discord-merged-{1,2,3}.log` |
| `python -m pytest -vv tests/acceptance/test_discord.py` | 종료 1, 47건 통과 및 AT-HD-46 실패 | 종료 0, 48건 통과 | `discord-file-public.log`, `discord-file-merged.log` |
| `python -m pytest -s -q -p status_trace`로 위 두 입력을 각각 관측 | 단독 종료 0, 파일 종료 1 | 단독 종료 0, 파일 종료 1 | `trace-{public,merged}-{single,file}.log`, 증거 폴더의 `status_trace.py` |

관측기는 시험 클라이언트가 받은 프레임 종류와 브리지가 상태를 발행한 호출 위치를 기록하고 원래 함수를 호출했다. 양쪽 파일 단위 실패에서 재시작한 연결 감시기가 보낸 정상 `discord_status` 한 건을 시험의 재시작 대기 루프가 읽었다. 이 루프는 해당 프레임을 집계 목록에 추가하지 않고 끝난다. 마지막 단언은 그 목록에 상태 프레임 한 건을 더 기대했다. 양쪽 단독 통과에서는 재시작 전 감시기의 상태 통지가 늦게 도착해 대기 루프가 먼저 소비했고, 재시작 후 감시기의 통지가 마지막 집계에 남았다. 실행 순서·시점에 따라 통과 여부가 바뀐다. 실패 시에도 메시지 6건·입력 중 알림 2건, 게시물별 팔로우와 첨부 전송, 실패 후 재시도, 재시작 상태 수신은 확인됐다. 재현된 차이는 수락 시험의 추가 상태 프레임 개수에 한정된다.

**최종 검토 인계.** 스레드 보기 수락 조건은 실창에서 확인했다(증거 수준 3). 새 통합의 제품 변경은 공개 main에서 들어왔으며 보고서 후속 커밋은 이 문서만 담는다. 검토자는 두 부모의 분기 응답·기록장 변경과 실창 표본, AT-HD-46 대조 및 AT-JO-04의 두 실행을 함께 확인한다.

## V1~V3 직접 분기 보완

보완 제품 커밋은 `f43863c7c9c76bf33561f712928aac982be029a6`이다. [판정 문서](verdict.md)의 공개 문·8초 지연·방 전환 실패는 `.build/thread-view/review-89e5a63/{public-gate,late-reply,switched-room}/app.stderr.log`와 같은 이름의 종료 코드에서 확인했다. 아래 재검증 경로는 작업본의 `.build/thread-view/branch-f43863c/` 기준이다. 이 보완에서 문, 스키마, 수락 시험 원문은 이전 판정 커밋과 동일하다.

- **V1.** 요청 ID가 있는 실시간 응답은 기존 ID로 대응시킨다. 공개 문 `8d1c09e`는 첫 생성 메시지를 방송하고 같은 `client_msg_id`의 멱등 재요청에는 기존 기록을 요청 연결에만 보낸다. 앱은 같은 부모의 새 방송을 후보로 모은다. 같은 소켓에서 명령이 순서대로 처리되므로, 고유한 `ref`를 가진 기존 `roster` 응답으로 최초 요청 처리가 끝났음을 확인한 다음 같은 ID를 재요청한다. 다음 `roster` 응답까지 받은 과거 순번 중 후보와 일치하는 단일 영수증으로 자식을 확인한다. 다른 재생이 끼어 여러 순번이 보이면 한 번 더 확인하고, 계속 모호하면 이동을 끝낸다. 과거 순번은 모델에 다시 적용하지 않는다.
- **V2.** 카드 버튼의 6초 중복 클릭 표시와 화면을 이동시킬 요청을 별도로 관리한다. 같은 요청이 살아 있는 동안 다시 누르면 새 생성 ID를 발급하지 않는다. 정상 확인, 해당 요청의 오류, 연결 세대 전환 또는 사용자 탐색에서 이동 대기를 정리한다.
- **V3.** 방·스레드 선택, 새 글·검색·알림 이동 및 읽기 스크롤이 이전 요청의 자동 열기를 취소한다. 카드 버튼을 누른 마우스 입력은 그 버튼의 동작에서 처리하므로 중복 클릭 자체가 대기를 취소하지 않는다. 늦게 도착한 자식 데이터는 기존 기록 경로에서 반영한다.
- **시험 변경.** 기존 AppKit 창 하네스에 카드의 분기 버튼 동작, 선택·입력 대상, 열기 호출 횟수 및 가짜 문의 생성 행 대조를 추가했다. 같은 부모의 동시 요청에는 별도 인증된 두 번째 시험 소켓을 사용한다. 오류 뒤 재시도와 재접속도 실행한다. 구형 앱 회귀용 가짜 문은 통합 문의 분기 응답처럼 요청 ID를 돌려준다. 공개 문 호환성은 해당 커밋의 실제 게이트로 따로 검사한다.

분기 회귀는 `THREAD_VIEW_CASE=branch`로 실행한다. `THREAD_VIEW_BRANCH_CASE`를 비우면 여섯 경우를 수집하며, 경우 하나를 지정하면 그 경우만 실행한다. 공개 문 대조에서는 `git archive 8d1c09e gate schemas config`를 임시 폴더에 풀어 `PYTHONPATH` 맨 앞에 뒀다. `python -P`로 불러온 `gate.adapter`가 그 폴더 아래인지 확인한 뒤 작업본의 같은 시험과 같은 Swift 바이너리를 실행했다. 경우별 `branch-delivery.json`은 가짜 문의 요청별 실제 처리 시간과 생성한 자식을, `branch-navigation.json`은 앱의 실제 열기 목록과 최종 선택·입력 대상을 기록한다.

| 실창 회귀 | 공개 문 | 통합 문 |
|---|---|---|
| 같은 부모의 두 기기와 재생 | 로컬 자식 한 번, 다른 기기 자식 0회. 확인 구간에 다른 기기 기록을 다시 넣자 같은 ID의 확인을 한 번 더 수행했다. 로컬 생성 행은 한 건이었다. | 로컬 자식 한 번, 다른 기기 자식 0회. 늦은 재생 후 추가 열기 0회. |
| 6초 표시 만료 후 같은 버튼 재클릭 | 8.003초 뒤 로컬 자식 한 건을 한 번 열었다. | 8.002초 뒤 로컬 자식 한 건을 한 번 열었다. |
| 요청 직후 다른 방 선택 | 1.004초 뒤 자식 반영, 열기 0회. 새 방의 선택·입력 대상·초안을 유지했다. | 1.002초 뒤 자식 반영, 열기 0회. 같은 조건을 통과했다. |
| 같은 방의 다른 카드 선택 / 재접속 | 두 경우 모두 이전 요청에 의한 열기 0회. | 두 경우 모두 이전 요청에 의한 열기 0회. |
| 서버 거절 후 재시도 | 거절 때 열기 0회, 재시도한 자식 한 건을 한 번 열었다. | 거절 때 열기 0회, 재시도한 자식 한 건을 한 번 열었다. |

| 실제 명령 | 종료 | 검증과 상대 로그 |
|---|---:|---|
| `bash app/scripts/build.sh` | 0 | 앱 빌드와 서명. `build.log` |
| `bash -c "$(sed 's/xcrun swiftc /xcrun swiftc -j 6 /' app/Tests/HistoryTransport.sh)" app/Tests/HistoryTransport.sh` | 0 | 같은 소스·플래그의 실창 하네스 컴파일과 링크. `compile.log` |
| `THREAD_VIEW_CASE=branch THREAD_VIEW_BRANCH_CASE=<경우> python -P -m pytest -q --import-mode=importlib app/Tests/HistoryChatEntryFixture.py` | 각 0 | 공개·통합 각 6경우. `{public,integrated}-<경우>.log`, 같은 이름의 `.exit`와 폴더 |
| `THREAD_VIEW_CASE=background python -P -m pytest -q --import-mode=importlib app/Tests/HistoryChatEntryFixture.py` | 0 | 검토 때 실패한 기존 background 사례를 공개 문에서 통과했다. `public-background.log` |
| `python -m pytest -q gate/tests/test_threads.py gate/tests/test_click_proof.py gate/tests/test_room_request_guards.py tests/acceptance/test_dm_sent_buttons.py` | 0 | 분기 멱등성 및 방·DM 버튼 회귀 33건, 하위 검사 5건 통과. `gate.log` |
| `THREAD_VIEW_CASE=<경우> python -m pytest -q app/Tests/HistoryChatEntryFixture.py` | 각 0 | 통합 문 TV-01~04 기본 15경우. 작은 창 네 경우에는 `THREAD_VIEW_SMALL=1` 사용. `<경우>.log`, `<경우>/frames.jsonl`. 배경 두 위치의 60프레임에서 기준 답글 최대 편차 0pt, 작은 창의 1,222pt 긴 글과 309pt 첨부 카드의 마지막 테두리까지 도달했다. |
| `python -m pytest -q app/Tests/HistoryChatEntryFixture.py` | 0 | 기존 방 진입과 읽기 위치 복구. `chat-entry.log` |
| `bash scripts/test.sh` | 1 | 최종 제품 커밋에서 1,271건 및 하위 검사 67건 통과, AT-HD-46 1건 실패. 앞 절의 공개 기준 대조와 같은 Discord 상태 프레임 개수 단언이다. `full.log` |
| `python -m gate.tests.gateway_delivery` | 0 | 전체 시험이 중단된 뒤 게이트웨이 전달 단계를 별도로 통과했다. `delivery.log` |
| `python -m pytest -q app/Tests/HistoryAutoloadFixture.py -k jump` | 1 | 35건 통과. AT-JO-04의 기록 로딩 전 클릭 사례에서 대조군과 최대 89pt 차이가 났다. `jump.log` |
| `python -m pytest -qs 'app/Tests/HistoryAutoloadFixture.py::test_history_autoload[jump-input-cold-click]'` | 각 0 | 공개 기준의 앱·문과 보완본의 앱·문을 번갈아 두 번씩 실행했다. 네 번 모두 최대 차이 0pt. 공개 기준 하네스 별도 빌드 종료 0. `jump-public-compile.log`, `jump-{public,candidate}-{1,2}.log` |
| `bash app/scripts/test.sh` | 1 | 앱 테스트 바이너리를 다시 빌드했다. 분기·삭제 제어, 전송·복구, 추적을 켠 AT-WJ-05 휠·클릭·키 입력은 통과했다. 추적을 끈 비교 실행에서 휠 대상 창의 포커스 단언으로 중단됐다. `app.log` |
| `python app/Tests/result_done_fixture.py app/.build/app-tests buttons` | 0 | 전체 스크립트의 마지막 버튼 검사. `buttons.log` |
| `bash -c "$(sed -n '1,8p;64,66p;71,$p' app/scripts/test.sh)" app/scripts/test.sh` | 0 | 같은 바이너리와 기존 추적 파일로 중단됐던 비교 단계부터 끝까지 다시 실행했다. 휠 이동 후 최대 편차 0pt, 추적 파일 해시 동일, 버튼 호버 11건·기록·서랍 카드·공개 문 연결 해제 통과. `app-resume.log` |
| `python3 scripts/scan_private.py` | 0 | 임시 홈·합성 명부로 제품 및 갱신된 추적 문서 검사. `scan.log` |

**재검토 인계.** 구현자 판단은 V1~V3 보완 구현 완료, 실창 증거 수준 3이다. AT-HD-46과 AT-JO-04 묶음 실행의 실패는 남아 있다. AT-JO-04의 묶음·단독 실행 사이 차이의 원인은 미확정이다. 중간 변경본의 전체 시험 두 실행은 최종 입력 처리 수정으로 중단했다(각 종료 143). 위 표는 최종 제품 커밋에서 새로 실행한 결과다. 이 보고서의 후속 커밋은 문서만 담는다.
