[설계 인계: HEJO-ROOM-SERVER-LINE S1 / 공개 tip 위 서버 전용 층 이식] · 1판

## 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 키트가 선언한 해제 방식(`disconnect_mode`) 집행, 연결 작업 손잡이(기기·프로필 결속, 15분 만료, 1회 취소, 재연결 시 무효화) | 공항 시설 · 탑승교 | `gate/connection_manager.py`, `gate/connection_runtime.py` | 개발 | 갱신 때 교체 |
| 사장 글 조회의 첨부 목록 `files` | 공항 시설 · 탑승교 | `gate/adapter.py` `owner_message` | 개발 | 갱신 때 교체 |
| Google 호환 설치 검증기·지원 선언·`hejo-install`·`hejo-release` | 정비 격납고 | `install/` 4파일 | 운영자 / 설치 도우미 | 코드는 갱신 때 교체 |
| GD·방 묶음·첨부·해제 시험과 수락 문서 | 정비 격납고 | `gate/tests/`, `tests/acceptance/` | 개발(수락 시험은 기획설계) | 갱신 때 교체 |

해제 방식의 원본은 키트 연결 문서 행의 `disconnect_mode` 하나다. 문은 그 값을 읽어 집행만 한다(원칙 3·5). 문 코드에 연결 이름 목록을 두지 않는다(HAF-04).

점검표:
1. 새 칸이 없다. 두 번째 원본도 없다. 해제 방식은 키트 선언만 원본이고, 지원 선언 JSON은 설치 검증기 입력이다.
2. 사장 칸에 쓰지 않는다. 해제는 사장이 앱에서 재인증한 요청으로만 키트에 간다.
3. 갱신·제거는 ARCHITECTURE 6절을 따른다. `hejo-install` uninstall은 서버 순서(복원 사전검사 먼저)를 유지한다(5절).
4. 개인값이 없다. 시험은 가짜 홈·가짜 명부·`example.invalid` 주소만 쓴다. `scan_private` 신규 0이어야 한다.
5. 연결 이름이 아니라 선언으로 동작하므로 다른 공항에서도 키트 선언만 있으면 같다. 선언이 없으면 지금 공개 동작 그대로다.

## 0. 기준

- 시작점: 공개 `github/main` = `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`.
- 비교 기준(S0 판정 `verdict.md`):
  - B_OPS: 서버 73f31ef 전체, failed 16쌍(E_GD 12 + E_PUB 4)
  - E_PUB: c0fda0d 전체, failed 4쌍
  - 시간 제약 목록 25노드: S0 산출물 `timebound.txt`
- 원본 판:
  - 설치 4파일은 `64a20c7`
  - 시험 파일별 판은 `impl-report.md` S0.3을 따르고, 이 문서 3절에서 확정한다
  - 사장 첨부는 `a609eb3`
- 작성 2026-12-02. 사용자 승인: B안(2026-12-02). 운영 모드: 연합개발.
- 로컬 경로는 `AGENTS.local.md`의 "HEJO-ROOM-SERVER-LINE S1" 항목에 있다.

## 1. 공식 문서

- [design.md](design.md)
- [verdict.md](verdict.md) S0 판정 6절
- [impl-report.md](impl-report.md) S0.2~S0.6(차이 표 행 ID G1~G5)
- `docs/ARCHITECTURE.md` 3·6절
- 상위 V-1 판정 `docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/verdict.md`
- `docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/`(서버 해제 계약 원본)

## 2. 요구와 수락 기준

REQ-RSL-01: 공개 tip 위에 서버 전용 층을 얹은 새 서버 문 줄 후보를 만든다. 이 후보는 서버 설치본이 하던 일을 모두 하고, 공개 줄의 기능과 설계 원칙(HAF-04)을 지킨다.

- **AC-RSL-01a 설치 4파일(정상)**
  - `install/check_google_compat.py`·`google-connection-support.json`·`hejo-install`·`hejo-release`가 `64a20c7`과 바이트가 같다.
  - 확인 명령: `git diff --quiet 64a20c7 HEAD -- install/check_google_compat.py install/google-connection-support.json install/hejo-install install/hejo-release`가 종료 0이어야 한다.
  - 64a20c7의 `hejo-install`·`hejo-release`는 공개판의 상위집합이다. 공개 쪽에만 있는 줄은 없다(계획 담당 `git diff 64a20c7 c0fda0d` 확인). 그래서 그대로 바꿔 넣는다.
- **AC-RSL-01b 서버 전용 시험·문서 이식(정상)**: 아래 파일을 정해진 판의 바이트 그대로 넣는다. 파일마다 blob 해시를 `git rev-parse`로 대조해 보고한다.

  | 파일 | 판 |
  |---|---|
  | `tests/acceptance/test_google_release.py`, `test_google_deployment.py`, `test_google_legacy_disconnect.py`, `test_google_legacy_disconnect_edges.py`, `test_google_legacy_disconnect_mutations.py` | `64a20c7`(세 판 동일) |
  | `tests/acceptance/test_google_bundle.py`, `test_google_bundle_absence.py` | `64a20c7`(ea3a703 `**kwargs` 반영, blob `d27758c`·`c398b2b`) |
  | `tests/acceptance/test_google_legacy.py` | `a609eb3`(blob `1e45a39`, `ps` 관측 대역 8줄) |
  | `tests/acceptance/room_bundle_harness.py`, `test_room_bundle_transition.py`, `test_room_bundle_preservation.py`, `test_room_bundle_general_update.py` | `64a20c7` |
  | `tests/acceptance/HEJO-GOOGLE-DISCONNECT.md` | `73f31ef`(세 판 동일 blob `1315ea7`) |
  | `gate/tests/test_owner_query_attachments.py`, `gate/tests/test_reference_photo_integration.py` | `a609eb3`(= 73f31ef) |
  | `gate/tests/test_owner_query.py` | `a609eb3`(공개 대비 `files=[]` 한 줄만 다름) |

- **AC-RSL-01c 사장 글 첨부 `files`(정상)**
  - `gate/adapter.py` `owner_message`가 a609eb3과 같은 결과를 준다. 기록된 첨부를 `{path,mime,name}` 복사본으로 돌려주고, 방 글은 받는 직원·전달자에게만 준다(G1-033).
  - 위 시험 3파일이 통과해야 한다.
  - 공개 `owner_message`의 다른 동작(권한·삭제·직원 글 거절)은 바꾸지 않는다.
- **AC-RSL-01d 선언된 해제 방식과 작업 손잡이(정상·실패·경계)**
  - 수락 시험은 계획 담당이 썼다.
    - `s1-tests/test_google_disconnect.py`(SHA-256 `4914874881968ac8be9aa153cdb1189672d13ae57d285d9eaa5b761fea1a2bab`) → `tests/acceptance/test_google_disconnect.py`
    - `s1-tests/test_conn_manage.py`(`19121509a930622acfd209c2aec5acfb3fec907416bf1b0669092f9bb3f0cd5c`) → `tests/acceptance/test_conn_manage.py`
    - 두 파일을 바이트 그대로 넣고 고치지 않는다.
  - 계획 담당이 공개 c0fda0d에 미리 돌려 봤다(시험 쪽 `clock` 인자만 빼고 실행). 3개 통과(선언 없는 행 유지, 세션 없는 취소, 다른 프로필 거절), 18개 실패로 새 동작을 가려내는 것을 확인했다. 지켜야 할 계약은 다음과 같다.
    1. `PUBLIC_KEYS`에 `disconnect_mode`를 넣는다. 키트 문서 행의 선언이 앱 문서에 그대로 나가야 한다.
    2. `account_disconnect` 대상 행이 `disconnect_mode`를 선언하면, `values.disconnect_mode`가 같은 문자열일 때만 진행한다. 아니면 키트를 부르지 않고 `{'outcome':'refused','reason':'UPDATE_REQUIRED'}`를 준다. 진행하면 `options={'disconnect_mode': <선언값>}`으로 넘긴다. 재인증 검사는 그대로 앞에 둔다. 선언이 없는 행은 공개 동작 그대로다.
    3. `TeamKit.run('account_disconnect', options={'disconnect_mode': m})`은 `m`이 `[a-z][a-z_]{0,31}` 모양일 때만 `--disconnect-mode m`을 붙인다. 모양이 틀리면 CLI 실행 전에 `ConnectionFailure`를 낸다. 선언이 없으면 인자를 붙이지 않는다. 값의 의미 판정은 키트 몫이다(argparse `choices`).
    4. `verified_by=='employee_binding'` 행의 `account_connect`가 `pending`이면 문이 새 손잡이(uuid)를 발급한다. 손잡이는 키트 작업 id와 기기·프로필·연결·질문·만료(주입 시계 +900초)에 묶인다. 키트 작업 id는 응답·감사 기록에 나가지 않는다.
    5. `oauth_poll`·`oauth_cancel`·`account_cancel`(별칭)은 손잡이의 기기·프로필이 같을 때만 키트를 부른다. 취소는 1회용이고, 취소 감사는 `action=account_cancel`과 공개 라벨만 남긴다. 만료된 손잡이는 `{'status':'error','reason':'TIMEOUT'}` 뒤 폐기한다. 모르는 손잡이는 `UNKNOWN_JOB`이다.
    6. 같은 프로필·연결의 새 `account_connect`나 `account_disconnect`는 이전 손잡이를 모두 무효화한다.
    7. `Connections(..., clock=time.monotonic)` 키워드로 시계를 주입한다. 실제 시간으로 기다리는 시험은 만들지 않는다.
  - 연결 이름 문자열(`google-personal` 등)을 문 코드에 쓰지 않는다. 확인 방법: `git grep -n "google-personal" HEAD -- gate ':!gate/tests'` 출력 0줄.
- **AC-RSL-01e 회귀(정상·완전성)**
  - S0과 같은 격리 실행기·보고 플러그인·시간 제약 목록(25노드, 해당 노드가 있는 것만 deselect)을 쓴다.
  - GD 입력은 S0과 같은 참조 운영 클론의 `cp -a` 사본이다. 방 묶음 시험은 `HEJO_V1_PREDECESSOR_TAR`·`HEJO_V1_CANDIDATE_TAR`를 준다(위치는 `AGENTS.local.md`, SHA-256 앞 20자 `9a994e5df9974770b5ed`·`6b5de6410f5b4a18f36e`를 사전 확인).
  - 실행 대상은 `pytest gate/tests tests/acceptance` 전체다.
  - 기대 (노드, 유형) 비통과 집합 = B_OPS 16쌍(E_GD 12 + E_PUB 4)과 정확히 같아야 한다. 그 밖의 모든 노드는 passed다.
  - 방 묶음 시험과 `test_reference_photo_integration.py`는 skipped가 아니어야 한다. skipped가 나오면 입력 누락이니 멈춘다.
  - 완전성 등식이 성립하고, 수집 오류·결과 없음이 0이어야 한다.
  - 이식 시험 파일마다 노드 수를 보고한다(방 묶음 시험 노드 수는 처음 측정).
  - 다르면 수락이 아니다. 차이와 원인을 적고 멈춘다.
- **AC-RSL-01f 정적·공개 기준**
  - `scan_private` 신규 발견 0(c0fda0d 출력과 정렬 diff)
  - `git grep` 고정 연결 이름 0(01d)
  - 보고서에 절대 경로 0

## 3. 반드시 유지할 기존 계약

- 공개 c0fda0d의 모든 공개 시험 결과(E_PUB)를 유지한다. 공개 test_conn_manage에서 추가되는 것은 cm24_25의 첫 단언 한 덩어리뿐이다.
- wire·history·local·방 요청 스키마는 바꾸지 않는다.
- 공개 `employee_binding` 연결 흐름(질문 재확인 `project_connection_question`·`recheck_project_connection`)은 유지한다.

## 4. 책임 소유와 흐름

키트 연결 문서가 해제 방식을 선언하고, 문은 투영·검사·전달만 한다. 키트 CLI가 실제 해제를 한다. 첨부 `files`는 기록장 메타에서 읽기만 한다.

## 5. 기존 경로 판정

- 서버 고정 분기(`team:google-personal`, `connection in {...}` 목록)는 옮기지 않는다. 선언 기반 하나로 바꾼다.
- **uninstall 순서**: 64a20c7 `hejo-install`(복원 사전검사 먼저, 관리 파일 제거 나중)을 그대로 쓴다.
  - 근거: 설정을 바꾸기 전에 모든 옛 링크를 사전검사해야 실패 때 반쯤 지워진 상태가 남지 않는다. 서버 설치본이 이 순서로 운영 중이다.
  - 회귀 확인: 공개 `tests/acceptance/test_install.py::test_at_hf_28_uninstall_restores_both_profiles_including_comments`·`test_at_hf_72_owner_change_check_and_forced_uninstall`이 passed여야 한다(01e에 포함).
- **(라) live `room` 프레임 `revision` 주입(pr12 패치 G5-018·019)과 `test_room_discord_compatibility.py`: 이식하지 않는다.**
  - 근거: 공개 계약은 개정 번호를 welcome의 `revision`이나 방 기록의 `seq`로 준다(`gate/README.md`, 공개 앱 `ConversationModel.swift`의 `room.revision=seq`). 공개 에이전트 관리 통합(8e583a5)이 pr12 패치를 대체했다.
  - pr12 패치 4종과 `a609eb3`은 이 결정으로 흡수돼 폐기 대상이 된다. 파일은 서버 설치가 끝날 때까지 지우지 않는다.
- `test_google_bundle.py`의 a609eb3 `access` 1줄은 넣지 않는다. S2에서 v6 키트 트리를 고를 때 정한다.

## 6. 위험도

고위험이다. 서버 문 교체 후보이고 계정 해제 경로를 바꾼다.
- 증거 수준: 격리 pytest 노드별 결과(JSONL+XML), git blob 대조, 결함 주입 2건.
  - ① 01d의 2번 검사를 지우면 old_client 시험이 실패한다.
  - ② `owner_message`의 `files`를 지우면 첨부 시험이 실패한다.
  - 실행 뒤에는 되돌린다.
- 롤백: 서버에 설치하지 않으므로 해당 없다. 새 브랜치만 만든다.
- 독립 검토는 S2 뒤 비참여 모델로 한다.

## 7. 변경 성격

의미 변경이다(해제 선언 집행·손잡이·첨부). 비교 방법은 01e 기대 집합과 01d 수락 시험이다.

## 8. 수락 시험

- 01d 두 파일(계획 담당 작성): 명세 ✔ / 작성 ✔ / 실행(공개 기준 3통과·18실패, 위 2절) / 독립 검토는 S2 때 한다.
- 그 밖은 이식 시험이다. 기대값 출처는 S0 기준선과 V-1 판정이다.

## 9. 작업 범위

- **worktree**: 이 저장소에서 `git worktree add -b hejo-server-line-20261202 <S1 worktree> c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`. 위치는 `AGENTS.local.md`. 배정 worktree(`role-workflow/89-397bab66`)는 쓰지 않는다. 이 줄은 개발 main과 이력이 다르다.
- **커밋**: 묶음별로 나눈다(설치 / GD 시험 / 방 묶음 시험 / 첨부 / 해제 선언). 각 커밋 뒤 해당 시험이 통과해야 한다. `git commit --only` 사용. 계획 담당 폴더에는 `impl-report.md` S1 절만 커밋한다.
- **금지**:
  - 01d 수락 시험·이식 시험 바이트 수정
  - `app/` 변경(서버 줄 앱은 공개 앱 그대로. 앱의 해제 뜻 전달은 공개 후속)
  - `docs/spec/current` 변경(계획 담당 몫)
  - 서버·`<HOME>` 변경, 비밀 파일, Hermes 본체 수정·문의
  - 실시간 대기 시험, git push, 운영 저장소·ddots 수정
- **선행 작업**: S0 판정(완료).
- **병렬 갈래**: 없음(파일 겹침: `connection_manager.py`·`connection_runtime.py`를 해제 선언과 손잡이가 함께 고치고, 전체 회귀 01e가 모든 묶음을 한 번에 판정한다).

## 10. 가정·미확정

- [가정] 공개 앱은 `employee_binding` 연결에서 `session_id`를 불투명한 값으로만 쓴다(`ConnectionsWindow.swift:245-252`). 그래서 문 발급 손잡이로 바꿔도 앱이 깨지지 않는다. 공개 시험에는 이 흐름의 문 시험이 없다(`git grep employee_binding c0fda0d -- gate/tests tests/acceptance` 0건).
- [미확정·차단 아님] 공개 앱은 `disconnect_mode`를 보내지 않는다. 그래서 선언이 있는 연결(Google 개인)의 앱 해제는 새 서버 줄에서도 `UPDATE_REQUIRED`다. 지금 서버 설치본도 같다(고정 분기가 같은 값을 요구한다). 앱 지원은 공개 후속으로 기록한다.

## 11. 사용자 확인

B안 승인(2026-12-02). 해제의 선언 기반 집행은 HAF-04와 사용자 제약("고정 연결 이름 없이")을 따른다.

[인계 전 점검]
- 기준 호환: 공개 `github/main` = `c0fda0d`(S0 이후 변화 없음, 2026-12-02 확인).
- G1 통과: REQ-RSL-01, AC 01a~01f.
- G2 통과: 현황은 S0 표, 해제·손잡이 계약은 서버·공개·키트 코드로 확인했다(키트 `connections.py`가 행에 `disconnect_mode`를 넣고, `account_connect.py`가 없으면 거절).
- G3 통과: 01d 시험 작성과 사전 실행, 01e 기대 집합이 있다.
- G4 통과: 고위험 근거, 결함 주입, 금지 범위, 독립 검토 시점을 적었다.
