# TASK-03A 구현 인계: 적용·복구 준비

## 판단과 범위

[확인] **배정한 준비 산출물·실행기 자체 시험 완료, 운영 적용 보류**다. [현재 handoff TASK-03A](handoff.md)를 수행했다. 연합개발·고위험, 필요한/도달한 실행기 증거 수준은 2다. 최종 독립 검토(V-HNA-03)와 AT-HNA-06은 미충족이다. 제품 후보를 새로 수정하지 않았고, TASK-01/02의 전체 시험을 반복하지 않았다.

받은 기준은 hejo `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`, 설치된 18번 적용 상태 위 TASK-02 후보 패치다. 현재 구현 worktree의 diff/status는 비어 있고 HEAD도 같다. 실제 공식 산출물은 [deployment-plan.md](deployment-plan.md), 이 보고와 [logs/task03a/](logs/task03a/)이며 tasks의 TASK-03A 상태 칸만 갱신했다. 운영 설치/수집 코드·계정·재시작·sync·커밋·푸시는 실행하지 않았다.

## 더한 것과 책임

- deployment-plan은 제품 4개·구현 회귀 시험 2개의 대상과 전체 전후 해시, 현재 기준, 보존 차단, 명시 적용/복원 명령, 검사/실사용 관측, 재시작 0회와 후속 B 저장의 경계를 정리한다.
- `manifest.json`은 이미 수락한 TASK-02의 두 패치와 6파일 전후 해시 및 기존 18번 코드 11개의 보존 해시를 집계한다. 후보 원본을 다시 만들지 않았다.
- `deploy.py`는 고정 여섯 코드 파일의 inspect/prepare/명시 apply/restore만 담당한다. 운영 경로 기본값, 수집 쓰기·sync·재시작·계정 동작, 차단 우회 옵션은 없다. 제품 경로에 설치하지 않는 이번 배포 준비 도구다.
- `test-deploy.py`는 가짜 설치/수집 저장소에서 실행기를 시험한다. 실제 git metadata와 patch를 사용하고 executor의 디스크 고장/동시 수정만 주입한다. 제품 callback을 성공 대역으로 교체하지 않는다.

범위 밖 구조/저장 계약 변경과 삭제한 제품 경로는 없다. 준비 도구의 code archive는 worktree의 비추적 `.build/task03a-local/`에만 있다. 공식 공개 산출물에 개인 절대 경로를 넣지 않았다.

## 현재 기준과 차단 근거

[baseline.json](logs/task03a/baseline.json): 설치/수집의 6대상은 모두 TASK-02 before 해시이며, 18번의 기존 11개도 설치·수집 양쪽이 적용 후보 해시와 일치했다. team-kit 링크 6개는 같은 canonical 원본을 가리킨다. 설치 gate와 구현 worktree connection_runtime 해시는 같고 TeamKit.run의 매 명령 subprocess와 고정 hermes-connections import 경로를 확인했다. remote_app의 제품 호출은 discovery/app_connect 경로다. 따라서 코드 적용과 원본 복원의 gateway 재시작 예산을 각각 0회로 준비했다. B의 저장 뒤 RESTART_REQUIRED는 후속 사용자 단계다.

운영 저장소 HEAD는 `cf79f4527949c88a9b74612872cf4c09a51441db`, status 18항목이다. 그중 기존 코드 11항목은 해시로 식별했으며 범위 밖 개인자료 7항목의 내용은 조사하지 않았다. `sync`가 mirror 폴더를 비우고 다시 수집하므로 이 7항목을 상태 목록만으로 보존됐다고 판단할 수 없다. **`OTHER_WORK_UNPRESERVED` 적용 차단을 남긴다.** 개인자료 읽기·백업·삭제·stash·checkout·복원·커밋으로 임의 해결하지 않았다. 이 차단의 처분은 해당 소유 작업의 보존 근거 또는 추가 승인 범위를 기획 담당이 확보해야 한다.

원문 `./airport-check`는 현재 입력의 전체 성공 근거가 없어 한 번 실행했고 종료 0이었다. boundary 79, document/compartments 및 soul/skill/schedule `--check` 모두 통과했다. 기준선 축소 가능 안내는 실행 권한이 아니며 baseline은 수정하지 않았다. 원시 출력과 종료/시간 기록은 비추적 `.build/task03a-local/airport-check.*`, 공개 익명 요약·출력/실행기/기준선 해시는 baseline.json에 있다. 실패하지 않았으므로 별도 하위 실패 재실행은 없었다. 이 결과를 아직 적용하지 않은 후보의 운영 성공으로 해석하지 않는다.

## 준비·복구 실행기 검증

가짜 경로 시험은 14개 묶음이 통과했다([stdout](logs/task03a/executor-test.stdout.jsonl)). 코드 전용 archive, readiness 부재/문맥 변경, 검사 실패/busy/알 수 없음/동시 변경/오래된 증거 거부, 범위 밖 수집 변경 보존, 설치/수집 해시 불일치, archive 변조, 부분 디스크 실패 복구, 정방향·중복 적용, 실패한 사후 검사 뒤 명시 복원, 외부 편집과 복원 충돌, 알려진 혼합 상태 복원을 검증했다. 쓰기 거부 시 대상 바이트 불변을, 전체 시험 뒤 가짜 수집 코드 전체 바이트 불변과 깨끗한 git status를 비교했다.

복구는 자기 파일이 여전히 자기 쓴 바이트일 때만 되돌리고 외부 편집은 RECOVERY_CONFLICT로 보존한다. 프로세스 중단의 MIXED_KNOWN은 명시 restore로 복구할 수 있지만 모르는 해시는 덮어쓰지 않는다. apply는 실제 검사 실패 시 거부한다. 명시 restore는 실패한 사후 검사 원래 종료 코드를 기록한 채 가능하되 새 idle/동시성/문맥과 알려진 코드 해시는 계속 요구한다. 검사 실패를 성공으로 바꾸지 않는다. 여섯 파일 쓰기의 전체 원자성은 주장하지 않으며 정비 구간의 새 요청 억제가 필요하다.

실제 경로에는 inspect와 prepare만 실행했다. [inspect-current.json](logs/task03a/inspect-current.json)은 BASELINE과 위 보존 차단을 반환했고, [prepare-current.json](logs/task03a/prepare-current.json)은 코드 보관본만 만들었다. archive는 원본 6개·후보 6개·metadata 1개로 총 13파일이며 owner/config/자격/대화는 없다. [archive-check.json](logs/task03a/archive-check.json)에서 6파일 설치/수집 바이트 불변과 archive의 정확한 전후 해시를 확인했다. status metadata도 같지만 개인자료 바이트 보존 근거로 확대하지 않았다. 운영 readiness·busy 관측은 만들거나 실행하지 않았다.

## 실행한 검사

| 명령 | 실제 결과 | 대상·로그 |
|---|---|---|
| 운영 저장소 cwd의 `./airport-check` | 종료 0, 전체 항목 PASS. 한 번 실행 | 설치 원본 상태. 원시 로그 `.build/task03a-local/airport-check.stdout.log`, `.stderr.log`, 종료 기록 `.json`; 공개 baseline.json |
| `python3 -B TASK-03A source/link/entrypoint/repository audit (inline)` | 종료 0. 6대상·기존 11코드·6링크·진입점·HEAD/status 확인 | [baseline.json](logs/task03a/baseline.json) |
| `python3 -B logs/task03a/test-deploy.py SOURCE WORKTREE` | 종료 0, 실행기 14묶음 통과, 예상 밖 격리 거부 0 | manifest의 동일 후보, [executor-test-run.json](logs/task03a/executor-test-run.json)·stdout/stderr |
| `deploy.py inspect --source SOURCE --collection COLLECTION` | 종료 0, BASELINE, OTHER_WORK_UNPRESERVED | inspect-current.json |
| `deploy.py prepare --source SOURCE --collection COLLECTION --archive LOCAL_ARCHIVE` | 종료 0, prepared, 실제 설치 쓰기 0 | prepare-current.json·archive-check.json |
| `python3 -B logs/task03a/check-evidence.py WORKTREE` | 종료 0, 실행기/시험/manifest 해시·archive/원본·신규 공개 산출물 패턴 검사 | [evidence-check.json](logs/task03a/evidence-check.json) |

실행기 시험은 소스/수집/정비 환경을 가짜 경로로 격리했고 실제 source 쓰기·collection 쓰기·restart는 0이다. 디스크/동시 수정 고장 주입이 실패/복구 경계를 검출하는 검증이며 별도 제품 mutation/전체 회귀는 새 코드 변경이 없어 반복하지 않았다. 하위 에이전트는 쓰지 않았다. 전체 저장소 개인값 검사·후보 전체 시험·실제 사용자 연결은 미실행이다.

## 설계 차이와 다음 담당

제품 후보/수락 기준 차이는 없다. 실행기는 범위 밖 변경을 임의 보관하는 범용 배포 체계 대신 **적용 중단**을 선택했다. 이 때문에 V-HNA-04의 준비 산출물은 제공했지만 실제 적용 가능한 보존 상태까지 확보됐다고 선언하지 않는다.

기획·검증 담당은 코드 전용 archive와 readiness의 신뢰/시점 경계, 실패 후 명시 복원, unknown 코드/개인자료의 거부, 재시작 예산 0회 근거를 특히 검토해야 한다. 준비의 자체 시험을 최종 독립 검토로 표시하지 않는다. V-HNA-03·개인자료 보존 차단을 해소하고 정확한 TASK-03B 인계 전에는 운영 적용하지 않는다. AT-HNA-06과 최종 커밋/플러그인 푸시는 계속 남아 있다. 이 보고는 별도 운영 작업의 기존 미완료 판정을 대체하지 않는다.
