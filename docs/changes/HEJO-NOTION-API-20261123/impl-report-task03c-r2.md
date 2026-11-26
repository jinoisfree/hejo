# TASK-03C-R2 적용·복구 준비 보고

수락된 app_setup.py 한 파일 delta의 별도 코드 archive와 좁은 실행 절차를 준비했다. 새 실행기의 가짜 경로 시험 17묶음이 통과했다. 운영 제목 파일은 before 해시·0644 그대로이며 실제 readiness나 운영 apply/restore는 실행하지 않았다. 고위험 준비 증거 수준은 **2**이고, 독립 검토·최종 추가 검토/승인·실환경 제목 표시와 AT-HNA-06은 후속이다.

## 완료한 준비와 변경 범위

- [준비서](title-deployment-plan.md)에 고정 입력, 후속 실제 관측·행동별 readiness, 한 번 적용·사후 확인·실패 시 자기 파일만 복구하는 명령을 정리했다.
- [한 파일 실행기](logs/task03c-r2/deploy-title.py)는 기존 R1의 해시로 고정한 경로/readiness 원시 함수를 재사용한다. 기존 고정 여섯 파일 입력·실행기는 수정하지 않는다. 이번 대상/manifest/패치를 고정하고 다른 파일을 대상으로 받는 옵션·force·sync를 제공하지 않는다.
- 실제 경로·모드·설치 링크 6개·대상 before 및 관련 설치 코드 14개 해시를 읽기 확인했다. 새 비추적 archive에 before.py·after.py·archive.json 세 파일만 보관했다. 폴더는 0700, 파일은 0600이다. metadata는 manifest와 canonical source 경로의 SHA-256이며 실제 경로 원문이나 개인자료는 넣지 않았다.
- [한 화면 최종 검토 자료](logs/task03c-r2/final-review.md)는 실제 제품 패치와 새 한 파일 실행·복구 범위, 검증·미완료를 연결한다. 아직 승인 기록이 아니며 과거 여섯 파일 승인을 재사용하지 않는다.

대상은 `lib/hermes_facility/app_setup.py` 한 파일이다. before는 `c9e8fc068f37bcd6e1c3ac74570b0c42f75e895d6eeab97b6c780f8c5a4b0ea4`, after는 `d3acf2ad4031c7a86736204604fd5c86f90bfd03b143d8d012e620e9127bef7f`다. 수락된 제품 패치 `3d9af993854f242ff7dc45b8a1c334bdf8988e04636a0ae1614956c699a87203`를 그대로 적용해 archive의 후보를 만들었다. 제품 동작/시험 패치를 수정하거나 다시 실행하지 않았다. 새 두 시험 파일은 운영 적용 대상이 아니다.

실행기 SHA-256은 `58696d251d5bb30ceff6f89905944e1fb9de3a82cc0aadaa057377aa18ac2a07`, 별도 [manifest](logs/task03c-r2/manifest.json)는 `c03d9520276c37ef4a602290145a4c27f18125f3f7823a6af07a11a4e338aa35`다. source와 새 archive의 실제 위치는 지정 구현 worktree의 비추적 `.build/task03c-r2-local/paths.json`에 있다. 이전 archive 위치도 구별해 기록했다. 새 archive는 준비됐으므로 후속에서 prepare를 다시 실행하지 않고 validate로 검증한다.

## 유지한 경계

apply는 대상 before 해시·모드·canonical 경로와 관련 설치 코드 14개의 기준, archive·패치 무결성 및 실제 최신 검사 성공/idle/겹침 없음 근거를 요구한다. restore는 알려진 자기 after 파일만 before로 복구하며 이미 before이면 무변경을 보고한다. 무관 수집 HEAD/status/읽기 실패나 다른 코드 변경으로 자기 복구를 막거나 그 자료를 복원하지 않는다. 미보존 수집 항목의 sync 차단은 유지한다.

행동별 fingerprint는 자기 source/해시·모드·파일 identity/mtime에 묶이고 apply에는 관련 코드 해시도 포함한다. 기존 R1의 5분 freshness·실제 검사 출력 해시·명시적 false 관측을 유지했다. 복구는 실제 실패 검사 코드를 허용한다. temp 쓰기/fsync 뒤 대상 stamp를 다시 확인하고 한 번 원자 replace한다. 도중 외부 편집은 보존하고 충돌로 보고한다. 이 검사는 전역 writer 잠금이 아니므로 실제 정비 구간은 후속 인계에서도 필요하다.

코드 적용/복구 재시작 예산은 각각 0회다. 현재 gate의 새 CLI 프로세스 생성→설치 connections dispatcher→app_connect의 매 요청 setup adapter import/생성→scopes 호출을 읽고 해시와 판정 항목을 [archive-check](logs/task03c-r2/archive-check.json)의 callChain에 남겼다. 실제 사용자 연결 저장 뒤 RESTART_REQUIRED와 구별한다.

## 실제 검증과 실패 처분

| 실제 명령 | 결과 | 증거 |
|---|---|---|
| `python3 -B logs/task03c-r2/test-deploy-title.py WORKTREE` | 최종 종료 0, 가짜 경로 17묶음 PASS, stderr 비어 있음·예상 밖 격리 거부 0 | [실행](logs/task03c-r2/executor-test-run.json), [stdout](logs/task03c-r2/executor-test.stdout.jsonl), [stderr](logs/task03c-r2/executor-test.stderr.log) |
| `deploy-title.py inspect --source SOURCE --collection COLLECTION` | 종료 0, BASELINE·0644·관련 기준 일치, 수집 미보존 7항목 | [읽기 관측](logs/task03c-r2/inspect-current.json) |
| `deploy-title.py prepare --source SOURCE --collection COLLECTION --archive TITLE_ARCHIVE` | 종료 0, 별도 archive 3파일, 운영 쓰기 0 | [준비](logs/task03c-r2/prepare-current.json) |
| `deploy-title.py validate --source SOURCE --collection COLLECTION --archive TITLE_ARCHIVE` | 종료 0, 실제 새 archive 검증 | [검증](logs/task03c-r2/validate-current.json), [실제 명령/원문 출력 해시](logs/task03c-r2/commands-current.json) |
| `python3 -B logs/task03c-r2/check-evidence.py WORKTREE` | 종료 0, 기존 증거·소스·두 archive·결과 해시·구문·Git 상태 확인 | [증거 감사](logs/task03c-r2/evidence-check.json) |
| worktree `git diff --exit-code`·`git status --porcelain`·`git rev-parse HEAD` | 각각 종료 0, diff/status 출력 없음, HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41` | 같은 증거 감사의 gitChecks |

inspect/prepare/validate는 모두 `python3 -B logs/task03c-r2/deploy-title.py`로 실행했다. SOURCE/COLLECTION/TITLE_ARCHIVE는 비추적 실제 입력이다. 원문은 비추적 로컬에 보존하고 공개 산출물에는 종료 코드·해시·안전한 상태만 남겼다. 실제 readiness 파일은 없다.

시험은 실제 코드만 읽어 복사한 임시 source/수집 저장소와 가짜 HOME/HERMES_HOME, 가짜 readiness를 사용했다. 네트워크·fixture 밖 쓰기·허용 밖 프로세스/읽기 차단을 유지했고, Git 탐색도 fixture 위로 벗어나지 않게 제한했다. 종료 후 fixture 제거와 운영 코드 불변을 단언했다. 제품 API나 실제 계정은 실행하지 않았다.

17묶음에는 정방향·복구·멱등성, 정확한 3파일 archive, archive 재사용 경로/metadata/모드 변조, 대상 해시/모드/경로 충돌, 관련 소스 변경, stale·busy·알 수 없음·동시 작업 거부가 포함된다. 실패 검사 코드로의 명시 복구, 무관 수집 파일 추가·수집 HEAD 변경·조회 실패 후 자기 복구도 통과했다. 실행기 호출 전후 가짜 수집 파일/모드(가짜 `.git` 포함) 비교로 성공 동작 및 거부 동작의 수집 불변을 확인했다. replace 실패는 원래 파일을 남겼고, fsync 중 편집과 replace 직후 외부 편집은 `RECOVERY_CONFLICT`로 보존했다. 소스의 다른 파일과 원래 모드도 유지됐다.

초기 두 실행은 종료 1이었다. 첫째는 시험 audit가 fixture 내부 `git -C`를 cwd 없음으로 거부한 구성 오류다. fixture 안의 -C 경로만 허용하도록 고쳤다. 둘째는 가짜 `.git`을 숨겼을 때 Git이 상위 worktree를 탐색해 조회 실패 기대값과 달라진 경우다. 가짜 환경의 Git ceiling을 설정하고 실행기에도 수집 인자가 실제 저장소 루트인지 검증해 잘못된 상위 저장소 진단을 막았다. [attempt01](logs/task03c-r2/attempt01-executor-test-run.json)·[attempt02](logs/task03c-r2/attempt02-executor-test-run.json) 및 각 stdout/stderr를 보존했다. 이후 변경한 실행기 시험만 재실행해 통과했다. 보호 조건이나 기대값을 완화하지 않았다.

## 보존·미완료와 다음 단계

기존 산출물 127개, 기존 여섯 파일 archive 13파일, 운영 여섯 후보 및 기존 제목 helper/관련 설치 코드가 보존됐다. 새 archive 세 파일과 그 모드·해시도 일치한다. 수집 HEAD/status는 준비 전후 같았고 `OTHER_WORK_UNPRESERVED` 7항목은 여전히 남는다. 개인자료 내용을 읽거나 바이트 보존을 입증한 것은 아니므로 sync는 계속 차단한다.

운영 제목 파일은 여전히 before 상태다. 운영 apply/restore·airport-check·실계정 요청·비밀 파일 읽기·재시작·sync·커밋·푸시는 실행하지 않았다. 수락 제품/전체 시험도 반복하지 않았다. 구현 worktree 제품 코드는 무변경이며 공식 산출물만 계획 담당 문서 폴더에 남겼다.

다음 담당은 준비 실행기·실제 변경본·가짜 시험과 보존 증거를 검토하고, 새 한 파일 범위의 최종 추가 검토 및 실제 적용/복구 인계를 확정한다. 실제 사용자 제목 표시·연결·읽기와 AT-HNA-06, 이후 수집·Git 반영은 미완료다. 구현 담당의 자체 시험을 독립 검토나 운영 적용 성공으로 표시하지 않는다.
