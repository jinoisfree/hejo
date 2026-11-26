# TASK-03A-R1 구현·자체 시험 보고

V-HNA-05의 실행기 보완을 마쳤다. 무관한 수집 변경이 있어도 알려진 자기 여섯 코드 파일을 복구할 수 있도록 차단 조건을 분리했다. 새 가짜 환경 시험 25묶음이 통과했다. 이는 고위험 준비 실행기의 수준 2 자체 증거이며 독립 검토·운영 적용 수락을 대신하지 않는다. V-HNA-03과 AT-HNA-06은 미충족이고, V-HNA-05의 최종 처분은 검토 담당에게 남긴다.

## 변경과 책임

제품 후보나 사용자 요구를 바꾸지 않았다. 원인은 수집 미보존 조건을 source-only 복구에 결합한 설계·계약 오류다. 기존 실행기의 같은 inspect/prepare/execute 경로를 수정했으며 force·skip·sync 경로를 추가하지 않았다.

- [수정 실행기](logs/task03a-r1/deploy.py): `applyBlockers`, `restoreBlockers`, `collectionBlockers`를 구별한다. `OTHER_WORK_UNPRESERVED`는 수집 차단 사유로 유지하며 source-only prepare/apply/restore를 단독으로 막지 않는다. apply는 기존 관련 설치 코드 및 수집 HEAD/코드 기준의 불일치·읽기 실패를 계속 거부한다.
- restore는 자기 여섯 대상의 before/after/혼합 상태만 복구한다. 수집만의 HEAD/status/코드 변화·읽기 실패, 다른 설치 코드의 변화는 진단에 남기고 자기 복구를 막거나 해당 자료를 복원하지 않는다. 자기 대상의 모르는 바이트·잘못된 archive·경로·모드 충돌은 계속 거부한다.
- readiness의 `contextFingerprint`는 inspect의 `fingerprints.apply` 또는 `fingerprints.restore`를 사용한다. 복구 문맥은 자기 canonical 경로·여섯 해시·모드에 묶이며 적용 문맥에는 관련 설치/수집 기준도 포함한다. 수집 status는 자기 쓰기 문맥에 넣지 않는다. 다른 행동의 fingerprint는 거부한다. 두 행동 모두 최신 idle·겹치는 작업 없음 근거와 5분 freshness를 유지한다. apply는 실제 검사 종료 0을 요구하며 restore는 실제 실패 종료 코드도 허용한다.
- 매 파일 쓰기 및 실패 복구에서 해시와 모드를 확인하며, 쓰기 직전 archive payload 해시도 확인한다. 제삼자 편집은 덮어쓰지 않는다. Git 조회에는 `--no-optional-locks`를 사용한다. 여섯 파일 전체의 원자 교체를 보장하지 않으므로 정비 구간 확보는 여전히 필수다.
- [새 실행기 시험](logs/task03a-r1/test-deploy.py), [실행 기록기](logs/task03a-r1/run-tests.py), [증거 검사기](logs/task03a-r1/check-evidence.py), [재적용 패치](logs/task03a-r1/executor.patch)를 남겼다. manifest는 기존 `logs/task03a/manifest.json`, 제품/회귀 패치는 기존 TASK-02 파일을 그대로 참조한다.

수정 전 실행기 SHA-256: `ecb7fe5f56469a204620b717c4dc8900f381af257222ab17f1a332a5b762e7b0`.

수정 후 실행기 SHA-256: `f207edc355fb4e681c971dcb3cc6805c79a8fe9c3888fa448e675070f4fe18c2`.

과거 TASK-03A 실행기는 결함 재현 증거로 보존했으며 운영에 사용하지 않는다. R1 수정본도 검토 전 운영 실행 권한을 갖지 않는다. 검토 담당이 후속 준비서의 명령·readiness 생산자를 함께 갱신하고 **현행 운영 실행기 한 버전만** 지정해야 한다. 기존 준비서 원문의 `blockers`/단일 fingerprint 및 이전 실행기 명령은 현재 계약으로 사용할 수 없다.

## 실제 검증

명령의 SOURCE/WORKTREE는 비추적 로컬 경로 입력이다. 실제 개인 경로를 공개 증거에 기록하지 않았다. 시험은 코드만 복사한 임시 설치/수집 저장소, 가짜 HOME/HERMES_HOME, 가짜 명부 대신 코드 fixture만 사용했다. 네트워크와 fixture 밖 쓰기 거부 probe가 작동했고 예상 밖 격리 거부는 0이었다. readiness의 false·해시는 가짜 시험값이며 실환경 관측으로 사용하지 않는다.

| 명령 | 실제 결과 | 증거 |
|---|---|---|
| `python3 -B logs/task03a-r1/run-tests.py SOURCE WORKTREE` | 최종 종료 0, 25묶음 PASS, stderr 비어 있음, fixture 정리·원본 코드 불변 단언 통과 | [실행 기록](logs/task03a-r1/executor-test-run.json), [단언별 출력](logs/task03a-r1/executor-test.stdout.jsonl), [stderr](logs/task03a-r1/executor-test.stderr.log) |
| `python3 -B logs/task03a-r1/check-evidence.py WORKTREE` | 종료 0, 구문·결과 해시·기존 산출물 95개·기존 archive 13파일·현재 기준 확인 통과 | [검사 결과](logs/task03a-r1/evidence-check.json) |
| 검사기 내부 fixture의 `patch -s -p1 --dry-run`, 정방향, `-R` | 각각 종료 0, 전후 파일 SHA-256 일치, 임시 폴더 제거 | 같은 검사 결과의 `patchReplay` |
| 검사기 내부 worktree `git diff --exit-code`, `git status --porcelain`, `git rev-parse HEAD` | 각각 종료 0, 추적 변경·status 출력 없음, HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41` | 같은 검사 결과의 `gitChecks` |

첫 시험은 종료 1이었다. 가짜 수집 전용 커밋 이후 시험이 manifest의 HEAD를 바꿔 이미 만든 archive와 충돌했고 `ARCHIVE_MANIFEST_MISMATCH`가 정상 검출됐다. [첫 실행 기록](logs/task03a-r1/attempt01-executor-test-run.json), [stdout](logs/task03a-r1/attempt01-executor-test.stdout.jsonl), [stderr](logs/task03a-r1/attempt01-executor-test.stderr.log)를 보존했다. 시험을 별도 가짜 브랜치에서 커밋 후 원래 가짜 브랜치로 돌아오게 고쳤다. manifest/archive 검사나 기대값은 완화하지 않았다. 이후 새 실행기 시험만 재실행해 통과했다.

핵심 양성 대조는 다음과 같다.

- 무관한 파일이 처음부터 존재: source-only prepare/apply/restore 성공, 수집 전체 파일의 바이트·모드(가짜 `.git` 포함) 불변, 미보존 차단 계속 보고.
- 적용 후 파일 추가: 검토자 재현과 같은 상황에서 최신 가짜 근거로 복구 성공, 추가 파일 바이트 보존. 검토자 스크립트/출력은 변경·재실행하지 않았다.
- 수집 전용 커밋: 새 HEAD에서도 자기 복구 성공, 같은 미검토 HEAD의 apply는 거부. 수집 코드 누락/변경 및 다른 설치 코드 변경 때에도 restore는 그 자료를 쓰지 않는다.
- busy·알 수 없음·동시 작업·오래되거나 미래인 증거·틀린 행동 문맥, 자기 대상의 외부 편집·경로/모드 충돌·archive 변조를 거부. 관측 뒤 자기 모드 변화도 거부한다.
- apply 및 restore 중 두 번째 쓰기 실패 시 자기 이전 바이트로 복구. 도중의 외부 편집은 `RECOVERY_CONFLICT`로 보존. 알려진 혼합 상태 복구와 멱등성 유지.

## 보존·현재 관측·남은 일

[보존 전 목록](logs/task03a-r1/preservation-before.json)과 비교해 TASK-01/02/03A 및 review03의 기존 산출물 95개, 로컬 코드 archive 13파일의 SHA-256이 모두 같다. 기존 manifest·제품 패치·회귀 패치·검토자 결함 재현을 보존했다. 설치/수집의 기존 18번 관련 코드 11개와 여섯 대상 before 해시가 일치했다. 실제 개인자료의 내용은 읽지 않았다.

[현재 읽기 관측](logs/task03a-r1/inspect-current.json)은 BASELINE, apply/restore 차단 목록 비어 있음, 수집은 미보존 7항목 때문에 `OTHER_WORK_UNPRESERVED`다. 이 결과는 해시·메타데이터 조회이며 실환경 readiness·배포 승인이나 개인자료 바이트 보존 증명이 아니다. sync는 계속 차단한다.

운영 apply/restore·sync·실계정 연결·재시작·커밋·푸시·TASK-03B, 제품 acceptance/97개 전체 시험 및 운영 airport-check는 실행하지 않았다. 기존 실제 검사 성공은 과거 시점 근거로만 유지한다. 5분 freshness를 완화하거나 과거 검사를 현재 성공으로 재포장하지 않았으며 운영 readiness는 작성하지 않았다. 후속 운영 인계 시 실제 검사·idle·겹침 없음 관측의 유효 구간을 충족해야 한다.

다음 담당은 변경 코드와 증거를 검토해 V-HNA-05를 처분하고 준비서의 현행 실행기/readiness 계약을 확정한다. V-HNA-03 최종 독립 검토, AT-HNA-06의 사용자 선택·실연결, 수집 보존과 커밋·푸시는 별도 단계로 남긴다. 자체 보고로 최종 독립 검토를 충족했다고 판정하지 않는다.
