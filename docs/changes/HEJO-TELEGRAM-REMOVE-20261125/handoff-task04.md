# 설계 인계: HEJO-TELEGRAM-REMOVE / TASK-04a 공개판 통합·현재 명세 반영 (1판, 2026-11-26)

```text
[설계 인계: HEJO-TELEGRAM-REMOVE TASK-04a / P에 최신 github/main을 합치고 공개 문서의 텔레그램 항목을 정리해 푸시 후보를 만든다]
0. 기준: P = 774c36169b03a58114a0908e363e74904a8101ba(worktree ../.worktrees/hejo-telegram-remove-public-20261125, verdict 2회 완료).
   github/main = 7540da13639b1094774195ea6815b3d0d4cdf826(2026-11-26 재확인, P보다 11커밋 앞섬, merge-tree 충돌 없음 — 1판 작성 때는 df46dbe).
   실행 시점에 더 나아가 있으면 fetch한 최신 tip을 합치고 그 해시를 기준선으로 쓴다(아래 (3)의 df46dbe 기준선도 그 tip으로).
   검증 담당 사전 확인: `git merge-tree --write-tree P github/main` 충돌 없음(트리 a8f8c81b), 합친 트리의 telegram 흔적은 아래 2번
   문서 두 파일뿐. TASK-03 완료(서버 = Q, 사장 M1 통과 2026-11-26). 운영 모드: 연합개발.
1. 공식 문서: spec.md, tasks.md TASK-04, 수락 시험 tests/acceptance/HEJO-TELEGRAM-REMOVE.md **4판**(개발 main), verdict.md 2·7회.
2. 요구: 공개 줄에서 텔레그램 흔적을 없애고(AT-HTR-02를 제외 없이 통과), 현재 명세가 제거 뒤 계약을 말하게 한다.
3. 유지할 계약: P의 코드·시험 전부, HEJO-AUTOLOAD 변경 전부(github/main 쪽), 디스코드 동작, gate/buttons.py 번역 키.
4. 흐름: merge → 문서 수정(계획 담당이 정한 문장 그대로) → 시험 → 커밋 → 푸시 후보 보고.
5. 경로 판정: 갱신(문서·수락 시험 사본·AT-HTR-02 제외 목록). 코드 변경 없음(merge 결과 외).
6. 위험도: 일반. 증거 수준 1·2.
7. 변경 성격: 문서 갱신 + 이력 통합(merge). 의미 변경 없음.
8. 수락 시험: AT-HTR-02(제외 없이), AT-HTR-32 (a)(b), 전체 pytest·앱 시험.
9. 절차(worktree ../.worktrees/hejo-telegram-remove-public-20261125, 증거 그 worktree의 .build/telegram-remove/task04/):
   (1) `git fetch github main` 후 `git merge --no-ff github/main`(merge 커밋, rebase·force 금지). 충돌이 나면 멈추고 보고.
   (2) 문서 수정 — 문장은 아래 그대로:
     a. docs/ARCHITECTURE.md
        - 사장 금고 행에서 `텔레그램 짝 정보(그룹·사장 계정·짝 표지)와 짝짓기 코드 해시(`telegram.json`), ` 부분만 지운다.
        - 공용 창고 행에서 `텔레그램 연결 설정·방↔토픽 대응표·보낸 글 대응표(`shared/hejo/telegram`, 금고 밖에서는 그룹 id 대신 짝 표지), `
          부분만 지운다.
        - "- 텔레그램은 방의 두 번째 문이다(HEJO-TELEGRAM, …아이메시지(photon)는 hejo를 거치지 않는다." 줄 전체를 다음 한 줄로 바꾼다:
          `- 아이메시지(photon)는 hejo를 거치지 않는다. hejo의 텔레그램 문은 HEJO-TELEGRAM-REMOVE에서 없앴다(서버 Hermes 텔레그램도 꺼짐).`
        - 바로 다음 디스코드 줄의 `디스코드는 방의 세 번째 문이다(HEJO-DISCORD).`를 `디스코드는 방의 두 번째 문이다(HEJO-DISCORD).`로.
     b. docs/spec/current/hejo-discord.md
        - REQ-HD-07 줄 전체를 `- **REQ-HD-07 창 공존:** 디스코드 창은 자기에게서 온 사장 글만 되보내지 않는다(텔레그램 창은 HEJO-TELEGRAM-REMOVE에서 없앰).`로.
        - REQ-HD-08 줄 전체를 `- **REQ-HD-08 앱:** 설정 "연결과 동기화" 페이지에 디스코드 구역(상태, 연결 코드·남은 초, 켜기, 연결 해제, 준비 안내). `hello.features`는 `rooms`·`discord`. 앱은 연결(`welcome`)마다 디스코드 상태 조회를 1번 보낸다. AppKit.`로.
     c. tests/acceptance/HEJO-TELEGRAM-REMOVE.md를 개발 main의 4판
        (/Users/mac-mini-m4-homeserver/paseo-work/hermes-hejo/tests/acceptance/HEJO-TELEGRAM-REMOVE.md)과 바이트 같게 복사.
     d. tests/acceptance/test_telegram_remove.py의 AT-HTR-02 제외 목록을 수락 시험 원문대로 줄인다:
        excluded = {"tests/acceptance/HEJO-TELEGRAM-REMOVE.md", "tests/acceptance/test_telegram_remove.py"},
        excluded_dirs = ("docs/changes/",). 다른 줄은 바꾸지 않는다.
   (3) 시험(verdict 2회와 같은 시험 환경, 로그는 task04/):
       - AT-HTR-32 (a) pytest 4파일 종료 0(test_telegram_remove는 AT-HTR-02 제외 없이 통과해야 함), `-m gate.tests.gateway_delivery` 0,
         `import gate.tests.history_baseline` 0, 런타임 Python scan_private.py 0.
       - 전체 pytest(gate/tests tests/acceptance, JUnit) — 실패 노드는 github/main tip df46dbe에서 같은 명령으로 돌린 실패 집합의 부분집합이어야 한다
         (df46dbe 기준선은 임시 worktree에서 돌리고 그 worktree는 지운다). errors·새 건너뜀 0.
       - `bash app/scripts/build.sh` 0, `bash app/scripts/test.sh` 0. 알려진 불안정 UI 시험(AT89, AT-UC-32 — verdict 2회 TD-1)으로만
         실패하면 최대 2회 재실행하고 실패 단언 이름을 기록한다. 그 밖의 실패는 멈추고 보고. `network_fixture.py` AT-HTR-22 PASS.
         HEJO-AUTOLOAD 앱 시험(HistoryAutoloadFixture 등)도 이 안에서 통과해야 한다.
   (4) 커밋: 문서 4개 경로만 `git commit --only`(merge 커밋은 (1)에서 따로). 트리 깨끗.
   (5) 보고: 최종 커밋 전체 해시, `git merge-base --is-ancestor github/main HEAD` 0, 시험 결과. 푸시는 하지 않는다(사장 화면 승인).
   금지: 코드 수정(merge 결과 외), 시험 기대값 변경(위 d 외), 서버·운영 홈 쓰기, 앱 버전 올리기·배포(TASK-04b), 백업 삭제, push.
   병렬 갈래: 없음.
10. 가정·미확정: TASK-04b(새 앱 배포 → 사장 M2 → 백업 두 폴더 삭제 AT-HTR-45)는 푸시 뒤 별도 인계. 운영판 Q의 수락 시험 md 사본(3판)은
    운영 줄이 공개되지 않아 맞추지 않는다(다음 운영판 작업 때 함께).
11. 사용자 확인: 사장 2026-11-25 범위 승인, 2026-11-26 M1 통과.
```

## 2판 추가 — TASK-04a-2 재병합 (2026-11-26, 검증 10회)

```text
[설계 인계: TASK-04a-2 / 886ec5c에 github/main f8d91c5(HEJO-OWNER-PROFILE·스크롤 안정 반영)를 합치고 충돌·새 텔레그램 흔적을 정리]
0. 기준: 후보 886ec5c4b7cf3d1f81a01754ab6822bf97335f09(검증 9회 완료). github/main = f8d91c5082c3fda36ee8223b6adf900348b3909e(2026-11-26,
   7540da1 위 8커밋: HEJO-OWNER-PROFILE 등). merge-tree 충돌 4개: app/Sources/AppDelegate.swift, docs/ARCHITECTURE.md,
   gate/telegram.py(수정/삭제), tests/acceptance/test_slack_move_gate.py. 실행 때 더 나아가 있으면 그 tip을 합친다.
1. 공식 문서: 개발 main 수락 시험 HEJO-TELEGRAM-REMOVE.md 5판(AT-HTR-04), HEJO-OWNER-PROFILE.md(AT-OP-10·14 개정, 이 작업이 고침).
2. 요구: 사장 프로필 기능은 그대로 두고, 텔레그램 흔적만 없앤다. 두 작업의 의도 충돌 없음(사장 프로필의 텔레그램 쪽 변경은 텔레그램과 함께 사라짐).
9. 절차(같은 공개 worktree, 증거 .build/telegram-remove/task04b-merge/):
   (1) git fetch github main → git merge --no-ff github/main. 충돌 해결 규칙:
       - gate/telegram.py: 삭제 유지(git rm).
       - app/Sources/AppDelegate.swift: github/main 쪽 줄에서 `self.petSettings?.telegramSection.refresh();`·`settings.telegramSection.bind(client.telegram)`·
         `petSettings?.telegramSection.refresh()`만 뺀다(사장 프로필 `ownerProfile` 관련은 유지).
       - docs/ARCHITECTURE.md: 공용 창고 행 = github/main 행에서 텔레그램 구절(`텔레그램 연결 설정·방↔토픽 대응표·보낸 글 대응표(`shared/hejo/telegram`, 금고 밖에서는 그룹 id 대신 짝 표지), `)만 뺀 것
         (사장 프로필 구절 유지). 나머지 줄은 886ec5c 쪽(텔레그램 제거 문장).
       - tests/acceptance/test_slack_move_gate.py: 주석은 양쪽 줄 모두 유지(HEJO-OWNER-PROFILE 줄, HEJO-TELEGRAM-REMOVE 줄), 고정 해시 = 합친 결과
         schemas/hejo-wire-v1.json의 sha256. tests/acceptance/HEJO-SLACK-MOVE.md AT-SM-02 해시 이력 끝 문장을 그 새 해시로 갱신(사장 프로필 추가 + 텔레그램 제거).
       다른 파일에서 충돌이 나면 멈추고 보고.
   (2) 합친 뒤 남은 텔레그램 흔적 정리(github/main이 새로 들인 것):
       - app/Sources/PetSettingsWindow.swift 문구 "직원 대화와 텔레그램·디스코드에도 이 이름이 쓰여요" → "직원 대화와 디스코드에도 이 이름이 쓰여요",
         app/Tests/OwnerProfileTests.swift의 같은 기대 문자열도 같게.
       - docs/spec/current/hejo-owner-profile.md 표 "텔레그램·디스코드 거울 글 표기" → "디스코드 거울 글 표기".
       - gate/tests/test_owner_profile.py: `telegram = bridge_tests("telegram")`·`telegram_transport` 줄과
         `test_at_op_10_14_telegram_name_changes_only_new_posts`를 지우고, 수락 시험 개정 AT-OP-14(디스코드)를 새 시험
         `test_at_op_14_discord_name_changes_only_new_posts`로 쓴다(같은 파일의 `test_at_op_10_discord_owner_name` 방식, 기대값은 md 문장 그대로).
       - tests/acceptance/HEJO-OWNER-PROFILE.md, HEJO-TELEGRAM-REMOVE.md를 개발 main 현재본과 바이트 같게 복사.
       - tests/acceptance/test_telegram_remove.py AT-HTR-04: 상시 검사만 남긴다(텔레그램 정의 0·참조 0). BASELINE 비교 부분은 지운다.
       - 그 밖에 AT-HTR-02가 찾는 흔적이 있으면 멈추고 목록을 보고(임의로 고치지 않음).
   (3) AT-HTR-04 통합 확인(한 번, 증거 schema-merge-check.json): f8d91c5(또는 합친 tip)의 규격 JSON에서 텔레그램 정의 6종과 그 `$ref` 항목만 뺀 것 ==
       합친 결과 규격 JSON.
   (4) 시험: 9회와 같은 묶음(필수 pytest — test_owner_profile.py 추가, gateway_delivery, history_baseline import, scan_private, 전체 pytest 실패 ⊆ 합친 tip
       기준선(임시 worktree, 뒤에 삭제), app build/test(AT89·AT-UC-32만 2회까지 재실행), network_fixture AT-HTR-22, OwnerProfile 앱 시험 포함).
   (5) 커밋: merge 커밋과 정리 커밋을 나눈다(정리 커밋은 git commit --only <바꾼 경로>). 트리 깨끗. 최종 전체 해시·merge-base --is-ancestor github/main HEAD 보고.
   금지: 사장 프로필 동작 변경, 위에 적지 않은 기대값 변경, 서버 쓰기, 앱 배포, push.
```
