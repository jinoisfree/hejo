# TASK-04 적용·복원 준비서

## 현재 상태와 승인 단위

[확인] 이 문서는 적용 준비 산출물이다. [TASK-04 인계](handoff-task04.md)와 [현재 판정](../4170ef93-9636-4cb2-8302-4a40faedbf44/verdict.md)에 따라 운영 코드·설정·원본/생성 사본에 적용하지 않았다. 아래 쓰기·동기화·재시작 명령은 **향후 구체적인 사용자 승인과 새 실행 인계 뒤** 수행할 절차다. 이 문서나 후보 수락은 운영 적용 승인이 아니다.

승인 화면에는 결합 후보 해시, 아래 11개 파일, 공유 코드 원본 한 곳, 한 차례 적용 재시작, 실패 시 원래 코드 복원과 필요한 복원 재시작, 동기화 범위를 함께 제시한다. 실제 경로는 추적하지 않는 로컬 인계에만 정한다. 현재 실행 담당은 지정 worktree 밖 제품 수정 권한을 갖지 않으므로 이 준비서를 근거로 운영 수정에 진입하지 않는다.

## 칸·원본·쓰기 주체·수명

| 대상 | 칸 | 유일한 원본 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| team-kit 코드 | 공항 시설 | `<HERMES_ROOT>/plugin-store/team-kit` | 후속 승인된 운영 적용 담당 | 코드 갱신 때 교체 |
| 운영 저장소의 수집 사본 | 정비 격납고 | 위 원본을 기존 `./sync`가 수집 | 승인된 수집 절차 | 다음 수집 때 재생성 |
| 적용 전 코드 archive | 정비용 로컬 보존 | 적용 직전 11개 코드/시험 파일과 mode | 후속 승인된 운영 적용 담당 | 검토·복원 기간에만 보존, 코드 원본으로 사용하지 않음 |
| 선택 범위·명부·설정·대화 | 기존 금고·명부·사물함 | 기존 자리 그대로 | 기존 사용자/런타임 | 영구, 이 코드 복원 절차의 대상 아님 |

[확인] 운영 저장소 규칙은 실행 중 공유 플러그인을 원본으로 하고 `hermes/`를 `./sync` 출력으로 정한다. 설치 원본의 11개 파일은 이번 조사에서 원본 해시와 전부 일치했다. 조사한 기본/프로필 플러그인 경로 6개도 같은 canonical team-kit을 가리켰다. 경로·명령 소스 해시는 [읽기 조사](logs/task04/read-only-research.json)에 있다. 이 사실은 향후 실행 시 다시 확인하며 운영 저장소의 수집 사본을 먼저 직접 고치지 않는다.

## 검토할 변경본

1. [TASK-02 패치](patches/task02-teamkit.patch): `5b5f3a5a1cfb0e7b9a3d440241745932a30f408083e6b1b7ad5d6acc2d7be017`.
2. [TASK-03 패치](patches/task03-teamkit.patch): `92acae77372fd74d5cf0022c21e049b36e51e6938c6e623b9e755e77159a5585`.

3. [R2 시험 패치](patches/review-tests.patch): `55abf9b361f910d0dd9ee00a09ed7d081f2722659ae176ad27a2367c2cbc4b7b`.
4. [범위 불일치 설명 패치](patches/scope-feedback.patch): `c8f73373dbde0bfe2586a48d7d3518c9dfbfb95273d7696becfcd566a6e6ffb0`.

적용 순서: **TASK-02 → TASK-03 → review-tests → scope-feedback**. 제품 9개와 기존 시험 2개, 총 11개 파일이다. 후속 두 패치는 이 11개 안의 파일만 다시 변경하므로 보존·복원 파일 수는 늘지 않는다. 이 표는 추가 독립 검토를 수락한 후보이며 적용 승인본이 아니다. hejo/gate·본체 변경은 없다. 원본/후보 표의 기계 판독본은 [combined-hashes.json](logs/scope-feedback/combined-hashes.json)이다.

| 파일 | 종류 | 변경 전 SHA-256 | 결합 후보 SHA-256 |
|---|---|---|---|
| `__init__.py` | product | `c55a01eb54af937584f33883f3b8a910132e0f27aba89774d6ee6be47359e3e9` | `a4276a760ebd4650320ed768c1b15a429c5da931b4f3ceaadeb1eada67b09ef9` |
| `lib/hermes_facility/app_connect.py` | product | `084a55ec6b751560bb7c7e22db61b9890926a113832907d6a204684c3cdb8bae` | `0c6323b1873693b5400deb497a3b26ea9e0ff32258ae4378ad6ef89aee67f575` |
| `lib/hermes_owner_chat.py` | product | `ef5866bb9fffee97f3a720ae5149557cae7c9b3103d7768dfe74441027cf8015` | `f30dae7d87ff85100ff4716199dffffdf2aa4f5dcda2e4f756a56ec4b732cac0` |
| `lib/hermes_packs/diagnosis/diagnosis_runtime.py` | product | `f4f1437aceb751ffc58b365f60c46f2b70f6bf8c106837443f671a2354e60503` | `c50a7ba263eac50c909a21344b234086591522b3c1a20cf7606d08edd2e1d426` |
| `lib/hermes_packs/mac_apps/app_catalog.json` | product | `64643ec4c2be55c8b85c27e8337fa26184843051ac457fa83cffe855d2d3abf5` | `a01eee0bbf8acd56d238e2172d640666794af667dad497e076d524e37c0c6f8b` |
| `lib/hermes_packs/mac_apps/catalog.py` | product | `95f7c8e20e998f42e43a6d723350566c2c9079d673ba1d6b9732c3d701df10f5` | `23c0d645b60b57e1077e4a227f364bf9a20841ad00b44bf499f61c6c4e67269a` |
| `lib/hermes_packs/mac_apps/discovery.py` | product | `ee23ded375982fb0b60b7a699fca5521bd5ee6e17999e876864fde20ead11e6f` | `6bc7b81bbdfbaf414284084402f27dbaf427d5a050ba205f1e039ccab5cfde22` |
| `lib/hermes_team_services/memory_live.py` | product | `311e41abd26e915bc9ed9e2a398f9177eb0439d23a7c1a97c1c2813a9bc08147` | `f5881aa231425c78b3e3c53a1c2e5b7e2e79d3e4d532c54e090b4a18b8e6dad8` |
| `lib/hermes_team_services/work_runtime.py` | product | `ca8f63e37af7d44f65e4f63eab0c3516cc3a4e5a3a63f11e14f14a0b5bf07172` | `4f4ebc03736bf6f3d63306d3e29b24e6c5222a42a29a45fc14fc1b2fdab918ab` |
| `tests/test_hejo_session_proof.py` | test | `499aefd3b794f9a7b969ccf15f445cd8efc4aab667b7fbe15fa6db77d90247b5` | `839171eaf0085e39fdba637664a1d5f809c101ce46141d27af3824f073e5383e` |
| `tests/test_owner_provenance_hejo.py` | test | `0051690806475e095c26e3e83c03a7f6e12799dfa7bc70aff2a99098146c9743` | `54e89940ed84394430dac4a5f0959b8ee2c452486ba48143363a00a3a0c68c12` |

## 착수 전 중단 조건

- 호스트가 설계·구현에 참여하지 않은 다른 모델/검토자를 배정하고, 그 검토자가 결합 후보·호출 코드·수락 기준·하네스·로그를 직접 검토한 결과가 있어야 한다. 기존 결합 후보의 [독립 검토](independent-review.md)는 접수됐지만 scope-feedback 제품 delta의 추가 독립 검토와 S1/S2 처분도 완료했다. 기존 통과나 자기 점검으로 이 추가 검토를 대체하지 않는다.
- 기획 담당이 독립 지적과 이 준비서를 처분하고, 실제 적용·재시작·복원 경로 및 운영 변경 위치를 명시한 인계를 내야 한다. 그 뒤 사용자가 운영 실행 범위를 승인해야 한다.
- 원본 해시·코드 링크·기준 저장소 상태가 달라졌거나 다른 미커밋 변경이 있으면 패치를 적용하지 않는다. 자동 merge/rebase/force, 타 작업 덮어쓰기, archive 전체 홈 복원으로 우회하지 않는다.
- 원격 Notion의 기존 선택이 비어 있으면 읽기 검증을 차단으로 보고한다. 자동 선택·복구·확대·연결 해제/재연결은 승인 단위에 포함하지 않는다.
- 전체 턴은 [TASK-04b](impl-report-task04b.md)에서 수준 2로 확인했다. 운영 UI/읽기 검증은 아직 없다. 이 준비서의 수준 2 증거로 운영 복구를 선언하지 않는다.

## 적용 전 보존과 무변경 확인

변수는 후속 로컬 인계에서 확인한다. `HERMES_ROOT`는 운영 공항, `KIT_ROOT`는 그 공유 코드 canonical 경로, `CORE_ROOT`는 본체 소스, `OPERATING_REPOSITORY`는 수집 저장소, `HEJO_SOURCE`는 검토한 문 소스, `DOCUMENTS`는 이번 산출물 폴더, `LOCAL_BACKUP`은 코드 원본 밖의 비공개 정비 폴더다. `RUNTIME_PYTHON`은 `installs/*/facts.json`의 `packages.venv.environment/bin/python`으로 확인한 환경이며 버전 경로를 문서에 고정하지 않는다.

1. 읽기 명령 `git -C "$OPERATING_REPOSITORY" status --porcelain=v1`, `git -C "$OPERATING_REPOSITORY" rev-parse HEAD`로 상태를 확인한다. 지정 hejo worktree도 같은 읽기 명령으로 확인한다. 원본 11개 `shasum -a 256` 값과 위 표, 패치 4개 해시를 비교한다. 실제 공유 코드 링크가 같은 canonical 경로인지 확인한다.
2. `LOCAL_BACKUP`은 `install -d -m 700 "$LOCAL_BACKUP"`으로 준비한다. 소스 옆의 `.bak-*` 사본은 만들지 않는다. archive에는 위 표의 **11개 상대 파일만** 넣는다.

```sh
# 승인 이후 전용 셸: 상대 파일 인자는 위 표 11개로 한정한다.
tar -cpf "$LOCAL_BACKUP/team-kit-before.tar" -C "$KIT_ROOT" \
  __init__.py \
  lib/hermes_facility/app_connect.py \
  lib/hermes_owner_chat.py \
  lib/hermes_packs/diagnosis/diagnosis_runtime.py \
  lib/hermes_packs/mac_apps/app_catalog.json \
  lib/hermes_packs/mac_apps/catalog.py \
  lib/hermes_packs/mac_apps/discovery.py \
  lib/hermes_team_services/memory_live.py \
  lib/hermes_team_services/work_runtime.py \
  tests/test_hejo_session_proof.py \
  tests/test_owner_provenance_hejo.py
tar -tf "$LOCAL_BACKUP/team-kit-before.tar"
shasum -a 256 "$LOCAL_BACKUP/team-kit-before.tar"
```

3. archive 멤버가 표와 정확히 같고 각 파일이 원본 SHA-256 및 mode를 보존하는지 별도 임시 폴더에 풀어 확인한다. 코드/시험 밖 경로나 심볼릭 링크·다른 파일이 나오면 중단한다. archive 보관 위치는 로컬 인계에만 남긴다. 이 명령의 격리 리허설에서 11개 파일 해시와 mode 복원, 금고·명부·설정·DB fixture 불변을 확인했다([로그](logs/task04/rollback-rehearsal.json)).
4. 실제 금고·명부·직원 설정·대화·기억·학습·연결 값은 archive에 넣거나 복원하지 않는다. 정상 런타임이 저장하는 대화/장부도 이 코드 롤백이 되돌리지 않는다.

## 진행 중 턴과 적용 창

[확인] `gateway_restart.running_turns`는 기본 및 모든 프로필의 `state.db`를 SQLite `mode=ro`로 열고 `session_turn_leases.expires_at`의 유효 건수만 센다. DB 읽기 실패는 `None`이고, 실제 `restart`는 `BUSY_CHECK_FAILED`로 거부한다. 유효 lease가 있으면 `BUSY`다. 대화 본문을 조회할 필요가 없다.

후속 승인된 관리 셸에서 사용할 읽기 확인은 다음과 같다. 실제 lease를 삭제하거나 만료 시각을 바꾸지 않는다.

```sh
HERMES_ROOT="$HERMES_ROOT" PYTHONPATH="$KIT_ROOT/lib:$CORE_ROOT" "$RUNTIME_PYTHON" -B - <<'PYCODE'
import os
from hermes_facility.gateway_restart import running_turns
count = running_turns(os.environ['HERMES_ROOT'])
print({'readable': count is not None, 'running_turn_count': count})
raise SystemExit(0 if count == 0 else 1)
PYCODE
```

또한 관제의 기존 runtime snapshot은 실제 PID/시작 시각·freshness와 `active_agents`, `active_work`를 확인한다(`gate/connection_runtime.py:runtime_snapshot`, `RestartJobs.start`). 이 경로의 BUSY/상태 미확인 거부도 그대로 따른다. 운영 적용 담당과 사용자가 신규 요청을 넣지 않는 정비 창을 정하고 두 확인을 적용 직전 및 재시작 직전에 다시 수행한다. 건수 0을 오래된 시점의 배포 잠금으로 간주하지 않는다. 새 턴/작업이 생기면 기다리고 재확인하며 강제로 종료하지 않는다. 이번에는 운영 lease·runtime 상태를 실제 조회하지 않았다.

## 코드 적용과 관리 재시작

1. 복원 코드 검증과 정비 창이 준비되면 공유 코드 원본에서 네 패치를 순서대로 dry-run 후 적용한다. 조각 일부만 성공하면 다음 패치로 진행하지 말고 아래 복원 절차를 따른다.

```sh
(cd "$KIT_ROOT" && patch --dry-run -p1 -i "$DOCUMENTS/patches/task02-teamkit.patch")
(cd "$KIT_ROOT" && patch -p1 -i "$DOCUMENTS/patches/task02-teamkit.patch")
(cd "$KIT_ROOT" && patch --dry-run -p1 -i "$DOCUMENTS/patches/task03-teamkit.patch")
(cd "$KIT_ROOT" && patch -p1 -i "$DOCUMENTS/patches/task03-teamkit.patch")
(cd "$KIT_ROOT" && patch --dry-run -p1 -i "$DOCUMENTS/patches/review-tests.patch")
(cd "$KIT_ROOT" && patch -p1 -i "$DOCUMENTS/patches/review-tests.patch")
(cd "$KIT_ROOT" && patch --dry-run -p1 -i "$DOCUMENTS/patches/scope-feedback.patch")
(cd "$KIT_ROOT" && patch -p1 -i "$DOCUMENTS/patches/scope-feedback.patch")
```

2. 11개 후보 해시, Python compile, catalog JSON parse, 플러그인 연결을 확인한다. 연결 확인 명령은 기존 `"$HERMES_ROOT/bin/hermes-plugin-store" --check`다. 마이그레이션/restore-copies 옵션은 쓰지 않는다. 전체 조립이 필요한 구성 변경은 이번 패치에 없으므로 운영 SOUL·skills·config를 다시 쓰지 않는다.
3. 모든 쓰기 완료 시각과 변경 파일의 최신 mtime을 로컬에 기록한다. 기존 관제의 게이트웨이 “다시 시작” 행동은 재확인 뒤 `RestartJobs.start → TeamKit.run('gateway_restart') → hermes-connections gateway restart --json → gateway_restart.restart`로 이어진다. 이 관리 경로를 사용한다. 프로필만 재시작하거나 reload-plugins로 대신하지 않는다.
4. 조사로 확인한 동일 CLI 진입은 아래와 같다. 후속 승인에서 CLI 경로까지 명시된 경우에만 사용한다. 관제의 RATE_LIMITED나 pending/unknown을 받았다는 이유로 자동 전환하지 않는다.

```sh
HERMES_HOME="$HERMES_ROOT" HERMES_DISABLE_LAZY_INSTALLS=1   "$HERMES_ROOT/bin/hermes-connections" gateway restart --json
```

내부 실제 명령은 `hermes --profile default gateway restart`이며 본체의 기존 CLI를 실행한다. 직접 kill/launchctl 재구성이나 본체 수정은 하지 않는다. `RestartJobs`에는 최근 요청 1시간 제한이 있으므로 **실패 시 코드 복원 후 두 번째 재시작이 필요한 경우의 CLI 사용 여부도 최초 승인에 명시**해야 한다. 승인되지 않았거나 pending/unknown이면 새 실행 상태를 먼저 확인하고 계획 담당에게 중단 보고한다.
5. 새 runtime의 실제 PID/시작 시각이 적용 완료 시각과 변경 mtime보다 뒤이고, 기대한 플랫폼의 writer PID/시작 시각이 새 runtime과 일치하는지 확인한다. 관리 작업은 `job_status`로 관측하며 재시작 요청 자체를 반복하지 않는다. `gateway_restart.completed_since`는 PID의 실제 시작 시각과 적용 뒤 Slack/photon 연결 로그를 확인하지만 hejo 검증 전체를 대신하지 않는다. 관제 runtime의 기존 플랫폼 상태 및 사용자 앱 재연결도 확인한다.
6. 운영 규칙대로 재시작 이후 기대 Slack/photon 연결을 확인하고 `gateway.error.log`의 새 오류 여부를 확인한다. 실제 이름·계정·메시지·로그 본문은 공유 보고서로 옮기지 않고 기대/성공 개수, boolean, 기존 오류 코드만 보고한다. 상태가 불명확하면 성공으로 선언하지 않는다.

## 실패 조건과 정확한 코드 복원

패치 일부 실패, 후보 해시 불일치, compile/연결 검사 실패, 재시작 실패/시간 초과, 새 프로세스·플랫폼 연결 미확인, 새 오류, 사용자 읽기 재시도 실패가 중단 조건이다. 실제 선택이 빈 경우는 자동 복원 대상이 아니라 범위 미설정 차단이다. 관련 없는 오류를 코드 결함으로 확정하지 않는다.

1. 신규 요청을 멈춘 정비 창을 유지하고 진행 중 턴/작업을 다시 확인한다. 이미 실패한 재시작을 자동 반복하지 않는다. 복원 직전 코드가 이번 원본 또는 후보/부분 적용 상태인지 확인한다. 제3자 변경이면 덮어쓰지 않고 보고한다.
2. 검증된 archive에서 **표의 코드/시험 11개만** 원래 위치에 원래 mode로 복원한다. 금고·명부·DB·직원 설정을 과거 snapshot으로 되돌리지 않는다.

```sh
tar -xpf "$LOCAL_BACKUP/team-kit-before.tar" -C "$KIT_ROOT"
```

3. 11개 파일이 모두 변경 전 SHA-256·mode와 일치하고 새 `.rej` 등 부분 적용 부산물이 없는지 확인한다. 현재 패치에 의해 만들어진 부산물만 로컬 실행 기록과 대조해 처리한다. 표 밖 파일을 일괄 지우지 않는다.
4. 적용 코드가 한 번이라도 실행 중 프로세스에 로드됐을 가능성이 있으면, 최초 승인에 포함된 복원용 관리 재시작을 **한 차례** 수행한다. 같은 BUSY/상태 확인과 새 시작 시각·플랫폼 연결 확인을 적용한다. 두 번째 재시작 경로가 승인되지 않았거나 제한에 막히면 우회하지 않고 사용자/계획 담당에게 정확한 상태를 보고한다. 복원했으나 재시작하지 못한 상태는 복구 완료가 아니다.
5. 아래 수집 절차가 이미 실행됐다면 코드 원본 복원 후 다시 승인 범위의 기존 `./sync`로 수집 사본을 맞춘다. 운영 저장소에서 코드만 손으로 과거 상태로 바꾸어 두 번째 원본을 만들지 않는다. 외부 문서/API 변경을 되돌리는 절차는 없다(이번 재시도는 읽기에 한정).

## 수집 사본과 기록

운영 규칙에서 확인한 `./sync`는 본체 보관 후 `hermes/`, `launchd/`, `local-bin/`을 수집해 재생성한다. 코드만 복사하는 좁은 명령이 아니므로 후속 운영 승인에 이 수집 범위와 다른 작업 변경 보존을 명시해야 한다. 현재 단계에서는 실행하지 않았다.

```sh
(cd "$OPERATING_REPOSITORY" && ./sync)
git -C "$OPERATING_REPOSITORY" status --porcelain=v1
```

수집 뒤 `hermes/plugin-store/team-kit`의 11개 파일 해시가 운영 원본의 승인된 최종 상태(후보 또는 복원 원본)와 같은지 확인하고, 기타 변경은 다른 작업과 구분해 기획 담당에게 보고한다. 실제 운영 `./airport-check`는 기존 명령과 승인된 범위에서 수행한다. snapshot 검사와 실제 owner 입력 검사/assembler 검사를 구별한다. `./sync --commit`, 공개 생성·배포, 커밋·푸시는 이 승인 준비 단위에 포함하지 않는다. 푸시는 이후 실제 커밋/저장소/원격/브랜치 확인 화면에서 사용자가 별도로 승인해야 한다.

## 적용 후 사용자 읽기 재시도와 기록 방식

사용자가 기존 대상 직원의 기존 대화에서 **이미 선택한 범위의 읽기 요청**을 재시도한다. 범위 확대, 새 선택 저장, 자격 입력, 학습/업무 생성, 외부 메시지 전송은 요구하지 않는다.

| 관측 | 합격 근거 | 실패/차단 보고 |
|---|---|---|
| 준비→영속 도구 | 현재 세션/턴의 세 준비 소비자 실행과, 실제 저장된 현재 입력 뒤 읽기 도구 성공 | 준비 없음/영속 증명 없음/기타 도구 오류를 구별; 가짜 성공값이나 수동 DB 행 삽입 없음 |
| 기존 Notion 읽기 | 기존 범위의 원 요청 성공, 범위 밖 원 콘텐츠 요청 없음 | `APP_OUT_OF_SCOPE`, `APP_SCOPE_REQUIRED`, `APP_SCOPE_UNVERIFIED`, 자격/네트워크 오류를 구별 |
| 설정 진입·취소 | 설치 정보와 무관하게 같은 프로필의 기존 선택 표시, 취소 뒤 저장·연결·자격 변경 없음 | 선택 없음/선택지에서 기존 값 미확인 시 중단; 자동 선택/저장 금지 |
| 원본 보존 | 기존 로컬 조회로 전후 선택·grant·설정이 같은지 운영자 로컬에서 boolean으로 비교 | 페이지 ID·제목·본문·자격값·금고 원문·개인 경로를 공유 증거에 기록하지 않음 |

대화 저장은 기존 런타임 동작을 따른다. 읽기 재시도 결과는 성공/실패 수, 오류 코드, 단계별 boolean, 코드/패치 해시, runtime 신선도만 익명화한다. 계정이나 선택값을 해시해 공유하는 방식도 쓰지 않는다. 여기까지 실제 승인된 환경에서 확인하기 전에는 수준 3 복구를 주장하지 않는다.

## 추가 독립 검토 확인 사항
Scope-feedback 추가 독립 검토는 차단 0으로 수락했다. S1: 새 Notion 자격은 목록 조회 실패 전에 저장되지 않아 창 종료 시 재입력이 필요할 수 있다. S2: 실제 자격·scopes 재제출은 현재 읽기 확인 범위 밖이며 별도 쓰기 승인 없이는 실행하지 않는다. 기존 선택 범위 읽기·안내 표시·취소·저장 불변만 확인한다. 적용 후보·네 패치 해시·11개 복원 집합은 변하지 않는다.
