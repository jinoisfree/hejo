# HEJO-HISTORY-OPS — 0.2.8 빈 화면: 운영 문에 기록 전송 이식, 문 업데이트 안내

상태: 승인(사장, 2026-11-25). 작업 유형: 버그 수정 + 운영판 이식. 위험도: 고위험(운영에 들어갈 문 코드, 기록장 조회 경로 = 데이터 무결성·권한 경계).

## 사장 결정(2026-11-25)
- 방향: "gate 이식 + 안내" — 기록 전송(HISTORY) 문을 운영판에 이식해 서버 문을 갱신하고, 앱은 문이 낡았을 때 빈 화면 대신 안내를 보인다(0.2.9).
- 임시 조치: 없음(두 Mac의 0.2.8을 그대로 둔다).
- 순서: 이 작업이 먼저. HEJO-DISCORD TASK-03a(운영판 디스코드 이식)는 이 작업의 운영판 커밋 위로 기준을 옮긴다.

## 관측 [확인]
| 항목 | 근거 |
|---|---|
| 서버 Mac의 hejo 0.2.8도 맥북과 같이 대화 칸이 비고 서랍에 "대화 알림을 갱신 중이에요."가 남음 | 서버 화면 캡처 2026-11-25 18:16 |
| 0.2.8 앱은 연결 전에 `GET /v1/history/capabilities`를 부르고 404면 `updateRequired`로 멈춘다(구 문 자동 대체 금지 — 설계대로) | `570c611` `app/Sources/HistoryHTTP.swift:43-49`, `GateClient.swift:163`, 기록 작업 protocol.md 9·13행 |
| 운영 문(`127.0.0.1:47820`)은 그 경로에 404 | `curl` 2026-11-25 |
| 운영 문 = 공용 릴리스 `632d090`(운영판, 브랜치 `role-workflow/google-disconnect-c20a9994`)에 기록 전송 코드가 없다. 기록 전송은 공개 main `5958959`에만 있다 | `~/.hermes/plugins/hejo` 링크 → `.../632d0907d0dd-…-round21/hejo/gate`, `RELEASE`, `git grep` |
| 앱의 섬(상단 알림)은 `revoked·wrongCode·storageError·tooLarge`만 문제로 보이고 `updateRequired`는 빠져 있다. 서랍은 `historyUpdating`이면 "갱신 중"을 계속 보인다 | `570c611` `IslandModel.swift:137`, `TodoDrawerModel.swift:40,111` |
| 공개 0.2.8 문은 `regex` 꾸러미를 요구하는데 서버 Hermes 실행 환경에는 없다. 그 환경에서 `gate.check_requirements()`는 False, `import gate.server`는 `ModuleNotFoundError`. 쓰는 곳은 표시 문자(grapheme) 분리 2곳뿐 | 실행 확인 2026-11-25, `gate/history_search.py:39`, `gate/history_queries.py:24` |
| Hermes는 플러그인 `requirements.txt`를 설치하지 않으며, Hermes 갱신마다 실행 환경 경로가 바뀐다 | `gateway/config_env.py:412-424`(check_fn은 수동 검사), 메모 기록 |
| `632d090`과 `5958959`의 문 쪽(gate·schemas)은 `27e0e95` 기준 3자 병합에서 충돌 없음. 허브(hub·config)는 두 줄이 같다 | `git merge-tree --merge-base=27e0e95`, `git diff --stat` |

## GAP-HO-01
기대: 0.2.8 앱이 운영 문과 대화한다. 실제: 운영 문이 기록 전송을 모르고, 앱은 안내 없이 빈 화면. 영향: 서버·맥북 모두 대화 불가. 공개 사용자도 문을 갱신하면 `regex` 때문에 문 자체가 뜨지 않을 수 있다. 결정: 위 사장 결정.

## 칸·원본·쓰기 주체·수명
| 다루는 것 | 칸 | 원본 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 기록 전송 문 코드(운영판) | 문 | 운영판 브랜치의 `gate/`·`schemas/` | 구현 담당(커밋) | 영구 |
| 표시 문자 분리 | 문 | `gate/history_search.py`의 분리 함수 하나(조회 쪽은 그것을 씀) | 구현 담당 | 영구 |
| 문 업데이트 안내 | 관제 화면 | `IslandModel`·`TodoDrawerModel`(`GateClient.status`를 읽기만) | 구현 담당 | 영구 |
| 운영 설치 | 배포 | 공용 릴리스 폴더·플러그인 링크 | TASK-03 인계로만 | 영구 |

새 칸·두 번째 원본 없음.

## 요구와 수락 기준
| 요구 | 수락 기준 |
|---|---|
| REQ-HO-01 운영판 이식 | AC-01: 운영판 `632d090` 위 커밋 C1의 `632d090` 대비 차이는 `5958959`의 `gate/`·`schemas/`·`tests/acceptance/test_slack_move_gate.py` 변경과 줄 단위로 같다(그 밖의 경로 무변경). 운영판 기능(텔레그램 댓글, Google 호환 설치)은 그대로다. |
| REQ-HO-02 의존성 제거 | AC-02: 커밋 C2 뒤 `gate/`는 `regex`를 import하지 않고 `check_requirements`·`requirements.txt`·README에 `regex`가 없다. 표시 문자 분리는 macOS 기본 ICU(`/usr/lib/libicucore.A.dylib`, ctypes)의 글자 경계 반복자(`ubrk_open` UBRK_CHARACTER)로 한다(3판, D-03 — CoreFoundation 합성 문자 범위는 Swift와 달라 기각). ICU나 CoreFoundation 중 하나라도 쓸 수 없으면 기존 계약대로 capabilities 503(조용한 대체 없음). |
| | AC-03: 고정 문자열 묶음(결합 문자, 한글 자모 조합, 국기, 피부색·ZWJ 이모지 가족, 키캡, 데바나가리 결합, CRLF, 빈 문자열 + 3판 추가: 계획 담당 조사 묶음 24개 전부 — 제어문자+결합, 태국어 SpacingMark, Prepend, 일반 글자 사이 ZWJ, 홀수 국기 문자, 단독 피부색·ZWJ, 말라얄람·인도 결합, 아랍 결합 부호 등)에서 문의 분리 개수·앞 N개 자르기 결과가 같은 Mac에서 컴파일한 Swift `String`의 `count`·`prefix(N)`와 모두 같다. |
| | AC-04: `regex`가 없는 실제 Hermes 실행 환경 Python에서 `gate.check_requirements()`가 True이고 `import gate.server`가 성공한다. 같은 Hermes 시험 환경으로 `gate/tests`·`tests/acceptance` 전체가 운영판 기준 대비 새 실패 없이 통과한다. |
| REQ-HO-03 앱 안내 | AC-05: `GateClient.status == .updateRequired`이면 섬에 문제 활동으로 `status.text`("문을 업데이트해야 대화 기록을 열 수 있어요")가 빨간 톤으로 보이고 다시 연결 동작은 붙지 않는다. 서랍 경고는 그 상태에서 "갱신 중" 대신 같은 문장을 보인다. 다른 상태의 기존 표시는 바뀌지 않는다. |
| REQ-HO-04 공개 줄 | AC-06: 공개 main 위 커밋에 C2와 같은 문 변경과 AC-05 앱 변경이 있고, 공개 시험·빌드·개인값 검사가 기준(`570c611`) 대비 새 실패가 없다. 버전 올림·게시는 이 작업에 없다(TASK-04). |
| REQ-HO-05 서버 적용 | AC-07(TASK-03, 별도 인계): 운영판 C2로 새 불변 공용 릴리스를 만들고 운영 링크를 옮긴 뒤 게이트웨이 재시작, capabilities 200·`history-v1`, 서버 hejo 0.2.8에 대화가 보임(사장 실물 확인), 맥북도 같음. 되돌리기: 링크를 round21로 되돌리고 재시작. |

## 범위 밖
Hermes 본체·실행 환경에 꾸러미 설치, 디스코드 이식(HEJO-DISCORD 03a), 공개·운영·개발 세 줄 합치기, 0.2.7로 되돌리기, 실제 Slack·고객 메시지.
