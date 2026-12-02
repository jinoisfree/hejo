# HEJO-ROOM-SERVER-LINE 판정 기록

## 검증 판정: 397bab66 / S0 서버 쪽 차이 목록과 시험 기준선

1. **판정: S0 단위 완료. 작업 전체(서버 줄 재정렬)는 부분 완료이고 S1·S2가 남았다.**

2. **검증 조건**
   - 교차 모델이다. 기획·검증은 이 대화, 구현은 별도 모델이다.
   - 같은 대화에서 검토했으므로 검토 시작 때 `handoff-s0.md` 5판, `impl-report.md` S0 절, 실제 산출물을 처음부터 다시 읽었다.
   - 대상 변경본:
     - 보고서 커밋 `8ebe0ac`·`b6e2cb5`(계획 담당 폴더 main, `impl-report.md` 1파일)
     - 서버 기준 detached worktree HEAD `73f31ef5…`, 공개 기준 detached worktree HEAD `c0fda0d4…`. 두 곳 모두 `git status` 0건이다.
     - 구현 배정 worktree(`role-workflow/89-397bab66`)는 변경 0건이다. S0은 제품을 바꾸지 않는 단위라 플러그인의 "변경 없음" 수집과 맞는다.

3. **설계 적합성(4.2)**: 적합하다.
   - S0은 design.md 3절의 정의를 그대로 수행했다. 정의는 세 비교의 양방향 차이 분류, 시험 처분, 설치 판 선택, 격리된 기준선, 시간 제약 목록이다.
   - 서버 전용 동작을 B안 이식 대상(다) 61행으로 좁혔다. 그 내용은 Google 개인 계정 연결·해제, 사장 글 첨부 `files`, install 4파일, GD·방 묶음 시험이다. 나머지는 공개에 이미 있거나(가) 공개가 의도적으로 대체한 것(나)으로 근거가 붙었다. B안의 전제인 "서버 전용 층이 작다"를 실측으로 확인했다.
   - 새 칸이나 두 번째 원본은 없다. 보존 대상(`a609eb3`, pr12 패치 4종)은 그대로다.

4. **직접 확인한 것**(공통 5절 기준으로 명령 출력·로그 수준)
   - ⓐ 기대 파일 집합: ① 41파일, ② 15파일, ③ 6파일×4. 계획 검증 때 독립으로 셈한 값과 보고서·`check_cover.py` 결과가 같다.
   - ⓑ 표 근거:
     - 표 5개(214행)의 "공개 `파일:줄`" 인용 전부를 c0fda0d 파일 길이와 대조하는 스크립트를 따로 짜서 돌렸다. 범위 밖 인용은 0건이다.
     - (가) 표본을 직접 열어 동작이 맞는지 봤다: G1-036 `adapter.py:857-858`, G2-005 `server.py:868·919-922`, G5-009 `journal.py:59-62`, G5-016 `server.py:820-821`, G1-004.
     - (나) 근거 커밋 6개(4443ff2·2366051·39dbaea·1ca2cbb·4366112·db8a224)가 모두 c0fda0d의 조상이다. 4443ff2가 `thinking` import를 지운 것도 확인했다.
     - (다)의 핵심 주장을 확인했다. `google-personal|forget_account` 문자열 개수는 공개 `connection_manager.py` 0, a609eb3 8이다. 공개 `owner_message` 구간에 `files` 0이다.
     - (라) G5-018·019: 공개 `project`(`server.py:1016-1035`)에 `revision` 0건이다.
     - 범위 한계: (나)·(다) 105행을 한 줄씩 전부 열지는 않았다. 기계 대조 + 표본 + 핵심 주장 확인으로 갈음한다.
   - ⓒ 완전성: 구현 담당의 `analyze.py`를 쓰지 않고, 보고 JSONL을 읽는 집계기를 따로 짜서 다시 셌다.

     | 실행 | 수집 | 시간 제약 제외 | 결과 | 수집 오류 | 결과 없음 |
     |---|---|---|---|---|---|
     | ops-gd | 269 | 0 | passed 257 / failed 12 | 0 | 0 |
     | ops-full | 1000 | 17 | passed 984 / failed 16 | 0 | 0 |
     | public-full | 1201 | 25 | passed 1197 / failed 4 | 0 | 0 |

     `--collect-only` 원본 노드 수(1017·1226)는 수집 + 제외와 같다. `.exit`는 세 실행 모두 1이다. error·xpassed·xfailed·skipped는 0이다.
   - ⓓ 기대 집합 대조(노드 + 유형): 세 실행 모두 차이 0이다.
     - E_GD: 참조 로그 FAILED 줄에서 직접 뽑은 12건과 같다.
     - E_PUB: 4건과 같다.
     - H_OPS: 16건과 같다.
   - ⓔ 시간 제약 목록:
     - 두 worktree의 `timebound.txt`가 같다.
     - 표본 근거 줄을 열어 확인했다: `test_room_request_v2.py` sleep(1.1), `test_connections.py` 자식 sleep(10)을 wait_for 0.05로 끊음, `test_discord.py:813` sleep(9), `test_deadline_close.py` 실제 `time.time()` 겹침 판정.
     - 2초 넘게 걸린 목록 밖 노드는 두 부류다. 파일 복사·git CPU 시간(GD 묶음)과 가짜 시계의 0.02초 양보가 쌓인 것(방 요청 v2)이다. 실제 시간을 기다리는 시험이 아니라는 구현 담당의 판단을 받아들인다.
   - ⓕ `scan_private` 전후 출력을 정렬해 비교했다. 차이 0이다.
   - GD 입력 격리: `gd-input-check.txt` 세 번, 원본 클론의 SHA·status 전후 동일(보고서 S0.1)을 확인했다.

5. **지적 목록과 처분**

   | # | 구분 | 내용 | 처분 |
   |---|---|---|---|
   | V-1 | 비차단(문서) | `impl-report.md:23`에 고정 임시 루트 리터럴(AC-00f, 추적 문서 절대 경로 금지)이 있었다 | 계획 담당이 자리표시자 `<짧은 임시 루트>`로 고쳤다(이 판정 커밋). 산출물은 바꾸지 않았다 |
   | V-2 | 기술 부채 | 표 tsv의 분류 표기가 `가`와 `(가)`로 섞여 있다. G5 행 근거에 "공개" 접두가 없다 | 수락. 보고서 본문 표와 개수는 맞다. S1 인계에서 기계 처리할 때 정규화한다 |
   | V-3 | 비차단 | (가) 가운데 공개 시험 노드가 없는 16행 | (가)로 수락한다. 이식 대상이 아니고 공개 코드와 동작이 같다는 것은 위치 확인으로 봤다. 시험 공백은 공개 줄의 문제라 이 작업의 후속 기록으로만 남긴다 |

   B_OPS 확정: 서버 기준 73f31ef 전체의 비교 기준은 측정값 그대로다. failed 16쌍(= E_GD 12 + E_PUB 4)이고, 시간 제약 17노드를 뺀 1000노드 기준이다. 실측 근거는 `ops-full.nonpass.tsv`·`ops-full.results.tsv`이며, S1·S2는 이 기준으로 비교한다.

   시간 제약 목록 범위: 실제 대기가 1초 미만인 4노드도 목록에 둔다. 사용자 제약 "만료·대기 시험은 실제 시간으로 기다리지 않는다"는 대기 길이로 예외를 두지 않는다. 가짜 시계로 바꿀지는 S1 설계에서 정한다.

6. **기획설계로 넘긴 것(S1 설계 입력, 보고서 S0.8)**
   1. `test_google_bundle.py`는 D 판(64a20c7+ea3a703, `d27758c`)으로 이식한다. a609eb3의 `access` 1줄은 S2에서 키트 트리를 고를 때 정한다. v6 키트는 `access` 명부를 쓴다.
   2. **Google 개인 계정 해제**: 공개 c0fda0d는 서버의 `google-personal` 고정 분기를 `verified_by=='employee_binding'` 같은 자료 기반 흐름으로 이미 바꿨다(HAF-04: 문에 고정 연결 이름 없음). 이 흐름으로 옮겨지지 않은 서버 전용 계약은 다음이다.
      - `disconnect_mode=forget_account` 필수와 `--disconnect-mode forget_account` 전달(`connection_runtime`)
      - poll 세션 만료(900초)·시작 기기 결속
      - `PUBLIC_KEYS`의 `disconnect_mode`

      S1은 고정 이름을 되살리지 않는다. 연결 문서가 선언한 해제 방식(키트 선언)을 읽어 집행하는 방식으로 설계한다. `test_conn_manage.py`의 (a)(c)와 `test_google_disconnect.py`는 그 설계에 맞춰 계획 담당이 수락 시험으로 다시 쓴다.
   3. 사장 글 첨부 `files`: 코드, `test_owner_query.py` 기대값, 서버 전용 시험 2개를 한 묶음으로 이식한다. 이 기능은 공개 줄에도 없다(공개 가지 a05c456은 미반영). 공개 반영은 별도 후속으로 기록한다.
   4. `test_google_legacy.py`는 a609eb3 판(1e45a39)으로 이식한다. S1 worktree는 이 저장소의 worktree여야 한다(legacy hejo 커밋 `a3df84e4`가 `hejo-telegram-comments-groups` 가지에만 있다).
   5. `hejo-install` uninstall 순서 차이(G3-006)는 S1에서 공개 `test_install` 회귀로 판정한다.
   6. 방 묶음 시험 노드 수는 S1에서 측정한다. 보관 파일 입력 두 개가 필요하다.
   7. (라) G5-018·019(live `room` 프레임의 `revision` 주입)와 pr12 호환 시험: 공개는 welcome의 `revision`과 기록 `seq`로 개정을 다룬다. S1 설계에서 필요 여부를 판정할 때까지 패치 4종을 보존한다.

7. **미검증 범위와 남은 위험**
   - ⓑ의 (나)·(다) 전수 열람은 하지 않았다(위 4절 범위 한계).
   - 측정하지 못한 노드가 있다. `test_at_td_19`·`[http-timeout]`의 실제 대기는 제외 목록이라 재지 않았다. 방 묶음 시험은 S0 범위 밖이다.

8. **남은 조건(작업 전체)**: 원인 분류는 해당 없음(S0 단위의 결함 아님). 계획상 남은 단계는 다음이다.
   - S1 설계·인계: 위 6절 결정 반영, Google 해제의 자료 기반 설계
   - S1 이식과 검증
   - S2 격리 설치 검증과 독립 검토

9. **현재 명세 반영 요청**: 없음(S0은 제품을 바꾸지 않는다).

## 검증 판정: 397bab66 / S1 공개 tip 위 서버 전용 층 이식

1. **판정: S1 단위 완료. 작업 전체는 부분 완료이고 S2(격리 설치 검증·독립 검토)가 남았다.**

2. **검증 조건**
   - 교차 모델. 같은 대화 검토라서 `handoff-s1.md`·`impl-report.md` S1 절·실제 diff를 다시 읽었다.
   - 대상: 후보 브랜치 `hejo-server-line-20261202` HEAD `393c5d091485b17ce2bc84e44ba3b00111debb74`(c0fda0d 위 5커밋, `git status` 0건).
   - 배정 worktree에 변경이 없는 것은 인계서 9절(배정 worktree 미사용)대로다. 플러그인의 "변경 없음" 수집과 맞는다.

3. **설계 적합성(4.2): 적합.**
   - 해제 방식은 키트 행의 `disconnect_mode` 선언 하나를 원본으로 집행한다. 문 코드(시험 제외)에 `google-personal` 문자열은 0건이다(HAF-04, 사용자 제약).
   - 선언이 없는 행은 공개 동작 그대로다(`options` 없음).
   - 손잡이는 문이 발급한다. 키트 작업 id는 손잡이 튜플 안에만 있고 응답·감사에 나가지 않는다(수락 시험 단언). 기기·프로필 결속, 주입 시계 900초, 1회 취소, 재연결·해제 시 무효화가 handoff 01d 1~7과 맞는다.
   - `owner_message` `files`는 기록장 메타 읽기만 한다.
   - 새 칸·두 번째 원본은 없다. `app/`·`docs/`·`schemas/` 변경은 0이다(`git diff --stat c0fda0d HEAD -- app docs schemas` 출력 없음).

4. **직접 확인한 것**
   - 코드 diff 3파일(`adapter.py`·`connection_manager.py`·`connection_runtime.py`)을 전부 읽었다.
   - 이식 바이트 대조: `git diff --quiet 64a20c7 HEAD -- install 4파일` 종료 0. GD·방 묶음 11파일은 64a20c7 blob과 같고, `test_google_legacy.py`와 첨부 시험 3파일은 a609eb3 blob과 같다. `HEJO-GOOGLE-DISCONNECT.md`는 `1315ea7`이다. 수락 시험 2파일 SHA-256 앞 16자는 `4914874881968ac8`·`19121509a930622a`로 작성본과 같다.
   - 독립 집계기(S0 때 만든 JSONL 해석기)로 `full.report.jsonl`을 다시 셌다: 수집 1521 + 시간 제약 25 = 1546(collect 원본과 같음), passed 1505 / failed 16, 수집 오류·결과 없음·error·skipped 0. 비통과 16노드가 B_OPS(E_GD ∪ E_PUB)와 `diff` 0이다.
   - 노드별로 본 결과(모두 passed, skipped 0): 방 묶음 27, 참고 사진 통합 1, 첨부 2, 새 해제 수락 시험 21, `test_conn_manage` 23, `test_install.py` 52(uninstall 순서 회귀 at_hf_28·72 포함). GD는 failed 12 / passed 278이다.
   - 입력 확인: `full.gd-input-check.txt`에서 클론 HEAD `5fc52892…`, 파일 목록 SHA 같음, 보관 파일 SHA 앞 20자 `9a994e5df9974770b5ed`·`6b5de6410f5b4a18f36e`.
   - 결함 주입: inj1(선언 검사 삭제)은 failed 8 / passed 36, inj2(`files` 제거)는 failed 4 / passed 2로 둘 다 검출됐다. 종료 코드는 둘 다 1이다.
   - `scan_private`: c0fda0d와 S1 출력을 정렬 `diff`한 결과 0이다.

5. **지적과 처분**

   | # | 구분 | 내용 | 처분 |
   |---|---|---|---|
   | V-4 | 비차단(문서) | `impl-report.md` S1 절에 임시 루트 리터럴(S0의 V-1과 같은 종류) | 계획 담당이 자리표시자로 고쳤다(이 판정 커밋) |
   | V-5 | 비차단(설계 해석) | 만료된 손잡이로 취소하면 키트 `account_cancel`을 부르지 않고 TIMEOUT을 돌려준다(구현 담당 판단 요청 1) | 수락. 키트 작업도 자체 만료(키트 `AUTH_SECONDS`)가 있고, 문이 900초 뒤 키트에 대신 요청하면 결속이 풀린 뒤의 호출이 된다. 앱 쪽 결과는 실패로 같다 |
   | V-6 | 수락 | 목록 밖 2초 이상 20건 | S0과 같은 부류(가짜 시계 누적·파일·자식 프로세스). 실제 sleep 1초 이상은 없다 |
   | V-7 | 수락 | 커밋별 개별 시험은 S1-4·S1-5만 실행 | HEAD 전체 회귀와 묶음별 바이트 대조로 갈음한다. 중간 커밋은 설치·운영 대상이 아니다 |

6. **기획설계로 넘긴 것**
   - S2 설계: 후보 HEAD `393c5d0`으로 격리 `HERMES_HOME`에서 `hejo-release` → `hejo-install` → `--check`를 수행한다.
   - 키트 v6 트리와 5fc52892+CLI 트리 두 환경에서 GD를 판정하고, `test_google_bundle.py`의 `access` 1줄 반영 여부를 그때 정한다.
   - 비참여 모델로 독립 검토한다.
   - 공개 후속 기록(이 작업 밖):
     - 앱이 `disconnect_mode`를 보내는 기능
     - 해제 선언 집행·손잡이·첨부 `files`의 공개 줄 반영

7. **미검증 범위**: 실제 설치(격리 포함)와 v6 키트 트리 조합은 아직이다(S2).

8. **남은 조건**: S2 설계·실행·독립 검토, 그다음 운영 키트 6affdb96 반영과 서버 설치 계획.

## APP 판정 · hejo 0.2.14 공개 후보 P′ · 완료(푸시·게시 대기)

검토 대상: P′ `3eb97e1d7f3980b4394d034ebd287a610376fd9c`(부모 `c0fda0d` 하나, 트리 `921c6893` = 작업 브랜치 `b01c5c7`의 트리, 작성자 noreply). 인계 `handoff-app.md` 3판, 보고 APP.0–APP.7(`1914f58`·`5a6b44d`·`64e7186`).

**설계 적합성.**
- 화면 칸 하나만 바뀌었다(가운데 창 카드 두 작업, 앱 버전, 공개 문서).
- 서버 전용 층은 없다(사용자 결정 2026-12-02).
- 이식할 때 생긴 test.sh 충돌은 양쪽을 보존해 정리했다. TodoDrawerView에는 추가된 제품 줄이 없다.
- 연속 승인 시험은 이름 충돌 때문에 별도 파일(`DrawerApprovalHeightTests.swift`)로 두었으며, 이 처리를 수락한다.

**계획 담당 직접 확인(읽기).**
- `git diff f686dc3 P′`: 시험 2파일 3줄(버전 단언·메시지·주석)뿐이므로 APP.4의 pytest 결과(E_PUB 4쌍 차이 0)를 승계한다.
- `merge-base --is-ancestor github/main P′` 성공(`github/main` = `c0fda0d`).
- 릴리스 작업본: HEAD = P′, 미추적 0.
- 로그 `ship-logs-0.2.14/`:
  - `build.exit`·`test.exit`·`prepare.exit` 모두 0
  - test.log에 `AT-DW SUMMARY 13/13 PASS`, `APP_TEST_OK`
  - `scan-P2.txt`와 c0fda0d 정렬 출력이 같음
- `prepared.json`:
  - commit·tree = P′·`921c6893`
  - 0.2.14/16
  - size 7,300,289
  - sha256 `fff4a438…0b3d` = ZIP 실측과 같음

**[미실행].** AT-DW-08·14 기준 영상 픽셀 비교(기준 폴더 없음, 단언은 통과)와 실제 설치 화면 확인.

**판정.** 완료 · 조건 교차 모델(구현 Sonnet, 검토 Opus).
- 남은 것: 사용자 화면 푸시 승인(github/main ← P′), 그 뒤 사장이 직접 `hejo-ship publish --prepared`.
- 다음은 대체되어 게시하지 않는다: 이전 P `f686dc3`, `b7e3b904`, S2.13의 앱 ZIP.

### APP 게시 확인(2026-12-02)

- github/main = `3eb97e1d7f3980b4394d034ebd287a610376fd9c`(사장 직접 빨리 감기 푸시)
- 태그 `v0.2.14` = 같은 커밋
- 릴리스 `hejo 0.2.14`: Latest, 초안 아님
- 자산:
  - `hejo-0.2.14-arm64.zip`: 7,300,289바이트, sha256 `fff4a438…0b3d`(prepared.json과 같음)
  - `appcast.xml`: 972바이트
- 판정: 완료 · 교차 모델

## W1 판정 · hejo 0.2.15 공개 후보 P `686f7ef` · 완료(푸시·게시 대기)

검토 대상: P `686f7effc672a66e973abc81c17533834675f48a`(부모 `3eb97e1` 하나, 트리 `96369325` = 브랜치 `11804e5`의 트리, noreply). 인계 `handoff-w1.md` 1판, 보고 W1.1–W1.7(`0f7fc0a`).

**설계 적합성.**
- a: 행 선언을 따르고 id를 고정하지 않는다. 모르는 값은 보내지 않는다. 선언이 없으면 바이트 그대로다. 재인증은 유지된다.
- b: 공개 자르기 창을 쓴다. 기존 붙여넣기 확인 대화상자를 없앤 것(W1.7-2)은 자르기 창의 넣기·취소가 확인을 겸하므로 수락한다.
- c: `_record` 본문을 `_write_record` 하나로 떼고, 잠금을 가진 흐름은 `record_held`로 같은 본문을 쓴다. 두 경로가 갈라질 수 없어 수락한다(W1.7-1).
- d: 매 호출 확인하고 기억하지 않는다. 기존 시험 한 건의 기대 변경(W1.7-3)은 AC의 의도 그대로라 수락한다.
- e: 메모리 파생 색인이다. 원본은 journal이다.
- 서버 층은 공개에 없다. 공개 문만 있는 공항에서는 선언이 투영되지 않아 구판 프레임이 나간다. 이 비대칭은 서버 층을 공개에서 빼기로 한 결정의 결과이며, W2에서 확인한다.

**계획 담당 직접 확인(읽기).**
- 코드 diff 확인: a(`ConnectionsWindow.swift`·`ConnectionModels.swift`), c(`adapter.py`·`room_request_flow.py`), d(`room_request_service.py`)
- P의 부모·트리, 작업본 HEAD = P, 변경 0건. `github/main` = `3eb97e1`이며 빨리 감기다.
- `.build/w1/`:
  - `pfull.nonpass.tsv` = E_PUB 4쌍
  - 완전성 등식 성립(1208+25=1233)
  - `logs/` build·scan·prepare·test exit 모두 0
- test.log:
  - `AC-W1-a PASS`
  - `LOOPBACK PASS public`·`server-line`(서버 줄 문에서 0.2.14 프레임 `UPDATE_REQUIRED`, 새 프레임은 키트에 `--disconnect-mode forget_account`)
  - `APP_TEST_OK`
- `prepared.json`: commit P, 0.2.15/17, 7,300,516B, sha256 `4523693c…ac82` = ZIP 실측과 같다.

**[미실행].** 실제 서버에서 해제 실물 확인. W2에서 사용자가 직접 하거나 생략한다.

**판정.** 완료 · 교차 모델. 남은 것: 푸시(github/main ← P), 사장 `hejo-ship publish`, W2.

### W1 게시 확인(2026-12-02)

- github/main = 태그 `v0.2.15` = `686f7effc672a66e973abc81c17533834675f48a`(사장 직접 빨리 감기 푸시와 `hejo-ship publish`)
- 릴리스 `hejo 0.2.15`: Latest, 초안 아님
- 자산:
  - `hejo-0.2.15-arm64.zip`: 7,300,516바이트, sha256 `4523693c…ac82`(prepared.json과 같음)
  - `appcast.xml`: 972바이트

## W2a 판정 · 서버 문 후보 S′ `97646a8` · 완료(W2b 실제 적용은 사용자 승인 대기)

검토 대상: S′ `97646a8108f9e36604132745643334529fcc4af6`(브랜치 `hejo-server-line-20261202-w2`, `686f7ef` 위 8커밋). 인계 `handoff-w2.md` 1판, 보고 impl-report W2a 절(`29798b1`).

**설계 적합성(4.2).**
- 서버 층 7커밋은 충돌 없이 다시 얹혔다.
- 마지막 1커밋은 `app/scripts/test.sh` 3줄이다. 서버 층 트리에서는 자기 문을 server-line 모드로 시험하게 바꿨다. 제품·설치 파일은 바뀌지 않았으므로 수락한다.
- 키트는 바꾸지 않는다. 새 칸은 없고, 사장 칸에도 쓰지 않는다.

**계획 담당 직접 확인(읽기).**
- 작업본 HEAD = S′, 변경 0건. 기존 브랜치 `hejo-server-line-20261202`는 그대로다.
- `git diff 9047ebc 1772a53 -- gate install`과 `git diff c0fda0d 686f7ef -- gate install`은 index·@@ 줄을 빼면 같다. 서버 층은 유지되고 W1만 더해졌다.
- `.build/w2/logs/`:
  - `full.nonpass.tsv` 16줄 = S0 `ops-full.nonpass.tsv`(B_OPS) 정렬 diff 0
  - build·test·scan·e2e 종료 0
  - `scan-S.txt` = `scan-9047ebc.txt`
  - test.log `LOOPBACK PASS server-line` 2회
- `e2e.log`:
  - 검증기 분기 general
  - 갱신 → `--check` → 영수증·링크 = S′
  - 사장 칸 지문 불변
  - 되돌리기 → `--check` → 9047ebce, 전체 홈 차이 0
  - 실제 서버 관측(링크·설정 mtime·릴리스 목록) 처음과 끝이 같다
  - `W2A_E2E_OK`
- 참고: 같은 키트를 다시 apply하면 S′와 9047ebce 모두 `GOOGLE_COMPAT_DENIED`다. 회귀가 아니며, W2b는 키트 단계를 하지 않으므로 영향이 없다.

**판정.** W2a 완료 · 교차 모델. W2 전체는 W2b(실제 서버 문 교체)가 사용자 승인 대기라 부분 완료다. 푸시 대상은 없다(서버 줄은 공개 저장소에 올리지 않는 로컬 브랜치).

## W2b 판정 · 실제 서버 문 교체 9047ebce → S′ 97646a8 · 완료(실물 확인 2건 미실행)

검토 대상: 보고 impl-report W2b 절(`b6040d2`), 승인 범위 handoff-w2.md 5절(`23faf7d`).

**설계 적합성(4.2).**
- 승인 범위 안에서 실행됐다: 서비스 하나, 문만 교체, 키트 불변, 롤백 경로 보존.
- 새 칸이 없고, 사장 칸·설정도 바뀌지 않았다.

**계획 담당 직접 확인(읽기).**
- 문 링크: 루트 `plugins/hejo`와 프로필 5개가 모두 `97646a8108f9-room-w2/hejo/gate`를 가리킨다.
- 릴리스: `RELEASE` = `97646a8108f9e36604132745643334529fcc4af6`. 공용 릴리스 폴더는 16개이고, 롤백용 `9047ebce7944-room-s2`가 남아 있다.
- 게이트웨이: `launchctl print`에서 `ai.hermes.gateway` running, pid 82374(보고와 같다).
- 백업: `room-s2-97646a8108f9` 모드 0700.
- 증거 `.build/w2/ops/`:
  - `w2b-evidence.sha256` 대조 불일치 0
  - `apply.log`의 package·install·check·resume 모두 exit 0
  - 서비스·런타임 PID, 연결 프로필 6개

**실물 확인.**
1. 구글 행 해제 의미 투영: 확인함. 새 문이 실제 키트 status에서 `team:google-personal`의 `disconnect_mode=forget_account`를 투영한다(해제는 누르지 않음). 앱 화면 직접 확인은 [미실행]이고, 전송은 루프백 시험으로 대체 확인했다.
2. 방 요청 디스코드 미러: [미실행]. 실제 직원 턴과 디스코드 게시가 생기므로 사용자가 정한 방에서 확인해야 한다. 격리 시험은 통과했다.
3. 독립 검토 6: [미실행]. 대기열 상황이 생기지 않았다.

**판정.** W2 완료 · 교차 모델. 2·3은 사용자가 정할 때 실물로 확인할 남은 관측 항목이다. 서버 줄은 로컬 전용이라 푸시 대상이 없다.

## W4 판정 · 방 선반 사장 보기·직접 고정 · 공개 P `3546d2c`·서버 줄 S4 `a307916` · 완료(푸시·서버 설치 대기)

검토 대상: impl-report W4 절(`3a4f9e4`), 운영 결합 검증 `w3-room-catalog-05a-253f3adb/.build/05a-s4/`(키트 `e8bb5780`).

**설계 적합성(4.2).**
- 사장 보기만 쓰고 턴 보기는 문에 없다. 이는 design-followups 3절 결정과 같다.
- 고정은 방 기록 행의 `_meta.room_shelf_pins`에 저장한다. 판단 1을 수락한다. 통신 규격 해시가 바뀌지 않고, 레코드 종류도 늘지 않으며, 일반 방 편집이 고정을 구조적으로 보존한다.
- PUT은 사장 보기에 보이는 항목만 받는다. 실행 권한은 부여하지 않는다.
- 판단 2~8은 수락한다(DELETE는 CLI가 없어도 가능, 상한 100·200자, 리비전 방송, 용어, `deliver_start` 도우미 공유).

**계획 담당 확인(읽기).**
- 브랜치 `hejo-shelf-pins-public-20261202` AC 6커밋. 보고서 W4.4·W4.5: 공개 E_PUB 4쌍, 서버 줄 B_OPS 16쌍, test.sh 0, E2E `W2A_E2E_OK`, 포장 77항목 `d23cb2d4…`.
- 결합 검증 `joint.log`(50줄) `joint exit=0`:
  - 턴 없이 A 항목 반환, B에는 A 전용 0
  - 403·503, seq 불변, FD 14쌍 정리
  - PUT 204/403, DELETE 204
  - `[방 선반]`은 A에게만 붙음
- 키트 설치 경로:
  - 5→6 고정 전환은 `hermes-team-kit-deploy` 지문 차이로 거절된다.
  - 서버의 실제 상태(키트 6, `ec449e95`)에서 시작하는 6→6 일반 갱신은 통과한다.
  - 이 서버에는 고정값 갱신이 필요 없다. 새 5 공항용 고정값은 후속 항목이다.
- 운영 키트 후보 `e8bb5780`은 W3 main 후보 `1a15a815`의 자손이고, `origin/main` 위로 빨리 감기된다.

**[미실행].** 턴 보기 결합(문 미구현)과 실제 서버 실물 확인(W5에서 한다).

**판정.** W4 완료 · 교차 모델(구현 Sonnet·GPT, 검토 Opus). 남은 것: W5 서버 설치, 최종 푸시 명령.

## W5 판정 · 실제 서버 문 S4 + 키트 e8bb5780 설치 · 완료

검토 대상: impl-report W5 절(`a6f936f`), 인계 `handoff-w5.md`(`ad1642c`).

**설계 적합성(4.2).**
- 승인 범위 안에서 실행했다: 서비스 하나, 문, 키트 6→6 일반 갱신.
- 격리 리허설에서 복원 경로까지 확인한 뒤 적용했다.
- 사장 칸·설정은 바뀌지 않았다. 새 칸은 없다. 카탈로그 CLI는 키트 설치 경로에 새로 놓였다.

**계획 담당 직접 확인(읽기).**
- 문 링크: 루트와 프로필 5개 = `a307916eaad3-room-w5/hejo/gate`
- `RELEASE` = `a307916eaad3dc7799ed4f9859dfe94de57713c4`
- `launchctl print`: running, pid 63389
- `<HOME>/bin/hermes-room-catalog`: 0755, SHA `41cac7ff…`
- 백업 `room-w5-a307916eaad3`: 0700
- `apply.exit` 0, `w5-evidence.sha256` 대조 불일치 0

**[미실행].** 인증된 사장 보기 GET 200의 실물 확인. 기기 토큰이 앱 키체인에만 있어서 승인 범위 안에서는 할 수 없다. 사장이 앱 0.2.16에서 방 선반을 열면 같은 요청이 실행된다. 같은 지문 조합의 격리 결합 검증은 통과했다.

**판정.** W5 완료 · 교차 모델.

## 후속 전체 최종 판정(2026-12-02)

| 단계 | 결과 |
|---|---|
| 0.2.14·0.2.15 공개 | 게시 확인 |
| W2 서버 문(0.2.15 기반) | 설치 확인 |
| W3 운영 main 통합 | 검증 완료, 최종 후보 `e8bb5780`(origin/main 위 빨리 감기) |
| W4 0.2.16 방 선반 사장 보기·고정 | 검증 완료, 공개 P `3546d2c`, 서버 줄 S4 `a307916` |
| W5 서버 문 S4 + 키트 e8bb5780 | 설치 확인 |

- 남은 사용자 실행:
  - github main ← `3546d2c` 푸시, `hejo-ship publish` 0.2.16
  - 운영 origin main ← `e8bb5780` 푸시
- 후속(이번 범위 밖):
  - 턴 보기 문 구현
  - 새 5 공항용 A안 고정값 갱신
  - 실물 확인 3건: 사장 보기 GET, 디스코드 미러, 독립 검토 6
  - 05B·07B는 계속 보류한다.
- 판정: 완료(구현·설치), 푸시·게시는 사용자 실행 대기.

### 최종 게시·푸시 확인(2026-12-02)

- hejo 공개:
  - github/main = 태그 `v0.2.16` = `3546d2c793a6d51b4a495eacf5e406d88342e979`
  - 릴리스 `hejo 0.2.16`: Latest, 초안 아님
  - ZIP 7,303,562바이트, sha256 `685f4c1a…` = prepared.json
  - appcast.xml 972바이트
- 운영 저장소: origin/main = `e8bb5780c38f8ca9f5e5bdc1688b2de4335b5b38`
- 모두 사장 직접 빨리 감기 푸시와 `hejo-ship publish`로 반영됐다.
- 후속 전체 판정: **완료**(교차 모델).

## W6 판정 · 나중에 할 일 · 완료

검토 대상: impl-report W6 절(`6e12122`), 인계 `handoff-w6.md`(`f8574ad`).

- **처분.**
  - 턴 보기 문 구현은 해당 없음으로 닫는다.
  - A안 고정값은 다음 서버 문 설치 때 함께 넣는다(design-followups 4절).
- **W6-a 앱 교체.** 계획 담당이 직접 확인했다.
  - `/Applications/hejo.app` 버전 0.2.16, 프로세스 1개(pid 85606), 백업 존재
  - 보고 근거: ZIP SHA `685f4c1a…` 일치, codesign 통과, Ed25519 공개 키 검증 통과(`sign_update --verify`는 키체인을 읽으므로 공개 키 직접 검증으로 대체, 수락)
- **W6-b 방 선반 실물.**
  - 실제 앱 화면에서 방 하나·스레드 하나를 고르자 43행과 "고정" 단추 43개가 나왔고, 오류·빈 결과 안내는 없었다.
  - W5에서 [미실행]이던 "인증된 사장 보기 GET 200, 항목 1개 이상"을 충족한다. 문은 GET을 기록하지 않으므로 화면 관측으로 판정했다.
  - 고정 단추는 누르지 않았다.
- **W6-c.** [미실행·발생 없음]. W5 재시작 뒤 기록장에 새 행이 0건이라 방 요청 미러와 독립 검토 6을 관측할 사례가 없다. 격리 시험은 통과해 있다.
- **백업 처리.** 판정에 따라 `hejo-0.2.13-before-0.2.16-…app` 백업을 삭제한다(AGENTS.md 규칙).

**판정.** 완료 · 교차 모델. 남은 것은 사례가 생길 때 하는 관측 2건(읽기만)뿐이다.
