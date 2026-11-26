# 구현 인계 — HEJO-TELEGRAM-REMOVE TASK-01·02

1. 받은 설계는 [handoff.md](handoff.md) 3판이다. 계획 커밋은 `cd3428b83b26e10bb556f7e4d0d822007ab34fd7`이며 3회차 계획 검증에서 승인됐다. 연합개발, 위험도 일반, 필요 증거는 수준 1·2와 운영판 조립 수준 3이다.
2. **보류(기준선 중단 조건)**. 공개판 앱 시험이 디스크 공간 부족으로 실패했다. 운영판의 기준선 pytest도 파일 복사와 임시 파일 생성에서 같은 오류가 났고 JUnit에 errors 413건이 기록됐다. 인계서와 AT-HTR-32(a)·(c1)에 따라 소스 수정 전에 중단했다.
3. 목표 구조는 디스코드만 등록하는 문과 연결마다 디스코드 조회를 한 번 보내는 앱이다. 이 단계에서는 기존 구조가 유지된다.
4. 두 기준 커밋에서 전용 작업 트리를 만들고 기준선 증거를 남겼다. 제품 코드, 수락 시험과 개발 main의 gate/ 5개 경로는 수정하지 않았다. 되돌리기 전 검증으로 개발 main의 `gate/telegram.py`, `gate/telegram_comments.py`, `gate/tests/test_telegram_comments.py`가 운영판 기준 blob과 각각 바이트 단위로 같은 것을 확인했다.
5. 설계 변경 없음. 전체 pytest의 설정 오류를 진단하기 위해 짧은 `PYTEST_ADDOPTS=--basetemp=…`로 다시 실행했다. Hermes 시험 venv와 실행 workspace에 이미 있는 runtime site-packages, 로컬 PyYAML 캐시와 Hermes 기본 번역 카탈로그를 읽기 전용으로 연결했다. 운영판 시험은 선례처럼 team-kit 라이브러리 경로를 지정했다. 가짜 Hermes 홈을 사용했다.
6. 임시 제품 코드 없음. 시험 로그와 JUnit은 각 트리의 `.build/telegram-remove/`에 있다. `exit-codes.txt`에 진단 재시도를 함께 기록했다.
7. 예정 변경은 기능 제거다. 변경 후 비교 증거는 미생성이다.
8. 새 수락 시험, 디스코드 시험 개정과 mutation check는 미실행이다.

## 9. 실행한 검사

각 명령의 작업 디렉터리는 13절의 해당 worktree, 로그 경로는 그 디렉터리 기준이다. 표의 pytest는 마지막 기준선 실행으로 두 판 모두 같은 명령 옵션을 사용했다.

| 검사 | 공개판 | 운영판 | 증거 파일 |
|---|---|---|---|
| `"$HEJO_PYTHON" -m pytest gate/tests tests/acceptance -q -o asyncio_default_fixture_loop_scope=function -p no:cacheprovider -rA --junitxml=.build/telegram-remove/pytest-baseline-final.xml` | 종료 1, 549건, 통과 547, 실패 2, errors 0, 건너뜀 0. (c1) 충족 | 종료 1, 937건, 통과 521, 실패 3, errors 413, 건너뜀 0. (c1) 불충족 | `.build/telegram-remove/baseline-pytest-final.txt`, `.build/telegram-remove/pytest-baseline-final.xml` |
| `"$HEJO_PYTHON" -m gate.tests.gateway_delivery` (PyYAML 캐시 연결 후) | 종료 0, `GATEWAY_EXIT clean` | 종료 0, `GATEWAY_EXIT clean` | `.build/telegram-remove/baseline-gateway-isolated.txt` |
| `bash app/scripts/build.sh` | 종료 0, `BUILD_OK` | 종료 1, Swift 중간 파일 생성 중 `No space left on device` | `.build/telegram-remove/baseline-build.txt` |
| `bash app/scripts/test.sh` | 종료 1, Swift 출력 스트림 `No space left on device`. 종료 검사에서 `Real settings metadata changed`도 관측 | 종료 1, 스크립트 임시 파일 `No space left on device` | `.build/telegram-remove/baseline-app.txt` |

- 실패 직후 `df -h`에서 기본 임시 경로가 놓인 데이터 볼륨의 여유 공간은 125 MiB(100% 사용), worktree 볼륨은 772 GiB였다. 공개판 설정 보호 검사에서 바뀐 항목과 변경 주체는 확인하지 못했다.
- 공개판 필수 디스코드 시험 `test_at_hd_46_follow_once_per_post_and_retry_after_failure`는 최종 기준선과 별도 재실행에서 상태 프레임이 기대보다 1건 많아 실패했다. 두 실패 후보를 지정한 재실행은 종료 1(통과 1, 실패 1), 로그는 `.build/telegram-remove/baseline-discord-race-retry.txt`다. 공개판의 다른 최종 기준선 실패 `test_at_hf_08[True]`는 선택적 모듈 `hermes_facility` 누락이다.
- 운영판 최종 기준선에서 디스코드 AT-HD-31 및 AT-HD-08 그룹은 실패했으나, 필수 기존 pytest 세 파일의 별도 실행은 91건 통과했다. 디스크 오류가 난 실행의 실패 목록은 합격 비교에 사용하지 않는다.
- 실제 도달 evidence는 공개 기준판 빌드 1과 가짜 홈의 양쪽 기준판 게이트웨이 시험이다. 새 변경본을 대상으로 확보한 증거는 없다.

## 10. 미검증과 남은 작업

TASK-01·02의 제품 변경, 시험 코드, 변경 후 JUnit, 개인값 검사, Google 호환 검사와 임시 조립, 개발 main의 5개 경로 복구를 수행하지 않았다. 디스크 공간 부족 때문에 운영판 앱 자체의 기존 빌드 실패 여부는 판정할 수 없으므로 AT-HTR-32(e) 면제 근거로 삼지 않는다. 운영 홈 쓰기, 게이트웨이 재시작, 운영 설정 변경과 푸시는 실행하지 않았다.

## 11. 발견한 별도 문제

필수 디스코드 시험에서 기준판 실패가 반복됐다. AT-HTR-32(a)·(c3)는 이 실패를 변경 후 기존 실패 예외로 허용하지 않는다. 시험 기대값과 디스코드 코드를 수정하지 않았다.

## 12. 다시 검토할 사항

임시 쓰기 공간을 확보하고 설정 보호 검사에 영향을 줄 수 있는 앱 시험 동시 실행이 끝난 뒤 기준 앱 시험과 운영판 기준선 pytest를 다시 실행할 수 있다. tmp 볼륨을 바꿀 경우 Unix 소켓 경로 길이 조건을 유지해야 한다. 안정된 환경에서도 필수 디스코드 시험 실패가 남으면 계획 담당이 원인과 수락 시험 범위를 판단한다. 기준선 중단 조건이 해소되면 인계서 9(1)부터 다시 시작한다.

## 13. 검토 대상 변경본

- 공개판 기준 `c22e6774604398f84351d69dd926ba3510d31aa2`, 브랜치와 worktree `hejo-telegram-remove-public-20261125`. 추적 파일 변경 없음. P 미생성.
- 운영판 기준 `7617b0d76dd3f21765e27d9a7f87e3454afdbac1`, 브랜치와 worktree `hejo-telegram-remove-ops-20261125`. 추적 파일 변경 없음. Q 미생성.
- 두 트리는 개발 main 작업 폴더의 형제 `../.worktrees/` 아래에 있다. 변경 후 JUnit은 두 판 모두 미생성이다.

## 2회 (2026-11-26) — TASK-01·02 구현 및 자체 시험

- 목적은 공개판과 운영판에서 텔레그램 연동을 제거하고 앱 연결당 디스코드 상태 조회 한 건을 보존하는 것이다. 인계서 3판을 적용했다. 설계와 수락 기준은 그대로다.
- 착수 시 시스템 데이터 볼륨 여유는 21 GiB였다. 두 트리의 이전 기준선과 종료 코드 파일을 각각 `baseline-old-diskfull/`에 보존했다. 이번 판정에는 새 기준선만 썼다. `preflight-disk.txt`와 `baseline-environment.txt`에 시작 조건을 기록했다. 고정한 Hermes 시험 환경, 번역 카탈로그와 PyYAML 캐시를 읽기 전용으로 사용했다.
- 문에서 텔레그램 시작·처리기 등록·기록과 작성 상태 전달을 제거했다. 앱에서는 설정 구역·상태 모델·프레임 처리를 제거했고 `welcome`마다 디스코드 조회를 유지했다. 안내판의 텔레그램 정의 여섯 개와 참조만 삭제했다. 운영판의 공용 댓글 어댑터와 그 전용 입장 규칙·시험·설치 안내도 제거했다. 디스코드 문·앱 상태와 공용 버튼 번역 소스는 각각 기준판과 바이트가 같다.
- 수락 시험 원본을 양쪽에 내용 변경 없이 복사했다. 새 pytest 10건은 등록·추적 파일·옛 자료 접근과 변경·규격·옛 앱 요청·기록장 계약을 확인한다. 앱 시험은 디스코드 설정 구역과 기능 목록을 확인하고, 로컬 소켓에서 조회에 응답한 뒤 첫 기록 적재가 이어지는 것을 확인한다. `history_baseline.py`도 기록 외 요청 종류와 연결당 조회 수를 검증하도록 맞췄다. 별도 mutation check는 생략했다. 파괴적 동작이 없는 제거 변경이며 실제 게이트·로컬 앱 소켓과 변경 전후 규격 비교를 사용했다.
- 두 판에서 수정 전 동일한 blob을 가졌던 기존 변경 경로 24개의 최종 결과가 같다. 운영판에는 기존 `HEJO-DISCORD.md`가 없어 공개판 문서만 개정했다. `test_discord.py`의 개정 결과는 바이트 단위로 일치한다. 두 판이 변경한 Swift 파일의 SwiftUI import는 각각 0건이다.

### 기준선과 변경 후 검증

증거 경로는 각 worktree의 `.build/telegram-remove/` 기준이다. 모든 pytest 실행은 지정 시험 venv로 `-m pytest gate/tests tests/acceptance -q -o asyncio_default_fixture_loop_scope=function -p no:cacheprovider -rA --junitxml=…`를 사용했다. 최종 후보판 pytest의 짧은 임시 경로는 기준선과 같은 `/tmp` 아래에 뒀다.

| 명령 또는 판정 | 공개판 | 운영판 | 증거 |
|---|---|---|---|
| 기준선 전체 pytest | 종료 1, 549건 중 통과 548·실패 1 | 종료 1, 937건 중 통과 934·실패 3 | `baseline-pytest.txt`, `pytest-baseline.xml` |
| 변경 후 전체 pytest | 종료 1, 520건 중 통과 519·실패 1 | 종료 1, 805건 중 통과 804·실패 1 | `after-pytest-final.txt`, `pytest-after.xml` |
| JUnit 노드 비교 | 종료 0, 허용 삭제 39·추가 10 | 종료 0, 허용 삭제 142·추가 10 | `after-junit-compare-final.txt` |
| `"$HEJO_PYTHON" -m gate.tests.gateway_delivery` | 기준선·변경 후 종료 0 | 기준선·변경 후 종료 0 | `baseline-gateway.txt`, `after-gateway.txt` |
| `"$HEJO_PYTHON" -c 'import gate.tests.history_baseline'` | 종료 0 | 종료 0 | `after-history-import.txt` |
| 런타임 Python `-B scripts/scan_private.py` | 종료 0 | 종료 0 | `after-scan-private-final.txt` |
| `bash app/scripts/build.sh` | 기준선·변경 후 종료 0 | 기준선·변경 후 종료 0 | `baseline-build.txt`, `after-build.txt` |
| `bash app/scripts/test.sh` | 기준선 0, 변경 후 재실행 0 | 기준선 0, 변경 후 재실행 0 | `baseline-app.txt`, `after-app-retry.txt` |
| `"$HEJO_PYTHON" app/Tests/network_fixture.py app/.build/app-tests` | 종료 0, AT-HTR-22 | 종료 0, AT-HTR-22 | `after-app-network.txt` |
| `bash app/Tests/HistoryBaseline.sh` | 종료 0, 측정용 앱 빌드 | 해당 측정용 앱이 운영판에 없음 | `after-history-driver-build.txt` |
| 런타임 Python `-I -B install/check_google_compat.py --component hejo --target <트리> --validate-build` | 해당 없음 | 종료 0 | `after-google-compat.txt` |
| `install/hejo-release <트리>/.build/telegram-remove/release-candidate/hejo` 및 `find -iname 'telegram*.py'` | 해당 없음 | 조립 0, 확인 0, 일치 파일 0. 조립 경로에 `app/` 없음 | `after-release.txt`, `after-release-files.txt` |

- 기준선과 변경 후 모두 JUnit errors·건너뜀 0이다. (c1)~(c4)를 충족한다. (a)의 필수 pytest는 양쪽 각각 100건이 통과했다. 공개판에 남은 실패는 `test_at_hf_08[True]`의 선택 모듈 누락, 운영판에 남은 실패는 `test_process_death_after_kit_switch_is_detected_on_rerun`이다. 각 판의 기준선에서 확인한 노드이며 이번 변경 파일과 (a)의 범위 밖이다.
- AT-HD-46은 공개판의 새 기준선에서 통과해 조건부 3회 재실행을 하지 않았다. 공개판 첫 후보 pytest는 작업 볼륨의 임시 경로가 기존 절대 경로 검사에 걸렸다. `after-volume-env/`에 보존했고 기준선과 같은 `/tmp` 경로 조건으로 전체 시험을 다시 실행했다. 초기 후보 앱 시험에서 공개판 AT92 키 포커스와 운영판 AT-UC-32 판단 버튼 표시가 각각 실패했다. 원래 기대값을 유지했고 재실행에서 두 판이 통과했다.
- 증거 수준은 두 판 모두 1(소스·빌드)·2(대역 통합), 운영판 조립 3에 도달했다. 임시 조립은 Q 커밋 전에 수행했다. 조립본의 `RELEASE`는 그때의 HEAD인 운영 기준 커밋을 표시한다. 조립 원본의 트리 ID는 Q와 일치한다. TASK-03은 Q로 별도 불변 릴리스를 조립해야 한다.

### 대상 변경본과 개발 main 정리

- 공개판 P `774c36169b03a58114a0908e363e74904a8101ba`. 브랜치와 worktree는 `hejo-telegram-remove-public-20261125`이다.
- 운영판 Q `adf54d76c967707078f19c7dab09d8a50f44d489`. 브랜치와 worktree는 `hejo-telegram-remove-ops-20261125`이다.
- 두 판에서 `git commit --only`로 이번 37개 경로만 각각 커밋했다. 검증한 소스 트리와 커밋 트리를 대조했고 두 worktree는 깨끗하다. `commit-P.txt`, `commit-Q.txt`, `after-tree-final.txt`에 기록했다.
- 개발 main에서 텔레그램 관련 세 파일과 운영판 기준 blob을 비교한 뒤 지정된 gate/ 다섯 경로만 HEAD로 되돌렸다. 이후 `git status --porcelain -- gate/`는 빈 출력이다. gate/ 밖 상태의 일치는 `development-main-cleanup.txt`에 기록했다.
- 서버 적용·설정 변경·메시지 발송·푸시는 미실행이다. 현재 명세 갱신과 운영 적용은 다음 작업에 속한다.

## 3회 — TASK-03 서버 적용 보류

- 대상은 `handoff-task03.md` 1판(`402f3e2d5c7efc91015ddeb5f3ee5e8dbb541975))과 운영판 Q `adf54d76c967707078f19c7dab09d8a50f44d489`다. Q의 HEAD와 깨끗한 트리를 확인했다. 위험도는 고위험이며 운영 증거 수준 3과 사장 실물 확인 4가 필요하다.
- AT-HTR-43 리허설을 시작해 권한 0700의 임시 `HERMES_HOME`에 가짜 자료를 만들었다. 첫 `hermes config get platforms.telegram.enabled`는 종료 1이었다. 별도의 읽기 전용 진단에서 같은 명령의 종료 1과 Hermes 시작 단계의 오류 `no dependency environment is committed for this install`을 확인했다. 이는 키 없음 응답이 아니다. 첫 조회가 차단되어 백업·설정 쓰기·삭제·복원을 수행하지 않았다. 이 작업이 만든 두 임시 홈은 정리했다.
- 리허설 실패 시 운영 단계로 진입하지 않는 인계서 9(0)을 적용했다. 착수 대조 중 `df -h /System/Volumes/Data`는 가용 85 GiB였으나 9(1)의 정식 링크·영수증·유휴 확인은 미실행이다. 서버 조립·서비스 내림·운영 백업·설치 전환·원본 삭제·설정 변경·푸시는 미실행이다. 롤백이 필요한 운영 변경은 발생하지 않았다.
- 증거는 `.build/telegram-remove/task03/rehearsal.json` 및 `rehearsal-diagnosis.json`이다. 시작 명령 형식과 실제 종료 코드, 정제된 오류 분류를 기록했다. 디렉터리는 0700, 파일은 0600이다. 운영 검증 AT-HTR-40~42와 실물 M1은 미실행이다.
- 재개 조건은 운영 홈 데이터와 분리된 임시 홈에서 이미 설치된 Hermes 실행 환경을 사용하는 승인된 방법으로 AT-HTR-43을 처음부터 통과하는 것이다. 9(1)부터는 그 뒤 실제 사전 조건을 다시 확인한다.
- 서버 적용과 AT-HTR-40~42 검증 뒤 보낼 M1 요청 문구는 다음과 같다. “디스코드 방 채널에서 직원에게 글을 한 건 보내고, 그 직원의 답이 hejo 앱과 디스코드 양쪽에 보이는지 확인해 주세요.” 이번 보류 결과에서 실물 메시지를 요청하거나 전송하지 않는다.

## 4회 — TASK-03 리허설 통과 판정 보류

- 대상은 `handoff-task03.md` 2판(`20751c683f956272d7c53bfedb1f2efb0ff533b3))과 깨끗한 운영판 Q `adf54d76c967707078f19c7dab09d8a50f44d489`다. 필요한 증거는 운영 수준 3과 사장 실물 확인 4다.
- 2판의 `hermes --print-runtime-command config` → 해당 스크립트를 실행 환경 venv Python `-I -c`로 실행하는 절차를 썼다. 최종 임시 홈 실행에서 설정 조회·설정·재조회·해제·복원 조회의 종료 코드는 차례대로 1·0·0·0·1이었다. 키 조회 출력은 키 없음 → `false` → 키 없음으로 일치했다. 임시 자료 삭제 뒤 백업이 그대로였고, 복원한 두 자료 경로와 임시 `config.yaml`의 파일 목록·SHA-256·권한이 최초 기록과 같았다.
- 첫 시도는 명령 전에 운영 홈 `find` 1건으로 멈췄다. 다음 시도는 최초 조회와 복원 조회의 전체 stderr가 달라 중단했고, 후속 `find`에 6건이 있었다. 최종 시도는 사전 `find` 종료 0·0건, 사후 `find` 종료 0·16건이었다. 명세가 지정한 설정 키 응답과 종료 코드를 비교했으며 최초 조회의 추가 stderr 6줄은 내용 없이 개수만 기록했다. 최종 사후 `find`의 일치 분류는 루트 1, 프로필 아래 7, cron 아래 4, 기타 4다. 변경 주체는 확인하지 못했다.
- 인계서의 운영 홈 무쓰기 조건을 입증하지 못해 AT-HTR-43 통과를 선언하지 않았다. 리허설에서 설정·백업·복사·삭제한 경로는 에이전트가 만든 임시 홈으로 지정했고 실행 뒤 정리했다. 9(1)의 운영 사전 확인부터 서비스 제어, 운영 설정 변경, 설치, 자료 삭제, 푸시는 미실행이다. 운영 롤백 대상은 없다. AT-HTR-40~42와 M1도 미실행이다.
- 증거는 `.build/telegram-remove/task03/rehearsal-v2.json`, `rehearsal-v2-run.json`, `rehearsal-v2-confirm.json`이다. 사후 운영 경로는 범주와 개수만 기록했다. 재개 전에 운영 파일 변경의 주체를 구분하면서 리허설 프로세스의 무쓰기를 판정할 방법을 계획 담당이 확정해야 한다.

## 5회 — TASK-03 운영 적용 시도 및 롤백

- **구현자 판단은 미완료, 롤백 확인**이다. `handoff-task03.md` 3판(`9b1b371`)과 운영판 Q `adf54d76c967707078f19c7dab09d8a50f44d489`를 대상으로 했다. 검증 4회의 AT-HTR-43 통과를 재사용했다.
- 사전 확인에서 시스템 볼륨 가용 84.7 GiB, 깨끗한 Q, 기존 `7617b0d76dd3f21765e27d9a7f87e3454afdbac1`, 링크 6개와 설치 영수증 일치, 게이트웨이·메일 신호 실행, 활성 턴·작업 0을 확인했다. 기존 설정 키는 없음이었다. 서비스를 내리기 직전 동일한 유휴 조건을 다시 확인했다.
- Q로 새 공용 릴리스를 조립했다. `RELEASE`는 Q, `telegram*.py`는 0개, `discord.py`와 `history.py`가 있었다. 조립은 기존 시험 venv로 수행했다. 운영에서 현재 선택된 런타임을 확인한 뒤 조립본 import와 `check_requirements()`를 다시 검증했다. 새 릴리스 상위 폴더는 조립 직후 0700에서 공용 릴리스 선례의 0755로 조정했다.
- 메일 신호 → 게이트웨이 순서로 내렸다. 텔레그램 자료 두 경로와 `config.yaml`을 승인된 0700 백업 폴더에 복사하고 SHA-256·권한 일치를 확인했다. 내림 구간의 `hermes config set platforms.telegram.enabled false`와 조회가 각각 종료 0이었다. Q 설치 1회는 종료 0이었다. 설치 전후 금고·관리 파일 해시는 같았고, 설정 해시 변경 0건과 영수증의 링크 전환 일치를 확인했다. 이어 원본 두 경로가 없어지고 백업이 유지됨을 확인했다.
- Q 게이트웨이를 올린 뒤 `/v1/history/capabilities`는 HTTP 200·`history-v1`이었다. 디스코드 로그인과 현재 작성자 기준 hejo·프로필 hejo 5개·디스코드·Slack·photon 연결을 관측했다. 그러나 AT-HTR-40의 `gateway_state.json`에 이전 작성자의 `telegram: disconnected` 항목 한 건이 남았다. 실제 텔레그램 연결 로그는 0건, 비활성화 경고는 1건이었다. AT-HTR-42의 신규 ERROR는 3건(hejo `hejo_primary_unavailable` 2건, cron 1건), Traceback 0건, hejo 민감값 패턴 검출 0건이었다. 오류의 발생 원인은 미확정이다.
- 두 실패 조건을 직접 확인한 뒤 준비 대기 중인 작업 프로세스에 인터럽트를 보내 인계서의 롤백 경로를 실행했다. 작업 로그의 `KeyboardInterrupt`는 이 수동 전환 기록이며 실패 원인은 위의 두 수락 조건이다. Q에서 메일 신호를 재개하기 전에 되돌리기에 들어갔다.
- 롤백에서 텔레그램 원본 두 경로를 복원하고 설정 키를 해제했다. 기존 설정 파일 복사본과 바이트가 달라 `cp -p`로 복원했으며 이전 릴리스 설치를 한 번 실행했다. 게이트웨이 → 메일 신호 순서로 올렸다. **AT-HTR-44 확인**에서 6개 링크·RELEASE·영수증 해시, 설정 키 없음, 설정 파일과 두 자료 경로의 목록·SHA-256·권한, 기존 플랫폼 연결, 허브 PID 불변, 기록 응답 200·`history-v1`을 확인했다. 롤백 재시작 로그의 새 ERROR/Traceback은 0건이었다.
- 승인된 백업은 보존했고 Q 조립본도 보존했다. 다음 시도 전에 Q에서 상태 파일의 이전 작성자 항목을 판정하는 계약과 신규 오류 원인을 검토하고, 이미 존재하는 두 경로를 어떻게 다룰지 인계서에 명시해야 한다. TASK-04와 푸시는 미실행이다.
- M1은 최종 운영 적용 통과 뒤 요청한다. 요청 문구는 “디스코드 방 채널에서 직원에게 글을 한 건 보내고, 그 직원의 답이 hejo 앱과 디스코드 양쪽에 보이는지 확인해 주세요.” 이번에는 메시지 발송 시험이나 M1을 수행하지 않았다.

### 실행 근거

증거는 `.build/telegram-remove/task03/`에 권한 0700/0600으로 보존했다. 민감값과 자료 내용 대신 상태·개수·해시·권한을 기록했다.

| 단계 | 명령·판정 | 증거 |
|---|---|---|
| 사전 확인 | `df -k`·Git·`launchctl print`·리스너와 상태 파일 대조 종료 0. 일반 `hermes config get`은 키 없음 종료 1 | `preflight-v5-readonly.json`, `preflight-v5-details.json` |
| 조립 | `install/hejo-release` 종료 0. 현재 런타임 Python 조립본 import 종료 0 | `release-v5.txt`, `release-import-v5.txt`, `release-active-runtime-v5.json` |
| 운영 전환·확인 | 내림 두 명령, config 쓰기와 확인, Q 설치 종료 0. AT-HTR-40·42 실패 | `operation-v5.jsonl`, `hashes-before-install-v5.json`, `hashes-after-install-v5.json`, `verification-observation-v5.json`, `new-error-groups-v5.json`, `new-error-allowlisted-markers-v5.json` |
| 롤백 | 이전 릴리스 설치·서비스 시작 종료 0. 운영 작업 전체는 롤백을 나타내는 종료 1. 후속 AT-HTR-44 직접 확인 종료 0 | `rollback-trigger-v5.json`, `final-v5.json`, `logs-rollback-v5.json`, `rollback-verify-v5.json` |

## 6회 — TASK-03 재적용 보류

- 대상은 `handoff-task03.md` 4판(`93cddf3`)과 운영판 Q `adf54d76c967707078f19c7dab09d8a50f44d489`다. AT-HTR-43은 검증 4회의 판정을 재사용했다.
- 9(1) 사전 확인은 종료 0이었다. 시스템 데이터 볼륨 가용 84.24 GiB, Q 작업 트리 변경 없음, 기존 `7617b0d` 공용 RELEASE·링크 6개·영수증 일치, 게이트웨이와 메일 신호 실행, 턴·작업 0을 확인했다. 기존 텔레그램 설정 키는 없고 20261125 백업은 존재했다. 20261126 백업 경로는 비어 있었다. 원본 자료와 설정 파일의 해시·권한은 읽기 전용 사전 기록에 남겼다.
- 9(2)의 5회 목록 SHA-256 대조 기준을 확인할 수 없어 멈췄다. 5회 조립 때 파일 목록 SHA-256을 기록하지 않았다. `release-v5.txt`에는 조립 성공 표식만 있고 `release-import-v5.txt`와 `release-active-runtime-v5.json`에도 파일 목록이나 그 SHA-256이 없다.
- 보완 확인으로 Q Git 객체와 조립 스크립트의 복사 대상을 사용해 기준 목록을 계산했다. 보존 조립본에서 기대한 51개 파일(합성 `RELEASE` 포함)의 바이트는 전부 일치했다. 비교 집합 SHA-256은 `bec08d5c60e9eac48243fe6da42fb7a48bfa1b489143379668ebe2df2bfed901`이다. 전체 파일 집합 대조는 추가 파일 21개로 종료 1이었다. 추가 파일은 전부 `__pycache__` 아래의 `.pyc`였다. `RELEASE`는 Q 전체 해시와 같았고 `telegram*.py` 0개, 운영 런타임의 조립본 import와 `check_requirements()`는 종료 0이었다. 새로 계산한 비교값은 5회 당시의 기록을 대체하지 않는다.
- 서비스 내림 직전의 24시간 오류 기준선 수집과 9(3)~(9)는 미실행이다. 조립본, 서비스, 운영 설정, 원본 자료, 두 백업 경로에는 쓰지 않았다. 이전 운영 릴리스가 계속 사용 중이다. 롤백·M1·푸시는 미실행이다.
- 계획 담당이 Q Git 객체와 보존 조립본의 파일 대조를 재사용의 기준으로 인정할지, 추가 Python 캐시를 어떻게 판정할지 정해야 한다. 이후 재개 시 운영 유휴 상태와 오류 기준선을 다시 측정한다.

| 검사 | 실제 결과 | 증거 |
|---|---|---|
| 9(1) 디스크·Git·설치 링크와 영수증·서비스·유휴 사전 확인 | 종료 0. 일반 config get은 키 없음 종료 1 | `.build/telegram-remove/task03/preflight-v6.json` |
| Q 기대 파일과 보존 조립본 파일 집합 대조 | 종료 1. 기대 파일 51개 일치, 추가 21개 | `.build/telegram-remove/task03/release-integrity-v6.json` |
| 조립본 런타임 import·추가 파일 분류와 5회 기록 확인 | 종료 0. 추가 파일 21개 모두 Python 캐시, 5회 목록 SHA-256 없음 | `.build/telegram-remove/task03/release-evidence-v6.json` |

## 7회 — TASK-03 서버 적용 및 자체 검증

- **구현자 판단은 운영 적용 및 자동 확인 통과, M1 대기**다. 인계서 5판(`d7aef56`)에 따라 AT-HTR-43과 9(2)의 기존 판정을 재사용했다. 보존된 운영판 Q `adf54d76c967707078f19c7dab09d8a50f44d489` 조립본으로 전환했다.
- 사전 확인에서 시스템 데이터 볼륨 가용 84.24 GiB, 기존 릴리스 `7617b0d` 링크 6개·영수증 일치, 진행 중 턴·작업 0을 확인했다. 서비스 내림 직전에 직전 24시간 `gateway.error.log`의 오류 45건과 정규화한 오류 종류 9개, 두 로그의 inode·크기를 기록했다. 로거 및 메시지 첫 낱말의 조합은 비밀이나 식별자가 남지 않도록 지문으로 기록했다.
- 메일 신호 → 게이트웨이 순으로 내렸다. 새 0700 백업 `hejo/backups/telegram-remove-20261126/`에 텔레그램 자료 두 경로와 `config.yaml`을 권한 보존 복사해 해시·권한을 대조했다. 내림 구간에서 `hermes config set platforms.telegram.enabled false` 한 번과 Q 설치 한 번이 각각 종료 0이었다. 설치 전후 해시 대조에서 금고·관리 파일 변경 0, 루트·프로필 설정 변경 0(비활성화 명령 뒤 기준), 영수증 전환 일치를 확인했다. 백업 검증 뒤 텔레그램 원본 두 경로를 삭제했다.
- 게이트웨이 → 메일 신호 순으로 올리고 두 서비스가 실행된 상태에서 수락 시험 4판을 적용했다. **AT-HTR-40** 링크 6개·영수증·RELEASE는 Q이고, `capabilities`는 HTTP 200·`history-v1`이다. 디스코드·hejo·프로필 hejo 5개·Slack·photon은 현재 게이트웨이가 기록한 connected였다. 텔레그램은 현재 게이트웨이 항목이 없고 이전 PID의 disconnected 항목만 남았다. 허브 PID는 동일했다.
- **AT-HTR-41** 원본 두 경로는 없고 새 백업의 목록·SHA-256·권한이 원본 기록과 같았다. 20261125 백업도 5회 기록과 일치한다. **AT-HTR-42** 신규 ERROR 0건, 기준 밖 오류 0건, Traceback 0건, 텔레그램 연결 로그 0건, 비활성화 경고 1건, 디스코드 로그인 표식 있음, hejo 민감 패턴 0건이었다. 재시작 뒤 일반 설정 조회도 `false`였다.
- 운영 증거 수준 3을 확보했다. 롤백 조건은 발동하지 않았다. 기존 운영 결함 TD-2(`hejo_primary_unavailable`)는 별도 작업 후보다. TASK-04, 백업 삭제, 푸시는 미실행이다. 사장 M1은 증거 수준 4의 남은 항목이다.
- **M1 요청** “디스코드에서 hejo와 연결된 방 채널에 직원에게 글을 한 건 보내고, 그 직원의 답이 디스코드와 hejo 앱 양쪽에 보이는지 확인해 주세요.”

| 실행 또는 검사 | 실제 결과 | 증거 |
|---|---|---|
| 사전 점검 및 최근 24시간 오류 기준 수집 | 종료 0. 기준 ERROR 45건, 정규화 종류 9개 | `.build/telegram-remove/task03/preflight-v7.json`, `error-baseline-v7.json` |
| 백업·`hermes config set`·Q 설치·원본 삭제·서비스 재시작 | 운영 스크립트 종료 0. 게이트웨이·메일 내림과 올림, 설정 변경, 설치 모두 종료 0 | `operation-v7.jsonl`, `data-before-v7.json`, `hashes-before-install-v7.json`, `hashes-after-install-v7.json` |
| AT-HTR-40~42와 후속 읽기 확인 | 종료 0. 운영판 Q, HTTP 200·history-v1, 두 백업 해시 일치와 원본 부재 확인 | `final-v7.json`, `logs-new-v7.json`, `postcheck-v7.json` |

## 8회 — TASK-04a 공개판 통합 및 자체 시험

- **구현 및 자체 시험 완료, 계획 담당 검토 대기**다. `handoff-task04.md`(`4c6b4b7`)를 따라 공개판 작업 트리 `hejo-telegram-remove-public-20261125`에서 작업했다. TASK-03과 M1의 기존 판정을 재사용했다.
- `git fetch github main` 종료 0. 가져온 기준은 `7540da13639b1094774195ea6815b3d0d4cdf826`이다. 공개판 P `774c36169b03a58114a0908e363e74904a8101ba`에서 `git merge --no-ff github/main`을 실행해 충돌 없이 합쳤다. 병합 커밋은 `5a8daa33d29e99b63c50ced079581c47d6f43fc8`이다.
- `docs/ARCHITECTURE.md`와 `docs/spec/current/hejo-discord.md`에 인계서 문장을 반영했다. `tests/acceptance/HEJO-TELEGRAM-REMOVE.md`는 개발 main의 4판과 바이트가 같다. `tests/acceptance/test_telegram_remove.py`는 AT-HTR-02에서 현재 명세와 아키텍처 문서를 검사하도록 두 제외 항목만 없앴다. 제품 소스 변경은 병합 결과에만 있다.
- 후보 커밋은 **`886ec5c4b7cf3d1f81a01754ab6822bf97335f09`**다. 위 네 경로만 `git commit --only`로 커밋했다. 시험한 네 경로의 diff 지문을 커밋 직전에 재확인했고 작업 트리는 깨끗하다. `git merge-base --is-ancestor github/main HEAD`와 P 포함 확인이 모두 종료 0이었다.
- 검토 대상으로 기록하는 공개 푸시 후보는 위 worktree의 `github` 원격 `main` 브랜치다. 푸시·앱 배포·버전 변경·서버 쓰기·백업 삭제는 미실행이다. 이 단계의 증거 수준은 1·2이며, 자동 불러오기 시험은 로컬 실제 HTTP/WS 및 AppKit 하네스까지 실행했다.

### 실행 결과

증거는 공개 작업 트리의 `.build/telegram-remove/task04/` 기준이다.

| 검사 | 실제 결과 | 증거 |
|---|---|---|
| `git fetch github main`, `git merge --no-ff github/main` | 각각 종료 0 | `fetch.txt`, `merge.txt`, `baseline-tip.txt`, `merge-commit.txt` |
| 필수 pytest 4파일(AT-HTR-32(a), AT-HTR-02 포함) | 종료 0, 100건 통과 | `acceptance-required.txt` |
| 전체 pytest 및 JUnit 대조 | 기준 549건 중 548 통과·1 실패, 후보 520건 중 519 통과·1 실패. 두 pytest 종료 1. 기준·후보 오류 0, 건너뜀 0, 새 실패 0. JUnit 비교 종료 0 | `baseline-pytest.txt`, `pytest-baseline.xml`, `candidate-pytest.txt`, `pytest-after.xml`, `junit-comparison.json` |
| 기준선용 임시 worktree 삭제 | `git worktree remove` 종료 0 | `baseline-cleanup.txt` |
| `-m gate.tests.gateway_delivery`, `import gate.tests.history_baseline`, 런타임 Python `scripts/scan_private.py` | 각각 종료 0 | `gateway.txt`, `history-import.txt`, `private-scan.txt` |
| `bash app/scripts/build.sh`, `bash app/scripts/test.sh` | 각각 종료 0. 앱 시험 첫 실행 통과, 재실행 0회 | `app-build.txt`, `app-test-1.txt` |
| `app/Tests/network_fixture.py app/.build/app-tests` | 종료 0, AT-HTR-22 PASS, 연결당 디스코드 상태 조회 한 건과 첫 기록 적재 확인 | `network-fixture.txt` |
| `bash app/Tests/HistoryTransport.sh` 및 `--legacy`, `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py` | 빌드 각각 종료 0, pytest 종료 0 및 69건 통과 | `autoload-build.txt`, `autoload-legacy-build.txt`, `autoload-tests.txt` |
| `git commit --only` 후 깨끗한 트리, `git merge-base --is-ancestor github/main HEAD` | 종료 0 | `final-commit.txt`, `final-tree.txt`, `exit-codes.txt` |

전체 pytest에 남은 실패는 양쪽 모두 `test_at_hf_08[True]`의 선택 모듈 `hermes_facility` 누락이다. 필수 수락 시험의 실패나 설치 대상의 변경으로 분류하지 않았다.

## 9회 — TASK-04a-2

- **자체 시험 중단, 정리 커밋 보류.** `handoff-task04.md` 2판(`937a436`)에 따라 공개 worktree `hejo-telegram-remove-public-20261125`에서 `886ec5c4b7cf3d1f81a01754ab6822bf97335f09`에 `github/main`을 합쳤다. 일반 위험도, 요구 증거 수준 1·2다. 정적 검사와 임시 홈 기반 게이트 통합 증거를 확보했다. 앱 전체 시험은 아래 실패에서 중단됐다.
- `git fetch github main` 종료 0, 기준 `f8d91c5082c3fda36ee8223b6adf900348b3909e`. `git merge --no-ff github/main`은 지정된 네 충돌로 종료 1이었다. `gate/telegram.py` 삭제와 `AppDelegate.swift`의 사장 프로필 연결을 유지하고, 공용 창고 행에서 텔레그램 구절을 제거했다. 두 규격 변경 이력을 합치고 AT-SM-02 해시를 갱신한 뒤 `git commit --no-edit` 종료 0. 병합 커밋이자 현재 HEAD는 **`a2959d51e328baa444fd84bdb6d53b506b8899ec`**다. `git merge-base --is-ancestor github/main HEAD` 종료 0.
- 정리 대상은 `PetSettingsWindow.swift`·`OwnerProfileTests.swift`의 설정 문구, 사장 프로필 현재 명세 표, 게이트 사장 프로필 시험, 수락 시험 원본 사본 2개, AT-HTR-04 상시 검사다. 두 수락 시험 문서는 개발 main과 `cmp` 종료 0. 새 AT-OP-14는 기존 기록 행과 디스코드 전송 대응표 바이트 보존, 둘째 글의 새 이름 표시를 검증한다. 사장 프로필 동작을 바꾸는 코드는 추가하지 않았다. 정리 변경 일곱 경로를 작업 트리에 보존했고 시험 때와 중단 때의 diff SHA-256이 일치한다.
- AT-HTR-04 일회 비교에서 원격 기준 규격의 텔레그램 정의 6종과 세 `oneOf`의 해당 참조만 제거한 결과가 병합 규격과 일치했다. 병합 규격 SHA-256은 `d72ed5d1eaba6e505e8720f0d0723e43f1a9aa1248fca6096c97bf8a921cb6c2`다.

### 실행 결과

증거는 공개 worktree의 `.build/telegram-remove/task04b-merge/`에 있다.

| 검사 | 실제 결과 | 증거 |
|---|---|---|
| 병합 및 AT-HTR-04 규격 통합 비교 | 병합 커밋 생성, JSON 비교 종료 0 | `merge-conflicts.txt`, `merged-tip.txt`, `merge-commit.txt`, `schema-merge-check.json` |
| AT-HTR-02 및 필수 pytest 5파일 | 각각 종료 0, 필수 시험 117건 통과, AT-OP-14 포함 | `at-htr-02.txt`, `acceptance-required.txt`, `acceptance-required.xml` |
| 전체 pytest와 AT-HTR-32(c1)~(c4) | 기준선 566건 중 565 통과·1 실패, 후보 537건 중 536 통과·1 실패, 양쪽 종료 1. 오류·건너뜀·새 실패 0. 삭제·추가 노드 허용 범위 일치, JUnit 비교 종료 0 | `pytest-baseline.txt`, `pytest-baseline.xml`, `pytest-after.txt`, `pytest-after.xml`, `junit-comparison.json` |
| 기준선 임시 worktree 제거 | 종료 0 | `baseline-cleanup.exit` |
| `-m gate.tests.gateway_delivery`, `import gate.tests.history_baseline`, 런타임 Python `scripts/scan_private.py` | 각각 종료 0 | `gateway.txt`, `history-import.txt`, `private-scan.txt` |
| `bash app/scripts/build.sh` | 종료 0 | `app-build.txt` |
| `bash app/scripts/test.sh` | 종료 1. 사장 프로필 단위 시험(AT-OP-20·21·22·24~34·36)은 통과. `AT-CS-02 confirmation button lies on screen and receives key input: 26/close-input` 단언에서 중단. 재실행 0회 | `app-test-1.txt` |
| 자동 불러오기 하네스 빌드(신규·`--legacy`) | 각각 종료 0 | `autoload-build.txt`, `autoload-legacy-build.txt` |
| 사장 프로필 앱 전송 시험, 별도 `network_fixture.py` AT-HTR-22, 자동 불러오기 pytest | 앱 실패 후 중단으로 미실행 | `app-test-1.txt` |

두 전체 pytest의 동일 실패는 `test_at_hf_08[True]`에서 선택 모듈 `hermes_facility`가 누락된 경우다. 앱 실패는 `ConnectionsTests.swift`의 재시작 확인창 검사에서 화면 위치·창 표시·키 윈도우 상태를 함께 확인하는 단언이다. 이 단언만으로 실패한 조건을 특정할 수 없다. 시험 중 다른 worktree의 AppKit 시험 프로세스도 관찰됐으며, 실패와의 인과는 확인되지 않았다.

인계서가 앱 재실행을 허용한 항목은 AT89와 AT-UC-32다. AT-CS-02 실패를 계획 담당에게 인계한다. 정리 커밋과 최종 푸시 후보는 미생성이다. 계획 담당의 판정 이후 앱 시험과 남은 항목을 확인해 정리 커밋을 만들 수 있다. 푸시·앱 배포·서버 쓰기는 미실행이다.

## 10회 — TASK-04a-2 정리 커밋

- 공개 worktree `hejo-telegram-remove-public-20261125`에서 지정한 일곱 경로만 `git commit --only`로 커밋했다. 정리 커밋 **`1ca2cbbf25ddf8da0697e03175fb25292dabf701`**, 부모 **`a2959d51e328baa444fd84bdb6d53b506b8899ec`**. 커밋 전후 diff의 SHA-256은 기존 시험 지문 `6c212e59c3fdfb04f59b720e4bd4d3917aa8241931ba9c276bd803e856e4e46f`와 일치했다. 작업 트리는 깨끗하다.
- 검증 11회에서 같은 트리의 앱 전체 시험 종료 0과 AT-CS-02·AT-HTR-22 통과를 확인했다. 이번에는 정리 커밋에서 남은 자동 불러오기와 사장 프로필 전송 시험을 `run-check.sh`로 실행했다.
- 대상 원격은 `github`, 브랜치는 `main`이다. `git ls-remote github refs/heads/main` 종료 0. 원격과 로컬 추적 tip은 **`425d5650a1ab520ac9746c7f26a4a26299c80a48`**로 앞서 있다. `git merge-base --is-ancestor github/main HEAD`와 원격 tip 해시를 쓴 동일 검사 모두 종료 1. 반대 방향 검사도 종료 1이므로 정리 커밋은 원격에 없다. `git merge-tree --write-tree HEAD 425d5650a1ab520ac9746c7f26a4a26299c80a48` 종료 0, 충돌 0건. 실제 병합과 푸시를 보류했다.

증거는 공개 worktree의 `.build/telegram-remove/task04b-merge/`에 있다.

| 검사 | 실제 결과 | 증거 |
|---|---|---|
| 지정 일곱 경로 커밋 및 시험 지문 비교 | `git commit --only`와 커밋 전후 `cmp` 종료 0, 작업 트리 변경 0 | `cleanup-commit.txt`, `cleanup-precommit.sha256`, `cleanup-commit.sha256`, `cleanup-final-tree.txt` |
| `bash app/Tests/HistoryTransport.sh` 및 `--legacy` | 각각 종료 0 | `cleanup-autoload-build.txt`, `cleanup-autoload-legacy-build.txt` |
| `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py` | 종료 0, 69건 통과 | `cleanup-autoload-tests.txt`, `cleanup-autoload-tests.xml` |
| `bash app/Tests/OwnerProfileTransport.sh` | 종료 0, 4건 통과 | `cleanup-owner-profile.txt` |
| 원격 포함 확인 및 병합 사전 검사 | 원격 tip과 후보가 갈라졌고 사전 검사에서 충돌 0건 | `cleanup-remote.txt`, `cleanup-tracking-ancestor.exit`, `cleanup-remote-ancestor.exit`, `cleanup-candidate-in-remote.exit`, `cleanup-merge-tree.txt`, `cleanup-merge-tree.exit` |

계획 담당에게 최신 원격 tip을 포함할 다음 절차와 검증 범위 결정을 인계한다. TASK-04b 앱 배포·M2·백업 삭제는 공개 푸시 이후에 남아 있다.

## 11회 — 재병합(425d565)

- 공개 worktree `hejo-telegram-remove-public-20261125`에서 정리 커밋 `1ca2cbbf25ddf8da0697e03175fb25292dabf701`에 `github/main`의 HEJO-ALERT-SEEN tip `425d5650a1ab520ac9746c7f26a4a26299c80a48`을 합쳤다. `git fetch github main`과 `git merge --no-ff github/main` 각각 종료 0, 충돌 0건. 병합 커밋은 **`1fa08c624828a6184156d602a8ca647b78d9dbfa`**다.
- 병합 트리 `b56d39119db082279d9a1f26949b9e1936c5f69a`가 사전 검사에서 기록한 트리와 일치한다. 규격 변경 0건이며 작업 트리는 깨끗하다. 병합 외 코드 수정은 없었다.
- 지정된 축소 시험을 `task04b-merge/run-check.sh` 환경으로 실행했다. 기존 기준선은 재측정하지 않았다. 전체 pytest의 유일한 실패는 기존 `tests/acceptance/test_gate_foundation.py::test_at_hf_08[True]`의 선택 모듈 `hermes_facility` 누락이다.
- 시험 뒤 `git ls-remote github refs/heads/main` 종료 0. 원격과 로컬 추적 tip은 병합한 `425d5650a1ab520ac9746c7f26a4a26299c80a48`이었다. `git merge-base --is-ancestor github/main HEAD`와 원격 tip 해시를 쓴 동일 검사 모두 종료 0. 역방향은 종료 1로 원격 반영 전이다.

증거는 공개 worktree의 `.build/telegram-remove/task04c-merge/`에 있다.

| 검사 | 실제 결과 | 증거 |
|---|---|---|
| 필수 pytest 5파일 | 종료 0, 117건 통과, 오류·건너뜀 0 | `required-pytest.txt`, `required-pytest.xml` |
| 전체 pytest | 종료 1, 557건 중 556건 통과·기존 1건 실패, 오류·건너뜀 0. JUnit 실패 집합 검사 종료 0 | `full-pytest.txt`, `full-pytest.xml`, `pytest-check.txt` |
| `bash app/scripts/build.sh` | 종료 0 | `app-build.txt` |
| `bash app/scripts/test.sh` | 첫 실행 종료 0, 재실행 0회. AT-HD-50~53·AT-HTR-22·사장 프로필 앱 시험 통과 | `app-test-1.txt` |
| 런타임 Python `scripts/scan_private.py` | 종료 0, 지적 0 | `private-scan.txt` |
| 원격 및 트리 확인 | 원격 조회 종료 0, 원격 tip의 후보 조상 확인 종료 0, 작업 트리 변경 0 | `remote-tip.txt`, `tracking-ancestor.exit`, `remote-ancestor.exit`, `final-tree.txt` |

계획 담당이 공개 worktree의 위 커밋을 검증한 뒤 `github/main`을 다시 확인하고 푸시 승인 대상을 확정한다.
