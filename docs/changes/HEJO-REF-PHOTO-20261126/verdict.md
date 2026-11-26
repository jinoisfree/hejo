## 검증 판정: HEJO-REF-PHOTO / 사장 사진 저장 + cctv 확대 도구 (1회, 2026-11-26)

1. 판정: **부분 완료**. TASK-01~03(사진 저장)은 승인 기준을 충족했다. TASK-04(확대 도구)는 설계 누락으로 구현되지 않았다. TASK-05(운영 적용·실물 관측)는 아직 인계하지 않았다.

2. 검증 조건: 교차 모델(구현 codex/gpt-6.2-sol, 검증 이 plan 대화). 설계를 쓴 대화가 검증했으므로 설계 적합성을 3절에서 따로 판정한다. 검토한 코드 상태:
   - 공개 문 `../.worktrees/hejo-ref-photo-public-20261126` `a05c456040f0f2471782e9a2e875c12298069e1e`
   - 운영 문 `../.worktrees/hejo-ref-photo-ops-20261126` `8f6315c2659521ac7231355c91626ec0ff17e19e`(문), `f7fdc1a6a43e04a34dc90385fe3193427d393414`(통합 시험)
   - team-kit `../.worktrees/hermes-hejo-jino-ref-photo-20261126` `6a933f478812cd485371466391128f27939eb183`
   - 실행본 team-kit은 바뀌지 않았다. 다섯 파일 sha256 앞 12자리가 handoff 0절과 같다(검증 때 확인).

3. 설계 적합성(4.2)
   - REQ-RP-01~03: 설계가 요구를 충족한다. 문은 권한 검사를 통과한 글에만 `_meta.files`의 `path·mime·name`을 새 dict로 돌려준다(`gate/adapter.py` `owner_message`). team-kit은 `image/*`만 `media`로 넘긴다(`learning.hejo_source`). cctv는 출처가 hejo이고 고른 경로가 문 증명 목록에 있을 때만 보관함 예외를 둔다. 출처는 증명된 원본의 `platform`에서 오며 도구 인자로 바꿀 수 없다. 본문 표시 경로와 Slack 경로는 기존 규칙 그대로다.
   - REQ-RP-05: **설계 결함**. spec 2판은 등록 선언을 `pack.yaml` `tools`만으로 정했다. 실제 등록 필터 `hermes_facility/pack_selection.py`의 `PackContext.register_tool`(45-52행)은 `hermes_packs/catalog.json`의 `packs.<팩>.tools`로 도구의 소속 팩을 판정한다. 카탈로그에 없는 이름은 소속 팩이 없는 것으로 보고 모든 직원에게 통과시킨다. `generate_catalog()`(69-80행)는 `workspace_commands` 선언이 있는 팩만 갱신하므로 cctv에는 해당하지 않는다. 선례로 `cctv_now`를 추가한 커밋 `8d17bfe3`은 `pack.yaml`과 `catalog.json`을 함께 고쳤다. 설계대로 구현하면 cctv 팩이 없는 직원에게도 `cctv_zoom`이 등록되는 권한 경계 위반이 생긴다. 구현 담당이 이를 재현하고(`pack-ownership-probe.log`) 구현 전에 멈춘 것은 맞는 판단이다.

4. 직접 확인한 것
   - 코드: 위 세 커밋의 diff를 읽었다. 공개·운영 문 변경은 `git patch-id --stable`이 같다. 보고에 없는 제품 파일 변경은 없었다(커밋별 `--stat` 대조).
   - 실행(검증자, 임시 짧은 `--basetemp`, Hermes 시험 venv와 최신 설치 workspace, 로그 `/tmp/rp-verify/`, 작업 뒤 보존 안 함):
     - 공개 문 `pytest gate/tests/test_owner_query.py gate/tests/test_owner_query_attachments.py`: 종료 0, 5개 통과.
     - 운영 문 같은 명령: 종료 0, 5개 통과.
     - 운영 문 `HEJO_TEAM_KIT_LIB=<후보 team-kit lib> pytest gate/tests/test_reference_photo_integration.py`(AT-RP-14): 종료 0, 1개 통과.
     - team-kit 새 시험 `tests/test_learning_hejo_media.py lib/hermes_packs/cctv/tests/test_hejo_reference_photo.py`: 종료 0, 14개 통과.
     - 보존 확인 `lib/hermes_packs/cctv/tests tests/test_hejo_session_proof.py tests/test_learning.py tests/test_learning_media_source.py`: 기준 `24773f6` 종료 1(675 통과·7 실패), 후보 종료 1(686 통과·7 실패). 실패 7개 노드(`test_channel_index.py` 사이트 금고 색인 6개, `test_startup.py` 1개)는 양쪽이 같다. 이 검증 환경에서만 나는 기존 실패이고 이번 변경과 무관하다. 구현 보고는 같은 묶음 577→588 전부 통과로, 환경 차이다.
   - 처음에는 기본 임시 경로로 돌려 문 시험이 `connect()`에서 실패했다. 짧은 `--basetemp`로 바꾸자 통과했다. 원인은 시험 환경의 Unix 소켓 경로 길이로 보이며 제품 결함이 아니다.
   - 증거 수준: AC-01~14 = 2(대역·임시 홈, 실제 문 코드 통합) 도달. AC-15~17·26(운영)·27·28은 미실행(TASK-05).

5. 지적 목록과 처분
   - V-1
     - 위치: spec 2판 AC-16·AC-26·5.2, handoff TASK-04, 수락 시험 AT-RP-26
     - 위반 기준: 30-verification 4.2(설계가 요구를 충족하는가), REQ-RP-05·AC-26
     - 근거: 3절. `catalog.json` 누락 시 팩 미보유 직원에게 도구가 등록된다(구현 담당 재현, 코드 45-52행 확인)
     - 등급: 차단 / 보낼 곳: 기획설계
     - 처분: 수정. spec 3판에서 AC-16 파일 목록과 칸 표에 `catalog.json`을 넣었다. AC-26·AT-RP-26에는 두 목록 일치와, 실제 `PackContext`로 팩을 끈 직원에게 세 도구가 모두 걸러지는지를 넣었다. handoff TASK-04 범위와 기준 sha256도 갱신했다. 사용자 요구·범위는 바뀌지 않았다(설계·계약 오류).
   - V-2
     - 위치: `docs/changes/HEJO-REF-PHOTO-20261126/impl-report.md`
     - 근거: 저장소에 커밋되지 않은 상태였다
     - 등급: 비차단 / 처분: 이 판정과 함께 계획 담당이 문서 커밋에 포함(내용 수정 없음)
   - 기술 부채 T-1: `catalog.json`과 각 `pack.yaml`이 같은 도구 목록을 두 곳에 둔다. `generate_catalog()`는 일부 팩만 갱신한다. 이 작업 전부터 있던 구조라 이번에는 두 곳을 같게 맞추고 AC-26으로 일치를 검사하는 데 그친다. 단일 원본화는 별도 근간 작업 후보다.

6. 기획설계로 넘긴 것: V-1(처리 완료, spec 3판).

7. 미검증 범위와 남은 위험
   - TASK-04 전부(AT-RP-18~26).
   - TASK-05의 운영 적용·롤백 연습·재시작·실물 관측(AT-RP-15~17·27·28). AT-RP-27에는 RP-04(같은 턴의 마지막 사용자 표시 답 선택)를 TASK-05 인계 때 반영한다.
   - 운영 문 전체 시험의 Google 노드 7개 실패는 기준에서도 같다(구현 보고·로그). 원인 미확정인 expiry 변이 1건은 이번 변경과 무관하다고 보고됐으나 검증자가 따로 재현하지 않았다.

8. 원인 분류와 완료까지 남은 조건
   - 원인: 설계·계약 오류(요구 불변). 팩 카탈로그 등록 경로를 설계에서 빠뜨렸다.
   - 남은 조건: (1) spec 3판 기준 TASK-04 구현과 AT-RP-18~26(가짜 홈) 통과 (2) 계획 담당 재검증 (3) TASK-05 별도 인계로 운영 적용·롤백 연습·실물 관측 (4) 현재 명세 반영.

9. 현재 명세 반영 요청: 아직 없음(완료 판정 뒤).

---

## 검증 판정: HEJO-REF-PHOTO (2회, 2026-11-26, TASK-04 재인계 결과)

1. 판정: **부분 완료**. TASK-01~04는 승인 기준(증거 수준 2)을 충족했다. 고위험 작업에 필요한 운영 증거(수준 3·4)와 TASK-05(운영 적용·롤백·실물 관측)가 남아 있어 완료로 판정하지 않는다.
2. 검증 조건: 교차 모델(구현 codex/gpt-6.2-sol, 검증 이 plan 대화). 검토한 코드는 team-kit `f94048324427b8f75a1c547f75cbfa50fe55c294`(작업 트리 `../.worktrees/hermes-hejo-jino-ref-photo-20261126`, 작업 트리 깨끗함), 문은 1회 판정 그대로(`a05c456`·`8f6315c`·`f7fdc1a`, 변경 없음 → 결과 재사용).
3. 설계 적합성(4.2): V-1 보완 뒤의 spec 3판이 REQ-RP-05를 충족한다. 등록은 `_register_cctv`의 같은 toolset이고, 소속 판정은 `pack.yaml`과 `catalog.json` 두 목록이 같아야 한다. 실제 `PackContext`로 팩을 끈 직원에게 세 도구가 모두 걸러지는 것을 시험이 확인한다(카탈로그에서 확대 이름만 뺀 변이 사본에서 실패하는 것도 구현 보고 로그로 확인). 확대는 저장 도구와 같은 `Authority`·사진 고르기 함수(`reference._image`·`_checked_image`)와 기존 `vision.crop`·`vision.model_caller`만 쓴다. 새 이미지 처리나 모델 경로는 없다.
   - 설계에 없던 점 2가지는 수용한다. (가) 참고 사진 ID로 판독할 때 `비`·`비아님` 사진은 `CCTV_REFERENCE_UNKNOWN`으로 거부한다. 팩 스키마가 이미 "학습 사진 수집 전용, 판독에 쓰지 않음"이라고 정해 두었으므로 기존 규칙을 지킨 것이다. (나) 반올림으로 한 픽셀 넘칠 때 시작 좌표를 안쪽으로 보정한다. AC-18의 ±1px 허용 안이다.
4. 직접 확인한 것(검증자 실행, 로그 `/tmp/rp-verify2/`, 보존 안 함)
   - diff 읽기: `__init__.py`(+4), `catalog.json`·`pack.yaml`(`cctv_zoom` 추가, 같은 순서), `reference.py`(`_read_index`·`_find`·`_stored_image` 분리, 기존 `_index`·`_remove` 동작 보존), `zoom.py`(137행), `test_zoom.py`, README 1줄. 보고에 없는 변경은 없었다.
   - `pytest lib/hermes_packs/cctv/tests/test_zoom.py`: 종료 0, 36 passed(AT-RP-18~25·26(가)(나)). 시험 사진은 위치마다 색이 다른 가짜 PNG이고, 기대 잘림은 PIL `crop`으로 따로 계산해 바이트까지 비교한다. 구현과 독립적인 기대값이다.
   - `pytest lib/hermes_packs/cctv/tests tests/test_learning_hejo_media.py tests/test_hejo_session_proof.py`: 종료 1, 629 passed·7 failed. 실패 7개는 1회 판정에서 기준 `24773f6`에도 있던 같은 노드다(이 검증 환경의 기존 실패).
   - 실행본 team-kit 6개 파일 sha256이 적용 전 값과 같고, `cctv/zoom.py`는 실행본에 없다. 운영 쪽 변경이 없음을 확인했다.
   - 후보 blob 해시를 표본 확인했다. `zoom.py`의 `git show f9404832:… | shasum` 앞자리 `4234d35884287306`이 impl-report 표와 같다.
5. 지적: 새 차단·비차단 지적 없음. V-1은 수정 확인으로 닫는다. V-2는 1회 커밋에 포함돼 닫혔고, 이번 impl-report 추가분도 이 판정과 함께 커밋한다. 기술 부채 T-1은 유지한다.
6. 기획설계로 넘긴 것: TASK-05 인계서 [handoff-task05.md](handoff-task05.md). 수락 시험 AT-RP-27에는 RP-04를 반영했다(같은 턴의 마지막 사용자 표시 답).
7. 미검증 범위: 운영 적용, 롤백 연습·실제 롤백, 재시작 뒤 연결·등록 덤프(AT-RP-15·16·26(다)·28), 실물 저장·확대(AT-RP-17·27).
8. 남은 조건(원인 분류: 해당 없음, 계획된 남은 단계): 사용자의 운영 적용 승인 → TASK-05 실행 → 재검증 → 실물 관측 → 현재 명세 반영.
9. 현재 명세 반영 요청: 아직 없음.

---

## 검증 판정: HEJO-REF-PHOTO (3회, 2026-11-26, TASK-05 1차 착수 결과)

1. 판정: **부분 완료**. 구현 담당은 TASK-05 (1) 사전 확인과 (2) 임시 사본 롤백 연습(AT-RP-28 수준 2)을 마쳤다. 그 뒤 운영 저장소의 범위 밖 미커밋 변경 7개 때문에 (3) 이전에 멈췄다. 운영 실행본·문 링크는 바뀌지 않았다(impl-report `final-readonly.json`).
2. 검증 조건: 교차 모델. 운영 저장소 main `142af0e7` 작업 트리와 실행본을 읽기 전용으로 직접 확인했다.
3. 설계 적합성(4.2): 인계서가 운영 저장소 수집(`./sync`)의 성격과 재시작 전 조건(운영 `AGENTS.md` 149행)을 어떻게 판정할지 적지 않았다. 그래서 구현 담당이 안전 쪽으로 멈췄다. 멈춘 판단 자체는 규칙에 맞다. 다만 근거가 된 두 전제는 사실과 다르다(4절).
4. 직접 확인한 것
   - 범위 밖 7개(`hermes/config.yaml`, `hermes/profiles/<직원>/…` 5개, `launchd/ai.hermes.gateway.plist`)를 실행 원본과 `cmp`로 비교했다. 6개는 원본과 바이트가 같다. 담당 직원 `MEMORY.md` 1개는 원본에 기억 2줄이 더 있다(원본이 더 최신). 이 파일들은 운영 `AGENTS.md`와 `sync` 머리말("`hermes/`·`launchd/`는 ~/.hermes·LaunchAgents의 미러, 매번 다시 만든다")대로 원본이 아니라 미러다. `./sync`가 지우고 다시 모아도 같은 내용(또는 더 최신 원본)이 다시 생긴다. 잃는 데이터가 없다.
   - 149행의 "다른 작업의 미커밋 변경"은 재시작이 새로 불러올 플러그인 코드 변경을 막으려는 조건이다. team-kit 실행본의 이 작업 밖 변경은 0개다(구현 보고). 실행 원본 `config.yaml` 수정 시각 09:01과 gateway plist 07:50은 현재 게이트웨이 시작(착수 점검 때 시작 뒤 22877초, 약 15시)보다 앞선다. 그래서 이번 재시작이 다른 작업의 보류 변경을 새로 켜지 않는다.
   - 이전 적용 선례(HEJO-PACK-RESTORE)도 같은 운영 저장소에서 전체 `./sync` → `./airport-check` → `git commit --only`를 썼다.
5. 지적
   - V-3(차단, 보낼 곳: 기획설계, 원인: 설계·계약 오류 — 인계서 불명확): handoff-task05에 수집·검사·재시작 조건의 판정 방법을 보완했다(아래 "보완 1회"). 구현 담당의 멈춤은 정당한 처분으로 수락한다.
   - 기존 지적은 모두 닫혀 있다.
6. 미검증 범위: AT-RP-15·16·26(다)·28(실제 롤백 때)·17·27.
7. 남은 조건: 보완된 handoff-task05로 (1) 재확인부터 다시 실행 → 재검증 → 실물 관측 → 현재 명세 반영.

---

## 검증 판정: HEJO-REF-PHOTO (4회, 2026-11-26, TASK-05 재개 결과)

1. 판정: **부분 완료**. 운영 적용 후 AT-RP-15 로그 기준 미충족으로 롤백했다. 실제 롤백(AT-RP-28)은 증거 수준 3으로 통과했다. 사진 저장·확대는 아직 운영에 없다.
2. 검증 조건: 교차 모델. 실행 원본·로그·공용 릴리스를 읽기 전용으로 직접 확인했다.
3. 설계 적합성(4.2): 적용 자체는 설계대로 동작했다(연결 hejo 6·Slack 6·photon 1 유지, 등록 차이 = 담당 직원 `cctv_zoom` 하나). 실패 판정의 원인은 수락 시험 AT-RP-15의 기준 범위(아래 V-4)와 검사 절차의 실행 환경 고정(V-5)이다. 제품 코드 결함은 아니다.
4. 직접 확인한 것
   - 현재 상태: `<HOME>/plugins/hejo` → `7a5ef64b1955-discord-sections`(RELEASE `7a5ef64b19555282a878dc9516be5007cb06ee26`). team-kit 기존 6개 sha256 = 적용 전 값, `cctv/zoom.py` 없음. 후보 릴리스 폴더 `f7fdc1a6a43e-ref-photo`는 공용 릴리스 폴더에 보존돼 있다(링크되지 않음).
   - 기준 밖 3줄: 적용 기동 뒤 `gateway.error.log` 21:26:51~53의 `discord.http: We are being rate limited. PUT …/channels/<post>/thread-members/<owner> responded with 429. Retrying in N seconds`(21:28에 같은 문장 2줄 더). 이것은 문의 Discord 글 따라가기(`gate/discord.py` `_follow`)가 재기동 뒤 첫 전송마다 사장을 글 참여자로 다시 넣는 PUT이다(따라간 글 목록은 메모리에만 있어 재기동 때 비어진다). discord.py가 자동으로 재시도했고, 따라가기 실패(`discord_follow_failed`)는 두 로그 모두 0건이다. 후보 문의 변경(`git diff 7a5ef64 f7fdc1a -- gate`)은 `adapter.py` `owner_message`와 시험뿐이고 `discord.py`는 같다. 그래서 이 경고는 기존 동작이며, 재기동 직후 Discord로 나가는 글이 몰렸을 때 나타난다. 기준 목록을 만든 직전 재기동(11:07)에는 그런 전송이 없어 목록에 들지 않았다.
   - 실행 환경 교체: 적용 기동과 롤백 기동 모두에서 Hermes 자동 의존성 처리가 활성 Python 환경을 바꿨다. 후보와 무관하다(롤백에서도 발생). 절차의 등록 확인이 기동 전 환경을 고정해 종료 1이 됐고, 구현 담당은 실제 프로세스 환경을 다시 찾아 읽기 전용으로 확인했다.
5. 지적
   - V-4(차단, 원인: 수락 시험 오류, 보낼 곳: 기획설계): AT-RP-15가 "직전 재기동 한 번의 경고 문장"만 허용해서, 정상 트래픽에서 나오는 기존 Discord 429 재시도 경고를 실패로 셌다. 처분: AT-RP-15를 보완했다(아래).
   - V-5(비차단, 원인: 환경·외부 요인, 보낼 곳: 기획설계): 기동 뒤 등록·연결 확인은 그 시점에 실제로 돌고 있는 게이트웨이 프로세스의 Python 환경을 다시 골라 써야 한다. handoff-task05 보완 2회에 넣었다.
   - 구현 담당의 롤백 판단은 당시 기준대로 맞았다(수락).
6. 미검증 범위: AT-RP-15·16·26(다)(재적용 뒤), AT-RP-17·27(실물).
7. 남은 조건: 사용자 재승인(재시작 2회가 이미 쓰였으므로 새 적용 1회 + 실패 시 롤백 1회) → 보완 2회 절차로 재적용 → 재검증 → 실물 관측 → 현재 명세 반영.

---

## 검증 판정: HEJO-REF-PHOTO (5회, 2026-11-26, TASK-05 재적용 결과)

1. 판정: **부분 완료(실물 관측 대기)**. 운영 적용은 통과했다(AT-RP-15·16·26(다), 증거 수준 3). 고위험 작업의 수준 4 증거인 실물 관측 AT-RP-17·27은 사장이 hejo에서 실제로 요청해야 판정할 수 있다.
2. 검증 조건: 교차 모델. 실행 원본·로그·운영 저장소 커밋을 읽기 전용으로 직접 확인했다.
3. 설계 적합성(4.2): 적용된 운영 상태가 spec 3판과 수락 시험 4판의 운영 기준을 충족한다. 새 지적은 없다.
4. 직접 확인한 것
   - `<HOME>/plugins/hejo` → `f7fdc1a6a43e-ref-photo`, RELEASE `f7fdc1a6a43e04a34dc90385fe3193427d393414`.
   - team-kit 실행본 7개(기존 6 + `cctv/zoom.py`) sha256 앞 12자리 = 후보 커밋 `f9404832` blob(`2c3e2ed4…`, `723087d9…`, `73e3c2b5…`, `ca4f211f…`, `b2f96493…`, `9d5eb6fc…`, `4234d358…`).
   - `gateway.log` 21:42에 hejo·Slack 연결 줄이 다시 나타났다(구현 보고: hejo 6·Slack 6·photon 1). `gateway.error.log` 21:41 이후 새 줄은 종료 맥락 2줄, `hejo_primary_unavailable` 종료 알림 3줄, 텔레그램 비활성 경고 1줄뿐이다. 모두 이전 재기동(21:25·21:31)에도 같은 문장으로 있던 기준 문장이다. Discord 429와 `discord_follow_failed`는 0건이다.
   - 운영 저장소 커밋 `2c4ca7e2f76dc253cc7055d5a9cbe158f5b446f3`의 파일 = AC-16 미러 10개 + `ops-targets.md` 1개(`git show --stat`). 범위 밖 미러 변경 7개는 커밋되지 않고 작업 트리에 남았다(보완 1회 지시대로).
5. 지적: 없음.
6. 미검증 범위: AT-RP-17(사진 저장), AT-RP-27(확대 판독, RP-04 기준). 구현 담당의 읽기 전용 확인에서 기동 이후 사장 요청은 0건이었다.
7. 완료까지 남은 조건: 사장 실물 요청 2건 → 계획 담당이 AT-RP-17·27을 읽기 전용으로 판정 → 현재 명세 반영 → 푸시 승인(공개 문, 운영 저장소 커밋, 작업 문서).
