# TASK-03C-R3 한 파일 운영 적용 보고

승인된 제목 수정 delta를 `app_setup.py` 한 파일에 한 번 적용했다. 후보 해시·0644와 관련 코드/기존 여섯 후보 보존을 확인했고 사후 원문 airport-check·공식 apps 조회가 통과했다. 실제 운영 코드 적용 관측의 증거 수준은 **3**이다. 실제 제목 화면·자격 입력·Notion API 읽기는 실행하지 않았으며 AT-HNA-06 성공으로 보고하지 않는다. 사후 검토로 반환한다.

## 승인 범위와 실제 변경본

[활성 TASK-03C-R3](handoff.md)와 [준비서](title-deployment-plan.md)에 따라 실행했다. 사용자의 새 한 파일 실제 변경본 최종 추가 검토/한정 적용·복구 승인을 확인했고 과거 여섯 파일 승인을 소급하지 않았다.

- 대상: canonical 설치 team-kit의 `lib/hermes_facility/app_setup.py` 한 파일.
- before SHA-256: `c9e8fc068f37bcd6e1c3ac74570b0c42f75e895d6eeab97b6c780f8c5a4b0ea4`.
- after SHA-256: `d3acf2ad4031c7a86736204604fd5c86f90bfd03b143d8d012e620e9127bef7f`, 모드 `0644`.
- 사용한 [실행기](logs/task03c-r2/deploy-title.py) SHA-256: `58696d251d5bb30ceff6f89905944e1fb9de3a82cc0aadaa057377aa18ac2a07`.
- 기존 [manifest](logs/task03c-r2/manifest.json) SHA-256: `c03d9520276c37ef4a602290145a4c27f18125f3f7823a6af07a11a4e338aa35`.

기존 제목 archive 3파일과 패치·원본 경로/해시/모드, 설치 링크 6개를 읽기 검증했다. prepare·기존 여섯 파일 apply·제품/실행기 시험은 반복하지 않았다. 새 시험 두 파일도 운영에 설치하지 않았다.

## 실제 실행과 관측

새 원문 airport-check가 성공했고, 최초/적용 직전 공식 busy probe가 lease 0·fresh/live runtime·active_agents 0·active_work false를 반환했다. 코드 522개가 관측 구간 동안 바이트·모드·mtime이 같고 해당 파일의 열린 쓰기 descriptor가 없으며 worktree가 깨끗함을 확인했다. 코드 안정성·writer 조회는 시점 관측이고 미래 쓰기를 막는 전역 잠금이 아니다. 실행기의 실제 문맥·쓰기 직전 stamp 확인과 정비 구간 조건을 유지했다. 다른 작업을 중지하지 않았다.

최신 `fingerprints.apply`, 실제 검사/busy 원시 stdout 해시와 concurrent 관측 기록 해시로 READINESS를 만들었다. 적용 시 세 근거 모두 5분 이내였다. 과거 시간이나 가짜 readiness를 재사용하지 않았다. 일회 실행 표식을 남기고 검토된 실행기를 한 번 호출했다. [적용 결과](logs/task03c-r3/apply.json)는 종료 0, `applied`, `codeFilesWritten=1`, `collectionWrites=0`, `restarts=0`이다.

| 실제 명령 | 결과 | 증거 |
|---|---|---|
| baseline inline의 실행기/manifest/패치 해시·`validate_archive`·`inspect`·링크 확인 | 종료 0, BASELINE/0644와 기존 archive·기준 일치 | [기준](logs/task03c-r3/baseline.json), [적용 전](logs/task03c-r3/inspect-before.json) |
| runtime Python의 공식 `busy-check.py` 최초·직전·사후 | 각각 종료 0, ready·runtime identity 유지 | [최초](logs/task03c-r3/busy-initial.json), [직전](logs/task03c-r3/busy-before.json), [사후](logs/task03c-r3/busy-after.json) |
| `python3 -B logs/task03c-r3/concurrency.py concurrent-before WORKTREE` | 종료 0, 열린 쓰기 descriptor 0·코드 안정·worktree 깨끗함 | [관측](logs/task03c-r3/concurrent-before.json) |
| 운영 저장소 cwd의 원문 `./airport-check` 적용 전후 | 각각 종료 0, boundary 79·문서·칸·soul/skill/schedule 조립 PASS | [직전](logs/task03c-r3/airport-before.json), [사후](logs/task03c-r3/airport-after.json) |
| `python3 -B logs/task03c-r2/deploy-title.py apply --source SOURCE --collection COLLECTION --archive TITLE_ARCHIVE --readiness READINESS` | 종료 0, 자기 한 파일만 적용 | [결과](logs/task03c-r3/apply.json) |
| 설치 `hermes-connections apps --json` 적용 전후 | 각각 종료 0, 기존 연결/후보·설정/범위 유지 | [전](logs/task03c-r3/apps-before.json), [후](logs/task03c-r3/apps-after.json), [비교](logs/task03c-r3/apps-comparison.json) |
| 설치 `hermes-plugin-store --check` | 종료 0 | [결과](logs/task03c-r3/plugin-store-check.json) |
| `python3 -B logs/task03c-r3/verify-result.py WORKTREE` | 종료 0, 실제 설치·보존·원문 해시·readiness 시점·Git 상태 확인 | [검증](logs/task03c-r3/verification.json), [명령 목록](logs/task03c-r3/commands.json) |

실패·busy·충돌·관측 불가는 발생하지 않았다. 원문 stdout/stderr와 실제 READINESS는 권한이 제한된 비추적 `WORKTREE/.build/task03c-r3-local/`에 보존했다. 공개 산출물에는 개인 경로·직원/계정·페이지 제목/ID·자격·오류 원문을 기록하지 않고 종료 코드·해시·안전한 개수만 남겼다. 기준선 조정·검사 완화도 하지 않았다.

## 보존과 복구 결과

[적용 후](logs/task03c-r3/inspect-after.json) 대상은 CANDIDATE/0644다. 관련 설치 코드 14개와 기존 여섯 후보 해시가 같고, 그 외 코드 521개의 바이트·모드·mtime 및 코드 파일 목록도 같다. 기존 제목 archive 3파일·여섯 파일 archive 13파일·준비/후보 산출물 71개를 [보존 전 목록](logs/task03c-r3/preservation-before.json)과 대조했다. 설치 링크 6개도 같은 canonical 원본을 가리킨다.

수집 HEAD/status는 적용 전후 같으며 이번 실행은 수집 파일을 쓰지 않았다. 미보존 7항목의 `OTHER_WORK_UNPRESERVED`는 계속 남는다. 개인자료 내용을 직접 읽거나 바이트 보존을 증명한 것은 아니므로 sync는 계속 차단한다.

공식 apps 조회에서 기존 Notion 연결은 1→1, 신규 후보는 5→5이고 직원별 항목 수가 같다. 기존 연결 직원의 settings/scope/tools/can_do/permission/rules도 동일했다. 이 명령은 목록/설정 메타데이터 읽기이며 페이지 선택 옵션을 새로 요청하거나 실제 제목을 확인한 것은 아니다.

적용·사후 검사가 성공해 restore는 실행하지 않았다. 따라서 이번 운영 복구 실행 성공은 주장하지 않는다. 사후 실패가 있었다면 승인된 절차대로 실제 실패 검사 코드와 새 restore 문맥/idle/겹침 없음 근거를 확보해 자기 파일만 복구하고 외부 편집은 보존해야 했다. 적용/복구 재시작은 모두 0회이며 runtime PID/start identity가 그대로다.

## 미완료와 다음 인계

제목 수정 코드는 설치됐지만 실제 사용자 화면에서 제목 구분과 B의 명시 선택·연결·선택 범위 읽기 및 실제 A 연결 보존을 확인하는 AT-HNA-06은 미실행이다. 실계정 API 요청·자격 입력·재시작·sync·개인자료 정리·커밋·푸시는 이번 범위 밖으로 실행하지 않았다. 준비와 변경 없는 제품 시험도 반복하지 않았다.

구현 worktree는 diff/status가 비어 있고 HEAD는 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`다. 변경의 실체는 canonical 설치 한 파일과 계획 담당 폴더의 보고/증거이며 Git 반영·커밋·푸시가 아니다. 기존 여섯 파일 manifest/archive는 그 작업의 기준 증거로 보존하며 새 제목 delta를 없애거나 이전 기준에 맞추려고 다시 적용/복구하지 않는다.

다음 담당은 실제 적용·수준 3 관측을 검토하고 사용자 제목 표시/연결 확인 단계로 넘긴다. 같은 한 파일 적용을 반복하지 않는다. 이후 수집 보존·시험 패치 포함 코드 반영·커밋·플러그인 푸시는 별도 단계다. 자체 보고를 사후 독립 검토나 제품 최종 완료로 표시하지 않는다.
