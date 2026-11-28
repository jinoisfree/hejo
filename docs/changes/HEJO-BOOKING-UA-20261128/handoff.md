[설계 인계: HEJO-BOOKING-UA TASK-01~02 / 예약 화면 조회가 다시 되게]

0. 기준: 운영 저장소 main `bd34ee390b95ca7f7704f837b5b04d24d55e16ba`(미러 = 실행 원본, `__init__.py` sha256 `fbc8d88a…6bdca5`, 확인 2026-11-28) / spec 1판 / 2026-11-28 / 사장 "고치자" / 연합개발(계획 사전 검토 없음, 일반 위험)
1. 공식 문서: [spec.md](spec.md)(0절 칸, 1절 현황, 3절 AC, 4절 설계, 5절 운영·롤백), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-BOOKING-UA.md](../../../tests/acceptance/HEJO-BOOKING-UA.md), 실제 대상 운영 저장소 `docs/changes/HEJO-BOOKING-UA-20261128/ops-targets.md`, 적용 선례 [HEJO-APPROVE-RESULT spec 5절](../HEJO-APPROVE-RESULT-20261128/spec.md), 운영 저장소 `AGENTS.md`(pytest 경로·게이트웨이 재시작 절차), 로컬 worktree 경로 `AGENTS.local.md`
2. 요구와 수락 기준: REQ-BA-01·02, NFR-BA-01, AC-01~06. 핵심: 11-27에 지워진 머리글 상수 한 줄을 원래 자리에 되살리고, 실제 `_booking_get`을 거치는 시험으로 다시 지워지는 것을 잡는다.
3. 유지할 계약: `_booking_get`의 실패 문구(`InstagramError`, "do not guess"), 조회 결과의 뜻(`예약 가능`/`마감`/`일정 없음`, needs_owner 규칙), 사물함 형식, 기존 시험 파일 전부(가짜 `_booking_get` 5곳 포함), 금고 읽기만 함, 승인 경계·고객 전송.
4. 흐름: `_availability_result`/`_booking_facts` → `_booking_items_url`(금고 사업자 번호) → `_booking_get`(머리글 `User-Agent` = 상수) → `urlopen`. 원본은 실행 원본 한 벌, 운영 저장소 `hermes/`는 `./sync` 사본이다.
5. 기존 경로 판정: `_booking_get` 유지(상수 복원). 공존 경로 없음.
6. 위험도: 일반. 증거: TASK-01 = 2, TASK-02 = 3, 사장 관측 = 4. 롤백: spec 5절(보관 파일 복원 + 재시작 1회 추가 허가).
7. 변경 성격: 버그 수정(`55b305f6^` 동작으로 복원). 비교 기준은 AT-BA-04(기존 시험 목록 변경 0)다.
8. 수락 시험: AT-BA-01~06. 명세 확정, 코드 미작성·미실행. 구현 담당이 `instagram-dm/tests/test_booking_request.py`(새)로 옮기며 기대값을 바꾸지 않는다. 착수 커밋에서 기존 instagram-dm 시험을 먼저 돌려 `.build/booking-ua/baseline.log`에 남긴다.
9. 작업 범위·금지·선행
   - TASK-01(운영 저장소 HEAD `bd34ee39`에서 새 worktree, 경로는 `AGENTS.local.md`): 이 worktree의 `hermes/`는 미러 사본이므로 여기서 만든 것은 **후보**다. (1) 기준 시험 → `.build/booking-ua/baseline.log`. (2) `__init__.py`의 `BOOKING_ITEMS_URL` 바로 아래에 spec 1절 2의 상수 줄을 되살린다. 다른 줄은 바꾸지 않는다. (3) AT-BA-01~03 시험 파일. (4) AT-BA-03m 돌연변이 확인(일회성 사본, 결과 로그만). (5) 후보 시험·비교(AT-BA-04)·`./airport-check`. 모든 시험은 임시 `HERMES_HOME`으로 돌리고, 시험 전후 실제 문 기록장의 스레드 수를 로그에 남긴다. (6) worktree 브랜치에 `git commit --only <바꾼 경로>`. 후보 파일과 sha256(전·후)은 `.build/booking-ua/candidate/`에 둔다.
   - TASK-02(서버, TASK-01이 통과하면 이어서 진행): spec 5절 ①~⑦. 사전 확인에서 실행 원본 sha256이 0번 값과 다르면 멈추고 보고한다. 처리 중인 턴이 있으면 끝날 때까지 기다린다. 재시작은 1회. AT-BA-05는 `_availability_result`만 부르고 사업자 번호·URL을 출력하지 않는다. 운영 저장소 main 반영은 `./sync` 뒤 `git status`로 이 파일·새 시험 파일·`docs/changes/HEJO-BOOKING-UA-20261128/ops-targets.md`만 바뀌었는지 확인하고 `git commit --only`로 그 경로만 커밋한다(다른 미커밋 변경은 건드리지 않음). 결과·대상 값은 ops-targets.md "적용 결과"에만 적는다.
   - 금지: Hermes 본체, hejo 문·앱·디스코드, ddots, HEJO-APPROVE-RESULT worktree·후보, 금고·`.env`·`auth.json`·`config.yaml`·토큰 파일 열기, 사물함·기록장 쓰기(시험 사본 제외), 실제 고객 DM·톡톡·Slack·hejo 글 보내기, 허가 밖 재시작, `--rebaseline`, git push, rebase·force.
   - 병렬 갈래: 없음.
10. 가정·미확정: 없음. 원인은 로그와 코드로 확정했다(spec 1절).
11. 사용자 확인: 2026-11-28 사장 "고치자". 이 계획을 승인하면 허가되는 것은 서버 실행 원본 `__init__.py` 한 파일 교체, 게이트웨이 재시작 1회(+롤백 1회), 운영 저장소 main 커밋(`git commit --only`)이다. 푸시는 사용자가 화면에서 승인한다.

[인계 전 점검]
- 기준 커밋 호환: 2026-11-28 운영 저장소 main `bd34ee39`, 미러와 실행 원본 sha256 일치. 착수 때 다르면 차이가 이 파일에 닿는지 확인하고 보고한다.
- G1: spec 3절, 사장 결정. G2: spec 0·1·4절. G3: 수락 시험 명세. G4: 위험도·롤백(spec 5절)·REQ→AC→시험→TASK(tasks.md).
