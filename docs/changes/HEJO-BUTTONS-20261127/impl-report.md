# HEJO-BUTTONS TASK-01 구현 인계

[인계서](handoff.md) 9절과 [명세](spec.md) 7판 4.2~4.4절을 적용했다. 공개 기준은 `6fdb0e052813866304eb5934bb2fa5d5fa9c4bf8`, 검토 대상은 공개 worktree `hejo-buttons-public-20261127`의 같은 이름 브랜치에 있는 `c68a9c1a2a3eadf4ebaade42ec9d2fb332667ae1`이다. 고위험 작업 중 이번 문 로직의 자체 검증은 증거 수준 2다.

## 구현한 동작

- `gate/reply_rules.py`가 기본 버튼과 라벨별 모양·결과를 정한다. `gate/buttons.py`, `gate/adapter.py`, `gate/server.py`가 원래 버튼, 답 버튼, 기록장 재생에 이 규칙을 쓴다.
- 어댑터는 질문별 잠금 안에서 답 글을 기록하고 직원에게 즉시 전달한다. 전달 뒤 기록한 표시는 복구 가능한 이력이다. 옛 답과 전달 여부를 알 수 없는 새 답을 구분한다. 취소는 답 ID를 기준으로 처리하고 직원에게 고정 문구를 보낸다.
- `gate/history.py`·`gate/history_queries.py`가 같은 기록장에서 갈래·질문별 답을 계산한다. 다른 글의 편집·삭제도 같은 스레드의 갈래와 답을 바꿀 수 있어 조회한 글의 revision에 스레드 변경을 반영한다. 질문 미리보기와 페이지 조회에만 본문·버튼 개수 한계를 적용한다.
- wire·history 안내판을 갱신했다. 기존 시험 3개 파일의 프레임 순서 단언은 AT-HB-08·12에 맞췄고 wire 해시 변경 근거는 고정 시험에 적었다.

## 자체 검증

로그 경로는 공개 worktree의 `.build/buttons/` 기준이다. 모든 문 시험은 임시 홈과 시험용 직원 명부를 사용했다.

| 검사 | 결과 | 로그 |
|---|---|---|
| AT-HB-01~16과 추가 경계 사례 | 19개 통과. 기본·숨은 의견, 원래 해결기, 재시작·전달 중단 두 시점, 경쟁 누름·이전 답 취소, 옛 답, 방 권한, 크기·커서를 검사했다. | `acceptance-final.log` |
| `bash scripts/test.sh` | 종료 1. 기준 657개 통과, 후보 676개 통과. 양쪽 모두 `test_at_htr_02_tracked_sources` 한 건 실패. 기존 HEJO-TIDY 수락 문서에서 금지 문자열을 발견했다. | `baseline.log`, `final.log`, `comparison-task01.log` |
| `scripts/scan_private.py --home <임시 홈>` | 종료 0 | `scan-final.log` |
| `python -m gate.tests.gateway_delivery` | 종료 0. 전체 스크립트가 pytest에서 끝나 별도로 실행했다. | `delivery-final.log` |
| 기존 앱 회귀 | 별도 실행한 앱 스크립트는 임시 문 연결에서 종료 1. 기준본과 같은 짧은 pytest 경로를 써서 48행부터 끝까지 다시 실행해 종료 0. 연결 시험 4개, 카드 시험 21개와 화면 흔들림 검사가 통과했다. | `app.log`, `app-tail.log` |
| 페이지 크기 | 50개 질문 알림 행 292,123바이트, 4,000자 의견이 붙은 질문 50행 59,449바이트. 774개 질문의 커서에서 중간 삭제를 반영했다. | `page-sizes.log` |
| 변이 검사 | 시험 프로세스에서만 취소 허용 시간을 6초에서 5초로 바꿨을 때 3개 검사가 실패했다. | `mutation.log` |

계획과 구현 계약의 차이는 없다. 교차 검토에서는 답 기록과 전달 표시 사이의 중단, 다른 연결이 같은 질문에 새로 답한 뒤 옛 답을 취소하는 경우, 커서 조회 중 삭제된 질문의 반환값을 확인할 수 있다. 디스코드와 앱의 새 기능, 운영 적용, 실제 사용자 관측은 후속 배정에 속한다.

## 7회차 판정에 따른 TASK-01 수정

[판정서의 수정 계획](verdict.md)과 [정정 명세](spec.md) 4.3·4.4절을 적용했다. 수정 전 공개 커밋은 `c68a9c1a2a3eadf4ebaade42ec9d2fb332667ae1`이다.

| 지적 | 수정과 관찰 |
|---|---|
| TK1-01 | 이력·기다림·누름 검사가 가장 앞의 살아 있는 목표 답을 우선한다. 해결 전 원래 버튼 질문은 일반 답이 와도 기다린다. 버튼을 닫은 뒤 목표 답을 취소하면 남아 있는 일반 답을 보여 준다. |
| TK1-02 | 누름·다시 보내기·취소의 실패 응답에 요청 ID를 실었다. 취소 삭제를 기록한 뒤 알림이 실패하면 해당 오류와 취소 확인을 차례로 보낸다. 기록 실패 때 실제 WebSocket에 요청 ID가 있는 오류 한 건만 오는지도 검사했다. |
| TK1-03 | 방 답을 기록하기 전에 수신 직원이 놓친 글을 계산한다. 수동 재전달에서는 원래 답의 기록 순번 직전까지 읽는다. 수신자 경계는 원래 글의 수신자 목록을 쓴다. |
| TK1-04·05 | 일부 질문에 답하면 남은 행을 유지하고 종을 다시 울리지 않는다. 직원 글이 편집·상태 변경으로 질문이 되거나 질문에서 빠질 때 기록 순번별로 버튼 변화를 투영한다. 문 재연결 뒤 재생한 버튼 변화가 실시간 프레임과 같은지 검사했다. |
| TK1-06 | AT-HB-06·08·12·13·14b의 방 구성원, 삭제·상태 기록 수, 같은 버튼 재누름, 원래 버튼 소멸, 답 라벨·일반 답 30자, 미리보기 버튼 라벨의 제어 문자를 검사했다. AT-HB-11c (가)~(사)와 전송·기록 실패 시험도 추가했다. |

### 원래 버튼 해결기의 반환값

Hermes 소스를 읽어 확인했다. `resolve_gateway_approval`의 0은 해결할 대기 항목이 없다는 뜻이다. `resolve_gateway_clarify`의 거짓은 이미 해결됐거나 항목이 없는 경우이고, `mark_awaiting_text`의 거짓은 항목이 없는 경우다. 슬래시 확인의 `resolve`는 요청 불일치·만료 외에도 처리기가 없거나 문자열을 반환하지 않으면 `None`을 돌려준다. 이 경우에도 그 요청은 이미 큐에서 빠져 있다. 슬래시 처리기 내부 예외는 Hermes가 오류 문자열로 바꿔 반환한다. 문은 해결기 호출에서 실제로 예외가 전파되면 이번 누름의 답 글을 지우고 버튼을 유지한다. 재전달에서 해결에 실패하면 기존 답의 `unknown`을 유지한다.

### 수정본 검증

공개 worktree `hejo-buttons-public-20261127`의 검토 커밋은 `5e3b57e85b4bafb8621c3d72bccdf7c81f2707d9`이다. 아래 로그는 해당 worktree의 `.build/buttons/`에 있다.

| 검사 | 실제 결과 | 로그 |
|---|---|---|
| 버튼 수락 시험 | 33개 통과, 종료 0 | `r7-buttons.log` |
| 전체 문·수락 시험 | 690개 통과, 종료 1. 착수 기준본과 직전 후보에 있던 `test_at_htr_02_tracked_sources`만 실패했다. | `revision7-full.log`, `revision7-comparison.log` |
| 격리 홈 개인값 검사 | 종료 0 | `revision7-private.log` |
| 게이트웨이 전달 통합 시험 | 종료 0 | `revision7-delivery.log` |
| 답 선택 함수 변이 검사 | 시험 프로세스에서만 수정 전 함수를 복원하자 AT-HB-11c의 해결·만료·예외 세 사례가 모두 실패했다. | `r7-mutation.log` |
| 앱 회귀 시험 | 전체 스크립트가 기존 pytest 실패에서 종료되어 `bash app/scripts/test.sh`를 별도로 실행했다. 짧은 임시 홈·pytest 경로에서 종료 0. | `r7-app.log` |

구현자 자체 검증은 수준 2다. 이 수정본의 계획 적합성 재판정과 디스코드·앱의 새 기능, 운영 적용은 다음 단계에 남아 있다.

## 8회차 판정에 따른 TASK-01 수정

[8회차 수정 계획](verdict.md)과 [명세](spec.md) 4.3 (2)·4.4 2b를 적용했다. 수정 전 공개 커밋은 `5e3b57e85b4bafb8621c3d72bccdf7c81f2707d9`다.

- TK2-01 — Hermes가 `hejo_buttons` 없이 원래 버튼 카드를 고치면 문이 빈 버튼 목록을 편집 레코드에 기록한다. 즉시 고침, 0.5초 지연 고침, 여러 조각으로 나뉜 카드에 같은 규칙을 적용했다. 기록장에서 글을 복원할 때 그 레코드가 이전 해결기 매핑도 지운다. 고침이 없는 고르기 카드는 일반 답 뒤에도 기다린다. 나중에 누르면 해결기가 만료를 확인하고 버튼을 지운다.
- TK2-03 — 삭제가 기록되면 취소 요청의 응답은 `retract_ack` 하나다. 상태 복구와 직원 알림은 각각 시도하고 실패하면 단계와 오류 종류만 로그에 남긴다. 삭제 후 방송 실패도 기록장의 삭제 여부로 구별한다. 삭제 자체가 실패하면 답 글이 남고 요청자는 `journal_write_failed` 하나를 받는다.
- AT-HB-12b — 시험용 문에 실제 WebSocket을 연결해 승인 카드의 즉시·지연 편집 프레임과 취소 응답 수를 검사했다. 재시작 뒤 버튼 매핑 제거, 만료된 고르기 요청의 첫 누름, 긴 카드의 마지막 조각, 삭제·방송·상태 복구·알림 각각의 실패까지 확인했다. 외부 Hermes 결정과 직원 턴은 시험 대역을 사용했다. 슬래시 처리 결과에 관한 TK2-02는 8회차 판정서에 기록한 기존 한계다.

공개 worktree `hejo-buttons-public-20261127`의 검토 커밋은 `1ecbc94d6050e7e7eea31f41e40a46e9bea2e6c2`다. 자체 검증은 수준 2이며 로그는 해당 worktree의 `.build/buttons/`에 있다.

| 검사 | 실제 결과 | 로그 |
|---|---|---|
| 버튼 수락 시험 | 41개 통과, 종료 0 | `revision8-buttons.log` |
| 전체 문·수락 시험 | 698개 통과, 종료 1. 착수 기준본과 직전 후보에서도 실패한 `test_at_htr_02_tracked_sources` 한 건이 남았다. 새 실패 0건. | `revision8-full.log`, `revision8-comparison.log` |
| 격리 홈 개인값 검사 | 종료 0 | `revision8-private.log` |
| 게이트웨이 전달 통합 시험 | 종료 0 | `revision8-delivery.log` |
| 변이 검사 | 시험 프로세스에서 두 처리 함수만 수정 전 버전으로 바꾸자 즉시·지연 고침과 삭제 후 알림·상태·방송 실패 시험 5개가 실패했다. 삭제 기록 실패 시험 1개는 통과했다. | `revision8-mutation.log` |
| 기존 앱 회귀 시험 | 전체 스크립트의 기존 pytest 실패 뒤 별도로 `bash app/scripts/test.sh`를 실행해 종료 0을 확인했다. | `r8-app.log` |

## TASK-02 디스코드 문 자체 시험

공개 브랜치 `hejo-buttons-public-20261127`의 기준은 `1ecbc94d6050e7e7eea31f41e40a46e9bea2e6c2`다. `gate/discord.py`와 새 `tests/acceptance/test_discord_buttons.py`에 미커밋 변경이 있다. 현재 파일별 SHA-256은 공개 worktree의 `.build/buttons/task02-files.sha256`에 있다.

문 이력에서 기다림 질문을 골라 마지막 본문 통에 버튼을 그리고, 답과 삭제가 기록되면 FOLLOW 경로로 그 질문을 다시 고친다. 새 수신기는 짝을 확인한 뒤 기존 누름·취소 처리기를 호출한다. 의견 모달 제출에서도 짝을 다시 확인한다. UI를 지원하지 않는 전송 환경은 기존 글 안내 경로를 사용한다.

**부분 구현.** 디스코드에서 보낸 승인과 의견이 결과 줄에 모두 `hejo에서`로 나온다. `gate/adapter.py`의 `click`은 요청 출처를 받지 않고 두 경로에 같은 방식으로 답과 임의의 클라이언트 ID를 기록한다. `click_ack`를 받을 때는 답이 이미 기록·전달된 뒤다. 제안은 공용 누름의 내부 호출 인자로 출처를 받아 답의 비공개 메타데이터에 함께 기록하는 것이다. 이 변경을 하려면 인계서 9번 TASK-02에 `gate/adapter.py`를 포함해야 한다. 다음 검토에서는 문 재시작 뒤 출처 보존과 공개 앱 요청에서 출처를 지정할 수 없는지도 확인한다.

| 검사 | 결과 | 공개 worktree의 로그 (`.build/buttons/`) |
|---|---|---|
| AT-HB-20~27 | 5 통과, 2 실패. 디스코드 승인·의견의 출처 표시가 다르다. 디스코드 취소는 답 삭제와 버튼 복귀까지 확인했다. | `task02-acceptance.log` |
| 기존 디스코드·섹션·FOLLOW | 117 통과. 기존 디스코드 시험 파일의 바이트 변경 없음. | `task02-regression.log` |
| 전체 문·수락 시험 | 703 통과, 3 실패. 착수 기준과 같은 추적 소스 검사 실패 1건과 새 출처 표시 실패 2건. | `task02-full-final.log`, `task02-comparison.log` |
| 개인값 검사·게이트웨이 전달 | 격리 홈에서 각각 종료 0 | `task02-private.log`, `task02-delivery.log` |
| 실제 SDK 오프라인 검사 | discord.py 2.7.1로 View·Modal 생성과 버튼 직렬화 통과. 실제 디스코드 서버 적용 검증은 TASK-06에 남아 있다. | `task02-sdk.log` |
| 앱 회귀 | 앱 스크립트는 pytest 임시 경로가 사라져 종료 1. 새 임시 경로로 49행부터 끝까지 재실행해 21개 시험과 후속 검사를 통과했다(종료 0). | `task02-app.log`, `task02-app-tail.log` |

### TASK-02 출처 수정과 최종 자체 시험

사용자가 공용 `click`에 내부 출처 인자를 추가하도록 승인했다. 디스코드 호출은 `source='discord'`를 넘기고, 문은 최초 답과 같은 레코드의 비공개 `_meta.undo.source`에 그 값을 쓴다. 공개 앱 요청 형식은 기존 규격을 따른다. 기록장을 다시 열고 디스코드 문을 재생성한 시험에서 FOLLOW가 질문을 `○ 승인함 · 디스코드에서`로 복원했고, 직원 전달 횟수는 한 번이었다. 앱용 프레임 검사기는 `source`를 추가한 누름 요청을 거부했다.

검토 대상은 공개 브랜치 `hejo-buttons-public-20261127`의 `8edd63ebdf3401f56f9a2f8803a16ceb42f97230`이다. `gate/adapter.py`, `gate/discord.py`, `tests/acceptance/test_discord_buttons.py` 세 경로만 커밋했다. 공개 worktree는 깨끗하다. 구현자 자체 시험을 마쳤고 실서버 웹후크 확인은 TASK-06에 남아 있다.

| 검사 | 결과 | 공개 worktree의 로그 (`.build/buttons/`) |
|---|---|---|
| 디스코드 버튼 수락 | 8 통과, 종료 0 | `task02-source-acceptance.log` |
| 전체 문·수락 시험 | 첫 실행 705 통과·2 실패. 마감 시간 제한 시험은 단독 재실행에서 통과했다. 같은 변경본으로 전체 재실행 시 706 통과·1 실패, 종료 1. 착수 기준본의 `test_at_htr_02_tracked_sources`만 남았다. | `task02-source-full.log`, `task02-source-time-budget.log`, `task02-source-full-retry.log`, `task02-source-comparison.log` |
| 임시 홈 개인값 검사·게이트웨이 전달 | 각각 종료 0. 최종 전체 스크립트는 pytest 단계에서 종료되었고, 앱 시험의 앞선 실행 결과는 위 표에 있다. | `task02-source-private.log`, `task02-source-delivery.log` |

### 10회차 판정 보충 시험

공개 브랜치에는 출처 구현 커밋 `8edd63e`가 이미 있었다. 그 위에 `147d929acb7f47a5fd0bf8970cbd614b6e5428fe`를 추가했다. 공용 누름은 내부 출처 인자를 받은 경우에만 답의 비공개 메타데이터에 기록한다. 디스코드에 표시하는 버튼 답 결과 줄도 이 값으로 출처를 정한다. 일반 대화 글은 기존 디스코드 수신 경로의 출처 판정을 유지한다.

AT-HB-22에서 실제 시험용 WebSocket으로 `origin`, `source`를 각각 붙여 보냈다. 두 요청 모두 해당 요청 ID의 `invalid_frame`을 받았다. 기록장 순번은 그대로였고 질문의 답과 직원 전달은 모두 없었다. 같은 연결에서 정상 누름을 보내자 답이 한 번 전달되고 `_meta.undo`에 `source` 키가 없었으며, 질문 글에는 ‘승인함 · hejo에서’가 표시됐다. 디스코드 출처는 기록장과 디스코드 문을 다시 연 뒤에도 복원됐다.

| 명령 | 종료 코드와 결과 | 공개 worktree의 로그 (`.build/buttons/`) |
|---|---|---|
| `pytest -q tests/acceptance/test_discord_buttons.py` | 0, 9 통과 | `task02-r10-buttons.log` |
| `bash scripts/test.sh` | 1, 707 통과. 착수 기준본과 같은 `test_at_htr_02_tracked_sources`만 실패해 pytest에서 종료 | `task02-r10-full.log`, `task02-r10-comparison.log` |
| `scripts/scan_private.py --home <임시 홈>` | 0 | `task02-r10-private.log` |
| `python -m gate.tests.gateway_delivery` | 0 | `task02-r10-delivery.log` |

세 파일을 `git commit --only`로 커밋한 뒤 공개 worktree는 깨끗했다. `github/main`에는 이 커밋이 없고 같은 이름의 원격 작업 브랜치도 없다. 실서버 웹후크 확인은 TASK-06에 남아 있다.

### 11회차 판정에 따른 TASK-02 수정

공개 브랜치 `hejo-buttons-public-20261127`의 검토 커밋은 `c39ebb5f9a8513295b87d5b065dec288d2dd6b2a`다. 기준 `147d929`에서 `gate/discord.py`와 `tests/acceptance/test_discord_buttons.py`를 수정했다.

- 메모·메모+노션은 ✎, 제작해는 ▶를 붙이고, 표에 없는 라벨은 그대로 표시한다. AT-HB-20과 AT-HB-27b에서 글자 전체와 원래 승인 버튼의 primary 스타일을 검사했다.
- 시작 맞추기는 기록장 이력의 현재 질문 투영을 읽는다. 답한 옛 질문 세 개와 기다림 질문 한 개로 시작한 시험에서 디스코드 본문 조회·고침은 기다림 질문 한 개에만 발생했다. 이전의 전체 레코드 질문 재판정을 제거했다. AT-HB-22 재시작 시험은 저장된 출처로 계산한 결과 줄과 이미 게시된 글을 대조한다.
- 실시간 답·취소 고침은 질문의 마지막 변화 시각을 기준으로 정착을 기다린다. 직원이 같은 스레드의 다른 글을 쓰고 편집하는 동안에도 승인 결과를 표시하고 취소하면 버튼 줄을 복원했다. 일반 사장 답의 결과 줄은 한 번 고쳐졌다.
- 누름이 발생한 디스코드 글·스레드와 버튼을 보내기 대응표 및 현재 질문과 대조한다. 다른 글을 가리키는 누름과 짝 교체 전 모달 제출은 안내만 하고 기록·전달하지 않았다. 답 기록 후 직원 전달 실패 때는 본인에게만 전달 확인을 못 했다는 안내와 hejo 다시 보내기 위치를 표시했다.

| 검사 | 결과 | 공개 worktree 로그 (`.build/buttons/`) |
|---|---|---|
| Hermes venv 디스코드 수락 시험 4개 파일 | 종료 0, 132 통과 | `task02-r11-discord-final.log` |
| AT-HB-27b 비교 | 기준 커밋 사본에 같은 최종 시험을 넣어 여섯 사례 모두 기존 동작에서 실패함을 확인했다(종료 1). | `task02-r11-before-final.log` |
| `bash scripts/test.sh` | 종료 1, 713 통과. 기준본과 같은 `test_at_htr_02_tracked_sources` 한 건으로 pytest 단계에서 종료했다. 새 실패 0건. | `task02-r11-full-final.log`, `task02-r11-comparison.log` |
| 임시 홈 개인값 검사·게이트웨이 전달 | 각각 종료 0 | `task02-r11-private-final.log`, `task02-r11-delivery-final.log` |

자체 시험은 격리 홈과 가짜 디스코드에서 실행했다. 실서버 웹후크 확인은 TASK-06에 남아 있다.


### TASK-03 공개 앱 0.2.11 (빌드 13)

공개 브랜치 `hejo-buttons-public-20261127`의 기준은 `c39ebb5f9a8513295b87d5b065dec288d2dd6b2a`, 자체 시험을 마친 커밋은 `f1c4160df57d577ce26bbf51742d8d4b3691f581`이다. 앱 소스·시험·버전·시험 진입점 27개 경로를 `git commit --only`로 커밋했다.

- 새 AppKit 부품 `HejoButton.swift`가 알약과 동그라미의 채움·아이콘·마우스 진입 및 이탈·남은 취소 시간을 그린다. 승인 이외의 버튼에 올렸을 때 승인의 파란 아이콘과 1px 테두리가 남는다. 대화창에서 질문 아래에 답을 들여 쓰며, 입력창에서 갈래를 골라 그 질문에 의견을 보낼 수 있다.
- 가운데 창은 질문 미리보기와 답한 질문 수를 읽는다. 펼치기와 모아서 보내기에서 필요한 페이지를 읽고 질문별 답을 반영한다. 미리보기가 없는 옛 문과 연결한 시험에서는 `asks` 요청이 0건이었다. 폭 290pt에서 다섯 줄의 22pt 동그라미가 같은 오른쪽 위치에 놓였다.
- 즉시 답한 뒤 5초 동안 해당 답을 취소할 수 있다. 연결을 잃으면 이력에서 원래 답 ID를 찾는다. 취소 도중 다른 창에서 새로 생긴 답은 자기 취소 시간을 유지한다. 전달 확인을 못 한 답은 확인창에서 다시 보내기를 골라야 재전달한다. 일괄 전송 중 한 항목이 만료된 경우에 다른 두 답은 유지됐다.
- 회귀 시험에서 옛 의견 버튼으로 대화를 여는 경로가 빠진 것을 발견해 복원했다. 최종 앱 시험에서 해당 스레드 갈래 시험과 마감·알림·카드·입력·동작 시간 회귀 시험이 통과했다.

| 검사 | 종료 코드와 결과 | 공개 worktree에서의 로그 또는 증거 |
|---|---|---|
| Hermes venv, `bash scripts/test.sh` | 1. 713 통과, 착수 기준본과 같은 `test_at_htr_02_tracked_sources` 1건 실패. 스크립트가 pytest에서 종료해 이후 단계를 각각 실행했다. | `.build/buttons/task03-last-suite.log`, `.build/buttons/task03-comparison.log` |
| `bash app/scripts/test.sh` | 0. 앱 전체 회귀·루프백 전송·설정 및 다운로드 경로 메타데이터 검사 통과 | `.build/buttons/task03-app-verified.log` |
| `python app/Tests/result_done_fixture.py app/.build/app-tests buttons` | 0. 출시 경로 검사와 버튼 수락 시험 통과. 다크·라이트 화면 2장 및 버튼 상태 20장 | `.build/buttons/task03-final-buttons.log`, `.build/buttons/snap/` |
| `bash app/scripts/build.sh` (앱 시험에서 호출) 및 서명 확인 | 0. 출시 번들 0.2.11/13, 서명 검증 통과 | `.build/buttons/task03-release.log`, `.build/buttons/task03-bundle.log` |
| `python scripts/scan_private.py --home <임시 홈>`, `python -m gate.tests.gateway_delivery` | 각각 0 | `.build/buttons/task03-last-private.log`, `.build/buttons/task03-last-delivery.log` |

공개 worktree는 커밋 뒤 깨끗했다. 같은 이름의 원격 브랜치는 조회되지 않았고 이 커밋은 `github/main`에 포함되지 않았다. 스냅숏과 시안 31 B+C 대조는 계획 담당 검토에, 실제 앱 설치와 운영 관측은 후속 단계에 남긴다.

### 13회차 판정에 따른 TASK-03 수정

공개 브랜치 `hejo-buttons-public-20261127`에서 기준 `f1c4160df57d577ce26bbf51742d8d4b3691f581` 위에 `6b03e8d17e71f0ed9470293f914a0b921f7b50b9`를 커밋했다. 바뀐 앱 소스와 시험은 14개 경로다.

- TK4-01·02. 마감 카드의 올림 전 완료 영역과 끝 글자, 올린 뒤 상태 글자와 완료 영역의 간격, 접근성 이름 ‘완료로 닫기’를 다시 검사한다. 가짜 문은 표준 모양의 발급 버튼, 모양 값이 없는 발급 버튼, 기본 4개, 결과·메모·체크리스트 질문을 보낸다. 시험은 AppKit 컨트롤과 문이 받은 프레임을 함께 본다. 여섯 질문을 써서 발급 버튼과 기본 버튼의 ID를 따로 확인하고, 가운데 창 시험에서는 다섯 질문을 기다림, 하나를 답함으로 둔다.
- TK4-03·09·10. 동그라미에는 원형 파이를, 알약에는 남은 비율만큼의 채움을 그린 뒤 글자를 그린다. 평소 테두리는 양쪽 모드에서 옅은 흰색이다. 마우스 올림 시험은 주된 버튼의 파란 테두리와 아이콘을 각각 픽셀로 확인한다. 펫 말풍선의 긴 동작 이름은 끝을 줄이고 접근성 이름은 온전히 유지한다.
- TK4-04·05·08. 입력창에 포커스가 있을 때 Esc가 갈래를 먼저 풀며, 갈래의 ✕도 같은 동작을 한다. 연결된 문에서 10초 동안 누름 확인이 없으면 해당 요청의 대기를 끝내고 이력으로 맞춘다. 시험은 같은 질문을 다시 누를 수 있음을 확인한다. 질문 본문은 한 글로 유지하고, 옛 제목·상세 분할 함수는 레거시 빌드 조건 안에만 남긴다.
- TK4-06·07. 모아서 보내기 오류는 해당 질문 줄에 표시한다. 취소 시간은 응답을 받은 앱 시각과 문의 `undo_seconds`로 정한다. 재연결 때는 인증된 이력 HTTP 응답의 `Date`로 문과 앱의 시각 차를 보정한다. HTTP 날짜는 초 단위여서 그 초의 중간값을 사용한다. 문 시계를 앱보다 10분 늦춘 시험에서 8초 응답의 절반 채움, 재연결한 기존 답의 남은 2초, 다른 창에서 만든 새 답의 남은 3초를 확인했다.

| 명령 | 종료 코드와 결과 | 공개 worktree 로그 (`.build/buttons/`) |
|---|---|---|
| `bash scripts/test.sh` | 1. 713 통과. 착수 기준본과 같은 `test_at_htr_02_tracked_sources` 한 건으로 pytest에서 종료. 새 실패 0건 | `r13-final-gate.log`, `r13-comparison.log` |
| `bash app/scripts/test.sh` | 0. 마감 카드, 알림 전송 21개, 기존 앱 회귀와 설정·다운로드 메타데이터 검사 통과 | `r13-app.log` |
| `python app/Tests/result_done_fixture.py app/.build/app-tests buttons` | 0. 최종 서명된 시험 실행 파일과 가짜 문으로 버튼 수락 시험 통과 | `r13-signed-buttons.log` |
| `bash app/scripts/build.sh` (앱 시험에서 호출), `codesign --verify --deep --strict` | 각각 0. 출시 번들 0.2.11/13 | `r13-build.log`, `r13-bundle.log` |
| `python scripts/scan_private.py --home <임시 홈>`, `python -m gate.tests.gateway_delivery` | 각각 0 | `r13-final-private.log`, `r13-final-delivery.log` |

스냅숏은 `snap/`에 25장이다. 다크·라이트 각 12장의 배경은 모든 픽셀이 불투명하며, 마우스가 떠난 뒤 두 버튼 모양 모두 평소와 픽셀이 같다. `snap/result-half-dark.png`, `snap/result-half-light.png`에서 반만 찬 알약과 글자를, `snap/pet-short-actions.png`에서 좁은 펫 말풍선의 말줄임을 확인할 수 있다. 크기·알파·해시는 `r13-snapshots.log`에 있다. 검증마다 로컬 `env.sh`가 새 임시 홈과 pytest 임시 경로를 만들었다. 앱 실설치·운영 관측은 후속 단계에 남는다.

### TASK-05 운영 문 줄 이식

설치 링크를 읽어 FOLLOW 운영 릴리스가 `9acf0567694a4bbfebb5b248fb937975624d7acd`를 가리키는지 확인한 뒤 그 커밋에서 `hejo-buttons-ops-20261127`을 만들었다. 검토 커밋은 `0047c0387a8394a3e079e6d0c0a51177b6129baa`다. 공개 기준 `6fdb0e052813866304eb5934bb2fa5d5fa9c4bf8`부터 TASK-02 끝 `c39ebb5f9a8513295b87d5b065dec288d2dd6b2a`까지의 문 코드·스키마·시험 17개 경로를 이식했다. TASK-03 앱 변경과 출시 버전은 이 커밋에 포함되지 않는다.

**공개·운영 차이.** `gate/discord.py`를 통째로 비교하면 운영 사장 이름표 한 줄만 다르며, 이 줄은 이식 전과 같다. `gate/`와 `schemas/` 전체 비교에서는 이식 전부터 25개 경로가 달랐고 이식 뒤에도 같은 25개 경로가 다르다. 여기에는 공개의 사장 프로필과 운영의 첨부 조회·참조 사진 처리도 있다. 공개 파일로 통째로 덮어쓰면 이 차이가 사라지므로 각 기준 사이의 버튼 변경을 옮겼다.

운영 어댑터의 이름표 호출 방식을 유지했고, 질문 목록의 900바이트 제한은 운영의 기존 미리보기 첫 줄에 적용했다. 운영 wire 스키마는 기존 사장 프로필 정의 차이를 유지하며 바이트 고정 시험은 이식 후 실제 SHA-256 `7e1dd23cfe1d3c4f548d1bee9d5e542a96d9d1185961c0461ca6a24ec0d453b9`를 검사한다. 새 문·디스코드 수락 시험 두 파일은 공개본과 바이트가 같다.

| 검사 | 종료 코드와 결과 | 운영 문 worktree 로그 (`.build/buttons/`) |
|---|---|---|
| 설치 기준 및 이식 범위 | 설치 링크와 기준 해시 일치. 공개 TASK-01·02의 변경 17개 경로와 운영 커밋 변경 목록 일치 | `base.txt`, `paths.txt`, `parity.log`, `before.diff`, `after.diff` |
| Hermes venv 전체 `pytest gate/tests tests/acceptance` | 기준 1 (893 통과·11 실패), 후보 1 (948 통과·12 실패). 실패 노드 대조 결과 기존 Google 관련 11건과 신규 AT-HTR-04 1건 | `baseline.log`, `candidate.log`, `comparison.log` |
| `pytest tests/acceptance/test_buttons.py tests/acceptance/test_discord_buttons.py` | 0, 56 통과 | `focused.log` |
| 운영 첨부 조회·참조 사진·wire 해시 시험 | 0, 4 통과 | `ops-compat.log` |
| `python scripts/scan_private.py --home <임시 홈>`, `python -m gate.tests.gateway_delivery` | 각각 0. 새 파일도 개인값 검사에 포함 | `private.log`, `delivery.log` |

**판정 요청.** 운영 전용 `test_at_htr_04_schema_only_removes_legacy_definitions`가 단독 재실행에서도 실패했다(종료 1, `htr04-retest.log`). 운영 시험은 마지막 합집합 항목이 `discord_layout`인지 확인하고 이를 제거한 뒤 스키마 전체가 과거 판과 정확히 같은지 비교한다. 새 규격은 `click_ack`, `retract_ack`, `redeliver`, `retract`를 추가한다. 항목 순서만 옮겨도 전체 동일성 단언은 만족할 수 없다. 공개 기준은 TASK-01 전부터 이 단언을 사용하지 않았고 해당 시험 파일은 이번 이식 목록 밖이다. 시험은 원문 그대로 두었다. `schema-audit.log`에는 옛 정의·참조 잔존 0건과, 양쪽 기준 모두 기존 사장 프로필 정의 및 선택 필드 두 개를 제외하면 공개·운영 wire 구조가 정확히 일치한다는 대조가 있다. 계획 담당이 이식 범위와 이 회귀 시험의 기대값을 정정한 뒤 재검증할 필요가 있다.

검증은 격리된 홈에서 실행했다. 운영 적용과 재시작은 TASK-06에 남아 있다.

### 15회차 판정에 따른 TASK-05 수정

운영 문 브랜치 `hejo-buttons-ops-20261127`에서 `0047c0387a8394a3e079e6d0c0a51177b6129baa` 위에 `d97e47dc37b59cef43f0fd475e829b5a03b9d19e`를 커밋했다. 변경 파일은 `tests/acceptance/test_telegram_remove.py` 하나다. AT-HTR-04는 공개판과 같이 와이어의 텔레그램 정의와 참조가 없는지 검사한다. 변경 이유를 주석에 적고 이 시험에서만 쓰던 `BASELINE`과 `LEGACY_DEFINITIONS`를 제거했다.

| 검사 | 종료 코드와 결과 | 운영 worktree 로그 (`.build/buttons/`) |
|---|---|---|
| `pytest gate/tests tests/acceptance -q -o asyncio_default_fixture_loop_scope=function -p no:cacheprovider` | 1. 949 통과·11 실패. 착수 기준본은 893 통과·11 실패이며 실패 노드 11개가 모두 일치했다. 직전 운영 후보에서 추가로 실패한 AT-HTR-04가 통과했다. | `r15-pytest.log`, `baseline.log`, `comparison.log` |
| AT-HTR-04 단독 pytest | 0, 1 통과 | `r15-htr04.log` |
| 함수 구문 트리 대조 및 임시 스키마 검사 | 0. AT-HTR-04는 공개판과 일치하고 나머지 시험·도우미 함수는 부모 커밋과 일치했다. 임시 스키마에 텔레그램 정의와 참조를 각각 되살리자 두 경우 모두 검사가 실패했다. | `r15-test-scope.log` |

제품 코드가 같은 부모 커밋에서 개인값 검사와 게이트웨이 전달 시험이 각각 종료 0이었으므로 이번에는 재실행을 생략했다. 커밋 뒤 운영 worktree는 깨끗했다. 서버 적용과 재시작은 TASK-06에 남아 있다.

## TASK-06 서버 적용 보류

①에서 직원 쪽 실행 원본 한 파일의 SHA-256이 후보의 적용 전 기준과 달라 중단했다. 설치·파일 교체·재시작 전에 멈췄고 ②~⑧은 미실행이다. 대상과 해시 대조표는 운영 저장소의 이 작업 문서 폴더에 있는 `ops-targets.md`에 기록했다. 실행 원본의 차이를 보존하는 후보를 검토한 뒤 ①부터 다시 확인해야 한다.

## 17회차 수정 · 직원 쪽 후보 재작성과 TASK-06 재착수

현재 운영 기준에 기존 후보를 cherry-pick했다. 등록 줄 18개와 실제 처리 함수 13개를 확인했다. AT-HB-42와 조직 개편 시험 128개, instagram-dm 시험 687개가 통과했다. team-kit 전체 시험은 5,533개 통과, 기존 프롬프트 예산 시험 7개 실패로 새 실패는 0개다. 공항 검사도 통과했고 시험 전후 실제 기록장에 새 스레드는 없었다.

운영 설치 링크·유휴·설정 시각·직원 쪽 실행 원본과 새 후보의 해시를 대조해 ①을 통과했다. ② 임시 사본에서 15개 적용 전 조건 복원을 확인하고 ③ 원본을 보관했다. AT-HB-40에서 사용할 인증 경로를 확인 중이며 설치·교체·재시작은 0회다. 구체적인 대상 값과 보관 위치는 운영 저장소의 이 작업 `ops-targets.md`에 기록했다.

## TASK-06 서버 적용 · AT-HB-40 정정 후

재개 직전에 유휴 상태, FOLLOW 링크, 직원 실행 원본과 보관본의 해시를 다시 확인했다. 문과 직원 쪽 파일을 함께 교체하고 플러그인 저장소 검사를 통과한 뒤 게이트웨이를 한 번 재시작했다. 재시작 뒤 문 경고·오류와 처리기 등록 오류는 0건이었고 디스코드 연결이 복구됐다.

AT-HB-40의 두 클라이언트 표본을 설치본 코드와 월별 기록장 사본으로 만든 임시 문에서 실행했다. 첫 시험 도구가 검색 경로의 첫 항목을 검사해 요청 전에 중단됐고, 실제로 처음 발견되는 gate와 로드된 모듈의 원본을 확인하도록 검사식을 고쳤다. 두 표본 모두 welcome·messages·notices를 받았고, 두 연결에서 새 asks 조회도 성공했다. 응답은 설치본 wire·history 스키마를 통과했고 임시 홈은 삭제했다.

운영 저장소 수집·공항 검사 뒤 직원 미러 15개와 중단 이력을 포함한 운영 기록만 커밋했다. 대상, 전후 해시, 실서버 연결 수는 운영 저장소의 이 작업 `ops-targets.md`에 있다. 사장 앱 재접속과 새 앱 실물은 AT-HB-41에 남아 있다.
