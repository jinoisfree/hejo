# TASK-02 수정 후보 인계

1. **받은 설계:** [handoff-task02](handoff-task02.md), [spec](spec.md), [수락 명세](../../../tests/acceptance/HEJO-OWNER-TOOLS.md). 연합개발 구현·자체 시험 역할. hejo 기준 `0bcf63535df381e491c99af9cbef41179b7cd79f`, team-kit 기준 `b32048c813aefa72be778eaa7dca51815a9de429`. 인증·권한 고위험, 필요한 증거는 수준 2 격리 후보 검증이다. 제품 적용·운영 쓰기·재시작·커밋·푸시는 이번 허가에 없다.
2. **구현자 판단:** 검토용 후보 작성·격리 검증 완료, 실제 적용 보류. 제품 전체 완료 판정은 아니다. T04b는 TASK-03의 기존 차단 사항으로 남아 있다.
3. **책임과 흐름:** 실제 pre_llm_call 진입에서 기존 `bound_hook_ids`로 본체가 준 세션·턴 ID를 해당 호출에만 묶는다. owner-chat의 새 준비용 함수는 그 ID 일치와 기존 `current_owner_message`의 실제 문 입력 인증을 함께 요구한다. 인증된 문 원문을 세 준비 소비자에게 전달하고, 준비 소비자는 사용자 메시지 DB 행을 기다리지 않는다. 실제 도구의 영속 검증은 그대로다.
4. **더한 것 / 뺀 것:** 아래 표는 임시 후보 사본의 변경이며 원본 파일 변경 목록이 아니다. 실제 산출물은 [후보 패치](patches/task02-teamkit.patch), [원본/후보 해시](logs/task02/candidate-hashes.json), [별도 후보 하네스](logs/task02/candidate-harness.py), [TASK-01 하네스와의 차이](logs/task02/harness.diff) 및 이번 보고·로그다.

| 후보 파일 | 이유 |
|---|---|
| `__init__.py` | hejo 준비 훅 경계에서 호스트 ID를 바인딩하고 인증된 문 원문을 전달한다. 기존 본문은 `_pre_llm_context`로 옮겼으며 등록 진입은 기존 `_pre_llm_call` 하나다. hejo 이외 플랫폼은 새 바인딩을 거치지 않고 기존 본문으로 직접 간다. |
| `lib/hermes_owner_chat.py` | `current_owner_message_for_preparation` 추가. 저장 전 준비와 저장된 도구 증명의 시점을 분리한다. 기존 문 인증·영속 증명 함수 본문은 유지한다. |
| `lib/hermes_team_services/memory_live.py` | hejo의 DB 선요구를 준비 증명으로 교체하고 호스트 턴 일치를 확인한다. 기존 Slack 분기는 유지한다. |
| `lib/hermes_team_services/work_runtime.py` | 준비 검사에 해당 턴 ID를 전달한다. authorized 및 도구에서 바인딩을 만드는 동작은 추가하지 않는다. |
| `lib/hermes_packs/diagnosis/diagnosis_runtime.py` | 준비 검사에 해당 턴 ID를 전달한다. 진단 활성·부모·배경 경계와 진단 기록의 영속 검증은 유지한다. |
| `tests/test_hejo_session_proof.py` | 결합돼 있던 준비 거부 단정을 분리하고 저장 전 준비 성공 및 호스트 세션·턴 불일치 거부 시험을 추가한다. 기존 영속 증명·학습 거부 단정은 유지한다. |
| `tests/test_owner_provenance_hejo.py` | 가짜 문 fixture의 실행 문맥에 기존 호스트 ID 바인딩을 구성한다. 문 원문·DB·인증 함수를 성공 대역으로 교체하지 않는다. |

5. **설계와 차이·판단:** 새 권한 장부나 ContextVar를 만들지 않았다. 기존 호스트 ID 문맥을 사용하는 얇은 훅 진입 경계가 필요해 기존 훅 본문을 내부 함수로 옮겼다. 이는 새 제품 실행 경로나 권한 원본이 아니다. 마지막 자체 검토에서 이 바인딩의 적용을 hejo로 좁혔으며 최종 패치로 관련 검증을 다시 완료했다. 새 API·DB·설정 키, 직원 예외, Notion 변경은 없다.
6. **대역·임시 코드:** 지정 worktree `.build`의 임시 사본에만 후보를 적용했다. 실제 본체·lifecycle·PluginManager·team-kit 콜백·세 소비자·SessionDB·도구 함수를 사용하고 문/외부 API/설치 앱 발견만 대역으로 둔다. pytest는 복사한 기존 시험의 명부·금고·표시 정책 데이터 파일을 가짜 자료로 교체한 후 import한다. legacy 시험의 프로필 키는 복사한 시험 코드에서 찾고 역할과 표시 이름은 합성한다. 운영 명부·금고·비밀 파일은 읽지 않는다. 소스의 내부 호환 링크는 임시 사본 내부로만 재구성했다. 격리 사본·홈·DB·mutant는 종료 후 제거했다.
7. **변경 성격:** 정상 요청의 저장 전 준비 거부를 고치는 의미 변경 후보다. 운영에는 적용하지 않았다. 비교 원본은 변경하지 않은 TASK-01 기록이며 그 재현은 반복하지 않았다.

## 호스트 세션·턴 근거

본체 `agent/turn_context.py::_collect_pre_llm_call_context`가 `agent.session_id`와 실제 턴 ID를 `lifecycle.invoke_hook`에 전달한다. 후보의 기존 `_pre_llm_call` 진입은 이 내부 콜백 계약의 ID를 기존 `owner_context.bound_hook_ids`에 전달한다. 준비용 함수는 명시 세션·턴과 그 ContextVar 문맥을 비교한 뒤, 기존 `current_owner_message`를 호출한다. 따라서 ID 문맥만으로 준비가 승인되지 않으며 실제 어댑터 이벤트와 공개 원문의 프로필·방·스레드·메시지·사장 일치도 필요하다.

`HERMES_SESSION_ID` 환경값은 준비 증명의 대체 원본으로 쓰지 않는다. 실제 게이트웨이 `_set_session_env`도 매번 이 값을 채우지 않으므로, 빈 값/다른 주변 값에서도 본체 콜백의 명시 세션을 따른다. 대신 호스트 바인딩과 다른 세션·턴을 소비자에 넘기면 거부하는 시험을 별도로 유지했다. 바인딩 자체가 없거나 턴이 없으면 거부하고 호출 종료·예외 때 기존 문맥으로 복원한다. 등록 진입을 거치지 않은 내부 본문 호출은 hejo 준비 증명을 얻지 못한다.

영속 단계는 계속 실제 `current_owner_message_in_session`으로 명시 세션의 현재 사용자 행을 찾는다. 학습·진단 기록·업무 authorized를 환경 세션 ID로 대체하거나 준비 증명만으로 승인하지 않는다. [패치 검사](logs/task02/patch-check.json)에서 기존 `current_owner_message`, `current_owner_message_in_session`, 업무 `authorized` 함수의 AST 불변도 확인했다.

## 시험과 실행 증거

8. **시험 소유권·보호 계약:** 기획 소유 수락 기준과 수락 명세는 수정하지 않았다. 후보 하네스는 TASK-01의 '현재는 준비 거부' 단정을 목표 검증으로 복사하지 않았다. T01은 저장 전 세 소비자 성공·저장 전 실제 도구 거부·저장 후 같은 턴의 업무/학습/진단 성공을 각각 assert한다. 저장 후 새 턴의 준비를 호출하여 성공시키는 우회는 없다. T02는 유효 입력과 미저장/과거/요약/다른 세션 행의 준비 성공과 영속 도구 거부를 분리하고, 원문 부재·프로필/방/스레드/메시지 불일치·배경·내부 이벤트·부모·호스트 세션/턴 불일치를 검사한다. 위조된 훅 프롬프트는 인증된 문 원문으로 대체되는지 업무·진단 바인딩의 실제 텍스트를 확인한다.

9. **실제 실행 결과:** 아래 메타데이터의 종료 코드는 실제 하위 프로세스 결과다. 하네스는 Python 3.14.7로 실행했다. 모든 최종 메타데이터의 패치 SHA-256은 `5b5f3a5a1cfb0e7b9a3d440241745932a30f408083e6b1b7ad5d6acc2d7be017`로 일치한다. 후보 하네스 SHA-256은 `8930a027808fc2b96690a088c2154126f634814885ab7efa85510839dfa3737f`다.

| 검증 | 실제 결과·증거 |
|---|---|
| 목표 후보 하네스 | 종료 **0**, PASS **29**, OUT_OF_SCOPE **1**, FAIL/ERROR/NOT_RUN **0**. [명령·해시](logs/task02/candidate-run.json), [사례](logs/task02/candidate-stdout.jsonl). OUT_OF_SCOPE는 기존 T04b 차단이 이번 후보 범위 밖이라는 기록이며 통과·skip으로 판정한 것이 아니다. |
| 기존 회귀 pytest | 종료 **0**, **226 passed**, skip/xfail 없음. [명령·해시](logs/task02/regressions-run.json), [출력](logs/task02/regressions-stdout.log), [실행기·선택 목록](logs/task02/regressions-runner.py). 기존 hejo 원문/세션 증명 시험, location 전체, Slack 저장 전 업무 준비와 기억 문맥의 부모·사장·배경·현재 입력 경계를 포함한다. 저장소 전체 시험 결과는 아니다. |
| 활성 조건 추가 확인 | 종료 **0**, PASS **8**. [명령·해시](logs/task02/boundary-run.json), [사례](logs/task02/boundary-stdout.jsonl). 비허용 모델, 진단 역할 없음, 기억/업무/진단 각각 비활성, 턴 없음, 호스트 바인딩 없음을 실제 소비자로 확인한다. |
| mutation | 종료 **1**, 의도한 음성 시험 **2 FAIL**. [변형](logs/task02/mutation.diff), [실행](logs/task02/mutation-run.json), [출력](logs/task02/mutation-stdout.log). 임시 mutant에서 호스트 세션·턴 검사를 제거하자 두 시험이 모두 실패했다. mutant는 패치에 포함하지 않았다. |
| 패치 적용·컴파일 | dry-run 및 실제 임시 적용 각각 종료 **0**. 변경 7개 파일이 후보 해시와 같고 모두 compile 성공. [증거](logs/task02/patch-check.json). |
| 무변경·과거 증거 보존 | [integrity](logs/task02/integrity.json). worktree status·기준 diff는 비었고 운영 저장소도 깨끗하다. TASK-01 하네스와 관련 원본 해시·본체 해시는 유지한다. 임시 fixture 잔여 0개. |

신규 보고서·패치·로그의 링크·해시·공개 패턴 검사는 [evidence-check](logs/task02/evidence-check.json)를 따른다. 최초 패턴 검사 종료 1의 두 항목은 patch의 diff 접두사와 pytest asyncio 데코레이터가 이메일 정규식에 걸린 오탐으로 직접 확인했다. 초기 기록을 보존하고 이 정확한 diff 문법만 처분했으며 제품 검사기의 규칙·허용 목록은 변경하지 않았다. 금고값 전체 대조나 저장소 전체 개인값 검사는 미실행이다.

실행 형태:

```text
python3 candidate-launch.py <runtime-python> <core> <source-kit> <execution-worktree> <task02-logs>
python3 verification-launch.py <runtime-python> <core> <source-kit> <execution-worktree> <task02-logs> regressions <pytest-library>
python3 boundary-launch.py <runtime-python> <core> <source-kit> <execution-worktree> <task02-logs>
python3 verification-launch.py <runtime-python> <core> <source-kit> <execution-worktree> <task02-logs> mutation
```

실행기는 하위 프로세스 시작 전에 HOME·HERMES_HOME·TMPDIR·XDG 저장 경로를 임시 폴더로 지정하고 자동 설치·운영 플러그인 탐색을 막는다. `-I -B`, Python audit hook, 가짜 문·DB를 사용하며 네트워크·외부 프로세스·허용 범위 밖 파일 읽기/쓰기 차단 probe도 수행했다. 증거 수준은 **2**이며 OS 샌드박스나 수준 3 운영 복구 증거로 보지 않는다. 원본을 운영에 적용한 동작은 없다.

초기 실행기 문제는 `candidate-attempt01/launcher-result.json`에 분리했다. 후보 하위 프로세스는 종료 0이었으나 외부 무변경 검사에 gate 경로를 섞어 외부 실행기가 종료 1이었다. 이를 고친 최종 실행은 둘 다 종료 0이다. 회귀 시험 초기의 pytest 기본 로그 장치 쓰기 차단(종료 3)과 사본의 내부 호환 링크 누락으로 인한 수집 실패(종료 4)는 `regressions-attempt01/`, `regressions-attempt02/`에 보존했다. 임시 로그 파일 지정과 내부 링크 재구성으로 고쳤고 제품 실패로 분류하지 않는다. hejo 외 플랫폼에 새 ID 바인딩이 영향을 주지 않도록 범위를 좁히기 전 증거는 `pre-narrowing/`에 보존했다. 최종 판정에는 표의 최종 메타데이터를 사용한다.

## 남은 조건과 검토 요청

10. **미검증:** 실제 부모 세션 전체 실행기·모델/게이트웨이 전체 턴·운영 읽기 요청·가이드북 조립·운영 Notion 최상위 핸들러·실제 UI는 실행하지 않았다. 이번 부모 시험은 실제 준비 훅에 부모 ID를 전달하는 수준 2 경계다. T03a/b·T04a는 실제 등록 래퍼·범위 함수와 관측용 핸들러/외부 전송기 경계에서 통과한 결과다. 수준 3와 고위험 독립 검토는 남아 있다.
11. **범위 밖:** T04b 상태·행동 계약, 실제 Notion 선택값 유실 여부는 이번 후보에서 고치거나 확정하지 않았다. 기존 선택 범위는 변경하지 않는다. TASK-03을 별도 인계해야 한다.
12. **검토 요청:** 호스트 콜백의 명시 ID를 신뢰하는 경계, hejo 원문 정규화, 세 소비자의 턴 대조, 기존 영속 증명 불변을 검토해 달라. 이번 결과는 구현 담당의 자체 시험이며 독립 교차 모델 완료 판정이 아니다. 후보 통과를 운영 적용 승인으로 취급하지 않는다. 실제 적용 인계에는 적용 대상과 되돌릴 패치/커밋, 진행 중 턴 확인, 게이트웨이 재시작·복원·연결 검증 절차가 필요하다.
13. **실제 코드 상태:** 실행 worktree `role-workflow/18-4170ef93`, HEAD `0bcf63535df381e491c99af9cbef41179b7cd79f`. 운영 저장소 HEAD `b32048c813aefa72be778eaa7dca51815a9de429`. 실제 위치는 호스트 인계의 지정 경로를 따른다. 제품 원본·운영 사본·본체·hejo 제품 코드는 변경하지 않았다. 이번 산출물은 계획 담당 작업 문서 폴더의 패치·보고·로그뿐이며 커밋·푸시는 하지 않았다.
