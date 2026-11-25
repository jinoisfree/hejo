# 설계 인계: HEJO-RELEASE-20261125 / hejo 0.2.8 — v1

0. 기준: 공개 원격 `github/main` `dee9247f7db71c3bba289a6a43961a38617ee770`(착수 시 `git ls-remote`로 재확인. 바뀌었으면 새 tip을 기준으로 하고 보고) / spec v1 / 사용자 요청 / 연합개발.
1. 문서: [spec](spec.md), [tasks](tasks.md), `install/hejo-ship`, `install/hejo-publish`.
2. 요구: AC-01~03(AC-04는 사용자).
3. 유지: 제품 코드·시험·문서 일체(버전 두 값 외 무변경).
4. 위험도: RL-01·02 일반(로컬), 공개 게시는 사용자만.
5. 금지: git push, `hejo-ship publish`, `gh release`·태그 생성 등 원격 쓰기, 다른 작업 공간·체크아웃의 변경, rebase·force, 운영 설정·서버.

### TASK-RL-01
1. 공용 저장소에 새 worktree `../.worktrees/hejo-release-20261125`를 `github/main` 기준으로 만들고 브랜치 `hejo-release-0.2.8`.
2. `app/Resources/Info.plist`의 `CFBundleShortVersionString` `0.2.7`→`0.2.8`, `CFBundleVersion` `9`→`10`. 다른 파일에 `0.2.7`이 하드코딩된 곳이 있으면 목록으로 보고만 한다(이전 릴리스 `740f5be`도 Info.plist만 바꿨다).
3. 커밋 R: 메시지 `hejo 0.2.8`. 작성자는 기존 공개 커밋과 같은 방식(저장소 설정 그대로).
4. 개인값 검사(실행 환경 Python, `--repo`), `bash scripts/test.sh`, `bash app/scripts/test.sh`(시험 환경은 HEJO-SMOOTH handoff v4). 실패 집합을 `dee9247`에서 같은 명령으로 낸 것과 비교한다(필요하면 `dee9247`을 별도 임시 worktree에서 실행).

### TASK-RL-02
1. `git update-ref refs/heads/public R 740f5be61f0f9826eae991039992fb17a57788f2`(지금 값이 다르면 멈추고 보고). R은 `740f5be`의 후손이어야 한다.
2. 작업 트리가 깨끗한 상태에서 `bash app/scripts/build.sh`로 배포 빌드(Google OAuth 비밀은 기존 빌드와 같은 방식으로 주입되며 그 값을 출력·기록하지 않는다). BuildInfo의 tree = R의 트리, dirty false 확인.
3. `install/hejo-ship prepare --output <작업 공간>/.build/ship-0.2.8`. 키체인 서명 허가 창이 뜨면 사용자 승인이 필요하다고 보고하고 기다린다. 키체인 도구의 출력·비밀은 기록하지 않는다.
4. `prepared.json`의 commit·version·build·archive·sha256을 보고한다.

결과는 계획 담당 체크아웃의 `docs/changes/HEJO-RELEASE-20261125/impl-report.md`에 남긴다(명령·실제 종료 코드·로그 경로·R 전체 해시·prepared.json 경로).

## 보완 인계 v2 (판정 1회 뒤)
원인: 설계 오류. 이전 릴리스 `3f5cb6b`처럼 배포 시험 AT-84의 버전 기대값도 함께 올려야 한다.
1. 릴리스 작업 공간에서 미푸시 로컬 커밋 R(`e35ceb6`)을 고친다: `tests/acceptance/test_ship.py`의 `'0.2.7'`·`'9'` 단언을 `'0.2.8'`·`'10'`으로 바꾸고 `git commit --amend --no-edit`(R은 원격·다른 참조에 없음을 먼저 확인). 결과 R′는 `dee9247`의 자식이며 차이는 두 파일뿐이어야 한다. 과거 문서의 `0.2.7` 표기는 바꾸지 않는다.
2. 기준·후보 시험 비교를 다시 한다(시험 환경의 `regex` 고정본 연결은 v1과 같은 방식, 그 방식을 보고서에 그대로 남김). 차이가 없어야 한다.
3. 이어서 TASK-RL-02(v1 절차, `update-ref refs/heads/public R′ 740f5be…`, 배포 빌드, `prepare`)를 수행한다.
금지는 v1과 같다.
