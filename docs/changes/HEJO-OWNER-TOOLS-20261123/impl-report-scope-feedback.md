# Scope feedback 구현 인계

1. **받은 설계**: [handoff-scope-feedback.md](handoff-scope-feedback.md), [권고 처분](independent-review-disposition.md). 기존 R3 실패는 선택 유실이 아닌 오류 설명 누락이다. 고위험 후보의 Notion scope preflight 한 곳만 임시 사본에서 보완하고 수준 2 증거를 제출한다. 기준 hejo `0bcf63535df381e491c99af9cbef41179b7cd79f`, 수집 저장소 `b32048c813aefa72be778eaa7dca51815a9de429`다.
2. **구현자 판단**: 배정된 임시 후보와 자체 검증을 완료했다. **제품 delta의 독립 추가 검토는 미실행·대기**다. 기존 독립 통과를 새 변경의 승인으로 사용하지 않는다. 운영 적용·제품 최종 완료를 선언하지 않는다.
3. **구조**: 기존 `app_connect.run`의 Notion scope preflight에서 `selected_options`의 매핑과 완전성 결과를 한 번 계산해 재사용한다. 새 scopes 제출 없이 비어 있지 않은 기존 선택을 모두 확인할 수 없으면, 기존 choose_scope 프로토콜로 SCOPE_INVALID와 input_error/hint를 반환한다. 원본 registry·권한·UI·외부 탐색 경로는 추가하지 않았다.
4. **변경 파일**: [scope-feedback.patch](patches/scope-feedback.patch)는 `lib/hermes_facility/app_connect.py` **한 제품 파일**만 변경한다. TASK-02→TASK-03→review-tests 뒤 적용한다. 이전 세 패치와 보고·시험 증거는 덮어쓰지 않았다. 이 보고서, `logs/scope-feedback/`, 적용 준비서의 최종 해시·순서·승인 상태만 추가/갱신했다. 제품·운영 원본에는 적용하지 않았다.
5. **설계와 차이**: 없음. 소스 검토 중 자격 입력이 함께 온 일반 connect는 scope 목록 확인 전에 기존 checkpoint가 임시 저장할 수 있음을 확인했다. “오류 응답 전 자격·journal 보존” 계약을 충족하도록 **Notion만** checkpoint를 목록 불일치 판정 뒤로 옮겼다. 다른 서비스의 시점은 유지한다. 후보에서 이 경계를 단정하고, 원래 저장 시점으로 되돌린 mutant로 검출을 확인했다.
6. **대역·임시 코드**: 지정 worktree `.build`의 임시 소스·홈·명부·문/설정 fixture와 기존 audit guard를 사용한다. 앱 설치 탐색과 최종 Notion HTTP는 대역이며, 실제 catalog/registry/gate/CLI/자격·scope 어댑터/app_connect를 실행한다. 실제 네이티브 모델 전체와 프로토콜 모델을 복사해 sandbox-exec에서 소비를 확인한다. 실제 창·운영 토큰·운영 선택값은 사용하지 않는다. 임시 폴더는 제거했고 제출 스크립트는 재현 증거로만 남긴다.
7. **변경 성격**: 의미 변경은 Notion의 확인 불가 범위 설명과 오류 전 저장 방지에 한정한다. 문구는 삭제·권한 상실로 단정하지 않는다. 매핑된 후보와 저장된 전체 범위가 다를 수 있다고 설명한다. 새 scopes가 명시된 경우 기존 선택 검증·트랜잭션을 유지하고, 다른 서비스의 선택 정책을 바꾸지 않는다.

## 후보와 시험

8. [scope-launch.py](logs/scope-feedback/scope-launch.py), [scope-harness.py](logs/scope-feedback/scope-harness.py), 실제 [candidate 실행본](logs/scope-feedback/candidate-executed.py)을 제출한다. 기존 R3 36개 목표와 실패 기준을 유지했다. R2의 두 단위 파일 및 준비/전체 턴 suite는 관련 제품·시험 해시가 같으므로 재사용하고 반복하지 않았다.

| 보호 계약 | 실제 확인 |
|---|---|
| 기존 R3 36개 | 두 프로필·설치/미설치·설정/일반 connect·기존 resume. 이전 실패 8개가 같은 기준에서 통과한다. |
| 부분 누락 | 저장 범위 2개 중 1개만 API 목록에 있다. selected 후보는 1개, 저장 범위는 계속 2개이며 전체 확인 불가 설명과 후보/저장 범위 차이 안내를 반환한다. |
| 빈 API 목록 | 저장 범위가 비어 있지 않으면 SCOPE_INVALID와 설명, selected=[]다. 추가 API 탐색·자동 선택·저장 없이 같은 프로필 users/me/search 두 요청만 사용한다. |
| 기존 resume | 유효한 choosing journal과 기존 app_setup 선택을 fixture로 구성했다. 완전/부분 누락 및 빈 API 결과에서 설명을 반환하며 **기존 journal 바이트도 유지**한다. |
| 빈 저장값 대조 | 기존 CHOOSE_SCOPE 또는 빈 API의 SCOPE_EMPTY를 유지하고 자동 선택하지 않는다. |
| 유효 범위 일반 connect | 기존 명시 트랜잭션과 RESTART_REQUIRED 응답을 유지한다. fixture manifest 조립으로 journal/config/vault 바이트가 바뀌지만 토큰·범위 의미·grant·다른 프로필 값은 보존한다. 실제 재시작은 없다. |
| 명시적 scopes 제출 | 두 프로필에서 유효 제출은 기존 commit 경로, 잘못된 제출은 기존 SCOPE_INVALID/무변경 거부를 유지한다. |
| 자격 입력 동반 | 새 scopes 없이 기존 누락 범위와 자격 입력이 함께 와도 오류 전에 checkpoint하지 않는다. 새 journal이 없고 자격/config/vault/grant 바이트가 같다. |

최종 **PASS 83 = R3 확장 matrix 76 + 명시 scopes 대조 4 + 자격 checkpoint 대조 2 + 격리 probe 1**, **OBSERVED 76**, FAIL/ERROR/NOT_RUN 0이다. matrix 76개 모두 토큰·범위·grant·다른 프로필 값을 보존했다. 오류 판정 36개는 설명과 기존 저장값을 함께 단정한다. [집계](logs/scope-feedback/candidate-summary.json)와 [원 관측](logs/scope-feedback/candidate-stdout.log)에 세부 상태·commit·journal/config 변경 여부가 있다.

제한된 기존 회귀는 `test_app_connect.py`의 세 selector(계정 자동 선택 금지, 6종 앱의 명시 scope 선택, 기존 roundtrip/undo)만 **10 passed**다. Notion 외 Mail·Notes·Calendar·Finder·Synology의 기존 경계를 포함한다. 전체 app_connect 시험이나 전체 41/226/전체 턴 suite를 다시 실행하지 않았다.

실제 네이티브 모델은 **40개** 응답에서 입력 화면·선택 후보 수·취소 후 무전송을 확인했다. 그중 **24개**에서 새 `next.input_error`가 모델의 `inputError`로 전달되고 hint도 그대로 유지됐다. 컴파일/실행 각각 종료 0, 보호 파일 1,112개 바이트 불변이다. 앱·gate 변경은 없고 **실제 창 검증은 아니다**.

### Mutation 검출

- 설명과 hint만 제거한 [mutant diff](logs/scope-feedback/mutation-feedback.diff): 실제 종료 **1**, PASS 45·FAIL **38**·OBSERVED 76. 모두 설명 단정 실패이며 ERROR 0이다. SCOPE_INVALID 코드만 있어도 통과시키지 않았다. [판정](logs/scope-feedback/mutation-check.json).
- checkpoint 시점만 원래대로 복원한 [mutant diff](logs/scope-feedback/mutation-checkpoint.diff): 실제 종료 **1**, PASS 81·FAIL **2**·OBSERVED 76. 두 프로필의 자격 입력 동반 사례에서 journal 생성 방지 단정이 실패했다. [판정](logs/scope-feedback/mutation-checkpoint-check.json).
- 각 mutant 뒤 실제 파일을 최종 후보 해시로 원복했다. 의도한 음성 종료 1을 후보 실패나 외부 실행기 실패로 혼동하지 않는다.

## 실행·해시·적용 준비

9. 실제 로컬 경로는 CLI 인자로만 전달하고 공개 기록에서는 자리표시자를 사용한다.

| 명령 | 실제 결과 | 증거 |
|---|---|---|
| `python3 -B scope-launch.py <runtime> <core> <source-kit> <worktree> <documents> <pytest-library>` | 외부 종료 **0**. 후보 하위 0·PASS 83, 설명 mutant 하위 1·의도 실패 38, 네이티브 컴파일/실행 0/0 | [candidate-run](logs/scope-feedback/candidate-run.json), [mutation-run](logs/scope-feedback/mutation-feedback-run.json), [native-run](logs/scope-feedback/native-run.json) |
| 같은 명령 끝에 `controls` | 외부/하위 종료 **0**, 제한 회귀 10 passed | [scope-controls-run](logs/scope-feedback/scope-controls-run.json) |
| 같은 명령 끝에 `checkpoint` | 외부 **0**, mutant 하위 **1**·의도 실패 2 | [mutation-checkpoint-run](logs/scope-feedback/mutation-checkpoint-run.json) |
| patch dry-run/적용·compile·원본/hash·Git 대조 | 새 patch dry-run/적용 각각 0, compile 성공. 원본 585개·runtime·core 20개·이전 세 패치 불변, 제품 delta는 app_connect 한 파일. 두 저장소 clean/기준 HEAD 유지, 임시 fixture 0 | [source-integrity](logs/scope-feedback/source-integrity.json), [git-integrity](logs/scope-feedback/git-integrity.json), [delta-hashes](logs/scope-feedback/delta-hashes.json) |
| `python3 -B check-evidence.py <documents> <worktree>` | 최종 종료 **0**, 제출물 **65개** compile·링크·개인값 패턴 오류 0, scan_private 종료 0. 이전 증거 **221개**는 준비서의 승인된 갱신 원문 보존을 포함해 대조 성공. logs/scope-feedback/evidence-check.json에 기록 | [증거 폴더](logs/scope-feedback/) |

새 patch SHA-256: `c8f73373dbde0bfe2586a48d7d3518c9dfbfb95273d7696becfcd566a6e6ffb0`.

app_connect 해시는 운영 원본 `084a55ec6b751560bb7c7e22db61b9890926a113832907d6a204684c3cdb8bae`, 이전 후보 `02050405e4569f94ed0cff853a45f4c1f4b64fc2556c4c942a2ac3ba2af282a2`, 최종 후보 `0c6323b1873693b5400deb497a3b26ea9e0ff32258ae4378ad6ef89aee67f575`다. [최종 11개 파일 표](logs/scope-feedback/combined-hashes.json)에 제품 9개·시험 2개를 기록했다. 다른 제품 8개와 R2 시험 후보는 불변이다.

[deployment-plan.md](deployment-plan.md)의 최종 해시 표·네 패치 적용 순서·명령·복원 파일 수를 갱신했다. 제품 파일이 추가되지 않아 archive/복원은 여전히 **11개 상대 파일만**이다. 과거 준비서를 [원문 보존](logs/scope-feedback/deployment-plan-before.txt)하고 [문서 diff](logs/scope-feedback/deployment-plan.diff)와 [해시 기록](logs/scope-feedback/deployment-plan-update.json)을 남겼다. 기존 증거 중 이 문서만 승인된 후속 갱신 대상으로 구별하며 다른 과거 증거는 바꾸지 않았다. 이전 두 패치의 복원 리허설을 최종 네 패치 전체의 재실행 증거로 부풀리지 않는다. 이번에는 새 patch의 적용·compile·해시와 동일 복원 파일 집합을 확인했으며 운영 복원은 미실행이다.

### 중간 후보 보존

최초 설명 후보는 81개 및 설명 mutant 검사를 통과했지만, 자격 checkpoint를 미루지 않은 범위가 소스 검토에서 남아 있었다. 이 상태의 하네스·로그·해시는 [initial-candidate](logs/scope-feedback/initial-candidate/)에 보존했다. 최초 patch도 기록된 SHA-256 `41ea832332092d0cc44f41adffe48c5177473e101f214a0a4be9fa42ce3f6131`과 일치하게 복원해 보존했다. 최종에는 checkpoint 보완과 두 대조 사례를 추가해 모두 재검증했다. checkpoint mutant의 두 실패가 이 보완 필요성을 직접 확인한다. 중간 통과를 최종 후보 증거로 대신하지 않는다.

10. **미검증·위험**: 제품 delta의 독립 추가 검토, 운영 직원/실제 자격·선택값, 실제 관제 창·Notion API·사용자 읽기 재시도는 미실행이다. 실제 선택값 유실 원인은 여전히 미확정이다. 수준 2 시험을 수준 3 운영 복구로 확대하지 않는다.
11. **범위 밖 상태**: 추가 제품 부채 없음. 운영 적용·재시작·sync·커밋·푸시는 금지 범위로 실행하지 않았다. 다른 세션의 종료·통합 릴리즈를 대신 판정하지 않았다.
12. **검토 요청**: 새 Notion 매핑 실패 설명과 checkpoint 시점 변경, 부분 매핑 후보/저장 범위 구별, 명시 scopes·다른 서비스의 기존 흐름 보존을 검토해 달라. 기획 검토 뒤 해당 제품 delta와 시험 증거를 독립 검토자에게 추가 검토 요청해야 한다. 적용 준비서는 검토 대기 후보이며 운영 승인서가 아니다.
13. **대상 상태**: 실행 브랜치 `role-workflow/18-4170ef93`, HEAD `0bcf63535df381e491c99af9cbef41179b7cd79f`; 수집 저장소 main HEAD `b32048c813aefa72be778eaa7dca51815a9de429` 그대로다. 제품 원본·수집 사본·본체·운영 설정 변경 없음. 새 커밋·푸시 대상 없음. 산출물은 계획 담당 문서 폴더에만 제출했다.
