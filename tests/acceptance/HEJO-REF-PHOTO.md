# HEJO-REF-PHOTO 수락 시험 명세

- 대상: [spec](../../docs/changes/HEJO-REF-PHOTO-20261126/spec.md) 3판 · 시험 명세 4판(verdict 4회 V-4로 AT-RP-15 보완)
- 상태: 명세 3판(검증 판정 V-1로 AT-RP-26 보완) / AT-RP-01~04·06~14 코드 작성·실행 통과(검증자 직접 실행 포함) / AT-RP-18~25·26(가)(나) 코드 작성·실행 통과(검증 2회) / AT-RP-28 실제 롤백 통과(수준 3) / AT-RP-15·16·17·26(다)·27 재적용 대기 / 독립 검토: 계획 검증 2회차 APPROVED(2판)
- 코드 위치(구현 담당이 만듦): 문 시험은 hejo `gate/tests/`(공개 main과 운영 줄 각각). team-kit 시험은 운영 저장소 worktree의 `hermes/plugin-store/team-kit/tests/`와 `lib/hermes_packs/cctv/tests/`. 기대값과 합격 기준은 이 문서가 원본이다.
- 공통 조건: 임시 `HERMES_HOME`, 가짜 명부, 가짜 사진(작은 PNG 바이트)만 쓴다. 실제 사장 설정·명부·사진을 읽지 않는다. 확대 시험(AT-RP-18~25)의 판독 모델은 받은 이미지·질문을 기록하는 대역이며 실제 모델을 부르지 않는다. AT-RP-15~17·26(운영 덤프)·27만 실행본·실제 게이트웨이를 본다.
- 기대값 출처: spec 4절 AC와 5.2 계약, 기준 커밋의 기존 시험 기대값.

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-RP-01 | AC-01·05 | 1:1에서 사진(`image/png`)·문서(`application/pdf`) 순으로 올려 보낸 사장 글 | 기존 6개 키 값이 첨부 없는 경우와 같은 규칙. `files` = 2개, 순서·`path`·`mime`·`name`이 기록장 `_meta.files`와 같음. 반환값의 `files[0]['path']`를 바꿔도 다음 조회 결과가 같음 |
| AT-RP-02 | AC-02 | 첨부 없는 사장 글 | `files == []`. 기존 `test_owner_query.py` 기대 dict에 `files: []`만 더해 통과 |
| AT-RP-03 | AC-03 | 방 글(받는 직원 포함) | 기본 프로필 문 직접 조회와 다른 프로필 어댑터(전달자) 조회가 같은 `files`를 돌려줌 |
| AT-RP-04 | AC-04 | 첨부 있는 사장 글에 대해 기존 `test_owner_query.py`의 거절 조합 전부 + 받는 직원이 아닌 방 프로필 | 모두 `None` |
| AT-RP-06 | AC-06 | 가짜 문 결과 `files=[png, pdf]`로 `hejo_source` | `media == [png path]` |
| AT-RP-07 | AC-07 | `files` 키 없는 문 결과 | `media == []`, 나머지 키·값이 기준 커밋 코드 결과와 같음 |
| AT-RP-08 | AC-08·13 | 기존 `test_learning*.py`, `test_hejo_session_proof.py`, `lib/hermes_packs/cctv/tests/test_cctv.py` 전체 | 기준 커밋과 같은 통과 수, 기대값 수정 0 |
| AT-RP-09 | AC-09 | hejo 방 세션 환경, 문 증명 사진 1개, `add label=진행중`, 인용 일치 | `ok: true`. 참고 사진 폴더 새 파일 1개, 원본과 sha256 같음. `index.json` 항목 1개 `label=진행중` |
| AT-RP-10 | AC-10 | 문 증명 사진 2개, (가) `image_path` 없음 (나) 둘째 `path` 지정 | (가) `CCTV_REFERENCE_IMAGE_REQUIRED`, 폴더 변화 0 (나) 둘째 사진만 저장 |
| AT-RP-11 | AC-11 | (가) 본문에 `[Image attached at: <임시 홈 밖 PNG>]`, 문 `files` 빔 (나) 문 `files`에 없는 경로를 `image_path`로 | (가) `CCTV_REFERENCE_IMAGE_INVALID` (나) `CCTV_REFERENCE_IMAGE_REQUIRED`. 둘 다 폴더·`index.json` 변화 0 |
| AT-RP-12 | AC-12 | 문 증명 경로가 (가) 다른 PNG를 가리키는 심볼릭 링크 (나) 폴더 (다) `.gif` (라) 10 MiB + 1바이트 PNG | 모두 `CCTV_REFERENCE_IMAGE_INVALID`, 폴더·`index.json` 변화 0 |
| AT-RP-13 | AC-13 | 첨부가 있는 상태에서 (가) 고객 응대 방·직원 방이 아닌 방 (나) 인용 불일치 (다) 사장 아님 | 기존과 같은 오류 코드(`ROOM_REQUIRED`·`QUOTE_MISMATCH`·`OWNER_CHAT_REQUIRED`), 변화 0 |
| AT-RP-14 | AC-14 | 실제 `HejoAdapter`(임시 홈)로 사장 글+사진을 기록하고, 그 턴 결합(`current_hejo_turn`)으로 `cctv_reference.handle` 호출 | AT-RP-09와 같은 결과. 가짜 adapter·가짜 `owner_message` 사용 금지 |
| AT-RP-15 | AC-15 | 재시작 직전: 직전 시작 뒤 300초 초과 확인, `<HOME>/plugins/hejo` 대상, 오류 로그 줄 수와 기준 경고 문장 목록. 재시작 뒤: 실행 중인 프로세스의 Python 환경을 다시 찾아 쓴다. 새 프로세스 시작 시각, `gateway.log`, `gateway.error.log` | `<HOME>/plugins/hejo` = 새 릴리스. 연결 줄 수(hejo·Slack·photon)가 재시작 전 기준과 같음. 새 오류 줄은 각각 (가) 기준 목록 안의 문장(문장마다 최대 1번)이거나 (나) `discord.http: We are being rate limited. PUT …/thread-members/… responded with 429. Retrying in`(Discord 글 따라가기 재시도, 기존 동작) 형태. (나)는 같은 기동 이후 두 로그의 `discord_follow_failed` 0건일 때만 허용. 그 밖의 새 줄 0 |
| AT-RP-16 | AC-16 | 적용 전 기록(기존 파일 sha256·`NEW_FILES` 목록·후보 커밋 해시), 적용 뒤 실행본, 운영 저장소 `./sync`, `./airport-check`, `git show --stat` | 적용 뒤 목록의 모든 파일 sha256 = 후보 커밋의 같은 파일. 목록 밖 실행본 변화 0. sync·airport-check 종료 0, 토큰 경고 없음. 커밋 파일 = 목록과 이 작업 운영 문서뿐 |
| AT-RP-17 | AC-17 | 재시작 뒤 사장이 시작한 요청의 담당 직원 `agent.log`와 참고 사진 `index.json` | `cctv_reference` 호출 뒤 `returned error` 없음, `index.json`에 그 시각 새 항목. 사장 요청 전에는 "관측 대기"(판정 부분 완료) |
| AT-RP-18 | AC-18 | hejo 방 세션, 문 증명 PNG(예: 400×300, 영역마다 색이 다른 가짜 그림), `source=attached`, `region={x:0.5,y:0.6,w:0.25,h:0.2}`, 질문. 판독 모델 대역이 받은 이미지와 질문을 기록 | `ok: true`, `answer` = 대역 답(1500자 이하로 자름). 대역이 받은 이미지 1장, 줄이기 전 잘린 크기 100×60·시작 (200,180)(±1px, 잘린 이미지의 색으로 위치 확인). 질문 원문 포함. `region_px=[200,180,100,60]`. 참고 사진 폴더·`index.json`·캡처 폴더 변화 0, 남은 임시 파일 0 |
| AT-RP-19 | AC-19 | (가) 같은 대화·유효 시간 안 `last_ask` 기록과 캡처 (나) 시간 초과 또는 다른 스레드 | (가) 그 캡처를 잘라 AT-RP-18과 같은 판정 (나) `CCTV_REFERENCE_CHECK_REQUIRED`, 모델 호출 0 |
| AT-RP-20 | AC-20 | (가) 저장된 참고 사진 id (나) 없는 id | (가) 그 사진을 잘라 판독 (나) `CCTV_REFERENCE_UNKNOWN`, 모델 호출 0 |
| AT-RP-21 | AC-21 | `region` 생략 | 대역이 받은 이미지 = 원본 전체(줄이기 전 크기 = 원본 크기), `region_px=null` |
| AT-RP-22 | AC-22 | `region`이 각각 x=-0.1 / x+w=1.1 / w=0.01 / 64×64 사진에서 w=0.2(잘린 변 13px) / `h` 빠짐 / `"0.5"`(문자열) | 모두 `CCTV_ZOOM_REGION_INVALID`, 모델 호출 0 |
| AT-RP-23 | AC-23 | AT-RP-10(가)·11·12와 같은 입력을 `source=attached`로 | 같은 오류 코드, 모델 호출 0. 저장과 확대가 같은 고르기 함수를 부름(코드 확인: 고르기 규칙이 한 곳에만 있음) |
| AT-RP-24 | AC-24 | 문 증명 사진이 있는 사장 hejo 고객 응대 방 환경에서 (가) 사용자 id가 사장이 아님 (나) 같은 환경 + `HERMES_CRON_SESSION=1` (다) 같은 환경 + `HERMES_SINGLE_QUERY_SESSION=1` (라) 고객 응대 방·직원 방이 아닌 hejo 방 (마) `question` 빈 값 (바) `question` 301자 | (가)(나)(다) `CCTV_REFERENCE_OWNER_CHAT_REQUIRED` (라) `CCTV_REFERENCE_ROOM_REQUIRED` (마)(바) `CCTV_ZOOM_ARGUMENTS_INVALID`. 모두 판독 대역 호출 0, 임시 파일·상태 변화 0 |
| AT-RP-25 | AC-25 | 대역이 예외를 냄, 시간 초과를 냄 | `CCTV_ZOOM_MODEL_FAILED`, 남은 임시 파일 0, 상태 변화 0 |
| AT-RP-26 | AC-26 | (가) `pack.yaml`과 `catalog.json`의 cctv `tools` (나) 실제 `pack_selection.scoped_context`/`PackContext`를 쓴 가짜 등록 대역에서 cctv 팩을 켠 직원·끈 직원의 등록 결과 (다) 운영 재시작 전후 등록 덤프(TASK-05) | (가) 둘 다 `[cctv_reference, cctv_now, cctv_zoom]`(순서 포함) (나) 켠 직원에만 세 도구 모두 등록, 끈 직원에는 세 도구 모두 0(`cctv_zoom`만 통과하면 실패) (다) 덤프 차이 = 그 직원의 `cctv_zoom` 추가 하나뿐 |
| AT-RP-27 | AC-27 | 재시작 뒤 사장이 사진을 붙여 시작한 "이 부분 자세히 봐" 요청 턴: `agent.log`, 담당 직원 `state.db`(읽기 전용)의 같은 세션 `cctv_zoom` tool 결과 행과 같은 턴(그 사장 글 다음, 다음 사장 글 전)의 마지막 assistant 행이자 사용자에게 보낸 답(도구 호출 없는 행, RP-04) | (가) `cctv_zoom` 호출 기록이 있고 `returned error` 없음, tool 결과 JSON `ok: true`·`answer` 비어 있지 않음 (나) 같은 턴 최종 assistant 답이 `answer`의 판독 내용을 전달함(검증자가 두 글을 나란히 증거 파일에 남기고 대조) + "확대"·"도구가 없"·"설명 수준" 부정 문장 0. 사장 요청 전에는 "관측 대기"(판정 부분 완료) |
| AT-RP-28 | AC-28 | 적용 전 임시 사본 홈(실행본 team-kit과 문 링크 대상을 복사한 0700 임시 폴더)에서 적용 → spec 5.5 롤백 절차 연습. 실제 롤백을 했다면 그 실행본 | 기존 파일 sha256 모두 적용 전 기록과 같음, `NEW_FILES`와 그 `__pycache__` 0개, 문 링크 = 적용 전 릴리스. 실제 롤백 때는 재시작 뒤 등록 덤프 = 적용 전 덤프(`cctv_zoom` 없음, 나머지 동일) |
