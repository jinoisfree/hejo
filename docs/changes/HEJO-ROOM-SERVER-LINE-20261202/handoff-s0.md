[설계 인계: HEJO-ROOM-SERVER-LINE S0 / 서버 전용 차이 목록과 시험 기준선(읽기 전용)]

0. 기준
   - 공개 기준: `github/main` = `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`
   - 서버 기준: `73f31ef5c9382ef3498767f92cecf248656fd412`(브랜치 `hejo-link-talk-ops-20261129`, 서버 설치본 `RELEASE`)
   - 참고 줄:
     - 미설치 운영 후보 `a609eb33592bc763bddc50d1b764f39b7ad8c4ff`(`guide-buttons-ops`)
     - 개발 줄기 `64a20c7f0c725d756cb93cf9d2613e7c3f9b20ef`(`role-workflow/76-253f3adb`, V-1 `7183225`, GD 대역 수정 `ea3a703`)
   - 설계: [design.md](design.md) 2026-12-02판. 작성 2026-12-02. 사용자 승인: B안 "진행하자"(2026-12-02). 운영 모드: 연합개발.

1. 공식 문서
   - `docs/ARCHITECTURE.md`(칸 표 3절, 6절 보존 표)
   - [design.md](design.md)
   - 공개 통합 설계 `docs/changes/4b4c87f4-2641-4bd5-b764-96a6581d0460/rw-public-design.md`(C-1~C-12), 같은 폴더 `verdict.md`의 V-1 판정(GD 실패 참조 12건)과 U4 판정(F-1~F-4)
   - `docs/changes/HEJO-AGENT-MANAGEMENT-20261129/impl-report.md`의 "PR-6·12 디스코드 계열"(운영 패치 3종과 SHA)
   - `docs/changes/HEJO-GUIDE-BUTTONS-20261129/verdict.md`(`a609eb3` 위치)

2. 요구와 수락 기준
   - REQ-RSL-00: 서버 줄을 공개 tip 위로 다시 세우기 전에, 서버에만 있는 동작을 빠짐없이 찾아 처분을 정한다.
   - AC-RSL-00a(정상): `git diff 73f31ef c0fda0d -- gate schemas install`와 `git diff 73f31ef a609eb3`의 삭제 쪽(서버 쪽) 덩어리를 파일·함수 단위로 모두 표에 넣는다. 각 행의 분류는 아래 넷 중 하나다.
     - (가) 공개에 같은 동작이 다른 자리에 있음. 공개 쪽 위치 `파일:줄`을 적는다.
     - (나) 공개가 의도적으로 대체·제거함. 근거 문서를 적는다. 예: 텔레그램 제거, C-11, C-12.
     - (다) 서버 전용 동작이라 이식 필요. 옮길 공개 쪽 위치를 제안한다.
     - (라) 판단 불가. 이유를 적는다.
   - AC-RSL-00b(정상): 서버 쪽에만 있는 시험 파일과 `a609eb3`·`64a20c7`이 바꾼 시험 파일마다 다음을 적는다.
     - 처분: 이식 / 대체 시험 있음 / 폐기, 그리고 근거
     - 이식한다면 어느 판(73f31ef·a609eb3·64a20c7+ea3a703)의 바이트를 쓸지
     - 대상 범위: GD 8개, 방 묶음 4개, `test_owner_query_attachments.py`, `test_reference_photo_integration.py`, `a609eb3`이 고친 `test_google_bundle.py`·`test_google_legacy.py`
   - AC-RSL-00c(정상): `install/` 4파일의 세 판(73f31ef, a609eb3, 64a20c7)을 비교해 S1에 쓸 판을 정한다. 기본 제안은 64a20c7(V-1)이다. 세 판의 SHA-256과 차이 요약을 적는다.
   - AC-RSL-00d(기준선): 아래 두 기준에서 같은 환경으로 시험을 돌려 실패 ID 집합을 파일로 남긴다.
     - `c0fda0d`: 문 pytest 전체
     - `73f31ef`: 문 pytest 전체 + GD 시험
     - S1 판정의 비교 기준이 된다. 환경 차이로 못 돌린 것은 [미실행]과 이유를 적는다.
   - AC-RSL-00e(실패·경계): (다)·(라) 행 가운데 개인값(이름·id·계정·주소·절대 경로·토큰)이 섞인 것은 표시만 하고 S1 이식 대상에서 뺀다.

3. 반드시 유지할 기존 계약: 없음(읽기 전용). 어떤 브랜치·worktree·서버 파일도 바꾸지 않는다.

4. 책임 소유와 흐름: S0 결과는 계획 담당이 읽고 S1 인계서(이식 목록·순서·수락 시험)를 쓰는 입력이 된다.

5. 기존 경로 판정: S0은 판정 자료만 만든다. `a609eb3`·pr12 패치를 흡수할지 폐기할지는 표의 분류로 제안하고, 확정은 S1 설계에서 한다.

6. 위험도: 이 단위는 경미(읽기 전용)다. 상위 작업은 고위험이다(design.md 4절). 증거 수준은 명령 출력과 로그 파일이다. 롤백 대상 없음.

7. 변경 성격: 코드 변경 없음.

8. 수락 시험: 없음. 산출물 검토로 판정한다. 기대값 출처는 git 객체와 시험 로그다.

9. 작업 범위
   - 실행 위치:
     - 서버 기준 시험: 기존 worktree `../.worktrees/hejo-link-talk-ops-20261129`(HEAD `73f31ef`, 깨끗한 상태 확인 후 사용). 바꾸지 않는다.
     - 공개 기준 시험: 기존 worktree `../.worktrees/hejo-room-workspace-public-20261201`(HEAD `c0fda0d`).
     - 산출물: 각 worktree의 `.build/server-line-s0/`
     - 보고서: 계획 담당 저장소의 `docs/changes/HEJO-ROOM-SERVER-LINE-20261202/impl-report.md` S0 절(표 본문은 보고서에, 원자료는 `.build`). 이 파일만 커밋한다(`git commit --only <그 파일>`).
   - 환경: Hermes 런타임 venv를 읽기 전용으로 쓴다.
     - pytest: `HEJO_PYTHON=~/.hermes/installs/*/test-environment/gen-*/venv/bin/python`, `PYTHONPATH=~/.hermes/installs/*/environments/*/workspace`
     - GD 시험 참조 실행기와 로그: `../.worktrees/31ptpirh/role-workflow-76-253f3adb/.build/room-workspace/v1/run-gd.sh`, `gd-tests-ref73f31ef5.log`
     - 시험 홈은 임시 `HERMES_HOME`만 쓴다.
   - 금지:
     - 코드·시험 수정, 새 브랜치 커밋
     - 서버 `~/.hermes` 설정·플러그인 링크 변경, 게이트웨이 재시작
     - `~/.hermes` 비밀 파일 열기, Hermes 본체(`~/.hermes/hermes-agent`) 수정·문의
     - ddots 수정, 실제 Slack·Discord·고객 메시지
     - 실시간 대기 시험(만료·대기는 가짜 시계만), git push
   - 선행 작업: 없음.
   - 병렬 갈래: 없음(갈래 3개 미만: 목록 1건과 기준선 1건이며, 기준선 해석이 목록 분류에 쓰인다).

10. 가정·미확정
    - [가정] `adapter.py`·`server.py`·`command.py`의 삭제 쪽 덩어리는 대부분 리팩터 이동이다. S0이 확인한다.
    - [미확정] `pr12-ops-local.patch` 파일 위치. 못 찾으면 AGENT-MANAGEMENT impl-report의 SHA만 적고 [미확인]으로 둔다. 에이전트 관리는 공개에 이미 있으므로 S0 차단 사유가 아니다.

11. 사용자 확인: B안 승인(2026-12-02). S0은 읽기 전용이라 추가 승인이 필요 없다.

[인계 전 점검]
- 현재 코드·계약이 기준과 호환되는가: 공개 `github/main` = `c0fda0d`(ls-remote 2026-12-02), 서버 `RELEASE` = `73f31ef5`(readlink 2026-12-02)를 확인했다.
- G1~G4: 읽기 전용 단위라 G1(범위·AC)과 G4(기준·금지 범위)를 적용한다. G2·G3는 S1 설계에서 다룬다.
