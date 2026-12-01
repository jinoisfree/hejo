# HEJO-QUEUED-PROOF TASK-01 구현 인계

## 설계와 범위

[설계 인계](handoff.md) · [계획 검증](plan-review.md) · [수락 시험](../../../tests/acceptance/HEJO-QUEUED-PROOF.md). 연합개발, 고위험, TASK-01 증거 기준은 수준 2와 원인 재현이다. 비공개 운영 기준 커밋은 `666c1c62e3ae905642c8c91b96104a46bf3cc422`다. 후보는 운영 저장소 형제 worktree `../.worktrees/hermes-hejo-jino-queued-proof-20261201`에 있다. 브랜치 이름은 worktree 이름과 같다. 아래 증거 경로는 이 worktree 기준이다.

## 원인과 변경

- 기준본에서 AT-QP-00·01·02·02b를 실행했다. Hermes 클래스 훅 판정은 거짓이었고, 대기 턴 B는 환경이 B로 넘어가도 원본을 찾지 못했다. A 턴의 첫 실패는 기본 어댑터와 Runner의 실제 바쁜 처리 갈래(`queue`·`steer`)에서도 [미재현]이다. 대기 턴을 고치고 재발 위치를 볼 수 있도록 실패 이유 로그를 남겼다.
- `hermes_reply/plugin.py`는 사장 ingress를 Hermes에 넘기기 직전에 네 값으로 묶어 최대 256개를 보관한다. 같은 키는 갱신하고 맨 뒤로 보낸다. 등록·찾기의 짧은 임계 구역에는 메모리 연산만 있다. hejo 인스턴스 처리 훅 감싸개와 그 ContextVar 연결을 제거했다. Slack 버튼의 독립된 ContextVar는 사전 시험에서 import 누락을 발견해 복구했다.
- `hermes_owner_chat.py`는 문 원본과 event·환경의 일치 여부를 확인하고, 검증에 사용한 묶음과 원본을 함께 반환한다. 기존 공개 함수의 인자와 반환 구조를 보존한다. 검증 실패 이유만 경고에 담는다. `answered_employee_message`, `files_docs/files.py`, `report_status.py`는 검증에 사용한 묶음으로만 후속 동작을 수행한다.
- `learning.py`의 `report_review_denial`에 검토 사장 판정을 합쳤다. `learning_review.py`·`learning_report.py`·`report_review.py`에서 같은 판정을 부른다. 거부 이유를 돌려주므로 결합 검토 경로는 기존 플랫폼 불일치 문구를 유지한다. 기존 장소 검사, 원본 인용, 보고 기록 반영 경로를 사용한다.
- 새 `tests/test_hejo_queued_proof.py`는 실제 기본 어댑터와 대역 문을 연결한다. 대기·바쁜 턴, 원본 질의의 실패·시간 한도, 소비처 전송 대상, 크기·축출·재등록, 확인 중 항목 변경, 학습 보고 검토와 Slack 회귀를 보호한다. `test_owner_provenance_hejo.py`와 `test_hejo_work_wait.py`는 글마다 등록하는 고정값만 반영했다. 나중 글을 같은 event에 덮어 쓰던 기존 시험은 두 번째 글에 별도 등록을 만든다. 두 파일의 기존 assert AST는 동일하다.
- 설계 차이와 임시 제품 코드 없음. 의미 변경은 정당한 대기 턴과 hejo 학습 보고 검토의 성공이다. 첫 턴 관측과 운영 실패 이유 분류는 TASK-02 이후 남는다.

## 검증 근거

- 기준 재현 `zsh .build/queued-proof/pytest-run -q -v -s <kit>/tests/test_hejo_queued_proof.py`(당시 AT-00·01·02·02b 5개). 종료 1, 기대한 AT-01만 실패, 4개 통과. `.build/queued-proof/cause.log`.
- 기준 AC-05·12 회귀 `-k 'qp05b or qp11b'`. 종료 0, 3개 통과. `.build/queued-proof/regression-base.log`.
- 수정본 수락 시험 53개 통과. 실제 기본 어댑터·가짜 문·임시 DB·가짜 보고 저장소를 썼으며 증거는 수준 2다. `.build/queued-proof/acceptance-final.log`. Slack 버튼과 기존 작업 전환 고정값 수정 뒤 관련 묶음을 다시 실행했다. 종료 0, 503개 통과. `.build/queued-proof/related-final.log`.
- 변이 시험에서 B 조회를 첫 글로 바꾸고, 직원 글 소비처에서 확인 뒤 다시 조회하도록 바꿨다. 세 시험이 모두 기대대로 실패했다(종료 1). 변이는 이 시험 프로세스의 import에만 적용했다. `.build/queued-proof/mutation.log`.
- AT-QP-06·07b·12 검색과 소비처 목록은 `.build/queued-proof/static.log`와 `.build/queued-proof/consumers.txt`. `git diff --check`와 후보 역방향 적용 확인은 종료 0. `./airport-check --snapshot "$PWD"`는 후보 미러 검사에서 종료 0. `.build/queued-proof/airport.log`.
- 첫 기준 전체 시험은 `.build/queued-proof/baseline.log`에 보존했다. 첫 실행 후 기존 학습 예약 검사 한 건이 실제 환경 파일을 읽는 것을 확인했다. 시험 출력에 비밀 값은 포함되지 않았다. 후속 기준·후보 비교는 그 노드를 실행 대상에서 제외하고, hejo 소스 경로를 지정했으며, 임시 Unix 소켓 경로를 짧게 해 같은 조건을 맞췄다.

## 후보와 운영 경계

후보 패치는 `.build/queued-proof/candidate/candidate.patch`, 파일별 전후 해시는 `.build/queued-proof/candidate/SHA256SUMS.tsv`다. 증거 폴더는 검토와 다음 적용 단계 판정까지 보존한다. Hermes 본체, hejo 문과 앱, 운영 플러그인, 직원 데이터에는 적용하지 않았다. TASK-02의 교체·검사·재시작과 AC-10·11 실물 관측은 별도 단계다. 운영 롤백은 [명세 4절](spec.md#4-운영롤백task-02)의 교체 전 체크와 복원 절차를 따른다.

## TASK-01 판단

**보류.** 같은 격리 조건에서 기준본 5,750개 통과, 후보 5,803개 통과, 양쪽 종료 1이다. 통과 수 차이 53개가 새 수락 시험과 같고 실패 노드도 같다. 기존 실패 2개는 `test_live_soul.py`가 삭제 프로필 보관 폴더를 활성 프로필로 포함해 공통 문구를 요구하는 시험이다. 실환경 검증 노드 1개는 위에 기록한 환경 파일 접근 때문에 후속 두 실행에서 제외했다. 운영 저장소 규칙이 시험 실패 상태의 커밋을 금지해 후보는 미커밋으로 보존했다.

- 기준 전체 비교 `python3 -B .build/queued-proof/baseline-export-run.py -q --deselect <kit>/tests/test_learning_live.py::test_enabled_homes_match_launchd_arguments <kit>/tests`. 기준 커밋을 임시로 내보내고 시험 종료 후 정리했다. 종료 1. `.build/queued-proof/baseline-safe.log`.
- 후보 전체 비교 `zsh .build/queued-proof/pytest-run -q --deselect <kit>/tests/test_learning_live.py::test_enabled_homes_match_launchd_arguments <kit>/tests`. 종료 1. `.build/queued-proof/candidate-final.log`. 두 명령에 같은 배정 hejo 소스를 `QP_HEJO_SOURCE`로 지정했다.
- `python3 -B .build/queued-proof/compare-suite.py` 종료 0. 신규 오류·실패 0, 기존 실패 2, 통과 수 +53. `.build/queued-proof/suite-comparison.log`.
- 운영 기록장에는 읽기 전용으로 개수만 집계했다. 후보 검증 전후 각각 339개, 차이 0. `.build/queued-proof/journal-comparison.log`.

검토 대상은 기준 커밋 위의 미커밋 후보 11파일과 패치 SHA-256 `dc711cbc22b54b1beba1e868d034826b959f2021a1f895b44fb0db9dbdaed211`이다. 운영 원격은 `origin`이며 승인할 대상 커밋은 아직 없다. 계획 담당은 후보와 검증 근거를 확인하고, 기존 실패 두 건과 실환경 검사 한 건의 처리에 대한 보완 계획을 확정한 뒤 TASK-01을 재판정한다. TASK-02는 그 판정 뒤 이어진다.

## V-1 보완과 TASK-02 사전 확인

- 이번 지시에서 기준본과 동일한 `test_live_soul.py` 실패 두 건을 기술 부채로 기록하고 커밋을 진행하도록 명시했다. 실패 원인은 삭제 프로필 보관 디렉터리를 활성 프로필 시험에 포함하는 기존 조건이다. 운영 환경 파일을 읽는 검사 한 건도 기존 기술 부채다.
- 운영 후보 브랜치에 11파일만 `git commit --only`했다. 후보 커밋은 `3ac3086ea1e1f98cdb5162992a5fff3ab47ad3ac`이며 파일별 커밋 바이트의 SHA-256은 후보 명세와 11개 모두 같다. `.build/queued-proof/candidate-commit.log`.
- TASK-02 ①에서 운영 저장소 main의 기준 커밋, 서버 기존 파일 10개의 기준 SHA-256 일치와 신규 시험 파일 미존재를 확인했다. 게이트웨이 시작 후 300초가 지났지만, 갱신 중인 런타임 상태가 두 차례 `active_agents=1`을 기록했다. 명세 4절의 유휴 조건에서 멈췄다. `.build/queued-proof/preflight.log`.
- 보관 연습·운영 교체·재시작·AT-QP-20·운영 main 수집과 커밋은 미실행이다. TASK-02 증거 수준 3은 미도달이다. 다음 시도는 ①부터 새 상태와 기준 해시를 확인하며, 위 후보 커밋을 그대로 사용한다.

## TASK-02 재시도 결과

- 유휴 샘플은 11:32:30부터 기록했다. 11:41:02와 11:41:32 모두 상태 갱신 2분 이내, 활성 작업 0건, 미종료 턴 0건이었다. 11:41:39 재시작 직전도 세 조건을 충족했다.
- 검토된 후보 `3ac3086ea1e1f98cdb5162992a5fff3ab47ad3ac`를 적용했다. 롤백 연습, 원본 10파일 보관, 후보 11파일 교체와 해시·권한 확인을 마쳤다. 새 파일은 0644에 시험 디렉터리의 소유자와 그룹을 따랐다. 권한 0700의 백업은 후보 worktree `.build/queued-proof/task02/backup/`에 보존했다(308 KiB, 작업 판정 뒤 정리).
- 게이트웨이 재시작 1회. 새 프로세스는 파일 교체 뒤 시작했고 기존 플랫폼 연결 14개가 복구됐다. 롤백은 0회다. 게이트웨이의 경고 두 건은 과거 기록에도 있었다. 직원 로그에서 새 team-kit 예외 0건을 확인했다. 적용 시각·PID·경고 내역은 운영 저장소 `docs/changes/HEJO-QUEUED-PROOF-20261201/ops-targets.md`의 적용 결과에 있다.
- AT-QP-20 통과. 재시작 전후 `hermes-plugin-store --check`, 새 실행 원본 두 모듈의 게이트웨이 Python import 모두 종료 0. TASK-02 증거 수준 3에 도달했다.
- 운영 main에서 `./sync`, `./airport-check`, 지정된 12경로의 `git commit --only`가 모두 종료 0이다. 운영 커밋은 `6774aa4255b84edd88443557771ce30222c72735`이다. 실행 원본·미러·커밋의 후보 파일 11개 SHA-256이 일치하며 운영 main과 후보 worktree 작업 트리는 깨끗하다.
- 증거는 후보 worktree `.build/queued-proof/task02/`의 `idle.log`, `deploy.log`, `candidate-store.log`, `candidate-restart-command.log`, `at-qp-20-store.log`, `at-qp-20-import.log`, `gateway-warning-comparison.log`, `sync.log`, `airport-main.log`, `main-commit.log`에 있다.
- `git ls-remote origin refs/heads/main` 종료 0, 원격은 `90e7c1786426681fdead559005894c165ae8853f`다. `git merge-base --is-ancestor` 종료 1로 운영 커밋의 원격 포함을 확인하지 못했다. 분기 수는 로컬 전용 4, 원격 전용 10이다(`remote-read.log`). 푸시는 미실행이다. AT-QP-21·21b 사장 관측과 최종 판정이 남았다.

## V-2 원격 통합

운영 worktree의 `hermes-hejo-jino-queued-proof-merge-20261201`에서 운영 main `6774aa4255b84edd88443557771ce30222c72735`와 읽기로 받은 `origin/main` `90e7c1786426681fdead559005894c165ae8853f`를 합쳤다.

- 병합 커밋 `bc8337fc144ead47d13561c67fff524ba35fe192`. Git이 두 겹친 파일을 자동 병합했다. 글 ID 등록부·수신 등록·옛 훅 제거와 원격의 발행 버튼 정책·의견 보류 처리를 모두 유지했다. 원본 확인 시험의 등록부 고정값과 원격의 요청 접수 안내 시험이 함께 남아 있다.
- 첫 전체 비교에서 통합본의 원격 인계 시험 7개가 삭제된 `_HEJO_TURN` 고정값을 참조해 실패했다. `test_project_hejo_referral.py`의 같은 입력을 등록부에 넣고 복원하도록 바꾼 커밋은 `f8a48a089e9bbb36cb58f5d8ee057fd1ddaad5fd`다. 제품 코드는 추가 변경하지 않았고 기존 assert 42개도 그대로다. 집중 시험은 수락 53개와 원격 인계 7개를 합쳐 60개 통과다.
- 전체 비교 최초 실행은 기본 hejo 체크아웃에서 원격 시험이 요구하는 이력 fixture를 찾지 못해 두 번 모두 수집 단계 종료 2였다. 비교에는 두 변경본 모두 해당 fixture를 보유한 hejo `guide-buttons-public` 커밋 `851d87f3253e9faddef2cd349cfc2dc315e6188d`를 `QP_HEJO_SOURCE`로 썼다. 임시 `HERMES_HOME`과 기존 시험 한 건 deselect 조건은 유지했다. 원격 단독 종료 1, 5,744개 통과·29개 실패. 고정값 수정 뒤 통합본 종료 1, 5,797개 통과·같은 29개 실패. 비교 종료 0, 새 실패 0, 통과 +53. 최종 코드의 `./airport-check --snapshot "$PWD"` 종료 0.
- 최종 통합 후보는 `1c17f6d40226c783779d2b16b9b97fca62e39eae`다. 마지막 커밋은 `ops-targets.md` 한 파일만 담는다. 실행 원본과 SHA-256이 다른 기존 파일 27개와 서버에 없는 원격 신규 파일 6개를 나눠 기록했다. 운영 로컬 main을 통합본으로 옮기면 자동 수집에서 미설치 원격 변경이 되돌아갈 수 있어 그대로 뒀다. 각 변경의 설치 작업에서 해당 실행 원본과 운영 로컬 main을 맞춘다.
- 최종 후보는 운영 main과 읽기로 확인한 원격 tip을 모두 포함한다. 서버의 배포 파일 11개 해시는 적용 때와 일치하고 운영 로컬 main은 `6774aa42`다. 이 단계의 증거는 수준 2다. 기존 서버 적용 증거 수준 3은 유지한다. 원격 쓰기와 서버 변경은 미실행이다.
- 증거 폴더는 통합 worktree의 `.build/queued-proof/merge/`다. `merge.log`, `parents.log`, `auto-merge-lineage.log`, `remote-installation.tsv`, `referral-fixture-check.log`, `assertions.log`, `origin-suite.log`, `merged-suite.log`, `suite-comparison.log`, `airport-final.log`, `live-preserved.log`, `remote-final.log`, `ops-doc-commit.log`를 보존했다.

## V-3 인계 소비처 보완

- `project_referral.hejo_propose`는 `current_owner_turn_in_session`이 함께 반환한 게이트·event·루프·원본만 사용한다. 원본 확인 실패와 `project_continuation` 거부 문구, 답글·첨부 거부 조건과 문구를 유지했다.
- `test_project_hejo_referral.py`에 등록부 삭제와 다른 게이트·event로 교체하는 경합 한 시험을 두 사례로 추가했다. 실제 시험 게이트의 원본 질의가 끝난 뒤 등록부를 바꾼다. 확인에 쓴 게이트의 인계 대상 질의와 승인 제안만 관측하며, 교체 게이트의 호출과 승인 전 전달은 0회다. 제품 수정 전에는 두 사례가 실패했다(`race-before.log`). 수정 뒤 수락 시험 53개를 포함한 집중 시험 62개가 모두 통과했다(`focused.log`).
- `grep -rn current_hejo_turn hermes/plugin-store/team-kit/lib`의 세 줄은 `plugin.py` 정의와 `hermes_owner_chat.py` import·호출뿐이다(`current-hejo-turn.log`). `./airport-check --snapshot "$PWD"` 종료 0(`airport.log`).
- 같은 게이트웨이 Python, 임시 `HERMES_HOME`, hejo `guide-buttons-public` 소스와 기존 deselect 조건으로 통합본 전체를 실행했다. 종료 1, 5,799개 통과, 원격 `90e7c178` 단독과 같은 실패 29개, 신규 실패 0(`merged-suite.log`, `suite-comparison.log`). 원격 단독은 기존 `merge/origin-suite.log`의 5,744개 통과·29개 실패를 사용했다. 증거 수준 2다.
- 두 파일만 담은 최종 후보 `28e8894c1a5a418c0ce4824753313c9d31e253a8`를 작업 브랜치 `hermes-hejo-jino-queued-proof-merge-20261201`에 커밋했다. 커밋의 두 파일 SHA-256이 시험한 바이트와 같다(`tested-sha256.txt`, `commit.log`). 운영 로컬 main은 `6774aa4255b84edd88443557771ce30222c72735`다. 서버 파일과 원격은 쓰지 않았다. 증거 폴더는 운영 worktree `.build/queued-proof/v3/`다.
