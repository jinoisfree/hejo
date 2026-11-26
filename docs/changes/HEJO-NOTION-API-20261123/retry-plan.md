# 고정8파일 재시도 준비안 — TASK-03D-4-R6

**현재 승인:** 사용자가 최종 범위 제시 뒤 ‘진행’으로 승인했다. TASK-03D-6의 새 gateway정상1/실제실패복구추가최대1 및 MAIL·BRIDGE·ADMIN각1주기를 활성화한다. 과거 미승인 표기는 이 승인 기록으로 대체하며 실행 직전 fresh 조건은 유지한다.

**실행 미승인·준비본 검토 대기.** 이번 구현 및 실환경 읽기 관측은 서비스 제어 없이 끝났다. 제한적 zombie 구별과 동시성 관측이 통과했으나 운영 readiness/미래 idle 보장 또는 새 서비스 승인으로 해석하지 않는다. 이전 정상 주기와 추가3서비스 주기는 소진됐으며 미사용 실패복구 주기를 재시도에 쓰지 않는다.

## 고정본과 이번 관측

[고정 해시](logs/task03d-4-r6/frozen-hashes.json), [시험](logs/task03d-4-r6/test-run.json), [실제 읽기 결과](logs/task03d-4-r6/observe-run.json), [저장 증거 분류](logs/task03d-4-r6/classification.json).

adapter SHA-256 `cc81737781f5a234e2f33d54612d4ba0792f4b8bca30a1d434997abd9abea954`.
고정 deploy-scope `910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673`, manifest `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`, 제품 패치 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`는 그대로다. 기존 archive를 재생성하지 않는다.

현재 observe1회는 종료0·OBSERVATION_CLEAR_NOT_READINESS다.795행 중 PID0 sentinel1, 안정된 terminatedZombie2, 기대후보7이며 오류0이다. Zombie2건 각각 새 handle identity→STATUS_ZOMBIE→identity 재확인을 수행했다. live lsof는 종료1·stderr 없음·writer0, 코드615파일 안정성 일치·overlap false, 공식 idle true·lease0이다. 원문/identity는 private0600에만 보존한다. 관측기 SHA-256 `b8ee0c88f430ad822c731fa48bfdd9b824eef527f6688a9d1029567fe7ee78de`. 기존 R5 차단 기록을 변경하지 않았고 최초 D4/R3 원인은 미확정으로 유지한다.

## 명령 입력과 수동 조건

아래 명령의 작업 디렉터리는 이 문서 폴더다. `LOCAL_PATHS`는 지정 worktree의 비추적 `.build/task03d-4-r6-local/paths.json`, `RUNTIME`은 그 JSON의 runtime, `SESSION`은 같은 worktree `.build` 아래 새0700 경로다. 기존 개인 경로는 공개 문서에 복사하지 않는다. 새 inline 입력 생산 코드나 callback은 필요하지 않다. 서비스 target/domain/plist는 검토된 비추적 maintenance-commands.json과 paths.json의 service를 그대로 사용한다.

새 승인 전에 사용자에게 독립 콘솔·복귀 명령 접근, 유입 차단·작업 배출·DB/설정/자격 입력 없음과 유지보수 대응 가능을 확인한다. 기술 관측을 사용자 확인으로 대체하지 않는다. 새 제안 한도는 MAIL/BRIDGE/ADMIN 각 중단·복귀1주기, gateway 정상1주기 및 실제 실패복구 추가최대1주기다. 아직 승인되지 않았다.

## 정상 순서

1. 네 서비스가 실행 중일 때 다음 capture를 실행한다. 실제 identity/공식 idle·lease, 공통 process scan, lsof 및 코드 안정성 근거를 새 session에 저장한다.

```sh
"$RUNTIME" -I -B logs/task03d-4-r6/runtime_adapter.py capture --config "$LOCAL_PATHS" --session "$SESSION"
```

2. 승인된 창에서 MAIL→BRIDGE→ADMIN의 기존 `launchctl bootout TARGET`를 각각 한 번 실행한다. gateway는 계속 실행한다. 실패하면 새 정지나 적용 없이 실제 내려간 대상만 원래 `launchctl bootstrap DOMAIN EXISTING_PLIST`로 역순 복귀한다.
3. gateway 실행 중 다음 명령으로 추가3서비스 부재·가족 소멸·원 gateway identity/idle를 확인하고 원문 airport를 기록한다. nonzero이면 적용하지 않고 복귀한다.

```sh
"$RUNTIME" -I -B logs/task03d-4-r6/runtime_adapter.py airport --config "$LOCAL_PATHS" --session "$SESSION"
```

4. gateway를 기존 target으로 한 번 bootout한 뒤 fresh 증거와 고정 validator로 proof를 만든다. 데이터 불변이 확인된 경우에만 아래 옵션을 지정한다. unknown은 자동 승격하지 않는다.

```sh
"$RUNTIME" -I -B logs/task03d-4-r6/runtime_adapter.py apply-ready --config "$LOCAL_PATHS" --session "$SESSION" --data-state unchanged-since-baseline
python3 -B logs/task03d-2/deploy-scope.py apply --config "$LOCAL_PATHS" --readiness "$SESSION/apply-readiness.json"
```

5. gateway를 기존 정의로 bootstrap한다. 코드/서비스 기본 상태를 확인하고, 성공이면 ADMIN→BRIDGE→MAIL 순서로 기존 정의를 각각 bootstrap한다. RunAtLoad 기동이면 kickstart0; 등록 후 미기동은 승인 범위의 비강제 kickstart만 사용한다. 추가서비스 복귀 후 검사 실패는 자동 재중지하지 않는다.

## 한정 복구 연결과 종료

추가3서비스가 아직 내려가 있고 gateway가 새 identity로 기동해 공식 idle을 제공하며, DB가 불변일 때 아래 명령이 새 실제 검사 원문을 만든다. nonzero airport만 이 자동 복구 경로의 실패 근거로 인정한다. 내부 등록 unavailable·수동 실패 플래그는 근거가 아니다.

```sh
"$RUNTIME" -I -B logs/task03d-4-r6/runtime_adapter.py restore-airport --config "$LOCAL_PATHS" --session "$SESSION"
```

실제 검사 실패가 기록되고 안전 조건이 유지될 때만 승인될 복구추가1주기로 gateway를 정지한다. 이어서:

```sh
"$RUNTIME" -I -B logs/task03d-4-r6/runtime_adapter.py restore-ready --config "$LOCAL_PATHS" --session "$SESSION" --data-state unchanged-since-baseline
python3 -B logs/task03d-2/deploy-scope.py restore --config "$LOCAL_PATHS" --readiness "$SESSION/restore-readiness.json"
```

복구 proof는 후보 또는 알려진 전후 해시의 부분 상태만 허용한다. 외부 해시/모드 편집, 데이터 변경/미확인, 추가서비스 복귀, 근거 만료, lease/process/concurrent 불명은 차단한다. 복구 후 gateway를 기존 정의로 bootstrap하고 나머지를 ADMIN→BRIDGE→MAIL 순서로 복귀한다. 원래 capture와 각 근거의300초 TTL을 늘리거나 재수집으로 우회하지 않는다.

**수동 종료 조건:** gateway 기동 불능으로 새 공식 idle/실패 checker를 얻지 못한 경우, 적용 실행 자체 실패로 이 연결의 검사 근거가 없는 경우, 외부편집·TTL·부분 서비스 복귀가 있으면 자동 restore proof를 만들지 않는다. 실제 코드 상태·서비스 상태를 보존해 사용자 콘솔로 인계한다. 한도를 넘겨 새 stop을 시도하지 않는다. 이 제한은 미연결 callback이 아니라 자동 복구가 허용되지 않는 명시적 처분이다. 더 넓은 기동 실패 자동 복구가 필요하면 별도 계약 검토가 필요하다.

이번에는 위 서비스 제어·capture/airport/readiness/apply/restore 명령을 운영에서 실행하지 않았다. 실제 Notion 연결/읽기, 독립 사용자 환경, Git 반영은 별도 미완료다.
