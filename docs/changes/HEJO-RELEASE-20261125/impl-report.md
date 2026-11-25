# 구현·자체 시험 — HEJO-RELEASE-20261125

릴리스 브랜치는 `hejo-release-0.2.8`이다. `git ls-remote --exit-code github refs/heads/main` 종료 0으로 공개 기준 `dee9247f7db71c3bba289a6a43961a38617ee770`를 확인하고 별도 작업 공간을 만들었다. R은 `e35ceb651bbefcaf1733241f5e9c62fb0c075ca2`, 트리는 `b8745d1e4d949054f0335dc8b4a5b22bc422361b`다. 구현·검증 로그는 릴리스 작업 공간의 `.build/hejo-release-20261125/` 아래에 있다.

## TASK-RL-01 버전과 회귀 확인

`git diff --exit-code c879029 HEAD -- app/Sources/PetController.swift app/Sources/PetTransitionClock.swift` 종료 0. 앞서 계측한 공개 후보의 창 전환 소스 두 파일이 이번 릴리스와 일치한다. `previous-transition-equivalence.log`.

`git worktree add -b hejo-release-0.2.8`와 임시 기준 작업 공간 생성 종료 0. `commit.log`의 `git commit -m 'hejo 0.2.8'` 종료 0. `git diff --name-only HEAD^ HEAD`에서 `app/Resources/Info.plist` 한 파일만 나왔다. `plutil -lint` 종료 0. 속성 목록 전체를 파싱해 `CFBundleShortVersionString`만 0.2.7 → 0.2.8, `CFBundleVersion`만 9 → 10으로 변했음을 확인했다. `version.patch`, `plist.log`.

| 명령 | 공개 기준 종료 | R 종료 | 로그 |
|---|---:|---:|---|
| `실행 환경 Python scripts/scan_private.py --repo, 격리 HERMES_HOME` | 0 | 0 | `baseline-tests/private.log`, `release-tests/private.log` |
| `실행 환경 Python scripts/scan_private.py --repo, 기존 명부 기준` | 0 | 0 | `baseline-tests/private-local.log`, `release-tests/private-local.log` |
| `bash scripts/test.sh, v4 환경 첫 실행` | 2 | 2 | `baseline-tests/full.log`, `release-tests/full.log` |
| `bash scripts/test.sh, 고정 regex 연결` | 1 | 1 | `baseline-tests/full-with-pinned-regex.log`, `release-tests/full-with-pinned-regex.log` |
| `bash app/scripts/test.sh` | 1 | 1 | `baseline-tests/app.log`, `release-tests/app.log` |

HEJO-SMOOTH v4의 시험용 Python, 실행 환경 workspace, 임시 HERMES_HOME·짧은 pytest basetemp를 사용했다. 첫 Python 명령은 `regex` 부재로 수집 중단했다. `gate/requirements.txt`에 고정된 `regex==2026.11.19`의 로컬 캐시를 양쪽 PYTHONPATH에 추가했고 실제 import와 버전을 확인했다. Python 환경과 작업 트리의 패키지는 수정하지 않았다.

Python 게이트·수락 시험의 최종 실패 집합은 다르다. R 종료 1, 공개 기준 종료 1. R 요약 6 failed, 505 passed. `comparison.json`.

- `gate/tests/test_delivery_parity.py::test_native_labels_outcome_and_repeat_are_idempotent`
- `gate/tests/test_gateway_progress.py::test_real_gateway_progress`
- `tests/acceptance/test_gate_delivery.py::test_at_hf_22`
- `tests/acceptance/test_gate_foundation.py::test_at_hf_08[True]`
- `tests/acceptance/test_ship.py::test_at84_fixed_sdk_pin_and_install_same_tag`
- `tests/acceptance/test_slack_move_gate.py::test_at_sm_10_11_12_actual_gateway_scheduler`

앱 시험의 최종 실패 집합은 같다. R 종료 1, 공개 기준 종료 1.  `comparison.json`.

- `AssertionError: Real settings metadata changed`
- `ModuleNotFoundError: No module named 'regex'`

`python3 compare_checks.py` 종료 1. RL-01 판정 미충족.

기준에서 `git grep -l -F 0.2.7 dee9247 -- .` 종료 0. 버전 원본 이외의 일치 24개는 문서·시안·배포 시험으로, 변경하지 않았다. 목록은 `0.2.7-references.log`.

- `docs/changes/60f149af-b64e-4d3a-9e8e-a1c7d4ea1045/impl-report.md`
- `docs/changes/60f149af-b64e-4d3a-9e8e-a1c7d4ea1045/spec.md`
- `docs/changes/60f149af-b64e-4d3a-9e8e-a1c7d4ea1045/verdict.md`
- `docs/changes/HEJO-DRAWER-INLINE-20261122/verdict.md`
- `docs/changes/HEJO-RECONNECT-20261124/impl-report.md`
- `docs/changes/HEJO-RECONNECT-20261124/spec.md`
- `docs/changes/HEJO-SMOOTH-20261124/design.md`
- `docs/changes/HEJO-SMOOTH-20261124/impl-report.md`
- `docs/changes/HEJO-SMOOTH2-20261125/impl-report.md`
- `docs/changes/HEJO-TELEGRAM-20261122/handoff-task07b.md`
- `docs/changes/HEJO-TELEGRAM-20261122/impl-report.md`
- `docs/changes/HEJO-TELEGRAM-20261122/tasks.md`
- `docs/changes/HEJO-TELEGRAM-20261122/verdict.md`
- `docs/changes/HEJO-UI-CLEAN-20261123/mockups/clean.html`
- `docs/changes/HEJO-UI-CLEAN-20261123/mockups/clean2.html`
- `docs/changes/HEJO-UI-CLEAN-20261123/mockups/final-2.html`
- `docs/changes/HEJO-UI-CLEAN-20261123/mockups/final-3.html`
- `docs/changes/HEJO-UI-CLEAN-20261123/mockups/final-4.html`
- `docs/changes/HEJO-UI-CLEAN-20261123/mockups/final.html`
- `docs/changes/HEJO-UI-CLEAN-20261123/mockups/improve-all.html`
- `docs/changes/HEJO-UI-CLEAN-20261123/mockups/simple.html`
- `docs/changes/f1c5ef47-8a5d-4479-871d-c48580bfdfdb/application-plan.md`
- `docs/changes/f1c5ef47-8a5d-4479-871d-c48580bfdfdb/impl-report.md`
- `tests/acceptance/test_ship.py`

### 새 실패의 최소 재현

`tests/acceptance/test_ship.py:218`의 AT-84 시험이 실제 `Info.plist`에서 0.2.7과 빌드 9를 직접 요구한다. 해당 시험만 `pytest -q tests/acceptance/test_ship.py::test_at84_fixed_sdk_pin_and_install_same_tag`로 실행한 결과는 공개 기준 종료 0, R 종료 1이다. 종료 코드와 단언 출력은 `baseline-tests/targeted/at84-old-version.log`, `release-tests/targeted/at84-old-version.log`에 있다. 허가 범위대로 시험을 유지했다. 전체 Python 시험에서는 공개 기준 5건, R 6건이 실패했고 차집합은 이 시험 한 건이다.

앱 전체 명령은 양쪽에서 `rooms_fixture.py`의 `regex` import와 설정 메타데이터 보호 검사에서 같은 실패를 기록했다. 고정 `regex`를 연결하고 이미 빌드한 각자의 시험 실행 파일로 건너뛴 하위 명령을 대조했다. 전체 앱 명령의 원래 종료 코드는 위 표에 있다.

| 하위 명령 | 기준 종료 | R 종료 |
|---|---:|---:|
| `시험용 Python Tests/rooms_fixture.py .build/app-tests` | 0 | 0 |
| `시험용 Python Tests/composer_target_fixture.py .build/app-tests` | 0 | 0 |
| `시험용 Python Tests/downloads_fixture.py .build/app-tests` | 0 | 0 |
| `시험용 Python Tests/web_pane_fixture.py .build/app-tests` | 0 | 0 |
| `시험용 Python Tests/review55_fixture.py .build/app-tests` | 0 | 0 |
| `시험용 Python Tests/test_hooks.py` | 0 | 0 |

원시 로그와 실제 `results.json`은 양쪽 `targeted/` 아래에 있다.

## TASK-RL-02 배포 준비

AC-02의 실패 집합 일치 조건을 충족하지 못해 후속 단계는 미실행이다. `git update-ref refs/heads/public`·배포 빌드·`install/hejo-ship prepare`의 실행 기록과 `prepared.json`은 없다. 다시 읽은 로컬 공개 참조는 `740f5be61f0f9826eae991039992fb17a57788f2`, 원격 `github/main`은 `dee9247f7db71c3bba289a6a43961a38617ee770`이다. `final-state.log`·`remote-final.log`.

증거 1은 후보 앱 시험 빌드와 버전 원본 대조, 증거 2는 격리 회귀와 하위 명령 대조다. 증거 3인 실제 배포 서명·준비는 미도달이다. 릴리스 커밋·수락 시험 변경 범위를 검토한 뒤 검증과 준비를 이어 간다.

## 보완 인계 v2 — AT-84와 hejo 0.2.8 배포 준비

아래 로그는 릴리스 작업 공간의 `.build/hejo-release-20261125/v2`/ 기준이다. `git for-each-ref --contains`로 기존 `e35ceb651bbefcaf1733241f5e9c62fb0c075ca2`가 로컬 릴리스 브랜치 한 곳에만 있음을 확인했다. `git ls-remote github` 종료 0, 원격에 표시된 12개 참조에서 이전 후보의 포함 여부는 모두 종료 1이었다. `remote-v2-preflight.log`와 `remote-v2-inclusion.log`.

`git commit --amend --no-edit` 종료 0. R′는 `570c611f11fb531a8a98eff9823348ea5c0d9f37`, 트리는 `06a026feeabf22436c8df44f8c9bd23bc6295732`, 유일한 부모는 `dee9247f7db71c3bba289a6a43961a38617ee770`다. `app/Resources/Info.plist`의 0.2.8/10과 `tests/acceptance/test_ship.py`의 같은 버전 단언만 바뀌었다. `git diff --check` 종료 0. `amend.log`·`release.patch`.

| 명령 | 공개 기준 종료 | R′ 종료 | 로그 |
|---|---:|---:|---|
| `실행 환경 Python scripts/scan_private.py --repo` | 0 | 0 | `baseline-tests/private.log`, `release-tests/private.log` |
| `실행 환경 Python scripts/scan_private.py --repo, 격리 홈` | 0 | 0 | `baseline-tests/private-isolated.log`, `release-tests/private-isolated.log` |
| `pytest -q tests/acceptance/test_ship.py::test_at84_fixed_sdk_pin_and_install_same_tag` | 0 | 0 | `baseline-tests/at84.log`, `release-tests/at84.log` |
| `bash scripts/test.sh` | 1 | 1 | `baseline-tests/full.log`, `release-tests/full.log` |
| `bash app/scripts/test.sh` | 1 | 1 | `baseline-tests/app.log`, `release-tests/app.log` |

모든 시험에 v1의 시험용 Python·실행 workspace·임시 HERMES_HOME·짧은 basetemp를 사용했다. 두 전체 시험 명령 모두 `gate/requirements.txt`의 고정 `regex==2026.11.19` 로컬 캐시를 읽기 전용 PYTHONPATH로 연결했다. import와 버전 검증 종료 0. 패키지 설치나 운영 설정 변경은 없다. `checks-console.log`.

Python 게이트·수락 시험 실패 집합은 같다. 후보 요약 5 failed / 506 passed.

- `gate/tests/test_delivery_parity.py::test_native_labels_outcome_and_repeat_are_idempotent`
- `gate/tests/test_gateway_progress.py::test_real_gateway_progress`
- `tests/acceptance/test_gate_delivery.py::test_at_hf_22`
- `tests/acceptance/test_gate_foundation.py::test_at_hf_08[True]`
- `tests/acceptance/test_slack_move_gate.py::test_at_sm_10_11_12_actual_gateway_scheduler`

앱 시험 실패 집합은 같다.

- `AssertionError: Real settings metadata changed`

양쪽 마지막 REVIEW55 fixture 통과 여부 True/True.

실행 커밋과 개별 실패 식별자를 대조한 `python3 compare.py` 종료 0. `comparison.json`.

`git update-ref refs/heads/public R′ 740f5be61f0f9826eae991039992fb17a57788f2` 종료 0. 준비 직전 원격 tip 확인 `remote-before-prepare.log`, 로컬 참조 이동 `update-ref.log`.

깨끗한 R′ 작업 트리에서 `bash app/scripts/build.sh` 배포 빌드 종료 0. 기존 배포 입력으로 빌드했고 비밀값은 기록에서 제외했다. `build.log`.

배포 앱의 BuildInfo 트리 `06a026feeabf22436c8df44f8c9bd23bc6295732`가 R′와 같다. dirty false, 버전 0.2.8/10, `codesign --verify --deep --strict` 종료 0. `build-info.json`.

`install/hejo-ship prepare --output .build/ship-0.2.8` 종료 0. `prepare.log`.

`.build/ship-0.2.8/prepared.json`의 commit `570c611f11fb531a8a98eff9823348ea5c0d9f37`, version `0.2.8`, build `10`, archive `hejo-0.2.8-arm64.zip`, size 6,732,946바이트, SHA-256 `1e83c79b0df1507b87dbba1d46f8e5b886edf1e30586649500138e286f060665`. 파일의 크기와 SHA-256을 다시 대조한 `python3 verify_prepared.py` 종료 0. `prepared-summary.json`.

증거 수준 1(배포 빌드), 2(대역·격리 시험), 3(실제 서명·압축 검증)을 확보했다. 원격 대상은 `github/main`, 커밋은 위 R′다. 사용자 화면 푸시 승인·게시·Sparkle 업데이트 확인이 남았다.

준비 뒤 원격 main의 tip은 계속 `dee9247f7db71c3bba289a6a43961a38617ee770`이다. `git ls-remote` 종료 0, 원격 tip → R′ 조상 검사 종료 0, R′의 원격 포함 검사 종료 1. `remote-final.log`·`remote-inclusion.exit`.
