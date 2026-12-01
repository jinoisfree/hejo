## 검증 판정: HEJO-QUEUED-PROOF-20261201 / TASK-01 (1회차)

1. **판정: 부분 완료.** TASK-01 후보는 설계와 수락 기준(증거 수준 2)을 충족한다. 다만 후보가 아직 커밋되지 않았고, TASK-02(서버 적용, 수준 3)와 사장 관측(AC-10·11, 수준 4)이 남았다.

2. **검증 조건:** 교차 모델(계획·검증 = Claude, 구현 = codex/gpt-6.2-sol). 같은 대화에서 설계와 검토를 함께 했으므로, 설계 적합성은 3항에서 따로 판정했다. 검토 대상은 운영 저장소 worktree `../.worktrees/hermes-hejo-jino-queued-proof-20261201`(HEAD `666c1c62`)의 미커밋 후보 11파일이다. 후보 패치 `.build/queued-proof/candidate/candidate.patch`(sha256 `dc711cbc…`, 새 시험 파일 포함)와 작업 트리 diff는 같은 내용이다.

3. **설계 적합성(4.2):**
   - 대기 턴 실패(REQ-QP-01): 원인은 Hermes가 대기 턴에서 클래스 훅만 확인하기 때문이다. 이를 기준 커밋에서 AT-QP-00·01로 재현했다(`cause.log`). 글 id 등록부는 훅 호출 여부와 상관없이 세션 환경의 글 id로 묶음을 찾으므로 원인을 직접 없앤다.
   - 권한 경계: 기존 검사(event·source·환경 일치, 문 원본, `state.db` 행)를 그대로 지나므로 약해지지 않는다.
   - 첫 턴 실패: 실제 기본 어댑터와 Runner의 바쁜 처리 경로(queue·steer)에서도 재현되지 않았다([미재현], spec 3.4의 세 번째 갈래). 실패 이유 로그(AC-08)와 사장 관측(AC-10)으로 남은 위험을 잡는다는 설계 판단을 유지한다.
   - REQ-QP-05: hejo 사장 판정을 `learning.report_review_denial` 하나로 합쳤다. 기존 `report_review.find`의 결과와 문구는 보존된다(`'platform'` 이유를 따로 돌려줌).
   - 판정: 설계가 요구와 수락 기준을 충족한다.

4. **직접 확인한 것:**
   - diff를 읽었다.
     - `hermes_reply/plugin.py`: `_HEJO_TURN`과 인스턴스 훅 감싸개를 지웠다. 등록부는 크기 256이고 잠금 안에서 메모리 연산만 한다. 등록 조건은 사장·internal 아님·글 id 있음·hejo이며, 기본 처리기를 부르기 전에 등록한다.
     - `hermes_owner_chat.py`: `current_owner_turn`·`current_owner_turn_in_session`은 묶음과 원본을 함께 돌려준다. 이유 코드는 spec 목록과 같다. 빈 `CHAT_ID`는 `authenticated_owner`에서 먼저 걸러져 로그를 남기지 않는다.
     - `files.py`·`report_status.py`·`answered_employee_message`: 확인한 묶음만 쓰고 다시 찾지 않는다.
     - `report_status`에서 지운 개별 검사(internal·cron·환경 일치)는 `authenticated_owner`와 `_verified_turn`이 모두 덮는다.
   - `grep`으로 `current_hejo_turn`이 `plugin.py`(정의)와 `hermes_owner_chat.py`에만 있고 `_HEJO_TURN`은 0개임을 확인했다(AT-QP-06·07b).
   - 시험을 직접 실행했다(후보 worktree, 임시 `HERMES_HOME`).
     - `zsh .build/queued-proof/pytest-run -q test_hejo_queued_proof.py test_owner_provenance_hejo.py test_hejo_session_proof.py test_review55_hejo.py test_report_review.py test_hejo_work_wait.py`: 종료 0, 175 통과, 1 건너뜀.
     - 건너뛴 것은 `test_review55_hejo.py`다(`gate.tests.support` 없음). `QP_HEJO_SOURCE=<hejo 저장소>`로 다시 돌려 5개 통과를 확인했다.
     - 수락 시험 파일은 53개 모두 통과했다.
   - 기존 시험 변경은 `_HEJO_TURN.set` 고정값을 등록부 고정값으로 바꾼 것과, `test_hejo_work_wait`에서 나중 글을 따로 등록하게 한 것뿐이다. 기대값(assert)은 바뀌지 않았다(diff를 직접 확인).
   - 증거 수준 2 도달. 변이 시험(`mutation.log`)은 구현 담당 기록을 읽어 확인했다.
   - 전체 시험 비교(`suite-comparison.log`): 기준 5,750 통과 / 후보 5,803 통과. 실패 2개는 양쪽에서 같은 노드다. 원인은 실제 홈의 `~/.hermes/profiles/.deleted/SOUL.md`가 `test_live_soul.py`의 활성 프로필 목록(`profiles/*` 중 `SOUL.md`가 있는 것)에 들어가는 것으로, 직접 확인했다. 이 변경과 무관하다.
   - 서버 실행 원본 10파일은 기준 커밋과 sha256이 아직 같고, 운영 저장소 main도 `666c1c62` 그대로다(2026-12-01 확인). TASK-02 사전 조건을 충족한다.

5. **지적:**
   - V-1(비차단, 구현): 후보가 미커밋이다. handoff 9항 TASK-01 (5)는 worktree 브랜치에 `git commit --only`를 요구한다. 보류 이유로 든 "시험 실패 상태 커밋 금지" 규칙은 운영 저장소 `AGENTS.md`에서 찾지 못했다(찾은 것은 `./sync` 토큰 경고 때 커밋 금지뿐). 실패 2개는 기준과 같은 환경 요인 실패이므로 커밋을 막지 않는다. 처리: 다음 지시에서 커밋한다.
   - 기술 부채(기록만): (가) `test_live_soul.py`가 실제 홈의 `.deleted` 보관 폴더를 활성 프로필로 센다. (나) `test_learning_live.py::test_enabled_homes_match_launchd_arguments`가 실제 환경 파일을 읽는다. 둘 다 기존 문제이고 이번 범위 밖이다.
   - 차단 지적 없음.

6. **기획설계로 넘긴 것:** 없음. 계획 검증 권고 QP-06(AT-QP-04c 문구)은 현재 명세에 반영할 때 정리한다.

7. **미검증 범위와 남은 위험:**
   - 서버 실제 게이트웨이 적용·재시작(TASK-02, 수준 3).
   - 버튼 두 번 연속 누름(AC-10)과 다른 직원 학습 보고의 "학습 N번 승인"(AC-11) 사장 관측(수준 4).
   - 첫 턴 실패([미재현]): 다시 나면 `hejo_owner_proof_failed reason=…` 줄로 원인 자리를 잡는다.

8. **원인 분류와 완료까지 남은 조건:**
   - 미커밋은 구현 단계의 처리 판단 문제다. 코드 결함은 아니다.
   - 남은 조건: (1) 후보 커밋, (2) TASK-02 서버 적용·AT-QP-20, (3) 운영 저장소 main `./sync`·`./airport-check`·커밋, (4) 사장 관측 AT-QP-21·21b, (5) 푸시 승인.

9. **현재 명세 반영 요청:** 완료 판정 뒤에 한다.

---

## 검증 판정: HEJO-QUEUED-PROOF-20261201 / TASK-01 커밋 + TASK-02 사전 확인 (2회차)

1. **판정: 부분 완료.** V-1(미커밋)은 해결됐다. TASK-02는 사전 확인의 유휴 조건에서 멈췄고, 이 멈춤은 설계(spec 4절 ①)대로다.
2. **검증 조건:** 교차 모델. 검토 대상은 운영 worktree 브랜치 `hermes-hejo-jino-queued-proof-20261201`의 커밋 `3ac3086ea1e1f98cdb5162992a5fff3ab47ad3ac`(부모 `666c1c62`)다.
3. **설계 적합성:** 1회차 판정과 같다. 코드는 1회차에 검토한 후보와 같다.
4. **직접 확인한 것:**
   - `git diff 666c1c62 3ac3086e`와 `candidate.patch`의 `index` 줄을 빼고 비교했다. 차이는 파일 순서뿐이고 내용은 같다(새 시험 파일 위치만 다름). 작업 트리는 깨끗하다.
   - `preflight.log`를 확인했다. 실행 원본 10파일 = 기준, 새 시험 파일은 없음, 시작 뒤 300초 초과, `active_agents=1`, 결정 = 멈춤.
   - 11:31 KST에 `gateway_state.json`을 다시 읽었다. `active_agents=1`이었다. 같은 시각 예약 실행(`cron_…_113104`) 턴이 진행 중이었다. 이 예약은 약 8분 간격으로 돌고 한 번에 약 10초 걸린다(11:23:03 시작 → 11:23:13 종료).
5. **지적:** V-1 해결(수락). 새 지적 없음.
6. **원인 분류:** 환경·외부 요인(운영 게이트웨이가 바쁨). 코드·설계 결함은 아니다.
7. **완료까지 남은 조건:** TASK-02를 유휴 창에서 다시 진행, AT-QP-20, 운영 main `./sync`·`./airport-check`·커밋, 사장 관측 AT-QP-21·21b, 푸시 승인.

---

## 검증 판정: HEJO-QUEUED-PROOF-20261201 / TASK-02 서버 적용 (3회차)

1. **판정: 부분 완료.** 서버 적용(증거 수준 3)은 끝났다. 남은 것은 두 가지다. 사장 관측(AC-10·11, 수준 4)과, 운영 저장소 main을 원격과 합쳐 푸시하는 일이다.
2. **검증 조건:** 교차 모델. 검토 대상은 아래 셋이다.
   - 서버 실행 원본(`~/.hermes/plugin-store/team-kit`)
   - 운영 저장소 main `6774aa4255b84edd88443557771ce30222c72735`
   - 후보 커밋 `3ac3086e`
3. **설계 적합성:** 1회차와 같다. 적용 절차는 spec 4절(유휴 확인 2회, 재시작 직전 재확인, 롤백 연습, 보관, 파일별 해시·권한 확인)을 따랐다.
4. **직접 확인한 것:**
   - 바뀐 11파일을 세 곳에서 비교했다. 서버 실행 원본의 sha256 = 커밋 `3ac3086e` = 운영 main `6774aa42`.
   - 운영 main 커밋 `6774aa42`에는 후보 11파일과 `ops-targets.md`만 들어 있다.
   - 게이트웨이: pid 96743, 시작 11:41:41이 교체 시각 11:41:38보다 늦다. `gateway.log` 11:41:56에 "Gateway running with 14 platform(s)". 지금 `active_agents=0`.
   - `deploy.log`: 직원 `errors.log`의 새 team-kit 오류 0줄. `gateway-warning-comparison.log`: 새 경고 2줄은 매 재시작마다 나오는 기존 줄(텔레그램 비활성, 재시작 알림 미전달)이다. 실행 원본 import 성공(AT-QP-20 통과). 롤백 0회.
   - 적용 뒤 모든 직원 로그에 `hejo_owner_proof_failed`·`index is unavailable`·`Reviews require the owner` 줄이 없다(12시 이후 기준, 아직 해당 요청 없음).
5. **지적:**
   - V-2(차단, 환경·외부 요인 — 사용자 결정 필요): 운영 저장소 main과 `origin/main`이 갈라져 있다(공통 조상 `be0cdd06`, 로컬 전용 4개, 원격 전용 10개).
     - 원격 전용 커밋은 다른 작업(에이전트 관리·가이드북·버튼 정책 등)의 것이다. 그중 `3fe077c8`이 같은 파일 두 개를 고쳤다(`hermes_reply/plugin.py`의 `prepare`·`clicked`, `test_owner_provenance_hejo.py`의 새 시험).
     - 고친 줄은 이번 변경과 다른 자리이고, 그 변경은 서버에 설치돼 있지 않다(적용 전 서버 원본 = `666c1c62` 판).
     - 이 상태로는 푸시할 수 없다. 합친 뒤에는 운영 저장소 미러가 서버 원본과 달라지므로, 새벽 `./sync`가 다른 작업의 변경을 되돌리는 커밋을 만들 수 있다. 다른 작업의 의도와 설치 순서가 걸린 결정이다.
6. **기술 부채:** 1회차 기록과 같다.
7. **미검증 범위:** 사장 관측 AT-QP-21(버튼 두 개 연속 누름)·AT-QP-21b(다른 직원의 "학습 N번 승인"), 첫 턴 실패의 재발 여부.
8. **완료까지 남은 조건:**
   - (1) V-2 결정과 통합: `origin/main` 합치기 → 충돌 정리 → 전체 시험 → 재검증.
   - (2) 사장 관측.
   - (3) 푸시 승인.
   - (4) 판정 뒤 0700 백업 정리(`.build/queued-proof/task02/backup`).
   - (5) 현재 명세 반영.

### V-2 결정 (2026-12-01, 사장: 선택 1 "지금 합치기")
- 계획 담당이 확인한 것: `origin/main`에만 있는 다른 작업의 변경 중 서버에 설치되지 않은 파일이 27개다(`hermes_reply/plugin.py`·`button_policy.py`·`delivery.py`·`project_*`·`approval.py`·`owner_context.py`·시험·스킬 문서 등, 목록은 운영 저장소 `ops-targets.md`). 운영 저장소 `./sync --commit`은 서버 파일을 미러로 모은 뒤 main을 푸시하고, 원격과 갈라져 있으면 푸시하지 않고 멈춘다(`sync` 210~224행).
- 되돌림 방지 조치: 합친 커밋은 운영 저장소 worktree의 새 브랜치에서만 만들고, 푸시 승인으로 `origin/main`에만 올린다. **운영 저장소 로컬 main 체크아웃은 옮기지 않는다.** 이렇게 하면 새벽 자동 기록은 지금처럼 갈라진 상태로 남아 푸시하지 않고 멈춘다. 서버에 없는 27개 파일을 서버 상태로 되돌리는 커밋이 원격에 올라가지 않는다. 로컬 main과 서버 설치를 맞추는 일은 그 변경을 낸 작업이 설치할 때 한다(`ops-targets.md`에 기록).
- 구현 담당 지시: `origin/main`을 합치는 merge 커밋 → 충돌 정리(두 쪽 의도 모두 유지) → 전체 시험(합친 결과의 실패 노드 ⊆ `origin/main` 단독의 실패 노드) → 계획 담당 재검증 → 푸시 승인.

---

## 검증 판정: HEJO-QUEUED-PROOF-20261201 / 원격 통합 (4회차)

1. **판정: 부분 완료.** 통합 자체는 맞게 됐다. 다만 원격에서 들어온 새 소비처 하나가 AC-07 계약을 어긴다(V-3).
2. **검증 조건:** 교차 모델. 검토 대상은 운영 worktree 브랜치 `hermes-hejo-jino-queued-proof-merge-20261201`의 `1c17f6d40226c783779d2b16b9b97fca62e39eae`다(병합 `bc8337fc` = 부모 `6774aa42`·`90e7c178`, 후속 `f8a48a08`·`1c17f6d4`).
3. **설계 적합성:** 통합본 `hermes_reply/plugin.py`에 이번 등록부(517행)와 원격 버튼 정책(`prepare` 397행 `hejo_guard`, `clicked` 494행 `defer_decision`)이 함께 있다. 학습 검토 판정 호출 4곳도 유지된다. 그러나 원격에서 새로 들어온 `project_referral.hejo_propose`가 사장 확인(`current_owner_message_in_session`) 뒤 `current_hejo_turn()`을 다시 부른다. 계획 검증 QP-01로 막은 "확인 뒤 재조회" 방식이 통합으로 다시 들어온 것이다.
4. **직접 확인한 것:**
   - 작업 트리가 깨끗하다. `origin/main` = `90e7c178`(ls-remote). `90e7c178`과 `6774aa42`가 모두 `1c17f6d4`의 조상이므로 origin 위 fast-forward로 올라간다.
   - 운영 로컬 main은 `6774aa42` 그대로다(지시대로).
   - `f8a48a08`은 `test_project_hejo_referral.py`의 `_HEJO_TURN` 고정값을 등록부 고정값으로 바꾼 것뿐이다(diff를 직접 확인). 저장소에 `_HEJO_TURN` 참조는 0개다.
   - `QP_HEJO_SOURCE=guide-buttons-public`(원격 시험이 요구하는 문 소스)로 수락 시험과 관련 9개 시험 파일(queued_proof·owner_provenance_hejo·project_hejo_referral·reply_hejo·guide_buttons_policy·hejo_session_proof·review55_hejo·report_review·hejo_work_wait)을 돌렸다. 종료 0, 218 통과.
     - hejo 저장소 문 소스로는 `test_project_hejo_referral.py`의 수집이 실패한다(원격 시험의 요구 사항).
   - `suite-comparison.log`: origin 단독과 통합본의 실패 노드가 같은 29개이고 통과 수는 +53이다. 이 29개는 원격 쪽에 이미 있던 실패다(기준 `666c1c62`에서는 2개).
   - `grep current_hejo_turn lib`: `hermes_owner_chat.py`·`plugin.py`(정의) 말고 `project_referral.py` 328·330행이 있다.
5. **지적:**
   - V-3(차단, 구현 — 통합 중 계약 위반): `lib/hermes_team_services/project_referral.py` `hejo_propose`(328~334행)가 `current_owner_message_in_session` 뒤 `live = current_hejo_turn()`으로 묶음을 다시 찾는다. 이는 AC-07과 AT-QP-07b(확인 뒤 재조회 금지, `current_hejo_turn`은 `hermes_owner_chat` 안에서만 호출)를 어긴다. 등록부 방식에서는 그 사이 축출·같은 열쇠 교체가 일어나면 확인한 글과 다른 묶음으로 인계가 나갈 수 있다. 수정: `current_owner_turn_in_session`의 결과 `((gate, event, loop, msg), row_id)`를 그대로 쓴다. 기존 `project_continuation`·답글·첨부 거부 조건과 오류 문구는 유지한다.
   - 기술 부채(기록만): `origin/main` 단독에 이미 있는 실패 29개는 원격 변경을 낸 작업의 몫이다. 이번 통합이 새로 만든 실패는 0개다.
6. **완료까지 남은 조건:** V-3 수정·재검증 → 푸시 승인(운영 저장소 origin main ← 통합 브랜치 최종 커밋) → 사장 관측 AT-QP-21·21b → 완료 판정·현재 명세 반영·0700 백업 정리.

---

## 검증 판정: HEJO-QUEUED-PROOF-20261201 / V-3 수정 (5회차)

1. **판정: 부분 완료.** 코드·통합·서버 적용은 완료 조건을 충족한다. 남은 것은 푸시 승인과 사장 관측(AC-10·11, 증거 수준 4)이다.
2. **검증 조건:** 교차 모델. 검토 대상은 운영 worktree 브랜치 `hermes-hejo-jino-queued-proof-merge-20261201`의 `28e8894c1a5a418c0ce4824753313c9d31e253a8`다.
3. **설계 적합성:** `project_referral.hejo_propose`가 `current_owner_turn_in_session`의 묶음 `(gate, event, loop, msg)`만 쓴다. 재조회가 사라졌다. 거부 조건(인증 없음·`project_continuation`·답글·첨부)과 문구는 그대로다. AC-07을 충족한다.
4. **직접 확인한 것:**
   - `git show 28e8894c` diff. `grep current_hejo_turn lib`는 `plugin.py` 정의와 `hermes_owner_chat.py`만 나온다(AT-QP-07b).
   - 시험: `QP_HEJO_SOURCE=guide-buttons-public`으로 관련 9파일을 돌렸다. 종료 0, 220 통과(새 경합 시험 2개 포함).
   - `v3/suite-comparison.log`: origin 단독과 같은 실패 29개, 통과 5799.
   - 계보: `git ls-remote origin refs/heads/main` = `90e7c178`이고 `28e8894c`의 조상이다(fast-forward). 운영 로컬 main은 `6774aa42` 그대로다.
   - 서버 실행 원본과 `28e8894c`를 비교했다. 이번 11파일 중 `hermes_reply/plugin.py`·`test_owner_provenance_hejo.py`만 다르다. 이 차이는 원격의 미설치 변경(버튼 정책, 새 시험)이 합쳐진 탓이고 ops-targets에 기록했다. 이번 작업의 변경은 서버에 그대로 적용돼 있다.
5. **지적:** V-3 해결(수락). 미해결 차단 지적은 없다.
6. **남은 조건:**
   - (1) 푸시 승인: 운영 저장소 origin main ← `28e8894c`. 운영 로컬 main 체크아웃은 옮기지 않는다.
   - (2) 사장 관측 AT-QP-21·21b.
   - (3) 완료 판정 뒤 현재 명세 반영과 0700 백업 정리.
