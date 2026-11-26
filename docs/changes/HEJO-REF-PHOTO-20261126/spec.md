# HEJO-REF-PHOTO 명세·설계

- 상태: 3판 · 승인된 2판 + 검증 판정 1회 설계 보완(팩 카탈로그, [verdict.md](verdict.md) V-1) · 2026-11-26
- 작업 유형: 버그 수정(계약 추가) · 위험도: 고위험(5절) · 운영 모드: 교차 모델(+계획 검증)
- 결정 근거: [brainstorm.md](brainstorm.md). 기준: hejo `github/main` `018036c`, 운영 문 줄 공용 릴리스 `7a5ef64`(작업 줄 tip `d0336c8`), 운영 저장소 `24773f6`(team-kit 실행본과 사본 sha256 동일 확인, 1절 사실 8)
- 실제 직원·방·로그 값: 비공개 `<운영 저장소>/docs/changes/HEJO-REF-PHOTO-20261126/ops-targets.md`

## 0. 칸·원본·쓰기 주체·수명
| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 사장 글의 첨부 파일과 등록 정보(경로·종류·이름) | 공용 창고 | `<HOME>/shared/hejo/files`, 기록장 `shared/hejo/journal`의 글 `_meta.files` | 시설 런타임(문 단독 쓰기) | 영구(보존 기간은 문의 기존 정리 규칙) |
| 사장 글 원본 조회 `owner_message`(첨부 목록 추가) | 공항 시설 · 탑승교(hejo 문) | `gate/adapter.py` | 개발 | 갱신 때 교체 |
| 사장 글 증명 → `media` 변환 `hejo_source` | 도구 창고(운영 저장소 근간) | 실행본 `<HOME>/plugin-store/team-kit/lib/hermes_team_services/learning.py` | 개발 | 갱신 때 교체 |
| 참고 사진 저장 도구 `cctv_reference` | 도구 창고 | 실행본 `<HOME>/plugin-store/team-kit/lib/hermes_packs/cctv/reference.py` | 개발 | 갱신 때 교체 |
| 저장된 참고 사진·`index.json` | 직원 사물함 | 담당 직원 홈의 cctv 상태 폴더(`state.reference_folder`) | 직원·런타임(도구) | 영구 |
| 사진 확대 도구 `cctv_zoom`(새 도구, cctv 도구 상자) | 도구 창고 | 실행본 `<HOME>/plugin-store/team-kit/lib/hermes_packs/cctv/`(새 모듈), 선언 `cctv/pack.yaml` `tools` | 개발 | 갱신 때 교체 |
| 팩별 도구 목록 카탈로그(등록 필터의 입력) | 공항 시설(팩 선택) | `lib/hermes_packs/catalog.json` `packs.cctv.tools` — 기존 구조상 `pack.yaml`과 같은 목록을 함께 둔다(`generate_catalog()`는 cctv를 갱신하지 않음). 두 목록이 같은지는 AC-26이 검사 | 개발 | 갱신 때 교체 |
| 확대 도구의 등록 | 공항 시설 | team-kit 호스트 등록 `_register_cctv`(cctv 도구 두 개와 같은 자리) | 개발 | 갱신 때 교체 |
| 확대용 잘라 낸 임시 사진 | 칸 아님(호출 안 임시 파일) | 호출마다 임시 폴더, 끝나면 삭제 | 도구 | 호출 동안 |

점검표 답:
1. 첨부 목록의 원본은 기록장 `_meta.files` 하나다. 문은 그것을 읽어 돌려줄 뿐 사본을 만들지 않는다. team-kit·cctv도 저장하지 않는다. 참고 사진은 기존처럼 사물함에 복사본으로 저장한다(도구의 기존 동작, 원본은 사장 첨부가 아니라 참고 사진 자체).
2. 문은 공용 창고를 읽기만 한다. cctv 도구는 사장이 이번 글로 시킨 경우에만 사물함에 쓴다(기존 권한 검사 그대로).
3. 갱신은 시설 코드만 교체한다. 공용 창고·사물함은 보존한다(ARCHITECTURE 6절).
4. 코드·시험에 직원 이름·id, 방 id, 절대 경로를 넣지 않는다. 시험은 임시 `HERMES_HOME`만 쓴다. hejo `scan_private.py`, 운영 저장소 `./airport-check` 통과.
5. 경로는 문이 실행 중에 돌려준 값이라 다른 사장의 공항에서도 코드 수정 없이 같다. 확대 도구는 cctv 팩을 가진 직원에게만 등록되며, 판독 모델은 그 직원의 기존 보조 판독 설정(`call_llm(task='vision')`)을 쓴다. 직원 이름·모델 이름을 코드에 박지 않는다.
6. 확대 도구는 새 칸·새 저장 위치를 만들지 않는다. Hermes 기본 `vision` 켜기와 기본 도구 목록의 원본 칸 문제는 다루지 않는다(brainstorm "추가 요청").

## 1. 현황 [확인] 2026-11-26
1. 사장이 고객 응대 방에서 사진을 붙인 글로 `진행중` 참고 사진 저장을 두 번 요청했고, 두 번 모두 담당 직원의 `cctv_reference`가 `CCTV_REFERENCE_IMAGE_REQUIRED`를 돌려줬다. 같은 턴에 문 첨부 경로(`<HOME>/shared/hejo/files/<file_id>/<이름>.png`)의 사진 분석은 성공했다(로그 줄은 ops-targets.md).
2. 문 `owner_message`(`gate/adapter.py:547-566`, 공개 main·운영 줄 동일)는 `msg_id, text, chat_id, thread_id, answer_to, ts`만 돌려준다. 첨부는 기록 때 `_meta.files`에 등록된다(`gate/adapter.py:736-742`, 등록 형식 `gate/files.py:150-153`: `file_id, name, mime, …, employee, owner, path`).
3. 다른 프로필 어댑터는 같은 질의를 기본 프로필 문으로 넘긴다(`gate/adapter.py:95-96`). 결과 dict가 그대로 돌아온다.
4. team-kit `hermes_owner_chat.current_owner_message`는 문 결과를 검사한 뒤 dict 전체를 돌려준다. `learning.hejo_source`(`learning.py:209-224`)는 `'media': []`를 고정으로 넣는다.
5. `cctv/reference.py` `_image`(121-136행)는 `media`와 글 본문의 `[Image attached at: …]` 경로 중 정확히 하나를 고르고, 그 경로가 직원 홈의 `cache/images` 또는 `image_cache` 안일 때만 받는다. hejo 첨부 경로는 이 조건에 맞지 않아 ④만 고치면 `CCTV_REFERENCE_IMAGE_INVALID`로 막힌다.
6. Slack 경로의 `media`는 게이트웨이 사진 안내문에서 뽑은 경로다(`learning.py:324-387`). `media` 소비자는 cctv 참고 사진 도구 하나다(team-kit 전체 검색, 시험 제외).
7. 서버의 실제 문은 공개 main이 아닌 운영 줄 공용 릴리스 `7a5ef64`다(`<HOME>/plugins/hejo` 연결).
8. team-kit 실행본 `learning.py`·`cctv/reference.py`·`hermes_owner_chat.py`와 운영 저장소 `24773f6` 사본의 sha256이 같다(값은 handoff 0절).
9. 같은 대화에서 직원은 "이미지를 확대해서 볼 도구가 없어 받은 화면 설명 수준으로만 봤다"고 답했다. 게이트웨이는 사진을 미리 글 설명으로 바꿔 넘긴다(`gateway.log`의 `Image routing: text`). 담당 직원의 hejo·Slack 도구 목록에는 Hermes `vision`이 없다.
10. cctv 팩에는 이미 잘라내기 `vision.crop`(sips, 원본 해상도로 자른 뒤 판독 때 긴 변 1600px로 줄임)과 판독 모델 호출 `vision.model_caller`(`call_llm(task='vision')`)가 있다(`cctv/vision.py:182-198`, `233-246`). cctv 도구는 team-kit `_register_cctv`(`__init__.py:945-`)가 등록한다.

## 2. 문제
사장이 hejo 글에 붙인 사진은 문이 이미 검증해 기록했는데도, 참고 사진 도구는 그 사진을 "이번 글에 붙은 사진"으로 인정하지 못한다. 그래서 사장이 가르친 판별 기준 사진(예: 확대한 낙화 장면)을 저장할 수 없다.
또 직원은 사진을 짧은 글 설명으로만 받아서, 작은 불꽃처럼 사진 일부에만 있는 근거를 확대해 확인할 수 없다.

## 3. 범위
- 안: 문 `owner_message` 결과에 `files` 추가(공개 main + 운영 줄), team-kit `hejo_source`의 `media` 채우기, cctv `_image`의 문 증명 경로 허용, cctv 도구 상자에 확대 도구 `cctv_zoom` 추가(등록·`pack.yaml`·팩 README), 각 시험, 운영 적용(문 릴리스 설치·team-kit 실행본 교체·게이트웨이 재시작 1회, TASK-05).
- 밖: 사진만 있고 글이 없는 사장 글(기존처럼 증명 실패), 이름표·권한·방 규칙, `from_check` 경로, Slack 경로 동작, 앱·허브·통신 규격(`schemas/`), 다른 도구의 첨부 사용, Hermes 본체, Hermes 기본 `vision` 도구 켜기, 직원 도구 목록·직책의 원본 칸 개정, 배경 낙화 판독(`watch.py`)의 판독 방식, 게이트웨이 사진 전달 방식(`Image routing`).

## 4. 요구와 수락 기준

### REQ-RP-01 문이 사장 글의 첨부를 함께 돌려준다
- AC-01 (정상) Given 사장이 첨부 2개(사진 1, 문서 1)를 붙여 보낸 1:1 글. When `owner_message`로 그 글을 읽는다. Then 결과에 기존 6개 키가 기존 값 그대로 있고, `files`가 등록 순서대로 `{path, mime, name}` 2개다. `path`는 그 글의 `_meta.files` 등록 `path`와 같다.
- AC-02 (정상·경계) Given 첨부 없는 사장 글. Then `files == []`.
- AC-03 (정상·방) Given 방 글(받는 직원에 포함된 프로필). Then AC-01과 같은 `files`. 다른 프로필 어댑터가 기본 프로필로 넘겨 읽어도 같다.
- AC-04 (실패·범위 밖) 다른 직원·다른 대화·다른 스레드·없는 글·직원 글·지운 글·받는 직원이 아닌 방 프로필이면 기존처럼 `None`이다(첨부가 있어도).
- AC-05 (보존) 돌려준 `files`를 호출자가 고쳐도 다음 조회 결과와 기록장이 바뀌지 않는다.

### REQ-RP-02 team-kit이 문이 증명한 사진만 `media`로 넘긴다
- AC-06 (정상) Given 문 결과 `files`에 `image/png` 1개와 `application/pdf` 1개. When `hejo_source`. Then `media == [사진 path]`.
- AC-07 (경계·옛 문) Given `files` 키가 없는 문 결과. Then `media == []`이고 나머지 결과는 기준 커밋과 같다.
- AC-08 (보존) Slack 경로 `source()` 결과는 기준 커밋과 같다(기존 시험 기대값 무수정 통과).

### REQ-RP-03 참고 사진 도구가 문이 증명한 hejo 사진을 저장한다
- AC-09 (정상) Given hejo 고객 응대 방, 사장 글 "진행중 참고사진 저장"에 사진 1개. When `cctv_reference add label=진행중 user_said=<글 인용>`. Then `ok: true`, 참고 사진 폴더에 새 파일 1개(원본과 바이트 동일), `index.json`에 `label: 진행중` 항목 1개.
- AC-10 (정상·여러 장) Given 사진 2개. When `image_path` 없이 부른다. Then 기존처럼 `CCTV_REFERENCE_IMAGE_REQUIRED`. When 둘 중 하나의 `path`를 `image_path`로 준다. Then 그 사진만 저장.
- AC-11 (실패·위조 경로) Given 사장 글 본문에 `[Image attached at: <임시 홈 밖 파일>]`이 적혀 있고 문 `files`는 비었다. Then 기존처럼 `CCTV_REFERENCE_IMAGE_INVALID`(본문 경로에는 기존 보관함 규칙 그대로). `image_path`로 문 `files`에 없는 경로를 주면 `CCTV_REFERENCE_IMAGE_REQUIRED`.
- AC-12 (실패·파일 검사) 문이 증명한 경로라도 심볼릭 링크, 일반 파일 아님, 확장자가 png·jpg·jpeg·webp가 아님, 10 MiB 초과면 `CCTV_REFERENCE_IMAGE_INVALID`이고 참고 사진 폴더·`index.json`은 바뀌지 않는다.
- AC-13 (보존) 기존 cctv 시험과 team-kit 사장 증명 시험(`test_hejo_session_proof.py` 등) 기대값 무수정 통과. 권한 거절(방·사장·인용 불일치)은 첨부가 있어도 기존 오류 그대로.
- AC-14 (통합) 실제 문 어댑터(임시 홈) + team-kit `hejo_source` + `cctv_reference.handle`을 묶어 AC-09가 성립한다(가짜 adapter로 대신하지 않음).

### REQ-RP-05 cctv 도구 상자의 확대 도구
사장 대화에서 담당 직원이 사진 한 장의 한 영역을 원본 해상도로 잘라 판독 모델에게 질문하고, 그 답을 받는다. 아무것도 저장하지 않는다.
- AC-18 (정상·사장 첨부) Given hejo 고객 응대 방, 사장 글에 문이 증명한 사진 1장(W×H px). When `cctv_zoom source=attached region={x:0.5,y:0.6,w:0.25,h:0.2} question="작은 불꽃이 흩날리나?"`. Then `ok: true`, `answer`가 비어 있지 않음(최대 1500자). 판독 모델은 이미지 1장을 받았고, 줄이기 전 잘린 크기 = (round(0.25W), round(0.2H)), 시작 위치 = (round(0.5W), round(0.6H))다(±1px). 받은 질문에 사장 질문 원문이 들어 있다. 호출 뒤 참고 사진 폴더·`index.json`·캡처 폴더 변화 0, 임시 파일 0.
- AC-19 (정상·방금 확인한 화면) Given 이 대화에서 `cctv_now`로 확인한 화면이 `from_check` 저장과 같은 유효 조건 안에 있다. When `source=check`와 영역을 준다. Then 그 캡처를 잘라 AC-18과 같은 판정을 한다. 유효 조건 밖이면 `CCTV_REFERENCE_CHECK_REQUIRED`이고 모델 호출 0.
- AC-20 (정상·참고 사진) When `source=reference id=<저장된 id>`. Then 그 참고 사진을 잘라 판독한다. 없는 id면 `CCTV_REFERENCE_UNKNOWN`이고 모델 호출 0.
- AC-21 (경계) `region`을 생략하면 자르지 않은 전체 사진 1장을 판독한다.
- AC-22 (실패·영역) `region` 값이 0~1 밖이거나, x+w·y+h > 1, w·h < 0.02, 잘린 변 < 16px, 키가 빠졌거나 숫자가 아니면 `CCTV_ZOOM_REGION_INVALID`이고 모델 호출 0.
- AC-23 (실패·사진 고르기) `source=attached`의 사진 고르기는 참고 사진 저장(REQ-RP-03)과 같은 함수를 쓴다. 첨부 없음·여러 장인데 `image_path` 없음·문 `files`에 없는 경로는 `CCTV_REFERENCE_IMAGE_REQUIRED`, 파일 검사 실패는 `CCTV_REFERENCE_IMAGE_INVALID`이고 모델 호출 0.
- AC-24 (실패·권한) 다음 경우 모두 모델 호출 0이고 상태 변화가 없다. 고객 대화(사장이 아닌 사용자)는 `CCTV_REFERENCE_OWNER_CHAT_REQUIRED`. 예약 실행(`HERMES_CRON_SESSION` 설정)도 사장 hejo 방 환경 그대로 `CCTV_REFERENCE_OWNER_CHAT_REQUIRED`. 단발 실행(`HERMES_SINGLE_QUERY_SESSION` 설정)도 같은 코드(`write_policy.background`가 owner_chat을 거절, `write_policy.py:58-65`). 고객 응대 방이나 직원 방이 아닌 hejo 방은 `CCTV_REFERENCE_ROOM_REQUIRED`. `question`이 비었거나 300자를 넘으면 `CCTV_ZOOM_ARGUMENTS_INVALID`.
- AC-25 (실패·모델) 판독 모델 호출이 예외를 내거나 시간을 넘기면 `ok: false, error: CCTV_ZOOM_MODEL_FAILED`. 임시 파일 0, 다른 상태 변화 0.
- AC-26 (등록) cctv 팩을 가진 직원에게만 `cctv_zoom`이 `cctv_reference`·`cctv_now`와 같은 toolset으로 등록된다. 등록 덤프(PACK-RESTORE AT-PR-06a 방식)를 비교하면 그 직원에는 `cctv_zoom` 하나만 추가되고 나머지 도구와 스키마는 같다. 다른 직원에는 변화가 없다. `pack.yaml` `tools`와 팩 카탈로그 `lib/hermes_packs/catalog.json`의 `packs.cctv.tools`가 둘 다 `[cctv_reference, cctv_now, cctv_zoom]`이다(등록 필터 `pack_selection.PackContext.register_tool`이 카탈로그를 읽는다. 선례: `cctv_now` 추가 커밋 `8d17bfe3`이 두 파일을 함께 고침). cctv 팩을 켜지 않은 직원의 등록 대역에서는 `cctv_zoom`이 `cctv_reference`·`cctv_now`와 똑같이 걸러진다.

### REQ-RP-04 운영 적용
- AC-15 (운영 문) 공용 릴리스가 운영 줄 + 이 작업 커밋으로 바뀌고, 재시작 뒤 `gateway.log`에 hejo·Slack·photon 연결 줄 수가 재시작 전 기준과 같다. 새 오류 줄 문장은 기준 목록 안에 있다(PACK-RESTORE AT-PR-07 방식).
- AC-16 (운영 team-kit) 적용 대상은 team-kit 실행본의 기존 파일 `__init__.py`, `lib/hermes_team_services/learning.py`, `lib/hermes_packs/cctv/reference.py`, `lib/hermes_packs/cctv/pack.yaml`, `lib/hermes_packs/cctv/README.md`, `lib/hermes_packs/catalog.json`과 그 시험 파일, 새 파일 = TASK-04의 확대 모듈과 새 시험 파일(구현 담당이 impl-report에 전체 목록을 적는다)이다. 적용 뒤 각 파일의 sha256 = TASK-03·04 후보 커밋의 같은 파일이다. 운영 저장소 `./sync`·`./airport-check` 종료 0, 커밋 파일 = 이 목록과 이 작업 운영 문서뿐이다.
- AC-28 (롤백 회복) 롤백을 실행하면(실제 롤백 때, 또는 적용 전 임시 사본 홈에서 연습) 기존 파일 sha256이 모두 적용 전 기록과 같고, 새 파일은 하나도 남지 않으며, `<HOME>/plugins/hejo`는 적용 전 릴리스를 가리킨다. 재시작 뒤 등록 덤프가 적용 전 덤프와 같다(`cctv_zoom` 없음, 나머지 도구·스키마 동일).
- AC-17 (실물·관측) 재시작 뒤 사장이 hejo에서 사진을 붙여 참고 사진 저장을 요청하면 담당 직원의 `cctv_reference`가 `ok: true`로 끝나고 `index.json`에 항목이 생긴다. 사장 요청 전에는 "관측 대기"다. 구현 담당은 메시지를 대신 보내지 않는다.
- AC-27 (실물·관측) 재시작 뒤 사장이 사진을 붙여 한 부분을 자세히 보라고 하면, 같은 턴에서 (가) 담당 직원이 `cctv_zoom`을 호출해 도구 결과가 `ok: true`이고 `answer`가 비어 있지 않으며, (나) 그 턴의 직원 최종 답변이 도구 `answer`의 판독 내용(그 영역에서 본 것)을 전달하고 "확대할 도구가 없다"·"설명 수준으로만 봤다" 같은 문장이 없다. (나)는 `state.db`의 같은 세션 tool 결과 행과 다음 assistant 행을 읽기 전용으로 짝지어 확인한다. 사장 요청 전에는 "관측 대기"다.

## 5. 설계
### 5.1 자료 흐름(변경 후)
사장 글(첨부) → 문 기록장 `_meta.files` → 직원 턴에서 cctv 도구 → team-kit `current_owner_message` → 문 `owner_message`(+`files`) → `hejo_source`가 `image/*`만 `media`로 → `_image`가 `media`에서 고름 → 사물함에 복사.
확대: 직원 턴에서 `cctv_zoom` → 같은 권한 검사 → 같은 사진 고르기(첨부·방금 확인한 화면·참고 사진) → `vision.crop`으로 임시 폴더에 영역 자르기 → `vision.model_caller`(직원 보조 판독 모델)에 질문 → 답만 돌려줌, 임시 파일 삭제.

### 5.2 계약
- 문 `owner_message` 결과(Python dict, 문↔team-kit 내부 계약): 기존 6개 키 유지 + `files: list[{path: str, mime: str, name: str}]`. 원본은 `_meta.files`이며 등록 순서를 지킨다. 범위 검사 실패 때 `None`(기존). `employee`·`owner`·`file_id` 같은 다른 등록 필드는 내보내지 않는다(소비자 없음).
- `hejo_source` 결과의 `media`: 문 `files` 중 `mime`이 `image/`로 시작하는 `path` 목록, 문 순서. `files`가 없거나 목록이 아니면 `[]`.
- `_image`: 후보 = `media` ∪ 본문 표시 경로(기존). 고르기 규칙은 기존과 같다. 고른 경로가 `media`(문 증명)에서 왔고 플랫폼이 hejo면 보관함 위치 검사를 건너뛰고 AC-12 검사(링크 아님·일반 파일·확장자·크기)를 한다. 그 밖의 경로는 기존 보관함 규칙 그대로다. 어디서 온 경로인지는 `handle`이 받은 출처로 정하며, 도구 인자로 정하지 않는다.
- 동작 변경은 hejo 사장 글에 첨부가 있을 때만 일어난다. 나머지는 동작 보존이다.
- `cctv_zoom`(새 도구 스키마, 이 작업이 원본): 인자 `source`(`attached`|`check`|`reference`, 필수), `image_path`(attached에서 여러 장일 때), `id`(reference), `region`(`{x,y,w,h}`, 사진 전체 기준 0~1 비율, 선택), `question`(필수, 1~300자). 결과 `{ok, answer, source, region_px:[left,top,width,height] 또는 null}` 또는 `{ok:false, error, message}`. 사진 고르기(attached·check·reference)는 `cctv_reference`와 같은 함수를 쓰고, 권한 검사는 같은 `Authority`를 쓴다. 자르기는 `vision.crop`, 판독은 `vision.model_caller`를 다시 쓴다. 새 이미지 처리나 모델 호출 구현을 만들지 않는다. 결과 사진은 호출마다 임시 폴더에 두었다가 끝나면 지운다. 도구 설명에는 "사장이 사진의 한 부분을 자세히 보라고 하거나, 작은 근거(흩날리는 불꽃 등)를 확인해야 할 때 쓴다. 판독만 하고 저장·판정 기록은 하지 않는다"를 적는다.

### 5.3 대안(설계 단계)
- 채택: 문 증명 경로만 보관함 검사 면제(5.2).
- 기각: cctv가 `<HOME>/shared/hejo/files`를 허용 위치로 계산. 프로필 홈과 루트 홈 관계를 코드에 박아야 하고, 문이 아닌 곳의 같은 폴더 파일도 받게 된다.
- 기각: 문이 첨부를 직원 `image_cache`로 복사. 두 번째 사본이 생기고(원칙 1) 정리 책임이 늘어난다.
- 확대 채택: cctv 도구 상자에 `cctv_zoom`(사용자 결정). 사진 고르기·권한은 `cctv_reference`와, 자르기·판독은 배경 판독과 같은 함수를 쓴다.
- 확대 기각: 담당 직원에게 Hermes 기본 `vision` 켜기(+시설 경로 보호). 기본 도구를 켜는 원본 칸이 없고(GAP), 고객 응대 직원에게 웹 주소·임의 경로 판독을 여는 보호를 새로 만들어야 한다. 사용자가 "도구 상자에 넣는다"로 대체했다.
- 확대 기각: Hermes `vision_analyze` 처리기를 cctv 도구 안에서 직접 부르기. 본체 내부 함수에 묶이고 판독 모델 경로가 배경 판독과 둘로 갈린다.

### 5.4 기존 경로 판정
| 대상 | 판정 | 내용 |
|---|---|---|
| 문 `owner_message` 6개 키 | 유지 | `files`만 추가 |
| `hejo_source`의 `'media': []` 고정 | 교체 | 문 `files`에서 계산(옛 문이면 `[]`) |
| `_image` 보관함 위치 검사 | 유지 | 문 증명 hejo 경로만 예외 |
| `test_owner_query.py`의 결과 전체 비교 | 유지(기대값에 `files: []` 추가) | 계약 추가에 따른 기대값 갱신. 이 줄 외 기대값 수정 금지 |
| `reference.py`의 사진 고르기(`_image`·`_checked_image`·참고 사진 찾기) | 통합 | 저장과 확대가 같은 함수를 부른다. 같은 규칙을 두 곳에 복사하지 않는다 |
| `vision.crop`·`vision.model_caller` | 유지(재사용) | 배경 판독 동작 불변(기존 cctv 시험 무수정) |

### 5.5 롤백
- 문: 적용 전 `<HOME>/plugins/hejo`가 가리키는 릴리스 폴더(현재 `7a5ef64…`)를 기록 → 되돌릴 때 그 폴더로 `install/hejo-release` 재연결(또는 기록한 커밋을 임시 worktree에서 다시 설치) → 재시작.
- team-kit: AC-16 목록의 기존 파일 실행본을 작업 문서 밖 0700 임시 폴더에 보관하고(경로·sha256 기록), 새 파일 목록(`NEW_FILES`)을 기록한다. 되돌릴 때는 기존 파일을 임시 파일+이름 바꾸기로 복원하고, `NEW_FILES`를 지우고, `__pycache__`의 새 모듈 캐시도 지운다 → 재시작 → AC-28로 회복을 확인한다.
- 조건: 재시작 뒤 연결 줄 수가 기준보다 적거나, 기준 목록 밖 새 오류 줄이 있거나, 등록 도구가 빠지면 두 쪽 모두 되돌린다. 재시작은 운영 저장소 `AGENTS.md`의 재시작 절차(처리 중 턴 0, 직전 시작 뒤 300초 초과)만 쓴다. 이 작업이 허가하는 재시작: 적용 1회 + 롤백 1회.

## 6. 증거 수준(공통 5절)
AC-01~14·18~25 = 2(대역·임시 홈, AC-14는 실제 문 코드, 확대 시험의 판독 모델은 대역), AC-26 = 3(실제 게이트웨이 등록 덤프), AC-15·16 = 3(실제 게이트웨이), AC-28 = 3(실제 롤백 때) 또는 2(임시 사본 홈 연습), AC-17·27 = 4(사장의 실제 요청 관측).
