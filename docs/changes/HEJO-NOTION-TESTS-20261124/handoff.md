# HEJO-NOTION-TESTS — 노션 시험을 운영 중인 노션 코드에 맞춤

경미 작업이다. 공통 6.4에 따라 목적·범위·완료 조건·검증을 이 기록 하나에 둔다. 근간은 [ARCHITECTURE](../../ARCHITECTURE.md)다.

## 칸·원본·쓰기 주체·수명

| 대상 | 칸 | 원본 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| team-kit 시험 5파일 | 공항 시설(team-kit) | 실행 중인 `~/.hermes/plugin-store/team-kit/tests/`. 운영 저장소의 `hermes/plugin-store/team-kit/`는 `./sync` 사본 | 개발 | 코드 갱신까지 |

새 칸·원본을 만들지 않는다. 제품 코드는 바꾸지 않는다.

## 왜 하나

- [확인] Paseo 31번 작업(Google 연결 해제, `c20a9994`)은 매 회차 "기존 Notion 12개 실패"를 미확정 원인으로 넘기고 있다. 목록: `.build/google-disconnect-evidence/round15-existing-failures.json`(test_notion.py 11개, test_app_scope.py 1개).
- [확인] 원인: HEJO-NOTION-API 작업이 승인한 후보는 제품 8파일과 시험 5파일이다(`../HEJO-NOTION-API-20261123/logs/task03d-1-r1/candidate-hashes.json`). 운영 적용 때 제품 8파일만 넣었고("새 시험 파일은 이번 운영 적용 대상이 아니며 향후 코드 수집/커밋 때 관리"), 04:30 자동 기록 `b5cd9b20`이 제품 코드만 운영 저장소에 커밋했다.
- [확인] 2026-11-24 조사: 제품 8파일은 실행본·운영 저장소 HEAD `9488a060` 모두 `afterSha256`과 일치한다. 시험 5파일은 둘 다 `beforeSha256`이다.
- [확인] 실패 내용은 모두 옛 기대값이다: 서버 오류 문장 기대(현재 안전 오류 이름), 다음 쪽 표시가 없는 가짜 응답(현재 `NOTION_PAGINATION_INVALID`), `register_middleware`가 없는 가짜 Hermes(실제 Hermes에는 있음, `hermes_cli/plugins.py:979`).
- [확인] 승인된 시험 수정본 `../HEJO-NOTION-API-20261123/logs/task03d-1-r1/tests.patch`는 운영 HEAD 시험 사본에 충돌 없이 적용된다(dry-run).
- [확인] 31번 작업의 team worktree는 이 5파일을 바꾸지 않는다(`google_disconnect/test_notion_integration.py`만 추가). 운영 저장소 작업 트리는 미커밋 변경 0이다.

## 범위

하는 것: 승인된 `tests.patch`를 실행 중인 team-kit 시험에 반영하고, 확인한 뒤 `./sync`로 모아 그 5파일만 운영 저장소에 커밋한다. 시험 실행은 실행본이 아니라 임시 사본에서 한다(아래 절차).

대상 5파일(`~/.hermes/plugin-store/team-kit/` 기준):
`tests/hna_connections.py`(신규), `tests/test_app_scope.py`, `tests/test_hna.py`(신규), `tests/test_hna_r1.py`(신규), `tests/test_notion.py`.

하지 않는 것:
- 제품 코드(`__init__.py`, `lib/`), 다른 시험, 설정, 명부·금고 변경.
- 시험 기대값을 새로 쓰거나 skip/xfail로 완화. 수정본은 이미 승인된 `tests.patch` 그대로다.
- 실행본 team-kit 위치에서 pytest 실행. `test_hna_r1.py`는 `Path(__file__).resolve().parents[2]/swift-options.json`(실행본이면 `~/.hermes/plugin-store/swift-options.json`)에 쓰고, pytest·Python은 캐시를 남긴다.
- 게이트웨이 재시작, 실제 Notion·Slack 호출, 비밀 파일 열람, Hermes 본체 수정.
- 31번 작업의 문서·worktree 변경. 31번이 이 결과를 반영하는 것은 그 작업의 몫이다.
- `git push`. 푸시는 사용자가 플러그인 화면에서 승인한다.
- `./airport-check --rebaseline`(사용자만 실행).

## 실행 절차

1. **사전 기록.** 실행본 team-kit 전체 파일의 경로·종류(파일/링크)·sha256(링크는 대상 문자열) 목록 A를 저장소 밖 임시 폴더에 남긴다. `~/.hermes/plugin-store/` 바로 아래 목록과 `swift-options.json` 부재도 기록한다. 운영 저장소의 `git rev-parse HEAD`와 `git status --porcelain`을 기록한다.
2. **임시 사본에서 시험.** 저장소 밖 임시 폴더 `T`에 `T/plugin-store/team-kit`으로 실행본 team-kit을 링크 보존 복사한다(`.pytest_cache`·`__pycache__` 제외). 사본의 파일 목록이 A와 같은지(시험 캐시 제외) 확인한다. 사본에 `tests.patch`를 적용하고, 5파일 해시가 `afterSha256`과 같은지 확인한다. 사본 위치에서 임시 `HOME`/`HERMES_HOME`, 가짜 명부, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`로 pytest를 돌린다. `swift-options.json`은 `T/plugin-store/` 아래에 생겨야 한다.
3. **실행본 반영.** 시험이 통과하면 사본의 5파일을 실행본에 복사한다. 실행본 5파일 해시가 `afterSha256`인지 확인한다.
4. **사후 대조.** 실행본 team-kit 전체 목록 B를 다시 만들어 A와 비교한다. 차이는 5파일뿐이어야 한다. `~/.hermes/plugin-store/swift-options.json`이 없고 `plugin-store/` 바로 아래 목록이 그대로인지 확인한다.
5. **수집과 커밋.** 운영 저장소에서 `./sync` 후 5파일만 `git commit --only`로 커밋하고 `./airport-check`를 확인한다.

## 운영 시설 쓰기 허가와 롤백

이 인계서는 `~/.hermes/plugin-store/team-kit/tests/`의 위 5파일 쓰기만 허가한다. 시험 폴더는 실행 중 불러오지 않으므로 재시작은 필요 없다. 그 밖의 `~/.hermes` 경로에는 쓰지 않는다.

롤백: 3단계 전에 기존 2파일(`test_app_scope.py`, `test_notion.py`)을 저장소 밖 임시 폴더에 복사하고 sha256을 기록한다. 실패하면 두 파일을 되돌리고 신규 3파일을 지운 뒤, 실행본 목록이 A와 같은지 확인한다. `.bak` 사본을 team-kit 안에 만들지 않는다.

## 완료 조건

| ID | 조건 | 확인 방법 |
|---|---|---|
| AC-01 | 실행본 5파일의 sha256이 `candidate-hashes.json`의 `afterSha256`과 같다 | 해시 대조 |
| AC-02 | 임시 사본(2단계)에서 `tests/test_notion.py tests/test_app_scope.py tests/test_hna.py tests/test_hna_r1.py`가 실패 0으로 통과한다. 위 12개 노드가 모두 통과에 포함된다. 사본은 시험 캐시를 빼면 목록 A와 같고, 사본 5파일은 `afterSha256`과 같다 | pytest의 실제 명령·Python 경로·종료 코드·통과 수, 사본·A 대조 결과 |
| AC-03 | 실행본 team-kit의 A↔B 차이가 정확히 5파일이다. 제품 8파일 해시는 계속 `afterSha256`이다. `~/.hermes/plugin-store/swift-options.json`이 생기지 않았다 | 목록 대조 |
| AC-04 | 이 작업의 커밋 diff 이름 목록이 정확히 5파일이다. `./sync` 토큰 경고가 없고 `./airport-check`가 통과한다. `./sync`가 함께 모은 다른 변경은 커밋하지 않고 판정에서 빼되, 1단계 `git status`와 비교한 목록으로 보고한다 | 커밋 diff, 두 명령의 종료 코드, 사전·사후 status 비교 |
| AC-05 | 푸시하지 않는다. 푸시 대상(저장소·원격·브랜치·전체 커밋)을 보고한다 | 보고 |

필요한 증거 수준: 2(가짜 명부·가짜 HTTP로 돌리는 대역 통합). 실제 Notion 호출이나 게이트웨이 실행이 아니므로 3으로 보고하지 않는다. 해시·목록 대조, 커밋, airport-check 결과는 증거 수준과 별도로 기록한다. 위험도: 경미(시험만 바꾸며 실행 동작·데이터·보안에 영향 없음).

참고:
- pytest가 있는 Python을 찾아 쓰고, 실제 경로·버전을 보고한다. 2026-11-24 기준 `~/.hermes/hermes-agent/venv`와 현재 설치 venv에는 pytest가 없었다. 31번 작업의 `.build/google-disconnect-evidence/round15-team-control.py`가 쓴 환경 변수 구성(HERMES_TEAM_FILE 등 가짜 명부)을 참고할 수 있다. 실제 명부·금고를 시험에 쓰지 않는다.
- team-kit에는 링크가 있다. 사본에서 링크가 깨지거나 사본 밖 실행본 경로에 쓰는 시험이 보이면 멈추고 보고한다.
- 공개판 검사(`make-starter --target hermes-hejo-p --check`)는 읽기 전용으로 실행할 수 있으면 실행하고, 할 수 없으면 `[미실행]`과 이유를 적는다. 새 시험에 개인값이 남아 공개 검사가 막히면 멈추고 보고한다.

## 보고

`impl-report.md`(이 폴더)에 적는다: 목록 A·B와 사본 대조 결과, 적용 전후 5파일 해시, 롤백용 복사 위치, pytest 명령·Python 경로·종료 코드·통과/실패 수, 12개 노드 결과, `swift-options.json` 위치, `./sync`·`./airport-check` 결과, 사전·사후 git status 비교, 커밋 해시와 diff 이름 목록, 도달한 증거 수준, 미실행 항목.

## 보완 1 — 원격 기준으로 다시 올리기 (판정 B-01)

[verdict.md](verdict.md) B-01: 로컬 main 커밋 `8bf1ef46d12aae051b61e07d6632a08a6bb95831`은 `origin/main`(`cdb1ed1081c945c76c67d634d31e1d6311904556`)과 갈라진 이력 위에 있어 빨리 감기로 올라가지 않는다. 운영 저장소 규칙("원격이 앞서 있으면 임시 worktree에서 `origin/main` 위에 자기 커밋만 cherry-pick")을 따른다.

1. 운영 저장소에서 읽기 명령으로 `origin/main`이 여전히 `cdb1ed10`인지 확인한다. 바뀌었으면 새 tip을 기준으로 하고 값을 보고한다. `git fetch`는 읽기 동기화로만 허용하며 pull·merge·rebase는 하지 않는다.
2. 저장소 밖 임시 경로에 `git worktree add -b hejo-notion-tests-20261124 <임시경로> origin/main`으로 로컬 브랜치와 작업 트리를 만들고, `8bf1ef46`만 cherry-pick한다. 충돌하면 멈추고 보고한다.
3. 새 커밋에서 확인할 것:
   - diff 이름 목록이 정확히 시험 5파일이다.
   - 그 트리의 team-kit 13파일이 `afterSha256`이다.
   - 그 트리의 `hermes/plugin-store/team-kit` 사본으로 4개 시험 파일이 실패 0이다. 실행 절차 2단계와 같은 격리를 쓰고, hejo 경로를 PYTHONPATH에 넣는 구성까지 같게 한다.
   - 그 작업 트리에서 `./airport-check`가 통과한다.
4. 금지: 로컬 main·실행본 `~/.hermes`·다른 커밋 변경, 자동 기록 6커밋 이동, git push, 강제·rebase.
5. `impl-report.md`에 "보완 1" 절을 추가한다. 적을 것: 새 커밋 전체 해시·부모, 작업 트리 경로, 시험·airport 결과, 푸시 대상(`origin`/`main`/새 커밋). 확인을 마친 임시 작업 트리는 `git worktree remove`로 정리하고, 로컬 브랜치 `hejo-notion-tests-20261124`는 푸시 전까지 남긴다.
