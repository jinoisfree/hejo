[설계 인계: HEJO-REF-PHOTO TASK-01~04 / hejo 사장 글 사진을 CCTV 참고 사진으로 저장 + cctv 도구 상자의 확대 도구]

0. 기준: hejo 공개 `github/main` `018036c`, 운영 문 줄 `hejo-discord-sections-ops2-20261126` tip `d0336c8`(실행 중 공용 릴리스 `7a5ef64` + 시험만 바뀐 커밋), 운영 저장소 `24773f6072ace778c322284500db1fc04a7b82f1` / spec 3판(승인 2판 + verdict V-1 카탈로그 보완) / 2026-11-26 / 계획 검증 대기, 사용자가 계획을 보고 구현 담당을 고르면 승인 / 연합개발
   team-kit 실행본 sha256(운영 저장소 사본과 동일 확인):
   learning.py c031a239be7045101fa2ab7d4680c1992fdfe1d3ab3afde9854e04614d126848
   cctv/reference.py a9c008b5948182ea20ce07f8a9bbe17349ebf6392a9b724951bd312fa921c235
   hermes_owner_chat.py f30dae7d87ff85100ff4716199dffffdf2aa4f5dcda2e4f756a56ec4b732cac0 (읽기만, 바꾸지 않음)
   __init__.py 4ca0e6a3c0fe80a23e97daa9b777fc5097d44bd0039f5a3242b92b2d93c63c63
   cctv/pack.yaml 703925826b15a5ac6be8eb64011dae278875e5d81bfbddace320e4d7ae65ff2f
   cctv/README.md 4458893adcdeb942ab4372692b9fad914d60324e1339058fe9e1a87b6e03b6db
   hermes_packs/catalog.json cfb1a1f7bf3e20b5ecb6deff4fb4424801d18670ce935974971d11e03ae15f71 (운영 저장소 사본과 동일, 2026-11-26 검증 때 확인)
1. 공식 문서: [spec.md](spec.md)(0절 칸 표, 4절 AC, 5절 설계·롤백), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-REF-PHOTO.md](../../../tests/acceptance/HEJO-REF-PHOTO.md), [docs/ARCHITECTURE.md](../../ARCHITECTURE.md), 운영 저장소 `AGENTS.md`(team-kit 원본=실행본, `./sync`, `./airport-check`), team-kit worktree 개발 절차 [HEJO-CONNECTIONS design 7.1](../HEJO-CONNECTIONS-20261120/design.md), 비공개 대응표 `<운영 저장소>/docs/changes/HEJO-REF-PHOTO-20261126/ops-targets.md`
2. 요구와 수락 기준: REQ-RP-01~03·05, AC-01~14·18~26(가짜 홈 부분)(이번 인계). REQ-RP-04(AC-15~17·27, TASK-05 운영 적용)와 AC-26 운영 덤프는 이번 결과를 검토한 뒤 따로 인계한다. 핵심 실패: 문 증명이 아닌 경로(본문 표시·도구 인자)로 보관함 밖 파일이 저장·판독되거나, 범위 밖 프로필이 첨부 목록을 받거나, 확대 도구가 무언가를 저장하거나 권한 밖에서 모델을 부르거나, 기존 시험 기대값이 바뀌면 실패.
3. 유지할 계약: 문 `owner_message`의 기존 6개 키·`None` 규칙, `current_owner_message`·`current_owner_message_in_session` 검사, `cctv_reference`·`cctv_now` 스키마·오류 코드·권한 검사, 배경 판독(`watch.py`·`vision.crop`·`vision.model_caller`) 동작, Slack 경로 `source()` 결과, 기록장·첨부 저장 형식. 새 계약: `cctv_zoom` 스키마(spec 5.2).
4. 책임과 흐름: spec 5.1·5.2. 첨부 목록의 원본은 문 기록장 `_meta.files` 하나다. team-kit은 그 결과를 `media`로 옮기기만 하고, cctv는 문이 증명한 경로에만 보관함 위치 예외를 둔다. 사진 고르기(첨부·방금 확인한 화면·참고 사진)는 cctv 안의 한 곳에 두고 저장과 확대가 함께 쓴다. 확대는 기존 `vision.crop`·`vision.model_caller`만 쓴다.
5. 기존 경로 판정: spec 5.4.
6. 위험도: 고위험(사장 권한 증명 경로, spec 상단). 증거 수준: AC-01~14·18~25 = 2(AC-26 가짜 홈 부분 = 2). 이번 인계에서는 운영 실행본·게이트웨이·공용 릴리스를 바꾸지 않으므로 롤백 대상이 없다(운영 롤백은 spec 5.5, TASK-05).
7. 변경 성격: hejo 사장 글에 첨부가 있을 때만 의미가 바뀐다. 새 도구 `cctv_zoom`이 추가된다. 나머지는 동작 보존이다. 비교: AT-RP-02·07·08·13(기존 기대값 무수정), AT-RP-26(등록 차이는 `cctv_zoom` 하나).
8. 수락 시험: AT-RP-01~04·06~14·18~26(가짜 홈 부분). 명세 2판 / 코드 미작성 / 미실행 / 독립 검토는 계획 검증 대기. 기대값의 원본은 시험 명세다. AT-RP-05 번호는 없다(AC-05는 AT-RP-01이 확인).
9. 작업 범위
   TASK-01 공개 문(worktree `../.worktrees/hejo-ref-photo-public-20261126`, 브랜치 같은 이름, 시작 `github/main` `018036c`, 구현 담당이 생성):
     `gate/adapter.py` `owner_message`에 `files` 추가, `gate/tests/`에 AT-RP-01~04(기존 `test_owner_query.py` 기대 dict에는 `files: []`만 추가). 검사: `bash scripts/test.sh`(Hermes 시험 venv: 메모의 `HEJO_PYTHON`+`PYTHONPATH` 방식), 개인값 검사 `scan_private.py`(Hermes runtime venv Python). 커밋은 그 worktree에만 한다.
   TASK-02 운영 문 줄(worktree `../.worktrees/hejo-ref-photo-ops-20261126`, 브랜치 같은 이름, 시작 `d0336c8`): TASK-01과 같은 변경과 시험을 옮기고 같은 검사를 한다. 공용 릴리스 폴더 생성·`hejo-install`·재시작은 하지 않는다(TASK-05).
   TASK-03 team-kit(운영 저장소 worktree `../.worktrees/hermes-hejo-jino-ref-photo-20261126`, 시작 `24773f6`): HEJO-CONNECTIONS design 7.1처럼 실행본을 고치지 않고 worktree의 `hermes/plugin-store/team-kit`에서 `lib/hermes_team_services/learning.py`(`hejo_source`)·`lib/hermes_packs/cctv/reference.py`(`_image`와 출처 전달)를 고친다. AT-RP-06~13은 team-kit 시험에 넣는다. 착수 때 두 파일 worktree 사본과 실행본 sha256이 0절 값과 같은지 확인하고, 다르면 멈추고 보고한다.
     AT-RP-14는 TASK-02 worktree의 `gate/tests/`에 새 파일로 두고, `HEJO_TEAM_KIT_LIB`가 없으면 건너뛴다(기존 `gate/tests/support.py` 방식). `HEJO_TEAM_KIT_LIB=<TASK-03 worktree team-kit lib>`로 실행해 통과를 기록한다. team-kit 전체·cctv 시험은 기준(`24773f6`)과 후보를 같은 격리 환경에서 돌려 후보에만 있는 실패 노드가 0인지 대조한다(PACK-RESTORE AT-PR-08(나) 방식).
   TASK-04 확대 도구(TASK-03과 같은 worktree, TASK-03 커밋 뒤): `lib/hermes_packs/cctv/`에 새 모듈(이름은 구현 담당이 정함)로 `cctv_zoom` 스키마·처리기를 만들고, `__init__.py` `_register_cctv`에 `cctv_reference`와 같은 방식으로 등록한다. `pack.yaml` `tools`, 팩 카탈로그 `lib/hermes_packs/catalog.json`의 `packs.cctv.tools`(같은 순서), 팩 README 도구 목록에 추가한다. `generate_catalog()`와 팩 선택 규칙은 고치지 않는다(verdict V-1). 사진 고르기는 TASK-03에서 정리한 함수, 자르기는 `vision.crop`, 판독은 `vision.model_caller`를 쓴다(대역 주입이 가능하게). AT-RP-18~25와 AT-RP-26의 가짜 홈 등록 부분을 cctv 시험에 넣는다. 운영 등록 덤프(AT-RP-26 운영 부분)는 TASK-05에서 한다. 착수 때 `__init__.py`·`pack.yaml`·`README.md`·`catalog.json` 실행본 sha256이 0절 값과 같은지 확인하고, 다르면 멈추고 보고한다.
   impl-report에는 TASK-05 적용 대상 파일 전체 목록(기존 파일 + `NEW_FILES`)을 적는다(spec AC-16·5.5의 입력).
   보고: 세 worktree의 커밋 해시, 바꾼 파일, 시험 명령·종료 코드·통과 수와 로그 경로(각 worktree `.build/ref-photo/`)를 `impl-report.md`에 쓴다. 실제 직원 이름·방 id·개인 경로는 쓰지 않는다.
   금지: team-kit 실행본(`<HOME>/plugin-store`), `<HOME>/plugins/hejo` 링크, 공용 릴리스 폴더, 게이트웨이 재시작, `./sync`, 운영 저장소 main 커밋, Hermes 본체, 앱·허브·`schemas/`, 금고·`.env`·비밀 파일 열기, 실제 Slack·hejo·고객 메시지, git push, `--rebaseline`.
   선행: TASK-01 → 02 → 03 → 04. 병렬 갈래: 없음(tasks.md: 각 TASK가 앞 결과를 그대로 쓰고, TASK-03·04는 `cctv/reference.py`를 함께 고친다).
10. 가정·미확정: spec 5.2의 "출처로 정함"은 구현 방식이 자유다(예: `owner_message()`가 플랫폼과 함께 돌려줌). 도구 인자·글 본문으로 출처를 정하면 안 된다. 확대 도구 모듈 이름과 판독 질문 문구는 구현 담당이 정한다. 사장 질문 원문은 그대로 넣어야 한다. 착수 차단 사항 없음.
11. 사용자 확인: 브레인스토밍에서 대안 A와 연합개발·계획 검증을 선택했다. 같은 대화에서 확대 도구를 cctv 도구 상자에 넣고 같은 작업으로 묶기로 정했다(2026-11-26, brainstorm "추가 요청"). 첫 plan 화면에서 구현 담당을 고르는 것으로 이번 인계 범위를 승인한다. 운영 적용(TASK-05)은 별도 인계와 승인을 받는다.

[인계 전 점검]
- 운영 저장소 사본과 실행본 세 파일 sha256이 같다(2026-11-26 확인). 공개 main과 운영 줄의 `owner_message` 본문이 같다(`git show` 비교).
- 실행본 `__init__.py`·`cctv/pack.yaml`·`cctv/README.md`도 운영 저장소 사본과 sha256이 같다(2026-11-26 확인).
- G1: spec 3·4절. G2: spec 1·5절. G3: 시험 명세, 계획 검증 대기. G4: 위험도·롤백(spec 5.5)·REQ→AC→시험→TASK(tasks.md).
