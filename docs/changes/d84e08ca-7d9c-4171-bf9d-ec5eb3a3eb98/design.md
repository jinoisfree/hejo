# HEJO-HISTORY 설계 v3

상태: TASK-02 목표 계약 확정 제안, 계획 검증·승인 대기. 적용 기준은 `55fb8a56ebbd30752d19aa8160d852d498be58f3`. 제품은 미구현이다. 요구 [spec](spec.md), wire 결정 [protocol](protocol.md), 시험 [수락 기준](../../../tests/acceptance/HEJO-HISTORY.md).

## 칸·원본·쓰기 주체·수명

| 자료 | 칸·원본 | 쓰기 주체·수명 |
|---|---|---|
| 대화 | 공용 창고 기록장, 기존 형식 | 문 단독, 영구 |
| 조회 projection·cursor·context | 문 런타임 메모리, 기록장/클라이언트 회원 상태로 재생성 | 문, 연결·프로세스 수명 |
| 읽음·종·확인·체크 | 기존 허브 회원 상태 | 기존 MemberState 경로, 회원 수명 |
| 부분 캐시 | 관제 화면의 기존 cache 칸 | LocalStore, 재생성 가능 |
| 공개 계약 | schemas | 개발, 버전 갱신 |

## 확인한 현재 흐름

1. `GateClient.connectLoop`가 LocalStore.applied를 hello.since로 보낸다. `receive(sync_done)`는 more이면 sync를 반복한다.
2. `gate/server.py:sync`와 `Journal.page`는 전역 사건을 500개씩 보낸다. UI 요청 여부와 무관하게 처음부터 끝까지 재생한다.
3. `LocalStore.init/append`는 1부터 연속 seq를 요구하고 전체 frames.jsonl을 메모리에 올린다. `ConversationModel.init`는 전부 apply한다. 최신 seq만 강제로 설정하는 수정은 복구 계약을 깨뜨린다.
4. `ConversationView.loadOlder`는 ThreadWindow 표시 수만 늘린다. ThreadWindow는 50개 단위다.
5. `ConversationModel.threads/unread/enterRoom/seedUnseenRooms`, `WorkspaceTools.notices`, `ThreadAssessment`, `HomeRoom`은 전체 messages를 사용한다. `ThreadTools.copy` 등도 부분 자료를 전체로 오인할 수 있다.
6. `Journal.message`는 편집을 접어 현재 메시지를 얻지만 매 호출 전체 기록을 순회한다. 최근 글 50개마다 전수 스캔하는 구현도 피해야 한다.

## GAP-HH-01: 성능 작업의 기준 차이

[확인] `docs/spec/current/hejo-performance.md`는 `221e84082a4230caca6b450cb3b2e0ee9d085ee8` 적용을 적지만 이 커밋은 현재 HEAD의 조상이 아니다(`git merge-base --is-ancestor` 종료 1). 해당 커밋 대비 현재 ConversationModel·Controller의 실제 코드도 다르다. 문서가 비추적 상태라는 이유로 폐기하거나 과거 성능 수치를 현재 기준으로 인용하지 않는다.

TASK-01에서 해당 작업의 최신 handoff/verdict, 실제 Git 이력·제품 tree 및 적용 관계를 대조한다. 동일 변경의 다른 커밋 여부/미통합/후속 교체를 근거로 분류한다. 기획 담당이 기준을 정할 때까지 자동 cherry-pick·merge·기존 명세 수정은 금지한다. 이 차이는 격리 기준 측정을 막지 않지만 제품 변경의 기준 확정을 막는다.

[확인, 계획 검토 R2] `git branch -a --contains 221e84082a4230caca6b450cb3b2e0ee9d085ee8`는 `role-workflow/20-60f149af`를 반환했다. 현재 `docs/spec/` 전체와 `docs/changes/60f149af-b64e-4d3a-9e8e-a1c7d4ea1045/`는 비추적이다. 따라서 현재 성능 명세는 조사할 기존 작업 자료이며 현재 HEAD에 적용된 공식 동작의 증거로 쓰지 않는다. 배정 작업 공간에서 이 파일이 없으면 기획 폴더의 원문을 읽고 파일 해시·출처를 보고한다. 별도 브랜치의 시험 결과를 현재 코드 측정으로 대체하지 않는다.

## 적용 기준 결정 — TASK-02

[확인] 검토 1·2회의 git 대조에서 Model/Controller는 성능 커밋 221e840의 부모와 동일했다. 그 커밋은 기준의 조상이 아니다. 따라서 이번 개발 기준은 검증한 55fb8a5이며 이전 성능 작업의 적용 주장·수치를 현재 코드에 옮겨 적지 않는다. GAP-HH-01의 이번 작업 기준 선택은 이 결정으로 해소한다. 다른 작업의 설치/현재 명세 자체를 폐기하거나 수정하지 않는다.

[목표] 기존 성능 작업의 동기 통지 통합·렌더 범위 재사용·직접방에서 홈 정렬 생략 의도를 보존한다. 전체 커밋 cherry-pick은 하지 않는다. 새 부분 조회에 필요한 동일 목적의 변경만 TASK-04에서 소비자 전환과 함께 구현하고 의미/무효화 시험을 다시 한다. 다른 브랜치의 CPU 개선율은 이번 합격 조건이 아니다.

기획 폴더의 다른 진행 작업은 adapter/telegram을 수정 중이다. 그 변경을 포함해 구현 기준을 임의 바꾸지 않는다. 후속 통합·푸시 전 최신 기준 HEAD/원격 추적 tip 포함 검사가 필요하며 앞서 있으면 배정 worktree에서 merge 후 충돌 판단·전체 재검증한다. rebase/force나 개발·공개 이력의 임의 혼합은 금지한다.

## 책임 및 기존 경로 처분

| 기존 경로 | 처분·전환·종료 조건 |
|---|---|
| 기록장 쓰기/복구·첨부 권한·adapter/rooms/local/telegram 내부 조회 | 유지. projection은 commit 뒤 갱신하며 원본 형식을 바꾸지 않음 |
| GateClient hello/sync_done 자동 replay | 새 앱에서 제한 조회+live로 교체. 구 앱 연결만 서버 legacy 유지, 한 연결에서 병행 금지 |
| LocalStore의 전체 jsonl 재생·Model 전체 배열 | 새 앱에서는 제거하고 부분 cache로 교체. v1 파일은 롤백용 보존만 하고 읽어 모델에 넣지 않음 |
| unread/assessment/notices/search·읽음 계획 | 서버 projection으로 통합. 소비자 표 전부 전환 후 앱의 전체 배열 계산 경로 제거; 구 서버 fallback 금지 |
| ThreadWindow/loadOlder | Controller 페이지 요청 상태로 통합. 목록/본문 각각 cursor·anchor·cancel 관리 |
| 회원 상태·초안·pending echo·UI 서식 | 기존 소유자 유지. 서버 read_plan을 기존 MemberState.set 경로로만 적용 |
| 파일 접근·reminder·링크·ACK | resolve/receipt의 명시 상태로 교체. 캐시 부재를 삭제/전송 실패로 판정하는 분기 제거 |
| 렌더 통지/파생 값 재사용 | TASK-04의 제한 데이터와 최종 상태 통지에 통합, 기존 성능 의도 회귀 시험 |

소비자 누락 점검 원본은 [impl-report 소비자 표](impl-report.md#소비자대체-조회-대응)이며 각 행을 TASK-04 보고에서 변경 함수·시험과 연결한다. 새로운 서버 검색과 앱 전체 검색을 동시 실행하여 결과를 합치는 우회는 없다. 앱의 호환 코드 제거는 TASK-04 완료 조건이다. 서버 legacy 제거는 별도 구 앱 지원 종료 결정 전 수행하지 않으며 서버는 한 원본에서 연결 모드만 나눈다.

## 캐시 이관·복구·롤백

새 캐시는 기존 cache 안 `history-v1/` 세대이며 namespace는 기존 서버 정규화 식별+인증 주체·기기 경계로 분리한다. 토큰 평문은 키나 manifest에 넣지 않는다. LocalSettings.applied는 legacy 전용으로 남기고 H를 기록하지 않는다. 새 manifest의 schema/server/session/through와 페이지별 revision은 별개다.

v1 캐시는 읽거나 변환하지 않고 보존한다. 첫 bootstrap의 페이지와 manifest를 임시 세대에 쓰고 검증·fsync 후 원자 rename으로 활성화한다. 실패하면 이전 세대/초안/회원 상태/키체인은 그대로다. 재시작은 항상 새 session으로 최신 bootstrap하며 저장 cursor로 오프라인 사건 전체 replay를 요구하지 않는다. 캐시를 먼저 보여주면 오프라인/갱신 중 표시를 유지하며 집계를 0으로 확정하지 않는다.

본문 캐시는 LRU로 최대 32MiB(512KiB 페이지 64개 예산), 메모리는 화면 주변 10페이지(최대 500개 메시지)로 제한한다. 화면 밖 eviction은 삭제 사건이 아니며 다시 스크롤하면 재조회한다. 현재 표시/편집/선택 anchor는 교체까지 pin하고 pending/초안은 별도 기존 저장 경로로 보존한다. 대형 본문 조각은 임시 스트림으로 처리하며 크기 초과 본문은 일반 캐시에 넣지 않는다. 렌더 때문에 불가피한 단일 표시 본문 크기는 별도로 계측하여 숨기지 않는다. 캐시 쓰기는 응답/배치 단위이고 메시지마다 전체 cache 재작성은 금지한다.

서버/회원 전환·로그아웃 시 in-flight·context·메모리를 폐기하고 namespace를 분리한다. 캐시 손상 시 손상된 파생 세대만 격리·재조회한다. 운영 원본/구 cache/초안을 자동 삭제하지 않는다. 앱 롤백은 이전 바이너리+보존된 v1 cache로, 문 롤백은 기존 원본 형식 그대로 이전 바이너리로 한다. 구 앱은 그 이후 기록을 원래 replay로 따라잡을 수 있다. 신 앱+구 문은 업데이트 필요 상태이며 자동 전량 수신은 없다. 실제 설치/재시작은 후속 별도 인계까지 금지다.

## 대안·위험

전량 수신의 배치 저장만 개선하면 기록량 비례 전송이 남는다. 월별 묶음도 한 달/한 스레드가 큰 경우 상한이 없어 기각했다. 채택은 서버 현재 projection+페이지+연속 live이며 저장 권위는 늘지 않는다. 회원 상태를 서버에 영구 복제하는 대안은 허브와 두 원본이 되어 기각한다.

고위험: 캐시·동시성·인증·읽음 의미 변경 경로. 작은 독립 의미 비교와 인증 음성 시험을 먼저 통과시키고 서버→앱 순서로 검토한다. 제품 성능·맥북·운영 설치·원격 반영은 별도 후속 게이트다. SwiftUI 예외: 없음.
