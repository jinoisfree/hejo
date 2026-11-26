# 적용·복구 준비서 — R1 검토 수락본

## 범위와 현재 판단

공항 시설의 기존 team-kit 코드만 바꾸는 준비다. 원본은 설치된 team-kit 한 곳, 수집 저장소의 `hermes/plugin-store/team-kit/`는 이후 승인된 sync의 결과다. 대상은 아래 제품 네 파일·구현 회귀 시험 두 파일이며 명부·금고·자격·설정·대화의 쓰기 주체를 바꾸지 않는다. 후보 기능/수락 기준 원본은 [spec](spec.md)·[design](design.md), 현재 배정은 [handoff TASK-03B](handoff.md)다.

**상태: TASK-03B 설치 원본 적용·사후 관측 검토 수락. 현재 CANDIDATE이며 같은 적용을 반복하지 않는다.** 최종 검토 질문 뒤 사용자의 “진행” 응답으로 V-HNA-03을 해소했다. V-HNA-05도 해소 상태다. 운영 쓰기는 TASK-03B가 지정한 여섯 코드/시험 파일의 적용·복구에 한정한다. 수집 미보존 7항목은 sync만 계속 차단하며 source-only 적용/복구의 독립 차단은 아니다. 실제 B 선정·자격·페이지 입력은 사용자 단계다. [최종 검토 요약](final-review.md)을 따른다.

현행 실행기는 `logs/task03a-r1/deploy.py` 한 버전(SHA-256 `f207edc355fb4e681c971dcb3cc6805c79a8fe9c3888fa448e675070f4fe18c2`)이다. 이전 task03a 실행기는 역사적 증거이며 운영에 사용하지 않는다. manifest와 코드 archive는 검증된 기존 것을 그대로 쓴다.

## 고정 입력과 대상

원본은 **18번 적용 상태**다. 예전 Git HEAD나 18번 적용 전 해시로 복원하지 않는다. 준비서의 집계 해시 원본은 실행기가 읽는 [manifest.json](logs/task03a/manifest.json)이며, 제품 후보는 [candidate.patch](logs/task02/candidate.patch), 구현 시험은 [regression-adjustments.patch](logs/task02/regression-adjustments.patch)다. 제품 패치 SHA-256은 `2b3c15c2100bee0e67ca158d3f3754a3904f97414b8977ef68b6ecdbd0557fb7`, 시험 패치는 `4a6fba48c8d939492676ac69cf84cbb973f04a5102215dac4185f156cbc37bba`다. 내용을 재작성하지 않고 두 패치를 그대로 적용해 후보 바이트를 만든다.

모든 대상 경로는 `SOURCE`(설치 team-kit의 canonical root) 기준이다. 수집 위치는 각각 `COLLECTION/hermes/plugin-store/team-kit/<동일 상대 경로>`이며 직접 편집하지 않는다.

| 대상 | 원본 SHA-256 | 후보 SHA-256 |
|---|---|---|
| `lib/hermes_facility/app_connect.py` | `0c6323b1873693b5400deb497a3b26ea9e0ff32258ae4378ad6ef89aee67f575` | `40cc5ca85fbb4e891a298d10f9b68dc926d4f34f1f026936d936b80f44230ec4` |
| `lib/hermes_packs/mac_apps/app_catalog.json` | `a01eee0bbf8acd56d238e2172d640666794af667dad497e076d524e37c0c6f8b` | `92b14e124a52b7c6d6561d32ae8a441ba53a834f3a112224d78a78c35084eda4` |
| `lib/hermes_packs/mac_apps/catalog.py` | `23c0d645b60b57e1077e4a227f364bf9a20841ad00b44bf499f61c6c4e67269a` | `64850fda558e0c29dd4633aad259d8474444edb096e6d892ef4779e10181fede` |
| `lib/hermes_packs/mac_apps/discovery.py` | `6bc7b81bbdfbaf414284084402f27dbaf427d5a050ba205f1e039ccab5cfde22` | `1aabec2459b98a40b92f2b2e867ad2632498fc99dc66c5b78a94df968587e2b6` |
| `tests/test_app_catalog.py` | `7cddabef1d83d03bcb66901a4bfadf866726a010faa774a692aed45c5a8eb977` | `35688cfe8fe352dcef5752e409cabe478f290fba9557df6fd3a16fe7bf4e1b37` |
| `tests/test_app_registry.py` | `6827a9db935b6d81c8028cd215fffaf60a8e7888e3a32006568f3bb4f34e75ec` | `7d82cfeb7db71cdd0640c03a775cbd9734a1c85f634223b079460013442ab757` |

구현 브랜치 기준은 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`, 수집 저장소 기준 HEAD는 `cf79f4527949c88a9b74612872cf4c09a51441db`다. 실제 경로와 비추적 원시 로그는 구현 worktree의 `.build/task03a-local/paths.json`으로 분리한다. 공개 문서/코드에 운영자 경로를 적지 않는다.

## 현재 읽기 확인과 보존 차단

[baseline.json](logs/task03a/baseline.json)에서 여섯 대상의 설치/수집 해시가 모두 원본과 같음을 확인했다. 기존 18번 코드 11개의 설치/수집 해시도 그때 적용된 candidate와 일치한다. 루트/프로필의 team-kit 링크 6개가 모두 같은 canonical 원본을 가리킨다. 설치된 hejo의 connection_runtime 소스 해시는 구현 worktree와 같다. 운영 저장소 status 18항목 중 기존 코드 11항목은 해시로 식별했고, 나머지 7항목은 이번 범위 밖 개인자료다. 그 내용은 읽지 않았다.

원문 `./airport-check`는 당시 현재 입력에 대응하는 전체 성공 근거가 없어 **한 번 실행, 종료 0**이었다. boundary 79, 문서·칸·세 조립 검사 모두 PASS다. 기준선 34건 축소 가능 안내는 정보이며 실제 축소/증가는 하지 않았다. 원시 stdout/stderr와 명령 종료 기록은 비추적 `.build/task03a-local/airport-check.*`, 익명 요약과 출력 해시는 baseline.json에 있다. 이전 18번의 검사 실패를 덮어쓰지 않는다. 이 성공은 배포 전 원본 상태의 시점 증거이며 후보 운영 검사 성공이 아니다.

`sync`는 `hermes/`·`launchd/`·`local-bin/`을 지우고 다시 수집한다. 따라서 개인자료의 수정/삭제/미추적 변경이 설치 원본에 그대로 있는지 확인하지 않은 채 실행하면 손실 위험이 있다. **status 목록 동일은 바이트 보존 증거가 아니다.** 이번에는 개인자료를 읽거나 보관할 권한이 없으므로 sync를 실행하지 않고 `OTHER_WORK_UNPRESERVED`로 차단한다. R1의 collectionBlockers는 이 상태를 표시한다. 설치 대상이 안전한 source-only apply/restore는 이 이유만으로 거부하지 않는다. 다른 작업의 변경을 삭제·checkout·stash·복원·커밋해 차단을 없애지 않는다.

후속 담당은 해당 변경의 소유 작업에 인계해 그 작업이 보관/수집/커밋을 완료하게 하거나, 사용자 범위 승인을 받아 비공개 위치에 대상 바이트와 삭제/미추적 목록을 보존·검증해야 한다. 그 근거가 마련되지 않으면 sync·수집은 계속 중단한다. 이 실행기는 개인자료 보존 체계나 sync 우회 기능을 제공하지 않는다. 범위 밖 변경을 허용하는 force 옵션도 없다. 수집 HEAD가 바뀌면 apply의 관련 기준은 재검토한다. 다만 자기 여섯 코드가 알려진 상태인 restore는 수집 HEAD만의 변화로 막지 않는다.

## 코드 전용 보관본과 실행기

[deploy.py](logs/task03a-r1/deploy.py)는 고정 여섯 파일만 다루는 준비/적용/복구 도구다. 명령은 `inspect`, `prepare`, `apply`, `restore`다. 기본 운영 경로는 없고, 명시적 apply/restore 명령만 설치 코드를 쓴다. 어떤 명령도 수집 저장소 쓰기·sync·gateway·계정 작업을 실행하지 않는다.

prepare는 기존 해시를 먼저 검사한 뒤 설치 원본 6개와 두 패치로 만든 후보 6개, 상대 경로·모드·해시의 archive.json 한 개를 로컬 보관 폴더에 넣는다. 총 13개이며 코드 밖 owner/config/DB/자격/대화는 없다. 부모 보관 폴더는 0700, 파일은 0600이다. 설치본/수집 내부에 archive를 만들거나 기존 archive를 덮어쓰지 않는다. 실제 준비된 위치는 비추적 paths.json의 archive 값이다. [archive-check.json](logs/task03a/archive-check.json)에 전후 바이트 해시·13파일·설치/수집 대상 불변을 확인했다.

기존 18번의 다른 일곱 코드 파일은 손대지 않는다. 실행기는 기존 변경 11개의 알려진 해시도 확인하여 새로운 코드 변경을 알아보며, 여섯 파일 밖을 archive에서 복원하지 않는다. archive가 변조되거나 원본/후보 어느 쪽도 아닌 바이트가 발견되면 중단한다.

## 후속 운영 단계의 명령 순서

아래는 **완료된 TASK-03B의 적용 절차 기록**이다. 현재 후보 상태이므로 이 절차를 반복하지 않는다. SOURCE/COLLECTION/LOCAL_ARCHIVE/READINESS는 비추적 설정의 실제 경로이며, `logs/task03a-r1/` 명령은 이 문서 폴더에서 실행한다. TASK-03A에서 실제 실행한 것은 inspect와 prepare뿐이며 R1도 운영 쓰기는 하지 않았다.

1. 최종 추가 검토를 확인한다. source-only 적용과 이후 수집의 보존 조건은 분리한다. 기준/패치/설치 링크와 6파일, 기존 18번 코드 11개 해시를 현재 상태와 비교한다. 기존 archive를 validate_archive로 읽기 검증해 사용한다. prepare를 다시 실행하지 않는다. 새 기준이면 별도 검토 후 새 archive가 필요하다.

   ```sh
   python3 -B logs/task03a-r1/deploy.py inspect --source SOURCE --collection COLLECTION
   ```

2. inspect의 종료 0은 조회 성공이다. `applyBlockers`가 비어 있고 archive/모드 검증을 통과해야 apply를 검토할 수 있다. restore는 `restoreBlockers`를 사용한다. `collectionBlockers`가 남으면 수집을 실행하지 않는다. 운영 저장소 cwd에서 원문 `./airport-check`를 실행하고 원래 종료 코드/stdout/stderr를 로컬에 보존한다. 실패하면 하위 원문 출력·입력 문맥을 보존하고 apply를 중단한다. 기준선 조정·`--fast`·검사 완화로 통과시키지 않는다.

3. 신규 요청이 들어오지 않는 짧은 정비 구간을 확보한다. 현재 실행 중인 turn/공식 runtime의 active_agents·active_work를 새로 읽어 모두 0/false이고 fresh/live임을 확인한다. 이전 [busy-check.py](../HEJO-OWNER-TOOLS-20261123/logs/notion-deployment/busy-check.py)의 읽기 전용 probe 구조를 사용할 수 있으나 **이전 결과/승인을 재사용하지 않는다**. 이 probe는 이번에 실행하지 않았다. 경로는 비추적 설정으로 넣고 gateway runtime Python과 source lib/core를 사용한다. 알 수 없음·busy·다른 작업 진행은 중단이다. 구현 담당이 다른 작업을 중지하거나 새 에이전트를 만들지 않는다.

4. 새 inspect의 `fingerprints.apply` 또는 `fingerprints.restore`와 실제 검사/busy/동시 작업 관측으로 행동별 READINESS JSON을 준비한다. 필드는 `contextFingerprint`, `airport {command,exitCode,observedAt,evidenceSha256}`, `busy {value,observedAt,evidenceSha256}`, `concurrent {value,observedAt,evidenceSha256}`다. `command`는 `./airport-check`, apply의 exitCode는 정수 0, busy/concurrent는 명시적 false여야 한다. observedAt은 실제 UTC epoch seconds, evidenceSha256은 보존한 실제 출력의 SHA-256이다. 5분이 넘거나 해당 행동의 문맥이 바뀐 결과는 거부된다. sourceRoot·여섯 해시·모드는 두 행동 모두에 묶이고 apply에는 관련 설치/수집 코드 기준도 묶인다. 수집 status만의 변화는 자기 코드 복구 문맥에 넣지 않는다. **빈 값·임의 false·자체 보고로 증거를 만들지 않는다.** 실행기는 관측 기록의 형식·시점·문맥을 검사하며 그 관측을 대신 수행하거나 독립 검토를 인증하지 않는다. 이번에는 운영 READINESS를 만들지 않았다.

   ```sh
   python3 -B logs/task03a-r1/deploy.py apply --source SOURCE --collection COLLECTION --archive LOCAL_ARCHIVE --readiness READINESS
   ```

5. 설치 6파일이 모두 후보 해시인지, 기존 다른 코드가 그대로인지 확인한다. 파일마다 CAS 확인 후 임시 파일/fsync/replace로 쓰지만 **여섯 파일 전체의 원자 교체는 아니다**. 정비 중에는 CLI/앱 연결 요청을 시작하지 않는다. 대상 바이트/모드/경로 충돌은 중단이다. 관련 기준 변화는 apply 재검토 사유이며 무관한 수집 status 변화만으로 자기 코드 복구를 막지 않는다. 후보 상태에서 다시 apply하면 쓰기 없이 이미 적용됨을 반환한다.

6. 설치 해시가 바뀌었으므로 기존 운영 검사/관측을 새 입력의 성공으로 재사용하지 않는다. 원문 airport-check와 읽기 전용 후보/기존 A 설정 문서 관측을 구체 TASK-03B 범위에서 실행한다. 공개 로그에는 연결 존재·행동·개수·이유 코드·보존 비교 결과만 남기고 직원/자격/페이지 ID·제목·오류 원문을 넣지 않는다. 실제 B 연결과 구독/대화 쓰기는 이 배포 확인에서 자동 실행하지 않는다.

7. 수집은 **별도 보존 근거 확인 뒤에만** 기존 sync로 한다. dry-run이라고 이름 붙인 전체 재수집도 이번에는 하지 않는다. 수집 전후 자기 6파일, 기존 18번 일곱 보존 코드의 바이트를 비교하고, 다른 작업 자료는 그 소유자가 승인한 별도 비공개 증거로 비교한다. 직접 수집 사본 편집·전체 restore는 금지다. sync 실패는 성공으로 취급하지 않고 해당 원문을 보존한다. 커밋/플러그인 푸시는 TASK-04다.

## 복구와 실패 처분

운영 적용 전후 명부·금고·자격·설정·대화는 코드 archive에 넣거나 복구하지 않는다. 실제 사용자 연결이 시작되기 전 코드 배포 검증 실패를 우선 판정한다.

```sh
python3 -B logs/task03a-r1/deploy.py inspect --source SOURCE --collection COLLECTION
python3 -B logs/task03a-r1/deploy.py restore --source SOURCE --collection COLLECTION --archive LOCAL_ARCHIVE --readiness READINESS
```

restore도 현재 문맥/새 busy·동시 작업 관측과 실제 검사 출력의 기록이 필요하다. 다만 **후보 적용 후 검사 실패 자체는 알려진 원본으로의 명시 복구를 막지 않는다**. 이때 airport.exitCode를 0으로 바꾸지 않고 실제 실패를 넣는다. apply는 실패를 항상 거부한다. 복구는 운영자가 별도 restore를 실행할 때만 하며, 실패를 이유로 자동 재시작·sync·개인자료 복원을 하지 않는다.

일반 쓰기 실패는 이미 쓴 자기 파일이 여전히 자기 후보 바이트일 때에만 이전 바이트로 되돌린다. 그 사이 타 작업이 편집했으면 `RECOVERY_CONFLICT`로 멈추고 타 작업 바이트를 보존한다. 프로세스 중단으로 알려진 before/after가 섞였으면 `MIXED_KNOWN`을 관측한 뒤 명시 restore가 가능하다. 자기 대상의 모르는 해시/경로/모드·archive 충돌·busy/알 수 없음은 apply/restore 모두 거부한다. 관련 코드·수집 HEAD/코드 기준 변경은 apply를 막는다. restore는 자기 여섯 대상과 archive가 유효하면 다른 설치 코드·수집 상태/HEAD/읽기 실패에 의존하지 않으며 그 자료를 복원하지 않는다. 모드/경로 충돌을 force로 우회하지 않는다. 부분 상태와 archive를 삭제하지 않는다.

복구 후 6파일의 before 해시·원래 모드와 다른 보존 코드의 해시, 원문 검사·기존 연결 문서를 다시 확인한다. 수집까지 이미 진행한 뒤라면 사본 직접 복원 대신 동일한 보존 전제를 새로 확인한 기존 sync로 코드 복구 결과를 수집한다. 그 사이 변경은 다시 분류하며 상태 목록만으로 보존됐다고 하지 않는다.

## 재시작 예산과 사용자 연결 확인

코드 적용/복구를 위한 gateway 재시작은 **각각 0회**로 준비한다. 실제 설치 gate의 TeamKit.run은 매 요청 hermes-connections를 새 프로세스로 실행한다. 그 실행기는 설치 runtime Python으로 전환하고 고정 source lib의 connections를 가져온다. 수정된 remote_app의 제품 호출자는 discovery와 app_connect이고 두 경로는 이 CLI에서 진입한다. [baseline.json](logs/task03a/baseline.json)의 실행기/설치 gate 해시와 코드 위치를 확인했다. 상주 프로세스의 변경 책임이 새로 발견되면 자동 재시작하지 말고 재설계 근거를 보고한다.

새 B가 명시 페이지 선택 후 transaction을 저장하면 기존 **RESTART_REQUIRED**가 나올 수 있다. 이것은 신규 도구 활성화 단계이며 코드 배포 재시작 0회와 다르다. 사용자가 앱의 해당 안내를 따라 진행하는 후속 인계에서 횟수/복구를 정한다. 18번의 소진된 승인을 재사용하지 않는다.

AT-HNA-06은 사용자가 기존 직원 B를 선택 → Notion 후보 한 번 표시 → 직접 자격 입력 → 직접 페이지 선택 → 저장 → 필요 시 앱의 재시작 안내 → 선택 범위 읽기 성공 → 기존 A 보존 순서로 관측한다. 다른 직원 생성·A 해제·자격 복제는 하지 않는다. 코드 적용 성공이나 API 요청 준비 완료를 실제 사용자 연결 성공으로 바꾸지 않는다.

최종 리뷰 자료는 [TASK-02 보고](impl-report-task02.md), [후보/변이 증거](logs/task02/evidence-check.json), [R1 실행기 시험](logs/task03a-r1/executor-test-run.json), [R1 보고](impl-report-task03a-r1.md), [교차 모델 판정](verdict.md)과 [사용자 최종 검토 요약](final-review.md)이다. 구현 담당 자체 시험과 계획 담당의 교차 모델 검토는 구별한다. V-HNA-03의 설계에 참여하지 않은 추가 검토는 사용자 최종 승인으로 해소했다. AT-HNA-06은 계속 미충족이다.
