# 구현 인계 · HEJO-NOTION-LIMIT-20261204 TASK-01

- 받은 설계는 [3판 인계서](handoff.md), [명세](spec.md), [수락 시험](../../../tests/acceptance/HEJO-NOTION-LIMIT.md)이다. 고위험 연합개발이며 이번 단계의 증거 수준은 2다.
- 구현자 판단은 **TASK-01 구현 완료**다. 코드 후보는 <운영 저장소>의 `hermes-hejo-jino-notion-limit-20261204` worktree 브랜치, 원격 이름은 `origin`이다. 기준은 `84f2476f9b0e988a115b1be6680c741672f95760`, 후보는 `af74d961c03d5863e0ea47de9e5bfdfbbe10500a`다. 실제 worktree 위치는 로컬 `AGENTS.local.md`의 HEJO-NOTION-LIMIT 항목을 따른다.

## 변경과 판단

- `hermes/plugin-store/team-kit/lib/hermes_facility/app_scope.py`는 실제 도구 인스턴스가 넘기는 한도 사전에 조상까지 거리와 확인된 하위 블록을 기록한다. 읽기 20단계, 쓰기 10단계 제한을 메모 적중 때도 적용한다. 같은 호출이 보관·삭제·이동으로 조상을 바꾸면 메모를 폐기한다. 한도 사전이 없을 때는 기존 요청 내 캐시를 사용한다.
- `hermes/plugin-store/team-kit/lib/hermes_packs/notion/api.py`는 호출 한도를 300회·180초로 올렸다. HTTP 오류는 상태·방법·첫 경로·호출 표식만 기록하고, 429는 같은 요청을 남은 시간 안에서 최대 3회 다시 보낸다. append 표의 행은 전체 100블록 제한에 포함하고 결과와 되돌리기는 최상위 표 1개를 센다. 표 행 목록을 검증·삽입 증명·되돌리기 기록에 한 작업 안에서 공유해 같은 목록의 추가 HTTP GET을 줄였다. 두 삽입 증명 경로에서 내용이 다르거나 행을 읽지 못한 표는 되돌리기 대상으로 확정하지 않는다.
- `hermes/plugin-store/team-kit/lib/hermes_packs/files_docs/files.py`의 `hejo_attachment`는 기존 `path_form.normal`로 기록장과 요청 경로를 비교해 디스크 쪽 경로를 반환한다. 같은 정규형에 실제로 다른 파일이 존재하는 경우는 기존 파일 경계를 유지한다.
- 변경 성격은 의미 변경이다. 계획의 구조·수락 기대값에서 벗어난 사항과 임시 호환 코드는 없다. 게이트웨이의 동적 모듈 로딩으로 한도 사전을 직접 전달했고, 표 행 목록 재사용은 기존 되돌리기 기록 기능에 그 작업의 확인 자료만 넘기는 방식으로 구현했다.

## 자체 시험

| 수락 시험 | 보호하는 계약 |
|---|---|
| AT-NL-01~03 | 큰 쪽의 전체 본문, 37블록 append 후 확인, 다음 호출의 조상 재확인 |
| AT-NL-04~06d | 허용 밖·휴지통 거부, 무범위·무한도 경로, 누적 거리와 읽기·쓰기 깊이 제한 |
| AT-NL-07~11 및 09b·09c | 300회·180초 경계, 오류 로그 비공개값 배제, 동일한 429 쓰기 본문과 1회 실제 반영, 나머지 오류에서 재전송 0회 |
| AT-NL-12~14 | 표 PATCH 형식과 batch, 행 한도와 유효하지 않은 표의 쓰기 0회 |
| AT-NL-15~15e | 최상위 셈, 확인 실패, 두 삽입 증명에서 일치하는 행만 수락, 미확정 표의 되돌리기 거부 |
| AT-NL-16·17 | 쪽 읽기의 표 행 표시, 스키마의 표·오류 안내 |
| AT-NL-20·20b·21 | 문서·파일·이미지의 양방향 NFC/NFD 입력, 기존 접근 거부 네 가지 |
| AT-NL-22 | 같은 기존 시험 목록에서 후보의 새 실패 노드 없음 |

- 새 코드 시험은 `team-kit/tests/test_notion_limit.py`, `test_hejo_attachment_unicode.py`다. 호출 안에서 휴지통으로 옮긴 조상의 확인 무효화와, 읽을 수 없는 429 헤더에서 1초 대기하는 사례도 검사했다. 하위 에이전트를 쓰지 않았다.
- 기존 시험의 한도 수치만 변경했다. `test_notion_budget_diagnostic.py`의 HTTP 경계와 기한 초과 시계, `test_hna.py`의 HTTP 경계와 기본 기한을 넘기는 가짜 시계, `test_hna_r1.py`의 기본 기한·동시 HTTP 경계와 이를 넘기는 시도 수가 해당한다. 사용자 지정 기한과 128개·중복 판정, 변경·검증 실패의 기대값은 유지했다.

작업 로그는 후보 worktree의 `.build/notion-limit/`에 있다. pytest는 게이트웨이 설치 Python, 임시 `HERMES_HOME`, 가짜 노션으로 실행했다.

| 로그 | 결과 |
|---|---|
| `cause.log` | 기준에서 제품 수정 전 수락 시험 실행. 종료 1, 실패 40·통과 28. 큰 쪽·append 확인의 한도 초과, 429 미재시도, 표 입력 거부, 다른 한글 정규형 거부를 확인했다. 기준의 AT-NL-06b 연속 읽기는 깊이 19까지 도달하기 전에 구 한도 100회에 걸렸고, AT-NL-07의 180초 후 거부는 이미 통과했다. |
| `acceptance-baseline.log`, `acceptance-candidate.log` | 최종 시험 코드와 기준 제품은 종료 1, 실패 41·통과 29. 동일 시험과 후보는 종료 0, 70 통과. |
| `suite-baseline.log`, `suite-candidate.log`, `suite-comparison.log` | handoff의 기존 notion·app_scope·files 목록과 HNA 관련 시험을 기준·후보에서 실행. 양쪽 종료 0, 각각 813 통과. 양쪽 실패 노드 0. |
| `mutation.log` | 임시 사본에서 누적 깊이·삽입 증명 행 대조·첨부 정규화를 각각 제거했을 때 관련 시험이 1·5·6건 실패했다. 각 pytest 종료 1, 이 검출을 확인한 실행 종료 0. |
| `airport-candidate.log`, `commit.log` | `./airport-check --snapshot .`과 `git commit --only`의 인덱스 스냅샷 검사 모두 종료 0. 기준선 수정 없음. |

## 검토할 점과 남은 범위

- 누적 거리로 읽기·쓰기 한도를 판정하는 두 경로, 429 이후 동일 PATCH 본문과 단일 반영, 표 삽입 증명 두 경로의 행 대조 및 미확정 ID 제거를 검토한다. AT-NL-15e의 양성 대조와 칸 하나만 달라진 음성 대조는 같은 fixture를 쓴다.
- 실제 노션·실행 원본 교체·게이트웨이 재시작·운영 사용자 관측은 미실행이다. TASK-02와 AT-NL-30~32는 별도 단계에 남았다. 이 작업의 운영 main 수정, `~/.hermes` 설정 변경, 원격 쓰기는 없었다. 범위 밖에서 추가로 확인된 기술 부채는 없다.
