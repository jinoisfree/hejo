# HEJO-OWNER-TOOLS 결합 후보 독립 검토

- 날짜: 2026-11-23. 요청: 릴리즈 총괄(작업 4170ef93)이 15번 대화에 배정.
- 검토자: Claude Opus 5.5(`claude-opus-5-5`), HEJO-TELEGRAM 계획·검증 대화. 읽기 전용(비밀 파일·금고 미열람, 운영 변경·재시작·커밋·푸시 없음).
- 독립성: 이 후보의 기획·설계·구현·시험에 참여하지 않았다. 이 검토 전에는 작업 트리 상태 목록에서 파일 이름만 보았다. 설계·구현 담당의 모델은 문서에 적혀 있지 않아 직접 확인하지 못했다. 총괄 판정(V-05)은 이 대화를 다른 모델의 검토자로 지정했다.
- 대상: `patches/task02-teamkit.patch` SHA-256 `5b5f3a5a1cfb0e7b9a3d440241745932a30f408083e6b1b7ad5d6acc2d7be017`, `patches/task03-teamkit.patch` SHA-256 `92acae77372fd74d5cf0022c21e049b36e51e6938c6e623b9e755e77159a5585`(둘 다 직접 계산해 일치). 기준 hejo `0bcf635`, 운영 저장소 `b32048c`. 패치가 고치는 운영 저장소 team-kit 원본(`hermes/plugin-store/team-kit`)을 함께 읽었다.
- 읽은 것: spec.md, design.md, handoff-task02·03·04b.md, deployment-plan.md(적용·복원·진행 중 턴), impl-report-task04b.md, 두 패치 전문. 원본: `hermes_owner_chat.py`(authenticated_owner·current_owner_message), `hermes_governance/owner_context.py`(bound_hook_ids), `work_runtime.py`(context·authorized), `request_source.py`(text), `memory_live.py`, `app_connect.py`(run), `app_registry.py`(grants), `app_catalog.json`(notion.id), 시험 `test_hejo_session_proof.py`. hejo 문 `gate/adapter.py`(owner_message·사장 글 이벤트 본문), `gate/context.py`(with_context).

## 판정

**통과(차단 지적 없음), 권고 3건.** 설계 목표(준비 증명과 영속 증명의 분리, 도구 단계의 엄격한 대조 유지, 기존 선택 범위 보존, 원격 앱의 설정 접근 분리)와 패치가 맞다. 운영 적용 승인이 아니다.

## 확인한 점(근거)

1. **인증 준비 / 영속 증명 분리.** 준비 단계는 `current_owner_message_for_preparation` → `current_owner_message(env)`로 현재 hejo 입력을 공개 어댑터(`owner_message`)에서 다시 읽고, 세션 환경의 PROFILE·CHAT_ID·THREAD_ID·MESSAGE_ID와 이벤트를 모두 대조한다(`hermes_owner_chat.py:27-64`). DB 행은 요구하지 않는다. 도구 단계 `work_runtime.authorized`(`:340-352`)는 그대로 DB 사용자 행·바인딩 소유자·요청 원문·세션 일치를 요구한다. 위조 프롬프트(`user_message`)는 준비 증명에 쓰이지 않는다.
2. **요청 원문 일치(정상 요청 재거부 위험 검토).** hejo 단체방 글의 이벤트 본문은 문이 방 대화 맥락을 붙인 글이다(`gate/adapter.py:752-754`, `gate/context.py:40-41`). 반면 `owner_message`는 원래 사장 글만 준다(`gate/adapter.py:547-566`). 바인딩 요청이 원문, DB 행이 맥락 포함 글이면 정상 요청이 도구 단계에서 거부될 수 있어 확인했다. `request_source.text`는 hejo에서 인자와 상관없이 항상 현재 입력 원문을 돌려주므로(`request_source.py:44-51`) 바인딩 쪽과 `authorized` 쪽이 같은 값을 비교한다. 위험 없음.
3. **배경·부모.** `authenticated_owner`가 cron·single query·kanban·background review를 막고(`hermes_owner_chat.py:10-24`), 세 소비자가 `parent_session_id`를 계속 검사한다(memory_live.context, work_runtime.context `:285`, diagnosis_runtime). TASK-04b 전체 턴의 배경·자식 사례가 세 준비 모두 비어 있음을 관측했다.
4. **세션·턴.** 지난 턴·다른 세션의 바인딩 재사용은 실제 전체 턴에서 도구 단계 `session bound`·`message bound`로 거부됐다(impl-report-task04b 8번 표). 같은 세션의 기억 문맥 비어 있음은 기존 중복 억제라는 설명이 맞다.
5. **catalog 기본 거부.** `remote_app`은 `local_install_required`가 명시적으로 `false`일 때만 돌려준다(기본 설치 필수). 현재 catalog에서 그 값을 가진 항목은 패치가 추가하는 `notion.id` 하나다. 덮어쓸 키(`name`·`bundle_id`·`has_sdef`)와 충돌하는 catalog 항목은 0이다(직접 확인).
6. **grant·프로필 격리.** `app_connect.run`의 새 분기는 그 프로필의 기존 grant가 있을 때만 원격 앱을 채운다(`registry.grants(root,profile)`). discovery의 설정 값은 같은 프로필의 `registry.values(root,profile)`만 합친다. 별도 허용표·직원 예외 없음.
7. **설정 불변.** 선택값이 없으면 `쓸 곳: 선택 필요`만 표시하고 자동 선택·저장하지 않는다. `change` 경로는 기존처럼 grant와 설정 단계 소속을 다시 검사한다(`app_connect.py:546-549`).
8. **증거 수준.** 수준 2(격리 대역 통합 + 실제 본체 전체 턴 순서)로 정직하게 표기돼 있고, 운영 복구(수준 3)를 주장하지 않는다. 초기 실패 시도를 보존했다.
9. **적용·복원 준비.** 11개 파일만 archive·복원, 금고·명부·대화 미포함, dry-run 뒤 순서 적용, 진행 중 턴 읽기 확인(`running_turns`, lease 미변경), 관제의 기존 재시작 경로 사용, 실패 시 코드만 복원 — 타당하다. 공유 재시작은 총괄이 묶어야 한다(아래 미검증 범위).

## 권고

- **R1(설명·방어 강화).** `_pre_llm_call`이 `bound_hook_ids(session_id, turn_id)`로 묶은 값을 `current_owner_message_for_preparation`이 같은 값과 비교한다. 훅 경로에서는 이 비교가 자기 자신과의 비교라 "호스트 ID 결속"의 실제 효과는 "준비 훅 안에서, 턴 ID가 있을 때만"이다. 진짜 결속은 2번의 입력·세션 환경 대조와 도구 단계 검사다. 문서(docstring·design)의 표현을 그에 맞게 고치거나, 독립 값(예: 세션 환경 `HERMES_SESSION_ID`)과 `session_id`를 추가 대조하는 것을 권한다. 현재 안전성에는 영향 없음.
- **R2(시험 보존).** `test_foreign_or_missing_user_row_and_background_do_not_prove_a_tool_turn`에서 `assert not M._pre_owner(...)`를 모든 경우에 대해 지웠다. DB 손상 4종에서는 준비가 이제 성공하는 것이 맞지만, `background`에서는 여전히 거짓이어야 한다. 그 경우만 음성 단정을 되살리고 DB 손상 4종은 "준비 성공 + 도구 거부"로 명시하길 권한다(전체 턴 증거는 있으나 단위 회귀 보호가 줄었다).
- **R3(확인 요청).** 원격 앱의 grant가 있으면 `connect` 동작이 설치 앱과 같은 연결 흐름을 탄다. 설정 진입·취소의 불변은 시험됐지만, 이미 연결된 Notion에서 설정이 아닌 일반 `connect`를 눌렀을 때 기존 토큰·선택을 다시 요구하거나 초기화하지 않는지는 이번에 읽은 증거로 확인하지 못했다. 관제가 이 경우 `connect`를 노출하는지와 결과를 확인하길 권한다.

## 미검증 범위

- 실제 운영 직원 조립·선택값, Notion 실제 선택값 유무·유실 원인, 실제 관제 창·사장 읽기 재시도(수준 3), 운영 적용·재시작·복원 실행. 시험·하네스는 다시 실행하지 않았다(로그·소스 대조만).
- `diagnosis_runtime.py`의 hejo 아닌 분기와 `app_receipts.begin`이 바뀐 `user_message`(원문)를 받는 효과는 소스 전체를 읽지 않았다. 원문이 맥락 포함 글보다 짧아질 뿐 권한 영향은 없다고 판단하나 확인은 안 했다.
- 같은 날 HEJO-TELEGRAM이 공유 게이트웨이를 01:16 KST에 재시작했고 공용 RELEASE는 `0bcf635`다. 이 후보의 적용 재시작은 총괄이 다른 작업과 묶어 한 번으로 계획해야 한다.
