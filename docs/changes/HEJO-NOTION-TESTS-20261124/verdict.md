## 검증 판정: HEJO-NOTION-TESTS-20261124 / 보완 1 재검토 (최신)

1. **판정: 완료(구현·검증). 푸시는 사용자 승인 대기다.** 직전 판정의 차단 지적 B-01을 해소했다.
2. **검증 조건:** 교차 모델. 구현 codex/gpt-6.1-sol, 검토는 이 계획 대화. 검토한 변경본은 운영 저장소 `hermes-hejo-jino`의 로컬 브랜치 `hejo-notion-tests-20261124` 커밋 `3adfa6c9c1ffcb794f73cfb56a0cea2b04363acb`(부모 `cdb1ed1081c945c76c67d634d31e1d6311904556` = `origin/main`).
3. **설계 적합성(4.2): 부합.** 보완 1대로 원격 기준 위에 같은 시험 커밋 하나만 다시 얹었다. 로컬 main(`8bf1ef46`), 실행본, 미커밋 운영 변경은 그대로다. 제품 코드와 시험 기대값은 바뀌지 않았다.
4. **직접 확인한 것**
   - [확인] `git ls-remote origin refs/heads/main` = `cdb1ed10`이고, 원격 tip은 `3adfa6c9`의 조상이다. 따라서 빨리 감기 푸시가 가능하다. `3adfa6c9`는 아직 원격에 없다.
   - [확인] `3adfa6c9`의 diff는 정확히 시험 5파일이다. `8bf1ef46`의 diff와 index 줄을 빼면 같은 패치다. 트리의 team-kit 13파일은 모두 `afterSha256`이다.
   - [확인] `git archive 3adfa6c9`로 푼 임시 트리에서 기본 `conftest.py`로 직접 실행했다. 조건은 hejo·`.build` deps PYTHONPATH와 설치 venv Python 3.14.7이고, 대상은 `tests/test_notion.py tests/test_app_scope.py tests/test_hna.py tests/test_hna_r1.py`다. 결과: 종료 0, 296 passed. 실행 뒤 `~/.hermes/plugin-store` 목록은 그대로이고 `swift-options.json`도 없다. 임시 트리는 삭제했다.
   - [확인] 구현 담당의 `./airport-check`: `/private/tmp/hejo-notion-tests-r1-s0trvpu4/airport-check-result.json`, 커밋 `3adfa6c9`, 종료 0. 같은 커밋이라 다시 돌리지 않았다.
   - [확인] 플러그인이 모은 작업 트리 차이(학습·기억 4개)는 이 작업 전부터 있던 미커밋 운영 변경이다. 이번 보완은 그 파일들을 바꾸지 않았다.
   - 증거 수준: 2. 요구한 수준에 도달했다.
5. **지적:** 차단 지적 없음. B-01은 해소했다. N-01(HNA 시험의 hejo `gate` import 의존)은 비차단 기술 부채로 유지한다.
6. **기획설계로 넘긴 것:** 없음.
7. **미검증 범위와 남은 위험**
   - 실제 Notion 호출과 게이트웨이 실행은 범위 밖이다.
   - 로컬 main(`8bf1ef46`과 자동 기록 6커밋)은 여전히 원격과 갈라져 있다. 푸시 뒤에도 로컬 main은 자동으로 맞춰지지 않는다. 별도 운영 정리가 필요하다(사용자 보고).
8. **남은 조건:** 사용자 푸시 승인(`origin`/`main`/`3adfa6c9c1ffcb794f73cfb56a0cea2b04363acb`)과 원격 반영 확인.
9. **현재 명세 반영:** 제품 계약 변경이 없어 반영할 REQ·AC가 없다.

---

## 검증 판정: HEJO-NOTION-TESTS-20261124 / 노션 시험을 운영 중인 노션 코드에 맞춤

1. **판정: 부분 완료.** AC-01~04는 충족했다. 대상 커밋 `8bf1ef46d12aae051b61e07d6632a08a6bb95831`은 원격 `origin/main`(`cdb1ed1081c945c76c67d634d31e1d6311904556`)과 갈라진 로컬 이력 위에 있어 그대로 푸시할 수 없다.
2. **검증 조건:** 교차 모델. 구현 codex/gpt-6.1-sol, 검토는 이 계획 대화(같은 대화의 설계 검토 포함). 검토한 변경본은 운영 저장소 `hermes-hejo-jino` main의 `8bf1ef46`(부모 `9488a060`)과 실행본 `~/.hermes/plugin-store/team-kit`.
3. **설계 적합성(4.2): 부합.** 승인된 `tests.patch`만 반영했고 제품 코드는 그대로다. 시험은 임시 사본에서 돌려 실행본 밖 쓰기를 막았다(계획 검증 PR-01). 31번 세션의 반복 실패 원인(제품 코드는 승인 후보, 시험은 승인 전 상태)을 원래 자리인 시험 파일에서 해소한다. 설계와 달라진 점은 없다.
4. **직접 확인한 것**
   - [확인] 13파일 해시: 커밋 `8bf1ef46`과 실행본 모두 `candidate-hashes.json`의 `afterSha256`과 같다(제품 8, 시험 5). 커밋 diff는 정확히 시험 5파일이다(`git show --stat`).
   - [확인] `~/.hermes/plugin-store/` 아래는 `links.json`, `team-delegation`, `team-kit`뿐이고 `swift-options.json`은 없다.
   - [확인] **기본 `conftest.py`로 직접 재실행.** 실행본 team-kit을 별도 임시 사본(`/tmp/hnt-verify.*`, 확인 뒤 삭제)으로 복사해 돌렸다. Python은 구현 담당과 같은 설치 venv 3.14.7, pytest는 `~/.local/share/hermes-pytest`. hejo 저장소와 `.build/task02-deps`, `.build/task03a-deps`를 PYTHONPATH에 넣고 `tests/test_notion.py tests/test_app_scope.py tests/test_hna.py tests/test_hna_r1.py`를 실행했다: 종료 0, 296 passed. 이전 실패 12노드(매개변수 포함 15건)만 따로 돌려도 15 passed. `swift-options.json`은 임시 사본의 `plugin-store/`에만 생겼다.
   - [확인] 같은 실행에서 hejo 경로를 빼면 `test_hna.py` 7개와 `test_hna_r1.py` 1개가 `ModuleNotFoundError: gate`로 실패한다(아래 비차단 지적 N-01).
   - [확인] 구현 담당 증거 `/private/tmp/hejo-notion-tests-z7j0c662/`: `apply-result.json`(정확히 5파일, 실행본 plugin-store 최상위 불변, 운영 swift 부재), `final-result.json`(13개 확인 통과), `airport-check.log`(PASS), `status-after-sync.txt`. `./sync`가 함께 모은 범위 밖 학습·기억 4개는 커밋하지 않고 남겨 두었다.
   - 증거 수준: 2(대역 통합). 요구한 수준 2에 도달했다.
   - [확인] 원격 상태: `git ls-remote origin refs/heads/main`의 결과는 `cdb1ed10`이다. `origin/main`은 `8bf1ef46`의 조상이 아니다. 공통 조상은 `4bbc16dd`다. 원격에만 있는 커밋 4개는 `110d2e02` 노션 DB 선택 수정, `238ce406`, `d3b16278`, `cdb1ed10`이다. 로컬에만 있는 커밋은 6개로 `939d3d61`, `e0a8f62e`, 04:30 자동 기록 4개, 그리고 이 작업의 커밋이다. `cdb1ed10`에서도 제품 8파일은 `afterSha256`이고 시험 5파일은 `beforeSha256`이다. 따라서 이 작업의 시험 5파일은 원격 기준에서도 필요하고 그대로 맞는다.
5. **지적 목록과 처분**
   - B-01 (차단, 환경·외부 요인): 푸시 대상 `8bf1ef46`이 `origin/main`의 빨리 감기 대상이 아니다. 갈라짐은 이 작업 전부터 있었다(04:30 자동 기록이 원격에 올라가지 않음). 운영 저장소 규칙 "원격이 앞서 있으면 임시 worktree에서 `origin/main` 위에 자기 커밋만 cherry-pick"에 따라 보완한다.
   - N-01 (비차단, 기술 부채): 승인된 HNA 시험(`hna_connections.py`, `test_hna.py`, `test_hna_r1.py`)은 hejo 저장소의 `gate` 패키지를 import한다. 운영 저장소만으로 team-kit 전체 시험을 돌리면 8개가 import 실패로 보인다. 승인된 시험 설계를 그대로 반영한 것이라 이번 작업의 구현 결함은 아니다. 31번처럼 team-kit 전체를 돌리는 작업은 hejo 경로를 넣거나 이 8개를 환경 요인으로 구분해야 한다.
6. **기획설계로 넘긴 것:** B-01 보완 계획(아래 8).
7. **미검증 범위와 남은 위험:** 공개판 `--check`는 구현 담당 sandbox에서 종료 1이었다(장치 차단). 읽기 진단 결과는 개인값 지적 0, 기존 공개 출력과 불일치 17파일이다. 이번 5파일은 비공개 운영 저장소의 시험이며 공개판 재생성은 범위 밖이다. 로컬 main과 원격의 갈라짐(자동 기록 6커밋 미반영)은 이 작업 범위 밖의 운영 문제로 사용자에게 보고한다.
8. **미완료 원인과 남은 조건:** 원인은 환경·외부 요인(원격 이력 갈라짐)이다. 남은 조건은 세 가지다.
   - 저장소 밖 임시 worktree를 `origin/main`(`cdb1ed10`)에서 만들고, 그 위에 `8bf1ef46`만 cherry-pick한다.
   - 새 커밋에서 diff가 정확히 5파일이고 13파일 해시가 `afterSha256`인지 확인한다. 그 트리의 team-kit 사본으로 같은 4개 시험 파일을 실패 0으로 다시 돌리고, `./airport-check`를 실행한다.
   - 새 커밋을 푸시 대상으로 보고한다. 로컬 main은 바꾸지 않는다.
9. **현재 명세 반영:** 제품 계약 변경이 없어 반영할 REQ·AC가 없다. 완료 판정 뒤 31번 작업이 "기존 Notion 12실패" 처분을 갱신할 수 있다고 사용자에게 알린다.
