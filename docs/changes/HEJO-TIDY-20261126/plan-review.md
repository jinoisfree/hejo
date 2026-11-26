# HEJO-TIDY 계획 검증 기록

## 1회차 (2026-11-26) — BLOCKED, 지적 4건 모두 수용

- 검토 대상 planHash: `bed92f358d37a6be44b8c323f3492816d942c8ca4270696333649c356d5a7c2f` (spec·design·수락 시험 1판).
- 반영 결과: spec·design·수락 시험 2판, handoff·tasks 갱신.

| 지적 | 심각도 | 처분 | 근거 확인 | 반영 |
|---|---|---|---|---|
| R1-01 감사 범위에서 `tests/`·`githooks/` 실행 코드 누락 | 차단 | **수용** | [확인] `git ls-tree -r github/main` 최상위: `githooks/pre-commit`, `tests/` 43파일, `config/`. 사용자 결정은 "공개판 전체 코드"였는데, 1판 범위가 이를 좁혔다 | spec REQ-TIDY-07: 추적 파일 기준 범위로 `tests/`·`githooks/`·`config/`를 넣고 제외 경로와 이유를 명시. 수락 시험 명세·기대값은 기획 승인 필요로 표시. design D-07에 `git ls-files` 기반 범위 표를 추가. AT-TIDY-15에 범위 수 대조 추가 |
| R1-02 두 번째 병합의 규격 비교 기준 혼동 | 차단 | **수용** | [확인] AT-HTR-04 5판(`HEJO-TELEGRAM-REMOVE.md:15`)은 "합치는 시점의 원격 tip에서 텔레그램만 뺀 것 = 결과"다. 시작 tip T0를 기준으로 쓰면 병합 1의 `discord_layout`이 결과에만 있어 거짓 실패한다. AT-DK-22 6판(`HEJO-DISCORD-SECTIONS.md:35`)은 "병합 부모 대비 추가만" | spec REQ-TIDY-01 AC-01a를 신설했다: 병합 1은 첫 부모 T0 대비 추가만, 병합 2는 첫 부모 M1에서 텔레그램만 뺀 값(AT-HTR-04의 "원격 tip" = M1로 적용), 최종은 T0 대비 합성. 최종 트리에서 두 상시 검사를 실행한다. AT-TIDY-02a 추가, design D-01·handoff 3·7·8절 갱신 |
| R1-03 두 폴더 처리 대역 시험 부재, M-01이 휴지통 도착을 증명 못 함 | 차단 | **수용** | [확인] 1판 AT-TIDY-04~08은 폴더 하나만 썼다. M-01은 `ls \| grep` 소실만 봤다. [확인] 에이전트 셸에서 `~/.Trash`를 읽을 수 없다(TCC, `ls ~/.Trash` 실패) | spec REQ-TIDY-02 AC-01b(두 폴더, 자기 위치 두 경우)와 AC-10(사본별 통합 로그)을 추가하고 AC-08을 개정했다. AT-TIDY-04b·08b 추가. M-01은 ID·빌드 포함 전후 목록, 대상·보존 분류, 로그의 휴지통 결과 경로, 사용자 Finder 확인, 실행 파일 경로와 새 빌드 번호를 본다. design D-02에 로그(저장 파일 없음, 소비자 = M-01·진단)를 추가 |
| R1-04 prepare 산출물에 게시 산출물(appcast) 혼입 | 차단 | **수용** | [확인] `install/hejo-ship` `prepare`는 zip과 `prepared.json`만 만든다. appcast는 `publish`가 만든다(223~224줄). `prepare`에는 `refs/heads/public`과 깨끗한 트리 빌드가 필요하다(102~112줄) | spec REQ-TIDY-06을 AC-01(버전 커밋·public ref), AC-02(준비 산출물·서명·BuildInfo), AC-03(게시 뒤 관측)으로 나눴다. design D-08은 HEJO-RELEASE 절차를 따른다. AT-TIDY-14 개정, 14b 추가. tasks TASK-04에 게시 관측 단계를 넣었다 |

- 반박: 없음. 보류: 없음.
