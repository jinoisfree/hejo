## 구현 인계: HEJO-SHELF-VIEW-20261128 TASK-01~05 (앱에서 가이드북·도구를 5세 말로 보기 + 직원 카드)

1. **받은 설계**: [handoff.md](handoff.md), [spec.md](spec.md), [tasks.md](tasks.md), [수락 시험](../../../tests/acceptance/HEJO-SHELF-VIEW.md). 기준: 공개 `github/main` `8d623e3`, 운영 문 줄 `3fa3461`, 운영 저장소 `bd34ee39`. 위험도 이번 범위 일반(전체 고위험), 필요 증거 수준 3, 운영 모드 교차 모델 연합개발. **TASK-06은 시작하지 않았다.**
2. **구현자 판단 상태**: TASK-01·02·03·04·05 **구현 완료**. 단 다음 두 가지는 판정 전에 계획 담당이 봐야 한다: 10절 F1(직원별 도구가 대부분 비어 보임)과 F2(조립 장부 보호 해시 5건이 어긋나 TASK-06 쓰기가 거절될 수 있음).
3. **변경 후 구조**(spec 0절 그대로, 새 칸·두 번째 원본 없음)
   - 원본: 가이드북 `SKILL.md` 앞머리 `metadata.hejo.easy`, 창고·도구 `pack.yaml` `easy`·`tool_easy`, 직책 칸 `guide.yaml` `easy`, Hermes 기본 것은 `hermes_facility/hermes_easy.json` 쪽지 하나.
   - 형식 검사는 `hermes_facility/easy_text.py` 한 곳(`problems()`)이다. 시험·`airport-check`·명령이 같은 함수를 쓴다.
   - 흐름: 원본 → `bin/hermes-shelf --json`(읽기만, `hermes_facility/shelf.py`) → 문 `gate/shelf.py`(엄격 검사·투영, 담아 두지 않음) → 앱 `ShelfModel` → `ShelfWindow`·`StaffCardWindow`(메모리만).
4. **더한 것 / 뺀 것**(커밋은 13절)
   - **TASK-01(운영 team-kit)**: `easy_text.py`·`shelf.py`·`hermes_easy.json`(빈 틀)·`bin/hermes-shelf`. `core_toolsets.declarations`는 `guide.yaml` 키를 `{core_toolsets} ⊆ 키 ⊆ {core_toolsets, easy}`로 넓힘(다른 키는 계속 `invalid_declaration`). `core_toolsets`에서 본체 위치·도구 표 읽기를 함수로 나눔(`hermes_source`, `builtin_toolset_table`). `pack_selection`은 `read_packs(directory)`·`selected(..., available=)`로 홈을 지정해 읽게 함(`generate_catalog` 출력은 그대로). 시험은 `tests/shelf_home.py`(가짜 홈)·`test_shelf_easy.py`·`test_shelf_list.py`, 입구 계약은 기존 `tests/test_gateway_entrypoints.py`에 `shelf` 한 줄씩 더함.
   - **TASK-02(내용)**: 우리 가이드북 39권(`SKILL.md` 39개), 창고 칸 12·도구 67(`pack.yaml` 12개, `ego_browser`는 JSON 모양·`mac_apps`는 한 줄 흐름 모양이라 각 모양 그대로 키를 더함), 직책 칸 6(`guide.yaml`), 기본 도구 묶음 12·Hermes 기본 가이드북 58(쪽지). `catalog.json`은 `generate_catalog()`로 다시 생성. `airport-check`에 `shelf-easy` 항목 연결. 사장 훑어보기 표 `docs/changes/HEJO-SHELF-VIEW-20261128/easy-review.md`(운영 저장소 브랜치에 커밋, 원본에서 자동 생성한 표 232줄).
   - **TASK-03(공개 문)**: `gate/shelf.py`(실행·검사·투영·공유), `gate/command.py`(deadlines와 shelf가 같이 쓰는 하위 프로세스 실행: 시간 제한·출력 상한·환경·정리), `gate/deadlines.py`는 그 위로 통합(사본 `_capture` 본문·`_reap` 삭제), `server.py`에 `shelf` 분기, `schemas/hejo-wire-v1.json`에 `shelf`·`shelf_status`·`shelf_document`(+하위 정의, 공식 원본), `gate/README.md` 단락, 시험 `tests/acceptance/test_shelf.py`.
   - **TASK-04(공개 앱)**: `ShelfModel.swift`·`ShelfWindow.swift`·`StaffCardWindow.swift`(AppKit만), 메뉴 막대 메뉴 "내 캘린더" 아래 "가이드북·도구"(`AppDelegate.showShelf`), 직원 우클릭 메뉴 맨 위 "직원 카드", 컨트롤러가 `shelf_status`·ref 있는 `error`를 받아 모델에 넘김. 앱 0.2.13(빌드 15). 시험 `app/Tests/ShelfTests.swift`.
   - **TASK-05(운영 문 줄)**: 공개 `f6612a5`의 `gate/`·`schemas/`·`gate/README.md`·`tests/acceptance/test_shelf.py`를 `3fa3461` 위에 3-way로 옮김(충돌 없음, 규격 해시 고정값 한 줄만 손으로 맞춤. 결과 규격 해시가 공개판과 같다 `f3473f4f…0640`).
5. **설계와 달라진 점**(승인된 것은 없고, 모두 구현 판단이며 되돌릴 수 있다)
   - D1 **Hermes 스킬 목록 계산**: spec 4.3은 "Hermes 공개 함수로 그 직원 홈에서 계산"이라고만 했다. `tools.skills_tool._skill_catalog`를 써 봤더니 `load_config()` → `ensure_hermes_home()`이 직원 홈에 `SOUL.md`와 `backups/config/…good…`을 **만들었다**(시험에서 발견). 읽기 전용 약속이 깨지므로 `agent.skill_utils`의 공개 조각(`get_disabled_skill_names`·`get_skill_search_roots`·`iter_skill_index_files`·`resolve_skill_catalog`·`skill_matches_*`)으로 같은 순서를 다시 짠 작은 하위 프로세스 스크립트를 썼다(`shelf.py` `_SKILL_LIST`). 시험 `test_the_skill_list_is_the_one_hermes_itself_shows…`가 복사본 홈에서 `_find_all_skills`와 이름 목록이 같음을 확인한다. Hermes가 갱신되어 이 조각의 모양이 바뀌면 이 한 곳을 고친다.
   - D2 **직원별 Hermes 시작이 느림**: 직원 6명을 차례로 시작하면 약 17초(문 제한 20초에 위험)라 `ThreadPoolExecutor`로 병렬 실행했다(실제 약 5.6초).
   - D3 **`airport-check` `shelf-easy`는 저장소 원본(`<저장소>/hermes`) 기준**이다(spec은 "airport-check 항목으로 연결"만 정했다). 설치 홈(`~/.hermes`) 기준으로 두면 이 커밋이 들어간 뒤 서버 반영(TASK-06) 전까지 실서버 모드 `./airport-check`와 `tests/test_airport_maintenance.py`가 `ImportError`로 실패했다(실제로 봤다). 저장소 원본은 `./sync`·배포로 설치 홈에 따라온다.
   - D4 **TASK-04 시작점**: handoff는 PROFILE-FIX 앱 변경이 시작점에 없으면 멈추라고 했다. 착수 때 PROFILE-FIX 공개 브랜치에는 이미 커밋 `d8336b4`(앱 0.2.12/14)가 있었으므로(작업 폴더에 `PetSettingsWindow.swift`·`OwnerProfileTests.swift` 변경 2개가 남아 있음 = V-1·V-3 보완 진행 중으로 보인다) 그 커밋을 내 공개 브랜치에 병합 커밋(`3b7147a`)으로 합친 뒤 TASK-04를 했다. 겹치는 파일(`ConversationView.swift`·`Info.plist`)은 추측으로 합치지 않았고 병합 뒤 위에 쌓았다. PROFILE-FIX가 나중에 더 커밋하면 다시 병합해야 한다(내 변경과 `PetSettingsWindow.swift`·`OwnerProfileTests.swift`는 겹치지 않는다).
   - D5 **기존 시험의 기대값을 바꾼 곳**(수락 시험이 아니라 다른 작업의 고정값이다. 새 항목·새 판 때문에 필연적이며 의미는 그대로다): `tests/acceptance/test_slack_move_gate.py` 규격 해시 고정값(정의 추가만, 주석 한 줄 추가. 공개·운영 줄 모두), `app/Tests/Task17Tests.swift` AT64(메뉴 막대 항목 순서에 "가이드북·도구" 추가)·AT67(직원 우클릭 메뉴 맨 위에 "직원 카드"+구분선 추가), `app/Tests/PictureCropTests.swift` AT-PF-18과 `tests/acceptance/test_ship.py`(판 번호 0.2.12/14 → 0.2.13/15). 수락 시험 `AT-SV-01~28`의 기대값은 하나도 바꾸지 않았다.
   - D6 **`Connection.deadline_waiters` → `command_waiters`**로 이름을 바꿨다(shelf 대기도 담게 되어 이름이 거짓이 되므로).
   - D7 **`connection_runtime.py`의 하위 프로세스 실행은 통합하지 않았다**: stdin 파이프·원문 입력이라 같은 규칙이 아니다(spec 4.7은 deadlines만 통합 후보).
6. **6절 형태를 쓴 곳과 이유 / 남긴 임시 코드**: 없음. `_SKILL_LIST`는 D1의 의도된 재구성이다(제거 조건: Hermes가 읽기 전용 목록 함수를 공개하면 그것으로 교체). 임시 코드·`xfail`·`skip` 없음.
7. **변경 성격**: 의미 변경(새 기능). team-kit은 동작 보존 비교를 했다.
   - AT-SV-05: 운영 홈 읽기 전용 `hermes-config-assemble --check` 전(`~/.hermes/bin/…`) 대 후(후보 코드를 `--root ~/.hermes --library <후보> --guides <후보>`로 실행): 둘 다 `{"checked": 6, "differences": []}`, 종료 0, 차이 없음.
   - AT-SV-06: 렌더링한 47개 `SKILL.md` 전부에서 Hermes `parse_frontmatter`의 `name`·`description`·`metadata.hermes`·키 집합이 같고(`hejo`만 추가), 직원별 Hermes 스킬 개수(dark-jarvis 23, default 1, jang-chen 3, raccoon-dude 1, tiny-hippo 19)가 전후 같다.
   - 증거 파일은 운영 worktree `.build/shelf/evidence/`(`config-check-*.txt`, `at06.txt`, `lint-base/new.txt`).
8. **시험**: 추가한 시험과 보호 계약은 다음과 같다.
   - `test_shelf_easy.py`(18): 형식 규칙과 빠짐 검사(AT-SV-02, 결함 8종 각각 그 파일·이름이 메시지에 있음, Hermes 기본 가이드북 쪽지 누락은 통과), 카탈로그·`selected()`·`PackContext` 불변(AT-SV-03), `declarations` 호환과 모르는 키 거절(AT-SV-04), 실제 트리 완전성(AT-SV-01).
   - `test_shelf_list.py`(11): 손으로 쓴 기대 문서(AT-SV-07), 경로 없음·재실행 바이트 같음·홈에 파일이 생기지 않음(AT-SV-08), 오류 한 줄(AT-SV-09, 5종), 설치 입구 실행, Hermes 자신의 목록과 이름이 같음.
   - 루트 `tests/test_shelf_airport_check.py`(1), `tests/test_gateway_entrypoints.py`에 `shelf` 입구 계약.
   - 공개·운영 `tests/acceptance/test_shelf.py`(27): AT-SV-10~15(정상·투영, 명령 없음/권한 없음, 종료 1·시간 초과·1 MiB+1·JSON 아님, 위반 문서 16종, 공유 실행 1회·연결 하나 끊겨도 다른 연결 답, 담아 두지 않음, 로그에 글·직원 id 없음, 규격 예시와 키 빠진 예시).
   - 앱 `ShelfTests.swift`: AT-SV-20~28(메뉴 위치와 프레임 수, 행 모양·출처 표시·쉬운 설명 준비 중, 직원 고르기·사진 누르기, 카드·한 창·알 수 없는 직원, 네 가지 상태 문구와 낡은 답 무시, shelf 외 프레임 0·저장 0, 판 번호, 잘림 없음 검사 + 캡처 4장).
   - **mutation check**: team-kit 4건(제목 한도 16, `guide.yaml` 아무 키 허용, 필요 팩 확장 제거, Hermes 출처 판정 제거)과 문 3건(서비스 직원 거름 제거, 공유 실행 제거, 참조 검사 제거)을 일부러 넣어 시험이 실패함을 확인하고 원복했다. 앱 쪽 mutation은 생략(빌드·실행 한 번이 약 6분이고, 상태 문구·ref 무시·저장 0·한 창은 같은 시험의 부정 단정이 이미 잡는다).
   - 지우거나 합친 시험: 없음.
9. **실행한 검증과 도달 수준**(수준 3: 실제 코드·가짜 홈 시험, 운영 홈 읽기 전용 실행. 증거 위치는 각 worktree `.build/shelf/`)
   - 운영 team-kit(`hermes-hejo-jino-shelf-20261128`): `hermes/plugin-store/team-kit` 전체 pytest 기준 `bd34ee39` = 5605 통과·11 실패(Google/hna/live_soul 환경성), 후보 = 5635 통과·10 실패(기준 실패의 부분집합). 루트 `tests` 기준 525 통과 → 후보 531 통과. `./airport-check --snapshot .` 전 항목 PASS(`boundary 80`, `shelf-easy 0`). 개인값 검사: `hermes-skill-assemble` 원본 lint가 기준과 같은 7건(새 지적 0), 쪽지 0건. 로그 `baseline-teamkit.log`·`after-teamkit.log`·`baseline-root.log`·`after-root.log`.
   - 운영 홈 읽기 전용 실행(AT-SV 의도): 후보 코드 + 실제 홈의 직원·서가 장부·설정·Hermes를 가리키는 임시 덮개 홈(심볼릭 링크)으로 `hermes-shelf --json` 실행. 종료 0, 5.6초, 45,626바이트, 칸 18·도구 67·기본 도구 묶음 12·가이드북 101(우리 선반 38 / Hermes 기본 56 / 직원이 만든 7)·직원 6. 실행 전후 실제 홈의 `skills/`·프로필 최상위·`config.yaml` 변화 0(`live-before.json` = `live-after.json`). **`easy:false` 개수: 우리 선반 0, Hermes 기본 0, 칸·도구·기본 도구 묶음 0, 직원이 만든 7**(`ego-browser`·`hippo-document-formats`·`hippo-procedures`·`jarvis-action-items`·`jarvis-media-making`·`jarvis-monitoring-and-alerts`·`jarvis-secretary-boundaries` — 설계상 쉬운 설명이 없는 항목). 우리 선반은 원본 `SKILL.md`에서 읽으므로 서버 조립 전에도 0이다. 같은 출력을 후보 문 검사(`gate.shelf.public_document`)가 받아들인다(48,459바이트로 투영). 로그 `live-shelf.json`(추적 안 함), `live-shelf-summary.txt`.
   - 공개 문·앱(`hejo-shelf-public-20261128`): 문 pytest(`gate/tests`·`tests/acceptance`) 기준 `github/main` = 708 통과·6 실패, 후보 735 통과·6 실패(같은 6건, 시험 중 불안정한 `test_discord.py::test_at_hd_46…` 한 번 실패, 단독 3회는 통과). 앱 `unit()` 전체 통과(새 시험 포함). `app/scripts/test.sh` 단계를 하나씩 따로 돌린 결과(후보): 통합 단위·`network`·`conversation`·`pictures`·`thread`·`card_done`·`result_done`·`workspace`·`bubble_reply`·`home_room`·`rooms`·`composer_target`·`downloads`·`web_pane`·`review55`·`hooks`·`owner_status`·`picture_crop`·`connections`·`sidebar` 모두 0, `OwnerProfileTransport.sh`만 1(기준도 1, 둘 다 pytest의 유닉스 소켓 경로가 길어서 서버가 안 뜨는 환경 문제). 기준은 같은 단계에서 `card_done`도 1이었다(불안정). `scripts/scan_private.py`(Hermes 런타임 Python) 종료 0, 기준과 지적 같음. 캡처 `shelf-light/dark.png`·`card-light/dark.png`는 `.build/shelf/`에 있고 직접 열어 글자 잘림·겹침이 없음을 눈으로 확인했다.
   - 운영 문 줄(`hejo-shelf-ops-20261128`): 기준 `3fa3461` = 760 통과·5 실패·211 오류(Google 번들 시험, 환경성), 후보 787 통과·같은 5 실패·같은 211 오류 → **새 실패 0**. `scan_private.py` 종료 0.
   - 정적 분석: `airport-check`와 개인값 검사(위). 하위 에이전트는 쓰지 않았다(직접 구현, 모델 claude-sonnet-5-5).
10. **미검증 범위와 남은 위험·발견**
    - **F1(중요, 설계와 현실이 어긋남 — 계획 담당 결정 필요)**: spec REQ-SV-02.AC-01은 직원의 도구를 "출입증 중 팩 칸의 도구와 `selected()`로 넓힌 필요 팩의 도구"로 정했고 AT-SV-07도 그렇게 고정했다. 실제 운영 명부는 직원 5명의 출입증이 직책 칸(`work`·`personal`·`doctor`·`wiki`·`standby`)뿐이라 팩 도구가 0이고(흑우만 `sns` 칸으로 2개), 앱 직원 카드의 "꺼낼 수 있는 도구"는 Hermes 기본 도구 묶음만 보이게 된다. 실제로는 도구가 `config.yaml`의 `packs.enabled`(없으면 전체)와 다른 정책으로 거른다. 구현은 spec 그대로(수락 시험 보존). 선택지 (a) 그대로 둠(사장 확인 AT-SV-51 때 놀랄 수 있음), (b) 직원 도구 = 그 직원 `packs.enabled`(없으면 플랫폼에서 쓸 수 있는 모든 팩), (c) 직책 칸에 도구 팩 연결을 선언하는 새 원본. 권고: (b)이며 AT-SV-07·AC 수정이 필요하다(구현이 정하지 않았다). "모든 직원" 보기의 도구 목록은 67개 전부를 보여 주므로 도구를 볼 수 있다는 목적은 지켜진다.
    - **F2(TASK-06 선행 조치)**: 조립 장부 `owner/skill-assembly.yaml`의 보호 해시(sha256)는 "지금 설치된 파일의 해시"여야 `--write`가 덮어쓴다. 실제 설치본과 어긋난 항목이 143개 중 7개이고, 그중 `SKILL.md`는 5개다(`jang-chen`의 `operations/jang-chen-diagnosis`, `tiny-hippo`의 `hippo/hippo-decision-log`·`hippo-fill-template`·`hippo-notion`·`hippo-work-sources`; 참조 문서 2개는 내용이 안 바뀌어 무관). 원본 `SKILL.md`에 쉬운 설명을 더했으므로 이 5개는 TASK-06의 `hermes-skill-assemble --write`가 "조립 기준 뒤 변경됐다"로 거절한다(`--check` 기준 설치본은 렌더링 결과와 같으므로 해시만 낡음). TASK-06에서 `--write` 전에 그 5개의 `sha256`을 설치본 해시로 맞추고, 쓴 뒤 모든 변경 항목을 새 해시로 갱신해야 한다(선례 `2894058b`). 이번에는 장부를 건드리지 않았다.
    - F3: 기존 `employee-google-workspace`(Google 연결이 있는 직원에게 조립기가 장부 밖에서 더하는 항목)는 지금 설치되어 있지 않아 목록에 없다. 설치되면 장부에 없어 "직원이 만든"·쉬운 설명 준비 중으로 보일 수 있다(원본에는 쉬운 설명이 있음). 필요하면 출처 판정에 이 한 이름을 더한다.
    - F4: 운영 `./airport-check`(설치 홈 기준 조립 검사 등)는 이번에 서버를 바꾸지 않아 영향 없음. `shelf-easy`는 저장소 원본 기준(D3).
    - 미검증: 실제 게이트웨이 재시작·설치된 문 탐침(AT-SV-40~43), 사장 훑어보기(AT-SV-50)·새 앱 확인(AT-SV-51). 앱 시험은 실제 마우스 입력이 아니라 같은 동작을 부르는 호출로 눌렀다(사진은 `activate()`, 새로 고침은 `performClick`).
    - 환경: 문 시험은 임시 폴더 경로가 길면 유닉스 소켓이 안 열려 347건이 오류가 된다. `--basetemp=/tmp/…`처럼 짧게 줘야 한다(기준·후보 모두 이렇게 돌렸다). 앱 `OwnerProfileTransport.sh`도 같은 원인으로 둘 다 실패한다.
11. **범위 밖에서 발견한 기술 부채**: `gate/connection_runtime.py`에 별도의 하위 프로세스 실행이 남아 있다(D7). `ConnectionsWindow`는 SwiftUI 예외 화면이고 이번 창들은 AppKit이다. `hermes-skill-assemble`의 직원별 보호 해시는 설치본과 자주 어긋난다(F2). 문 시험 환경(임시 경로 길이)은 `scripts/test.sh`에 `--basetemp`가 없어 서버가 안 뜰 수 있다.
12. **검증 역할이 특히 봐 줬으면 하는 곳**: (1) F1 판단. (2) `shelf.py`의 `_SKILL_LIST`가 Hermes 자신의 목록과 같은지(복사본 홈 비교 시험 하나뿐). (3) `gate/command.py`로 합친 `Deadlines` 동작 보존(기존 `test_deadlines.py`·`test_deadline_close.py` 통과, 로직은 같은 코드를 옮김). (4) `public_document`의 참조·중복·상한 검사가 4.2 규칙을 다 담는지. (5) 앱 `ShelfRowView`의 줄 구성과 상태 문구가 spec 3절과 글자 그대로인지(시험이 문구를 literal로 단정). (6) D4 병합 커밋이 PROFILE-FIX 판정 흐름에 문제 없는지.
13. **검토 대상 코드 상태**(푸시하지 않음, 전부 로컬 브랜치)
    - 운영 team-kit: 저장소 `hermes-hejo-jino`, worktree `../.worktrees/hermes-hejo-jino-shelf-20261128`, 브랜치 `hermes-hejo-jino-shelf-20261128`(시작 `bd34ee39`). TASK-01 `11b00535f889d5f56963d81289e40dd713d8a443`, TASK-02 `c0f56aca7fb38cbccc9c774880814677f91cf393`(HEAD).
    - 공개: 저장소 `hejo`(`github` 원격), worktree `../.worktrees/hejo-shelf-public-20261128`, 브랜치 `hejo-shelf-public-20261128`(시작 `github/main` `8d623e3`). TASK-03 `f6612a5c5df35d8bdbb078de902d53da9339cc87`, PROFILE-FIX 병합 `3b7147a7bd322deed18bcd30e201b5047c28f297`(부모 = TASK-03과 `d8336b4cd22b22cea4007a925626b42ec12107f7`), TASK-04 `4366112c9a229bf635f6a30d782d7af618f5e400`(HEAD).
    - 운영 문 줄: 저장소 `hejo`, worktree `../.worktrees/hejo-shelf-ops-20261128`, 브랜치 `hejo-shelf-ops-20261128`(시작 `3fa3461fe95f0039428310f85aa206da885fd024`). TASK-05 `392c23f8c8cdd57935717d67b05f5d0d1f49ccd9`(HEAD).
    - 서버·운영 홈에는 아무것도 쓰지 않았다(조립 `--write`·문 설치·재시작·`./sync`·push 없음). 임시 기준 worktree와 `/tmp` 임시 폴더는 지웠다. 이 보고서는 개발 `main`에만 커밋한다.

---

## 보완 1: TASK-01b(F1·V-2)·V-3 (2026-11-29, 판정 1 뒤)

1. **받은 지시**: handoff.md [보완 인계 1], verdict.md V-1~V-3, spec 2판 REQ-SV-02 AC-01, AT-SV-07b. 위험도 일반, 증거 수준 3. 서버·운영 홈 쓰기·`--write`·문 설치·재시작·`./sync`·push 없음. TASK-06은 시작하지 않았다.
2. **상태**: TASK-01b와 V-2는 **구현 완료**, V-3(PROFILE-FIX 병합과 앱·문 재시험)은 **완료**. 계획 담당이 결정해야 할 새 쟁점은 아래 8절의 두 가지(플러그인 두 개의 합집합, 잘못된 팩 설정이 목록 전체를 막는 것)뿐이다.
3. **TASK-01b 변경(운영 team-kit, 브랜치 그대로)**: 커밋 `457f8d41f5510754684ad777ce51c98b97888b06`(`c0f56aca` 위).
   - **규칙을 복사하지 않고 실행 쪽 객체를 그대로 부른다.** `shelf.registered_tools(profile_home, packs)`가 직원 홈마다 `pack_selection.scoped_context`(팩 설정 해석 + 사장 명부의 앱 허용 `AppContext`)를 만들고, 팩 선언의 모든 도구 이름을 `register_tool`에 제안한 뒤 통과한 이름만 적는다. 팩 설정이 없으면 모든 팩이라 `PackContext(모든 팩)`로 감싼다(플랫폼 제외는 `PackContext`가 한다). `tool_granted(...) is False`는 `AppContext.register_tool`이 거른다.
   - **동작 보존으로 뽑은 부분**(기본값은 그대로): `app_registry.runtime_context(context, home=None)`, `pack_selection.scoped_context(context, home=None, packs=None)`, `PackContext(..., packs=None)`. `None`이면 이전과 같이 실행 중인 호스트 홈과 설치된 `catalog.json`을 쓴다. 기존 team-kit 시험이 전부 그대로 통과한다(아래 9절).
   - **읽기 전용**: 호스트 쪽은 `_Host` 기록기가 대신한다. 설정은 직원 `config.yaml`의 `plugins.entries.<플러그인>.settings`를 읽기만 하고, 등록은 이름만 기록한다. 시험이 앞뒤 파일 목록·수정 시각·크기를 비교한다(AT-SV-08도 그대로).
   - 게이트웨이를 띄워야만 계산되는 부분은 없었다(멈춤 조건 해당 없음).
   - **V-2**: 이름 규칙 밖 스킬을 건너뛰는 동작은 유지하고 이유를 `shelf.py` 주석에 적었다(게이트가 규칙 밖 이름이 있는 문서를 통째로 거절하므로, 이상한 이름 하나가 목록 전체를 가리지 않게 한다. 문서 모양 v1에는 건너뛴 개수를 실을 자리가 없다). `test_a_skill_name_the_gate_would_refuse_is_left_out_not_the_whole_list`가 이 동작을 고정한다.
4. **시험**(`tests/test_shelf_list.py`, 수락 시험 명세 파일은 건드리지 않음)
   - AT-SV-07 도구 기대값만 2판 규칙으로 고쳤다: 두 직원 모두 팩 설정이 없으므로 beta의 도구는 `[]` → `[one_a, one_b, two_a]`. 설명 문장도 같이 고쳤다.
   - **AT-SV-07b** 새 시험 3개: ① 가짜 홈 직원 3명(C 팩 설정 없음, D `enabled`=팩 1개가 다른 팩을 requires, E 팩 설정 + 사장 명부 `apps: []`로 `notes_read` 거절)의 손으로 쓴 기대(C 5개, D 3개, E 4개)와 앞뒤 파일 불변. ② 같은 가짜 홈을 플러그인이 시작할 때 쓰는 순서(`runtime_context` → `get_config('packs')` → `PackContext` → `register_tool`)로 시험 안에서 따로 돌린 결과와 직원별로 같음(두 플러그인 모두). ③ 쓸 수 없는 팩 설정(없는 팩 이름·깨진 YAML)은 `invalid_pack_selection`·`invalid_config` 한 줄 오류로 멈춤.
   - 설치된 명령 시험(`test_the_installed_command_prints_the_same_document`)은 `app_registry`가 `hermes_packs.mac_apps`를 가져오므로, 가짜 홈 라이브러리에 `hermes_packs/__init__.py`와 `mac_apps/`(`pack.yaml` 제외)를 복사하도록 고쳤다. 실제 설치본은 이미 가지고 있다.
   - 변이 시험(일부러 넣고 실패를 확인한 뒤 원복): M1 모든 팩 도구를 통과시킴 → 2 실패, M2 등록 결과를 비움 → 4 실패, M3 명부 허용(`AppContext`)을 우회 → 2 실패, M4 이름 규칙 건너뛰기 제거 → 1 실패.
5. **운영 홈 읽기 전용 `hermes-shelf --json`**(후보 코드 + 실제 직원·명부·설정·Hermes를 가리키는 임시 덮개 홈, `shared`·`roles`는 후보 원본). 종료 0, 약 4.4초, 50,704바이트(게이트 투영 53,794바이트로 `public_document`가 받아들임). 칸 18·도구 67·기본 도구 묶음 12·가이드북 101(우리 선반 38 / Hermes 기본 56 / 직원이 만든 7)·직원 6. `easy:false`는 직원이 만든 7권뿐(변화 없음). 실행 전후 실제 홈의 `skills/`·프로필 최상위·`config.yaml` 변화 0. 로그 `.build/shelf/live-shelf-1b.json`(추적 안 함)·`evidence/live-before-1b.json`·`live-after-1b.json`.

   | 직원 | 출입증 | 도구(이전 → 지금) | 가이드북 | 기본 도구 묶음 | 근거 |
   |---|---|---|---|---|---|
   | default | wiki | 0 → **67** | 59 | 3 | 팩 설정 없음 → 모든 팩 |
   | dark-jarvis | personal | 0 → **21** | 40 | 11 | 팩 설정 `native-tools·files-docs·notion·notes`(+필요 팩) |
   | tiny-hippo | work | 0 → **63** | 25 | 9 | 팩 설정 없음, 명부 앱 허용으로 4개 거절(`ego_browser`·`file_link`·`mac_app`·`messages_direct_lookup`) |
   | jang-chen | doctor | 0 → **67** | 4 | 5 | 팩 설정 없음 → 모든 팩 |
   | black-cow | customers·sns | 2 → **17** | 56 | 2 | 팩 설정 `files-docs·cctv` |
   | raccoon-dude | standby | 0 → **29** | 57 | 2 | 팩 설정 `mac-apps·native-tools·ego-browser·notes·calendar·files-docs` |

   F1은 해소됐다(모든 직원의 도구 목록이 비어 있지 않다).
6. **V-3(공개 worktree)**: `hejo-profile-fix-public-20261128` 현재 tip `8efaf34`(`d8336b4`·`1edbdf9`·`8efaf34`)를 병합했다. 병합 커밋 `ab5e6fd`(`4366112` 위). 충돌은 `app/Tests/PictureCropTests.swift` 한 곳(AT-PF-18 판 번호 확인 줄)이었고 의도 판단이 필요 없는 기계적 정리다: 내 쪽 `0.2.13`/`15` 확인 줄을 유지하고 PROFILE-FIX가 새로 더한 `try pictureCropUITests()` 호출을 살렸다. `PetSettingsWindow.swift`·`OwnerProfileTests.swift`는 충돌 없이 합쳐졌다. 문·`schemas/`·쉬운 설명 관련 코드는 병합 외에 바꾸지 않았다.
7. **발견한 환경 문제(보고)**: Hermes 파이썬에서 `gateway.run`을 처음 가져오는 순간 Hermes가 스스로 "source-update dependencies"를 마치려 하는 메시지(`Resolving/Installing Python dependencies`)가 나왔고, 그 상태의 `pytest` 프로세스가 `test_owner_query.py::test_receive_exposes_same_message_id_in_real_gateway_context`에서 조용히 죽었다(출력 없이 종료 1, 두 번 재현). 이후 모든 실행에 `HERMES_DISABLE_LAZY_INSTALLS=1`을 줘서 막았고, 그 뒤 같은 시험은 0.5초에 통과했다. **내가 한 쓰기가 아니라 Hermes 자체 동작이지만, 이 가져오기 한 번에 Hermes 런타임 환경의 의존 패키지를 Hermes가 설치했을 가능성이 있다**(`~/.hermes/installs/9cbdaddabb27b1ce`의 수정 시각이 그 시각이다). 홈의 설정·직원·장부 파일은 아니다. 앞선 실행에서 같은 일이 없었던 이유는 확인하지 못했다. 시험 지시서에는 항상 `HERMES_DISABLE_LAZY_INSTALLS=1`을 명시하는 것이 안전하다.
8. **결정이 필요하거나 판정이 봐야 할 점**
   - **두 플러그인의 합집합**: 도구는 `team-kit`·`team-delegation` 두 플러그인 중 한쪽이라도 등록하면 센다(어느 플러그인이 어느 도구를 등록하는지 코드가 정하므로). 운영 설정은 두 플러그인이 같은 팩 목록을 쓰고 있어 합집합과 한쪽 계산이 같다. 서로 다른 팩 설정을 쓰게 되면 합집합이 더 넓게 보일 수 있다.
   - **쓸 수 없는 팩 설정이면 목록 전체가 멈춘다**: 직원 한 명의 `packs.enabled`가 없는 팩 이름이거나 `config.yaml`이 깨졌으면 `{"error":"invalid_pack_selection"}`/`invalid_config`로 문서 전체가 나오지 않는다(AC-05 "부분 문서는 없다"를 따랐다). 그 직원은 실제 플러그인 등록도 실패하므로 사장이 알아야 할 일이지만, 앱에서는 "목록을 가져오지 못했어요"로만 보인다. 직원 하나만 빼는 쪽이 낫다면 다시 정해 주면 된다.
   - `enabled: []`(빈 목록)는 실행 쪽 그대로 팩 도구 0개다(`{}`/없음과 다름). 지시서의 "비면 모든 팩"은 설정이 비어 있는 경우(`{}`)로 해석했다.
   - `tool_granted`가 파일 도구(`files.HANDLERS`)를 판단할 때 `owner/vault.yaml`의 `apps` 범위를 읽는다(실행 쪽이 같은 일을 한다). 출력에는 금고 값이 없고 읽기만 한다.
9. **실행한 검증과 도달 수준**(수준 3, 증거는 각 worktree `.build/shelf/`)
   - team-kit 전체 pytest(`c0f56aca` 위 `457f8d41`, cwd `hermes/plugin-store/team-kit`, 런타임 파이썬): 5638 통과·11 실패(전부 기준 `bd34ee39`의 실패 11건과 같은 집합, 새 실패 0). 앞 보고(10 실패)와 한 건 차이는 기준에도 있던 `test_app_permission_steps.py::test_worker_observes_names_instead_of_catalog_labels`가 이번에 불안정하게 실패한 것이다. `test_shelf_list.py`·`test_shelf_easy.py` 33 통과. 로그 `after-teamkit-1b.log`·`after-teamkit-1b-failed.txt`.
   - `./airport-check --snapshot .`(운영 team-kit worktree): 종료 0, `boundary 80`·`document 0`·`compartments 0`·`pack-catalog 0`·`shelf-easy 0`·`roster-access 0` 모두 PASS. 로그 `airport-1b.txt`.
   - 공개 worktree(`ab5e6fd`): 문 pytest `gate/tests`·`tests/acceptance` 736 통과·5 실패(기준 `github/main` 실패 6건의 부분집합, 새 실패 0; 실패: `test_real_gateway_progress`·`test_at_hf_22`·`test_at_hf_08[True]`·`test_at_sm_10_11_12…`·`test_at_htr_02…`). `--basetemp=/tmp/…` 짧게, `HERMES_DISABLE_LAZY_INSTALLS=1`. 로그 `after-gate-1b.log`.
   - 앱: 병합 트리에서 다시 빌드(`apptest.sh`) 후 `--shelf`: `AT-SV-20..28 SHELF PASS`, 종료 0. `unit()` 전체(`HEJO_PYTHON`에 aiohttp 있는 런타임 파이썬): `APP_TEST_OK` 종료 0. PROFILE-FIX의 새 시험 포함 `--picture-crop`: `AT-PF-10..16,18 PICTURE CROP PASS`(합성 마우스 끌기 포함 `pictureCropUITests`). `test.sh` 단계를 하나씩 돌린 21개 중 `OwnerProfileTransport.sh`만 실패하고 기준도 같은 이유로 실패한다(환경). 로그 `step-unit-1b.log`·`step-shelf-1b.log`·`steps-1b.txt`·`step-steps-1b-*.log`.
   - `scripts/scan_private.py`(런타임 파이썬): 종료 0, 지적은 병합 전과 같음(바이너리 생략 줄뿐). 로그 `scan-1b.txt`.
   - 시스템 `python3`로는 `aiohttp`가 없어 `AT-PG-08` 도우미가 뜨지 않는다(`HEJO_PYTHON`을 줘야 한다). 지난 판정에서 "환경성"이라 한 그 멈춤과 같은 원인이다.
10. **미검증 범위**: AT-SV-40~43(서버 적용·재시작·설치된 문 탐침), AT-SV-50(사장 훑어보기), AT-SV-51(새 앱 확인)은 TASK-06 이후다. 앱 변이 시험은 하지 않았다(빌드 약 6분, 이번 변경은 앱 코드가 아님). F2·F3은 이번 지시 범위가 아니라 그대로 남아 있다.
11. **검토 대상 코드 상태**(푸시하지 않음, 전부 로컬 브랜치)
    - 운영 team-kit `hermes-hejo-jino-shelf-20261128`: TASK-01 `11b00535f889d5f56963d81289e40dd713d8a443`, TASK-02 `c0f56aca7fb38cbccc9c774880814677f91cf393`, **TASK-01b `457f8d41f5510754684ad777ce51c98b97888b06`(HEAD)**.
    - 공개 `hejo-shelf-public-20261128`: TASK-03 `f6612a5c5df35d8bdbb078de902d53da9339cc87`, PROFILE-FIX 첫 병합 `3b7147a7bd322deed18bcd30e201b5047c28f297`, TASK-04 `4366112c9a229bf635f6a30d782d7af618f5e400`, **PROFILE-FIX tip 병합 `ab5e6fd173a35cf9563fcb7a5cf6c992cad8dea4`(HEAD)**.
    - 운영 문 줄 `hejo-shelf-ops-20261128`: TASK-05 `392c23f8c8cdd57935717d67b05f5d0d1f49ccd9`(변경 없음). 이번 지시는 문 코드를 바꾸지 않았으므로 다시 시험하지 않았다.
    - 서버·운영 홈에는 아무것도 쓰지 않았다(조립 `--write`·문 설치·재시작·`./sync`·push 없음). 임시 덮개 홈·`/tmp` 폴더는 지웠다.

---

## TASK-06 서버 적용 (2026-11-29, 사장 승인: AT-SV-50 통과·적용 허가)

1. **받은 지시**: handoff.md [인계: TASK-06 서버 적용] 순서 1~9, spec 4.6. 위험도 고위험, 증거 수준 4. 허가 범위: 실행 원본 교체·F2 보호 해시 정합·`skill-assemble --write` 1회·문 릴리스·설치 1회·게이트웨이 재시작 1회(롤백 때 1회 추가)·운영 저장소 main `./sync`와 커밋. 금지(비밀 파일 열기·메시지 보내기·push·앱 설치)는 지켰다.
2. **결과**: **성공. 롤백 0회, 재시작 1회.** AT-SV-40~43 모두 통과. 운영 저장소 main 커밋 `51acd54588149072a3ecf528d375014314dfa030`(로컬, push 안 함). 실제 값은 운영 저장소 `docs/changes/HEJO-SHELF-VIEW-20261128/ops-targets.md`에만 있다.
3. **순서별 결과**
   - ① 사전 확인: 게이트웨이 pid 19798, 시작 뒤 12시간 10분, `active_agents 0`·`active_work null`, 링크 6개 = `3fa3461fe95f-owner`. 운영 HEAD가 `bd34ee39` 뒤로 움직였지만(`c0f142df`, 자동 기록·다른 작업 23개 경로) 후보가 바꾸는 경로(`hermes/` 68개 + 루트 3개)와 겹침 0이라 cherry-pick 재구성 없이 파일 단위로 반영했다. 후보 대상 `hermes/` 68개 경로의 실행 원본 sha256이 후보 기준(`bd34ee39` 미러)과 전부 같고 심링크 0. 적용 전 `--check` 3종 깨끗(스킬 143개 차이 0).
   - ② 백업: 운영 worktree `.build/shelf/backup/`에 109개 파일(바뀔 실행 원본 61 + `owner/skill-assembly.yaml` + 조립 대상 `SKILL.md` 47)과 sha256·권한(`record.json`). 0700 임시 사본에서 적용 → 복원 → 해시·권한·새 파일 삭제를 확인했다(재시작 없음).
   - ③ F2: 보호 해시 5줄만 현재 설치본 해시로 바꿈(설치본 = 렌더링 결과임을 먼저 확인). 나머지 어긋난 2건은 이번에 안 바뀌는 `pre-secretary-2026-10-17.md` 참조 파일이라 그대로 둠.
   - ④ team-kit 반영: 68개 파일을 실제 파일에 임시 파일 + 이름 바꾸기. `hermes-plugin-store --check` 통과, `catalog.json` = `generate_catalog()`, `hermes-config-assemble --check` 차이 0, `hermes-skill-assemble --check` 47건 차이만(거절 0). 반영 직후 `bin/hermes-shelf --json`(운영 홈 읽기)로 쓰기 전 점검까지 했다.
   - ⑤ 조립: `hermes-skill-assemble --write` 1회, 47개 기록·거절 0. 이후 `--check` 143개 차이 0. 47개 `SKILL.md` 모두 `name`·`description`이 같고 `metadata.hejo.easy`가 있다. 쓰기 전후 `skills/` 트리 변화는 이 47개뿐. 직원별 스킬 목록(이름): default 59·dark-jarvis 40·tiny-hippo 25·jang-chen 4·black-cow 56·raccoon-dude 57, 전후 같음.
   - ⑥ 문: `install/hejo-release …/392c23f8c8cd-shelf/hejo`(후보 `392c23f` 트리와 파일 53개 sha256 일치, `GOOGLE_COMPAT_OK`) → 설치 전 임시 홈 탐침 통과 → `hejo-install --home <루트 홈>` 1회(`Already installed; gateway was not restarted.`, 링크 6개 새 릴리스로, `config.yaml` 수정 시각 불변).
   - ⑦ 재시작: `hermes --profile default gateway restart` 1회, pid 19798 → 91192, 약 25초 뒤 연결 완료.
4. **AT-SV-40~43(수준 4, 실서버 관측)**
   - AT-SV-40: 위 ⑤.
   - AT-SV-41: 연결 수 {hejo 6, slack 6, photon 1, discord 1} 전후 같음. 새 문 로그의 `gate`·`hejo`·`deadlines` 경고·오류 0, Traceback 0. 새 로그의 경고 4줄은 기존 재시작마다 나던 것(`gateway_restart notification was not delivered`, `security_audit`(SSH 비밀번호 인증), 텔레그램 비활성 안내)뿐이다.
   - AT-SV-42: 운영 홈 `hermes-shelf --json` 종료 0(4.8초, 50,704바이트), 설치된 릴리스의 `gate.shelf.public_document`가 받아들임. 가이드북 101권(우리 선반 38 / Hermes 기본 56 / 직원이 만든 7), 칸 18, 도구 67, 기본 도구 묶음 12, 직원 6. **`easy:false`: 우리 선반 0, Hermes 기본 0, 칸·도구·기본 도구 묶음 0, 직원이 만든 7**(설계상 쉬운 설명 없는 항목). 직원별 도구: default 67·dark-jarvis 21·tiny-hippo 63·jang-chen 67·black-cow 17·raccoon-dude 29. 출력에 `/`로 시작하는 글 0.
   - AT-SV-43: 설치된 릴리스 `gate`(`gate.server`가 릴리스 경로에서 불러짐 확인)로 0700 임시 홈 탐침 5개(`test_shelf.py` AT-SV-10 소켓·11·13·15): 설치 전·후 통과, 임시 홈 삭제. 실제 문 기록장 줄 1883·스레드 299가 탐침 전·후와 재시작 전·후 모두 같다.
   - F3: `employee-google-workspace`는 지금 어느 직원에게도 설치되어 있지 않아 목록에 없다. 바꾸지 않았다.
5. **허가 밖에서 일어난 일(내 작업 아님, 확인 요망)**
   - Hermes의 `gateway restart`가 **launchd 서비스 정의를 갱신**했다(`↻ Updated gateway launchd service definition`). 운영 저장소의 `launchd/ai.hermes.gateway.plist`가 경로 표기만 바꾼 채(`/Volumes/ServerData/…/home-data/.hermes` → `/Users/…/.hermes`) 미커밋으로 남아 있다. 이 작업 커밋에 넣지 않았고 04:30 자동 기록이나 소유자 판단 몫이다.
   - `hermes` 명령이 시작할 때 "preparing dependencies for this update … Installing Python dependencies"를 한 번 수행했다(Hermes 자체의 업데이트 마무리). 앞서 시험 중 `gateway.run`을 가져올 때도 같은 일이 한 번 있었다(보완 1 절 7번). 홈의 설정·직원·장부 파일은 아니지만 Hermes 런타임 환경에 대한 쓰기일 수 있다. 시험용으로는 `HERMES_DISABLE_LAZY_INSTALLS=1`을 줬다.
6. **F2 후속(결정 요망)**: 보호 해시는 "지금 설치된 파일의 해시"라서 이번 `--write`로 47개 설치본이 바뀐 지금 장부의 해시 47개가 새 설치본과 어긋난다(5건은 이번에 먼저 맞췄고 나머지는 쓰기 전엔 맞았다). 다음에 이 원본을 바꾸는 작업은 같은 `--write` 거절을 만난다. 이번 허가는 F2 5건 정합까지였으므로 더 바꾸지 않았다. 새 설치본 해시로 47건을 맞출지(권고: 다음 원본 변경 때 같이) 계획 담당이 정해 달라. 장부 형식상 `--check`는 계속 깨끗하다.
7. **운영 저장소 main**: `./sync`(토큰 경고 없음, 1685개 수집) → `./airport-check`(종료 0, 전 항목 PASS) → `git commit --only`로 이 작업 121개 경로(미러 `hermes/` 116 + `airport-check`·루트 시험 2개·`easy-review.md`·`ops-targets.md`)만 커밋: **`51acd54588149072a3ecf528d375014314dfa030`**. 후보 브랜치의 `airport-check`·루트 `tests/`·`easy-review.md`는 `git checkout 457f8d41 -- <경로>`로 가져왔다(운영 HEAD 변화와 겹침 0). 무관한 sync 변경은 `launchd/ai.hermes.gateway.plist` 1개뿐이며 커밋하지 않았다. push 안 함.
8. **롤백 준비물(그대로 있음)**: 이전 문 릴리스 `/Users/Shared/hejo-releases/3fa3461fe95f-owner/hejo`(삭제 안 함), 백업 `.build/shelf/backup/`(운영 team-kit worktree, 추적 안 함), 적용·복원 스크립트 `.build/shelf/apply/apply.py`·`backup.py`. 원본·장부·조립 대상은 `apply.py restore`로 되돌릴 수 있고 문은 이전 릴리스 `hejo-install` + 재시작 1회다.
9. **미검증·남은 일**: AT-SV-51(사장이 새 앱에서 창·카드 확인)은 앱 0.2.13(빌드 15) 릴리스·설치 뒤다. 앱 릴리스·설치·공개 push는 이번 허가 밖이라 하지 않았다. 실제 `shelf` 프레임을 앱 연결로 보낸 확인은 하지 않았다(앱 인증·실서버 메시지 금지 범위).
10. **푸시 대상(승인 전, push 안 함)**: 운영 저장소 main `51acd54588149072a3ecf528d375014314dfa030`(원격 `origin`, 로컬 main이 원격보다 앞섬; 자동 기록 커밋 포함 여부는 푸시 확인 때 계획 담당이 본다). 공개 `hejo-shelf-public-20261128` `ab5e6fd173a35cf9563fcb7a5cf6c992cad8dea4`, 운영 문 줄 `hejo-shelf-ops-20261128` `392c23f8c8cdd57935717d67b05f5d0d1f49ccd9`(서버에는 이미 릴리스로 설치됨).

---

## TASK-06b 장부 보호 해시 갱신 (2026-11-29, 판정 3 V-4)

1. **결과**: 성공. 재시작·다른 실행본 변경·push 없음. 운영 저장소 main 새 커밋 **`d9903a46678c1fb0c6ec6e2e96b3434f21074e7d`**(앞 커밋 `51acd545` 위, 로컬, `origin/main`보다 2 앞섬).
2. **순서**: ① `hermes-skill-assemble --check` 143개 차이 0 확인 → ② `owner/skill-assembly.yaml` 백업(`.build/shelf/backup/ledger-06b/`, sha256 `aae33d06b79b…1750362`, 원본과 일치) → ③ 설치본과 어긋난 49건 중 TASK-06 `--write` 대상 47건(`record.json` 대상 목록과 대조)만 `sha256`을 현재 설치본 해시로 바꿈. 텍스트 줄 단위 교체(다른 키·순서·주석 그대로, 임시 파일 + 이름 바꾸기, 권한 0644 유지), 건드린 줄 47개. 이전부터 다르던 2건(`dark-jarvis`·`tiny-hippo`의 `pre-secretary-2026-10-17.md` 참조 파일)은 제외 → ④ `--check` 143개 차이 0(종료 0), `hermes-config-assemble --check` 차이 0, **장부 해시 불일치 49 → 2**(직접 계산).
3. **운영 저장소 main**: `./sync`(종료 0, 토큰 경고 0) → 바뀐 미러는 `hermes/owner/skill-assembly.yaml`(47줄 교체)뿐(+ 이 작업과 무관한 `launchd/ai.hermes.gateway.plist` 미커밋 유지) → `./airport-check` 종료 0 전 항목 PASS → `git commit --only hermes/owner/skill-assembly.yaml docs/changes/HEJO-SHELF-VIEW-20261128/ops-targets.md`. `ops-targets.md`에 06b 줄 추가.
4. **효과**: 다음에 같은 원본을 바꾸는 작업이 `--write`에서 "조립 기준 뒤 변경됨"으로 거절되지 않는다(조립된 모든 항목이 설치본과 맞음, 예외는 위 2건뿐이며 이 원본들은 이번에 바뀌지 않았다).
5. **푸시 대상(승인 전, push 안 함)**: 운영 저장소 main `d9903a46678c1fb0c6ec6e2e96b3434f21074e7d`(`51acd545` 포함), 공개 `hejo-shelf-public-20261128` `ab5e6fd173a35cf9563fcb7a5cf6c992cad8dea4`, 운영 문 줄 `hejo-shelf-ops-20261128` `392c23f8c8cdd57935717d67b05f5d0d1f49ccd9`.
