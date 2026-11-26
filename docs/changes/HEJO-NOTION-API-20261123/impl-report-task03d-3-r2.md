# TASK-03D-3-R2 구현 담당 준비 보고

[확인] 상담 bridge·메일 감시·관리자 backend의 기존 제어/복귀 준비를 작성했다. 산출물은 [maintenance-plan.md](maintenance-plan.md), [한 화면 검토안](maintenance-review.md), `logs/task03d-3-r2/`다. 자동 배출 계약이 없어 **사용자 수동 유입 차단·진행 업무 종료·독립 콘솔 복귀를 선행 조건**으로 반환한다. 서비스 제어·코드 적용은 실행하지 않았다. 동일 역할 분류를 반복하거나 제품·설계를 수정하지 않았다.

## 확인한 경계와 새 사실

- 세 기존 서비스는 등록/실행 중, RunAtLoad/KeepAlive=true, disabled override 항목 없음이다. ExitTimeOut은 명시되지 않았다. plist의 Label·시작 executable/최소 식별 부분·stat만 조회했고 환경·전체 인수·inline payload는 조회하지 않았다. 자세한 값은 비추적 `.build/task03d-3-r2-local/service-metadata.json`, 기존 명령 배열은 같은 폴더 `maintenance-commands.json`에 0600으로 보존했다.
- 관리자 backend의 원래 venv editable finder에서 실제 workspace를 확인했다. 그 경로에서 계산한 공식 install 식별자가 spawn 기록과 일치하고 기존 PID/생성시각도 해당 관측과 결합된다. 설치 hejo-admin은 worktree와 같다. 이전의 현재 CORE 경로 불일치를 설명하는 새 설치 경계이며, live module cache/등록 성공을 관측했다는 뜻이 아니다. 모르는 설치에 현재 CORE의 stop CLI를 적용하지 않는다.
- 실제 관리자 workspace의 `web_server.py:321,1252,1590`은 PTY close·3초 graceful shutdown·signal flush를 제공한다. 진행 요청을 끝까지 배출하는 독립 quiesce 증거가 아니며 기존 관리 모델 runtime에도 영향이 있을 수 있다. hejo `gate/connections.py:28`, `connection_runtime.py:102`에서 관리자 설정/API 의존을 확인했다. private admin 설정은 열지 않았다.
- bridge `:1010` healthz는 가동 여부뿐이다. `:1033,1056`은 수신 commit 후 비동기 worker이며 drain 명령이 없다. `:564~579`는 sending을 I/O 전에 커밋하고 중단 결과를 미확정으로 다룬다. `:471~480`의 startup recover가 미완료 업무를 owner/unknown으로 보존하므로 무손실/무중복이라고 주장하지 않았다. status/smoke/copy-url·DB·고객 화면·API는 실행/조회하지 않았다.
- 메일 감시 `:59,72,166~172,212`는 메모리 신호·재연결 baseline·예약 전 last_trigger 보존·daemon worker 계약이다. 진행 worker join/유휴 관측이 없고 watcher 종료가 이미 대기한 cron/fallback을 중지하지 않는다. 설정·메일·작업 상태를 읽지 않았다.
- 현재 실행의 userland 부모 계보에는 Paseo Helper가 있고 세 service PID와 겹치지 않는다. PID0은 접근 불가로 원 관측에 남겼으나 userland 계보는 모두 확인됐다. 모델 제공/네트워크·승인 채널까지 독립임을 입증하지 않았으므로 사용자 콘솔을 필수로 뒀다. 자체 연결을 끊는 시험이나 detached 작업은 하지 않았다.

## 제안 한도와 실패 처분

새 세 서비스는 각각 원래 정의의 stop/start≤1주기만 제안했다. 각 bootout≤1, bootstrap≤1, 등록됐으나 미실행인 경우만 비강제 kickstart≤1이다. 현재 추가 승인은 없으며 이번 사용0회다. 기존 gateway 정상1/실패복구 추가 최대1주기 한도와 고정8파일 패치/실행기/manifest/archive는 바꾸지 않았다.

유입 차단·배출·콘솔을 입증하지 못하면 stop0회로 종료한다. 일부 stop 실패는 gateway/코드에 쓰지 않고 실제 내려간 원래 대상의 복귀 목록을 반환한다. 추가 서비스가 모두 내려간 동안만 기존 한정 코드 복구 조건을 쓸 수 있다. 복귀 뒤 실패하면 추가 서비스 재중지/코드 교체를 자동으로 시도하지 않고 사용자 수동 유지보수 판단으로 종료한다. 외부 편집·새 DB scope 저장/미확인·busy 조건을 우회하지 않는다. `bootout --wait`·`kickstart -k`·kill·서비스 파일/override 변경·자동 retry는 제안에서 제외했다.

## 실제 명령과 증거

| 명령 | 실제 종료 코드와 범위 | 증거 |
|---|---|---|
| `RUNTIME -I -B logs/task03d-3-r2/read-maintenance-metadata.py WORKTREE` | 0. 세 서비스 표/허용 metadata와 현재 실행 계보만 조회. 선택한 optional metadata 9개는 없음으로 반환됐으며 성공으로 채우지 않음. | [metadata-run.json](logs/task03d-3-r2/metadata-run.json), [service-metadata.json](logs/task03d-3-r2/service-metadata.json) |
| PlistBuddy mail 시작 식별 key2/key3 읽기 및 관리자 editable finder AST 대조(inline) | 0. JavaScript/-e 식별까지이며 payload 미조회. 실제 workspace와 공식 install 식별자 일치. | 비추적 `mail-start-metadata.json`, `admin-resolution.json`; 후속 소스 감사에서 workspace/기록 결합 재대조 |
| `python3 -B logs/task03d-3-r2/source-maintenance-audit.py WORKTREE` | 0. 제품 코드9파일의 종료·복귀 계약/해시, launchctl help3종 각각0·print-disabled0. | [source-run.json](logs/task03d-3-r2/source-run.json), [source-maintenance.json](logs/task03d-3-r2/source-maintenance.json) |
| `python3 -B logs/task03d-3-r2/check-evidence.py WORKTREE` | 0. 기존705산출물·설치522파일·후보13파일·archive13+3+17 보존, 새12파일/링크17개 검사 통과. 서비스 시험 아님. | [evidence-check.json](logs/task03d-3-r2/evidence-check.json), [document-check.json](logs/task03d-3-r2/document-check.json) |

새 서비스 실행기를 만들지 않았고 제품90/474·실행기20·분류9개 시험을 반복하지 않았다. 허용된 source/help/metadata 읽기만 실행했다. metadata 생산 스크립트는 조사 기록용이며 서비스 stop/start·readiness를 만들거나 실행하는 프로그램이 아니다.

## 보존·미완료·검토 반환

기준 HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`과 지정 worktree를 유지한다. 이전 문서/증거, 후보13파일, 설치 코드·8대상 before/0644·관련 host 계약/링크, 세 archive와 수집 Git 상태를 보존 감사한다. 신규 문서/읽기 증거 외에 제품·본체·원래 서비스 정의·설정/자격/DB·공유 수집을 변경하지 않았다. 실제 업무 데이터는 읽지 않았으므로 그 내용 자체의 비교 검증을 주장하지 않는다.

서비스 stop/start/복구·운영 apply/restore·readiness·airport-check·실계정·비밀 조회·재시작·sync·커밋·푸시는 미실행이다. 전체 제어채널 유지·안전한 업무 배출/복귀 및 실제 서비스 복귀 결과는 미검증이다. 준비만으로 자동 실행 가능/독립 검토 수락/제품 최종 완료를 선언하지 않는다.

계획 담당은 수동 조건과 각1주기·중단 영향을 검토하여 추가 서비스 유지보수 범위만 사용자에게 제시하거나 수동 예약 창/보류로 처분해야 한다. 같은 역할 조사를 재배정하지 않는다. 실제 Notion 연결/읽기 AT-HNA-06/10, 독립 사용자·기기·자기 계정 신규 연결, 공개 배포와 Git 반영/푸시는 계속 미완료다.
