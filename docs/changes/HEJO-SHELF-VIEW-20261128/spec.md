# HEJO-SHELF-VIEW 명세·설계 (2판, 2026-11-29 — REQ-SV-02 AC-01 도구 정의 수정, 1판 2026-11-28)

상태: 초안 → 사장 계획 승인 대기. 위험도: **고위험**(TASK-06 서버 적용: team-kit 반영, 모든 직원의 조립된 가이드북 다시 쓰기, 게이트웨이 재시작). 나머지 TASK는 일반. ID 접두어 `SV`. 결정 근거: [brainstorm.md](brainstorm.md).
기준 커밋: 공개 `github/main` `8d623e3`, 운영 문 줄(서버 설치본) `3fa3461`, 운영 저장소 HEAD `bd34ee39`.

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 우리 가이드북의 쉬운 설명 | 매뉴얼 서가(운영 근간) / 기본 선반(hejo 근간) | 각 `SKILL.md` 앞머리 `metadata.hejo.easy` | 개발 | 갱신 때 교체 |
| 창고 칸·도구의 쉬운 설명 | 도구 창고 | 각 `pack.yaml`의 `easy`(칸)·`tool_easy`(도구별) | 개발 | 갱신 때 교체 |
| 직책 칸(도구 없는 칸)의 쉬운 설명 | 직책 명세서 | 각 `roles/<칸>/guide.yaml`의 `easy` | 개발 | 갱신 때 교체 |
| Hermes 기본 가이드북·기본 도구 묶음의 쉬운 설명 | 공항 시설 | team-kit `hermes_facility/` 안 쉬운 설명 쪽지 하나(파일 이름은 구현) | 개발 | 갱신 때 교체 |
| 목록 읽기 명령 | 공항 시설 | team-kit `hermes_facility/` 모듈 + `<HOME>/bin/hermes-shelf` 진입점 | 개발 | 갱신 때 교체 |
| 도구 목록표 | 조립 결과 | `hermes_packs/catalog.json`(`generate_catalog()`가 새 칸도 그대로 담음) | 생성기 | 다시 생성 |
| 직원 홈의 조립된 가이드북 | 조립 결과 | 각 홈 `skills/`(`hermes-skill-assemble --write`) | 조립기 | 다시 생성 |
| 문의 목록 전달 | 탑승교 | `gate/` 새 모듈 + `server.py` 프레임 | 개발 | 갱신 때 교체 |
| 주고받는 모양 | 안내판 | `schemas/hejo-wire-v1.json`의 `shelf`·`shelf_status` | 개발 | 갱신 때 교체 |
| 직원 카드·가이드북·도구 창 | 관제 화면 | `app/` | 개발 | 갱신 때 교체 |
| 받은 목록 | 저장 안 함 | 창이 열려 있는 동안 메모리만 | — | 창 닫으면 버림 |

점검표 답:
1. 새 칸·두 번째 원본 없음. 쉬운 설명은 설명할 대상의 원본 바로 옆에 하나씩 둔다. Hermes 기본 것은 본체 파일을 고칠 수 없으므로 공항 시설의 쪽지가 유일한 원본이다. 앞선 예는 사장에게 보일 안내 글을 시설이 갖고 앱은 그리기만 하는 `connection_guides.py`다. 문·앱은 사본을 두지 않는다.
2. 쓰기는 개발(원본)과 조립기(조립 결과)만 한다. 문·앱·명령은 읽기만 한다. 사장 칸(명부·지시서·금고)은 쓰지 않는다.
3. 갱신 때 시설·창고·서가·명세서·문·앱을 교체한다. 롤백은 운영자가 git과 이전 문 릴리스로 한다. 사장 칸과 사물함은 건드리지 않는다.
4. 공개 hejo 코드·시험·문서에는 실제 가이드북 이름·직원 id·경로가 없다. 시험은 가짜 홈과 가짜 목록을 쓴다. 쉬운 설명 글에도 사람 이름·계정 같은 개인값을 쓰지 않는다.
5. 다른 공항도 같은 문·앱 코드로 동작한다. team-kit이 없는 공항에서는 문이 "없음"을 돌려주고 앱은 안내 문구를 보인다(5절 5번 "있으면 감지해서 쓴다").

GAP-SV-01: hejo ARCHITECTURE 3절의 "기본 선반(키트) `kit/`"이 공개 저장소에 없다. 실제 선반은 운영 저장소 team-kit이다. 영향은 문서 불일치뿐이고 이번 작업을 막지 않는다. 개정은 사장 결정으로 미룬다(결정 대기).

## 1. 현황 [확인] 2026-11-28
- 앱: 가이드북·도구를 보여 주는 화면도 직원 카드도 없다. 메뉴 막대 메뉴는 `AppDelegate.swift` 158~166행이고, 직원 우클릭 메뉴는 `ConversationView.employeeMenu`다. 서버 자료를 창에 보여 주는 선례는 `ConnectionsWindow`(`connections` 프레임)와 마감 목록(`deadlines` 프레임)이다.
- 문: 마감 목록은 `gate/deadlines.py`가 `<HOME>/bin/hermes-deadlines`를 하위 프로세스로 실행한다. 출력 상한은 `MAX_OUTPUT` 512 KiB이고, 엄격히 검사(`public_items`)한 뒤 `deadlines_status`로 보낸다. 명부 표시값은 team-kit이 있으면 import해서 쓴다(`gate/roster.py`).
- team-kit:
  - 출입증은 `team_registry.access_of`다.
  - 칸 선언 읽기는 `core_toolsets.declarations`다. `guide.yaml`의 키는 정확히 `{"core_toolsets"}`여야 해서, 지금은 다른 키를 넣으면 실패한다.
  - 팩 의존 확장은 `pack_selection.selected`, 목록표 생성은 `pack_selection.generate_catalog`(행 전체를 그대로 담음)다.
  - 직원별 가이드북 조립은 `bin/hermes-skill-assemble`이 `owner/skill-assembly.yaml`(대상·원본·sha256)에 따라 한다. `--write`는 학습 등으로 바뀐 대상을 거절한다.
- Hermes(읽기만 함): 스킬 목록과 플랫폼별 끄기는 `agent/skill_utils.py`(`get_disabled_skill_names`, `resolve_skill_catalog`)와 `hermes_cli/skills_config.py`가 판정한다. 기본 도구 묶음의 설명은 `toolsets.TOOLSETS`에 있고, 기본 가이드북 목록은 `<HOME>/skills/.bundled_manifest`에 있다.
- 현재 명세 [staff-access.md](../../spec/current/staff-access.md)는 "hejo 앱·문은 이 값을 읽지 않는다"고 적고 있다. 이번 작업으로 그 문장이 바뀐다(판정 뒤 반영).
- 진행 중인 다른 작업:
  - HEJO-PROFILE-FIX TASK-03이 공개 앱의 `ConversationView.swift`·`Info.plist`(0.2.12/14)를 고치는 중이다. 이 작업의 앱 TASK와 파일이 겹치므로, PROFILE-FIX의 공개 앱 변경 뒤에 시작한다.
  - HEJO-APPROVE-RESULT는 운영 저장소에서 인스타그램 감시 파일 하나만 고친다. 겹침 없음.

## 2. 범위
- 안: (가) 쉬운 설명 형식·검사, (나) 목록 읽기 명령, (다) 기존 항목 쉬운 설명 AI 초안과 사장 훑어보기 표, (라) 문의 `shelf` 프레임(공개판과 운영 문 줄), (마) 앱의 "가이드북·도구" 창과 직원 카드, 판 번호, (바) 서버 적용.
- 밖: 출입증·가이드북·도구 편집, 대화별 도구 범위(`tool_scope.resolve`) 표시, 가이드북→도구 연결 표시, Hermes 본체, ddots, 허브, 앱 릴리스 게시(판정 뒤 계획 담당이 따로 준비), ARCHITECTURE `kit/` 개정(GAP-SV-01).

## 3. 요구와 수락 기준

### REQ-SV-01 쉬운 설명 형식과 검사 (team-kit)
- AC-01 (형식) 쉬운 설명은 `title`(쉬운 이름)·`what`(뭐 하는 거예요)·`when`(언제 꺼내요) 세 글이다. 각 글은 비어 있지 않고 한글을 담는다. 밑줄 `_`과 줄바꿈이 없다. `title`은 15자 이하, `what`·`when`은 각각 60자 이하다.
- AC-02 (빠짐 검사) team-kit 시험과 `airport-check`가 다음 경우 실패하고 그 파일·이름을 알린다: 우리 가이드북 `SKILL.md`에 `metadata.hejo.easy`가 없을 때, `pack.yaml`에 `easy`가 없을 때, `tool_easy`의 키 집합이 `tools`와 다를 때, `guide.yaml`에 `easy`가 없을 때, 칸 선언이 쓰는 Hermes 기본 도구 묶음이 쪽지에 없을 때. Hermes 기본 가이드북은 쪽지에 없어도 실패하지 않는다(Hermes가 늘릴 수 있음).
- AC-03 (호환) `guide.yaml`은 `core_toolsets`와 `easy`를 받는다. `hermes-config-assemble --check` 결과(직원 설정 차이)는 쉬운 설명을 넣기 전과 같다. `catalog.json`은 계속 `generate_catalog()` 출력과 같다(기존 `pack-catalog` 검사).
- AC-04 (Hermes 호환) 새 앞머리를 단 모든 우리 `SKILL.md`를 Hermes 자신의 앞머리 해석으로 읽어도 `name`·`description`이 이전과 같고, 직원별 Hermes 스킬 목록 개수가 이전과 같다.

### REQ-SV-02 목록 읽기 명령 (team-kit)
- AC-01 (정상) `<HOME>/bin/hermes-shelf --json`은 읽기만 하고 4.2의 문서 v1 하나를 표준 출력에 낸 뒤 종료 0이다. 각 직원에 대해 다음을 담는다.
  - 출입증 칸: 명부 `access`, `responder` 제외.
  - 가이드북: Hermes가 그 직원 홈에서 `hejo` 플랫폼에 보여 주는 스킬. 끈 스킬은 뺀다.
  - 도구(2판, 2026-11-29 판정 1 F1): team-kit이 그 직원 홈에서 실제로 등록하는 팩 도구. 판단은 실행 중 등록이 쓰는 규칙 그대로 한다.
    1. 그 홈의 팩 설정(`AppContext.get_config('packs')`와 같은 해석)이 없거나 비면 모든 팩이다. 있으면 `selected(enabled)`로 정한다. 플랫폼에서 못 쓰는 팩은 뺀다.
    2. 그다음 `tool_granted(home, name)`이 `False`인 도구를 뺀다.
    3. 규칙은 복사하지 않는다. 실행 쪽과 같은 함수를 부르거나, 실행 쪽이 함께 쓰도록 순수 함수로 뽑는다(동작 보존).
    (1판의 "출입증 중 팩 칸 도구"는 운영 명부가 직책 칸만 쓰는 현실과 맞지 않아 직원 6명 중 5명의 도구가 0개로 보였다.)
  - Hermes 기본 도구 묶음: 출입증 칸 선언(`guide.yaml`·`pack.yaml` `core_toolsets`)의 합.
- AC-02 (출처) 가이드북마다 `origin`이 붙는다. 조립 장부에 있으면 `shelf`(우리 선반), 기본 목록에 있으면 `hermes`, 나머지는 `staff`(직원이 만든 것)다. 같은 이름은 한 항목으로 묶는다.
- AC-03 (대체) 쉬운 설명이 없는 항목은 `easy:false`, `title` = 이름, `what` = 원래 설명(가이드북 `description`, 기본 도구 묶음 `TOOLSETS` 설명, 없으면 빈 글), `when` = 빈 글이다.
- AC-04 (안전) 출력에 경로(`/`로 시작하는 글, 홈 경로)와 금고 값이 없다. 같은 입력이면 같은 출력이다(정렬 고정).
- AC-05 (실패) 명부나 칸 선언을 읽지 못하면 종료 0이 아니고 `{"error":"<이유 코드>"}`만 낸다. 부분 문서는 없다.

### REQ-SV-03 기존 항목 쉬운 설명 (team-kit 내용)
- AC-01 우리 가이드북 전부, 팩 칸 전부와 그 도구 전부, 직책 칸 전부, 칸 선언이 쓰는 기본 도구 묶음 전부, Hermes 기본 가이드북(그때 있는 것 전부)에 AI 초안 쉬운 설명이 들어간다. REQ-SV-01 검사가 통과한다.
- AC-02 쉬운 설명 글쓰기 기준: 5세가 알아듣는 말, "~해요" 말투, 영어 코드 이름 대신 쉬운 말을 쓴다(서비스 이름 Gmail·Notion 등은 그대로). 공항 비유(직원·가이드북·창고·도구)를 쓸 수 있다. 개인값은 쓰지 않는다.
- AC-03 사장 훑어보기 표: 운영 저장소 `docs/changes/HEJO-SHELF-VIEW-20261128/easy-review.md`(비공개)에 모든 항목을 `종류 | 이름 | 쉬운 이름 | 뭐 하는 거예요 | 언제 꺼내요` 표로 둔다. 사장이 고친 것은 원본에 반영한 뒤 표를 다시 만든다.

### REQ-SV-04 문 `shelf` 프레임 (공개판과 운영 문 줄)
- AC-01 (정상) 인증된 앱 연결의 `{"v":1,"type":"shelf","id":…}`에 문이 `{"v":1,"type":"shelf_status","ref":…,"ok":true,"document":…}`로 답한다. `document`는 명령 출력을 4.2 규칙으로 검사·투영한 것이다. 모르는 키는 버리고, 문이 서비스하지 않는 직원은 뺀다.
- AC-02 (실패) 명령이 없거나 실행할 수 없으면 `ok:false, reason:"unavailable"`이다. 종료 0이 아니면 `failed`, 20초를 넘기면 `timeout`이다. 1 MiB를 넘거나 JSON·버전·모양·길이 규칙을 어기면 `invalid_response`다.
- AC-03 (동시) 겹친 요청은 실행 하나를 함께 기다린다. 연결이 끊겨도 다른 연결의 답은 그대로다.
- AC-04 (기록) 로그에는 이유 코드만 남는다. 문서 글·이름은 남기지 않는다.
- AC-05 (회귀) 기존 프레임·HTTP 동작과 문 시험·수락 시험이 기준에서 통과하던 그대로 통과한다(새 실패 0). 개인값 검사가 통과한다.

### REQ-SV-05 앱: 가이드북·도구 창
- AC-01 메뉴 막대 메뉴의 "내 캘린더" 아래에 "가이드북·도구"가 있다. 누르면 창이 열리고 `shelf` 프레임을 한 번 보낸다. 창의 "새로 고침"도 한 번 보낸다.
- AC-02 창 맨 위에 "직원은 일이 생기면 가이드북을 펴고, 창고에서 도구를 꺼내 써요." 한 줄과 "모든 직원 / 직원 이름" 고르기가 있다. "가이드북"과 "도구" 두 목록을 고를 수 있다.
- AC-03 행 하나에는 쉬운 이름(굵게), 뭐 하는 거예요, 언제 꺼내요, 원래 이름(작은 회색 글)이 보인다. 그 항목을 쓸 수 있는 직원 사진들도 보이고, 사진을 누르면 그 직원 카드가 열린다. 도구 목록은 창고 칸별로 묶고, 맨 끝에 "Hermes 기본 도구" 묶음을 둔다. 가이드북에는 출처 표시 "우리 선반"·"Hermes 기본"·"직원이 만든"이 붙는다. `easy:false` 항목에는 "쉬운 설명 준비 중" 표시와 원래 설명이 보인다.
- AC-04 고르기에서 직원을 고르면 그 직원이 쓸 수 있는 것만 보인다.

### REQ-SV-06 앱: 직원 카드
- AC-01 직원 우클릭 메뉴 맨 위에 "직원 카드"가 있다. 누르면 그 직원의 카드 창이 열린다(직원마다 한 창, 다시 누르면 앞으로 가져옴).
- AC-02 카드 위쪽에는 사진, 이름, 별칭이 있다. 아래 세 칸은 다음과 같다. 칸마다 쉬운 이름·뭐 하는 거예요를 보이고, 행 모양은 REQ-SV-05 AC-03과 같다.
  - "들어갈 수 있는 창고 칸"
  - "펼칠 수 있는 가이드북"
  - "꺼낼 수 있는 도구"(칸별 묶음 + Hermes 기본 도구)
- AC-03 카드 아래에 "대화에 따라 더 적게 꺼낼 수도 있어요." 한 줄이 있다(대화별 범위는 보이지 않으므로).
- AC-04 문서에 그 직원이 없으면 "아직 이 직원의 정보가 없어요."를 보인다.

### REQ-SV-07 앱: 상태 문구와 읽기 전용
- AC-01 창과 카드는 상태에 따라 다음 문구를 정확히 보인다.

  | 상태 | 문구 |
  |---|---|
  | 연결 없음 | "서버와 연결되면 보여 줄게요." |
  | `unavailable` | "이 공항에는 아직 가이드북 목록이 없어요." |
  | `failed`·`timeout`·`invalid_response` | "목록을 가져오지 못했어요. 새로 고침을 눌러 주세요." |
  | 문이 `unexpected_frame` 오류로 답함 | "서버의 hejo 문이 아직 이 기능을 몰라요. 서버 문을 갱신해 주세요." |
- AC-02 두 창은 `shelf` 외의 프레임을 보내지 않는다. 받은 문서는 파일로 저장하지 않는다.
- AC-03 앱 판 번호는 시작점 판의 다음 판이다. PROFILE-FIX가 0.2.12/14면 0.2.13/15다.

### REQ-SV-08 서버 적용
- AC-01 team-kit 변경이 운영 공항에 반영된다. `hermes-skill-assemble --check`와 `hermes-config-assemble --check`가 깨끗하고(조립 결과 = 원본), 직원별 Hermes 스킬 개수가 적용 전과 같다.
- AC-02 문이 후보 릴리스(운영 문 줄)로 바뀐다. 게이트웨이 재시작은 1회다(실패 롤백 때만 1회 추가). 재시작 뒤 hejo·Slack·photon·Discord 연결 수가 이전과 같고, 새 문 로그 오류가 0이다.
- AC-03 운영 공항의 `<HOME>/bin/hermes-shelf --json`(읽기만)이 종료 0이다. 그 출력을 설치된 문 코드의 검사가 받아들인다. 우리 가이드북의 `easy:false`가 0이다.
- AC-04 (실물, 사장) 새 앱으로 "가이드북·도구" 창과 직원 카드에 쉬운 설명이 보인다.

## 4. 설계

### 4.1 쉬운 설명 자리 (TASK-01)
- `SKILL.md` 앞머리:
  ```yaml
  metadata:
    hermes: {...}
    hejo:
      easy: {title: …, what: …, when: …}
  ```
- `pack.yaml`: 맨 위에 `easy: {title, what, when}`을 두고, `tool_easy: {<도구 이름>: {title, what, when}}`를 둔다. `tools`는 지금처럼 이름 목록으로 둔다. `PackContext`와 `selected()`가 이 목록을 그대로 쓰기 때문이다.
- `guide.yaml`: `core_toolsets`와 `easy`를 둔다. `core_toolsets.declarations`의 키 검사를 `{"core_toolsets"}` ⊆ 키 ⊆ `{"core_toolsets","easy"}`로 넓힌다.
- 쪽지(공항 시설) 하나에 `guidebooks: {<Hermes 기본 스킬 이름>: easy}`, `toolsets: {<Hermes 기본 도구 묶음>: easy}`를 둔다.
- 형식 검사 함수는 한 곳에 둔다. team-kit 시험, `airport-check`, 명령이 같은 함수를 쓴다.

### 4.2 목록 문서 v1 (명령 출력 = 문 투영 결과의 모양)
```json
{"version":1,
 "cells":[{"id":"…","kind":"pack|guide","easy":true,"title":"…","what":"…","when":"…","tools":["…"],"toolsets":["…"]}],
 "tools":[{"id":"…","cell":"…","easy":true,"title":"…","what":"…","when":"…"}],
 "toolsets":[{"id":"…","easy":true,"title":"…","what":"…","when":"…"}],
 "guidebooks":[{"id":"…","origin":"shelf|hermes|staff","easy":true,"title":"…","what":"…","when":"…"}],
 "employees":[{"id":"…","access":["…"],"guidebooks":["…"],"tools":["…"],"toolsets":["…"]}]}
```
- 공식 원본은 hejo `schemas/hejo-wire-v1.json`의 `shelf_status.document`다. team-kit 명령 시험은 이 모양을 소비자 계약으로 검사한다. 사본 스키마를 두지 않고, 시험 주석에 원본 이름을 적는다.
- 길이와 개수 상한:

  | 항목 | 상한 |
  |---|---|
  | `id` | 1~120자, `[A-Za-z0-9._:-]` |
  | `title` | 1~120자(대체 항목은 이름이 들어가므로) |
  | `what`·`when` | 0~300자 |
  | 각 배열 | 2000개 |
  | 전체 | 1 MiB |
- 직원 id는 `PROFILE_ID_RE`를 따른다. `employees`의 참조는 위 목록에 있는 id만 쓸 수 있다. 문은 없는 참조를 지우지 않고 `invalid_response`로 거절한다(명령 결함을 숨기지 않음).
- 정렬: `id` 오름차순. 직원은 명부 순서.

### 4.3 명령 (TASK-01)
- 진입점 `<HOME>/bin/hermes-shelf`는 `hermes-deadlines`처럼 `gateway_python.newest(root)`로 게이트웨이 Python을 골라 다시 실행한다. 본체는 `hermes_facility`의 새 모듈이다.
- 모듈이 다시 쓰는 기존 함수는 다음과 같다. 새 대응표는 만들지 않는다.

  | 필요한 것 | 기존 함수 |
  |---|---|
  | 명부 | `team_registry.roster_at` |
  | 칸 선언 | `core_toolsets.declarations` |
  | 기본 도구 묶음 이름 | `core_toolsets.builtin_toolsets` |
  | 팩 목록과 의존 확장 | `pack_selection.catalog` / `selected` |
  | 조립 장부 | `owner/skill-assembly.yaml`(읽기만) |
- 직원별 Hermes 스킬 목록은 Hermes 공개 함수로 그 직원 홈에서 계산한다. 홈마다 하위 프로세스를 띄워 `HERMES_HOME`을 바꿀지는 구현이 정한다. 본체는 고치지 않는다.

### 4.4 문 (TASK-03, TASK-05)
- 새 모듈이 `<HOME>/bin/hermes-shelf --json`을 실행한다. 환경은 `HERMES_HOME`=문 홈, `HERMES_DISABLE_LAZY_INSTALLS=1`이고, 표준 오류는 버린다. 시간 제한은 20초, 출력 상한은 1 MiB다.
- `deadlines.py`와 하위 프로세스 실행(시간 제한·상한·환경)이 겹치면 공용 함수 하나로 뽑는다(통합). 복사하지 않는다.
- 겹친 요청은 진행 중인 실행 하나를 `shield`로 함께 기다린다. 결과는 담아 두지 않는다.
- `server.py`의 분기에 `shelf`를 넣는다. `schemas/hejo-wire-v1.json`에 두 프레임을 넣고, `gate/README.md`에 한 단락을 쓴다.

### 4.5 앱 (TASK-04, AppKit, SwiftUI 없음)
- 데이터·상태: `ShelfModel`(문서 해석·직원별 투영·상태 문구) 하나가 맡는다. 창과 카드가 같은 모델을 쓰고, 요청은 `ConversationController`의 기존 프레임 전송 경로로 보낸다.
- 창 두 가지:
  - `ShelfWindow`(가이드북·도구 창)
  - `StaffCardWindow`(직원 카드, 직원 id별 하나)
- 메뉴: `AppDelegate` 메뉴 막대 메뉴의 "내 캘린더" 아래에 넣는다. 직원 우클릭은 `employeeMenu` 맨 위에 넣는다.
- 사진은 기존 `controller.avatar(id)`를 쓴다.

```
┌ 가이드북·도구 ─────────────────────────────── [새로 고침] ┐
│ 직원은 일이 생기면 가이드북을 펴고, 창고에서 도구를 꺼내 써요. │
│ [모든 직원 ▾]   (가이드북 | 도구)                         │
│ ───────────────────────────────────────────────────── │
│ 편지 읽기                                 (우리 선반)   │
│ 받은 편지를 읽고 중요한 걸 알려 줘요.                    │
│ 언제? 새 메일이 왔는지 궁금할 때요.          ◯ ◯       │
│ 원래 이름 · …                                          │
└───────────────────────────────────────────────────────┘
```
(예시 글은 모양 설명용이며 실제 항목이 아니다.)

### 4.6 서버 적용 (TASK-06)
선례는 HEJO-BUTTONS TASK-06·07(team-kit 반영)과 HEJO-PROFILE-FIX TASK-02(문 릴리스)다. 실제 값은 운영 저장소 `docs/changes/HEJO-SHELF-VIEW-20261128/ops-targets.md`에만 쓴다.
1. 사전 확인:
   - 게이트웨이 유휴: 진행 중 턴·작업 0, 직전 시작 뒤 300초 초과.
   - 문 링크가 `3fa3461fe95f-owner`다.
   - 운영 저장소 HEAD가 TASK-01·02 시작점 뒤로 움직였으면 후보를 현재 HEAD 위에 cherry-pick으로 다시 만들고 전체 시험을 다시 돌린다(BUTTONS kit2 선례).
2. 백업: 바뀔 team-kit 파일, 서가·명세서 원본, `owner/skill-assembly.yaml`, 각 직원의 바뀔 조립 대상을 운영 worktree `.build/shelf/backup/`에 해시와 함께 둔다.
3. team-kit 반영 → `generate_catalog` 일치 확인 → `hermes-config-assemble --check`(차이 0이어야 함) → `hermes-skill-assemble --check` → `--write`. 거절된 대상(학습으로 바뀜)이 있으면 쓰기 전에 멈추고 보고한다. 이어서 직원별 Hermes 스킬 개수를 적용 전과 비교한다.
4. 문 릴리스: `install/hejo-release <공용 릴리스 폴더>/<후보 앞 12자>-shelf/hejo`, `hejo-install --home <루트 홈>` 각 1회. 그 뒤 게이트웨이 재시작 **1회**.
5. 확인: AC-02 연결 수·로그, AC-03 실제 명령 + 설치된 문 검사(읽기만), 임시 홈 문 탐침(PROFILE-FIX AT-PF-04 방식).
6. 운영 저장소 규칙대로 `./sync`로 모으고, 이 작업 파일만 커밋한다. 토큰 경고가 나면 커밋하지 않는다.

롤백: 3에서 실패하면 백업으로 원본·장부·조립 대상을 되돌리고 `--check`가 깨끗한지 확인한다(재시작 없음). 4·5에서 실패하면 그것에 더해 이전 문 릴리스 `3fa3461fe95f-owner`를 다시 연결하고 재시작 1회를 추가한다. 사장 칸은 되돌릴 것이 없다(쓰지 않음).

### 4.7 기존 경로 판정
| 경로 | 판정 |
|---|---|
| `core_toolsets.declarations`의 `guide.yaml` 키 검사 | 교체: `easy` 허용(4.1). 다른 키는 계속 거절 |
| `generate_catalog`·`catalog.json` | 유지: 새 칸을 그대로 담음 |
| `deadlines.py` 하위 프로세스 실행 | 통합 후보: 겹치면 공용 함수, 마감 동작·시험은 그대로 |
| 앱 `employeeMenu`, 메뉴 막대 메뉴 | 유지 + 항목 추가 |
| 현재 명세 staff-access.md "hejo는 읽지 않는다" | 판정 뒤 교체(계획 담당) |

## 5. 위험도와 증거 수준
- 전체 고위험: TASK-06에서 운영 서버 team-kit을 반영하고, 모든 직원의 조립 가이드북을 다시 쓰고, 게이트웨이를 재시작한다. 앞머리가 깨지면 직원이 가이드북을 못 펼칠 수 있다.
- TASK-01~05는 일반이다(읽기 전용 기능, 되돌릴 수 있음).
- 증거 수준:

  | TASK | 수준 | 내용 |
  |---|---|---|
  | 01 | 3 | 실제 team-kit 코드·시험, 운영 홈 읽기 전용 실행 |
  | 02 | 3 | 검사 통과 |
  | 03 | 3 | 실제 문 코드·가짜 홈 시험 |
  | 04 | 3 | 앱 시험 + 밝게·어둡게 캡처 |
  | 05 | 3 | |
  | 06 | 4 | 실서버 관측 |
  | 사장 훑어보기·앱 확인 | 4 | |
- 최종 판정은 교차 모델(계획 담당 Claude, 구현 담당 다른 모델)이 한다. 같은 모델이면 단일 모델로 기록한다.
