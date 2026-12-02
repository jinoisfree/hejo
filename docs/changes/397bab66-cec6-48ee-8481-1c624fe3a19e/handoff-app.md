[설계 인계: HEJO-ROOM-SERVER-LINE APP / hejo 0.2.14 공개 통합 후보] · 3판(2판 + 앱 시험 버전 단언 보완, 7절)

## 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 가운데 창 질문 카드 높이·선택 테두리·막대 정렬(HEJO-DRAWER-CARD), 연속 승인 높이(HEJO-DRAWER-APPROVAL-HEIGHT) | 관제 화면(hejo 앱) | `app/Sources/TodoDrawerView.swift` | 개발 | 갱신 때 교체 |
| 앱 시험 | 정비 격납고 | `app/Tests/DrawerCardTests.swift`, `TestMain.swift`, `result_done_fixture.py`, `app/scripts/test.sh` | 개발 | 갱신 때 교체 |
| 앱 버전·빌드 번호 | 관제 화면 | `app/Resources/Info.plist` | 개발 | 갱신 때 교체 |
| 버전 단언 시험 | 정비 격납고 | `tests/acceptance/test_ship.py` | 기획설계 | 갱신 때 교체 |
| 공개 문서(수락 시험·현재 명세) | 문서 | `tests/acceptance/HEJO-DRAWER-CARD.md`, `docs/spec/current/hejo-thread-status.md` 해당 절 | 기획설계 | 영구 |

점검표:
1. 새 칸이 없다. 화면 칸 하나만 바뀐다.
2. 사장 칸을 쓰지 않는다.
3. 앱 갱신만 있다.
4. `hejo-publish`가 `scan_private`로 개인값을 막는다.
5. 공개 앱은 공항마다 같다. 서버 전용 층은 넣지 않는다(사용자 결정 2026-12-02).

## 0. 기준·결정

- 공개 `github/main` = `c0fda0d46f90d7e5654302b4a7e88c1e96d4c976`(2026-12-02 ls-remote). 로컬 `refs/heads/public` = `f85f2056cbfd05a9d964cb71bcac4a73810e9436`이며 c0fda0d로 옮긴다(이전 값 기록).
- 다른 세션의 공개 후보 `b7e3b9048ab473e7c9276b3764be287263f90cfa`(서버 층 포함)는 **대체된다**. 푸시·게시하지 않고, 증거는 지우지 않는다.
- 공개에 넣을 완료 작업(계획 담당 조사 2026-12-02, 공개 줄 브랜치 중 c0fda0d의 조상이 아닌 것):

  | 작업 | 커밋 | 판정 | 공개 반영 |
  |---|---|---|---|
  | HEJO-DRAWER-CARD | `737adde`·`96a54d1`(브랜치 `hejo-drawer-card-public-20261129`, 부모 f85f205) | 완료(`docs/changes/HEJO-DRAWER-CARD-20261129/verdict.md` 2회차) | 안 됨 |
  | HEJO-DRAWER-APPROVAL-HEIGHT | `edb7b1c`(브랜치 `hejo-drawer-approval-height`, 부모 851d87f) | 완료, 푸시 승인 대기(`docs/changes/HEJO-DRAWER-APPROVAL-HEIGHT/verdict.md`) | 안 됨 |

  `edb7b1c`의 제품 변경은 `737adde`의 높이 관련 줄을 골라 넣은 것이다(그 작업 impl-report 13행). 시험은 연속 승인 동적 사례를 더한다. 그 밖의 공개 줄 브랜치(quiet-refresh·chat-entry·question-opinion·room-workspace)는 이미 c0fda0d에 있다.
- 공개 앱 소스 `c0fda0d`는 실제 서버 수락을 거친 조합과 같다(S2.13).

## 1. 요구와 수락 기준

REQ-RSL-04: 공개 main을 빨리 감기로 한 커밋 전진시키는 0.2.14(빌드 16) 후보를 만든다. 가운데 창 두 작업을 함께 넣는다.

- **AC-04a 이식**
  - c0fda0d 위 작업 브랜치에 `737adde`, `96a54d1`을 차례로 `cherry-pick`한다.
  - 그다음 `edb7b1c`에서 **시험 쪽 추가분만** 합친다(`DrawerCardTests.swift`의 연속 승인 사례, `result_done_fixture.py`의 `drawer-card` 모드, `test.sh`·`TestMain.swift` 연결).
  - `TodoDrawerView.swift`는 737adde 판이 이미 같은 높이 수정을 담고 있어야 한다. 이식 뒤 `git diff 96a54d1 HEAD -- app/Sources/TodoDrawerView.swift`의 차이를 보고한다. edb7b1c가 737adde에 없는 제품 줄을 더 담고 있으면, 그 줄을 넣지 말고 멈춰서 보고한다.
  - 충돌이 나면 c0fda0d 쪽 변경을 보존하는 방향으로 정리하고, 정리한 덩어리를 전부 보고한다. 의도 판단이 필요하면 멈춘다.
- **AC-04b 버전·단언**: `Info.plist`를 0.2.14/16으로 바꾸고, `tests/acceptance/test_ship.py` 218행 단언도 같은 값으로 바꾼다(수락 시험 변경 사전 승인).
- **AC-04c 공개 문서**
  - 계획 담당 폴더 main의 작업 트리에 있는 `tests/acceptance/HEJO-DRAWER-CARD.md`(AT-DW-01 연속 승인 행 포함 판)를 공개 후보에 넣는다. 공개에는 이 파일이 없다.
  - 같은 폴더 `docs/spec/current/hejo-thread-status.md`의 "가운데 창 카드 높이·선택·막대 (HEJO-DRAWER-CARD)" 절도 넣는다. 공개 파일에 그 절만 더하고, 다른 절은 공개 판을 유지한다.
  - 두 파일 모두 `scan_private` 신규 0이어야 한다.
- **AC-04d 회귀**
  - 후보 공개 스냅샷 P에서 다음을 실행한다.
    - S0 격리 실행기·시간 제약 목록(25노드)으로 `pytest gate/tests tests/acceptance`. 비통과 (노드, 유형) 집합이 E_PUB 4쌍과 정확히 같아야 한다.
    - `bash app/scripts/build.sh` 종료 0
    - `bash app/scripts/test.sh`: 실패는 기존 환경 실패 `--wait-jitter` 1건만 허용하고, 가운데 창 사례(`DrawerCardTests` 전부, `result_done_fixture.py drawer-card`)는 통과해야 한다.
    - `scan_private`: c0fda0d 출력과 정렬 diff 0
  - 화면 시험이 창 서버 환경 때문에 못 돈 항목은 [미실행]과 이유를 적는다.
- **AC-04e 스냅샷·서명**
  - `install/hejo-publish`로 부모가 c0fda0d 하나인 P를 만든다. 메시지는 `hejo 0.2.14`, 작성자는 noreply다.
  - `git checkout --detach P` 뒤 `install/hejo-ship prepare --output <릴리스 작업본>/.build/ship-0.2.14`를 실행한다(종료 0). ZIP·appcast·prepared.json의 SHA·크기를 기록한다.
  - `publish`는 하지 않는다.

## 2. 절차

1. `refs/heads/public`을 `f85f205…`에서 `c0fda0d`로 옮긴다(`git update-ref refs/heads/public c0fda0d… f85f2056…`).
2. `git worktree add -b hejo-release-0.2.14-src <릴리스 작업본> c0fda0d`(경로는 `AGENTS.local.md`). 04a → 04b → 04c를 묶음별 커밋으로 한다.
3. `install/hejo-publish`로 P를 만들고 detach한다. 04d → 04e.
4. 보고: 푸시대상 `{repository: <릴리스 작업본>, remote: github, branch: main, commit: P}`, `merge-base --is-ancestor github/main P` 결과, 각 로그 경로.

## 3. 금지

- git push, `hejo-ship publish`
- 서버 줄 브랜치·다른 세션 증거 수정
- `b7e3b904` 푸시
- 실제 서버·`<HOME>` 변경
- 위 범위 밖의 제품·시험 변경
- 실시간 대기

## 4. 위험도

일반이다. 화면 변경은 각 작업의 판정에서 이미 수락됐고, 이번 위험은 통합 충돌이다. 푸시 전이라 롤백할 것이 없다.

## 5. 병렬 갈래

없음(파일 겹침: `TodoDrawerView.swift`·`DrawerCardTests.swift`를 두 작업이 함께 고친다).

## 6. 이 인계 밖(계획 담당이 사용자에게 따로 보고)

- 운영 저장소: 로컬 main과 원격 main이 갈라져 있다(로컬 2 앞섬, 14 뒤처짐).
  - 운영 키트 `ec449e95`는 원격 `workroom/253f3adb-05k` 브랜치에만 있다.
  - 정기활동 중단 `a0527a1a`는 원격에 없다.
  - 운영 담당·사용자 승인 대상이다.
- 서버 줄 브랜치 `hejo-server-line-20261202`(`9047ebc`, 설치됨)는 로컬 전용이다. 이 대화는 `4c9a1ef`·`9047ebc`를 검토하지 않았다.
- 다른 세션의 미커밋 개발 문서(397bab66 문서 4개와 `handoff-ops.md`, 여러 작업 폴더): 그 세션이 끝났는지 확인한 뒤 정리한다.

## 7. 3판 보완(계획 담당 검토 2026-12-02, APP 보고 `1914f58`·`5a6b44d` 기준)

검토 결과:
- 04a·04b(`test_ship`)·04c·pytest·빌드·`scan_private`는 수락한다.
- 시험 이름 충돌 때문에 `DrawerApprovalHeightTests.swift`를 별도 파일로 둔 처리도 수락한다(진입 함수 이름 한 곳 외 edb7b1c와 바이트 동일).
- 남은 것은 앱 시험의 버전 단언 두 줄이다. 이 두 줄은 `test_ship.py` 218행과 같은 종류인 "릴리스 버전 단언"이므로 이번 범위에 넣는다(0.2.13 릴리스 `4366112`도 같은 방식으로 처리했다).

- **AC-04f 앱 시험 버전 단언**
  - `app/Tests/ShelfTests.swift:215`와 `app/Tests/PictureCropTests.swift:176`의 `"0.2.13"`/`"15"`를 `"0.2.14"`/`"16"`으로 바꾼다.
  - 단언 메시지와 174행 주석도 0.2.14 / build 16으로 맞춘다.
  - 이 외의 변경은 없다. `hejo-release-0.2.14-src`에 한 커밋으로 넣는다.
- **다시 만들기**
  1. `git update-ref refs/heads/public c0fda0d46f90d7e5654302b4a7e88c1e96d4c976 f686dc385a5fd96fe2b87933fb2c46c57db4641b`
  2. `install/hejo-publish`로 새 P′를 만든다. 부모는 c0fda0d 하나이고, 트리는 새 브랜치 HEAD의 트리와 같아야 한다.
  3. detach한 뒤 다음을 실행한다.
     - `build.sh` 종료 0
     - `test.sh`(짧은 임시 경로·`--basetemp`) 종료 0이고 `AT-DW SUMMARY 13/13 PASS`
     - `scan_private`가 c0fda0d와 diff 0
     - `hejo-ship prepare --output <릴리스 작업본>/.build/ship-0.2.14` 종료 0. 이전 준비물은 지우지 말고 `ship-0.2.14-f686dc3`로 이름을 바꿔 보존한다.
- **pytest 재실행 조건**: P′와 P의 차이가 `app/Tests/*.swift` 두 파일뿐이면 pytest 전체는 다시 돌리지 않는다. `git diff --stat P P′`로 이를 증명한다.
- **보고**: P′ 전체 해시, 부모·트리, `merge-base --is-ancestor github/main P′`, ZIP 크기·SHA-256·서명, 각 로그 경로. impl-report.md의 APP.7 절에 쓰고 그 파일만 `--only`로 커밋한다.
- **다른 세션 후보**: S2.13의 `app-release-source/` ZIP과 `b7e3b904`는 대체된다. 게시 대상은 P′ 하나다.
- 금지 사항은 3절과 같다.
