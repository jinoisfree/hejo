[설계 인계: HEJO-PACK-RESTORE TASK-02 / 운영 저장소 원격 반영(갈라진 main 병합)]

0. 기준: 운영 저장소 로컬 `main` = TASK-01 커밋 `86c3560349f4f3431c329df9d2912d48eab63931`, `origin/main` = `d746518b`, 공통 조상 `4bbc16dd` / 2026-11-26 / 사용자 지시 "남은 것 모두 진행" / 연합개발
1. 목적: TASK-01 커밋을 포함한 로컬 `main`을 강제 없이 `origin/main`에 올릴 수 있게 한다(빨리 감기 가능한 병합 커밋). 푸시는 사용자 승인으로 플러그인이 한다.
2. 수락 기준:
   - AC-T2-01: 병합 커밋 M의 부모가 로컬 `main`(86c35603 이후 HEAD)과 `origin/main`이다. `git merge-base --is-ancestor origin/main M`과 `git merge-base --is-ancestor 86c35603 M`이 모두 종료 0이다.
   - AC-T2-02: `hermes/`·`launchd/`(sync 사본) 아래는 M과 병합 전 로컬 `main`이 같다(`git diff <병합 전 main> M -- hermes launchd`가 비어 있음). 실행본이 원본이라 원격 쪽 사본으로 실행본 상태를 거꾸로 바꾸지 않는다. 원격 고유 커밋(`110d2e02`)의 `hermes/` 변경 중 실행본에 없는 것이 있으면 목록만 보고한다(이 작업에서 실행본에 적용하지 않는다).
   - AC-T2-03: 그 밖의 경로(`sync`, `starter-*`, `local-bin/`, `tests/`, 루트 스크립트, `docs/`)는 줄 단위로 병합한다. 원격 고유 변경(`110d2e02`·`238ce406`)은 살리고, 같은 내용이 로컬에 이미 있으면 로컬을 쓴다. 의도 판단이 필요한 충돌이 하나라도 있으면 병합을 중단(`git merge --abort`)하고 충돌 목록을 result로 보고한다.
   - AC-T2-04: 병합 뒤 `./airport-check` 종료 0. 루트 `tests/`의 `test_sync.py`·`test_starter_runtime.py`·`test_make_starter.py`·`test_starter_public.py`·`test_maintenance_scripts.py`·`test_schedule_sources.py`는 병합 전 로컬과 같은 환경에서 대조해 새 실패 0.
   - AC-T2-05: 실행본 무변경. 이 작업은 `~/.hermes`를 읽기만 하고 게이트웨이를 재시작하지 않는다. `./sync`를 실행하지 않는다(다른 작업·자동 기록 파일이 섞이지 않게).
3. 유지할 것: 강제 푸시·리베이스 금지, 다른 작업의 미커밋 파일(운영 저장소 작업 트리의 M 표시 파일, HEJO-TEST-BASELINE 실행본 변경) 미포함, TASK-01 커밋 내용 그대로.
4. 방법: 운영 저장소에서 별도 worktree를 로컬 `main` HEAD로 만들고(브랜치 `pack-restore-integrate-20261126`) 거기서 `git merge --no-ff origin/main`을 실행한다. 통과하면 운영 저장소 본 체크아웃의 `main`을 M으로 빨리 감기한다(`git merge --ff-only`). 작업 트리의 다른 미커밋 파일과 겹치면 빨리 감기하지 말고 보고한다.
5. 위험도: 일반(되돌릴 수 있는 Git 이력 통합, 실행본 영향 없음). 증거 수준 1·2.
6. 보고: 공개 보고는 이 폴더 `impl-report.md`에 "TASK-02" 절로 덧붙인다(실제 프로필 이름·개인 경로 금지). 증거는 운영 저장소 작업 폴더 `evidence/task02/`에 둔다. result에 푸시 대상(운영 저장소 경로, `origin`, `main`, M 전체 해시)을 적는다.
7. 금지: git push, 강제 옵션, 리베이스, 실행본·게이트웨이 변경, `~/.hermes/bin` 변경(다른 세션 담당), `--rebaseline`.
