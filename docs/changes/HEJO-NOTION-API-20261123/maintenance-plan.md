# TASK-03D-3-R2 추가 유지보수 준비안

## 현재 승인과 실행 기준

사용자는 서버 콘솔/신규 유입 통제·업무 배출·서비스별 영향 안내 뒤 현재 MacBook 앞에서 대응 가능하다고 답했고, 마지막 확인 요청에 **“작업 없고, 세 서비스 중단·복귀 승인”**이라고 명시했다. 이를 현재 유지보수 창의 사용자 업무 없음 확인 및 MAIL/BRIDGE/ADMIN 각 전체 stop/start 최대1주기 승인으로 기록한다. 사용자 확인과 실제 process/lease/서비스 관측은 별도이며 실행 직전 기계적으로 확인할 조건을 생략하지 않는다. 같은 승인을 반복 질문하지 않는다.

기존 gateway 정상1/실제 실패복구 추가최대1 및 고정8파일 승인은 유지한다. 아래의 승인 전/제안/수동 조건 요청 표현은 준비 당시 기록이며 이 승인으로 대체한다. 명령·순서·배출 불확실성·제어채널/콘솔·데이터 보존·한도·실패 처분은 바꾸지 않는다. 새로운 작업 유입/child·서비스 정의 변경 또는 실제 콘솔 복귀 불가가 확인되면 그 구체 사실을 보고하고 중지 전 보류한다. 사용자 대기 없이 다른 서비스/작업으로 범위를 확대하지 않는다.

이번 승인은 본체·서비스 정의·설정/자격/DB 변경, 새 메시지/실계정 API, sync·커밋·푸시를 포함하지 않는다. 복귀 후 추가 서비스 재중지와 자동 코드 롤백도 승인하지 않는다. 현재 운영 실행은 아직 미실행이다.

## 준비 당시 근거와 한정 절차

**준비본·추가 제어 승인 전. 자동 실행 불가.** 상담 bridge에는 quiesce/drain 계약이 없고 메일 감시에도 진행 worker/예약 신호의 유휴 관측이 없다. 사용자 수동 유지보수 조건을 먼저 충족해야 한다. 이 문서는 서비스 중지·기동·제품 적용·실제 readiness를 실행하지 않는다. 기존 고정8파일과 gateway 정상1/실패복구 추가 최대1주기 승인은 유지하며, 추가 세 서비스 제어로 소급하지 않는다.

원본: [현재 인계](handoff.md), [R1 판정](verdict.md), [고정8파일 절차](scope-deployment-plan.md), [R2 근거](logs/task03d-3-r2/source-maintenance.json). 책임 칸은 기존 정비 절차이며 제품·본체·서비스 정의·새 supervisor·진단 칸을 추가하지 않는다.

## 정확한 대상과 원래 상태

이번 관측에서 세 서비스는 모두 기존 도메인에 등록돼 실행 중이며 원래 정의의 `RunAtLoad=true`, `KeepAlive=true`다. `launchctl print-disabled`에는 세 대상의 override 항목이 없었다. 이는 실행 당시 상태이며 이후 적용 시 새 관측이 필요하다. plist는 regular file이고 Label이 소속 서비스와 일치한다. 환경변수/비밀·전체 ProgramArguments는 읽지 않았다. `ExitTimeOut`은 세 plist 모두 지정되지 않아 강제 종료까지의 안전 시간을 약속할 수 없다.

정확한 도메인·target·기존 plist·canonical 경로·stat·원래 실행 상태·명령 배열은 **지정 구현 worktree의 비추적** `.build/task03d-3-r2-local/maintenance-commands.json`에 0600으로 있다. 공개 문서에는 아래 논리 역할만 쓴다. 다른 label을 와일드카드로 고르거나 새 정의를 만들지 않는다.

| 논리 대상 | 기존 시작 정의와 필요 조건 | 중단 영향과 데이터 위험 | 제안 최대 한도(아직 미승인) |
|---|---|---|---|
| MAIL / prior-1 | 기존 launchd plist는 osascript/Javascript inline launcher다. inline payload는 읽지 않았다. 기존 정의를 그대로 bootstrap해야 하며 현재 자식이 사라졌는지는 별도 확인한다. 제품 감시 코드는 기존 프로필의 mail_signal 설정에 따라 동작한다. | 메일 변화 감지·예약 실행 신호 지연. 종료 시 메모리의 30초 coalescing 신호가 유실될 수 있다. trigger는 예약 전에 last_trigger를 저장하므로 그 사이 중단 시 실행이 누락/지연될 수 있다. 원래 예약·fallback이 자동으로 같은 건을 보충한다고 보장하지 않는다. | bootout≤1, bootstrap≤1, 필요 시 비강제 kickstart≤1. 합계 stop/start 주기≤1. |
| BRIDGE / prior-4 | 기존 launcher가 설치 환경을 찾아 같은 bridge를 exec한다. 환경이 모호하면 기동이 실패한다. 기존 webhook/고객 설정·자격은 사용자 로컬 원본 그대로 필요하며 읽기/복사/변경하지 않는다. | 고객 수신·초안·승인·응답 경로 중단. 커밋 전 요청은 수신 손실/외부 재전달 여부가 미확인이다. 모델 child는 별도 session이며 부모 종료만으로 사라진다고 볼 수 없다. 전송 중이면 결과 미확정·수동 확인이 필요하다. | 동일하게 각 명령≤1, stop/start 주기≤1. child 강제 종료는 0. |
| ADMIN / prior-2 | 기존 plist의 고정 venv → 설치 hejo-admin → 같은 interpreter의 isolated serve. venv editable finder의 workspace가 공식 spawn install 식별자와 일치해 이전 CORE 경로 불일치 이유를 좁혔다. 현재 설치 wrapper는 worktree와 동일하다. 기존 private admin 설정·원래 포트가 필요하다. | 관리자 API·WebSocket·PTY/해당 backend의 대화가 끊긴다. 코드의 3초 graceful shutdown 뒤 PTY close와 관리 모델 runtime 종료가 진행될 수 있다. 진행 턴의 무손실 배출 증거는 아니다. hejo 관리 기능도 이 backend에 의존한다. | 동일하게 각 명령≤1, stop/start 주기≤1. `hermes`의 다른 설치 제어 CLI로 대체하지 않는다. |

일시 중단은 데이터 무변경을 보장하는 동작이 아니다. bridge의 원래 기동 `recover()`는 drafting/ready를 owner로, sending을 unknown으로 바꾸고 수동 확인 대상으로 보존한다. 이 정상 복구 코드의 상태 전이는 원문에 있으며, 에이전트가 DB를 고치거나 재전송하는 복구안이 아니다. 정확히 한 번 처리·무손실/무중복을 약속하지 않는다.

## 실행 전에 필요한 사용자 수동 조건

1. **복귀 제어:** 사용자에게 서버의 기존 로컬 Terminal/콘솔 접근이 있어야 한다. 중단할 관리자 API나 gateway에 의존하는 창만으로 진행하지 않는다. 현 실행의 userland 부모 계보는 Codex→Paseo Helper이며 세 target PID와 겹치지 않는다. 다만 모델 제공 경로·네트워크·승인 UI 전체의 backend 독립성은 관측하지 않았으므로, 현재 셸이 계속 살아 있다는 사실을 전체 복귀 채널 보장으로 사용하지 않는다. 독립 콘솔 접근이 없으면 세 서비스를 중지하지 않는다. detached 작업이나 새 관리 서비스로 우회하지 않는다.
2. **고객 유입/승인 차단:** 운영자가 이미 사용하는 관리 수단으로 신규 webhook 유입과 상담 승인·수동 전송 입력을 유지보수 동안 막을 수 있음을 확인해야 한다. 현재 bridge에는 ingress만 정지하고 worker를 배출하는 명령이 없다. `mode=off`도 배출 명령이 아니며 새 설정 변경은 이 준비안에 포함하지 않는다. 기존 수단으로 유입 통제가 불가능하면 예약 창을 잡거나 적용을 보류한다.
3. **bridge 실제 유휴:** 운영자가 기존 고객 관리 화면에서 접수 중 HTTP 요청·queued/drafting/ready/sending 작업·모델 child·승인 응답이 더 없음을 직접 확인해야 한다. 이 대화는 고객 화면/DB를 읽지 않았다. `/healthz`는 가동 여부뿐이며 `bridge status`는 설정·비밀 존재·업무 상태를 읽으므로 에이전트의 idle 검사로 사용하지 않는다. 240초 모델 timeout을 기다렸다는 이유만으로 전체 배출을 판정하지 않는다. 입증하지 못하면 stop 0회로 종료한다.
4. **메일 생산/기존 예약 배출:** 운영자가 기존 관리 경로로 메일 감시의 신규 신호·이미 대기한 gateway cron 실행과 유지보수 중 도래할 예약 실행을 통제할 수 있는 시간대를 정한다. 실제 설정/작업을 자동 비활성화하거나 jobs/state를 지우지 않는다. watcher worker를 join하거나 유휴 상태를 조회하는 계약은 없으므로 단순 열린 파일/프로세스 수·야간 시각·20초 HTTP timeout으로 배출을 단정하지 않는다. 확인 불가하면 수동 유지보수 또는 보류다.
5. **관리자 업무 종료:** 운영자가 관리자/PTY/해당 backend의 진행 대화를 마치고 신규 요청을 막는다. Uvicorn 3초 한도와 signal flush는 완료 보장이 아니다. 종료 직전까지 해당 backend로 제어/승인을 수행해야 한다면 사용자 콘솔에서 직접 중지·복귀하는 방식만 남긴다.
6. **원래 상태와 안전한 창:** 실제 실행 직전에 대상별 PID/생성시각·서비스 등록/실행·plist/canonical/stat·disabled override·시작 interpreter/workspace가 준비본과 같은지 확인한다. 다른 서비스·사용자·설치/update/login 재등록·자동 생산자가 창을 깨지 않아야 한다. 대상/정의가 바뀌면 중단하고 새 사용자 판단으로 돌린다. 기존 root gateway lease/idle은 별도로 새로 확인한다. 이 준비본은 maintenance readiness가 아니다.

위 배출 완료를 자동으로 입증할 공식 경로가 없으므로 **현재는 무인 중지 실행안을 승인 가능 상태로 주장하지 않는다.** 수동 조건의 사실 확인과 추가 운영 범위 검토가 먼저다. 대기 상한을 임의 timeout으로 만들어 강제 종료하지 않으며 창 안에 유휴가 확인되지 않으면 중지하지 않는다.

## 기존 명령과 한정 순서 — 승인 후의 제안만

아래 변수는 위 private 명령 자료에서 **선택한 단일 역할의 정확한 값**을 운영자가 대입한다. 지금 실행하지 않는다. 서비스 파일/disabled override/자격은 변경하지 않는다.

```sh
/bin/launchctl list
/bin/launchctl print-disabled "$MAINT_DOMAIN"
/bin/launchctl bootout "$MAINT_TARGET"
# 등록 소멸과 기존 PID/생성시각의 부모·자식 소멸을 별도로 확인
/bin/launchctl bootstrap "$MAINT_DOMAIN" "$MAINT_EXISTING_PLIST"
# 등록은 있으나 실행되지 않았고 원래 실행 중이던 대상일 때만 1회
/bin/launchctl kickstart "$MAINT_TARGET"
```

`launchctl help`의 실제 OS 계약을 확인했다. `bootout --wait`는 무기한 대기할 수 있어 쓰지 않는다. `kickstart -k`, kill, disable/enable, install/reinstall, 자동 retry는 없다. **bootout 자체가 안전 배출 명령은 아니다.** OS의 종료 유예 후 처분도 앱의 진행 작업 보존을 보장하지 않으므로, 사전 수동 배출이 확인돼야 위 stop 명령을 허용한다. 종료 지연 시 강제 처분하지 않는다. shell 종료 코드 0만으로 child 소멸·유휴·복귀를 판정하지 않는다.

순서는 다음과 같다.

1. 별도 콘솔 확보, 세 생산자/입력의 신규 작업 차단, 진행 업무의 수동 배출, 새 실제 gateway idle을 모두 확인한다. 이 중 미확정이 있으면 여기서 종료한다.
2. **MAIL → BRIDGE → ADMIN** 순서로 원래 실행 중이던 세 대상만 각각 한 번 bootout한다. 각 단계에서 launchd 등록 소멸과 기록된 identity/자식의 소멸을 확인한다. mail wrapper/별도 model session이 남으면 다른 PID를 kill하지 않고 멈춘다. ADMIN을 마지막으로 하며 현재 제어 연결이 끊어지면 사용자가 콘솔에서 복귀한다.
3. 세 대상이 내려가고 새 importer/작업이 없는 경우에만 [scope-deployment-plan](scope-deployment-plan.md)의 최신 실제 검사/readiness부터 기존 gateway 정상1주기를 진행한다. 고정8파일 CAS/자기 파일만 복구·DB 새 scope 저장/미확인 시 자동 롤백 금지·외부 편집 보존·수집7항목 sync 차단을 그대로 둔다. 본체·서비스 정의를 수정하지 않는다.
4. gateway 코드/identity/기존 프로필·채널의 기본 복귀를 확인한다. 그 다음 **ADMIN → BRIDGE → MAIL** 순서로 원래 정의를 각 한 번 bootstrap한다. RunAtLoad/KeepAlive가 이미 시작했다면 kickstart를 생략한다. 등록됐으나 실행되지 않은 경우만 기존 비강제 kickstart를 한 번 사용할 수 있다. 이미 원래 꺼져 있던 항목은 시작하지 않는다.
5. 각 서비스에서 새 PID/생성시각·동일 소속/원래 정의·안정된 실행을 확인한다. 공식 apps/관리 API 읽기는 ADMIN 복귀 후에 한다. 실제 bridge나 메일 API 요청, smoke·copy-url·시험 고객 메시지·메일 수신 조작으로 건강 상태를 검사하지 않는다. 사용자 자신의 기존 화면으로 수신/업무 복귀를 별도 확인하고, 마지막에 원래 생산/입력을 사용자 관리 경로로 복귀한다. 외부 차단을 누가 풀었는지 기록하고 새 기본값으로 변경하지 않는다.

복귀 시 KeepAlive로 PID가 반복 교체되면 성공으로 처리하지 않는다. 원래 동작 여부를 관측할 수 없으면 서비스 복귀 **미검증**으로 종료한다. 고정 PID가 잠시 존재함과 고객 기능 성공을 구분한다. 실제 Notion/독립 사용자 연결은 이 서비스 관측과 별도다.

## 실패 처분과 한도

| 실패 시점 | 처분 |
|---|---|
| 수동 유입 차단·배출·콘솔 미확보, 정의 변경, 원래 상태 미확인 | stop/apply 0회. 필요한 사용자 조건을 반환한다. 준비 관측을 readiness로 만들지 않는다. |
| 추가 서비스 일부 stop 실패/child 잔존/창 재유입 | gateway/코드에 쓰지 않는다. 이미 실제 내려간 원래 활성 서비스만 원래 정의로 복귀를 시도할 수 있도록 사용자에게 정확한 목록을 넘긴다. 아직 살아 있는 서비스에 bootstrap/추가 stop을 반복하지 않는다. 연결이 끊겼으면 사용자 콘솔에서 처리한다. |
| 세 서비스가 계속 내려간 상태에서 코드/기동/검사 실제 실패 | 원래 gateway 승인 범위의 실제 실패복구 추가 최대1주기만 쓸 수 있다. 새로운 restore 문맥·idle·CAS·DB 데이터 상태 조건이 모두 충족돼야 한다. 추가 세 서비스를 먼저 살려 복구 창을 깨지 않는다. 해당 조건이 미확정이면 자동 복구하지 않고 사용자에게 현재 코드/서비스 상태를 반환한다. |
| ADMIN 등 일부를 이미 복귀시킨 뒤 검사/기능 실패 | 원래 제안의 추가 서비스 각1주기를 소진했으므로 자동 재중지·코드 교체를 하지 않는다. importer가 살아 있는 상태로 baseline을 덮지 않는다. 사용자 수동 유지보수/추가 범위 판단으로 반환한다. |
| 복귀 bootstrap/kickstart 실패·정의/환경 변경·재시작 반복 | 원문 종료 코드·실제 내려간/살아 있는 대상을 보존하고 종료한다. 새 plist/토큰·다른 interpreter·임의 포트·update/reinstall·자동 retry로 해결하지 않는다. 현재 정의와 private 자료를 이용한 사용자 수동 복귀가 필요하다. |
| 내부 Notion 등록 unavailable만 발생 | 이것만으로 rollback/추가 주기를 사용하지 않는다. 코드·서비스 복귀와 기능 미확인을 분리해 기록한다. |

추가 세 서비스는 **각 전체 stop/start≤1**, 실패 후 별도 자동 재중지 주기는 제안하지 않는다. 기존 gateway만 정상1/실제 실패복구 추가 최대1을 유지한다. 이번 실제 사용 횟수는 전부0이다. 되살리기는 승인된 정확한 원래 대상/정의에만 한정돼야 하며 사용자의 새 유지보수 승인이 필요하다.

## 후속 검토

한 화면 자료는 [maintenance-review.md](maintenance-review.md), 실제 조사 보고는 [impl-report-task03d-3-r2.md](impl-report-task03d-3-r2.md)다. 계획 담당은 수동 배출/콘솔 조건과 서비스별 영향을 검토해 **추가 세 서비스 제어 범위만** 사용자에게 제시한다. 기존8파일 승인을 다시 묻지 않는다. 안전 조건을 확보할 수 없으면 유지보수 예약/수동 처리/적용 보류를 선택할 수 있게 한다. 같은 역할 분류·전체 시험·본체 확장·임시 RPC로 되돌아가지 않는다.
