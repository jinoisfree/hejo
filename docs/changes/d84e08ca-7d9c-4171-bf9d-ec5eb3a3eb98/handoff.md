## 체크포인트 48 — 공개 기능 보존 통합 및 화면 승인 대기

개발 커밋 `8691c962d93d3dc72b024aeafb6e102567494d04`, 공개 후보 `59589595bf769badfc7928ab1203f0b915cd3710`. 공개 부모 `27e0e95fab5de0294ae925c188bb50f5ba361411`, 공통 tree `e21d430a1b712f20c3de026ed6a77c1662c1ffad`. 배정 브랜치가 로컬 main을 포함한다. 이전 후보의 삭제 경로 122개를 복원했다. 공개 부모 대비 파일 삭제는 0개다. 기존 개발 문서와 창 전환 변경도 후보에 포함된다.

펫 배치와 드래그를 공개 기준으로 복원하고 창 전환 시계와 연결했다. 호환 replay에서 수신 프레임의 화면 알림을 묶고 제품 history는 서버 집계를 사용한다. 자유 입력 답변 뒤 담당자의 스트리밍이 끝나면 서버에서도 완료로 판정한다. 서버·수락 시험 463개, 앱 전송·계약 37개와 AppKit 5개 묶음을 자체 점검했다. [검증](evidence/push-preflight/snapshot-48-checks.log) · [공개 부모 대비 변경](evidence/push-preflight/public-candidate-48.tsv). 부하 재측정·운영 설치·독립 검증은 미실행이며 실제 속도 개선 폭은 미확인이다. 원격 쓰기 없이 명시적 스냅샷 화면 승인 대기.

## 체크포인트 47 — 공개 스냅샷 검토

사용자가 이 작업의 공개 스냅샷 방식을 선택했다. 로컬 main `0748f3d15cf52e0d72429360e4b19535c995c11a`을 포함한 개발 HEAD는 `9d9dcc1810fd2c13d1be300a5ee93296b0034d3b`이다. 성능 계약 문서의 서버 집계와 창 전환 절을 모두 보존했다. 로컬 공개 후보 `aabfb5209defc8a169dc0b645b2338e9f1b792a7`의 단일 부모는 실제 github/main `27e0e95fab5de0294ae925c188bb50f5ba361411`이며 개발/공개 tree는 `42a6d3f77e762e908315ca213211d1c43ac528a0`으로 일치한다.

253개 변경 중 122개 삭제와 별도 펫 배치 동작 변경을 확인했다. 공개 범위 결정 대기이며 플러그인 푸시 대상으로 등록하지 않았다. [파일별 비교](evidence/push-preflight/public-candidate-47.tsv) · [자체 점검](evidence/push-preflight/snapshot-47-checks.log). 서버 시험의 초기 외부 의존 누락은 격리 환경에 기존 PyYAML과 시험용 registry 경로를 연결해 해소했다. 부하·설치·푸시 미실행.

## 체크포인트 46 — 공개 대상 비교

최신 로컬 main 문서 변경을 통합한 개발 HEAD는 `22646e63a9c70552c7ebab85f9f48e28e0f6edf4`다. 직전 검증본과의 차이는 HEJO-SMOOTH2 문서 5개다. 서버·수락 및 앱 전송·계약 검사는 모두 종료 0이다. [서버 시험 요약](evidence/push-preflight/python-summary.log) · [앱 시험](evidence/push-preflight/app.log).

실제 github/main은 `27e0e95fab5de0294ae925c188bb50f5ba361411`이다. 개발 tree로 교체하면 공개 브랜치의 122개 경로가 삭제된다. 공개 재접속·펫 위치 시험 등이 포함되어 공개 변경 보존 방식 확인이 필요하다. 공개 후보 생성과 원격 쓰기는 미실행이다.

## 체크포인트 45 — 개발 main 표시 최적화 통합

사용자가 서버 전체 집계를 기준으로 통합하도록 선택했다. 개발 커밋 `9db74fa4b0537c965b8a80fa82e19a68fa8ce906`에 달력 최적화까지 포함된 main `2861fcd74cfca44d0a3b72bdfee7434b7426c076`을 병합한 결과는 `694527e2ceeb378556a338deeef96e2769413799`다. 두 부모를 보존했고 배정 worktree는 clean이다.

홈 순서는 서버 threadOrder, 읽음·질문·알림·스레드 상태는 서버 context의 집계를 사용한다. 표시 계층은 로딩한 본문·날짜·달력 결과와 동기 렌더 범위의 사이드바를 재사용한다. summary/context 또는 회원 상태가 바뀌면 렌더 범위를 무효화한다. 표시 본문 캐시는 history 렌더 종료 시 표시 대상에서 빠진 항목을 제거한다. 측정 캐시는 본문을 약하게 참조한다. 입력 갱신·선택 표시·구 앱 참조 경로를 함께 통합했고 현재 표시 계약을 docs/spec/current/hejo-performance.md에 반영했다.

설계 적합성(4.2) 자체 점검: 인증된 페이지에서 실제 본문 1개/전체 unread 2개인 상태로 홈·사이드바·알림·스레드 판정을 읽어 로컬 전체 계산 0회를 확인했다. 참조 구성은 기존 HP-01~03의 계산·통지 검사를 유지한다. 제품 AppMain·참조 시험·transport·현재 계약 진단 빌드 성공. 실제 앱 경로 32개, 구 앱·캐시 계약 5개, 작은 AppKit 기능 묶음 10개 통과. 최종 Python 서버·수락 시험은 460개 통과(기존 경고 2개). [검증 기록](evidence/task04-main-integration/checks.json).

TASK-05 기획 재검토: 이전 기준 runner는 WS만 계수하고 timeout이면 단계별 기록을 반환하지 않는다. 제품의 인증 HTTP 초기 응답과 스크롤 요청을 포함하는 별도 계측이 필요하다. 기존 load.json을 보존하며, 재개 전 작은 fixture로 요청별 HTTP/WS 바이트와 head, 최초 화면·입력·스크롤 시각, 외부 감독의 중간 결과 저장 및 강제 종료 뒤 자식 정리를 검증한다. 부하 실행·운영 설치에는 별도 인계가 필요하다. 실측·맥북 관측·독립 검토·푸시가 남아 전체 판정은 부분 완료다.

---

## 체크포인트 44 — 첨부 호환 수정과 기준 브랜치 통합 판단

대상 `9db74fa4b0537c965b8a80fa82e19a68fa8ce906`. 서버 전체 회귀가 시각 없는 기존 등록 첨부의 다운로드에서 KeyError를 검출했다. 등록 확인과 다운로드는 유지하고 시각이 필요한 메타데이터 요청에는 404를 반환한다. 개별 삭제 후 접근 거절과 정리를 기존 시험에서 함께 확인했다.

격리 서버 회귀 163개, 게이트 수락 34개, 실제 앱 경로 32개, 원본 앱·캐시 계약 5개 통과. 17사건 journal의 최종 replay 프레임과 적용 head를 일치시켜 동결 관측 30개의 집계·읽음·알림·검색·정렬 비교가 통과했다. 단체방 사장 글을 포함한 서울 시각 전체 복사도 구 앱과 일치했다. context 2MiB, query 64KiB, UTF-8 검색 4096바이트와 응답 512KiB에서 경계값과 1바이트 초과를 시험했다. 응답 크기는 실제 HTTP의 결과 직렬화 직전에 고정값을 주입했다. 오류 응답 필드·fixture 원본 기록 재구성 전후 바이트도 확인했다. [검증 기록](evidence/task04-final-boundaries/checks.json).

설계 적합성(4.2)은 배정 브랜치의 제한 조회·원본 보존에 대해 자체 점검했다. 전체 판정은 부분 완료다. 개발 main `9bf18368873135c79ab0b9763da365f7ead5dd33`과의 가상 병합은 9개 파일에서 충돌했다. main은 로컬 전체 timeline에서 파생한 홈 정렬·판정·알림의 재사용을 시험하고, history 제품은 서버의 전체 집계와 제한 본문을 소비한다. 두 작업의 시험 의도가 겹치는 지점이므로 사용자 지시에 따라 실제 병합 전에 판단을 요청했다. 제안은 전체 정렬·읽음·알림의 권위는 서버에 유지하고 표시 파생값의 캐시와 무효화·입력 응답성은 통합하는 것이다. 기존 성능 시험의 기대 계산 횟수는 제품/참조 경로를 구분해 재검토한다.

부하 금지와 운영 설치 금지 유지. 맥북 재설치 성능 실측, 독립 최종 검토, 통합본 회귀·현재 명세 및 푸시가 남았다. 공개 이력과의 병합·원격 쓰기는 수행하지 않았다.

---

## 직접 구현 체크포인트 43 — 구 앱 명령 비교·캐시 고장 경계

- 기준 `c8d22fc6d12166903d867f698882d9572b23ff92` → `a6d1b55c766091dd69c826d121dfcbb81dc395bd`, 배정 브랜치 clean. 새 진단 3파일만 추가, 제품·schema·기존 runner와 원래 하네스 불변. `HistoryContractProbe.sh reference`는 기준 `8b873b974d3b4d6df3044f78116b3b4ec79d675f`의 app/Sources를 byte 단위로 추출해 별도 이름의 바이너리로 빌드한다. 현재 제품 진단과 출력 경로를 구분하며 원래 baseline/storage 실행 파일과 동결 semantic/load 기록은 덮어쓰지 않는다.
- 원래 Model/MemberState의 seed/enter/mark_all/thread/notice/all_notices를 직접 실행한 15개 경우와 서버 read_plan의 결과를 read/thread/bell 키 및 0값까지 비교했다. 새 알고리즘으로 기대값을 만들지 않는다. 구 메서드 일부의 기본 Date() 때문에 새 알림 timestamp와 context 시각을 맞췄고, 오래된 질문은 오래된 채 유지했다. 동결 30개 snapshot 전체 비교로 확대하지 않는다. 빈 read_plan mutation은 unread-enter 차이로 검출했다.
- 원래 ThreadTools.copy와 실제 인증 HTTP/WS→HistoryCopy→finalize의 직접방 3개 스레드 문자열이 UTC에서 일치했다. 서버 페이지를 작은 두 항목으로 나누는 시험 대역을 사용해 조각 순서도 거친다. 조회 전후 fixture journal hash 불변을 확인했다. 단체방·사장 글·다른 시간대의 모든 형식까지 새로 검증했다고 주장하지 않는다.
- 현재 HistoryCache에서 실제 파일시스템 오류로 body 쓰기/manifest 게시 실패, invalidation manifest 실패, eviction 뒤 쓰기 실패를 재현했다. batch body가 실제 존재하고 manifest에는 없는 상태에서 `_exit` 후 새 프로세스가 미게시 본문을 제거하고 기존 항목을 유지함을 확인했다. legacy/settings sentinel 불변. 실제 LocalStore 주소 전환→기기 자격/회원 namespace 전환→재시작을 확인했으며 같은 ID의 각 namespace revision이 섞이지 않았다. OS 전원 손실·모든 원자 쓰기 내부 단계·disk-full 전체 모사로 확대하지 않는다.
- [증거](evidence/task04-contract-probe/checks.json): 두 진단 빌드 0, 최종 4시험 통과(1.55초), 기본 플래그 typecheck·scan·AST/bash/diff 0. 기존 제품/기본 시험 바이너리도 체크포인트 42 해시와 같고 baseline/storage probe는 TASK-01 해시와 같다. 제품 무변경으로 전체 회귀는 반복하지 않았다. 자체 점검이며 독립 검증 아님.
- 환경: 기존 Python 매핑이 사라져 첫 실행 127이었다. 새로 설치하지 않고 이미 있는 Python 3.14.7/aiohttp 3.14.3/jsonschema 4.26.0 및 기존 pytest 의존성을 사용했다. 실제 경로 매핑은 비추적 app/.build/history-contract-env.sh, 버전은 environment.json이다. 초기 진단/스크립트 실패와 수정 이유도 checks.json에 보존했다.
- 남음: 수락 표의 명시 크기/거절 응답/원본 보존·부분 의미/형식 비교 범위를 확인해 필요한 작은 시험만 보완한다. 부하·실제 맥북·독립 최종 검토·현재 명세·푸시 게이트는 미완료. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 42 — View 정렬 정리·수락 증거 감사

- 기준 `4caa8549bbe33d84f3c021eba8f072e850926cbf` → `c8d22fc6d12166903d867f698882d9572b23ff92`, 배정 브랜치 clean. 제품 View 한 파일 변경, 시험·수락 조건 불변. history 활성화 유지.
- newest는 summary의 lastTime/rootSeq만 비교한다. selectAutomatic은 summary rootRole로 답장 대상을 정하고, 방 목록은 summary rootSeq로 정렬한다. timeline fallback은 참조 구성에만 남긴다. pending은 기존 includingPending에서 정렬 뒤 추가하므로 별도 전송 대기 글의 표시 순서를 유지한다.
- [증거](evidence/task04-order-retirement/checks.json): 최종 제품 구성 하네스·참조 시험·AppMain 제품 빌드 각각 0. 작은 실제 경로 32개 통과(29.44초), Composer·Workspace·Scroll 각각 0. scan·diff 0, 동결 semantic 불변. 독립 검증이 아닌 자체 점검이다. 영향 없는 서버/읽음 이관 회귀는 체크포인트 41 결과를 재사용한다.
- [수락 증거 대응](acceptance-evidence.md)을 작성했다. 기존 oracle의 11개 관측을 30개 prefix 전체나 read_plan/copy 직접 비교로 확대할 수 없다. 새 캐시 저장 단계별 중단/쓰기 실패와 namespace 교차, 일부 크기·원본 보존 조건도 수락 근거 보완이 필요하다. 통과 시험 수로 전체 수락을 대신하지 않는다.
- 다음은 코드 정리 반복이 아니라 작은 참조 진단을 통한 read_plan 전이/복사 형식 비교와 캐시 실패 경계 검증이다. 원본 baseline 소스·바이너리·동결 증거는 보존한다. 부하·실제 맥북·독립 최종 검토·현재 명세·푸시 단계는 미완료이며 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 41 — 답장·첨부·화면 legacy 제품 분기 정리

- 기준 `a3b7f4f9acaef66387415b2574649ba2d63195ad` → `4caa8549bbe33d84f3c021eba8f072e850926cbf`, 배정 브랜치 clean. 제품 3파일 변경, 시험·수락 조건 변경 없음. 제품 history 활성화 유지.
- Controller의 controlRecipient/working/employeeReplied는 제품에서 서버 activity를 사용한다. 첨부 링크는 인증 metadata→기존 download/HEAD 경로만 사용한다. BubbleReply·원문 링크·실패 초안 복원·홈 전송 대상·newPost·전송 후 읽음에서 resident timeline으로 존재/신규 여부를 추론하는 경로는 참조 구성으로 한정했다. 전송 재시도·pending receipt·서버 대상 확인 계약은 유지한다.
- AppDelegate는 history Bubble 상태를 항상 전달하고 timeline 존재 fallback을 제거했다. View의 초안 복원은 서버 삭제 메타데이터, 실제 root는 summary rootID, 직원 존재/답글 수는 activity/messageCount, 전체 복사는 copy/finalize를 사용한다. legacy 로컬 추론·부분 복사는 참조 시험 구성에서만 컴파일한다. 서버 구 앱 replay·읽음 이관·rollback 자료는 불변이다.
- [증거](evidence/task04-consumer-retirement/checks.json): 최종 제품 구성 하네스·참조 빌드·AppMain 제품 빌드 0. 실제 경로 32개 통과(31.04초), 서버 history 기능 회귀 32개 통과(0.68초). Composer·notice/read·BubbleReply·Workspace·Scroll·읽음 이관 포함 review56-existing 각각 0. scan·diff 0, 동결 semantic 불변. 빌드 경고는 로그에 보존. 자체 점검이며 독립 검증 아님.
- 최종 감사에서 View newest/selectAutomatic/목록 정렬의 summary 부재 시 timeline fallback이 남아 있음을 확인했다. 제품의 summaries 기반 목록과 pending 표시를 구별하여 후속 정리한다. 본문 표시·실시간 새 답글 이벤트의 resident 소비는 전체 집계와 다르므로 일괄 삭제하지 않는다. TASK-05 성능·맥북 관측·독립 검토·현재 명세 반영/푸시 단계는 미완료다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 40 — 제품 로컬 전체 집계·첨부 cache 표면 제거

- 기준 `f9117d543094fbf536586a9454793ccd871837a6` → `a3b7f4f9acaef66387415b2574649ba2d63195ad`, 배정 브랜치 clean. 제품 history 활성화 유지. 변경 5파일.
- Model의 homeThreads/threads/unread/assessment/bell/originalSeq와 Sidebar 전체 집계는 제품에서 서버 summary/totals를 사용한다. 방 정렬의 latestActivity timestamp와 홈의 기존 latestSeq 의미를 유지했다. 읽음 명령과 notices는 readIntent·서버 noticeRows를 사용한다. 기존 전체 messages 계산은 의미 비교/rollback 참조 빌드에서만 컴파일한다.
- GateHTTP의 legacy records/hasFile 첨부 판정을 참조 구성으로 한정하고 LocalStore 제품 records/append/hasFile 표면을 제거했다. 인증 metadata/download/HEAD 경로는 유지한다. 제품 심볼 0개, 참조 심볼 존재를 각각 확인했다. 서버 구 앱 replay·MemberState 이관·동결 baseline은 변경하지 않았다.
- 실제 경로 최초 묶음/확인 묶음은 각각 31통과·view-cycle second-wheel 시간 초과였다. 단독은 통과했다. 네트워크 복원 완료와 지연 View 표시 완료를 분리하여 첫 본문이 표시된 뒤 두 번째 기준 anchor를 잡도록 하네스를 보완했다. 시간 제한·anchor 허용 오차·요청 수·왕복 횟수는 완화하지 않았다. 최종 묶음 32개 통과(30.30초). 최초 실패 로그는 보존하며 모든 간헐 실패 원인 해소로 확대하지 않는다.
- [증거](evidence/task04-model-retirement/checks.json): 제품 구성 하네스/참조 빌드 0, Workspace·Sidebar·Scroll·review56-existing 0. 후자는 MemberState 읽음 이관 시험을 포함한다. scan·diff·shell 검사 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남음: Controller/AppDelegate 등의 런타임 false 분기(단체방 activity, 첨부 링크, 전송 의도 등)와 기존 참조 UI 시험 소비자를 최종 정리해야 한다. 현재 제품은 false 초기화가 거절되어 이 분기로 진입하지 않지만 전체 legacy 소스 제거 완료로 선언하지 않는다. 전체 기존 회귀 및 TASK-05는 미완료. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 39 — 앱 legacy cache/replay 제품 빌드 제외

- 기준 `35b10db1ec86475458f8d204fbfd464aeafd4d4c` → `f9117d543094fbf536586a9454793ccd871837a6`, 배정 브랜치 clean. 제품 history 기본 활성화 유지.
- 일반 제품 구성의 LocalStore 기본값을 history로 고정하고 false 초기화를 파일 접근 전에 거절한다. legacy records 로딩·복구·재작성·추가 저장 구현과 GateClient legacy 수신/replay sync, Model 초기 records replay는 참조 시험 구성에서만 컴파일한다. 제품의 records는 빈 조회, append는 명시적 거절이며 hasFile은 false로 남아 있다. 마지막 두 호환 표면과 Model 전체 집계 분기는 후속 정리 대상이다.
- 기존 rollback/의미 비교 시험은 app/scripts/test.sh의 HEJO_LEGACY_REFERENCE로 유지한다. 기존 HEJO_HISTORY_BASELINE/HEJO_THREE_TAP_DIAGNOSTIC도 참조 동작을 보존한다. 제품 build.sh·HistoryTransport에는 이 플래그를 넣지 않았다. 서버 구 앱 replay·MemberState 읽음 이관·rollback 파일과 동결 증거는 불변이다. 참조 모드는 제품 fallback이 아니다.
- 남은 검색 본문 adapter와 revealSearch를 삭제했다. ScrollTests의 강조 검사는 key/id 기반 revealHistorySearch 호출로 옮겼으며 실제 인증 anchor 증거는 HistoryTransport 시험이 담당한다.
- [증거](evidence/task04-legacy-isolation/checks.json): history 하네스/참조 시험 빌드 각각 0, 실제 경로 32개 통과(29.23초), Workspace AT77/78/79·Scroll AT91 각각 0. 기본 LocalStore·false 거절·append 거절·잘못된 legacy 파일 원형 보존을 검사했다. nm/demangle 비교에서 redacting/rewrite/redactThread/sync 함수는 제품 구성 0개, 참조 구성에는 존재한다. scan·diff·shell syntax 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남음: Model/WorkspaceTools 등 로컬 전체 집계 분기를 history 서버 summary/totals/read_plan 경로로 정리하고 필요한 기존 의미 비교를 시험 구성에 보존한다. GateHTTP legacy hasFile/records 소비자와 LocalStore 호환 표면도 함께 없앤다. 전체 기존 회귀·읽음 이관 재실행·TASK-05 미완료. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 38 — 로컬 전체 검색 경로 제거

- 기준 `cdf22f9ff2a7104dda0151db607196fec31834f4` → `35b10db1ec86475458f8d204fbfd464aeafd4d4c`, 배정 브랜치 clean. 제품 history 기본 활성화 유지.
- ConversationView의 전체 검색/Sidebar 로컬 messages 검색, 별도 debounce/generation 작업과 WorkspaceResults의 완전한 ConversationMessage 입력·선택 경로를 제거했다. 검색은 HistorySearchState의 인증 HTTP 결과와 snippet 표시, 선택은 인증 anchor resolve만 사용한다. 서버·wire 계약 변경 없음.
- WorkspaceSearch의 Group/words/preview/groups/sidebar는 변경 없이 시험 전용 WorkspaceSearchReference.swift로 이동했다. 제품에는 text highlight/snippet 표시만 남긴다. 기존 독립 의미 oracle과 rollback cache 재로딩 검사는 보존한다. HistoryBaseline.sh는 이동된 oracle을 컴파일 목록에 추가했으며 동결 baseline 증거·바이너리는 재생성하지 않았다.
- AT78 debounce/위아래 선택/Return·anchor/결과 크기 검사를 실제 인증 controller-search fixture로 옮겼다. AT89 실제 NSTableView 검색 행 생성·snippet/화자/방·행 수는 같은 인증 fixture에서 검사한다. 로컬 SidebarTests의 typography/highlight와 Workspace/Scroll 캡처는 명시적 표시 fixture로 유지하며 인증 통합 증거로 세지 않는다. snippet을 본문 Model/cache에 주입하지 않는다.
- [증거](evidence/task04-search-retirement/checks.json): 최종 하네스·기본 시험 빌드 각각 0, 작은 실제 경로 32개 통과(30.25초). 최종 Workspace AT77/78/79·Sidebar AT89·Scroll AT91 각각 0. scan·diff·bash syntax 0, oracle 원문 이동 비교 통과, 동결 semantic 불변. 새 mutation은 미실행. 자체 점검이며 독립 검증 아님.
- 남음: LocalStore/GateClient의 legacy cache/replay 및 Model의 로컬 전체 집계 경로와 해당 시험의 history 전환. 검색 표시의 미사용 본문 adapter/revealSearch 시험 호출도 최종 정리 대상으로 기록한다. 서버 구 앱 replay·읽음 마이그레이션·rollback 원본 자료는 보존한다. TASK-04 전체 완료·TASK-05 수락 아님. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 37 — 제품 history 진입점 전환

- 기준 `8a877f4c47200aa63a2bc767f8ec30eb520687cc` → `cdf22f9ff2a7104dda0151db607196fec31834f4`. 제품 두 파일·하네스 한 파일 변경, 배정 브랜치 clean.
- AppDelegate의 유일한 제품 LocalStore 생성에서 historyMode:true를 명시한다. 기존 history 초기화는 legacy frames.jsonl을 열거나 replay하지 않고 서버 preflight/session 및 제한 조회를 사용한다. 제품 빌드만 수행했으며 설치·실행·운영 변경은 없다.
- Sidebar 검색 결과 generation이 바뀌어 hit가 없어진 순간에도 resident 원문을 legacy 검색 결과로 표시하거나 선택하지 않도록 차단했다. 실제 서버 검색→anchor 조회로 본문이 존재하는 상태에서 검색 결과만 비운 시험으로 확인했다.
- [증거](evidence/task04-activation/checks.json): 제품 AppMain 포함 빌드 0, 별도 하네스 빌드 0, 작은 실제 경로 32개 통과(29.69초). 이전 View를 사용한 mutation은 stale_search_used_body로 Swift -5/pytest 1. scan·diff 0. 자체 점검이며 독립 검증 아님.
- 남음: LocalStore 기본 false 및 legacy 시험용 초기 cache/replay, View 로컬 전체 검색·Model 전체 집계의 대체 경로 정리. 기존 UI 시험이 이 경로를 사용하므로 기대값을 삭제하거나 시험을 약화하지 않고 인증 history fixture로 전환한 뒤 제거한다. 서버 구 앱 replay·LocalSettings 읽음 이관·rollback용 원본 cache는 보존한다. 기본 활성화는 구현했지만 TASK-04 정리·TASK-05 및 최종 완료는 미완료다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 36 — 복원 실패 관측·카드 소비자 감사

- 기준 `5cbc8d2816bda52f68f904ecccda6dfa24e498e1` → `8a877f4c47200aa63a2bc767f8ec30eb520687cc`, 배정 브랜치 clean. 제품 View·시험 두 파일 변경, historyMode:false 유지.
- 하네스 stderr에 initial-open/완료, view-ready, first-wheel/복원 완료, second-wheel, anchor-settled를 기록하고 성공한 View 시험에서 순서를 확인한다. wait 오류는 현재 단계를 포함하며 Python timeout은 자식 종료/회수 후 단계 목록·stderr를 남긴다. 15초 제한·anchor 허용 오차·기존 단정은 불변. 체크포인트 35 최초 timeout 원인을 소급 확정하지 않는다.
- 실제 소비자 감사에서 카드 분기/삭제 표시가 부분 messages/replies로 전체 사실을 판단함을 발견했다. history 모드의 직원 글 존재는 summary.activity.latestEmployeeTime != nil, 답글 수는 summary.messageCount-1로 교체했다. 기존 서버 값의 의미를 직접 확인했고 새 API/필드 없음. legacy 조건은 불변.
- [증거](evidence/task04-consumer-final/checks.json): 별도 빌드 0, 최종 작은 실제 경로 32개 통과(28.71초). 새 owner-root/본문 예산 1개 fixture에서도 분기 버튼이 유지된다. 최초 새 fixture의 필수 응답 필드 누락으로 invalidResponse가 발생했고 파일/버튼/reply_state를 정상 fixture에 추가했다. 실패 로그 보존. 상단 callback 제거 mutation은 first-wheel 뒤 restore_changed_page_or_semantics, 부분 본문 분기 조건 mutation은 unloaded_employee_branch_missing으로 각각 실패했다(각 Swift -5). scan·AST·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- A5 최종 기능 판정: design의 단일 표시/pin 예외를 적용한다. 본문 직렬화·UTF-16/TextKit payload·bitmap cache의 예산/초과 관측과 수명 증거는 수락하되 attributes/glyphs/ImageIO 일시 메모리/AppKit/GPU/RSS 전체 상한·성능 예산 수락으로 확대하지 않는다. 같은 제한을 반복 시험하는 일을 새 게이트로 만들지 않는다. A4 View 왕복(cp34)과 Coordinator content 취소/왕복(cp28)의 서로 다른 증거를 유지한다.
- 남음: 제품 진입점의 history 기본 전환 및 그로 대체되는 앱 legacy 초기 cache/replay·로컬 전체 검색/집계 경로 정리와 관련 회귀. 서버 구 앱 호환 replay, 읽음 legacy 마이그레이션, 원본 rollback 자료를 앱 구 경로와 혼동하여 삭제하지 않는다. notices/questions 전체 메타데이터 예외의 규모별 예산 및 맥북/운영/최종 독립 검토는 TASK-05 미검증이며 부하 재실행 금지 유지. 활성화·최종 완료 선언 없음.

## 직접 구현 체크포인트 35 — root-only 하단 복원

- 기준 `c82fbb27274cd398bddf13cf6adc20b39a458e8a` → `5cbc8d2816bda52f68f904ecccda6dfa24e498e1`, 배정 브랜치 clean. View 한 파일·시험 두 파일 변경. historyMode:false 유지.
- 보유 답글이 전혀 없을 때 View.restoreNewer는 실제 보유 root의 원래 seq를 하단 경계로 삼는다. 답글이 있으면 기존 표시/보유 답글 최대 seq를 그대로 사용한다. 기존 Model nearest-after 및 인증 Coordinator restore를 재사용하며 cursor 초기화/전체 reload 없음.
- [증거](evidence/task04-root-only/checks.json): 별도 빌드 0, root-only 작은 실제 경로 1개 통과. 본문 예산 1개에서 root만 보유함을 확인한 뒤 실제 NSWindow·합성 아래 wheel→인증 resolve 1회→seq 2 답글 복원 및 root/커서/읽음 보존·실제 삭제 정리를 확인했다. root 경계 제거 mutation 빌드 0/시험 1(RESTORE_READY 15초 timeout; 자식 종료/회수).
- 전체 최초 실행은 view-long 15초 timeout으로 30 통과/1 실패. 같은 항목 단독은 통과, 전체 최종 31개 통과(27.52초). 최초 실패 원인은 미확정이며 로그를 보존한다. 오차/timeout/단정 변경 없음. scan·AST·diff 0, 동결 semantic 불변. 기본 빌드·AT90/91은 이번에 반복하지 않았다. 자체 점검이며 독립 검증 아님.
- A5 감사: NativeThreadCard.set은 layout.placed의 모든 post/mark/note에 TextKit 저장소를 만들고 모든 accessory를 생성한다. 카드 한 행 일부가 보인다는 사실은 타일별 viewport 제한을 뜻하지 않는다. 이미지 16MiB는 캐시 강한 보유 상한이며 활성 타일의 공유 bitmap은 별도 예외; 10MiB는 지연 텍스트 세대 추가 보유 제한이다. 둘 다 전체 렌더/RSS 상한이 아니다. 현재 프로토콜의 단일 펼친 카드 표시 예외를 유지하며 계측 한계를 숨기지 않는다.
- 남음: 최초 view-long timeout의 단계별 관측과 기존 단일 카드 표시 예외에 대한 최종 수락 판정을 명시한다. 전체 소비자 감사·제품 기본 모드 전환/대체 legacy 정리 및 관련 회귀는 미완료다. 기능 활성화와 성능/운영 게이트를 혼동하지 않는다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 34 — View 양방향 퇴거 복원

- 기준 `b53e1b9a83ff887a95db0cde647527f1d4599c05` → `c82fbb27274cd398bddf13cf6adc20b39a458e8a`, 배정 브랜치 clean. 제품 네 파일·시험 두 파일 변경, historyMode:false 유지.
- Model의 after 경계는 같은 key의 뒤쪽 퇴거 seq 중 가장 가까운 ID를 선택한다. Coordinator는 기존 restore 경로를 재사용한다. NativeThreadList의 history 하단 아래 방향 wheel을 View.restoreNewer에 연결해 표시/보유 답글의 최대 seq 이후를 요청한다. before 상단·legacy 동작, 인증/session/context/revision 검사, root·cursor·집계 원본 보존. 새 서버 API/저장 형식 없음.
- [증거](evidence/task04-view-roundtrip/checks.json): 최종 별도/기본 빌드 0, 최종 작은 시험 30개 통과(28.72초), AT90·91 0. 긴 네 글/본문 예산 두 개에서 실제 NSWindow와 합성 wheel로 두 하단→상단 왕복 동안 새 퇴거·복원, 총 6회 ID 조회, root·page next/complete·읽음 보존을 확인했다. 각 가장자리로의 위치 설정은 프로그램 동작이며 실물 입력/부하 측정이 아니다.
- 하단 callback 제거 mutation 최종 빌드 0/시험 1: VIEW_CYCLE_STARTED 확인 후 RESTORE_READY 대기 15초 timeout. 첫 mutation은 왕복 이전 즉시 anchor 검사에서 실패했으므로 결함 검출 증거로 세지 않았다. 비동기 keep 완료까지 동일 <1point 조건을 기존 제한 내 기다리도록 시험을 수정했고 marker로 단계를 구별했다. 초기 로그 보존. scan·AST·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 기본 빌드/AT90·91은 최종 제품 소스와 동일하며 이후 변경은 기본 빌드에서 비활성인 하네스 조건부 시험 영역뿐이다.
- 남음: 최종 소비자 감사에서 resident 답글 없이 root만 남은 하단 경계와 단일 펼친 카드 활성 렌더 예외를 확인한다. 이후 관련 회귀·history 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 33 — 인증 첨부 View 수명 통합

- 기준 `6cf46e9147fe94b87b2372f88e105915a85b8bc6` → `b53e1b9a83ff887a95db0cde647527f1d4599c05`, 배정 브랜치 clean. 시험 두 파일만 변경, 제품 historyMode:false 불변.
- 작은 PNG 두 개를 실제 Gate 파일 저장/Journal 등록 후 인증 GET→View 실제 FileTile에서 512×256으로 표시했다. 다른 방으로 이동하여 셀을 제거한 뒤 원래 방에서 동일 NSImage를 재사용했고 GET 총 두 번을 확인했다. 실제 서버 thread 삭제 후 이미지 셀/weak 이미지 참조 해제, 추가 GET 없음도 통과했다.
- [증거](evidence/task04-image-view/checks.json): 하네스 빌드 0, 선택 시험 1개 통과(1.30초), 전체 작은 시험 29개 통과(26.51초). View 캐시 폐기 제거 mutation 빌드 0, 시험 1: IMAGE_READY/삭제 이후 process.communicate 15초 timeout. 특정 Swift 오류 메시지는 확인되지 않았으며 finally에서 자식 종료/회수했다. scan·AST·diff 0, 동결 semantic 불변. 제품 무변경으로 기본 빌드/AT90·91은 체크포인트 32 증거 유지. 자체 점검이며 독립 검증 아님.
- A5: 인증 다운로드→표시·방 전환 셀 재생성·삭제 폐기 통합 확인. 두 타일은 활성 예외의 최대량 시험이 아니며 ImageIO 일시 메모리/AppKit/GPU/RSS 상한을 증명하지 않는다.
- A4 감사: NativeThreadList는 onOlder만 제공하고 View.loadOlder는 before 기반 퇴거 복원을 호출한다. 반대쪽 퇴거 본문은 contentReferencePieces의 명시 복원 버튼으로 접근한다. 현재 Coordinator 두 왕복 증거를 물리적 View 상하 왕복으로 주장하지 않는다. 다음에는 더 새로운 퇴거 구간의 접근/복원 경계를 정하고 root·중간 gap·안정 anchor·context 변경을 유지하는 View 왕복 통합을 구현/시험한다. cursor 초기화나 전체 reload로 대체하지 않는다.
- 이후 전체 소비자 감사·관련 회귀 후 history 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 32 — 첨부 미리보기 bitmap 예산

- 기준 `08f0f259eb7c94cf786d126b0b26c140368252ef` → `6cf46e9147fe94b87b2372f88e105915a85b8bc6`, 배정 브랜치 clean. Pictures·ConversationView·하네스 변경. historyMode:false 유지.
- Pictures의 AttachmentThumbnailCache에서 ImageIO source cache를 끄고 최대 512px 첫 프레임을 방향 변환·sRGB RGBA로 축소한다. 캐시 강한 보유는 실제 bitmap bytesPerRow×height 기준 16MiB/128개, 오래 사용하지 않은 항목부터 퇴거한다. 셀이 공유 중인 이미지의 weak registry로 retained/excess를 관측한다. 원본 열기/다운로드 경로는 보존했다.
- View는 실제 accessory 셀 생성 때 요청하며 contents/layouts 콜백에서 NSImage 캡처를 제거했다. 권한 generation 폐기는 기존 경로에서 새 캐시를 비운다. 별도 두 번째 원본/저장 파일 없음. 상세는 protocol 체크포인트 32 절.
- [증거](evidence/task04-image-budget/checks.json): 최종 별도/기본 빌드 0, 작은 실제 경로 28개 통과(26.45초), AT90·91 0. 640×320 PNG→512×256, 종횡비/표시 크기·캐시 한 장 예산·퇴거 이미지 표시 보존·셀 해제 후 weak 해제를 직접 검증했다. byte 조건 제거 임시 mutation 빌드 0/시험 1(thumbnail_cache_budget 기대 실패). scan·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 한계/남음: 새 이미지 시험은 로컬 PNG codec/cache/FileTile 경로이며 인증 HTTP→View 표시 통합은 미검증이다. ImageIO 일시 메모리·AppKit/GPU 사본·RSS 상한은 아니다. 한 펼친 카드의 다수 활성 타일 예외는 별도 관측 대상이다. A4 전체 View 반복 왕복은 Coordinator 왕복 증거와 구별해 보완해야 한다. 최종 소비자 감사·관련 회귀 후 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 31 — 지연 렌더 텍스트 예산

- 기준 `c43ad3f23fb4f2aa3d3c14752c445837dbd53dd9` → `08f0f259eb7c94cf786d126b0b26c140368252ef`, 배정 브랜치 clean. NativeThreadList와 하네스 변경. historyMode:false 유지.
- contents/layouts/deferred의 post·mark·note attributed text는 객체별로 중복 제거하고 UTF-16 payload를 합산한다. 사용 가능한 실제 행의 TextKit 저장소는 별도 관측한다. history 지연 표시 후보가 10MiB 텍스트 예산을 넘으면 즉시 반영해 이전 세대를 추가 보유하지 않는다. 필수 표시/pin 본문은 자르지 않고 초과량을 노출한다. 상세와 한계는 protocol의 체크포인트 31 절.
- [증거](evidence/task04-render-text-budget/checks.json): 별도/기본 빌드 0, 작은 실제 경로 28개 통과, AT90·91 통과. 예산 조건 제거 임시 mutation 빌드 0/시험 1(over_budget_deferred_text 기대 실패). 최초 임시 빌드 스크립트 경로 escape 오류는 수정하고 로그 보존. scan·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 최종 감사 구분: Coordinator의 두 왕복 새 퇴거 복원은 확인됐지만 View 증거는 긴 네 글에서 두 과거 복원/anchor 보존까지다. 두 증거를 전체 View 반복 왕복 시험으로 합쳐 주장하지 않는다. A6 비동기 명령 캡처 축소와 동기 셀 callback 해제는 이전 증거 유지.
- 남음: A5 이미지 decode/캐시 byte 상한·활성 이미지 사본 및 전체 렌더 예산. 이번 UTF-16 관측을 attributes/glyphs/bitmap/RSS로 해석하지 않는다. View 반복 왕복 통합 및 최종 소비자 감사·관련 회귀 후 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 30 — 실제 AppKit 셀 수명 검증

- 기준 `9dc4ed1348e289f691bc56fd2e3e590a2af569b1` → `c43ad3f23fb4f2aa3d3c14752c445837dbd53dd9`, 배정 브랜치 clean. 하네스 한 파일만 변경, 제품 소스/historyMode:false 불변.
- A5/A6: 실제 NSWindow·NSTableView에 작은 카드 8개를 표시하고 스크롤했다. 첫 셀 객체를 시험에서 계속 보유한 상태에서도 화면 밖으로 나가면 이전 내용을 놓고, 목록 제거 뒤 contents/layouts 및 셀 value가 비고 동기 callback의 weak token이 해제됨을 검증했다. 기존 deferred 본문 제거 및 TextKit 저장소 비우기 시험도 유지했다.
- [증거](evidence/task04-real-cell-lifetime/checks.json): 별도 하네스 빌드 0, 작은 실제 경로 1개 통과(2.15초, 무관 27개 미선택). 실제 didRemove의 releaseContent 호출을 제거한 임시 mutation 빌드 0, 시험 1(Swift -5, recycled_callback_retained 기대 실패). 제품 소스/정상 바이너리는 교체하지 않았다. scan·diff 0, 동결 semantic 불변. 제품 무변경으로 기존 기본 빌드/관련 회귀는 반복하지 않았다. 자체 점검이며 독립 검증 아님.
- 한계: AppKit이 특정 객체 ID를 반드시 재사용하도록 강제하지 않고 실제 셀 제거/재활용 수명 경계를 검사했다. 프로그램 스크롤이며 실제 하드웨어 wheel 또는 전체 View 왕복 시험은 아니다. 참조 해제를 전체 렌더/RSS byte 상한으로 주장하지 않는다.
- 다음: A5 활성 렌더의 본문·TextKit 사본·이미지·deferred 보유량을 구분해 기존 예산과 단일 표시/pin 예외를 확인한다. 전체 소비자 감사에서 View 반복 스크롤/Coordinator 왕복 증거 차이를 처리한 뒤 관련 회귀·history 활성화/대체 legacy 제거를 진행한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 29 — 비동기 명령 캡처 축소

- 기준 `c0e9e28d0c8ac718388d6647ee7e203baf157c6a` → `9dc4ed1348e289f691bc56fd2e3e590a2af569b1`, 배정 브랜치 clean. 제품 세 파일과 기존 시험 세 파일 변경. historyMode:false 유지.
- A6: ConversationController.click/ConversationModel.click은 전체 ConversationMessage 대신 messageID·key·buttons를 받는다. 기존 발급 버튼 포함 검사, 의견 선택 처리, canSend, 전송 프레임 의미는 유지하고 모든 호출부를 함께 전환했다. 공개 protocol/schema/storage 변경 없음.
- View의 체크리스트 전송·답장 버튼 Task는 key/speaker/button 메타데이터만 캡처한다. 중지·되돌리기·분기·삭제 Task는 thread 전체 대신 key만, legacy 첨부 링크는 message 대신 speaker/date만 캡처한다. 접기 callback은 ID만, 체크박스 링크는 checks가 있을 때만 필요한 원문을 보유한다. 초안/전송 데이터의 의도된 보유는 변경하지 않았다.
- [증거](evidence/task04-async-captures/checks.json): 최종 기본/별도 Swift 빌드 각각 0. 격리 conversation_fixture·thread_fixture 각각 0으로 클릭·전송·첨부 및 스레드 제어 보존 확인. 시험용 자격 증명 정리 확인. 작은 history 실제 경로 28개 통과(25.19초). scan·diff·대체 경로 정적 검사 0, 동결 semantic 불변. 동작 보존 캡처 축소로 새 mutation은 생략하고 기존 기대값을 유지했다. 자체 점검이며 독립 검증 아님.
- A6 실행 중 Task의 확인된 전체 메시지/thread 캡처는 전환했다. 동기 checklist/confirm·복사 표시 callback과 렌더 사본의 수명은 A5와 함께 최종 감사한다. 모든 heap 보유를 측정했다는 뜻이 아니다.
- 다음 우선 작업: A5 contents/layouts/deferred·실제 NSTableView 셀 재활용의 활성 렌더 예산/해제 검증. 본문 serialized 5MiB를 전체 렌더/RSS 상한으로 주장하지 않는다. View 반복 스크롤과 Coordinator 왕복 복원 증거 차이를 확인한 뒤 전체 소비자 감사·관련 회귀·활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 28 — content 취소·왕복 퇴거 복원

- 기준 `97cd0681e23598ef275083dd2a0b198abd38e0cf` → `c0e9e28d0c8ac718388d6647ee7e203baf157c6a`, 배정 브랜치 clean. 시험 두 파일 변경, 제품 소스/historyMode:false 불변.
- A4: 네 실제 Journal 글과 resident 두 본문 예산에서 서버 resolve를 유효한 서명 contentRef 표현으로 바꾸고 조각 크기만 시험용 64바이트로 주입했다. 인증/서명 cursor/hash 조립은 실제 경로다. 첫 content 응답 대기 중 회원 상태/context를 바꿔 취소하고 두 번째 본문 pin을 잡았다. 서버에서 두 content 응답이 대기 중임을 확인한 뒤 풀어 첫 본문 미게시·두 번째 pin/본문 보존을 검사했다.
- 취소 본문 재조회 후 두 본문을 두 왕복 동안 교대로 복원했다. 매번 새 eviction 메타데이터→실제 인증 복원→메타데이터 제거, 본문 정확히 두 개, root 보존을 확인했다. 전체 restore 요청 7회, 여러 content 조각, 페이지 커서/complete·읽음 불변과 실제 thread 삭제 경계도 통과했다.
- [증거](evidence/task04-content-cycles/checks.json): 별도 하네스 최종 빌드 0, 관련 복원 시험 6개 통과(5.41초), scan·AST·diff 0, 동결 semantic 불변. 제품 알고리즘 무변경으로 새 mutation/기본 빌드/AT90·91/무관 시험은 반복하지 않았다. 이전 View mutation 증거 유지. 자체 점검이며 독립 검증 아님.
- 최초 시험의 같은 session stop/restart는 stale_context로 실패했다. stop은 실제 Controller 앱 종료 호출에서 사용하므로 이를 선택 변경 경로로 간주하지 않고 실제 memberState 변경으로 수정했다. 초기 실패 로그 보존. 체크포인트 27 시험의 async enumerator Swift 6 경고를 nextObject 반복으로 제거했다.
- 한계: 실제 URLSession 취소 스케줄을 사용하므로 이전 catch를 새 pin 이후로 강제 실행하는 모든 내부 순서의 증명은 아니다. 반복 왕복은 Coordinator 경로이며 기존 View wheel 검증과 구별한다. A5 활성 렌더 예산/실제 셀 재활용 및 A6 남은 async capture가 다음 작업이다. 전체 소비자 감사·관련 회귀 후 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 27 — 첨부 개수 경계·취소 pin 검증

- 기준 `711c8452cdee6f9d329d1f866fe975b2be88513f` → `97cd0681e23598ef275083dd2a0b198abd38e0cf`, 배정 브랜치 clean. 시험 두 파일만 변경했으며 제품 소스와 historyMode:false는 유지했다.
- A7: 가짜 홈의 빈 파생 파일 129개를 만들어 실제 GateHTTP 정리 뒤 파일 수 128개를 독립 열거로 확인했다. byte 제한과 분리한 유한 경계 fixture이며 부하 측정이 아니다.
- 실제 인증 HEAD 두 번째 응답 대기 중 openedFile Task를 취소했다. CancellationError/URLError.cancelled만 허용하고 pin=0, Downloads 미게시, 후속 다운로드/정리 성공을 확인했다. 정상 완료의 Downloads 보존 시험도 유지했다.
- [증거](evidence/task04-attachment-cancel/checks.json): 전체 소스 포함 별도 하네스 빌드 0, 작은 실제 경로 27개 통과. 개수 제한을 129로 바꾼 임시 소스 mutation 빌드 0, 시험 1(두 변형 file_count_boundary 기대 실패). scan·AST·diff 0, 동결 semantic 불변. 기본 빌드·AT90/AT91은 제품 무변경이므로 체크포인트 26 증거를 유지했다. 자체 점검이며 독립 검증 아님.
- A6 추가 읽기 감사: View의 checklist 전송·버튼 Task와 Controller의 legacy 첨부 링크 Task에 메시지 캡처가 남아 있다. Controller.click은 전송 전에 메시지를 프레임으로 변환하지만 함수 인자 수명/실제 비동기 보유는 미검증이며 완료로 간주하지 않는다.
- 다음: A4 content 조각 대기/새 본문 pin 교체 중첩과 연속 퇴거/왕복 복원, A5 활성 렌더 예산/실제 셀 재활용, A6 남은 비동기 capture를 직접 마무리한다. A7 요청된 개수 경계·취소 pin 검증은 이번에 통과했다. 전체 소비자 감사·관련 회귀 뒤 활성화/대체 legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 26 — 첨부 캐시 총량·읽기 pin

- 기준 `f15a9b4f164342a3d8eac21d1579736aed6974b4` → `711c8452cdee6f9d329d1f866fe975b2be88513f`, 배정 브랜치 clean. historyMode:false 유지. GateHTTP/View와 하네스/시험 총 네 파일 변경.
- A7의 첨부 파생 캐시 정책을 [protocol](protocol.md)의 해당 절에 확정했다. 유휴 논리 파일 100MiB(단일 최대 첨부 두 개)·128개, 게시 시각 기준 오래된 파일부터 정리한다. 본문 cache/원본/Downloads와 분리된 기존 GateHTTP 책임이며 새 원본은 없다. Controller의 기존 정지 중 정리 tick도 같은 trim을 사용한다. 쓰기와 정리는 main actor에서 직렬화한다.
- openedFile의 비동기 disk read·최종 권한 HEAD·Downloads 저장 동안 URL별 참조 수 pin을 유지하고 defer로 해제한다. 방금 download가 반환할 파일은 해당 게시 정리에서 보호한다. 권한 generation 폐기는 pin보다 우선한다. 마지막 정리 시점 bytes/pinnedBytes/excessBytes를 노출하며 활성 pin의 초과를 숨기지 않는다. 이는 RSS/실제 디스크 블록 상한이 아니다.
- A6 일부: 첨부 열기 callback/Task는 ConversationMessage 전체 대신 작성자·날짜만 캡처한다. 원문 날짜와 작성자 의미는 유지한다. 전체 비동기 capture 감사 완료를 뜻하지 않는다.
- [증거](evidence/task04-attachment-budget/checks.json): 별도/기본 Swift 빌드 0, 작은 실제 경로 26개 통과, 카드 AT90·스크롤 AT91 0. 두 7바이트 첨부와 주입된 8바이트 예산에서 첫 파일의 실제 인증 HEAD 응답을 지연하고 다른 파일을 게시했다. 활성 pin 보호·초과 6바이트 관측·유휴 파일 퇴거·작업 후 pin 해제·Downloads 보존을 확인했다. pin 무시 mutation 빌드 0/pytest 1이며 active_file_evicted로 실패했다. 최초 Swift actor 상수 경고는 nonisolated 상수로 수정했다. scan·AST·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남은 범위: content 조각 대기/새 본문 pin 교체 중첩·연속 새 퇴거/왕복 복원 전체 cycle, A5 활성 렌더 예산/실제 셀 재활용, A6 나머지 capture 감사, A7 파일 개수 경계와 pin 취소 고장 주입 검증. 파일 byte/pin의 정상 경합은 이번에 검증했다. 전체 소비자 감사·관련 회귀 후 활성화/legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 25 — 긴 화면 복원 순서·정지 중 첨부 정리

- 기준 `22c531903113b5611e11d8e2dcc9782127de540b` → `f15a9b4f164342a3d8eac21d1579736aed6974b4`, 배정 브랜치 clean. historyMode:false 유지. 제품 두 파일과 하네스/시험 두 파일 변경.
- View 상단에서 root만 보이면 기존 before가 nil이 되어 방금 퇴거한 최신 답글을 다시 선택할 수 있었다. 보이는 답글이 없을 때 현재 보유한 가장 오래된 답글 순번을 기준으로 이전 퇴거 본문을 요청한다. cursor 초기화나 두 번째 원본은 추가하지 않았다.
- 네 글에 각각 24줄을 둔 작은 fixture와 표시된 AppKit 시험 창에서 실제 viewport 이동, root만 보이는 조건, 서로 더 오래된 두 답글 복원, root offset <1 point·cursor 불변을 검증했다. 입력은 합성 wheel event이며 실제 하드웨어 입력/모든 왕복 퇴거 cycle의 검증은 아니다. 첫 창 미표시/즉시 좌표 검사는 wheel_did_not_move로 실패해 로그를 보존하고 기존 AT91 방식의 창 표시와 조건 대기로 수정했다.
- Controller는 일시 정지 중에도 기존 0.5초 타이머에서 임시 첨부 정리를 수행한다. history 조회/기타 갱신의 pause 경계는 유지한다. 실제 첨부 수신 뒤 pause+client.stop, 캐시 제거와 Downloads 보존, 재접속 다운로드, 서버 삭제 후 거절을 검사했다. 새 타이머/운영 변경 없음.
- [증거](evidence/task04-long-scroll/checks.json): 별도/기본 Swift 빌드 0, 작은 실제 경로 25개 통과, AT91 0. View fallback 제거 mutation은 최종 좁은 창에서 view_restore_lost_body_or_anchor로 실패(Swift -5, pytest 1). 처음 넓은 창 mutation이 통과해 root-only 조건을 명시적으로 강화했다. pause 정리 제거 변형은 FILE_READY 전에 timeout으로 실패했으며 더 구체적인 앱 종료 원인은 수집하지 않았다. scan·AST·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남은 작업: 연속 새 퇴거/왕복 재탐색 전체 cycle, content 조각 대기/새 pin 교체 중첩, A5 활성 렌더 예산·셀 재활용, A6 비동기 capture, A7 첨부 총량·파일 pin. 정지 중 정리만 이번에 해결했다. 소비자 최종 감사·관련 회귀 후 활성화/legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 24 — View 휠 복원 연결 시험

- 기준 `dd1d89f6e1ba4d30dc7efea8cd6f9739f34d1c08` → `22c531903113b5611e11d8e2dcc9782127de540b`. 배정 브랜치 clean. 이번 변경은 하네스/시험 두 파일이며 제품 코드는 불변, historyMode:false 유지.
- 실제 ConversationView/NSWindow를 구성하고 NativeThreadList에 합성 AppKit wheel event를 전달했다. 실제 인증 서버 조회로 서로 다른 퇴거 본문 두 개를 연속 복원하고 root 위치 오차 <1 point, 페이지 next/complete, 첫 복원 읽음 불변, 서버 복원 조회 정확히 2회, 실제 thread 삭제 뒤 기록 제거를 확인했다. Coordinator 직접 호출 변형과 별도로 View 연결을 검사한다.
- [증거](evidence/task04-view-restore/checks.json): 전체 제품 소스 포함 별도 하네스 빌드 0, 작은 실제 경로 24개 통과. 임시 View 사본에서 loadOlder의 restore 호출을 제거한 mutation 빌드 0, 시험 1(기대 실패); 기존 직접 호출 3개 통과/View만 실패. stderr 확인 시 Swift -5, restore_changed_page_or_semantics. 정상 제품 소스/바이너리는 교체하지 않았다. scan·AST·diff 0, 동결 semantic 불변. 자체 점검이다.
- 한계: 네 짧은 글의 상단 wheel dispatch 시험이다. 긴 문서에서 실제 스크롤 이동→새로운 연속 퇴거→복원 전체를 검증했다고 주장하지 않는다. content 조각 대기/새 pin 교체 중첩과 해당 mutation, A5 활성 렌더 예산/셀 재활용, A6 비동기 capture, A7 첨부 총량·파일 pin·정지 중 정리 및 최종 소비자 감사가 남는다. 제품 변경이 없어 AT91은 반복하지 않았고 체크포인트 22 증거를 유지한다. 활성화/legacy 제거 미실행. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 23 — 복원 편집·context 취소 경합

- 기준 `89bbd0866e75a26b1a0c385f9b56d9a7582c5363` → `dd1d89f6e1ba4d30dc7efea8cd6f9739f34d1c08`, 배정 브랜치 clean. historyMode:false 유지.
- 이전 operation의 content 대기 오류가 새 operation의 임시 pin을 해제할 수 있는 경로를 수정했다. 복원 catch는 operation과 pin ID가 모두 일치할 때만 정리하며 stop/input 세대 교체 시 이전 pin을 해제한다. 원래 Coordinator 책임 안의 변경이다.
- 실제 서버 조회 결과를 보관한 뒤 Journal edit/WS를 먼저 전달하고 앱의 수신 신호까지 기다려 응답을 해제했다. 오래된 응답은 restore_changed로 거절되고 퇴거 기록/본문 부재를 유지하며 retry 후 최신 편집 본문을 확인했다. 다른 변형에서는 같은 대기 중 회원 상태를 바꿔 context/operation을 교체한 뒤 응답을 해제하고 새 context에서 최신 본문 복원을 확인했다. HTTP/WS/인증/Journal은 실제이고 응답 지연만 주입했다.
- [증거](evidence/task04-restore-races/checks.json): 최종 전체 Swift 제품 소스 포함 별도 하네스 빌드 0, 작은 실제 경로 23개 통과, 가짜 홈 scan·Python AST·diff 0. 편집만 추가한 중간 22개 통과 로그도 보존. 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 한계: 이번 context 시험은 resolve 응답 지연 경계다. content 조각 대기와 새 pin 교체의 직접 중첩 시험 및 mutation은 미실행이다. View/렌더 변경이 없어 기본 AT91을 반복하지 않았으며 그 근거는 체크포인트 22다. 물리적 상단 재스크롤→연속 퇴거→복원 View 통합, A5 활성 렌더/셀 재활용, A6 비동기 capture, A7 첨부 총량·파일 pin·정지 중 정리가 남는다. 완료/활성화 선언 없음. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 22 — 퇴거 본문 인증 복원

- 기준 `7412ef0fe149c34976de9b3b5f6cfaa334d3642c` → `89bbd0866e75a26b1a0c385f9b56d9a7582c5363`, 배정 브랜치 clean. historyMode:false 유지.
- Model은 퇴거 시 본문 없이 ID/key/original seq만 세션 파생 상태로 보관한다. 복원/명시 삭제/방 삭제/세션 초기화에서 정리하며 오래된 thread 삭제가 더 최신 revision의 퇴거 기록을 지우지 않는다. 일반 본문·페이지 cursor·집계의 권위는 그대로다. 세션 메타데이터 전체 byte 상한은 아직 계측하지 않았다.
- Coordinator.restore는 가장 가까운 이전 퇴거 ID 하나를 기존 인증 resolve(limit:1)로 조회한다. operation/session/context와 행 key/revision 검증을 거치며 contentRef는 기존 조각 경로를 사용한다. missing은 삭제로 처리하지 않고 retryable 실패로 남긴다. stale 응답으로 복원되지 않으면 restore_changed를 표시한다. messagePages.next/complete를 초기화하지 않는다.
- 복원 본문 하나를 다음 viewport pin 변경까지 임시 pin한다. 고정 root/현재 화면 pin과 함께 기존 예산 초과 관측에 포함된다. View 상단 요청은 열린 스레드의 보이는 답글보다 앞선 퇴거 본문을 먼저 요청하고, 별도 다시 불러오기 버튼도 제공한다. 실패/retry는 기존 Coordinator 표시 경로를 사용한다.
- [증거](evidence/task04-evicted-restore/checks.json): 최종 별도/기본 Swift 빌드 0, 작은 실제 경로 21개 통과, AT91 전체 0. 새 시험은 실제 Journal의 네 글과 주입된 두 본문 예산으로 퇴거·고정 root 보존·커서/읽음 불변·연속 요청 서버 조회 1회·실제 thread 삭제 뒤 퇴거 기록 제거와 복원 거절을 확인했다. 부하 시험이 아니다. 가짜 홈 scan·AST·diff 통과, 동결 semantic 불변. 자체 점검이다.
- 미완료: 물리적 상단 스크롤→연속 퇴거→복원의 View 통합 반복 및 취소/편집 경합·mutation, A5 활성 렌더/셀 재활용, A6 비동기 capture, A7 첨부 총량·파일 pin·정지 중 정리. 이 검증과 전체 소비자 감사 후 활성화/legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 21 — 스크롤 모드 경계·측정 캐시 mutation

- 기준 `9dd22db10292332d1ec58996dd200bced7669fd8` → `7412ef0fe149c34976de9b3b5f6cfaa334d3642c`, 배정 브랜치 clean. historyMode:false 유지.
- NativeThreadList.show의 내부 모드 인자를 historyMode로 통합했다. history는 보이는 메시지 ID/offset을 유지하고 legacy는 기존 하단 거리를 유지한다. 본문 제거 시 지연 사본 해제는 history에만 적용한다. 변경된 호출자와 하네스를 함께 전환했다.
- 기존 AT91 기대값을 변경하지 않고 실패를 해소했다. history에서 아래쪽 내용 증가와 앞 페이지 삽입 뒤 메시지 offset 오차 <1 point를 추가 검사했다. 첫 시험의 accessory ID 혼동(133)과 시험 이미지 자원 부재(1)는 수정·보존했다. 자원은 기존 build.sh의 복사/sips 방식으로 비추적 .build 안에만 준비했고 운영 설치하지 않았다.
- [증거](evidence/task04-anchor-scope/checks.json): 최종 기본/별도 Swift 빌드 0, AT91 전체 0, 작은 실제 경로 20개 통과. 임시 소스 사본에서 측정 캐시 weak를 strong으로 바꾼 mutation 빌드 0/실행 133이며 measurement_retains_body로 실패했다. 제품 소스와 정상 바이너리는 mutation 동안 바꾸지 않았다. 가짜 홈 scan·diff 통과, 동결 semantic 불변. 자체 점검이다.
- A4의 스크롤 모드 회귀만 해소했다. trimHistoryBodies는 아직 본문 제거 뒤 messagePages.next/complete를 갱신하지 않으며 loadOlder는 목록 cursor만 요청한다. 따라서 퇴거 구간 재조회·복원은 미완료다. 단순 cursor 초기화는 pinned root와 중간 빈 구간을 구별하지 못하므로 사용하지 않는다. 삭제와 구별되는 퇴거 구간/anchor 메타데이터를 Model의 파생 상태에 두고 Coordinator의 인증 조회→현재 context/revision 검증→View 위치 복원으로 연결해야 한다.
- 남은 범위: A4 복원, A5 활성 렌더 예산/실제 셀 재활용, A6 비동기 capture, A7 첨부 총량·진행 중 파일 pin·정지 중 정리. 전체 소비자 감사와 관련 회귀 후 활성화/legacy 제거. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 20 — 렌더 본문 수명 정리 (부분 완료)

- 기준 `ec2771c3f7f6b4866c499c0b84ff6f6493bf834b` → `9dd22db10292332d1ec58996dd200bced7669fd8`, 배정 브랜치 clean. historyMode:false 유지.
- NativeThreadCard 측정 캐시는 본문을 weak로 참조하고 최대 256개의 숫자 메타데이터만 보관한다. 숨긴 TextKit 본문·링크/버튼/stack 콜백과 재사용 행의 본문·accessory를 해제한다. history 목록에서 본문이 제거되면 wheel 지연 snapshot을 즉시 비워 제거된 사본을 계속 보관하지 않는다. 일반 갱신의 기존 지연은 유지한다.
- [증거](evidence/task04-render-lifetime/checks.json): 별도/기본 Swift 빌드 및 작은 실제 경로 20개, 카드 회귀 통과. 스크롤 AT91은 변경 전 기준 소스와 변경 후 모두 같은 하단 거리 유지 단정에서 실패했다. 전체 회귀 통과가 아니며 A4의 anchor 적용 범위와 함께 해결한다. 가짜 홈 scan·diff 통과. 자체 점검이며 독립 검증 아님.
- A6 확인 범위: composer는 별도 drafts에 저장하고 marked text를 보존한다. 파일 선택 modal은 URL, 섹션 삭제 modal은 메타데이터를 사용한다. 체크리스트·첨부·체크박스 콜백은 메시지를 캡처하며 이번에는 숨김/재사용 시 해제했다. 실행 중 Task의 메시지 수명 및 편집 전환 경합은 아직 검증하지 않았다.
- 남은 작업: A4 퇴거 구간 재조회와 안정 anchor, legacy 하단 거리/history anchor 적용 범위 및 AT91 실패 해소; A5 활성 렌더 사본 예산·mutation·실제 셀 재활용 검증; A6 비동기 capture 감사; A7 첨부 총량·진행 중 파일 pin·정지 상태 정리. 전체 소비자 감사·관련 회귀 후 활성화/legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 19 — 단체방 제어·미로딩 첨부 링크

- 기준 `32986a39d09225e3e49029426f2f8109e59448fe` → `ec2771c3f7f6b4866c499c0b84ff6f6493bf834b`, 배정 브랜치 clean. historyMode:false 유지.
- 서버 summary.activity에 전체 Journal의 마지막 직원·미완료 스트리밍/생각 중 여부·직원 글 원래 시각 최댓값을 추가했다. schema와 Swift 행 검증/표시 모델을 전환했다. controlRecipient·working·interruptions가 history에서는 부분 timeline을 사용하지 않는다. typing 및 명시적 stopped 대상 우선순위를 유지하고 bubble·sendText·/stop은 인증 resolve의 최신 요약을 사용한다.
- 인증 첨부 metadata는 기존 registered 조회의 삭제·경로·직원 확인을 공유한다. 앱은 16KiB 상한·descriptor/날짜·generation 검사 후 기존 open/download/HEAD 흐름으로 연결한다. body cache 부재가 첨부 링크 실패 원인이 되지 않는다. 내부 경로와 owner는 응답하지 않는다. 공개 계약은 schemas/files.md.
- [증거](evidence/task04-controls-files/checks.json): 전체 Swift 빌드 0, 작은 실제 gate/Swift/AppKit 20개 통과, 서버/방/스레드 회귀 46개 통과. 마지막 직원 선택을 첫 직원으로 바꾼 mutation은 실패했고 원복 후 강화한 최종 activity 시험 통과. 최초 앱 시험 19통과/1실패는 시험 URL이 /v1/ws 뒤에 파일 경로를 붙인 오류로 수정·보존했다. 가짜 홈 scan·AST/JSON/정적·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남은 범위: A4 퇴거 후 상단 재스크롤 복원·안정 anchor, A5 렌더 사본/측정 캐시 byte 예산, A6 편집/modal capture 감사, A7 첨부 총량·정지 중 정리. 전체 소비자 감사·관련 회귀를 거쳐 활성화와 대체 legacy 제거를 수행한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 18 — 미로딩 답장·새 글 의도

- 기준 `5b16389f5d36e9ef7780b23f40c4e9fac42b9983` → `32986a39d09225e3e49029426f2f8109e59448fe`, 배정 브랜치 clean. historyMode:false 유지.
- history 전송의 새 글 여부는 명시적 새 작성 대상 생성으로 결정한다. 실패 기록·초안 복원·재시도·followup에서도 본문 부재로 의도를 바꾸지 않는다. bubble의 timeline 존재 guard는 기존 인증 resolve(limit:1) 확인으로 대체했다. 기존 스레드는 session/epoch/context/live through와 root key/revision을 확인하며 조회 본문을 resident/cache에 넣지 않는다. 첨부 전송 후에도 재확인한다.
- 실제 gate/Swift 경로에서 미로딩 1:1 bubble 답장, 조회 오류 후 기존 답장 의도 보존·초안 복원·같은 스레드 재시도, 명시적 새 글의 별도 스레드를 확인했다. resolve 오류만 주입했고 외부 직원 실행은 no-op 대역이다. 실제 인증·HTTP·WS·Journal은 우회하지 않았다.
- [증거](evidence/task04-send-intent/checks.json): 전체 Swift 소스 빌드 0, 작은 실제 경로 19개 통과. timeline 기반 newPost mutation은 reply_misclassified로 실패(-5, pytest 1), 원복·재빌드 후 해당 시험 통과. 가짜 홈 scan·정적 개인값·AST·diff 0. TASK-01 semantic 불변. 자체 점검이며 독립 검증 아님.
- [감사](consumer-audit.md) A1은 1:1 경로만 확인했으며 단체방 controlRecipient의 마지막 직원 선택은 아직 부분 timeline 의존이다. working/interruptions와 /stop의 의미도 함께 전환한다. A3 미로딩 첨부 링크, A4 퇴거 후 재스크롤 복원, A5 렌더 사본 예산, A6 편집 capture 감사, A7 첨부 캐시 상한·정지 중 정리가 남았다. 전체 소비자 회귀 후 활성화·legacy 제거한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 17 — 첨부 수명·receipt 경계·소비자 감사

- 기준 `c1ff1534e749a36c70da5bdb617d4c67939d2a83` → `5b16389f5d36e9ef7780b23f40c4e9fac42b9983`, 배정 브랜치 clean. historyMode:false 유지.
- GateHTTP는 history 접근 generation 변경 시 전용 cache/history-files를 물리 제거한다. Controller 수신/활성 timer 및 명시적 업로드·다운로드 진입에서 확인한다. 정리 실패는 표시하고 transfer 진입에서는 throw하며 성공 전 stamp를 갱신하지 않는다. Downloads·legacy cache는 보존한다. 정지 중 연결만 끊긴 경우 다음 확인까지 남을 수 있고, 동일 session 총량 제한은 미검증이다.
- 실제 서버 stage 완료 응답을 지연한 뒤 thread 삭제 또는 재접속을 주입했다. 늦은 결과는 unavailable로 거절되고 owner message가 기록되지 않으며 원래 업로드 파일은 보존된다. 기존 다운로드 시험은 삭제 후 임시 파일 제거와 사용자 Downloads 보존까지 확인한다.
- receipt not_found는 pending/실패 없음 유지 후 늦은 실제 수락으로 해소한다. deleted는 자동 실패나 재전송 없이 pending을 정리한다. 인증된 실제 receipt 조회 결과를 관측하고 전송 요청이 한 번인지 확인했다. 외부 직원 실행만 대역이다.
- [증거](evidence/task04-file-lifecycle/checks.json): 최종 전체 Swift 소스 빌드 0, 작은 gate/Swift/AppKit 실제 경로 18개 통과. 첫 신규 guard 문법 빌드 실패와 receipt 하네스 분기 오류의 2개 timeout을 보존하고 수정했다. 가짜 홈 개인값·AST/정적·diff 0, TASK-01 semantic 불변. 자체 점검이며 독립 검증 아님.
- [소비자 감사](consumer-audit.md)에 A1–A7을 기록했다. 다음은 미로딩 답장/전송 의도/첨부 링크의 timeline 의존, eviction 후 cursor 소진·재스크롤 복원, 렌더 측정 cache·보관 사본을 수정·검증한다. 이 문제를 해결하기 전 활성화하지 않는다. 관련 회귀 후 history 기본 활성화·대체 legacy 제거를 같은 대화에서 수행한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 16 — resident 예산·receipt·Sidebar 상태

- 기준 `aaa7902e665ea4f184a11e147c7b0e93d605ffd7` → `c1ff1534e749a36c70da5bdb617d4c67939d2a83`, 배정 브랜치 clean. 제품 historyMode:false 유지.
- HistoryResidentBudget는 본문의 JSON 직렬화 크기 기준 5MiB(10×512KiB), 500개를 제한하고 최근 수신/변경 순서로 화면 밖 본문을 제거한다. 이는 실제 RSS/AppKit layout 메모리 측정이 아니다. 화면의 visible anchor ID, 명시적으로 연 원문 anchor, 선택한 root는 pin한다. viewport/선택 교체 시 pin을 바꾸고 초과 본문을 제거한다. pinnedBytes/excessBytes는 예외를 숨기지 않고 조회 가능하다. 단일 큰 표시 본문·렌더 사본의 실제 메모리 예산은 아직 미검증이다.
- Sidebar Item/Row에 unknown/updating/ready 표시 상태를 연결했다. unknown에서는 부분 숫자 badge를 숨기고 ?/집계 확인 중을 표시한다. 기존 집계가 있으나 갱신 중이면 ↻/집계 갱신 중을 표시하며 timestamp 정렬은 유지한다. tooltip·접근성에도 반영했다.
- receipt 시험은 실제 send→Journal 기록→owner echo 유실→WS 재접속→인증 receipt 조회→pending 제거→동일 ACK 두 번을 확인한다. 서버 글/외부 실행 호출은 하나다. HTTP/WS/인증/기록/receive는 실제이며 Hermes handle_message 실행 경계만 기록용 대역이다. 기존 Hermes runner fixture는 dispatch가 0건이어서 첫 시험/대기 시험이 실패했고 로그를 보존했다. 그 경계 전체의 실행 검증을 주장하지 않는다. receipt 제품 로직은 수정 없이 시험으로 확인했다.
- [증거](evidence/task04-resident/checks.json): 최종 Swift 전체 소스 빌드 0, 작은 실제 경로 14개 통과, 캐시+resident bytes/count/pin/해제 시험 0. pin 무시 mutation -5 기대 실패(첫 mutation 작성 오류는 별도 기록). 개인값 가짜 홈·신규/변경 소스 정적 검사·diff 0, 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 남은 작업: 첨부 cache 물리적 만료/정리와 업로드 중 세션/삭제 경합, resident eviction 후 재스크롤 복원·렌더 보관 사본·편집 pin 소비자 감사, 전체 소비자 감사, 작은 실제 경로 시험과 관련 회귀 후 history 활성화·대체 legacy 제거. receipt not_found/deleted 경계의 앱 시험 보강 여부도 확인한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 15 — 전송 경합·본문 캐시 무효화

- 기준 `5d55dd6e3d3998a3bb24cc1208cb20565f785b1a` → `aaa7902e665ea4f184a11e147c7b0e93d605ffd7`, 배정 브랜치 clean. historyMode:false 유지.
- 인증된 파일 응답의 실제 byte 전송을 시험에서 일시 정지하고 thread 삭제 수신/WS 재접속 완료 후 재개했다. 늦은 결과는 history 파일 cache와 Downloads에 게시되지 않으며 재접속 후 새 요청은 성공한다. 인증·등록·HTTP·WS는 실제 경로이고 지연만 고장 주입했다. 업로드 도중 경합은 미검증이다.
- HistoryCache manifest에 선택적 room/thread를 보관하고 live message/edit/state/delete는 ID, thread 삭제·room 변경/삭제는 범위 단위로 오래된 복사본을 제거한다. 더 최신 revision은 보존하고 scope 없는 이전 manifest 행은 범위 변경 때 보수적으로 폐기한다. 새 contentRef도 오래된 본문을 무효화한다. 이는 재생성 가능한 파생 cache이며 원본 추가가 아니다.
- 응답 페이지는 index를 한 번 저장한다. 중간 오류에도 성공한 변경을 manifest에 반영하며 본문 파일은 개별 atomic 쓰기다. 본문 없는 조회도 기존 캐시를 읽어 권한/존재의 원본으로 쓰지 않는다. 디스크 32MiB/500개 한도는 기존대로이며 resident byte/pin은 아직 남았다.
- [검증 증거](evidence/task04-cache-invalidation/checks.json): 전체 Swift 소스 빌드 0, 작은 실제 gate/Swift/AppKit 시험 13개 통과, 캐시 재시작/범위/revision/배치 오류 시험 통과. 무효화 제거 mutation은 assertion으로 실패(-5)했다. 개인값 가짜 홈·변경 소스 정적 검사·diff 0. 동결 semantic 불변. 자체 점검이며 독립 검증 아님.
- 다음: resident bytes/pin, receipt 재접속/중복 ACK, Sidebar unknown/updating, 소비자 감사, 작은 시험 후 history 활성화와 대체 legacy 제거. 첨부 cache의 물리적 만료/정리와 업로드 경합도 남은 위험으로 검토한다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 14 — history 첨부 권한

- 기준 `6a7a96c84d398051cc7d4156df859f88f0520ba0` → `5d55dd6e3d3998a3bb24cc1208cb20565f785b1a`, 배정 브랜치 clean. historyMode:false 유지.
- history 첨부 다운로드/열기는 LocalStore.hasFile/records를 사용하지 않고 기존 인증 GET과 후속 HEAD 등록·크기 확인으로 게시한다. 서버 주소·계정·연결 epoch·삭제/첨부 변경 revision을 검사한다. 업로드도 전송 전/응답 후 같은 접근 상태를 검사한다. legacy 분기는 최종 전환까지 유지한다.
- 첨부 임시 cache는 historyIdentity(address+회원 또는 페어링 identity) SHA-256 namespace로 분리한다. 썸네일 접근 generation 변경 시 폐기하며 늦은 응답은 새 화면에 게시하지 않는다. Downloads의 사용자 파일 자체는 삭제하지 않는다.
- 검증: 별도 전체 Swift 소스 빌드 0, 실제 gate/Swift/AppKit 작은 시험 10개 통과. 신규 시험은 legacy records가 비어 있고 첨부 본문이 로딩되지 않은 상태의 다운로드/저장, 잘못된 방 거절, thread 삭제 후 기존 저장본 재열기 거절을 확인한다. 가짜 홈 개인값 검사·변경 파일 정적 검사·diff 검사 0. 동결 TASK-01 semantic 불변. [증거](evidence/task04-files/checks.json).
- 자체 점검이며 독립 검증 아님. 전송 도중 삭제/재접속 고장 주입·전체 회귀·부하·운영 설치·푸시는 미실행. 다음은 전송 중 취소 시험과 live body cache 무효화·resident bytes/pin·배치, receipt 재접속/중복 ACK, Sidebar unknown/updating, 소비자 감사와 활성화/legacy 제거다. 부하 재실행·운영 설치·푸시 금지 유지.

## 직접 구현 체크포인트 13 — 말풍선 상태·원문 조회

- 기준 `f1fc42526191872e6e2a40e255c2c6e16691fba0` → `6a7a96c84d398051cc7d4156df859f88f0520ba0`, 배정 브랜치 clean. 제품 history 기본값은 false다.
- 인증된 `message_state`는 최대 50개 ID의 존재·삭제·원래 순번·revision·읽음·표시 적격 상태만 반환한다. 홈 필터 밖도 인증된 방이면 포함하고 권한 밖 ID는 missing으로 감춘다. 회원 context 미준비는 409다. schema와 앱 행 검증을 함께 추가했다.
- HistoryBubbleResolver가 리마인더·질문·현재 알림의 전역 상태를 확인하고 실제 표시할 질문/리마인더 최대 두 본문만 기존 resolve/contentRef로 가져온다. session/context/live through 변경 시 결과를 버리며 missing/실패는 삭제로 소비하지 않는다. 별도 영구 원본이나 회원 상태 쓰기는 없다. 실패는 말풍선에 표시하고 대화 다시 열기/새 context에서 다시 조회한다.
- BubbleReveal은 전역 상태로 읽음·삭제·음소거/생각 중 due 정리를 하고 서버 순번으로 질문 후보를 선택한다. 부분 본문이 더 오래된 미로딩 질문을 추월하지 않는다. 열람한 질문 억제 상태는 body eviction에도 유지한다. 원문 링크·CalendarMatch는 전체 본문과 원래 메시지 날짜를 사용한다.
- AppDelegate의 history 답장 대상은 timeline 존재 여부 대신 서버 summary·확인된 메시지·현재 typing을 사용한다. 이미 선택된 대상은 조회 중 보존하지만 방 권한 상실/확인된 thread 삭제로 차단한다. legacy 모드는 최종 활성화 게이트 전까지 남긴다.
- 검증: Swift 빌드 0, 서버 31개 및 작은 실제 gate/Swift/AppKit 9개 통과. 실제 미로딩 리마인더 조회 후 model 본문 수 불변, 링크·CalendarMatch 버튼, 질문 표시/열람 억제를 확인했다. 권한 필터 mutation은 외부 방 노출 단정에서 실패했고 원복 후 통과했다. 첫 빌드 actor 오류와 첫 앱 시험의 감소 불가능한 읽음 fixture 오류 및 수정 근거도 보존했다. [증거](evidence/task04-bubble-resolve/checks.json).
- 가짜 홈 개인값 검사·변경 파일 AST/JSON/개인값 패턴·diff 검사 0. TASK-01 semantic SHA-256 불변. 자체 점검이며 독립 검증 아님. 전체 회귀·실제 펫 창을 통한 AppDelegate 수동 조작·큰 규모 예산·부하·운영 설치·푸시는 미실행이다.
- 남은 작업: 첨부 권한/LocalStore.hasFile, live cache 무효화·resident bytes/pin·배치, receipt 재접속/중복 ACK, Sidebar unknown/updating, 최종 소비자 감사·history 활성화·대체 legacy 제거. 알림 metadata 규모와 표시 본문 byte 예산 검증도 남았다. 같은 대화에서 직접 계속하며 부하 재실행·운영 설치·푸시 금지를 유지한다.

## 직접 구현 체크포인트 12 — 말풍선 부분 본문 보존

- 기준 `ada32b2392649d2f737f01fd10674375a3b4e5f5` → `f1fc42526191872e6e2a40e255c2c6e16691fba0`, 배정 브랜치 clean.
- BubbleReveal에 snapshot baseline/live through와 명시적 삭제 집합을 전달한다. 과거 본문 추가 로딩·재접속은 새 답변 이벤트가 아니며, 캐시 부재로 현재 말풍선이나 리마인더를 제거하지 않는다. 미로딩 due 항목은 보존하고 로딩된 다른 due 항목을 막지 않는다. 원문 링크·CalendarMatch 코드는 유지했다.
- Model의 revision 검사 후 HTTP tombstone/live delete만 삭제 집합을 갱신한다. 질문의 로컬 열람 억제 집합도 전체 질문 ID로 유지하여 본문 eviction으로 초기화하지 않는다.
- 검증: 전체 제품 소스 포함 별도 Swift 빌드 0, 작은 실제 경로 9개 통과, 가짜 홈 개인값 검사 0, diff 검사 0. 증거 [checks](evidence/task04-bubble-preservation/checks.json). 동결 TASK-01 의미 증거 불변. 자체 점검이며 독립 검증 아님.
- **부분 구현**: 미로딩 리마인더/질문을 표시하기 위한 서버 상태·본문 resolve, 전역 readIDs 판정, thread 삭제 및 timeline 기반 inline reply target 이관은 아직 남았다. 이번 수정은 캐시 부재에 의한 잘못된 삭제를 막는 경계다. 원문 링크는 전체 본문 전달 시험으로 확인했지만 CalendarMatch 회귀·mutation check는 이번에 실행하지 않았다.
- 다음: 같은 대화에서 위 서버 확인 경로를 먼저 연결하고 첨부/hasFile, live cache·resident bytes/pin·배치, receipt 재접속/중복 ACK, Sidebar unknown/updating을 계속한다. `historyMode:false` 유지, 활성화·legacy 제거 미완료. 부하 재실행·운영 설치·푸시 금지 유지.

# 설계 인계 v4: TASK-03 / 제한 조회 서버 계약

## 칸·원본·쓰기 주체·수명

[design의 칸 표](design.md#칸원본쓰기-주체수명)를 따른다. 기록장만 대화 원본이며 새 영구 자료 저장소는 없다. 조회는 문, 계약은 schemas, 부분 cache는 앱, 회원 상태 쓰기는 기존 허브 경로다.

## 직접 구현 진행 위치 — 체크포인트 11

현재 커밋 `ada32b2392649d2f737f01fd10674375a3b4e5f5`, 배정 worktree clean. `questions scope:home` 서버 표시 조회와 IslandModel 입력을 연결했다. employee·asked·confirm 부재 전체를 seq 순서로 반환하며 notices와 달리 답변/생각 중/숨김/읽음 조건으로 제외하지 않는다. 앱은 전체 페이지를 원자 적용하고 최초 준비 전 이벤트 기준을 만들지 않는다. Island 새 답글 기준은 로딩된 본문 최대 seq 대신 live seq를 쓴다. [evidence/task04-island/checks.json](evidence/task04-island/checks.json): Swift 빌드, 서버 30개, 실제 gate/Swift/AppKit 9개 시험 통과(자체 점검).

**제품 historyMode:false 유지.** 다음은 AppDelegate.refreshPetActivity/BubbleReveal 전환이다. Bubble은 전체 messages의 존재/삭제·readIDs로 reminders를 정리하고 현재 reply 원문으로 링크/CalendarMatch를 계산하므로 일부 캐시 부재를 삭제로 처리하면 안 된다. 알림 질문/리마인더/새 답글 후보의 표시와 명시 body 조회를 분리하되 기존 의미를 보존한다. bubbleReply target의 timeline 부재 검사도 전환해야 한다. Island의 표시 Question을 ConversationMessage로 변환하지 않는다. 첨부/hasFile, live cache 무효화·resident bytes/pin·배치, receipt 재접속/중복 ACK, Sidebar unknown/updating, 활성화/legacy 제거가 남았다. 전체 질문/알림 메타데이터 규모별 예산은 미검증. 같은 대화 직접 구현, 부하 재실행·운영 설치·푸시 금지 유지.

## 사용자 역할 변경 — 직접 구현·시험

사용자가 ‘제품 구현·시험까지 직접 진행’을 명시적으로 선택했다. 기존 기획 대화가 구현·자체 시험을 직접 수행한다. 이전 승인 기록 불일치로 인한 자동 역할 왕복은 종료하고, 아래 TASK-03부터 순차 진행한다. 독립 계획 검토를 수행했다고 기록하지 않으며 자체 점검과 독립 검증을 구분한다. 부하 재실행·운영 설치·푸시 금지와 제품 완료 조건은 유지한다. 변경은 배정 구현 worktree에만 한다.

## 이전 자동 인계 경계 (사용자 역할 변경 전 기록)

검토 4회: 검토 요청이 구현 역할로 재전달됐고 현재 도구에 검토 단계 전환 기능이 없다. V-HH-04가 해소될 때까지 자동 인계를 input으로 대기한다. 사용자가 검토 경로를 마련하거나 별도 검토 결과를 제공한 뒤 기획 담당이 현재 계획과 대조한다. 동일 미승인 인계를 반복 실행하지 않는다.

검토 3회에서 승인 기록 불일치(V-HH-04)를 확인했다. 다음 전달 대상은 구현 담당이 아니라 **현재 TASK-02/TASK-03 문서 묶음의 계획 검증 단계**다. 기존 TASK-01 해시의 APPROVED는 재사용하지 않는다. 현재 계획 검토 결과와 제품 실행 승인이 확인되기 전에는 아래 구현 순서를 시작하지 않는다. 호스트가 새 검토를 지원하지 않으면 동일 미승인 인계를 반복 전달하지 말고 그 제한을 기획 담당에게 보고한다. 상세 판정은 [verdict 검토 3회](verdict.md)를 따른다.

TASK-02 설계 작성 완료, 계획 검증·사용자 승인 대기. 이 인계가 승인되어 전달되면 **TASK-03 서버 계약과 작은 검증만** 수행한다. 아래 TASK-01 인계는 완료 이력이다. 부하 재실행 금지는 승인된 TASK-03에서도 유지한다.

0. 기준: `55fb8a56ebbd30752d19aa8160d852d498be58f3`, 배정 브랜치 `role-workflow/23-d84e08ca`. spec v2/design v3/protocol v1/수락 v3/tasks v4. 시작 때 HEAD·clean 확인, 다르면 영향 보고 후 기준 확정. 공식 문서는 기획 폴더의 작업 ID 경로를 사용하고 worktree에 별도 문서 원본을 만들지 않는다.
1. 읽을 원본: [ARCHITECTURE](../../ARCHITECTURE.md), [spec](spec.md), [design](design.md), [protocol](protocol.md), [tasks](tasks.md), [수락 시험](../../../tests/acceptance/HEJO-HISTORY.md), [검토 2회](verdict.md), [소비자 조사](impl-report.md). 기존 성능 브랜치 전체 통합 금지, 결정 근거는 design GAP 처리다.
2. 목적·완료: 제한 HTTP 조회와 snapshot/live 경계를 구현하고 기존 앱 호환·읽음/검색/알림 의미를 작은 실제 경로 시험으로 입증한다. 이것은 제품 전체 완료나 맥북 개선 성공이 아니다.
3. 유지: journal 형식/기존 원본 쓰기/회원 상태 저장 계약/첨부 권한/주소 경계/기존 command 의미. 기존 adapter/telegram/rooms/local 내부 기능을 고치지 않는다. 별도 리스너·허브 대화 복제 금지.
4. 구현 순서: (a) 명세와 일치하는 HTTP/WS schema 및 요청 검증, (b) Journal recover/commit에서 재생성·갱신되는 메모리 projection, (c) 인증된 context/query/content·커서 수명·제한 응답, (d) 새 모드 원자 welcome/live 및 구 모드 replay 유지, (e) 실제 loopback HTTP/WS와 동결 oracle 의미 비교. 필요한 필드 타입·required·enum은 protocol 의미대로 schema에서 엄격히 닫고 fixture를 검증한다. 의미 변경/표준화 불가능한 검색 locale 차이는 임의 근사하지 말고 차이와 대안을 보고한다.
5. 허용 파일: tasks TASK-03에 열거한 제품·schema·gate 시험. oracle 관측에 꼭 필요할 때만 `app/Tests/HistoryQueryOracle*` 및 `gate/tests/history_query_oracle*` 신규 companion을 허용한다. 기존 HistoryBaseline 6파일·바이너리·증거는 수정 금지. Swift companion은 별도 플래그/진입점, AppMain/TestMain 제외, 제품 소스 불변·기본 빌드 비간섭을 입증한다. 기존 runner 수정은 필요 시 새 gate 시험 등록만; load runner 활성화 금지.
6. 위험·롤백: 고위험 인증/동시성/의미 이관. 임시 가짜 HERMES_HOME·명부·loopback만 사용하고 외부 통신 대역을 고정한다. 서버 인덱스는 폐기·재구성 가능, 원본/설정 변경 없음. 배포하지 않으므로 운영 재시작/롤백 실행 없음. 제품 변경 철회 시 신규 코드만 되돌리며 journal·기존 증거를 삭제하지 않는다.
7. 검증: 기존 환경 매핑 `app/.build/history-baseline-env.sh`를 확인하고 비밀/운영 파일을 읽거나 환경을 새 설치하지 않는다. `"$HEJO_PYTHON" -m pytest gate/tests/test_history*.py` 및 기존 `gate/tests` 회귀를 임시 홈에서 실행하고 실제 실행된 파일/명령을 보고한다. 외부 접근/운영 쓰기가 있는 시험은 실행 전 격리 여부를 확인한다. AT-HH-08의 oracle은 작은 의미 자료만 실행하고 새로운 evidence/task03에 비교 원본/명령/종료코드/해시를 남긴다. 기존 runner가 부하를 포함하면 그 부분을 실행하지 않고 제외 이유를 명시한다.
8. 정적 검사: 소유 변경 diff --check, JSON schema 검증, 신규 파일 포함 정적 개인값 검사. scan_private는 HEJO_PYTHON과 가짜 --home으로 실행하며 검사 범위의 한계를 보고한다. source/binary/fixture·명령·환경 버전 및 실제 종료코드를 impl-report에 추가한다. 하네스/스키마만 성공하고 HTTP/WS 실제 경로를 생략한 결과는 완료가 아니다.
9. 병렬 갈래: 없음(독립 3갈래 미만, schema→projection→실제 경로 비교 선행 의존). 서버 구현 후 앱에 자동 착수하지 않는다. 원래 소비자별 응답과 비교 증거를 보고하여 기획 담당이 TASK-04 인계를 작성한다.
10. 금지/남은 게이트: 부하/warm-up/1k·10k·긴 스레드 재실행, 제품 앱 수정, 운영 접근/설치, 본체/ddots 변경, git push 금지. 작은 검색 한도 fixture 201개는 정적 의미 시험만 허용. TASK-04·05 및 맥북/부하/푸시 게이트는 미완료다. 기준 브랜치 통합이 필요하면 host 규칙대로 별도 merge·충돌 검토·재시험 계획을 받는다.
11. 보고: 검증한 전체 커밋, 기준 대비 파일 목록, 실제 결과와 미실행을 구별한 impl-report, evidence/task03를 제출한다. commit은 배정 worktree/브랜치에서만 수행하며 다른 작업의 변경을 포함하지 않는다. 결과는 result로 반환하고 직접 push/설치하지 않는다.

## 게이트 상태

이번 계약은 기획 확정 제안이다. G1/G2/G4 근거를 위 문서로 갖췄으며 G3 사전 계획 검증 및 제품 변경 승인은 대기다. 승인 전에 제품을 변경하지 않는다. TASK-01 기존 APPROVED를 새 제품 계약의 승인으로 재사용하지 않는다.

---

# 완료된 TASK-01 인계 이력 (현재 실행 지시 아님)

# 설계 인계: TASK-01 / 채팅 부분 로딩 비교 기준

## 현재 경계 — TASK-01 수락, TASK-02 기획

검토 2회에서 V-HH-01을 해소했고 TASK-01 결과를 수락했다. 구현 커밋 `55fb8a56ebbd30752d19aa8160d852d498be58f3`와 동결 의미 기준은 유지한다. 아래 V-HH-01 지시는 완료된 이력이며 반복 실행하지 않는다. 다음은 기획 담당의 TASK-02 계약 확정이다. 새 제품 인계가 나오기 전 구현 담당의 추가 작업은 없다. 모든 부하 재실행 금지는 그대로다. 현재 판정·직접 증거는 [verdict](verdict.md)의 검토 2회를 따른다.

## 완료된 보완 지시: V-HH-01 재현 정보 보완

이번 보완은 [verdict](verdict.md)의 V-HH-01만 해소한다. 검토 대상은 `55fb8a56ebbd30752d19aa8160d852d498be58f3`이고 배정 구현 worktree/브랜치를 유지한다. 아래 최초 인계의 전체 부하 실행 지시보다 이 절이 우선한다.

1. 당시 실제 실행에 사용한 기존 Python·모듈 검색 경로·프레임워크 경로를 확인한다. 개인 경로는 추적 문서에 쓰지 않고 배정 worktree의 비추적 `app/.build/history-baseline-env.sh`에 필요한 변수만 명시한다. 자동 설치·활성화·운영 파일 수정·비밀 읽기 명령은 넣지 않는다. 기존 환경이 없으면 사라진 조건을 보고하며 임의 복구하지 않는다.
2. 추적 가능한 환경 영수증에는 Python/OS/아키텍처와 사용한 aiohttp 및 직접 의존 패키지 버전, 필요한 환경 변수 이름, 상대 실행 명령을 적는다. 무관한 전체 환경 변수·개인 경로·토큰은 기록하지 않는다. 실행 전에 필수 import 검사를 수행해 불완전한 환경을 명확히 구분한다.
3. 기존 최종 소스·바이너리를 그대로 사용해 `--semantic`만 실행한다. 새 증거는 `evidence/task01-r1/`에 기록하고 `evidence/task01/semantic.json`의 SHA-256 및 30개 의미 배열과 직접 비교한다. 서로 일치한 새 실행 두 번만으로 기존 동결 기준 일치를 대신하지 않는다. 차이가 있으면 기존 결과를 덮어쓰거나 기대값을 갱신하지 말고 차이를 보고한다.
4. 기존 source/binary hash·작업 전후 상태와 이번 실행 명령/종료코드/환경 영수증을 impl-report에 덧붙인다. 하네스 변경이 불필요하면 코드·새 커밋을 만들지 않는다. 필요한 하네스 수정은 최초 허용 파일에 한정하고 변경 이유·영향·재검증을 보고한다. 제품·schema·기존 시험 runner·다른 작업 파일은 변경하지 않는다.
5. 부하 1k/10k/긴 스레드 및 warm-up 전부 재실행 금지. load.json·복원 소스·기존 기준값을 보존한다. 전체 회귀·빌드 반복은 새 소스 변경 등 근거가 없으면 수행하지 않는다. TASK-02 이후 제품 작업·운영 설치·푸시 대상 확정은 계속 금지한다.

완료 조건: 검토자가 동일 기존 환경을 식별하여 작은 시험을 직접 실행할 수 있고, 동결 결과와 일치하는 새 실행 증거가 있다. 환경 부재로 불가능하면 정확한 차단 증거와 함께 result로 보고한다. 새 사용자 결정 없이 가능한 재현 정보 보완만 수행한다.

0. 기준: `8b873b974d3b4d6df3044f78116b3b4ec79d675f`, spec v1/design·수락 시험 v2/인계 v3, 2026-11-23. 연합개발·계획 검증 켜기 사용자 선택. v2는 사전 검토 APPROVED, v3는 경로 일치·하네스 빌드 조건 보강 후 재검토·호스트 승인 대기. 제품 변경을 허가하는 인계가 아니다.
1. 공식 문서: [ARCHITECTURE](../../ARCHITECTURE.md), `schemas/hejo-wire-v1.json`, [spec](spec.md), [design](design.md), [tasks](tasks.md), [수락 시험](../../../tests/acceptance/HEJO-HISTORY.md). [기존 성능 명세](../../spec/current/hejo-performance.md)는 현재 비추적 작업 자료이며 적용 관계는 GAP-HH-01 조사 대상이다. 현재 코드의 적용 증거로 취급하지 않는다.
2. 요구·수락: REQ-HH-01~05의 비교 기준을 AT-HH-00 절차로 고정한다. 측정 실패·기준 결함·환경 미지원도 원시 증거와 함께 구분하며 기능 개선 성공으로 표현하지 않는다.
3. 유지: 제품 코드·schema·서버 기록·설정·키체인·회원 상태·기존 시험 기대값 전부 무변경. 운영 메시지 발송 없음.
4. 책임·흐름: 가짜 자료 생성 → 실제 기준 문/앱의 격리 실행 → 공개 동작 결과/전송량/화면 응답 계측 → 구현 보고. 제품의 파생 집계 책임은 TASK-02에서 확정한다.
5. 기존 경로: 이번 인계는 모두 유지. 향후 교체 판정은 design 참조. 최적화·캐시 초기화·기존 코드 복사 수정으로 결과를 바꾸지 않는다.
6. 위험·증거: 전체 변경 고위험, TASK-01은 격리된 제품 무변경 시험. 수준 2·3 필요, 수준 4는 후속 맥북 확인. 로그에는 가짜 자료만. 실패 시 격리 프로세스 종료·임시 홈 정리, 원시 로그 보존. 운영 변경이 없으므로 운영 롤백 실행 없음.
7. 성격: 이번은 기준 조사·시험 추가. 후속은 초기 조회 의미 변경, 기존 사용자 동작 보존. 비교 결과를 의미별로 동결한다.
8. 수락 시험: AT-HH-00 명세 작성, 코드/실행/독립 검토 미실행. 기대값 소유권은 기획 담당. 구현자는 기준 실제 결과를 기록하되 기대값 충돌은 보고한다.
9. 범위: tasks의 TASK-01 파일만 생성한다. 기존 시험 runner를 수정하지 않고 별도 하네스 진입점으로 실행한다. 필요 소스는 읽고 컴파일할 수 있으나 제품 변경 금지. 이 작업 문서·신규 시험만 커밋 가능. 다른 비추적 파일을 추가하지 않는다. 병렬 갈래 없음(단일 기준 작업, 독립 갈래 3개 미만). 제품 작업은 TASK-02 이후 새 인계 전 금지.
10. 미확정: GAP-HH-01, 집계/검색 최소 자료 계약, 절대 지연 예산은 TASK-01 조사로 해소할 입력이다. TASK-01을 막지 않으며 제품 구현은 막는다. 실맥북 설치 상태·운영 기록량은 미확인이고 임의 가정하지 않는다.
11. 사용자 확인: 부분 로딩 방향 설명 뒤 연합개발 및 계획 검증 켜기를 선택했다. 최초 계획은 호스트 검토·승인 절차로 전달한다. 운영 접근·배포·원격 쓰기 승인은 포함하지 않는다.

## TASK-01 보고에 포함할 근거

- 실제 기준 HEAD·tree, 작업 전후 제품 diff, 실행 파일/소스/입력/기대값 해시 및 빌드 옵션.
- GAP-HH-01의 적용 커밋·현재 tree 관계와 근거. 기존 성능 작업 파일은 읽기만 하고 임의 통합하지 않는다.
- 모든 messages/records 소비자의 목적, 전체 자료 필요 여부, 대체할 조회 종류, 의미 기준 함수와 시험 위치 표. unread/enterRoom/seedUnseenRooms/notices/assessment/home/search/copy/링크/전송 확인/첨부·삭제를 빠뜨리지 않는다.
- AT-HH-00 원시 결과와 시간 초과 포함 측정 표. 프로파일은 개인 내용 없는 격리 실행만.
- 최소 응답 후보의 예시·정렬/커서/버전·오류/호환·회원 상태 경계와 아직 해결 못 한 항목. 이는 검토 입력이며 제품 계약을 새로 확정하는 권한이 아니다.
- 검사별 명령·cwd·실제 종료코드·변경본·상대 로그 경로. 로그 원본은 작업 evidence/에 가짜 내용으로만 저장한다.
- 신규 하네스 검사, 임시 가짜 HERMES_HOME을 명시한 `"$HEJO_PYTHON" scripts/scan_private.py --home "$history_fixture_home"`, 소유 변경의 whitespace 검사. HEJO_PYTHON은 기존 프로젝트/Hermes 가상환경의 Python을 선택하고 버전·의존성 가용성을 확인한다. 없으면 환경 차이로 보고하며 운영 환경 설치·수정은 하지 않는다. 실제 경로는 로컬 실행에서만 쓰고 추적 로그에는 개인 경로를 남기지 않는다. scanner는 기본적으로 추적 파일만 보므로 신규 소유 파일 검사도 별도로 수행한다. 가짜 홈의 명부·금고 패턴은 실제 개인값을 검사하지 않으며, 빈 입력이면 해당 패턴 자체가 없다. 성공은 가짜 입력·정적 패턴 범위에 한정하고 전체 개인정보 안전을 보증한다고 보고하지 않는다. 이전 scan_error의 원인은 미확정이다.

## 하네스 격리·명시 실행 (R1)

- `app/Tests/HistoryBaseline*.swift`의 모든 선언·진입점을 `#if HEJO_HISTORY_BASELINE` 안에 둔다. 기본 시험 빌드에는 플래그를 추가하지 않는다. `@main`은 별도 하네스 빌드에만 하나 존재하게 한다.
- 별도 빌드·실행 진입점 `app/Tests/HistoryBaseline.sh`를 TASK-01 허용 파일로 사용한다. 저장소 루트에서 `bash app/Tests/HistoryBaseline.sh`로 실행한다. 필요한 제품 소스와 해당 하네스만 명시적으로 컴파일하고 `-D HEJO_HISTORY_BASELINE`을 지정한다. 기존 runner·제품 소스를 수정하지 않는다.
- 별도 Swift 빌드는 제품 진입점 `app/Sources/AppMain.swift`와 기존 시험 진입점 `app/Tests/TestMain.swift`를 소스 목록에서 제외한다. 하네스의 진입점 하나만 컴파일한다. private 멤버 접근 때문에 ThreeTap 선례처럼 같은 파일에 확장을 붙여야 한다면 격리된 빌드용 임시 디렉터리에 `AppDelegate.swift` 사본을 만들고 그 사본에만 하네스 코드를 덧붙인다. 원본 대신 사본을 한 번만 컴파일하고 원본·사본·추가 코드의 SHA-256 및 생성 절차를 보고한다. 제품 로직을 치환하지 않는다. 원본의 전후 해시 일치를 확인하며 임시 사본은 제품·배포 산출물에 포함하거나 추적하지 않는다.
- Python 진입점은 `gate/tests/history_baseline.py`로 고정하고 저장소 루트에서 `"$HEJO_PYTHON" -m gate.tests.history_baseline`으로 실행한다. pytest 기본 수집 성공을 하네스 실행 증거로 쓰지 않는다. 두 진입점은 fixture 생성/실행 순서와 필요한 인자를 도움말·보고에 남긴다.
- 기존 runner 파일 무변경, 기본 플래그에서 신규 Swift 파일이 활성 선언·별도 main을 추가하지 않는 비교, 기존 기본 시험 타깃의 컴파일·링크 성공을 증거로 제출한다. 별도 하네스 실행 성공과 기본 타깃 비간섭은 각각 확인한다. 전체 기존 회귀 실행은 이 제품 무변경 단계에서 강제하지 않는다.

## 인계 게이트

TASK-01 범위의 목적·입력·결과·허용 파일은 확정했다. G3는 v2 승인 기록과 v3 재검토를 구분하며 v3 사전 계획 검증·호스트 승인 대기다. 전체 제품 변경의 G1~G4는 열린 계약·기준·성능 항목이 있어 미통과이며 TASK-02에서 다시 판정한다. 승인 후 TASK-01 결과만 `result`로 돌려주며 작업 완료나 제품 배포로 진행하지 않는다.
