# TASK-03B 운영 적용·자체 관측 보고

승인된 source-only 적용을 한 번 실행했다. 여섯 설치 파일이 검토 후보 해시·모드와 일치하며, 사후 원문 airport-check와 공식 apps 조회가 통과했다. 기존 Notion 연결 항목은 1개로 유지되고, 데스크톱 Notion이 없는 환경에서 다른 기존 직원 5명에게 신규 연결 후보가 표시됐다. 이번 증거는 실제 운영 코드 실행의 **수준 3**이며 실제 자격 제출·Notion API 읽기 성공인 AT-HNA-06과 구별한다. 최종 판정은 검토 담당에게 반환한다.

## 승인·고정 입력과 변경 범위

[활성 TASK-03B](handoff.md)·[준비서](deployment-plan.md)·[사용자 최종 승인](final-review.md)에 따라 실행했다. 기존 준비와 제품 전체 시험은 반복하지 않았다. 운영 원본의 제품 네 파일·회귀 시험 두 파일만 R1 실행기로 바꿨으며 수집 사본을 직접 편집하지 않았다. 여섯 대상의 정확한 전후 해시는 기존 [manifest](logs/task03a/manifest.json)와 [적용 전](logs/task03b/inspect-before.json)·[적용 후](logs/task03b/inspect-after.json) 관측에 있다.

- R1 실행기 SHA-256: `f207edc355fb4e681c971dcb3cc6805c79a8fe9c3888fa448e675070f4fe18c2`.
- manifest SHA-256: `54394a77aa36951c49b131a5bfbe241ef637d456cd7ff8ff405f943e3ed6d6c1`.
- 제품 패치 SHA-256: `2b3c15c2100bee0e67ca158d3f3754a3904f97414b8977ef68b6ecdbd0557fb7`.
- 기존 archive 13파일과 두 패치의 무결성, 설치 링크 6개, before 상태와 대상 모드를 검증했다. prepare·과거 18번 패치를 다시 실행하지 않았다.

## 정비 구간과 실제 실행

최초 및 적용 직전 공식 busy probe가 실제 lease 0, fresh/live runtime, active_agents 0, active_work false를 반환했다. 코드 522개의 바이트·모드·mtime이 관측 구간 동안 같고, lsof에서 해당 파일의 열린 쓰기 descriptor가 없으며, 구현 worktree가 깨끗함을 확인했다. 이 증거로 겹침 없음 값을 만들었다. 이는 시점 관측이며 미래 쓰기의 전역 배제를 보장하지 않는다. R1의 문맥·파일별 CAS와 idle 구간 조건을 유지하고 다른 작업을 중지하지 않았다.

원문 airport-check 성공 뒤 실제 출력 SHA-256·관측 시각과 fresh busy/동시 작업 관측, 최신 `fingerprints.apply`로 비추적 READINESS를 작성했다. 세 증거 모두 적용 시 5분 이내였다. 실행기는 검토 해시 그대로 사용했고 일회 실행 표식을 기록한 뒤 apply를 한 번 호출했다. [적용 결과](logs/task03b/apply.json)는 종료 0, `applied`, `codeFilesWritten=6`, `collectionWrites=0`, `restarts=0`이다. 실제 기준은 BASELINE에서 CANDIDATE로 바뀌었다.

| 실제 명령 | 결과 | 증거 |
|---|---|---|
| 검토된 `validate_archive`·`inspect` 및 해시/링크 확인 | 종료 0, 기존 archive·패치·원본 해시/모드 일치 | [기준](logs/task03b/baseline.json), [적용 전 inspect](logs/task03b/inspect-before.json) |
| runtime Python으로 기존 `busy-check.py` 실행 | 최초·적용 직전·사후 각각 종료 0, ready | [최초](logs/task03b/busy-initial.json), [직전](logs/task03b/busy-before.json), [사후](logs/task03b/busy-after.json) |
| `python3 -B logs/task03b/concurrency.py concurrent-before WORKTREE` | 종료 0, 시점 겹침 없음·코드 안정 확인 | [관측](logs/task03b/concurrent-before.json) |
| 운영 저장소 cwd의 `./airport-check` | 적용 직전·사후 각각 종료 0, boundary 79·문서·칸·soul/skill/schedule 조립 검사 PASS | [직전](logs/task03b/airport-before.json), [사후](logs/task03b/airport-after.json) |
| `python3 -B logs/task03a-r1/deploy.py apply --source SOURCE --collection COLLECTION --archive LOCAL_ARCHIVE --readiness READINESS` | 종료 0, 여섯 파일 한 번 적용 | [결과](logs/task03b/apply.json) |
| 설치 `hermes-connections apps --json` | 적용 전후 각각 종료 0, 실제 설치 코드의 공식 문서 조회 | [전](logs/task03b/apps-before.json), [후](logs/task03b/apps-after.json), [비교](logs/task03b/apps-comparison.json) |
| 설치 `hermes-plugin-store --check` | 종료 0 | [결과](logs/task03b/plugin-store-check.json) |
| `python3 -B logs/task03b/verify-result.py WORKTREE` | 종료 0, 최종 후보·보존·원문 출력 해시·readiness 시점·Git 상태 확인 | [검증](logs/task03b/verification.json), [명령 목록](logs/task03b/commands.json) |

검사 실패·도구 오류·적용 거부는 없었다. 원문 출력과 실제 READINESS는 권한이 제한된 비추적 `WORKTREE/.build/task03b-local/`에 보존했다. 공개 산출물에는 실제 개인 경로·직원/계정/페이지·자격·오류 원문을 넣지 않고 종료 코드·출력 해시·안전한 개수와 행동만 남겼다. 과거 검사 시간이나 가짜 준비 시험의 readiness는 사용하지 않았다. 검사 기준선 조정도 하지 않았다.

## 사후 동작·보존·복구 결과

공식 apps 조회의 Notion 관측은 다음과 같다.

| 관측 | 적용 전 | 적용 후 |
|---|---|---|
| 기존 연결 항목 | 1 | 1 |
| 신규 연결 가능 항목 | 0 | 5 |
| 데스크톱 Notion bundle | 0 | 0 |
| 직원별 Notion 중복 | 없음 | 없음 |

기존 연결의 같은 직원 항목에서 settings·scope·tools·can_do·permission·rules가 동일했다. 기존 설정 행동 `login`, `values`도 유지됐다. 신규 후보 5개는 모두 `route=tool`이다. 후보 표시와 기존 설정 문서의 보존을 확인했으며 실제 연결 요청이나 설정 변경 행동을 실행하지 않았다. 자격/페이지 선택 및 실제 API 권한의 성공을 이 관측으로 주장하지 않는다.

여섯 대상은 모두 after 해시·원래 모드와 일치했다. 관측한 코드 522개 중 나머지 516개의 바이트·모드·mtime은 그대로였고 코드 파일 목록도 같았다. 기존 archive 13파일은 R1 이전 보존 목록과 같은 해시다. 수집의 관련 코드 해시와 HEAD/status 메타데이터는 적용 전후 동일했고 미보존 7항목의 `OTHER_WORK_UNPRESERVED`는 계속 남는다. 개인자료의 내용을 직접 읽거나 바이트 보존을 증명한 것은 아니므로 sync는 계속 차단한다.

적용·사후 검사가 모두 성공해 restore는 실행하지 않았다. 복구 필요가 생기면 준비서에 따라 새 실제 idle·겹침 없음·restore 문맥과 실제 검사 출력으로 자기 여섯 파일만 복구해야 한다. 운영 복구를 실제로 실행해 성공했다고 주장하지 않는다. 적용 전후 runtime PID/start identity도 같았으며 재시작은 0회다.

구현 worktree는 추적 diff/status가 없고 HEAD는 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`다. 이번 변경의 실체는 설치 원본 여섯 파일과 계획 담당 폴더의 보고·증거이며 Git 반영이나 배포 커밋은 아직 없다.

## 미완료와 다음 인계

AT-HNA-06의 실제 B 선택·자격 입력·페이지 선택·저장·선택 범위 읽기와 실제 A 보존 확인은 후속 사용자 연결 단계다. 새 연결 저장 뒤의 RESTART_REQUIRED도 별도 범위다. 이번에는 재시작·sync·개인자료 정리·실제 B 자격 입력·커밋·푸시를 실행하지 않았다. 제품 acceptance/97개 회귀와 준비 실행기 시험도 반복하지 않았다.

다음 담당은 실제 source-only 적용과 이 수준 3 증거를 검토해 작업 상태를 판정하고, 실제 사용자 연결과 이후 수집/커밋/푸시 범위를 별도로 확정한다. 같은 여섯 파일을 다시 적용하거나 성공 확인용으로 복구하지 않는다.
