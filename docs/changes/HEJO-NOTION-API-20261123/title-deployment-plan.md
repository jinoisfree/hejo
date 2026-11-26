# 한 파일 제목 수정 적용·복구 준비서

현재 준비는 교차 모델 검토에서 수락됐다. 사용자가 [실제 변경본과 한정 범위](logs/task03c-r2/final-review.md)를 제시받고 “진행해”라고 답해 TASK-03C-R3 운영 인계를 활성화했다. 실행 범위는 handoff의 TASK-03C-R3이며 아래 절차를 따른다. 후속 TASK-03C-R3에서 한 번 적용했고 사후 검토가 수락됐다. 현재 CANDIDATE이며 아래 절차를 반복 실행하지 않는다. 실제 기록은 impl-report-task03c-r3.md를 따른다.

## 입력과 보관본

대상은 canonical 설치 team-kit의 `lib/hermes_facility/app_setup.py` **한 파일**이다. 다른 설치 코드·기존 여섯 후보·helper·명부·금고·자격·대화·수집 사본은 쓰지 않는다. 새 시험 두 파일은 향후 코드 수집/커밋 단계의 시험 패치이며 이번 운영 적용 대상에서 제외한다.

| 입력 | 고정 값 |
|---|---|
| before SHA-256 | `c9e8fc068f37bcd6e1c3ac74570b0c42f75e895d6eeab97b6c780f8c5a4b0ea4` |
| after SHA-256 | `d3acf2ad4031c7a86736204604fd5c86f90bfd03b143d8d012e620e9127bef7f` |
| 모드 | `0644` |
| [수락 제품 패치](logs/task03c-r1/candidate.patch) SHA-256 | `3d9af993854f242ff7dc45b8a1c334bdf8988e04636a0ae1614956c699a87203` |
| [한 파일 manifest](logs/task03c-r2/manifest.json) SHA-256 | `c03d9520276c37ef4a602290145a4c27f18125f3f7823a6af07a11a4e338aa35` |
| [한 파일 실행기](logs/task03c-r2/deploy-title.py) SHA-256 | `58696d251d5bb30ceff6f89905944e1fb9de3a82cc0aadaa057377aa18ac2a07` |

실행기는 기존 R1의 고정 여섯 파일 입력을 바꾸지 않는다. 해시로 고정한 R1 코드의 경로 검사·readiness 등 원시 함수를 재사용하고, 이번 manifest/대상/패치는 한 파일로 고정한다. manifest와 R1 코드 해시가 달라지면 중단한다. force·skip·대상 목록 확장 옵션은 없다.

실제 경로는 지정 구현 worktree의 비추적 `.build/task03c-r2-local/paths.json`에 있다. SOURCE는 symlink 별칭을 제외한 canonical 절대 경로다. TITLE_ARCHIVE는 새 별도 `title-code-archive`이며 기존 여섯 파일 archive와 다르다. `prepare`는 이번에 한 번 실행했고 다시 만들지 않는다. 정확한 before/after 코드와 metadata를 각각 `before.py`, `after.py`, `archive.json`으로 보관했다. 폴더 0700·세 파일 0600이며 metadata는 manifest와 canonical source 경로의 SHA-256만 담는다. 개인 경로 원문·운영 데이터는 archive에 없다. [archive 확인](logs/task03c-r2/archive-check.json)을 참조한다.

## 판단 경계

apply는 대상의 before 해시·모드·경로 및 관련 설치 코드 14개 해시, 새 archive, 성공한 실제 검사와 최신 idle·겹침 없음 관측을 요구한다. 관련 코드가 달라지면 계획 담당의 영향 검토로 돌린다. archive는 source 경로에 묶이며 다른 설치 root나 변조된 metadata/payload·모드로 재사용할 수 없다.

restore는 자기 대상이 알려진 after 바이트·원래 모드·경로일 때만 before로 바꾼다. 이미 before이면 쓰기 없이 보고한다. 다른 설치 코드나 수집 변경·수집 조회 실패는 이 자기 복구를 막지 않으며 그 자료를 복구하지도 않는다. 수집 HEAD/status는 진단 전용이고 잘못 지정한 상위 저장소를 수집 root로 간주하지 않는다. 미보존 항목의 `OTHER_WORK_UNPRESERVED`는 sync 차단으로 남는다. 상태 목록 동일은 개인자료 바이트 보존 증거가 아니다.

행동별 문맥은 `fingerprints.apply`와 `fingerprints.restore`다. 둘 다 canonical source와 대상 해시·모드·파일 identity/mtime에 묶이고 apply에는 관련 설치 코드 해시가 추가된다. 경로/모드/해시 충돌·낡은 문맥·busy·관측 불가는 거부한다. 임시 파일을 쓰고 fsync한 뒤 대상을 다시 검사해 단일 `os.replace`를 수행한다. 원자 교체와 사전 CAS가 미래 외부 편집의 전역 잠금을 뜻하지는 않는다. 정비 구간을 확보하지 못하면 다른 작업을 중지하거나 무한 재검사하지 않고 보고한다.

쓰기 실패 전 대상이 그대로면 변경 없이 실패를 보고한다. 자기 바이트로 교체된 상태에서 검증 실패가 발생하면 여전히 같은 자기 파일일 때만 이전 바이트로 복구한다. 외부 편집/모드/경로 변화가 있으면 `RECOVERY_CONFLICT` 또는 경로 충돌로 보존하고 멈춘다. 운영자가 직접 편집·전체 디렉터리 복원으로 우회하지 않는다.

## 후속 승인 뒤의 명령 순서

아래 명령은 작업 문서 폴더 기준이다. SOURCE/COLLECTION/TITLE_ARCHIVE/READINESS는 비추적 실제 입력이다. 이번 준비 단계에서 실행한 것은 inspect·prepare·validate뿐이다.

1. 새 실제 변경본·실행/복구 범위의 최종 추가 검토와 후속 운영 인계를 확인한다. 이전 여섯 파일 승인이나 R1 격리 후보 수락을 적용 승인으로 소급하지 않는다. 현재 설치 링크와 한 파일/관련 코드 기준을 다시 읽고 기존 archive를 검증한다.

   ```sh
   python3 -B logs/task03c-r2/deploy-title.py inspect --source SOURCE --collection COLLECTION
   python3 -B logs/task03c-r2/deploy-title.py validate --source SOURCE --collection COLLECTION --archive TITLE_ARCHIVE
   ```

2. 원문 `./airport-check`를 운영 저장소 cwd에서 새 입력에 대해 실행해 실제 종료 코드와 stdout/stderr를 비추적 로컬에 보존한다. 실패하면 apply를 중단한다. 준비 단계에서는 재실행하지 않았고 과거 성공을 현재 성공으로 재사용하지 않는다. 기준선 조정·fast 검사로 대체하지 않는다.

3. 공식 turn lease와 runtime fresh/live·active_agents·active_work를 읽어 idle인지 확인하고, 겹치는 코드 작업 없음의 실제 근거를 확보한다. [기존 busy probe](../HEJO-OWNER-TOOLS-20261123/logs/notion-deployment/busy-check.py) 구조를 쓰되 예전 결과는 재사용하지 않는다. 코드 안정성과 열린 writer 관측은 시점 증거임을 명시한다.

4. 최신 inspect와 실제 결과로 행동별 READINESS를 만든다. JSON 필드는 `contextFingerprint`, `airport {command,exitCode,observedAt,evidenceSha256}`, `busy {value,observedAt,evidenceSha256}`, `concurrent {value,observedAt,evidenceSha256}`다. airport.command는 `./airport-check`, apply의 exitCode는 정수 0, busy/concurrent는 실제 관측한 false다. observedAt은 실제 epoch seconds, evidenceSha256은 보존한 실제 출력/관측 기록의 SHA-256이다. 세 근거 모두 5분 이내여야 한다. 임의 false·가짜 해시나 시각 갱신으로 통과시키지 않는다. freshness를 충족하지 못하면 상황을 보고한다.

   ```sh
   python3 -B logs/task03c-r2/deploy-title.py apply --source SOURCE --collection COLLECTION --archive TITLE_ARCHIVE --readiness READINESS
   ```

5. 한 파일의 after 해시·0644·관련 보존 코드와 기존 여섯 후보를 확인한다. 새 입력의 원문 airport-check를 실행하고 공식 읽기 문서와 기존 연결 보존을 관측한다. 실제 페이지 제목은 사용자의 새 연결 요청/화면에서만 확인하며 제목·ID·자격을 공개 로그에 넣지 않는다. 이 단계의 관측 범위는 운영 인계에서 확정한다. 실제 API 요청을 이번 준비 담당이 대신 실행하지 않는다.

## 사후 실패와 한정 복구

실패 코드와 원문을 보존하고, 새 실제 idle·겹침 없음 및 최신 `fingerprints.restore`로 별도 READINESS를 만든다. 검사 실패 코드 자체는 복구를 막지 않는다. airport.exitCode를 실제 실패 정수 그대로 넣고, 나머지 시점/관측 조건은 유지한다.

```sh
python3 -B logs/task03c-r2/deploy-title.py inspect --source SOURCE --collection COLLECTION
python3 -B logs/task03c-r2/deploy-title.py restore --source SOURCE --collection COLLECTION --archive TITLE_ARCHIVE --readiness READINESS
```

복구 후 before 해시·0644·관련 보존 코드·기존 여섯 후보를 확인하고 원문 검사 결과를 기록한다. 외부가 바꾼 대상은 덮어쓰지 말고 해당 상태와 archive를 보존해 검토로 반환한다. 실패했다고 sync·재시작·개인자료 복원이나 자격 재입력을 자동 실행하지 않는다.

## 재시작과 최종 검토

코드 적용/복구 재시작 예산은 각각 **0회**다. gate TeamKit.run은 설치 CLI를 새 프로세스로 실행하고, CLI는 설치 connections dispatcher를 가져오며 app_connect.run에서 매 요청 app_setup.Adapters를 import/생성해 scopes를 호출한다. 현재 코드 경로와 해시는 archive-check.json의 callChain에 기록했다. 새 사용자 연결 저장 뒤 RESTART_REQUIRED는 별도 사용자 단계다.

준비 실행기 [가짜 시험](logs/task03c-r2/executor-test-run.json)과 [증거 감사](logs/task03c-r2/evidence-check.json)는 수준 2다. 실제 제목 화면·Notion 연결·범위 읽기는 아직 미확인이다. 현재 [verdict](verdict.md)의 부분 완료를 유지하고 준비 자체 보고를 독립 검토로 표시하지 않는다.
