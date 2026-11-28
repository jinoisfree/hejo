## 검증 판정: HEJO-ARCH-FIT-20261128 / 0.2.11을 공항 설계에 맞추기

1. **판정:** 완료(구현·검증). 공개 `main` 반영은 푸시 승인 대기다.

2. **검증 조건:** 교차 모델(설계·검증 Claude Opus, 구현 Claude Sonnet 별도 대화). 같은 제공자이므로 독립성은 "다른 모델의 별도 대화" 수준이다.
   - 검토한 코드 상태: 공개 worktree `../.worktrees/hejo-arch-fit-public-20261128`, 브랜치 같은 이름.
   - 커밋: `2a732f0`(제품+시험), `623410a`(문서), 이 판정 뒤 계획 담당 문서 커밋(아래 8절). 시작 `github/main` `8d623e3`.

3. **대상 변경:**
   - 앱: `AirportFinder.swift`, `MemberState.swift`, `BubbleReveal.swift`, `AppDelegate.swift`, `ThreadTools.swift`
   - 허브: `hub/state.py`
   - 문: `gate/connection_runtime.py`
   - 빌드: `app/scripts/build.sh`, `app/scripts/test.sh`, `app/Tests/build_three_tap_latency.sh`
   - 시험 7개 파일
   - 문서: ARCHITECTURE, README, staff-access, 작업 문서
   - 보고되지 않은 변경은 없다(`git diff --stat 8d623e3 2a732f0`과 impl-report 목록을 대조).

4. **설계 적합성(4.2)**
   - **칸 배치:** design 1절 칸 표대로다.
     - 다시 알림은 허브 회원 상태 `remind:` 하나로 모였다. 로컬 `reminders`는 이관 읽기 전용이 됐고 새로 쓰지 않는다(시험 "HAF02 AC-01 the old local list is never written").
     - 문은 `remind:`를 다루지 않는다. `historyContext` 키 목록은 바뀌지 않았다.
     - 연결 이름 고정 목록(team-kit 목록의 사본)은 지워졌다.
     - 앱 판정 코드는 레거시 빌드에만 있다. 판정 원본은 문 하나다.
   - **D-02:** 다시 연결한 뒤 지원 응답이 재생보다 늦게 오는 순서를 기존 앱 시험(`DiscordSectionsTests`: `welcome` → `quiet` → `status` → 배치 1회)이 다룬다. 앱 수정이 필요 없음을 확인했다.
   - **요구 충족:** 설계는 REQ·AC를 실제로 충족한다. 승인 없이 설계와 달라진 점은 없다.
     - 이관 성공의 뜻은 "회원 상태 대기열에 저장"이다(허브 확인 전). 기존 회원 상태 모든 키와 같은 오프라인 사본 규칙(ARCHITECTURE 3절 관제 화면 행)이라 맞다.
   - **8절 점검 다섯 질문:** design 1절 답과 실제 코드가 일치한다. 새 칸 0, 두 번째 원본 감소.

5. **AC별 확인**

   | AC | 근거 |
   |---|---|
   | REQ-HAF-01 AC-01~04 | `LoginTests.swift`의 HAF01 검사 8개(설정·`~`·`~/x`·없음·빈 값·공백·파일 읽기·파일 없음). `rg '\.hermes' app/Sources` 결과는 `AirportFinder.swift:14` 한 곳 |
   | REQ-HAF-02 AC-01~05 | `ReminderStateTests.swift`: 쓰기·지우기·허브 왕복, 다른 기기 표시·조기 표시 없음, 걸러내기, 이관 전 대기·이미 있음·한 번만·실패 보존·다음 실행 완료, 허브 없는 기기. `tests/acceptance/test_remind_state.py`: 10진·null·경계, 최신 승리, 잘못된 값 전체 거절, 1000개, 문 코드에 `remind:` 없음 |
   | REQ-HAF-03 AC-01~02 | 앱: 재연결 뒤 배치 정확히 1회. 문: `test_at_haf_03`(파일 삭제 → 같은 바이트·0600 복구, 같은 배치는 다시 쓰지 않음) |
   | REQ-HAF-04 AC-01~04 | `gate/tests/test_connection_names.py`: 가짜 실행 파일이 argv를 기록. 정상·형식 오류(실행 0회)·team-kit 거절 전달·기존 7개 이름 argv 동일·고정 집합 부재 |
   | REQ-HAF-05 | `ThreadTools.swift`의 `#if` 범위를 읽어 확인. 구현 담당 기록 `.build/arch-fit/haf05.log`(배포 바이너리 승인 문구 0) |
   | REQ-HAF-06 | `build.sh`·`test.sh` diff, `haf06-default-name.log`(환경값 없으면 종료 1, 이름 표시) |
   | REQ-HAF-07 | 공개 worktree와 개발 체크아웃의 ARCHITECTURE·staff-access·작업 폴더 diff 0. README 53행은 계획 담당이 개발 쪽에 반영해 diff 0 |

6. **직접 실행한 검증**(검증자, 공개 worktree `623410a`, `.build/arch-fit/env.sh` 환경, 임시 basetemp는 끝나고 지움): 9절에 적는다.

7. **지적**
   - **V-1(기술 부채, 기획설계):** `tests/acceptance/test_telegram_remove.py::test_at_htr_02_tracked_sources`가 기준 커밋 `8d623e3`에서도 실패한다. `tests/acceptance/HEJO-TIDY.md` 14~16행의 텔레그램 문구 때문이며, 이번 변경과 무관하다. `scripts/test.sh`는 `set -e`라 여기서 멈추므로, 다음 작업에서 이 시험 또는 문서를 바로잡아야 전체 명령이 한 번에 통과한다.
   - **V-2(비차단, 기획설계, 이번에 처리):** `docs/spec/current/hejo-discord.md`에 배치 사본 행이 없었다. 계획 담당이 추가했다. FOLLOW·버튼 동작의 이 문서 반영은 후속 문서 작업으로 tasks에 남겼다.
   - **V-3(기술 부채):** 앱 시험 AT-HC-20~29가 부하 때 한 번 시간 초과했다(3회 중 1회). 이번 변경과 무관하다.
   - 차단 지적: 없음.

8. **현재 명세 반영(10-planning 2.1)**
   - ARCHITECTURE 허브 행에 `remind:`를 추가했다.
   - `hejo-discord.md`에 배치 사본 행과 "아직 옮기지 않은 것"을 추가했다.
   - README 53행을 공개판과 맞췄다.
   - 위 문서와 이 판정서를 개발 체크아웃에 커밋하고, 같은 내용을 공개 브랜치에 문서 커밋으로 더한다.

9. **실행 결과**(검증자 직접 실행, 공개 worktree HEAD `623410a6ab0c8bda48909783eee2edd4d2bb71f2`, 로그는 그 worktree의 `.build/arch-fit/`)
   - `pytest gate/tests tests/acceptance`: 846 통과, 1 실패(`test_telegram_remove.py::test_at_htr_02_tracked_sources`, V-1 기준선 실패와 같음). 로그 `verify-pytest.log`.
   - `app/scripts/test.sh`
     - 1회차: AT-FF-20~23 다음 AT-HC-20~29(앱 연결 창, 가짜 관리 프레임)에서 `timed out`, 종료 1. 로그 `verify-app-test.log`.
     - 2회차: AT-HC-20~29를 포함해 `APP_TEST_OK`까지 갔지만 검증자 명령 시간 제한으로 종료 코드를 받지 못했다. 로그 `verify-app-test-2.log`.
     - 3회차: 종료 0. 로그 `verify-app-test-3.log`.
     - 판단: 1회차는 시간 초과 흔들림이다. AT-HC는 이번 변경 파일(앱 쪽은 홈 찾기·다시 알림·판정 코드 위치)과 경로가 겹치지 않는다. 구현 담당 실행도 종료 0이었다. 흔들림 자체는 기술 부채 V-3으로 남긴다.
   - `scripts/scan_private.py`(Hermes 실행 venv): 종료 0. 로그 `verify-scan.log`.
   - 앱 배포 빌드(`build.sh`)는 시험 스크립트 안에서 함께 빌드됐다(3회차 성공).
   - 도달한 증거 수준: 1 + 2. 요구 수준을 충족한다.

10. **미검증·남은 조건**
    - 실제 허브·서버·여러 Mac에서 다시 알림을 관측하는 일(증거 3·4)은 범위 밖이다. 0.2.12 배포 때 확인한다.
    - 서버 운영판 줄 이식은 별도 작업이다. REQ-HAF-04는 운영 문에 아직 없다.
    - 푸시 승인 대기 중이다.
