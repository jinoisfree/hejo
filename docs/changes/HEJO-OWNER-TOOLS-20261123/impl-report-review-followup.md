# 독립 권고 후속 시험 구현 인계

1. **받은 설계**: [handoff-review-followup](handoff-review-followup.md), [독립 검토 처분](independent-review-disposition.md). 독립 검토 원본 SHA-256 `f70a7c1fdd19588b997f7427c703206d240ee722ce475ed16856814c9127a6c3`를 직접 대조했다. 고위험 후보의 수준 2 시험 보완 및 지정 소비자 읽기 검토다. hejo 기준 `0bcf63535df381e491c99af9cbef41179b7cd79f`, 수집 저장소 기준 `b32048c813aefa72be778eaa7dca51815a9de429`에서 수행했다.
2. **구현자 판단**: **부분 완료·R3 지적 처분 대기**. R2 시험 diff와 관련 단위 시험은 통과했다. R3의 저장값 보존과 관제 행동 경계는 확인했지만, API 목록에 없는 기존 범위의 명시 오류 기준은 **8개 실패**다. 제품을 고치거나 기준을 완화하지 않았다. 전체 승인·운영 성공을 주장하지 않는다.
3. **구조/변경**: 제품 후보는 TASK-02→TASK-03 그대로다. 그 뒤 적용할 [review-tests.patch](patches/review-tests.patch)는 `tests/test_hejo_session_proof.py`의 단정 4줄만 추가한다. background 준비 거부와 DB 손상 네 경우의 준비 성공을 분리하며 기존 영속 증명 없음·학습 거부·저장 규칙 없음 단정을 모두 유지한다. 제품 9개 파일과 기존 두 시험 후보 중 다른 한 파일은 해시 불변이다. 이 보고서와 [logs/review-followup](logs/review-followup/)만 추가했다.
4. **설계 차이**: 없음. 목록 불일치의 명시 오류는 인계서 기준대로 실패로 남겼다. 정상 일반 connect의 기존 트랜잭션을 설정 진입 불변 시험과 구별했다. 구현자가 수락 기준·처분서·판정서는 바꾸지 않았다.
5. **시험 대역과 수명**: 지정 worktree `.build`에 tracked source 585개를 복사하고 두 후보 및 시험 전용 patch를 순서 적용했다. 실제 discovery/catalog/registry/gate/CLI/app_connect/설정·자격·scope 어댑터를 실행했다. 앱 설치 탐색과 최종 Notion HTTP만 대역이다. SDK 설치·네트워크·운영 홈 접근·외부 프로세스는 Python audit guard로 차단했다. 네이티브 시험은 원본 ConnectionsModel 전체와 프로토콜 모델을 복사해 sandbox-exec에서 실행했다. 실제 창·운영 자격을 쓰지 않았다. 임시 소스·홈·DB·네이티브 실행물은 종료 후 제거했다. 제출 스크립트는 재현 증거이며 제품 설치 대상이 아니다.
6. **변경 성격**: 시험 보완만 포함한다. 새 제품 의미 변경·리팩토링 없음. 새 product mutant는 만들지 않았다. R2의 background와 손상 DB, R3의 미설치·목록 누락·401 응답이 각각 음성 입력이다. 기존 제품 mutation 검증과 전체 41/226/전체 턴 suite는 반복하지 않았다. 아래 R2의 41건은 **두 관련 단위 시험 파일의 합계**이며 과거 결합 하네스 PASS 41 재실행이 아니다.

## R2 결과

[시험 patch](patches/review-tests.patch)의 SHA-256은 `55abf9b361f910d0dd9ee00a09ed7d081f2722659ae176ad27a2367c2cbc4b7b`다. 두 후보 뒤 dry-run/적용은 각각 종료 0이다. [원본·후보·시험 해시](logs/review-followup/candidate-hashes.json)를 남겼다.

`test_hejo_session_proof.py`와 `test_owner_provenance_hejo.py`만 실행해 **41 passed, 종료 0**이다. background는 준비 거부, other-session/wrong-role/missing-message/summary는 준비 성공과 영속 거부를 함께 검증한다. 기존 원문 인증·프로필/방/스레드/메시지 대조·학습 거부 회귀도 유지한다. 시험을 삭제하거나 skip/xfail로 바꾸지 않았다.

## R3 결과와 미충족 반례

두 가짜 프로필 × 설치/미설치 × 유효·빈·API 목록 누락·자격 실패 × 설정/일반 connect = 32개, 기존 journal 재개 4개로 **36개 사례**를 실행했다. **28개 통과·8개 실패**, 별도 격리 probe 1개 통과로 stdout 합계는 **PASS 29·FAIL 8·OBSERVED 36**, 하위 종료 **1**이다. [집계 및 반례](logs/review-followup/r3-summary.json), [원 관측](logs/review-followup/r3-stdout.log)을 확인할 수 있다.

| 경계 | 결과 |
|---|---|
| 관제 connected 행 | 실제 gate 문서가 평상시 `설정 바꾸기`, 기존 choosing journal에서는 `이어서 하기`를 표시한다. 원본 네이티브 모델 8개 사례가 실제 primary 행동을 실행했다. 설정 primary는 상세만 열고 일반 connect를 전송하지 않는다. `change(values)`는 명시적 change만 보낸다. resume primary는 change 없이 기존 연결 흐름을 재개한다. 선택 제출은 하지 않았다. 네이티브 컴파일·실행 각각 0, 보호 저장 파일 252개 바이트 불변이다. |
| 유효한 기존 범위의 설정 진입 | 기존 토큰으로 users/me 및 search만 읽고 CHOOSE_SCOPE를 반환한다. 기존 선택을 표시하며 committed=false, journal 생성·config 변경·보호 파일 변경 없음. |
| 유효한 기존 범위의 일반 connect | 현재 토큰과 기존 선택을 재사용한다. **committed=true, journal 생성, config 및 vault 바이트 변경**, RESTART_REQUIRED/gateway_restart를 명시한다. fixture에 기존 장착 manifest가 없어 기존 manifest 조립이 필요한 상태다. 기존 grant·범위 의미·토큰 바이트·다른 프로필 값은 보존한다. 이것은 허용된 기존 연결 트랜잭션이며 범위 초기화가 아니다. 실제 restart 호출은 하지 않는다. |
| 빈 범위 | 설정·일반 connect·resume 모두 선택 목록만 반환하고 selected=[], committed=false다. 자동 선택·저장이나 새 journal 생성은 없으며 resume의 기존 journal도 바이트 불변이다. |
| 자격 확인 실패 | 동일 프로필의 기존 가짜 토큰을 사용한 users/me가 401을 반환하면 TOKEN_INVALID/secret_set이다. search 호출·commit·journal 생성·보호 파일 변경 없음. |
| API 목록에서 누락된 기존 범위 | **실패 8개**. 두 프로필·설치 유무·설정/일반 connect 모두 CHOOSE_SCOPE/choose_scope와 selected=[]를 반환한다. SCOPE_INVALID나 input_error가 없어 기존 선택 누락을 명시하지 않는다. committed=false, journal·config·토큰·범위·grant·다른 프로필 값은 보존한다. |

모든 36개 관측에서 토큰·범위·grant·다른 프로필 저장값은 유지됐다. 실제 HTTP는 전송하지 않았고 대역 요청은 같은 프로필의 users/me와 search에만 한정됐다. 정상 일반 connect의 설정 조립과 journal 갱신을 “전 파일 무변경”으로 잘못 보고하지 않았다. 실제 창 실행이나 실제 운영 직원 설정의 동작으로 확대하지 않는다.

**반례와 원인**: 기존 scope가 `f` 32개로 된 가짜 페이지 ID이고 API search가 다른 두 페이지를 반환하도록 구성한다. `app_setup.Adapters.scopes` → `app_connect.selected_options`는 complete=false를 계산한다. `app_connect.run`은 scope 매핑이 완전하지 않으면 scopes=None을 유지하고, 이후 `if not scopes`에서 일반 CHOOSE_SCOPE를 반환한다. change=values도 같은 일반 선택 응답이다. 기존 설치 대조군도 동일하므로 TASK-03의 미설치 원격 분기에만 생긴 문제로 판단하지 않는다. **실제 선택값 유실을 재현한 것은 아니다**.

**최소 보완 제안(미적용)**: 별도 계획으로 app_connect의 scope preflight에서 비어 있지 않은 기존 선택과 API 선택지의 불일치를 식별하고, 기존 저장값을 그대로 둔 채 SCOPE_INVALID 및 사용자에게 보이는 불일치 설명을 반환한다. 설정 진입·일반 connect 둘 다 처분 대상이다. 자동 대체·선택·범위 확대는 하지 않는다. 이 제품 변경은 이번 허용 범위가 아니므로 작성하지 않았다.

## 지정 소비자 읽기 검토

7. [read-review.json](logs/review-followup/read-review.json)에 소스·패치·최신 인계 문서 해시와 판단을 기록했다. 이 두 항목은 **수준 1 읽기 검토**이며 새 런타임 시험으로 보고하지 않는다.

- **diagnosis 비hejo**: TASK-02는 `_pre_owner` 호출에 turn_id 키워드만 더한다. 해당 값은 hejo 준비 분기만 사용한다. 비hejo의 기존 owners·DB 세션 source/chat type·human_context·Slack 원문 대조는 그대로다. 플러그인 wrapper도 비hejo에서는 user_message를 교체하지 않고 기존 본문에 위임한다. 진단 요청/조직개편안의 서명 검증과 부모 차단은 바뀌지 않았다. 새 영향·구체 위험 반례는 확인하지 못했다.
- **app_receipts.begin의 원문 입력**: 함수는 session_id·turn_id만 명시적으로 받고 user_message는 `**_`로 무시한다. 저장하는 것은 시각과 app_tools.conversation의 플랫폼·scope·방·스레드·사용자 ID다. owner_chat도 입력 문장이 아닌 세션 환경과 배경 조건을 확인한다. 새 bound_hook_ids는 approval ContextVar만 바꾸며 이 소비자는 세션 환경을 읽는다. ended/output 역시 요청 원문을 소비하지 않는다. 원문 교체에 따른 새 권한/영수증 영향은 소스에서 확인하지 못했다.

## 실행 기록과 보존

8. 실제 명령은 로컬 경로를 CLI 인자로 전달했다. 아래 자리표시자는 공개 산출물의 경로 익명화다.

| 명령 | 실제 결과 | 로그 |
|---|---|---|
| `python3 -B followup-launch.py <runtime> <core> <source-kit> <worktree> <documents> <pytest-library>` | 최종 외부 **1**: R2 하위 0, R3 하위 1, 네이티브 컴파일/실행 0/0. R3 오류를 통과로 처리하지 않음 | [R2](logs/review-followup/r2-run.json), [R3](logs/review-followup/r3-run.json), [native](logs/review-followup/native-run.json) |
| 원본/후보·제품 hash 및 Git 상태 대조 | 원본 585개·core 20개·기존 두 패치 불변, 제품 9개 후보 해시 불변. 두 저장소 clean/기준 HEAD 유지, 임시 fixture 0 | [source-integrity](logs/review-followup/source-integrity.json), [git-integrity](logs/review-followup/git-integrity.json) |
| `python3 -B check-evidence.py <documents> <worktree>` | 최종 종료 **0**, 제출물 **42개** compile·링크·개인값 패턴 오류 0, scan_private 종료 0, 기존 증거 **179개** 해시 불변. logs/review-followup/evidence-check.json에 기록 | [증거 폴더](logs/review-followup/) |

[attempt01](logs/review-followup/attempt01/run.json)은 patch anchor가 두 번 나타나는 것을 예상하지 못해 외부 종료 1, 하위 시험 미실행이다. [attempt02](logs/review-followup/attempt02/)는 pytest 자동 탐색을 차단한 상태에서 asyncio 플러그인 명시를 빠뜨려 R2 29 failed/12 passed, 종료 1이었다. R3의 최소 choosing journal에 undo 입력 범위가 없어 재개 4개가 UNSAFE_PATH로 거부됐고, 나머지 실패 4개는 일반 connect의 목록 불일치였다. 이때 설정 경로에도 같은 명시 오류 요구를 적용하지 못했던 하네스를 인계서대로 보완해 최종에는 설정·일반 connect 모두 검사했다. native는 재개 사례가 수집되지 않아 4개 실행 후 8개 단정에서 -5로 종료했다(컴파일 0, 외부 1). 최종에는 asyncio 플러그인을 명시하고 유효한 기존 journal fixture를 구성해 보완했다. 제품 및 정상·보존 단정은 바꾸지 않았고, 실제 목록 불일치 실패를 유지했다. 초기 소스·로그·메타데이터는 보존했다.

9. **남은 범위/인계**: R3 명시 오류 미충족의 처분과 제품 보완 필요 여부를 기획 담당이 결정해야 한다. 제품 변경을 계획하면 해당 범위 독립 재검토가 필요하다. 기존 독립 검토를 이번 실패 해소로 확대하지 않는다. 운영 원본·비밀 파일·실제 Notion·운영 조립·재시작·sync·실환경 사용자 읽기·커밋·푸시는 미실행이다. 세 세션 종료 확인과 통합 릴리즈는 총괄이 맡으며 이번 시험 결과로 승인하지 않는다.
10. **검토 대상**: 실행 브랜치 `role-workflow/18-4170ef93`, HEAD `0bcf63535df381e491c99af9cbef41179b7cd79f`. 운영 수집 저장소 main HEAD `b32048c813aefa72be778eaa7dca51815a9de429`. 제품·운영 변경 없음. TASK-02 patch SHA-256 `5b5f3a5a1cfb0e7b9a3d440241745932a30f408083e6b1b7ad5d6acc2d7be017`, TASK-03 `92acae77372fd74d5cf0022c21e049b36e51e6938c6e623b9e755e77159a5585` 유지. 새 푸시 대상 없음.
