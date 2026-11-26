# 고정8파일 재시도 준비안 — TASK-03D-4-R3

**미승인·부분 준비. 실행하지 않는다.** 소진된 승인을 재사용하지 않는다. 실제 읽기1회는 self-ancestry 단계에서 실패했고 최종 보완본은 가짜 시험만 통과했다. 계획 담당이 그 한계와 아래 호출/복구 연결을 검토하기 전 서비스 제어 승인을 요청할 완료 상태로 주장하지 않는다. 최초 D4 runtime 정체는 미확정이다.

## 고정 변경본과 입력

새 입력 adapter/caller는 [change-hashes.json](logs/task03d-4-r3/change-hashes.json)에 고정한다. 최종 adapter SHA-256은 `cda8322f3bcc5694ed08de59ca4ee6526253b232f44fe693f38402894dc14c68`, 관측기는 `986b40d17c0f01901f5e64397cb57673c3bf27845db29246c3eee8b4d282087e`, 수락된 caller는 `53f1295bc50a67e82a4458f1c0e060221f4f67b99754b05f188baa505f8b2f58`이다. 실제1회 관측 버전은 별도 observedVersion이며 혼동하지 않는다.

고정 제품 패치 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`, 배포 실행기 `910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673`, manifest `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`는 변경하지 않는다. 기존 archive33파일을 유지한다.

`RUNTIME`, `LOCAL_PATHS`, `SESSION`은 지정 worktree 비추적 `.build/task03d-4-r3-local/paths.json`과 새로운0700 session 경로에 결합한다. 정확한 서비스 target/domain/plist 명령값은 기존 비추적 maintenance-commands.json에 있으며 공개 예시에 개인값을 넣지 않는다. 오래된 PID는 허용 근거로 재사용하지 않는다. 기존 entry/정의/코드 근거를 현재 identity와 결합하고 변경/미확인이면 중단한다.

## 완성된 입력/관측 명령

```sh
"$RUNTIME" -I -B logs/task03d-4-r3/runtime_adapter.py observe --config "$LOCAL_PATHS" --session "$OBSERVE_SESSION"
"$RUNTIME" -I -B logs/task03d-4-r3/runtime_adapter.py preflight --config "$LOCAL_PATHS" --session "$SESSION" --data-state unchanged-since-baseline
"$RUNTIME" -I -B logs/task03d-4-r3/runtime_adapter.py stopped --config "$LOCAL_PATHS" --session "$SESSION" --data-state unchanged-since-baseline
```

observe는 증거만 저장하고 airport/preflight/stopped/readiness caller에 들어가지 않는다. 이번에 observe만1회 실행했다. preflight는 새 session에서 기존 공식 runtime·lease·서비스 identity·코드·역할을 관측하고 원문 airport를 실행한다. `--data-state`는 사용자 입력/변경 없음이 실제 확인된 경우에만 지정하며 unknown을 코드가 자동 승격하지 않는다. stopped는 같은 session의 최근300초 이내 근거와 기존 가족 소멸·서비스 부재·lease·코드 조건을 다시 검증한다. 원본 proof나 session을 덮어쓰거나 오래된 proof를 재사용하지 않는다.

최종 보완본의 실환경 읽기 성공이 아직 없으며 재조회는 이번1회 한도를 사용했으므로 실행하지 않았다. 현재 명령이 현장에서 통과한다고 보장하지 않는다. 새 live 조회 범위는 계획 담당이 판단해야 한다.

## 제안하는 새 수동 조건과 한도

- 독립 서버 콘솔/복귀 경로 확보, 신규 고객/승인·메일/예약·관리 작업 유입 통제, 진행 작업 수동 배출, 실제 fresh gateway idle. 이전 사용자 확인을 미래 시점 사실로 재사용하지 않는다.
- MAIL·BRIDGE·ADMIN 각각 **새 stop/start 최대1주기**, gateway **새 정상1주기·실제 실패복구 추가최대1주기**를 제안한다. 아직 승인 아니다. 이전 네 서비스 주기는 모두 소진됐다.
- MAIL→BRIDGE→ADMIN→gateway 중단, gateway 복귀 후 ADMIN→BRIDGE→MAIL 복귀. 정확한 기존 정의에 `launchctl bootout TARGET`, `launchctl bootstrap DOMAIN EXISTING_PLIST`; RunAtLoad 기동 시 kickstart0, 등록됐으나 미기동인 경우만 비강제 kickstart각1. kill/강제기동/정의 수정/자동 retry 금지.
- 추가서비스가 일부만 중단되거나 새 child·busy·불명·증거 실패면 적용하지 않는다. 실제 내려간 원래 서비스만 복귀하고 미확인은 그대로 반환한다. 이미 복귀한 서비스를 다시 자동 중지하지 않는다.

## 적용/복구 명령과 잔여 검토 경계

```sh
python3 -B logs/task03d-2/deploy-scope.py inspect --config "$LOCAL_PATHS"
python3 -B logs/task03d-2/deploy-scope.py apply --config "$LOCAL_PATHS" --readiness "$SESSION/apply-readiness.json"
python3 -B logs/task03d-2/deploy-scope.py restore --config "$LOCAL_PATHS" --readiness "$RESTORE_READINESS"
```

새 adapter의 preflight는 서비스들이 실행 중인 상태를 기준으로 family를 기록하고, stopped에서 그 family 소멸을 검증한다. 따라서 preflight의 airport와 실제 중단 순서를 기존 maintenance-plan의 ‘세 서비스 중단 후 airport’ 순서와 어떻게 결합할지는 **계획 담당의 명시적 인계 정합성 검토가 필요하다**. 임의로 기존 절차를 대체하지 않았다. TTL을 늘리거나 두 번째 관측 기준을 임의 생성하지 않는다.

restore 명령은 기존 계약대로 자기 파일 CAS·새 실패 코드/idle·데이터 불변·외부 편집 보존 증거가 있는 경우에만 허용한다. 새 adapter는 apply용 caller이며 restore readiness 생산자는 이번 변경에 추가하지 않았다. 기존 한정 복구 절차와 새 입력 연결을 검토해 구체 인계해야 한다. 이 부분을 현장 inline 코드나 실패복구 주기 전용으로 우회하지 않는다. 내부 등록 unavailable만으로 rollback하지 않는다. 실제 Notion·독립 사용자 환경·Git 완료는 별도다.
