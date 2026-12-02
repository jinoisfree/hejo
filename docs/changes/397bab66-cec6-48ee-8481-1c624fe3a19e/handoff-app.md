[설계 인계: HEJO-ROOM-SERVER-LINE APP / hejo 앱 0.2.14 공개 후보(앱 버전만)] · 1판

## 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 앱 버전·빌드 번호 | 관제 화면(hejo 앱) | `app/Resources/Info.plist` | 개발 | 갱신 때 교체 |
| 버전 단언 시험 | 정비 격납고 | `tests/acceptance/test_ship.py` `test_at84_fixed_sdk_pin_and_install_same_tag` | 기획설계(수락 시험) | 갱신 때 교체 |
| 공개 스냅샷·서명 준비물 | 정비 격납고 | `install/hejo-publish`, `install/hejo-ship prepare` 산출물 | 운영자 / 설치 도우미 | 릴리스마다 새로 |

점검표:
1. 새 칸이 없다.
2. 사장 칸을 쓰지 않는다.
3. 앱 갱신은 Sparkle로 앱만 바꾼다.
4. 개인값이 없다(`hejo-publish`가 `scan_private`로 막는다).
5. 다른 공항에서도 같은 공개 앱이다. 서버 전용 층은 넣지 않는다.

## 0. 기준·결정

- 사용자 결정(2026-12-02, 추천안 1): 공개에는 **앱 버전만** 올린다. 서버 전용 층(Google 호환 설치 검증기와 운영 키트 고정 지문, 해제 선언 처리, 사장 글 첨부 `files`)은 서버 줄에만 둔다.
- 다른 세션이 만든 공개 후보 `b7e3b9048ab473e7c9276b3764be287263f90cfa`와 그 ZIP(서버 줄 작업본의 `.build/server-line-s2/ops-9047ebce/app-release-*`)은 이 결정으로 **대체된다**. 푸시·게시하지 않는다. 증거 파일은 지우지 않는다.
- 기준: 공개 `github/main` = `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`(2026-12-02 ls-remote).
- 로컬 `refs/heads/public` = `f85f2056cbfd05a9d964cb71bcac4a73810e9436`(0.2.13 스냅샷). 공개 main보다 뒤라서 이번에 `c0fda0d`로 옮긴다. 이전 값은 보고서에 기록한다.
- 앱 소스는 `c0fda0d`와 서버 후보 `9047ebce`가 같다(S2.13 보고). 그래서 앱 기능은 이미 서버에서 실제 턴 수락을 거친 조합이다.

## 1. 요구와 수락 기준

REQ-RSL-03: 공개 main을 빨리 감기로 한 커밋 전진시키는 hejo 0.2.14(빌드 16) 공개 후보와 서명 준비물을 만든다.

- **AC-RSL-03a 후보 내용**
  - 후보 커밋 P는 부모가 하나(`c0fda0d`)다. `git diff --stat c0fda0d P`는 정확히 2파일이다.
    - `app/Resources/Info.plist`: `CFBundleShortVersionString` `0.2.13`→`0.2.14`, `CFBundleVersion` `15`→`16`
    - `tests/acceptance/test_ship.py` 218행: 단언 값을 같은 두 값으로 바꾼다. 수락 시험 변경은 계획 담당이 사전 승인했다.
  - 다른 바이트는 같다.
  - 커밋 작성자는 `hejo-publish`가 쓰는 GitHub noreply 형식이다. 메시지는 `hejo 0.2.14`.
- **AC-RSL-03b 회귀**
  - P에서 S0·S1과 같은 격리 실행기·시간 제약 목록(25노드)으로 `pytest gate/tests tests/acceptance`를 돌린다.
  - 비통과 (노드, 유형) 집합 = E_PUB 4쌍과 정확히 같아야 한다. `test_ship.py::test_at84_fixed_sdk_pin_and_install_same_tag`는 passed다.
  - 완전성 등식이 성립하고, 수집 오류·결과 없음이 0이어야 한다.
- **AC-RSL-03c 앱**
  - `bash app/scripts/build.sh` 종료 0.
  - `bash app/scripts/test.sh` 결과는 기존 환경 실패 `--wait-jitter` 1건 외에 실패가 없어야 한다. 결과를 그대로 기록한다.
  - 앱 `BuildInfo.json`의 `tree`가 P의 트리와 같고 `dirty=false`여야 한다.
- **AC-RSL-03d 개인값**: `scan_private`(Hermes 런타임 venv)의 P 출력과 `c0fda0d` 출력을 정렬해 비교한다. 차이 0.
- **AC-RSL-03e 서명 준비**
  - `install/hejo-ship prepare --output <릴리스 작업본>/.build/ship-0.2.14` 종료 0.
  - `hejo-0.2.14-arm64.zip`·`appcast.xml`·`prepared.json`의 SHA-256과 크기를 기록한다.
  - `publish`는 실행하지 않는다. 사장 전용이며 푸시 승인 뒤에 한다.

## 2. 절차

1. `refs/heads/public`의 현재 값(`f85f205…`)을 기록하고 `git update-ref refs/heads/public c0fda0d46f90d7e5654302b4a7e88c1e96d4c976 f85f2056cbfd05a9d964cb71bcac4a73810e9436`로 옮긴다.
2. 릴리스 작업본을 만든다: `git worktree add -b hejo-release-0.2.14-src <릴리스 작업본> c0fda0d`(경로는 `AGENTS.local.md`). 두 파일을 바꿔 일반 커밋한다. 이 커밋은 로컬 전용 원본이다.
3. 그 작업본에서 `install/hejo-publish`를 실행한다. `PUBLIC <P>`가 출력돼야 하고, P의 부모가 `c0fda0d`인지와 트리가 2단계 커밋의 트리와 같은지 확인한다. 이어서 `git checkout --detach P`를 한다(`hejo-ship prepare`는 HEAD 트리 = 공개 트리를 요구한다).
4. P에서 03b·03c·03d를 수행한 뒤 03e를 수행한다.
5. 보고한다. 푸시대상은 `{repository: <릴리스 작업본>, remote: github, branch: main, commit: P}`이고, `github/main`이 P의 조상인지(`merge-base --is-ancestor`) 확인 결과를 함께 적는다.

## 3. 금지

- git push
- `hejo-ship publish`
- 실제 서버·`<HOME>` 변경
- 서버 줄 브랜치·다른 세션의 증거 파일 수정·삭제
- `b7e3b904` 푸시
- 위 2파일 외의 제품·시험 변경
- 실시간 대기

## 4. 위험도

일반이다. 공개 앱 버전만 바뀐다. 롤백은 푸시 전이라 필요 없다. 푸시 뒤에 문제가 생기면 0.2.15로 다시 내보낸다.

## 5. 병렬 갈래

없음(경미하고 순서가 있다: 커밋 → 스냅샷 → 시험 → 서명).
