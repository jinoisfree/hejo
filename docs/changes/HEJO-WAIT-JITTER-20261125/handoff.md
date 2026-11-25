# [설계 인계: HEJO-WAIT-JITTER TASK-01 / 답 기다릴 때 화면 흔들림]

0. **기준**: base_commit = 착수 시 `github/main` tip(HEJO-AUTOLOAD TASK-01 커밋 포함이어야 함, 아래 착수 조건). 설계 작성 때 본 공개판은 `38885c6`. spec·design 1판 / 작성 2026-11-25 / 승인: 사용자가 방식·범위·순서 결정(tasks D-01·D-02), 계획 검증 대기 / 운영 모드: 교차 모델(+계획 검증).
   - **착수 조건(차단)**: `git fetch github` 뒤 `github/main`에 HEJO-AUTOLOAD TASK-01 앱 변경(`NativeThreadList.swift`의 `readerAnchor(allowAtEnd:)` 등, `docs/changes/HEJO-AUTOLOAD-20261125/verdict.md` 완료 판정)이 들어 있어야 한다. 없으면 아무것도 바꾸지 말고 `result`(보류: AUTOLOAD 미반영)로 보고한다.
   - 착수하면 그 tip의 전체 해시를 base_commit으로 impl-report에 적고, design 1절 현황이 그 커밋에서도 맞는지 확인한다. 기준점·지연 조정 구조가 design과 크게 다르면 멈추고 보고한다.
1. **공식 문서**: [spec.md](spec.md), [design.md](design.md), [tasks.md](tasks.md), [brainstorm.md](brainstorm.md), 수락 시험 `tests/acceptance/HEJO-WAIT-JITTER.md`, `docs/ARCHITECTURE.md`. 참고: `docs/changes/HEJO-AUTOLOAD-20261125/`(같은 파일 앞선 변경).
2. **요구와 수락 기준**: REQ-WJ-01(대화 목록 왕복 없음, AC-01~04), REQ-WJ-02(왼쪽 목록, AC-01~02), REQ-WJ-03(진단 기록, AC-01), REQ-WJ-04(설치 앱 실물, AC-01). 최종 위치 규칙은 그대로, 중간 왕복만 없앤다.
3. **유지할 계약**: AT91 전체, AT-ALD 전체, `HejoSmoothTests`, 게이트 프로토콜·스키마 무변경, 진단 환경 변수 이름 `HEJO_THREE_TAP_TRACE`와 기존 진단 줄 형식(새 줄 종류만 추가).
4. **책임·흐름**: 대화 목록 스크롤 원점은 `NativeThreadList`만 옮긴다. 새 갱신·리더 입력·`scrollTo`·진입이 이전 지연 조정을 무효화하고, 한 갱신의 기준(글/끝)은 그 갱신 안에서 고정. 왼쪽 목록은 `ConversationView.updateSidebarRows`가 책임.
5. **기존 경로 판정**: design 4절. `keep` 지연 재적용은 통합(무효화 규칙 하나), 나머지 유지. 대체한 경로는 같은 변경에서 지운다.
6. **위험도·증거**: 일반. 하네스 증거 수준 3, AT-WJ-09는 4. 앱만 바뀌므로 게이트웨이 재시작 없음. 롤백: 설치 전 `/Applications/hejo.app`을 `.build/wait-jitter/rollback/`에 보관, 문제 시 되돌려 놓고 실행.
7. **변경 성격**: 의미 변경(작음). 비교: 기준 커밋에서 AT-WJ 하네스를 먼저 돌려 실패(왕복) 수치와 "기존 규칙 결과" 위치를 로그로 남기고, 수정 뒤 같은 하네스로 비교.
8. **수락 시험**: AT-WJ-01~09(`tests/acceptance/HEJO-WAIT-JITTER.md`). 기대값 출처: spec 용어 정의와 기준 커밋의 정착 위치. 상태: 명세 확정 / 코드 미작성 / 실행 전 / 독립 검토는 계획 검증.
9. **작업 범위·순서**
   1. 공개 worktree를 착수 tip에서 만든다: `../.worktrees/hejo-wait-jitter-public-20261125`, 브랜치 `hejo-wait-jitter-public-20261125`. 증거는 그 worktree의 `.build/wait-jitter/`.
   2. 진단 기록(REQ-WJ-03)을 먼저 넣고, 하네스로 AT-WJ-01~07을 기준 동작에서 재현·측정한다. 실제 앱에서도 진단을 켜고 답 대기를 한 번 재현해 기록을 남긴다(사용자 Slack·고객 메시지 금지, hejo 안에서 직원에게 묻는 것만).
   3. impl-report에 원인을 기록 근거(이동 이유·순서)와 함께 적는다. 원인이 design 2절 범위(두 파일) 밖이면 멈추고 보고.
   4. 원인 자리에서 수정, AT-WJ 하네스 코드화(`app/Tests/`, `app/scripts/test.sh`에 연결), 회귀 실행.
   5. 공개 worktree에 커밋(`git commit --only`로 자기 경로만). `bash app/scripts/build.sh`로 빌드, 롤백 사본 보관 뒤 `/Applications/hejo.app`과 공용 `hejo.app`에 복사·실행, AT-WJ-09 수행(화면 기록·진단 로그·프레임 차분 결과를 `.build/wait-jitter/`에).
   - 검사: `bash scripts/test.sh`(Hermes 시험 venv 필요, 실패 목록을 기준 커밋과 비교), `python3 scripts/scan_private.py`(Hermes 실행 venv의 python).
   - 금지: 개발 `main`·planner checkout 수정, 게이트·스키마·설치 스크립트 변경, `~/.hermes` 설정·재시작·비밀 파일, git push, 기존 시험 기대값 변경, CPU 개선 등 범위 밖 정리.
   - 선행: HEJO-AUTOLOAD TASK-01 반영.
   - 병렬 갈래: 없음(갈래 3개 미만: TASK-01 하나, 원인 확정 전 수정 갈래 분할 불가).
10. **가정·미확정**: 원인은 [가정](design 1절). 계측 결과가 가정과 달라도 범위(두 파일) 안이면 그 원인을 고친다. 범위 밖이면 차단.
11. **사용자 확인**: 방식·범위·순서 사용자 결정(tasks D-01·D-02). 사전 위임 없음.

## 인계 전 점검
- base_commit은 착수 시 고정(착수 조건). design 1절 현황은 `38885c6` 기준으로 확인했고 AUTOLOAD 반영 뒤 재확인이 착수 조건에 포함됨.
- G1~G4: 요구·AC·시험·작업 연결 완료. G3 독립 검토는 계획 검증으로 진행.
