[설계 인계: HEJO-DIAG-REQUEST-20261203 / 진단 요청 창구 되살리기와 "묻지 않고 바로 요청"] · 2판 · 2026-12-03 — **TASK-01·02 취소, TASK-03만 한다**([verdict](verdict.md) 1회차. HEJO-DIAG-ROOM이 같은 목표를 서버에 적용함). 운영 worktree의 미추적 시험 초안 `tests/test_pack_liaison.py`는 지운다(커밋하지 않음). TASK-03 증거는 같은 worktree `.build/diag-request/`에 둔다

1. **목표:** 고객 응대 직원이 진단 요청을 사장에게 묻지 않고 바로 하도록 한다. 11-27 출입증 개편 뒤 팩 필터에 걸린 `team_diagnosis_request`를 요청 창구 선언으로 되살린다. 직원 기억의 "진단 요청 제안" 문구와 낡은 CCTV 사진 등록 메모도 정리한다.
2. **설계 원본:** [spec.md](spec.md)(칸 표 0절, 현황 1절, REQ·AC 2절, 설계 3절). 실제 값은 운영 저장소 `docs/changes/HEJO-DIAG-REQUEST-20261203/ops-targets.md`에 있다.
3. **위험도:** 고위험(권한: 도구 등록 필터). 증거 수준: TASK-01 2, TASK-02 3, TASK-03 3.
4. **수락 시험:** [tests/acceptance/HEJO-DIAG-REQUEST.md](../../../tests/acceptance/HEJO-DIAG-REQUEST.md)(AT-DR-01~13, 기대값 변경 금지).
5. **작업본:** 운영 저장소 worktree `../.worktrees/hermes-hejo-jino-diag-request-20261203`. 브랜치 이름은 같고, 시작은 운영 main `9ba92feeff62ea2e906f3cef998c160545a66835`이다. 구현 담당이 만든다. 증거는 그 worktree의 `.build/diag-request/`(git 무시)에 둔다.
6. **시험 환경:** 운영 AGENTS.md 146·147행대로 한다(게이트웨이 Python, `PYTHONPATH=~/.local/share/hermes-pytest:$HOME/.hermes/hermes-agent`, `PATH=/opt/homebrew/bin:$PATH`). 시험은 임시 `HERMES_HOME`과 가짜 명부·목록표만 쓴다.

## TASK-01 (운영 team-kit 후보, 코드)
- spec 3.1대로 고친다.
  - `lib/hermes_facility/pack_selection.py`: `read_packs`에 `liaison_tools` 검증을 넣고, `PackContext.register_tool`이 창구 도구를 팩 소속 검사에서 건너뛰게 한다.
  - `lib/hermes_packs/diagnosis/pack.yaml`: `liaison_tools: [team_diagnosis_request]`
  - `lib/hermes_packs/catalog.json`: `generate_catalog()`로 다시 만든다.
- 시험 AT-DR-01~06을 `team-kit/tests/test_pack_liaison.py`(새 파일)에 쓴다. 먼저 기준 커밋에서 AT-DR-01이 실패함을 `.build/diag-request/cause.log`에 기록한다.
- AC-06 소비처 점검표를 impl-report에 남긴다. "의도 확인 필요"가 있으면 멈추고 보고한다.
- 기존 시험과 비교한다: `test_pack_selection.py`, `test_diagnosis_*.py`, 목록표·선반·출입증 관련 시험 전부를 기준과 후보에서 돌린다. 후보에서 새로 실패하는 시험은 0이어야 한다.
- `./airport-check` 종료 0을 확인한다(`--rebaseline` 금지).
- 바꾼 파일과 새 시험만 그 worktree 브랜치에 `git commit --only`.

## TASK-02 (서버 적용, 계획 담당이 TASK-01을 검증한 뒤에만)
- 사전 대조: 실행 원본 세 파일의 sha256이 ops-targets 값과 같은지 본다. 다르면 멈춘다.
- 적용 전 기준: 실행 원본 코드·설정으로 여섯 프로필의 등록 도구 집합을 재현해 `before.json`에 저장한다(AT-DR-10 방법).
- 교체 절차: 실행 원본 세 파일과 새 시험을 바꾼다. 교체 전 원본은 worktree `.build/diag-request/backup/`(0700)에 보관한다. 임시 파일에 쓴 뒤 이름 바꾸기로 교체한다. `hermes-plugin-store --check` 0을 교체 전후로 확인한다.
- 재시작: `hermes --profile default gateway restart` 1회. 모든 플랫폼이 다시 연결되는지 보고, 새 오류 줄이 0인지 확인한다. 실패하면 백업을 복원하고 다시 재시작한 뒤 보고한다.
- 확인: AT-DR-10~11.
- 운영 `./sync`·운영 main 커밋은 하지 않는다. 04:30 자동 기록이 실행 원본을 모은다.

## TASK-03 (기억 교체. 선행 조건 '도구 등록'은 HEJO-DIAG-ROOM 3회차로 충족)
- ops-targets "TASK-03 기억 교체 대상"과 HEJO-MEMO-TIDY 절차를 그대로 따른다. 사전 sha256 `c0f37088…`, 바꿀 index는 11·13·20이다.
- 확인: AT-DR-12~13.

## 금지
git push, 운영 main 커밋, `./sync`, `--rebaseline`, Hermes 본체 수정, 직원 SOUL·매뉴얼 서가 수정, 다른 직원 기억 수정, `~/.hermes` 비밀 파일 열기, 실제 사장·고객 메시지 보내기, 진단 요청 실제 호출.

## 보고
- impl-report.md(이 폴더)에 `TASK-01`·`TASK-02`·`TASK-03` 절로 적는다. 커밋 전체 해시, 로그 상대 경로·sha256, 기준 대비 시험 결과, 소비처 점검표, 백업 위치, AT 결과를 넣는다. 개인값은 쓰지 않는다(직원은 '고객 응대 직원'·'업무 직원').
- impl-report.md만 이 저장소 main에 `git commit --only`.
