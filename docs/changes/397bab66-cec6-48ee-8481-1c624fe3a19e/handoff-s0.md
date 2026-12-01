[설계 인계: HEJO-ROOM-SERVER-LINE S0 / 서버 쪽 차이 목록과 시험 기준선] · 5판(계획 검증 R1~R15 반영, [plan-review.md](plan-review.md))

0. 기준
   - 공개 기준: `github/main` = `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`
   - 서버 설치 기준: `73f31ef5c9382ef3498767f92cecf248656fd412`(서버 `RELEASE`)
   - 서버 쪽 후보:
     - 미설치 운영 문 `a609eb33592bc763bddc50d1b764f39b7ad8c4ff`(`guide-buttons-ops`, 73f31ef 위 2커밋)
     - 에이전트 관리 운영 호환 패치 4종 `pr12-{ops-deployed,ops-local,public-main,public}.patch`(SHA-256은 `docs/changes/HEJO-AGENT-MANAGEMENT-20261129/impl-report.md` "PR-6·12" 표)
   - 개발 줄기 `64a20c7f0c725d756cb93cf9d2613e7c3f9b20ef`(`role-workflow/76-253f3adb`, V-1 `7183225`, GD 대역 수정 `ea3a703`)
   - 설계: [design.md](design.md). 작성 2026-12-02. 사용자 승인: B안(2026-12-02). 운영 모드: 연합개발.
   - 로컬 경로(worktree·릴리스 폴더·venv·패치 위치)는 추적하지 않는 `AGENTS.local.md`의 "HEJO-ROOM-SERVER-LINE S0" 항목에만 있다. 이 문서와 보고서에는 절대 경로를 쓰지 않는다.

1. 공식 문서
   - `docs/ARCHITECTURE.md`(3절 칸 표, 6절)
   - [design.md](design.md)
   - `docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/rw-public-design.md`(C-1~C-12)
   - 같은 폴더 `verdict.md`: V-1 판정의 GD 참조 실패 12건, "시험 시간 제약(사용자 지시 2026-12-01)", U4 판정
   - `docs/changes/HEJO-AGENT-MANAGEMENT-20261129/impl-report.md` "PR-6·12 디스코드 계열"
   - `docs/changes/HEJO-GUIDE-BUTTONS-20261129/verdict.md`

2. 요구와 수락 기준
   REQ-RSL-00: 서버 줄을 공개 tip 위로 다시 세우기 전에, 서버 쪽 후보(설치본·미설치 후보·pr12 패치)가 가진 동작과 시험을 빠짐없이 공개 tip에 대응시키고 처분안을 만든다. 확인할 수 없는 항목은 S1에서 처분할 때까지 원본(브랜치·패치 파일)을 보존한다.

   - **AC-RSL-00a 차이 목록(정상·완전성)**
     - 아래 세 비교의 모든 덩어리(hunk)를 표 한 행 이상에 넣는다. 행 단위는 파일·함수(또는 문서 절)다.
       - ① `git diff a609eb3 c0fda0d -- gate install schemas tests`의 삭제 쪽: 서버 후보에만 있는 것
       - ② `git diff 73f31ef a609eb3`의 추가·삭제 양쪽: 후보가 설치본에 더하거나 뺀 동작. `test_guide_buttons.py`·`test_guide_split_policy.py`·`reply_rules.py` 추가분을 포함한다.
       - ③ pr12 패치 4종의 각 덩어리
     - 각 행에는 다음을 적는다.
       - 분류: (가) 공개에 같은 동작이 있음 / (나) 공개가 의도적으로 대체·제거함 / (다) 서버 전용이라 이식 필요 / (라) 판단 불가
       - 근거: (가)는 공개 `c0fda0d`의 `파일:줄`과 그 동작을 확인하는 공개 시험 노드 ID. (나)는 결정 문서와 절. (다)는 이식할 공개 위치와 이식 뒤 확인할 시험. (라)는 이유와 보존할 원본(브랜치/패치 파일·SHA).
     - **독립 기대값**(계획 담당이 미리 셈. 표의 파일 집합이 다음과 정확히 같아야 한다):
       - ①은 삭제가 있는 파일 41개다. `gate/` 15개(`__init__`·`adapter`·`command`·`connection_manager`·`connection_runtime`·`connections`·`discord`·`history_queries`·`journal`·`local`·`rooms`·`server`, 시험 `conftest`·`history_transport_app`·`test_owner_query`), 서버만 가진 시험 `test_owner_query_attachments`·`test_reference_photo_integration`, `install/` 4개, `schemas/hejo-wire-v1.json`, `tests/acceptance/` 문서 3개(`HEJO-GOOGLE-DISCONNECT`·`HEJO-SLACK-MOVE`·`HEJO-TELEGRAM-REMOVE`)와 시험 16개(`conftest`·`test_conn_manage`·`test_discord_buttons`·`test_discord_sections`·`test_google_*` 9개·`test_ship`·`test_slack_move_gate`·`test_telegram_remove`)다. 개수와 이름은 `git diff --numstat a609eb3 c0fda0d -- gate install schemas tests | awk '$2>0'`로 독립 재현한다.
       - ②는 15개 파일이다(`git diff --numstat 73f31ef a609eb3`).
       - ③은 패치마다 6개 파일이다(`rooms`·`journal`·`adapter`·`server`·`hejo-wire-v1.json`·`test_room_discord_compatibility.py`).
     - 반려 조건:
       - 기대 파일 하나라도 표에 없음
       - (가) 행의 공개 위치를 열었을 때 그 동작이 없음(계획 담당 표본 확인)
       - 패치 SHA가 기록과 다름
   - **AC-RSL-00b 시험 처분(정상)**
     - 대상: 서버 쪽에만 있거나 후보가 바꾼 시험 파일 전부.
       - ①의 시험 파일들
       - ②의 `test_guide_buttons.py`·`test_guide_split_policy.py`·`test_owner_query.py`·`test_google_bundle.py`·`test_google_legacy.py`
       - ③의 `test_room_discord_compatibility.py`
       - `64a20c7`의 방 묶음 시험 4개(`room_bundle_harness.py`·`test_room_bundle_{transition,preservation,general_update}.py`)
     - 파일마다 다음 중 하나를 적는다: 이식(어느 판의 바이트: 73f31ef / a609eb3 / 64a20c7+ea3a703, 이유) / 공개 대체 시험 있음(노드 ID) / 폐기(근거 문서) / (라) 보존.
     - 반려 조건: 대상 파일 누락, 대체 시험 노드 ID가 공개 `--collect-only`에 없음.
   - **AC-RSL-00c 설치 4파일 판 선택(정상)**
     - `install/check_google_compat.py`·`google-connection-support.json`·`hejo-install`·`hejo-release`를 세 판(73f31ef, a609eb3, 64a20c7)과 공개 c0fda0d에서 비교한다. SHA-256과 판 사이 차이 요약을 적는다.
     - 독립 기대값(계획 담당 실측 2026-12-02, 명령으로 재현):
       - `git diff --numstat 73f31ef 64a20c7 -- install` → `check_google_compat.py` 한 줄 `229 7`만 나온다(나머지 3파일은 같은 바이트).
       - `git diff --numstat 73f31ef a609eb3 -- install` → 출력 없음.
       - `git diff --numstat 64a20c7 c0fda0d -- install` → `check_google_compat.py 0 990`, `google-connection-support.json 0 35`, `hejo-install 5 179`, `hejo-release 2 10`.
       - 실측이 하나라도 다르면 그 차이를 보고하고 멈춘다.
     - 제안 판은 64a20c7이다. 다르게 고르면 이유를 적는다.
   - **AC-RSL-00d 시험 기준선(정상·환경)**
     - 9절 실행 절차로 다음을 돌린다.
       - 서버 기준(73f31ef)과 공개 기준(c0fda0d)의 `pytest gate/tests tests/acceptance`(두 기준 모두 GD와 같은 방식으로 격리한 키트 입력을 `HEJO_TEAM_KIT_LIB`로 준다)
       - 서버 기준의 GD 시험 8개
     - 결과는 노드 ID별로 남긴다. 결과 분류: passed / failed / error / skipped / xfailed / xpassed / 수집 오류 / 미실행(시간 제약) / 결과 없음(수집됐는데 결과가 없음).
     - 완전성: 기준마다 `수집 노드 = 결과 있는 노드 + 시간 제약 제외 노드`여야 하고, "결과 없음"과 수집 오류는 0이어야 한다. 0이 아니면 원인을 적는다.
     - 기대값은 (노드 ID, 결과 유형) 쌍의 집합으로 비교한다. 대상은 passed·skipped·xfailed가 아닌 모든 결과(failed, error, xpassed)이며, 시간 제약으로 뺀 노드는 기대 집합에서도 같이 뺀다.
       - 결과 유형까지 같아야 한다. 기대 노드가 failed 대신 error(예: fixture 오류)나 passed로 나오면 차이다.
       - 기대 밖의 error·xpassed는 노드마다 별도 차이로 센다.
     - **확정 기대값**(같은 커밋·같은 범위의 기록이 있음):
       - E_GD(서버 기준 73f31ef의 GD 8파일 단독 실행)는 참조 로그 `gd-tests-ref73f31ef5.log`에서 **대상 8파일 노드만 추려 낸 결과**다.
         - 참조 로그는 9파일 실행이다. 280노드를 수집했고, 8파일 밖의 `test_google_disconnect.py` 11노드(모두 passed)가 들어 있다.
         - 먼저 파일 집합으로 거르면 269노드가 남는다: passed 257, failed 12. failed는 `test_google_bundle` 7, `test_google_legacy` 1, `test_google_legacy_disconnect` 4다.
         - 다음으로 시간 제약 노드를 양쪽에서 뺀다.
         - 같은 커밋, 같은 키트 입력(5fc52892+CLI 클론)에서 나온 로그다(상위 작업 `impl-report.md` V-1 절). 추출 명령과 추출 결과(노드, 유형) 목록을 `<S0 산출물>/e_gd.expected`로 남긴다.
         - 그 밖의 노드는 모두 passed여야 한다. skipped·xfailed가 있으면 참조 로그와 노드별로 같아야 한다.
       - E_PUB(공개 기준 c0fda0d 전체) = 상위 작업 `impl-report.md` 20절 U1 표가 이름까지 같다고 기록한 환경 실패 4건이다. 모두 결과 유형은 failed다. 이 기준선은 U4에서도 같은 집합으로 유지됐다(`verdict.md` U4).
         - `gate/tests/test_delivery_parity.py::test_native_labels_outcome_and_repeat_are_idempotent`
         - `gate/tests/test_gateway_progress.py::test_real_gateway_progress`
         - `tests/acceptance/test_gate_delivery.py::test_at_hf_22`
         - `tests/acceptance/test_slack_move_gate.py::test_at_sm_10_11_12_actual_gateway_scheduler`
       - 수락: E_GD·E_PUB 기준마다 다음이 모두 성립해야 한다.
         - ① 실측 (노드, 유형) 집합 = 기대 집합(정확히 같음)
         - ② 완전성 등식 성립
         - ③ 수집 오류 0, 결과 없음 0
         - ④ `.exit` 기록 있음
       - 설명은 수락을 대신하지 않는다. 다르면 S0은 결과를 수락으로 보고하지 않는다. 차이 쌍과 원인 조사(키트 입력 사전 확인 결과, 환경)를 적고 멈춰서 보고한다.
     - **가설 기대값**(서버 기준 전체 실행은 같은 커밋·범위의 이전 기록이 없다):
       - H_OPS(서버 기준 73f31ef 전체) = E_GD ∪ {E_PUB의 네 노드, failed}. 네 함수는 73f31ef에도 있다(계획 담당 `git show` 확인).
       - 이 첫 측정은 S0이 수락·반려하지 않는다. S0은 다음을 보고서에 적는다.
         - 격리 확인(입력 사전 확인, 원본 무변경)
         - 완전성 ②~④
         - H_OPS와 실측의 (노드, 유형) 차이 전부와 노드별 원인 조사: GD 단독 실행 결과와의 차이 여부, 환경(yaml·소켓 경로 등), 서버 전용 코드
       - 계획 담당이 S0 판정에서 이 측정을 검토해, 서버 기준선 B_OPS(S1·S2 비교 기준)를 판정 기록으로 확정한다. 격리·완전성(②~④)이 깨졌으면 B_OPS를 확정하지 않고 해당 실행만 다시 시킨다.
     - 반려 조건: 위 ①~④ 중 하나라도 확인할 수 없음, 실행 명령을 재현할 수 없음.
   - **AC-RSL-00e 시간 제약 목록(경계)**
     - 두 기준에서 실제 시간을 기다리는 시험을 정적으로 찾아 목록으로 만든다. 목록은 실행 전에 확정한다. 판정 기준은 아래 중 하나다.
       - ⑴ 단언이 만료·시간 초과·경과 시각·타임스탬프 변화를 실제 시계로 확인한다.
       - ⑵ 시험·고정 장치(fixture)·대역 CLI 중 그 노드가 거치는 곳에 1초 이상 실제 `sleep`이 있다.
       - ⑶ 자식 프로세스가 멈춘 상태를 실제 시간 초과로 끊는다.
     - 노드마다 판정 근거(`파일:줄`)를 적는다. 예: 공개 `gate/tests/test_room_request_v2.py`의 승인 시각 복구 시험(`asyncio.sleep(1.1)`로 시각 변화를 기다림)은 ⑴·⑵에 해당한다.
     - 목록에 든 노드는 `--deselect`로 빼고 [미실행·시간 제약]으로 기록한다. 같은 이름의 노드는 두 기준에서 같이 뺀다.
     - 1초 미만의 정착용 `asyncio.sleep`(이벤트 루프 양보)만 있는 시험은 실행해도 된다.
     - 실행 뒤 `--durations=0`에서 2초 이상 걸린 노드가 목록 밖에 있으면 "분류 누락 후보"로 보고한다.
     - 빠진 시험을 가짜 시계로 바꿀지는 S1 설계가 정한다. S0은 시험을 고치지 않는다.
     - 반려 조건: 목록 없이 실행함, 판정 근거 없는 노드, 2초 넘은 미분류 노드를 보고하지 않음.
   - **AC-RSL-00f 공개 기준(실패·경계)**
     - 보고서와 산출물 요약에는 사람 이름·직원 id·계정·이메일·주소·절대 경로·토큰을 쓰지 않는다.
     - 경로는 저장소 상대 경로나 `<HOME>`·`<릴리스 폴더>`·`<S0 산출물>` 같은 자리표시자로 쓴다.
     - (다)·(라) 행의 원본에 개인값이 있으면 값을 옮기지 말고 "개인값 포함"으로만 표시하고 이식 대상에서 뺀다.
     - 독립 확인: 보고서 커밋 뒤 `scan_private`(Hermes 런타임 venv)의 발견 줄 집합이 커밋 전과 같다(신규 0).

3. 반드시 유지할 기존 계약
   - 제품 코드·시험·스키마·설치 파일과 모든 기존 브랜치·worktree·패치 파일은 바꾸지 않는다.
   - `a609eb3`·pr12 패치는 S1 처분 전까지 지우지 않는다.

4. 책임 소유와 흐름: S0 산출물(표·기준선·시간 제약 목록)은 계획 담당이 8절 기준으로 검토하고 S1 인계서(이식 목록·순서·수락 시험)를 쓰는 입력이 된다.

5. 기존 경로 판정
   - S0은 판정 자료를 만들고 처분안을 제안한다. 기존 운영 문 줄(`hejo-link-talk-ops-20261129`, `guide-buttons-ops`)과 pr12 패치는 S1 확정까지 보존한다.
   - B안 확정 뒤 새 서버 줄이 권위 경로가 된다. 이전 줄은 서버 설치가 바뀐 뒤 롤백 기간이 끝나면 정리한다. 종료 조건은 설치 계획에서 정한다.

6. 위험도: 이 단위는 일반이다. 제품 무변경이지만 이후 고위험 이식의 판정 근거가 된다. 상위 작업은 고위험이다(design.md 4절). 증거 수준은 git 객체 비교, 노드별 시험 결과(보고 기록 JSONL과 junit XML 대조), 종료 코드 파일이다. 롤백 대상은 없다(S0이 만드는 것은 새 detached worktree와 산출물뿐).

7. 변경 성격: 제품 변경 없음. 비교 방법은 2절의 독립 기대값과 대조하는 것이다.

8. 검토 방법(수락 시험 대체, 계획 담당 수동 검사)
   - 시험 상태: 명세(이 문서) / 작성(해당 없음) / 실행(S0 실행 결과) / 독립 검토(계획 담당 표본 확인).
   - 계획 담당은 다음을 직접 한다.
     - ⓐ 2절 독립 기대값 명령을 다시 실행해 파일 집합이 같은지 본다.
     - ⓑ (가) 행 무작위 5개, (나)·(다)·(라) 전부의 근거 위치를 열어 확인한다.
     - ⓒ 보고 기록 JSONL에서 노드 수를 셈해 완전성 등식을 맞춰 보고, XML 대조 불일치가 0인지(또는 XPASS로만 설명되는지) 확인한다.
     - ⓓ E_GD·E_PUB는 실측 (노드, 결과 유형) 쌍 집합과 기대 집합을 `diff`한다(차이 0이어야 수락). H_OPS는 차이 목록과 원인 조사를 검토해 B_OPS를 확정하거나 재실행을 지시한다. `gd-input-check.txt`도 확인한다.
     - ⓔ 시간 제약 목록에서 3개를 골라 근거 줄을 확인하고, `--durations` 결과에서 미분류 노드를 확인한다.
     - ⓕ `scan_private` 신규 0인지 본다.
   - 하나라도 맞지 않으면 S0을 반려하고 해당 AC만 다시 한다.

9. 작업 범위와 실행 절차
   - **worktree**: `AGENTS.local.md`의 S0 항목대로 새로 만든다. `git worktree add --detach <서버 기준 worktree> 73f31ef5…`, `git worktree add --detach <공개 기준 worktree> c0fda0d4…`. 기존 worktree는 쓰지 않는다. 시작할 때 HEAD와 `git status` 0건을 기록한다.
   - **실행기**: 새 스크립트를 각 worktree의 `<S0 산출물>/run.sh`에 만든다. 참조 실행기(`run-gd.sh`)는 재사용하거나 source하지 않는다. 실행기는 다음을 지킨다.
     - 임시 폴더(`HERMES_HOME`, `TMPDIR`, pytest `--basetemp`)는 실행마다 `mktemp -d`로 새로 만들고, 자기가 만든 폴더만 지운다. 고정 경로를 지우지 않는다.
     - 시험이 임시 폴더 아래에 Unix 소켓을 만들기 때문에 경로 길이 한도(AF_UNIX)에 걸릴 수 있다. 상위 작업 `impl-report.md` 환경 절에 기본 경로에서 문 시험이 시작되지 않은 기록이 있다. 그래서 `--basetemp`와 `TMPDIR`는 `<짧은 임시 루트>` 바로 아래에 짧은 이름 템플릿으로 `mktemp -d` 해서 만든다. 실제 루트와 템플릿은 `AGENTS.local.md`에 있다. 실행마다 고유하게 만드는 것은 그대로 지킨다. 실제 사용한 경로 길이를 `env.resolved`에 기록한다.
     - Hermes 시험 venv의 Python과 `PYTHONPATH`는 런타임 설치 폴더에서 찾은 값을 쓴다(참고 위치는 `AGENTS.local.md`). 실제로 쓴 값은 산출물의 `env.resolved`에만 남긴다(추적하지 않는 파일).
     - **GD 시험 입력의 격리 단위는 참조 운영 저장소 클론 전체다.** 키트 `lib`만 복사하지 않는다. 이유는 두 가지다.
       - 서버 기준 `tests/acceptance/test_google_legacy.py`는 `HEJO_TEAM_KIT_LIB`의 `parents[3]`(클론 루트)에서 지원 선언의 `legacy.team.commit`을 `git archive`한다.
       - `test_google_deployment.py`는 `parents[2]/bin`(`hermes/bin`)의 실행 파일을 쓴다.
     - 절차:
       - ⓐ 참조 클론(`AGENTS.local.md`의 env.sh가 가리키는 `HEJO_TEAM_KIT_LIB`의 `parents[3]`)을 `.git`과 추적하지 않는 파일까지 그대로(`cp -a`) `mktemp -d` 아래로 복사한다.
       - ⓑ `HEJO_TEAM_KIT_LIB`는 사본 안의 같은 상대 위치(`hermes/plugin-store/team-kit/lib`)로 준다.
       - ⓒ 실행 전 사전 확인을 `<S0 산출물>/gd-input-check.txt`에 남긴다. 실패하면 GD를 돌리지 않고 멈춘다. 확인 항목:
         - 사본 HEAD = `5fc52892…`
         - `git status --porcelain` = 추적하지 않는 `hermes/bin/hermes-room-request` 한 줄
         - 사본에서 `git cat-file -e <legacy.team.commit>^{commit}` 성공. 값은 서버 기준 `install/google-connection-support.json`에서 읽는다(계획 담당 실측 `8bf1ef46…`).
         - 서버 기준 worktree에서 `git cat-file -e <legacy.hejo.commit>^{commit}` 성공(실측 `a3df84e4…`, 시험의 `REPOSITORY` = worktree 루트)
         - `hermes/bin/{hermes-plugin-store,hermes-skill-assemble,hermes-soul-assemble,hermes-room-request}` 존재
         - 원본 클론의 파일 목록 SHA-256(`find . -path ./.git -prune -o -type f -print | sort | xargs shasum -a 256 | shasum -a 256`)이 사본과 같음
       - ⓓ 실행 뒤 원본 클론의 같은 SHA와 `git status`가 실행 전과 같은지 기록한다(원본 무변경 확인).
     - 클론 안 운영 파일 내용은 보고서에 옮기지 않는다(AC-00f).
     - 순서: ① `pytest --collect-only -q`로 전체 노드 목록 저장 → ② 시간 제약 목록 확정(AC-00e) → ③ `pytest <대상> --deselect …(목록) -p no:cacheprovider -o asyncio_default_fixture_loop_scope=function --junitxml=<산출물>/<이름>.xml --durations=0` → ④ 종료 코드를 `<이름>.exit`에 저장 → ⑤ 보고 기록(아래)에서 노드별 최종 결과표와 AC-00d 완전성 등식을 계산하고, junit XML과 노드마다 대조한다
     - **결과 원본은 보고 기록이다.** junit XML은 비엄격 XPASS를 일반 통과와 같게 기록해서 xpassed를 구별하지 못한다. 그래서 XML만으로 결과표를 만들지 않는다.
       - 실행기는 `<S0 산출물>`에 작은 pytest 플러그인 파일을 두고 `-p`로 싣는다. 이 플러그인은 시험 파일이 아니며 저장소 시험·`conftest`를 바꾸지 않는다.
       - 플러그인은 `pytest_runtest_logreport`마다 JSONL 한 줄을 쓴다: `nodeid`, `when`(setup/call/teardown), `outcome`, `wasxfail` 유무와 값, `longrepr` 첫 줄.
       - `pytest_collectreport` 실패도 기록한다.
     - 노드별 최종 유형 규칙:
       - setup·teardown이 failed면 error
       - call이 passed이고 `wasxfail`이 있으면 xpassed
       - skipped이고 `wasxfail`이 있으면 xfailed
       - 나머지는 call의 outcome(setup skip이면 skipped)
     - XML과 대조한 불일치는 `<이름>.xml-diff`에 남긴다. XPASS가 XML에서 통과로 보이는 것만 설명된 불일치로 본다. 그 밖의 불일치는 실행기 결함이니 멈춰서 보고한다.
     - 한 번 실행한 기준을 다시 돌리면 이유를 적고 두 결과를 모두 남긴다.
   - **보고서**: 계획 담당 저장소의 `docs/changes/397bab66-cec6-48ee-8481-1c624fe3a19e/impl-report.md` S0 절이다. 표 본문과 요약을 쓰고 원자료는 `<S0 산출물>`에 둔다. 이 파일만 `git commit --only`로 커밋한다.
   - **금지**:
     - 제품 코드·시험 수정, 기존 브랜치·worktree·패치 변경, 새 브랜치 커밋(보고서 커밋 제외)
     - 서버 `<HOME>` 설정·플러그인 링크 변경, 게이트웨이 재시작
     - `<HOME>`의 비밀 파일 열기, Hermes 본체 수정·문의
     - ddots 수정, 실제 Slack·Discord·고객 메시지
     - 실시간 대기 시험(AC-00e 목록 밖에서 실행 금지), git push
   - **선행 작업**: 없음.
   - **병렬 갈래**: 없음(따로 시험 불가: 시간 제약 목록(00e)이 기준선 실행(00d)의 입력이고, 차이 표(00a)의 (가) 근거에 기준선의 공개 시험 노드 ID를 쓴다).

10. 가정·미확정
    - [가정] ①의 `adapter.py`·`server.py`·`command.py` 삭제 쪽 대부분은 리팩터로 자리만 옮긴 것이다. S0이 확인한다.
    - [미확정] pr12 패치 4종이 어느 커밋에 적용될 수 있는지. 패치를 적용하지 말고 덩어리를 읽어서 분류한다.
    - [미확정] 참조 키트 트리가 지금도 참조 실행 당시와 같은지. 파일 목록 SHA를 기록하고, GD 결과가 참조와 다르면 이것을 먼저 원인 후보로 적는다.

11. 사용자 확인: B안 승인(2026-12-02). 사전 위임 범위는 없다(`AGENTS.md`). S0은 제품·운영을 바꾸지 않아 추가 승인 대상이 아니다.

[인계 전 점검 · S0 범위 G1~G4]
- 기준 호환: 공개 `github/main` = `c0fda0d`(ls-remote 2026-12-02), 서버 `RELEASE` = `73f31ef5`(설치 링크 확인 2026-12-02). 기존 기준 worktree 두 곳은 깨끗하다.
- G1 요구 명세: 통과. REQ-RSL-00, AC-00a~f, 범위·제외, 사용자 확인 기록이 있다.
- G2 현황·설계: 통과. 현황의 커밋·파일 수·패치 SHA를 계획 담당이 실측했다(design.md 1절, 2절 기대값). S0은 기존 경로를 바꾸지 않고 보존 조건을 5절에 적었다.
- G3 시험: 통과. AC마다 독립 기대값·반려 조건이 있고, 8절의 수동 검사가 거짓 통과(누락 행, 빈 근거, 수집 누락)를 잡는다.
- G4 위험·인계: 통과. 위험도 일반, 롤백 대상 없음, 금지 범위, 시간 제약 처리, 개인값 기준을 적었다.
