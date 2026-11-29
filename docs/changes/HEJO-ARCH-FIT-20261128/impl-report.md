# HEJO-ARCH-FIT TASK-02 구현 보고

- 담당: 구현 · 기준: 공개 `github/main` `8d623e3326484401921d31bd94a44623fd3066e3`(착수 때 `git ls-remote github refs/heads/main`으로 일치 확인)
- 공개 worktree: `../.worktrees/hejo-arch-fit-public-20261128`(개발 체크아웃 기준 상대 경로) (브랜치 `hejo-arch-fit-public-20261128`)
- 증거: 위 worktree의 `.build/arch-fit/` (추적 안 함)
- 커밋: 제품·시험 `2a732f0265858fbdf7f6dfa7635f4d64b0c661f9`, 문서 커밋은 이 보고 뒤에 별도(해시는 최종 응답에 기록)
- 금지 준수: `~/.hermes` 설정·비밀 파일·Hermes 본체·ddots·team-kit·운영 저장소 변경 없음, 서버 설치·앱 설치 없음, `git push` 없음. 시험이 만든 임시 폴더는 시험 코드가 지웠다.

## 1. 요구별 결과

| REQ | 결과 | 변경 | 시험 |
|---|---|---|---|
| HAF-01 | 완료 | `AirportFinder.home(environment:userHome:)` 신설, `defaultHome`은 이것을 부른다. `HERMES_HOME`(공백만 있으면 빈 값 취급, `~`·`~/…`는 홈으로 펼침) → `<홈>/.hermes`. 호출부(`LoginWindow.swift:55`) 그대로 | `app/Tests/LoginTests.swift` HAF01 AC-01~03 (설정·미설정·빈 값·공백·`~`·`~/x`·파일 없음·다른 위치 안 뒤짐) |
| HAF-02 | 완료 | `MemberState.reminders`(회원 상태 `remind:<id>`의 10진 값만, 개정 번호로 캐시)·`setReminders(schedule:clear:)`(키 200바이트·한 줄 검사, 허브가 거절할 키는 큐에 넣기 전에 로컬에서 거절) 추가. `BubbleReveal`은 `memberState`로 읽고 쓰며 로컬 `reminders`는 더 쓰지 않는다. 이관 `migrateLocalReminders()`는 `account` 비어 있거나 `hasFetched`일 때, 실행당 한 번, 이미 있는 키(지워진 키 포함)는 덮어쓰지 않고, 쓰기 성공 뒤에만 로컬을 `nil`로, 실패하면 로컬 보존. `AppDelegate`가 `bubble.memberState`를 연결. 허브 `hub/state.py`: `remind:`를 `bell:`과 같은 검사(16자 이하 10진, 2^53-1 이하, 아니면 `bad_state`로 요청 전체 거절)와 최근 1000개 제한에 포함. `historyContext`(`ConversationModel.swift:493`)와 문은 `remind:`를 모른다 | 허브 `tests/acceptance/test_remind_state.py`(정상·경계·`null`·LWW·문자/17자리/2^53/음수/부호/공백/빈/비ASCII 숫자/숫자 타입·1000개·문 소스에 `remind:` 없음), 앱 `app/Tests/ReminderStateTests.swift`(쓰기·지우기·허브 전달·두 기기·읽음/삭제/음소거 걸러내기·이관 성공/이미 있음/지워진 키/음수 버림/받기 전 보류/한 번만/실패 시 보존/다음 실행 완료·허브 없는 기기·긴 id·history context), 기존 `PetNotificationTests`·`HistoryTransportHarness`는 회원 상태를 쓰도록 고침 |
| HAF-03 | 검증만(코드 변경 없음) | 현재 코드로 충족됨을 시험으로 고정 | 앱 `DiscordSectionsTests`에 새 연결 뒤 `discord_layout` 정확히 1회 확인 추가, 문 `tests/acceptance/test_discord_sections.py::test_at_haf_03_*`(layout.json 지운 뒤 같은 배치 보고 → 같은 바이트·0600으로 복구, 같은 배치 재보고는 다시 쓰지 않음). 기존 AT-DK-06/07/50~54 통과 |
| HAF-04 | 완료 | `gate/connection_runtime.py`: `valid_connection_name()`(`^[a-z0-9][a-z0-9-]{0,63}` `fullmatch`, 문자열만). `account_*`·`reconnect_*`의 고정 이름 집합 두 곳 제거. 형식이 틀리면 기존 `else`로 `invalid_action`, team-kit 실행 안 함 | `gate/tests/test_connection_names.py`: 정상 이름 5종×5동작·`reconnect`, 잘못된 이름 18종×7동작(실행 0회), team-kit 거절 전달, 기존 7개 이름 인자 배열 동일, 소스에 고정 이름 집합 없음 |
| HAF-05 | 완료 | `ThreadTools.swift`: `yes`·승인 정규식·`requestsApproval`·`assess`를 `#if HEJO_LEGACY_REFERENCE \|\| HEJO_HISTORY_BASELINE \|\| HEJO_THREE_TAP_DIAGNOSTIC`로 감쌌다. `Result`는 배포 빌드가 쓰므로 남김(`ConversationModel.assessment`는 기록 요약에서 `Result`를 채운다) | 배포 빌드 `BUILD_OK`, 앱 전체 시험 통과(옛 기준본 시험은 `-D HEJO_LEGACY_REFERENCE`로 그대로). 증거 `haf05.log`: 배포 바이너리 문자열 0건 대 기준본 시험 바이너리 2건 |
| HAF-06 | 완료 | `build.sh`·`test.sh`·`Tests/build_three_tap_latency.sh` 기본 이름 `hejo Local Development`, 인증서가 없으면 오류에 찾은 이름 표시. README 53행 갱신(아래 3절) | `haf06-default-name.log`: 환경값 없이 실행하면 `"hejo Local Development"`를 보여 주고 종료 1, 다른 이름도 그대로 표시. `rg "AIpet"`는 추적 파일에서 과거 작업 기록(`docs/changes/HEJO-FOUNDATION-20261114/`)만 남김 |
| HAF-07 | 문서 커밋에서 | 아래 3절 | `diff` 기록 |

## 2. 검증 결과

환경: Hermes 설치 `f7d4a96e48d052af`의 실행 venv Python을 `HEJO_PYTHON`으로, `PYTHONPATH`에 `~/.local/share/hermes-pytest`·`~/.hermes/hermes-agent`·worktree·`HEJO_TEAM_KIT_LIB`(운영 저장소 team-kit lib, 읽기만)·`<개발 체크아웃>/.build/task02-deps`. 서명은 `HEJO_SIGNING_IDENTITY`로 운영자 기존 인증서(`env.sh`). 시험 임시 폴더는 `/tmp/hxf.*`의 짧은 `--basetemp`.

| 검사 | 결과 |
|---|---|
| `bash app/scripts/build.sh` | 종료 0, `BUILD_OK` (`build.log`) |
| `bash app/scripts/test.sh` (앱 전체: 빌드·AppKit 시험·모든 fixture) | 종료 0 (`app-test.log`, 마지막 줄 `EXIT=0`) |
| pytest `gate/tests tests/acceptance` | 846 통과 · 1 실패(`pytest.log`). 실패 1건은 기준 커밋에서도 같다(아래) |
| `python -m gate.tests.gateway_delivery` | 종료 0 (`rest-of-test-sh.log`) |
| `scripts/test.sh` 마지막 줄 buttons fixture | 종료 0 (`rest-of-test-sh.log`) |
| `scripts/scan_private.py` (Hermes 실행 venv) | 종료 0 (`scan.log`; 문서 복사 전·후 모두 아래 3절에 기록) |

**기준선 실패 1건(내 변경과 무관)**: `tests/acceptance/test_telegram_remove.py::test_at_htr_02_tracked_sources`가 추적 파일 `tests/acceptance/HEJO-TIDY.md` 14·15·16행의 "TELEGRAM-REMOVE" 문구를 걸러내지 못해 실패한다. 기준 커밋 `8d623e3`의 새 worktree(내 변경 없음)에서도 똑같이 실패해 확인했다. `scripts/test.sh`는 `set -e`라 이 실패에서 멈추므로, 나머지 단계(앱 시험·gateway_delivery·buttons)는 위처럼 따로 돌렸다. 고치려면 `HEJO-TIDY.md`를 시험의 제외 목록에 넣거나 문구를 바꾸는 한 줄 변경이며, 이 작업 범위 밖이라 손대지 않았다. 판단 필요(계획 담당).

처음 환경(옛 설치 `9cbdaddabb27b1ce`)에서는 위 1건 외에 5건(yaml·team-kit lib 없음, slack 라벨)이 더 실패했으나 기준 커밋에서도 같은 5건이 실패했고 새 설치 환경에서는 모두 통과해 환경 문제였다. 그 환경에서는 시험 임시 폴더 경로가 길면 `AF_UNIX path too long`으로 문 시험이 연결에 실패해 짧은 `--basetemp`를 썼다.

## 3. REQ-HAF-07 문서

- 문서 커밋에서 개발 체크아웃(`d11795e` 시점 `docs/ARCHITECTURE.md`·`README.md`·`docs/spec/current/staff-access.md`, 계획 폴더와 바이트 동일 확인)을 복사하고 `docs/changes/HEJO-ARCH-FIT-20261128/` 전체를 실었다. `google-connections.md`는 싣지 않았다.
- **README 차이는 53행 하나뿐**이다(REQ-HAF-06 문구). 개발 체크아웃 README에도 같은 줄을 반영해야 REQ-HAF-07 AC-01이 성립한다(계획 담당 몫). 공개 쪽 새 53행:
  `… 기본 인증서 이름은 `hejo Local Development`이며 `HEJO_SIGNING_IDENTITY`로 바꾼다. 이미 쓰는 인증서가 있으면 그 이름을 `HEJO_SIGNING_IDENTITY`로 넘겨 계속 쓴다(인증서가 바뀌면 키체인 접근 허용을 다시 묻는다). 인증서가 없으면 빌드는 중단되고 찾은 이름을 오류에 보여 준다. …`

## 4. 판단·주의

1. **기록 모드 입력과 이관 직후 정리**: `BubbleReveal.update`의 "입력에 없는 글은 지운다"는 옛(레거시) 규칙은 `history == nil`일 때만 쓰인다. 배포 앱은 항상 `history` 입력이라 적재되지 않은 글의 다시 알림이 지워지지 않는다. 시험은 배포와 같은 `history` 입력으로 쓴다.
2. **허브 기기 사이 중복 알림**: 다시 알림이 울릴 때 값을 지우는 쓰기가 허브로 가기 전에 다른 기기도 같은 알림을 울릴 수 있다(항목별 최신 승리로 곧 수렴, 말풍선이 한 번 더 뜰 수 있음). 값은 잃어도 말풍선 한 번 덜 뜨는 수준이라는 design 3절 위험도 안이다.
3. **회원 상태 쓰기와 기록 문맥**: `MemberState.onChange`는 어떤 키가 바뀌어도 기록 문맥을 비운다(`ConversationModel.swift:476`). `remind:`도 같은 길이라 알림이 울릴 때 기록 문맥이 한 번 다시 만들어진다. `bell:`·`confirm:`과 같은 비용이고 `historyContext`의 키 목록에는 넣지 않았다(인계 3번 유지).
4. **키 길이**: 허브는 키 200바이트를 넘으면 요청 전체를 거절하므로 한 개의 긴 id가 큐 전체를 막지 않게 `remindKey`가 로컬에서 먼저 거절한다.
5. **저장 형식**: 다시 알림 값은 정수 초(올림)다. 옛 로컬 값의 소수는 이관 때 올림한다.
6. **HAF-01 AC-04**: `app/Sources`에서 폴더 이름 `.hermes`는 `AirportFinder.swift:14` 한 곳이다. 번들 ID `io.github.hermes-hejo.*`는 다른 문자열이라 대상이 아니다(`haf01-06.log`).
7. **[미확정 보고] 연결 이름 목록 위치**: 앱 `ConnectionsWindow.swift:516`에 이름별 아이콘 선택(`case "instagram"`)이 있다. 표시용이고 허용 목록이 아니라 바꾸지 않았다. 시험의 고정 이름은 `tests/acceptance/test_conn_manage.py`와 새 `test_connection_names.py`(회귀용 기존 이름)에만 있다.
8. **다른 에이전트와의 동시 실행**: 같은 Mac에서 다른 작업(`hejo-profile-fix-public`)이 앱 시험을 돌리고 있었다. 내 앱 시험은 격리된 임시 폴더만 쓰고 서로 간섭한 흔적은 없었다(`app-test.log` 종료 0).

## 5. 남은 일(계획 담당)

- TASK-03 검증, TASK-04 현재 명세 반영(허브 행 "다시 알림", `hejo-discord.md` 보충, 허브 명세).
- 개발 체크아웃 README 53행에 위 새 문구 반영(REQ-HAF-07 AC-01).
- `test_at_htr_02_tracked_sources` 기준선 실패 처리 결정.
- 푸시는 사용자가 승인 화면에서(에이전트는 `git push` 하지 않음). 개발 이력과 공개 이력은 별개이므로 공개 브랜치 `hejo-arch-fit-public-20261128`를 푸시대상으로 쓴다.
