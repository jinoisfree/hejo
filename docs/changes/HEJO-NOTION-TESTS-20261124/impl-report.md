# HEJO-NOTION-TESTS-20261124 구현 인계

## 판단과 변경

[확인] **구현·자체 시험 완료, 독립 검토 대기.** 받은 설계는 [handoff.md](handoff.md) 수정판이다. 위험도는 경미, 필요한 증거와 도달한 증거는 모두 **수준 2(가짜 명부·HTTP 대역 통합)**다. 실제 Notion 동작을 확인한 것으로 해석하지 않는다.

실행본의 시험과 제품 API가 서로 다른 세대였던 문제에 대해, 이미 승인된 `tests.patch`만 적용했다. 기대값을 새로 만들거나 완화하지 않았다. 원본은 계속 실행본 team-kit이고 운영 저장소는 `./sync` 수집 사본이다. 제품·설정·재시작·실제 호출·비밀 파일·31번 작업 파일·푸시는 변경/실행하지 않았다.

- 신규: `tests/hna_connections.py`, `tests/test_hna.py`, `tests/test_hna_r1.py`.
- 수정: `tests/test_app_scope.py`, `tests/test_notion.py`.
- 설계와 다른 구현, 추가 임시 제품 코드, 새 원본: 없음.
- 실행본 반영/운영 저장소 커밋은 이번 지시와 인계서의 명시적 예외 범위에서 수행했다. 배정된 hejo worktree의 제품 변경과 커밋은 없다.

## 로컬 증거 위치

전체 로그·원본 목록은 저장소 밖 임시 증거 폴더 **T**에 보존했다. 폴더 이름은 `hejo-notion-tests-z7j0c662`이며 호스트 시스템 임시 폴더 아래에 있다. 실제 절대 경로는 이번 실행 응답의 인계 기록에 제공한다. 운영 저장소의 실제 위치는 추적하지 않는 `AGENTS.local.md`가 원본이다. 개인 경로와 범위 밖 파일의 실제 이름은 공개 문서에 복사하지 않았다.

| 증거 | T 안의 파일 |
|---|---|
| 실행본 전체 A/B, plugin-store 직계 목록 | `A.json`, `B.json`, `plugin-store-A.json`, `plugin-store-B.json` |
| 링크 보존 사본, 패치 및 사전 대조 | `copy-before.json`, `copy-links.json`, `patch.log`, `prepare.json` |
| 적용 전/사본/실행본 해시 | `before-hashes.json`, `copy-after-hashes.json`, `after-hashes.json` |
| 롤백용 기존 두 파일과 해시 | `rollback/test_app_scope.py`, `rollback/test_notion.py`, `rollback.json` |
| pytest 실제 명령·환경·Python 절대 경로/버전 | `pytest-command.json` |
| pytest 전체 출력·노드별 판정·JUnit | `pytest.log`, `pytest-result.json`, `pytest.xml` |
| 수집·커밋·정적 검사 | `sync.log`, `sync-result.json`, `diff-check.log`, `commit.log`, `commit-result.json`, `airport-check.log`, `airport-check-result.json` |
| 사전/수집 후/커밋 후 상태, 최종 대조 | `ops-before.json`, `status-after-sync.txt`, `status-after-commit.txt`, `status-final.txt`, `final-result.json` |
| 선택 공개판 검사와 원인 확인 | `public-check-result.json`, `public-check.log`, `public-git-diagnostic.json`, `public-check-2-result.json`, `public-check-2.log`, `public-diagnostic-result.json`, `public-diagnostic.json` |
| 재현용 로컬 실행 도구 | `stage.py`, `run-tests.py`, `commit.py`, `diagnose-public.py` |

T를 검토 종료 전 삭제하지 않는다. 롤백은 인계서대로 기존 두 파일 복원·새 세 파일 삭제 후 A와 대조한다. 이번에는 롤백을 실행하지 않았다.

## 실행 절차와 AC 근거

### AC-01·AC-03: 실행본과 사본

[확인] A는 파일/링크 1,336개이며 링크 96개를 포함한다. 링크를 따라 복사하지 않았다. 캐시 두 종류를 제외한 사본 목록은 A와 같았으며, 96개 링크 모두 사본 내부의 존재하는 대상을 가리켰다. 승인 패치 적용은 종료 0이고 변경 경로가 정확히 5파일이다.

[확인] 5파일은 적용 전 `beforeSha256`, 사본 적용 후와 실행본 반영 후 모두 승인된 `afterSha256`과 일치한다. 신규 3파일은 적용 전 부재였다. 제품 8파일은 전후 모두 기존 `afterSha256`과 같다. 전체 해시는 위 JSON 증거에 있다.

[확인] 시험 통과 뒤에만 기존 두 파일을 T/rollback에 보관하고 시험 5파일을 실행본에 복사했다. A↔B의 경로·종류·해시/링크 대상 차이는 정확히 대상 5파일이다. 실행본 plugin-store 직계 목록은 전후 동일하다. 실행본의 `plugin-store/swift-options.json`은 전후 부재이고, 생성물은 **T/plugin-store/swift-options.json**에만 있다. 최종 커밋 뒤에도 실행본=B·사본=승인 시험 반영본을 다시 확인했다.

### AC-02: 임시 사본 시험

[확인] Python **3.14.7**, pytest **9.1.1**을 사용했다. 실제 인터프리터 경로는 T/pytest-command.json에 있다. 실행 cwd는 T/plugin-store/team-kit이다. 다음 명령의 실제 argv와 전체 환경은 같은 JSON에 기록했다.

```text
<PYTHON> -B -m pytest tests/test_notion.py tests/test_app_scope.py tests/test_hna.py tests/test_hna_r1.py --noconftest -p isolated_fixture -p no:cacheprovider --basetemp <T>/pytest-tmp --junitxml <T>/pytest.xml -v
```

임시 HOME/HERMES_HOME/HERMES_ROOT, 사본의 가짜 fixture를 복사한 명부·금고·정책, 사본 lib와 기존 hejo gate를 사용했다. `PYTHONDONTWRITEBYTECODE=1`, pytest 플러그인 자동 로드 비활성화, 캐시 공급자 비활성화를 적용했다. 별도 로컬 fixture는 각 시험의 소켓 연결을 거절하고 플러그인 등록의 환경 변수를 정리한다. 시험 파일 자체는 승인 패치 그대로다.

**실제 종료 0, 296 passed / 0 failed / 0 skipped, 1.97초.** 기존 실패 12개는 다음과 같이 모두 포함됐다. 괄호의 이름은 pytest 노드 이름이며 상세 경로·결과는 T/pytest-result.json에 있다.

- test_app_scope: `test_notion_raw_content_paths_are_checked_as_well_as_named_operations`.
- test_notion: `test_reading_returns_plain_values`, `test_changes_ask_in_chat_and_are_refused_unattended`, `test_errors_are_reported_without_the_token`, `test_plugin_registers_notion_only_when_configured`, `test_reading_elsewhere_stays_open_and_an_unknown_scope_is_refused`.
- test_notion: `test_readonly_reads_and_schema[children]`, `[databases]`, `[query]`, `[search]`.
- test_notion: `test_upload_failure_never_sends_body`, `test_second_upload_failure_keeps_all_body_unsent`.

이번 작업은 승인 시험 반영만 하므로 mutation check와 hejo 앱 빌드/전체 시험은 미실행했다. 새로운 시험 설계·제품 의미 변경은 없다.

### AC-04: 수집·커밋·정적 검사

[확인] 운영 저장소 사전 HEAD는 `9488a060e7bf5646af69628b29b34c28cfc18109`, 사전 status는 비어 있었다.

| 명령 | 실제 종료 코드 | 결과 |
|---|---:|---|
| `./sync` | 0 | 1,618파일 수집, 토큰 경고 없음 |
| 대상 5파일 `git diff --check` | 0 | 지적 없음 |
| 신규 3파일만 `git add -- …` | 0 | 자기 경로만 준비 |
| 5파일 `git commit --only …` | 0 | 아래 커밋 생성; pre-commit의 snapshot 검사도 통과 |
| `./airport-check` | 0 | boundary 79, document 0, compartments 0, 세 assembly 검사 0 |
| 최종 목록·커밋 바이트 대조 | 0 | 13개 확인 통과; index 비어 있음 |

이번 커밋은 운영 저장소 **main**의 **`8bf1ef46d12aae051b61e07d6632a08a6bb95831`**이다. 부모는 사전 HEAD와 같다. 커밋 diff 이름 목록은 정확히 다음 다섯 개다.

```text
hermes/plugin-store/team-kit/tests/hna_connections.py
hermes/plugin-store/team-kit/tests/test_app_scope.py
hermes/plugin-store/team-kit/tests/test_hna.py
hermes/plugin-store/team-kit/tests/test_hna_r1.py
hermes/plugin-store/team-kit/tests/test_notion.py
```

다섯 커밋 blob의 해시도 시험 사본의 승인 after 해시와 일치한다.

[확인] sync가 함께 모은 **범위 밖 4개**는 커밋하지 않았다. 목록만 확인하고 내용 열람·수정·되돌림하지 않았다: 프로필 A의 `learning/rules.json` 수정 1개, 같은 프로필의 `learning/archive/2026-11/*.json` 신규 2개, 프로필 B의 `memories/MEMORY.md` 수정 1개다. 정확한 실제 경로는 로컬 status 증거에만 있으며, 수집 후와 커밋 후의 4개 상태 항목은 같다. 이들은 AC-04의 커밋 판정에서 제외한다.

### 선택 공개판 검사: 통과하지 않음

[확인] 파일 쓰기·네트워크를 차단한 sandbox에서 `./make-starter --target hermes-hejo-p --check ../hermes-hejo-p`를 실행했다. 첫 실행은 git의 /dev/null 읽기·쓰기 열기가 차단돼 종료 1이었다. /dev/null 장치만 허용하고 재실행했으며 여전히 종료 1이었다. 실제 파일 쓰기는 계속 금지했다.

[확인] 같은 sandbox의 읽기 전용 진단은 종료 0이었다. 현재 생성 후보 400파일의 **개인값 지적 0**, 공개판 추적 파일 목록의 누락/추가 0, 기존 공개 생성물과 내용 불일치 **17파일**을 확인했다. 새 시험의 개인값 때문에 차단된 것은 아니다. 불일치 실제 목록은 T/public-diagnostic.json에 있다. 공개판 재생성·배포·허용 목록 수정은 범위 밖이므로 실행하지 않았다. 선택 검사를 통과로 보고하지 않는다.

### AC-05: 푸시와 다음 검토

[확인] git push와 그에 해당하는 원격 쓰기는 실행하지 않았다. 원격 포함 여부도 아직 확인하지 않았다. 검토 대상은 위 운영 커밋이며, 전송 대상 정보는 **운영 저장소(AGENTS.local.md 참조) / origin / main / 8bf1ef46d12aae051b61e07d6632a08a6bb95831**이다. 독립 검토 뒤 사용자 화면 승인이 필요하다.

검토자는 handoff AC와 위 원본 증거·커밋 diff를 직접 확인하고 verdict.md를 작성한다. 특히 시험이 실행본에서 실행되지 않았는지, A/B의 정확한 5파일 차이와 제품 불변, 범위 밖 4개 보존, 선택 공개판 검사의 실패 범위를 확인한다. 구현자는 최종 완료·푸시 완료를 선언하지 않는다.


## 보완 1 — B-01 원격 이력 갈라짐 해소

[확인] 받은 보완 계획은 handoff.md의 “보완 1” 1~5단계이며 차단 지적은 verdict.md의 B-01(환경·외부 요인)이다. **구현자 판단: 보완 구현·자체 시험 완료, 재검토 대기.** 위험도 경미, 필요한 증거와 도달한 증거는 수준 2다.

### 새 변경본과 보존 범위

원격 `origin/main`을 `git ls-remote origin refs/heads/main`으로 확인했다. 기대값과 같은 **`cdb1ed1081c945c76c67d634d31e1d6311904556`**였으며 로컬 추적 ref도 같아 fetch는 실행하지 않았다.

저장소 밖 임시 폴더 **R**(호스트 시스템 임시 폴더 아래 `hejo-notion-tests-r1-s0trvpu4`)의 `R/worktree`에 `hejo-notion-tests-20261124` 브랜치를 `origin/main`에서 만들었다. 기존 시험 커밋 `8bf1ef46d12aae051b61e07d6632a08a6bb95831` **하나만** cherry-pick했고 충돌은 없었다.

- 새 커밋: **`3adfa6c9c1ffcb794f73cfb56a0cea2b04363acb`**.
- 부모: **`cdb1ed1081c945c76c67d634d31e1d6311904556`**.
- diff: 앞 절에 적은 시험 5파일과 정확히 같다.
- 제품 8파일과 시험 5파일 모두 작업 트리·새 커밋 blob의 해시가 승인 `afterSha256`과 같다.
- 로컬 main은 기존 `8bf1ef46d12aae051b61e07d6632a08a6bb95831` 그대로다. 범위 밖 미커밋 4개 목록과 실행본 전체 파일/링크 목록도 전후 동일하다.
- 원격 tip은 검증 뒤에도 부모 커밋과 같았고, 새 커밋이 그 tip을 조상으로 포함함을 확인했다.
- 다른 로컬 커밋 이동, 실행본 쓰기, sync, push, pull, merge, rebase, 강제 작업은 하지 않았다.

보완 계획대로 모든 확인 뒤 깨끗한 임시 worktree를 `git worktree remove`로 정리했다. **로컬 브랜치 `hejo-notion-tests-20261124`는 새 커밋을 가리킨 채 보존**했다. 시험 사본·로그·코드 대조 증거는 R에 남아 있다. 실제 작업 트리 절대 경로와 R의 절대 경로는 이번 응답의 인계 기록에 함께 제공한다.

### 실행한 검증

| 명령/확인 | 실제 종료 코드 | 결과·R 내 증거 |
|---|---:|---|
| `git ls-remote origin refs/heads/main`(사전/최종) | 각각 0 | 위 원격 tip 동일; `remote-before.json`, `remote-final.json` |
| `git worktree add -b hejo-notion-tests-20261124 <R/worktree> origin/main` | 0 | `worktree-add.log`·`.json` |
| `git cherry-pick 8bf1ef46d12aae051b61e07d6632a08a6bb95831` | 0 | 충돌 없음; `cherry-pick.log`·`.json` |
| 새 부모·5파일 diff·13파일 해시 대조 | 0 | `candidate.json`, `commit-hashes.json` |
| `git diff --check <부모> <새 커밋>` | 0 | `diff-check.log`·`.json` |
| 새 트리의 링크 보존 사본 대조 | 0 | 파일/링크 684개, 링크 96개가 모두 사본 내부의 존재하는 대상; `worktree-kit.json`, `copy-before.json`, `copy-links.json` |
| 임시 사본의 아래 pytest 명령 | 0 | **296 passed / 0 failed / 0 skipped, 2.09초**; `pytest.log`, `pytest.xml`, `pytest-result.json` |
| 임시 worktree에서 `./airport-check` | 0 | boundary 79, document/compartments/세 assembly 검사 0; `airport-check.log`, `airport-check-result.json` |
| `python3 R/revision.py final` | 0 | 새 커밋·원격 조상·main·미커밋 목록·실행본·사본 불변 등 12개 확인 통과; `final.json` |
| `git worktree remove <R/worktree>` | 0 | 작업 트리 정리, 브랜치 유지; `worktree-remove.log`·`.json`, `cleanup.json` |

pytest는 **새 커밋 트리에서 복사한 R/plugin-store/team-kit**에서만 실행했다. Python 3.14.7·pytest 9.1.1이며 실제 인터프리터 절대 경로·argv·환경·검증한 새 커밋은 `R/pytest-command.json`에 있다.

```text
<PYTHON> -B -m pytest tests/test_notion.py tests/test_app_scope.py tests/test_hna.py tests/test_hna_r1.py -p isolated_fixture -p no:cacheprovider --basetemp <R>/pytest-tmp --junitxml <R>/pytest.xml -v
```

이번에는 **기본 conftest.py도 사용**했다. 임시 HOME/HERMES_HOME/HERMES_ROOT, 가짜 명부·금고·정책, `PYTHONDONTWRITEBYTECODE=1`, pytest 플러그인 자동 로드/캐시 비활성화, 소켓 연결을 거절하는 로컬 fixture를 사용했다. PYTHONPATH에는 사본 lib, 기존 hejo 저장소의 gate, 기존 의존성 폴더를 포함했다. 승인된 시험 파일은 수정하지 않았다. 기존 실패 12개 식별자도 모두 통과에 포함됐으며 개별 결과는 `R/pytest-result.json`에 있다. `swift-options.json`은 R/plugin-store에만 생겼고 운영 plugin-store에는 없다.

### 인계와 남은 항목

**새 푸시 대상 정보:** 운영 저장소(AGENTS.local.md 참조), 원격 **origin**, 원격 브랜치 **main**, 커밋 **`3adfa6c9c1ffcb794f73cfb56a0cea2b04363acb`**. 이전 `8bf1ef46` 대상 대신 이 커밋을 재검토해야 한다. 실제 push는 미실행이며 사용자 화면 승인이 필요하다.

원래 로컬 main과 원격의 갈라짐 자체는 이번 보완 범위 밖으로 그대로다. N-01(시험의 hejo gate 경로 의존)도 승인된 설계대로 유지한다. 공개판 재생성과 이전 선택 검사 재실행은 이번 보완에 포함하지 않았다. 제품·시험 내용의 추가 변경은 없고, 원격 기준으로 부모와 커밋만 달라졌다.

검토자는 새 커밋의 diff·13파일 해시와 R의 시험/airport 로그·정리 결과를 확인해 B-01 처분을 갱신한다. 구현자는 최종 완료 또는 푸시 완료를 선언하지 않는다.


