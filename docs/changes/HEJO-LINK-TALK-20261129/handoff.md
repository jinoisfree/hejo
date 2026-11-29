[설계 인계: HEJO-LINK-TALK TASK-00~04 / 연결 확인 스레드 문장 알아듣기 + 업무 관련 기록 전부 찾아 체크해서 지우기 + 디스코드 체크 메뉴]

0. 기준: 운영 저장소 main `c3ee23e9`(코드는 `d9903a46`과 같음, 미러 = 실행 원본 sha256 일치 확인 2026-11-29: `link_decisions.py` `c31d47f0…`, `common_work_links.py` `b2ddcee8…`, `button_policy.py` `7f7f4ae7…`. 그 밖에 바꿀 파일은 TASK-01 착수 때 같은 방식으로 기록) / hejo 공개 `github/main` `f85f205`, 운영 문 줄 `392c23f`(브랜치 `hejo-shelf-ops-20261128`, 서버 설치 릴리스 `392c23f8c8cd-shelf`) / spec 3판 / 2026-11-29 / 사장 결정 4건 / 연합개발, 고위험이라 TASK-00 독립 검토 뒤 구현
1. 공식 문서: [spec.md](spec.md)(0절 칸, 1절 현황·저장소 표, 2절 결정, 3절 REQ·AC, 4절 설계, 5절 적용·롤백), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-LINK-TALK.md](../../../tests/acceptance/HEJO-LINK-TALK.md), 실제 대상 운영 저장소 `docs/changes/HEJO-LINK-TALK-20261129/ops-targets.md`, 적용 선례 [HEJO-APPROVE-RESULT handoff](../HEJO-APPROVE-RESULT-20261128/handoff.md) TASK-02(team-kit 교체)·[HEJO-BUTTONS](../HEJO-BUTTONS-20261127/handoff.md) TASK-06(문 새 릴리스·디스코드 버튼 상호작용 4.6절), 운영 저장소 `AGENTS.md`(앱 연결 쓰기 결정 D1~D4: 삭제는 사전 승인)·`docs/작은하마.md`, 로컬 worktree 경로 `AGENTS.local.md`
2. 요구와 수락 기준: REQ-LT-01(문장 알아듣기), REQ-LT-02(관련 기록 전부 찾기 → 기존 체크 목록 칸 `[[체크: … | 제출: 삭제 실행 | 취소]]`, 옛 앱 답 `선택: …` = 삭제 실행), REQ-LT-03(체크해서 제출한 것만, 직전 재확인, 원본 → 상태 → 장부 → 진단, 원본 실패 시 장부 유지, 단계별 사본·이어 하기), REQ-LT-04(못 알아들으면 항목 목록 안내), REQ-LT-05(이 스크립트의 삭제 체크 목록만 허용), REQ-LT-06(되살리기 명령), REQ-LT-07(디스코드 체크 메뉴 Select + 제출 버튼, 문 두 줄), NFR-LT-01. AC-LT-01~18, AC-LT-20a~d. hejo 앱은 바꾸지 않는다(체크 목록이 이미 있음).
3. 유지할 계약: 기존 버튼 말과 갈래 전부, 연결은 확인 버튼 뒤에만, `dispatch` 판정, 상태 파일 위치·잠금·권한, 장부 표 구조·제약, 각 원본 삭제 경로의 승인·되돌리기 계약(우회 금지), 다른 업무 id 항목 보존, Slack 갈래, 로그에 본문 없음. 문: 기록장 레코드 종류·통신 규격(`checklist` 정의) 그대로, 기존 디스코드 버튼 상호작용·짝 확인·custom_id 규칙, 디스코드는 보조 창(기록장이 원본), 체크 목록 답은 앱과 같은 문장·같은 경로.
4. 흐름: 사장 글 → `Decisions.handle` → 조정자 `find`(읽기만) → 체크 목록 질문 → 사장이 앱 체크 또는 디스코드 Select로 고르고 제출 → 같은 답 문장이 그 스레드 사장 글로 → `handle`이 열린 삭제 체크 목록과 묶음 → 조정자 `forget`(재확인 → 원본 삭제 → 저장소별 remove → 장부 트랜잭션 → 진단) → 결과 답. 저장소별 찾기·지우기·되살리기는 그 저장소를 쓰는 기존 모듈에, 조정자는 목록만, 사본은 결정 항목 `deleted_rows`.
5. 기존 경로 판정: 고정 답 교체. 원본 삭제 경로 유지(호출만 추가). 디스코드 체크 목록 질문 = 본문만 보내던 것을 Select+제출로 교체(모든 체크 목록 질문 공통). 공존 경로 없음.
6. 위험도: 고위험(운영 장부·상태·원본 앱 삭제, 캘린더 되돌리기 없음, 문 교체·재시작). 증거: TASK-01·02 = 2, TASK-03 = 3, 사장 관측 = 4. 롤백: spec 5절(team-kit 보관 파일 복원, 문 이전 릴리스로 연결 되돌림, 재시작 1회) + REQ-LT-06.
7. 변경 성격: 의미 변경. 비교: AT-LT-04·25(기존 시험 기준 로그와 같음).
8. 수락 시험: AT-LT-01~25·30. 명세 확정, 코드 미작성·미실행, 독립 검토 = TASK-00(`plan-review.md`). 착수 커밋에서 기존 시험을 먼저 돌려 각 `.build/link-talk/baseline.log`.
9. 작업 범위·금지·선행
   - TASK-00(읽기만): tasks.md TASK-00 항목을 코드와 대조해 `docs/changes/HEJO-LINK-TALK-20261129/plan-review.md`(hejo 저장소, 개인값 없이)에 적고 `git commit --only`로 커밋, `result`로 보고. 코드·상태·원본은 바꾸지 않는다. 계획 담당이 반영한 뒤 TASK-01·02를 지시한다.
   - TASK-01(team-kit, 운영 저장소 HEAD에서 새 worktree, 경로 `AGENTS.local.md`, 후보): (1) spec 1절 3·4 재확인과 실제 데이터에서 규동 항목 id의 저장소별 개수만 세기(읽기 전용, 값 출력 금지) → `.build/link-talk/inventory.md`. 원본 삭제 경로에 승인 전달 공식 인자가 없거나 운영 정책 파일 변경이 필요하면 멈추고 보고. (2) spec 3·4절 구현. (3) AT-LT-01~19를 `tests/test_link_talk.py`로, 기존 시험·`./airport-check`. 실행 전후 실제 장부·상태 파일 해시 같음을 로그에. (4) worktree 브랜치 `git commit --only`, 후보 패치·sha256을 `.build/link-talk/candidate/`.
   - TASK-02(hejo 문): 공개 worktree(`github/main` `f85f205`)에서 REQ-LT-07 구현·AT-LT-22~25, `scripts/test.sh`(Hermes venv). 같은 변경을 운영 문 줄 worktree(`392c23f`)에 이식해 같은 시험. 각 worktree 브랜치에 `git commit --only`. 증거 `.build/link-talk/`.
   - TASK-03(서버): 운영 문 줄 후보로 새 릴리스 폴더(HEJO-BUTTONS TASK-06 방식) + team-kit 실행 원본 교체 → 재시작 1회 → 연결 확인(hejo·discord) → AT-LT-21(읽기만) → `./sync`·`./airport-check`·운영 저장소 main `git commit --only`. 실제 삭제 금지. 결과는 운영 저장소 ops-targets에만.
   - TASK-04(공개): 공개 worktree tip을 `github/main` 위 빨리 감기 가능 상태로 두고 푸시 대상만 보고(푸시는 플러그인).
   - 금지: Hermes 본체, hejo 앱, 문의 디스코드 체크 메뉴 밖 변경, 통신 규격 변경, ddots, 금고·`.env`·`auth.json`·`config.yaml`·토큰 파일 열기, 실제 장부·상태·진단·원본 앱 쓰기(시험 사본 제외), 실제 Slack·hejo·디스코드 글, 마감테스트 등 다른 항목 처리, 장부 표 구조 변경, 승인 우회, 허가 밖 재시작, `--rebaseline`, git push, rebase·force. 커밋은 `git commit --only <경로>`.
   - 병렬 갈래: 없음(갈래 3개 미만: TASK-01·02는 파일이 겹치지 않아 동시 진행 가능, TASK-03이 둘 다 씀).
10. 가정·미확정: 저장소 표는 조사 결과이며 TASK-00·01이 보충한다. 원본 삭제의 승인 전달 방식 [미확인] → 없으면 TASK-01 멈춤. 디스코드 제출 때 Select 현재 선택을 읽는 방법 [미확인] → TASK-00이 확인, 못 읽으면 spec의 문 메모리 대안. 앱의 제출 이름 표시·답 문장 [미확인] → TASK-00. 시작 자리를 연결 결정 스레드 하나로, 대화 기록장·로그를 지우지 않음으로 둔 것은 계획 담당 기본값(사장이 바꿀 수 있음).
11. 사용자 확인: 2026-11-29 사장 결정 "장치가 더 알아듣게", "업무 장부에서도 삭제", "관련된 모든걸 찾아서 선택지를 제시하고 삭제가능하게", "클릭해서 체크, B로 가자". 이 계획 승인으로 허가되는 것: TASK-00 읽기 검토, TASK-01·02 후보 구현, TASK-03 서버 문 새 릴리스 설치·team-kit 실행 원본 교체·재시작 1회(+롤백 1회)·운영 저장소 main 커밋, TASK-04 공개 푸시 대상 준비.

[인계 전 점검]
- 기준 커밋 호환: 운영 저장소 main `c3ee23e9`(문서만 추가), 바꿀 3파일 sha256 일치. 공개 `github/main` `f85f205`, 운영 문 줄 `392c23f` = 서버 설치 릴리스.
- G1: spec 2·3절. G2: spec 0·1·4절. G3: 수락 시험 명세, 독립 검토 = TASK-00(완료 전 TASK-01·02 착수 금지). G4: 고위험 근거·롤백·되살리기, REQ→AC→시험→TASK.
