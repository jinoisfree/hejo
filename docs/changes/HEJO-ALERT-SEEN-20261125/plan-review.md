# HEJO-ALERT-SEEN 계획 검증 기록

## 1회차 (2026-11-25)

- 대상: 계획 1판(커밋 `8d3c0fb`), planHash `05c30afd493b3eb7bdc49cfde021439a7874c1db7eaa7092b8cc1d1545b17af9`
- 판정: BLOCKED (차단 3건)
- 처리 결과: 3건 모두 수용 → 계획 2판(spec 2판, design 2판, 수락 시험 2판, tasks·handoff 갱신)

| ID | 심각도 | 지적 | 확인 근거(공개판 `c22e677`) | 처리 | 반영 위치 |
|---|---|---|---|---|---|
| F1 | 차단 | AT-AS-02·05는 지금도 통과하는 경로인데 handoff 7절이 "착수 커밋에서 실패" 대상으로 묶었다. 보존 시험과 재현 시험을 나누고, 새 시험을 제품 수정 전에 기준본에서 돌리는 순서를 정해야 한다 | [확인] `ConversationView.swift` `chooseThread`(455행)는 이미 `select` 뒤 `markAlertSeen`을 부르므로 채팅 클릭(AT-AS-02)과 3건 중 1건만 빠짐(AT-AS-05)은 기준본에서 통과한다. 기준본에서 실패해야 하는 것은 `writeReply`(595행, AT-AS-04), 정적 단일 입구 검사(AT-AS-08), 문 미리보기 멘션 사례(AT-AS-09)다 | **수용.** 1판 7절이 틀렸다 | 수락 시험 2판: "기준본 기대" 열(보존/재현)과 판정 규칙(기대와 다르면 제품을 고치지 말고 멈춤). handoff 7절: 보존·재현 목록. handoff 9절 2: 시험만 먼저 코드화해 착수 커밋 위에서 실행하고 `baseline.log`와 시험 전용 첫 커밋을 남긴 뒤 제품 수정 |
| F2 | 차단 | 스레드 읽음(`thread`)과 알림 확인(`notice`)을 구분하지 않아 409 시험(AT-AS-07)의 "허브 상태 변화 없음"이 정상인 `thread` 갱신을 실패로 보거나 부분 실패를 놓친다 | [확인] `ConversationModel.select`(911행)가 창이 보일 때 `markThreadRead` → `readIntent("thread")`(883행)를 먼저 걸고, 이어서 `markAlertSeen`이 `readIntent("notice")`를 건다. 조정자는 둘을 따로 `read_plan`으로 보내고 계획마다 한 번에 적용한다(`HistoryCoordinator.readPlan`, 부분 쪽 쓰기 없음). 문의 `notice` 계획은 `thread:`와 `bell:`을 함께 만든다(`history_queries.py` 305·307행). 대역 문에는 action별 가로채기 선례가 있다(`gate/tests/history_transport_app.py`, `document.get('action')`) | **수용.** | spec 2판 AC-07a(`notice`만 거절: `thread:`는 써질 수 있음·`bell:` 없음·카드 남음), AC-07b(전부 거절: 둘 다 변화 없음), AC-07c(정상 복귀 뒤 재선택으로 빠짐). design 2.1 실패 항목에 요청 순서·독립성 근거. 수락 시험 AT-AS-07a~c(action별 관측) |
| F3 | 차단 | "커밋 되돌림으로 충분"이라는 롤백 근거가 틀렸다. 이미 회원 상태에 쓴 읽음 값은 코드 되돌림으로 돌아오지 않는다 | [확인] `notice` 계획은 허브 회원 상태에 `bell:`·`thread:`를 쓴다(305·307행). 회원 상태는 허브가 보존하고 기기 간에 퍼진다(ARCHITECTURE 허브 행). 알림 판정은 직원 첫 글에서 24시간 안일 때만 울린다(`history_queries.py` `summary`의 `begin + 86400`) | **수용.** | design 5절: 되돌림이 복구하는 것(앞으로의 동작, 저장 안 되는 제목)과 못 하는 것(이미 쓴 `bell:`·`thread:`), 영향(그 스레드의 알림 표시만, 최대 24시간, 질문 카드는 대상 아님, 대화 원본 손실 없음), 처리(손 복구 없음, 실데이터 수정은 별도 승인). spec 칸 표 수명 칸·5절, tasks 사전 검토 줄, handoff 6절 |

- 반박·보류: 없음.
- 위험도: 일반 유지. 저장 키 종류·계약 변화가 없고, 되돌릴 수 없는 영향은 사장이 직접 고른 스레드의 알림 표시(최대 24시간)로 한정된다(design 5절).
