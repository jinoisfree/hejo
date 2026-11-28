# HEJO-SHELF-VIEW 수락 시험 명세

상태: 명세 확정 · 코드 미작성 · 미실행 · 독립 검토 없음(고위험 최종 판정 때 교차 모델 검증). 기대값 소유: 기획설계. 기대값의 근거는 [spec.md](../../docs/changes/HEJO-SHELF-VIEW-20261128/spec.md) 3·4절이다. 구현과 같은 계산에서 가져오지 않는다.
시험은 가짜 홈과 가짜 명부만 쓴다. 공개 저장소 시험에 실제 가이드북 이름·직원 id·경로를 넣지 않는다. 임시 폴더는 끝나면 지운다(`trap` 또는 pytest `tmp_path`).

## team-kit (운영 worktree `plugin-store/team-kit/tests/`)

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-SV-01 | SV-01.AC-01·02, SV-03.AC-01 | 실제 운영 worktree의 서가·창고·명세서·쪽지 | 검사 통과. 우리 가이드북·팩 칸·도구·직책 칸·참조된 기본 도구 묶음이 모두 쉬운 설명을 갖는다 |
| AT-SV-02 | SV-01.AC-01·02 | 가짜 서가 6벌. 1벌마다 결함 하나: `SKILL.md` easy 없음 / `tool_easy`에 `tools`에 없는 키 / `tool_easy`에 빠진 도구 / `guide.yaml` easy 없음 / `title` 16자 / `what`에 `_` 또는 한글 없음 | 각각 실패하고 그 파일·이름이 메시지에 있다. Hermes 기본 가이드북 쪽지에 없는 이름이 있는 가짜 홈은 통과한다 |
| AT-SV-03 | SV-01.AC-03 | `easy`·`tool_easy`를 단 가짜 `pack.yaml` 2개 | `generate_catalog()` 출력에 두 칸이 그대로 있다. `selected()`·`PackContext.register_tool` 결과가 easy가 없을 때와 같다 |
| AT-SV-04 | SV-01.AC-03 | `core_toolsets`+`easy` guide.yaml, 그리고 모르는 키 `x`가 있는 guide.yaml | 앞의 것은 `declarations()`가 받고 값이 easy가 없을 때와 같다. 뒤의 것은 `invalid_declaration` |
| AT-SV-05 | SV-01.AC-03 | 운영 홈 읽기 전용 `hermes-config-assemble --check`, 쉬운 설명 넣기 전후 | 차이 요약이 같다(증거: 두 출력 파일) |
| AT-SV-06 | SV-01.AC-04 | 실제 운영 worktree의 우리 `SKILL.md` 전부 | Hermes 앞머리 해석 결과의 `name`·`description`이 기준 커밋과 같다. 가짜 홈에 조립했을 때 Hermes 스킬 목록 개수가 같다 |
| AT-SV-07 | SV-02.AC-02·03 (도구 부분은 2판 AT-SV-07b가 대신함) | 가짜 홈: 직원 2명(A: 직책 칸 1 + 팩 칸 1, 팩이 다른 팩을 requires / B: 팩 칸 없음). 가이드북 5권: 우리 것 easy 있음, Hermes 기본 쪽지 있음, Hermes 기본 쪽지 없음, 직원이 만든 것, `hejo`에서 끈 것 | 문서 v1이 손으로 쓴 기대 JSON과 같다. 끈 것은 빠진다. 출처가 `shelf`/`hermes`/`hermes`/`staff`다. 쪽지 없는 기본 것은 `easy:false`이고 `what`이 description이다. A의 도구에 required 팩 도구가 있다. B의 도구가 비고 기본 도구 묶음은 직책 칸 선언과 같다 |
| AT-SV-07b | SV-02.AC-01(2판) | 가짜 홈: 직원 3명. C는 팩 설정이 없음, D는 팩 설정 `enabled`가 팩 1개(그 팩이 다른 팩을 requires), E는 팩 설정이 있고 `tool_granted`가 도구 하나를 거절함. 출입증은 셋 다 직책 칸뿐 | 손으로 쓴 기대: C의 도구 = 플랫폼에서 쓸 수 있는 모든 팩의 도구. D = 그 팩 + 필요 팩의 도구. E = 설정한 팩 도구에서 거절된 하나를 뺀 것. 시험 앞뒤로 가짜 홈에 새 파일이 없다. 실행 쪽 등록 판단(`PackContext`/`AppContext.register_tool`)을 같은 가짜 홈에 돌린 결과와 직원별로 같다 |
| AT-SV-08 | SV-02.AC-04 | AT-SV-07 출력 | `/`로 시작하는 글과 가짜 홈 경로 조각이 없다. 두 번 실행한 출력이 바이트 단위로 같다 |
| AT-SV-09 | SV-02.AC-05 | 명부 없는 가짜 홈 / 깨진 `pack.yaml` | 종료 0 아님, 출력이 `{"error":…}` 한 줄 |

## 문 (공개 `tests/acceptance/` 또는 `gate/tests/`, 운영 문 줄에 같은 시험 이식)

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-SV-10 | SV-04.AC-01 | 가짜 홈 `bin/hermes-shelf`가 유효 문서 출력. 문서에 문이 서비스하지 않는 직원 1명과 모르는 키 1개 포함 | `shelf_status` `ok:true`. 그 직원이 빠지고 모르는 키가 없다. 나머지는 입력과 같다 |
| AT-SV-11 | SV-04.AC-02 | 명령 없음 / 실행 권한 없음 | `ok:false, reason:"unavailable"` |
| AT-SV-12 | SV-04.AC-02 | 종료 1 / 21초 잠듦(시간 제한 주입 가능) / 1 MiB+1 출력 / JSON 아님 / `version:2` / `title` 121자 / 없는 도구를 참조하는 직원 | 차례로 `failed`, `timeout`, `invalid_response` ×5 |
| AT-SV-13 | SV-04.AC-03 | 두 연결이 동시에 `shelf`, 명령은 실행 횟수를 파일에 남김 | 실행 1회, 두 연결 모두 같은 답. 한 연결이 끊겨도 다른 연결이 답을 받는다 |
| AT-SV-14 | SV-04.AC-04 | AT-SV-10·12 실행 중 로그 수집 | 로그에 문서의 `title`·`what` 글과 직원 id가 없다. 이유 코드만 있다 |
| AT-SV-15 | SV-04.AC-01 | `schemas/hejo-wire-v1.json` | `shelf`·`shelf_status`(ok/실패) 예시 프레임이 스키마를 통과하고, 키가 빠진 예시는 통과하지 않는다 |
| AT-SV-16 | SV-04.AC-05 | 착수 커밋과 후보의 `bash scripts/test.sh` 전체, `scripts/scan_private.py` | 새 실패 0(기준 실패 목록 ⊇ 후보 실패 목록), 개인값 검사 통과 |

## 앱 (`app/Tests/`)

| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-SV-20 | SV-05.AC-01 | 메뉴 막대 메뉴 구성 | "내 캘린더" 바로 아래가 "가이드북·도구"다. 누르면 보낸 프레임이 `shelf` 1개다. "새로 고침"이 1개 더 보낸다 |
| AT-SV-21 | SV-05.AC-02·03 | 가짜 문서(우리 것·기본 것·직원이 만든 것·easy:false 1개, 칸 2개 + 기본 도구) | 안내 한 줄 글이 정확하다. 가이드북 행에 쉬운 이름·뭐·언제·원래 이름·출처 표시가 있다. easy:false 행에 "쉬운 설명 준비 중"과 원래 설명이 있다. 도구는 칸별 묶음이고 "Hermes 기본 도구"가 마지막이다 |
| AT-SV-22 | SV-05.AC-03·04 | AT-SV-21 문서에서 직원 A 고르기, 행의 사진 누르기 | A가 쓸 수 있는 행만 남는다. 사진을 누르면 그 직원 카드가 열린다 |
| AT-SV-23 | SV-06.AC-01·02·03 | 우클릭 메뉴, 직원 A | 메뉴 첫 항목이 "직원 카드"다. 카드에 이름·별칭과 세 칸 제목("들어갈 수 있는 창고 칸"·"펼칠 수 있는 가이드북"·"꺼낼 수 있는 도구"), 아래 한 줄이 있다. 두 번 열어도 창은 하나다 |
| AT-SV-24 | SV-06.AC-04 | 명부에 있고 문서에 없는 직원 | "아직 이 직원의 정보가 없어요." |
| AT-SV-25 | SV-07.AC-01 | 연결 없음 / `unavailable` / `failed`·`timeout`·`invalid_response` / `error unexpected_frame` | spec REQ-SV-07 AC-01의 네 문구가 정확하다 |
| AT-SV-26 | SV-07.AC-02 | 두 창을 열고 닫는 동안 보낸 프레임과 앱 지원 폴더 변화 | 보낸 프레임은 `shelf`뿐이다. 새 파일이 없다 |
| AT-SV-27 | SV-07.AC-03 | `Info.plist` | 시작점 판의 다음 판·빌드 |
| AT-SV-28 | SV-05·06 | 밝게·어둡게 캡처 | `.build/shelf/shelf-light.png`·`shelf-dark.png`·`card-light.png`·`card-dark.png`. 글자가 잘리거나 겹치지 않는다(검토자 눈으로 확인) |

## 서버·사장

| ID | AC | 기대 |
|---|---|---|
| AT-SV-40 | SV-08.AC-01 | 적용 뒤 `hermes-skill-assemble --check`·`hermes-config-assemble --check` 깨끗, 직원별 Hermes 스킬 개수가 적용 전과 같음 |
| AT-SV-41 | SV-08.AC-02 | 재시작 1회. 연결 수가 적용 전 = 적용 후. 새 문 로그 경고·오류 0(기존 재시작마다 나던 줄은 목록으로 구분) |
| AT-SV-42 | SV-08.AC-03 | 운영 홈 `hermes-shelf --json` 종료 0. 설치된 문 코드의 검사 함수가 받아들임. 우리 가이드북 `easy:false` 0 |
| AT-SV-43 | SV-04.AC-01 | 설치된 릴리스의 `gate`로 임시 홈 문 탐침: 가짜 명령 → `shelf_status ok:true`. 실서버 기록장 변화 0 |
| AT-SV-50 | SV-03.AC-03 | 사장이 `easy-review.md`를 훑어보고 승인(고친 것은 원본에 반영 뒤 표 다시 만듦). TASK-06 전 |
| AT-SV-51 | SV-08.AC-04 | 사장이 새 앱에서 창·카드를 열어 쉬운 설명을 본다 |
