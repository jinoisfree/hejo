# TASK-03D-4 운영 실행 및 원래 서비스 복귀 보고

## 결과

**부분 실행·제품 적용 미실행·원래 서비스 복귀 확인.** 최신 사용자 업무 없음 확인과 세 서비스 각1주기 승인을 적용했다. MAIL→BRIDGE→ADMIN 중단 및 gateway 중단까지 실행했지만, 정지 후 readiness의 runtime 재탐색에서 미확인 항목이 감지되어 apply 전에 멈췄다. 고정8파일은 BASELINE 그대로다. 새 readiness 생성·apply·restore는 각각0회이며 제품 코드 복구가 필요하지 않았다.

사용자 승인을 다시 묻거나 기준을 완화하지 않았다. gateway를 원래 정의로 bootstrap한 뒤 공식 runtime 기본 복귀를 확인하고 ADMIN→BRIDGE→MAIL을 복귀시켰다. 네 서비스 모두 원래 정의·새 실행 identity로 살아 있으며, 복귀 후 gateway131초 및 추가 서비스90~95초 구간의 identity 유지가 관측됐다. 실제 고객/메일 기능 성공과는 구분한다.

기준: [활성 인계](handoff.md), [현재 유지보수 승인](maintenance-plan.md), [고정 적용 절차](scope-deployment-plan.md). 이 보고는 자체 실행 보고이며 독립 최종 판정이 아니다.

## 실행 전 확인과 실제 중단 지점

- 기존 세 서비스의 plist/canonical metadata와 disabled override 부재, 기존 PID/생성시각을 대조했다. MAIL의 기존 자식1개 외 예상 밖 child0, 새 독립 runtime0, 실행 제어채널 부모 계보와 target 겹침0이었다. 사용자 업무 없음 확인을 자동 배출 증명으로 표시하지 않았다.
- gateway 공식 identify→status→identify는 같은 live host에 결합됐고 active agents0·turn lease0·기존6프로필·9채널 connected였다. 고정 실행기/manifest/패치와 archive 검증은 통과했고 설치 상태는 BASELINE이었다.
- MAIL→BRIDGE→ADMIN 각각 bootout 종료0, 등록 및 기록한 기존 부모·자식 identity 소멸을 확인했다. 세 서비스 중단 후 실제 `./airport-check` 종료0을 확보했다. gateway 공식 유휴를 새로 확인하고 bootout 종료0 및 기존 family 소멸을 확인했다.
- `prepare-readiness.py`는 정지 후 동종 runtime 탐색의 `assert not unknown`에서 **실제 종료1**이었다. 적용 실행기 호출 이전이며 readiness 파일은 생성되지 않았다. 해당 목록이 비어 있지 않았다는 사실만 보존됐고 **그 시점의 PID/생성시각·개수·entry는 기록하지 못했다.** 실제 업무 유입·관련 importer라고 확정할 수 없다. 이는 관측 증거 수집의 결함이다.
- 새로운 읽기 전용 국소 탐색에서는 이전에 무관 판정된 HUB identity만 관측됐다. 그러나 사라진 최초 항목을 소급해 자기 프로세스/무관/종료 완료로 판정하지 않았고, readiness 재시도·apply 우회도 하지 않았다. 후속 탐색은 역할 재분류나 전체 시험이 아니다.

중단 근거는 [readiness 실행 종료](logs/task03d-4/readiness-run.json), [실패 stderr](logs/task03d-4/readiness.stderr.txt), [중단 처분](logs/task03d-4/abort-decision.json)에 있다. 실패 원문·후속 최소 identity는 지정 worktree의 비추적 `.build/task03d-4-local/`에 0600으로 보존했다. 공개 stderr의 개인 경로만 논리 별칭으로 치환했다. 환경·실제 새 작업으로 원인을 확정하지 않으며 **일시 runtime 관측과 실패 시 identity 보존 누락**을 구분한다.

## 서비스별 실제 횟수와 복귀 상태

| 대상 | bootout / bootstrap / kickstart | 종료 코드 | 최종 상태 |
|---|---|---|---|
| MAIL | 1 / 1 / 0 | 각0 | 원래 정의, loaded/running, bootstrap 이후 identity 유지 |
| BRIDGE | 1 / 1 / 0 | 각0 | 원래 정의, loaded/running, bootstrap 이후 identity 유지 |
| ADMIN | 1 / 1 / 0 | 각0 | 원래 정의, loaded/running, bootstrap 이후 identity 유지 |
| gateway | 1 / 1 / 0 | 각0 | 새 공식 identity, running, 기존 프로필/채널 복귀 |

추가3서비스 각각 승인된1주기를 사용했다. gateway 정상1주기를 사용했고 실제 실패복구 추가주기는0회다. RunAtLoad로 시작해 kickstart를 생략했다. 제품 적용 전 중단 후 원래 서비스를 되살린 것이며, 후보 적용 성공이나 코드 rollback 실행으로 표시하지 않는다. kill·강제 kickstart·서비스 정의 수정·추가 중지·자동 retry는0회다.

gateway 복귀 첫 관측은 starting으로 준비 조건 미충족(관측기 종료1)이었으며 새 제어 명령 없이 다음 관측에서 running/connected·종료0을 확인했다. 이 starting 상태를 기동 실패로 취급해 추가 주기를 쓰지 않았다. 이후 추가3서비스를 복귀시켰다. [최종 서비스 및 보존 검사](logs/task03d-4/result-check.json), [최종 공식 runtime](logs/task03d-4/runtime-final.json), [전후 identity/프로필 비교](logs/task03d-4/runtime-comparison.json)를 참조한다. 관측 JSON의 serviceControlExecuted=false는 해당 읽기 스크립트가 제어 명령을 실행하지 않았다는 뜻이며 전체 작업의 서비스 제어0회를 뜻하지 않는다.

## 실제 검증과 보존

| 명령/변경본 | 실제 결과 | 증거 |
|---|---|---|
| 고정 deploy-scope.py validate / inspect (BASELINE) | 각 종료0, archive17 및 관련 host/링크 검사 | [validate](logs/task03d-4/validate-before.stdout.json), [baseline](logs/task03d-4/baseline-check.json) |
| RUNTIME -I -B preflight-process.py WORKTREE | 종료0, 정의/identity 일치·새 runtime0 | [실행](logs/task03d-4/process-run.json), [관측](logs/task03d-4/preflight-process.json) |
| RUNTIME -I -B service-control.py WORKTREE SLOT stop/return | 8개 제어 명령 각각 종료0 | logs/task03d-4/의 slot별 stop/return JSON 및 run JSON |
| ./airport-check (추가3서비스 중단 후 / 모두 복귀 후) | 각각 종료0, 원문 출력 해시 동일 | [전](logs/task03d-4/airport-before.json), [후](logs/task03d-4/airport-after.json) |
| 공식 hermes-connections apps --json (전/후) | 각각 종료0, scanned_at 제외 전체 동일 | [전](logs/task03d-4/apps-before.json), [후](logs/task03d-4/apps-after.json) |
| RUNTIME -I -B prepare-readiness.py WORKTREE | 종료1, 미확인 runtime 목록 nonempty에서 중단 | [실행](logs/task03d-4/readiness-run.json) |
| RUNTIME -I -B verify-result.py WORKTREE | 종료0, 원본/서비스 복귀/앱 보존 | [실행](logs/task03d-4/result-check-run.json), [결과](logs/task03d-4/result-check.json) |
| git diff --exit-code / status --porcelain / rev-parse HEAD | 각각 종료0, diff/status 비어 있음 | result-check.json의 git |

설치522파일의 바이트·모드·mtime, 후보13파일, archive13+3+17파일, 과거 산출물724개, 관련 source20·host10, 링크 및 수집 상태가 보존됐다. HEAD는 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`이다. apps80개·직원6개의 원문 구조/연결 정보는 조회 시각 외 동일하다. 기존 A 및 다른 연결을 변경하지 않았다. 본체·자격·설정/DB를 직접 읽어 수정하거나 복사하지 않았다. turn lease 개수는 공식 읽기 경로로만 관측했다. 서비스 자체의 정상 시작/종료가 업무 DB에 미칠 상태 전이를 바이트 불변으로 주장하지 않는다.

정확한 제어 명령/target/plist와 생성시각은 비추적 로컬 attempt 파일에, 공개 명령·실제 종료 코드·순서·횟수는 `logs/task03d-4/`에 있다. 기존 후보·시험·계획 원본을 수정하지 않았다. 전체 제품/실행기 시험은 반복하지 않았으며, 필요한 운영 airport-check만 전후 수행했다. sync·커밋·푸시는0회다.

## 반환 사항

1. 제품 적용은 미완료다. 계획 담당은 실패 시 runtime identity를 예외/조기 종료 전에 기록하도록 **관측 스크립트의 좁은 보완**을 검토해야 한다. 현재 실패를 원인 미확정으로 유지하고 새 장부·본체 확장·임시 RPC는 도입하지 않는다.
2. 추가3서비스1주기와 gateway 정상1주기는 이미 사용했다. 현재 살아 있는 importer를 다시 내리거나 후보를 적용하려면 새 유지보수 범위/한도 판단이 필요하다. 미사용 복구 추가1주기를 단순 재시도 권한으로 전용하지 않는다.
3. 내부 등록 직접 관측 unavailable은 이번 중단 사유가 아니다. 실제 Notion 연결/읽기·AT-HNA-06/10·독립 사용자 컴퓨터/자기 계정 배포·실사용·Git 반영은 모두 별도 미완료다.
4. 사용자 측 외부 유입 차단의 해제 여부와 실제 고객/메일 업무 복귀는 관측하지 않았다. 서비스 실행 복귀만 확인했으며 에이전트가 외부 유입 설정을 바꾸지 않았다. 사용자 기존 화면에서 필요한 업무 복귀 확인이 남는다.
