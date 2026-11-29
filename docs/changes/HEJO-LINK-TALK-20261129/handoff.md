[설계 인계: HEJO-LINK-TALK TASK-00~02 / 연결 확인 스레드 문장 알아듣기 + 업무 관련 기록 전부 찾아 골라 지우기]

0. 기준: 운영 저장소 main `c3ee23e9`(코드는 `d9903a46`과 같음, 미러 = 실행 원본 sha256 일치 확인 2026-11-29: `link_decisions.py` `c31d47f0…`, `common_work_links.py` `b2ddcee8…`, `button_policy.py` `7f7f4ae7…`. 그 밖에 바꿀 파일은 TASK-01 착수 때 같은 방식으로 기록) / spec 2판 / 2026-11-29 / 사장 결정 3건 / 연합개발, 고위험이라 TASK-00 독립 검토 뒤 구현
1. 공식 문서: [spec.md](spec.md)(0절 칸, 1절 현황·저장소 표, 2절 결정, 3절 REQ·AC, 4절 설계, 5절 적용·롤백), [tasks.md](tasks.md), 수락 시험 [tests/acceptance/HEJO-LINK-TALK.md](../../../tests/acceptance/HEJO-LINK-TALK.md), 실제 대상 운영 저장소 `docs/changes/HEJO-LINK-TALK-20261129/ops-targets.md`, 적용 선례 [HEJO-APPROVE-RESULT handoff](../HEJO-APPROVE-RESULT-20261128/handoff.md) TASK-02, 운영 저장소 `AGENTS.md`(앱 연결 쓰기 결정 D1~D4: 삭제는 사전 승인)·`docs/작은하마.md`, 로컬 worktree 경로 `AGENTS.local.md`
2. 요구와 수락 기준: REQ-LT-01(문장 알아듣기), REQ-LT-02(관련 기록 전부 찾기 → 번호 선택지 + `전부 삭제 | 업무 기록만 | 취소`), REQ-LT-03(고른 것만, 직전 재확인, 원본 → 상태 → 장부 → 진단 순서, 원본 실패 시 장부 유지, 단계별 사본·이어 하기), REQ-LT-04(못 알아들으면 항목 목록 안내), REQ-LT-05(버튼 허용), REQ-LT-06(되살리기 명령), NFR-LT-01. AC-LT-01~18.
3. 유지할 계약: 기존 버튼 말과 갈래 전부, 연결은 확인 버튼 뒤에만, `dispatch` 판정, 상태 파일 위치·잠금·권한, 장부 표 구조·제약(바꾸지 않음), 각 원본 삭제 경로의 승인·되돌리기 계약(우회 금지), 다른 업무 id 항목 보존, Slack 갈래, 로그에 본문 없음.
4. 흐름: 사장 글 → `Decisions.handle` → 조정자 `find`(읽기만) → 선택지 질문 → 사장 고름 → 조정자 `forget`(재확인 → 원본 삭제 → 저장소별 remove → 장부 트랜잭션 → 진단) → 결과 답. 저장소별 찾기·지우기·되살리기는 그 저장소를 쓰는 기존 모듈에, 조정자는 목록만, 사본은 결정 항목 `deleted_rows`.
5. 기존 경로 판정: 고정 답 교체. 원본 삭제 경로 유지(호출만 추가). 공존 경로 없음.
6. 위험도: 고위험(운영 장부·상태·원본 앱 삭제, 캘린더 되돌리기 없음, 재시작). 증거: TASK-01 = 2, TASK-02 = 3, 사장 관측 = 4. 롤백: spec 5절 + REQ-LT-06.
7. 변경 성격: 의미 변경. 비교: AT-LT-04(기존 시험 기준 로그와 같음).
8. 수락 시험: AT-LT-01~21. 명세 확정, 코드 미작성·미실행, 독립 검토 = TASK-00(`plan-review.md`). 착수 커밋에서 기존 team-kit 시험을 먼저 돌려 `.build/link-talk/baseline.log`.
9. 작업 범위·금지·선행
   - TASK-00(읽기만): spec 2판·수락 시험을 실제 코드(`~/.hermes/plugin-store/team-kit/lib`, 운영 저장소 미러)와 대조한다. 빠진 저장소(id가 남는 곳), 순서·실패·이어 하기 결함, 원본 삭제 경로를 사장 버튼 승인으로 부를 공식 인자가 있는지, 기존 시험과 충돌을 `docs/changes/HEJO-LINK-TALK-20261129/plan-review.md`(hejo 저장소, 개인값 없이)에 적고 `result`로 보고한다. 코드·상태를 바꾸지 않는다. 계획 담당이 반영한 뒤 TASK-01을 따로 지시한다.
   - TASK-01(운영 저장소 HEAD에서 새 worktree, 경로 `AGENTS.local.md`, 후보): (1) spec 1절 3·4 재확인과 실제 데이터에서 규동 항목 id의 저장소별 개수만 세기(읽기 전용, 값 출력 금지) → `.build/link-talk/inventory.md`. 원본 삭제 경로에 승인 전달 공식 인자가 없으면 멈추고 보고. (2) spec 3·4절 구현. (3) AT-LT-01~19를 `tests/test_link_talk.py`로, 기존 시험·`./airport-check`. 실행 전후 실제 장부·상태 파일 해시 같음을 로그에. (4) worktree 브랜치 `git commit --only`, 후보 패치·sha256을 `.build/link-talk/candidate/`.
   - TASK-02(서버): spec 5절. 실제 삭제 금지, AT-LT-21은 읽기만. 결과는 운영 저장소 ops-targets에만.
   - 금지: Hermes 본체, hejo 문·앱·디스코드, ddots, 금고·`.env`·`auth.json`·`config.yaml`·토큰 파일 열기, 실제 장부·상태·진단·원본 앱 쓰기(시험 사본 제외), 실제 Slack·hejo·디스코드 글, 마감테스트 등 다른 항목 처리, 장부 표 구조 변경, 승인 우회, 허가 밖 재시작, `--rebaseline`, git push, rebase·force. 커밋은 `git commit --only <경로>`.
   - 병렬 갈래: 없음(선행 사슬, 조정자 계약 공유로 따로 완료 확인 불가).
10. 가정·미확정: 저장소 표는 조사 결과이며 TASK-00·01이 보충한다. 원본 삭제의 승인 전달 방식은 [미확인] → 없으면 TASK-01 멈춤. 시작 자리를 연결 결정 스레드 하나로, 대화 기록장·로그를 지우지 않음으로 둔 것은 계획 담당 기본값(사장이 바꿀 수 있음).
11. 사용자 확인: 2026-11-29 사장 결정 "장치가 더 알아듣게", "업무 장부에서도 삭제", "관련된 모든걸 찾아서 선택지를 제시하고 삭제가능하게". 이 계획 승인으로 허가되는 것: TASK-00 읽기 검토, TASK-01 후보 구현, TASK-02 서버 team-kit 실행 원본 교체·재시작 1회(+롤백 1회)·운영 저장소 main 커밋.

[인계 전 점검]
- 기준 커밋 호환: 운영 저장소 main `c3ee23e9`(문서만 추가), 바꿀 3파일 sha256 일치. 나머지 파일은 TASK-01 착수 때 기록.
- G1: spec 2·3절. G2: spec 0·1·4절. G3: 수락 시험 명세, 독립 검토 = TASK-00(완료 전 TASK-01 착수 금지). G4: 고위험 근거·롤백·되살리기, REQ→AC→시험→TASK.
