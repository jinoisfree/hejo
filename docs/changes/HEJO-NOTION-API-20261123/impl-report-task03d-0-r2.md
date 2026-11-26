# TASK-03D-0-R2 실패 계약 delta 재검토

작업 ID: `c704553b-ab4e-4c71-876b-4d77941de218`

## 판정·착수 조건

**R1-01과 R1-02는 설계·수락 명세 차원에서 해소됐다. 이번에 배정된 실패 계약 사전 재검토 조건은 충족한다.** 잔존 차단 지적이나 새 설계 보완 요청은 없다. 계획 담당이 기존 사용자 승인 범위 안에서 TASK-03D-1을 별도 확정·배정할 수 있다. 이 보고가 자동 구현 착수나 운영 적용을 허가하지는 않는다.

검토 원본은 [현재 인계](handoff.md)의 TASK-03D-0-R2, [현재 판정](verdict.md), [design](design.md)의 v2.2:116 이후와 [수락 명세](../../../tests/acceptance/HEJO-NOTION-API.md)의 v2.2 oracle다. [R1 보고](impl-report-task03d-0-r1.md)의 두 실패 계약 delta만 재검토했다. D0-01/02/04 및 나머지 기존 해소 항목은 재심사하지 않았다.

현재 코드는 아직 후보 구현 전 상태다. 따라서 아래 해소는 계획의 책임·실패 의미·관측 가능성에 대한 판정이며, 제품 결함 수정·수락 시험 실행·실제 연결 성공 판정이 아니다. 이전 v1 구현 참여자인 이 대화의 사전 검토를 전체 고위험 작업의 최종 독립 검토로 승격하지 않는다.

## 실제 변경본 확인과 증거

- 지정 worktree 브랜치 `role-workflow/19-c704553b`, HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`. diff/status 출력 없음.
- R1 기준 코드·시험 26파일의 실제 설치 해시가 모두 같다. gate/연결 UI 소비자 4파일의 해시를 추가 기록했다. 설치된 기존 여섯 후보와 제목 delta를 다시 적용하지 않았다.
- R1 산출물 해시 11개와 기존 probe 종료 0 기록을 대조했다. 같은 probe를 다시 실행하지 않았다. archive 13+3파일도 기존 해시와 같다. [evidence-audit.json](logs/task03d-0-r2/evidence-audit.json).
- 기존 AST 탐색은 R1과 같은 제한을 가진 증거로만 재사용했다. 이번 변경분은 명세와 오류 소비자 대조로 판단 가능해 새 가짜 탐색이나 제품 시험을 만들지 않았다. 새 mutation·네트워크 호출·등록 host 실행 증거는 없다.

## R1-01 — 해소

**관련 AC:** REQ/AC-HNA-09, AT-HNA-09 쓰기·v2.2 실패 주입 oracle. **보낼 곳:** 계획 담당, 설계 처분 수락. 잔존 차단 없음.

v2.2는 기존 journal/pending/inverse/receipt를 상태 원본으로 지정하고, 새 일반 읽기 오류/출력 한계가 기존 쓰기 의미를 덮지 못하게 했다. 성공 mutation payload에 읽기 목록 정책을 무조건 추가하지 않으면서, 그 뒤 발생하는 GET·capture·출력 실패를 명시했다. 앞선 실패 시나리오와 실제 소비자를 다음과 같이 대조했다.

| 경계·기존 코드 근거 | v2.2의 해소 내용과 수락 관측 |
|---|---|
| mutation 전 거부: `api.before_mutation`, `change:1644~1651`, raw `operations.handle:535~555` | 실제 fake mutation 0일 때만 zero-write. 준비 기록과 A/선택 범위를 보존하며 실행된 성공을 만들지 않음 |
| 전송 후 응답 미확정: `api._request:219~221`, `change:1680~1689`, `operations:555~563` | unknown/pending 보존, zero-write·안전 재시도·자동 재전송 금지. 가짜 전송은 1회라는 외부 oracle와 공개 반영 미확정을 구분 |
| 확인된 고수준 쓰기 뒤 verification: `api.verification:1373~1399`, `change:1690~1704`, `notion_undo.complete:50~57` | 기존 ok=true의 반영 의미를 유지하면서 verification.error/미검증과 complete/app_ready=false를 요구. 기존 ok/verification 의미를 통일하려고 변경하지 않음 |
| capture 실패: `notion_undo.capture:43~47`, `change:1728~1749` | 확보한 inverse/pending을 청소하지 않고 복구 준비 미완료를 명시. 단순 pre-write failed 또는 zero-write로 바꾸지 않음. app_ready/새 UI undo 준비 완료를 과장하지 않음 |
| raw 후속 GET/capture: `operations.complete_inverse:485~503`, `handle:562~587` | 기존 result/journal/rollback key를 보존하며 ok=false/status=unknown/write_performed=true를 유지. 검증되지 않은 rollback_available은 false. 정상 raw data 포장도 그대로 |
| 최종 인코딩 초과 | 쓰기 결과를 자료 없는 일반 읽기 오류로 버리지 않고, 허용된 고정 필드의 작은 상태 요약으로 반환. 기록 저장 뒤 출력 예외가 pending 정리로 역전파되지 않도록 명시. 전송 1회·재전송 0·기록 불변·금지 자료 부재를 최종 출력에서 관측 |
| batch: `change:1660~1663,1733~1752` | 이전 성공/현재 미확정 또는 검증 미완료/후속 미실행을 구분하고 이후 mutation을 중단. 고수준 개별 ok를 보존하더라도 현재 `halted = result.ok != true`만 그대로 두면 검증 오류 뒤 다음 작업을 실행할 수 있음을 수락 oracle가 검출함 |

`tests/test_notion.py`의 기존 검증 미확정/불일치 회귀와 `tests/test_notion_api.py`의 raw readback 실패·unknown 회귀를 읽어 의미를 대조했다. `test_notion_approval_boundaries.py`의 전송 후 zero-write 금지·pending 기록 경계도 동일한 방향이다. 이 시험들은 재실행하지 않았다.

정상 쓰기/검증/undo의 양성과 외부 편집 후 undo 거부가 명세에 함께 있어 “모든 쓰기를 막아 mutation0만 만족”하는 거짓 통과를 막는다. verification/capture의 실제 존재 경로를 따라 실패를 주입해야 한다. 예를 들어 현재 capture는 create/append에 후속 읽기가 있고 update에는 같은 capture 읽기가 없다. 없는 경계를 강제로 요구하는 시험으로 거짓 실패를 만들 필요는 없다.

안전 요약은 페이지 ID·제목·속성·본문·서버 원문 없이 반영/미확정·검증·실제 확보한 복구 단서를 보존할 수 있다. 새 상태 장부나 자동 rollback이 필요하지 않다. 초과 예산은 같은 호출 안에서 갱신하지 않고, 별도 사용자 호출의 후속 확인과 구분한다. R1-01의 실패 계약과 독립 oracle가 구체화돼 처분을 수락한다.

## R1-02 — 해소

**관련 AC:** REQ/AC-HNA-07/09, AT-HNA-07 오류·AT-HNA-09 응답·v2.2 HTTP/로컬 오류 oracle. **보낼 곳:** 계획 담당, 설계 처분 수락. 잔존 차단 없음.

| 실제 오류 소비자 | v2.2의 해소 내용과 실패 시나리오 관측 |
|---|---|
| 정상 JSON과 별도인 `api._request:210~218` HTTPError 분기 | 오류 body를 읽지 않고 폐기하거나 한도 안에서만 읽음. 정책 판정 여부와 무관하게 서버 message를 공개 예외·로그에 복사하지 않음. 2022/raw2026의 HTTP403/404/5xx private 표식 fixture를 정상 JSON과 따로 검사 |
| HTTP 상태/unknown | status와 허용된 일반 코드만 남기되 기존 전송/unknown 의미는 유지. 현재 `code >= 500` 또는 `408`의 unknown 분류를 message 제거 때문에 잃지 않아야 함. mutation 오류도 비노출 처리하되 성공 mutation payload를 읽기 목록 검사 대상으로 바꾸지 않음 |
| 과대 오류 body·비정상 JSON·publication/정책 처리 실패 | 유한 처리 후 일반 오류. 정상 빈 결과·성공·cursor로 대체하지 않음. 입력 정책을 검사하지 못한 상태를 공개 허용으로 바꾸지 않음. 예외 문자열도 허용 코드처럼 통과시키지 않음 |
| `app_connect.scopes:682~687`, 외곽 예외 변환:762~769 | 알려진 private 거부는 기존 PERMISSION_REQUIRED+고정 안내, 정책 DB/파싱 오류는 CONNECTIONS_READ_FAILED. 인증/네트워크는 기존 안전 분류. 실제 저장값·A/공유 슬롯 보존, SCOPE_EMPTY/부분 목록 저장 금지 |
| gate/UI 소비자 | `gate/connection_manager.py:278~294`의 공개 응답 소비와 `ConnectionsWindow.swift:149~195`의 next.kind/사용자 제출 경로를 대조. reason 매핑을 OS 권한 동작·자동 재시작으로 바꾸지 않음. 최종 reason/고정 안내·원문 비노출을 관측하도록 명세화됨 |

현재 app_connect의 일반 예외 처리와 HTTPError 원문 첨부는 아직 기존 코드에 남아 있다. v2.2는 이 실제 소비자를 구현·시험 대상에 명시했으므로, 남은 계획 누락으로 다시 지적하지 않는다. 고정 안내를 next/input_error 등 기존 전달 칸에 싣고 사용자 동작을 자동 실행하지 않는 요구는 현재 gate/UI 계약 안에서 표현 가능하다. UI를 새로 만들거나 reason 한도를 늘리는 계획이 아니다.

R1의 가짜 HTTP 오류 표식 탐색은 source hash가 같아 재사용할 수 있다. 이번에는 후보 처리 성공으로 재분류하지 않았다. 오류 message 노출 변이와 새 오류 처리 때문에 mutation 상태를 잃는 회귀를 수락 명세가 각각 요구하므로 R1-02 처분을 수락한다.

## 설계 적합성·기대값 독립성

이번 delta의 책임 배치는 적합하다. 원격 반영 상태는 기존 change/operations·journal에, 검증/복구 준비는 기존 notion_undo에, 서버 오류 정리는 `_request`와 오류 소비자에, 연결 표시 매핑은 기존 app_connect→gate 흐름에 둔다. 새 권한 원본·별도 장부·계정 작업은 없다.

고수준 ok와 raw status/write_performed를 하나로 맞추지 않은 점이 현재 회귀 계약과 일치한다. 응답 미확정, 확인된 반영, 검증 성공을 나눴고, 출력 실패도 실제 반영 상태를 지우지 않는다. 그 결과 R1에서 지적한 거짓 성공·거짓 zero-write·기록 삭제·오류 원문 노출을 독립적으로 판정할 수 있다.

수락 oracle는 생산 helper의 반환값을 기대값으로 복사하지 않고 fake transport 횟수, journal/receipt 전후, 최종 공개 출력으로 판정한다. inverse/pending 삭제·app_ready 강제 true·후속 실패 zero-write·오류 message 노출·일반 읽기 오류로 덮는 변이를 각각 검출하도록 명시했다. 아직 시험 코드는 없으므로 독립 oracle가 실제로 구현됐다는 판정은 후속 후보 검토에 남는다.

## 실행 기록·남은 범위

| 명령 | 실제 종료·결과 |
|---|---|
| `python3 -B TASK-03D-0-R2 evidence audit (inline)` | 0. 설치 코드/시험26파일·이전 산출물 해시11개 일치, archive13+3 보존, gate/UI4파일 기준 기록. [로그](logs/task03d-0-r2/evidence-audit.json) |
| 지정 worktree `git diff --exit-code`, `git status --porcelain`, `git rev-parse HEAD` | 각각 0. diff/status 출력 없음, 지정 HEAD 일치. 위 로그의 git 배열 |

최종 보고서 구문/로컬 링크·개인값 패턴 및 기존 코드/산출물 보존 대조는 `logs/task03d-0-r2/final-check.json`에 기록한다. 이는 문서/증거 검사이며 제품 시험 실행이 아니다.

이번 사전 검토의 잔존 차단은 없다. 계획 담당의 공식 판정·TASK-03D-1 별도 배정, 후보 구현과 AT-HNA-07~09 실행·교차 검증, 전체 작업의 최종 독립 검토, 사용자 실제 연결/읽기와 AT-HNA-06/10, 후속 적용·Git 반영은 남아 있다. 이 남은 실행 증거를 이번 설계 검토의 미해소 지적으로 바꾸거나 이미 달성했다고 보고하지 않는다.

공식 보고와 새 로그 외 제품·수락 시험·설계·verdict 원본은 수정하지 않았다. 기존 probe/전체 시험, 운영 쓰기·실계정·비밀 조회·재시작·sync·커밋·푸시 및 TASK-03D-1은 실행하지 않았다.
