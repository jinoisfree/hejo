# HEJO-TIDY 설계

- 판: 2판(R1-01~04 반영) · 상태: 초안 · 명세: [spec.md](spec.md) 2판

## 1. 칸 배치

| 요구 | 소유 칸 | 공식 원본 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| REQ-TIDY-01 | 공개 저장소 이력 | `github/main` | 구현 담당(통합), 사용자(푸시 승인) | — |
| REQ-TIDY-02 | 관제 화면(hejo 앱) `app/` | 앱 코드. 저장 자료 없음 | 앱(실행 시) | 앱은 갱신 때 교체. 이 칸의 수명 규칙을 이전판 사본에도 적용한다 |
| REQ-TIDY-03 | 작업 규칙 | `AGENTS.md` | 계획 담당(개발), 구현 담당(공개 이식) | 영구 |
| REQ-TIDY-04 | 수락 시험 | `gate/tests/history_transport_app.py` + `app/Tests/HistoryAlertSeenHarness.swift` | 구현 담당 | 영구 |
| REQ-TIDY-05 | 탑승교(문) | `gate/history_queries.py` 요약(계산만) | 개발 | 갱신 때 교체 |
| REQ-TIDY-06 | 정비 격납고 | `install/hejo-ship` | 구현 담당(준비), 사용자(게시) | — |
| REQ-TIDY-07 | 각 칸 원래 자리 | 각 파일 | 구현 담당 | — |

새 칸, 새 저장 위치, 새 설정 키는 없다. ARCHITECTURE 관제 화면 행의 수명 칸에 "같은 번들 ID의 더 낮은 판 사본은 앱이 실행 때 휴지통으로 옮김"을 덧붙인다. 현재 명세 반영 때 한다.

## 2. 결정

- **D-01 통합 순서.**
  - 새 공개 worktree를 `github/main` tip에서 만든다.
  - `a6d5e9a`(DISCORD-SECTIONS)를 먼저 합친다. 원격 대비 차이가 작고 verdict 6차로 확정된 후보다. 그다음 `1ca2cbb`(TELEGRAM-REMOVE)를 합친다.
  - 충돌 규칙:
    - `gate/server.py`·`TestMain.swift`: 두 쪽 추가를 모두 유지한다. 텔레그램 관련 줄만 빠진다.
    - `test_slack_move_gate.py` AT-SM-02 해시: 최종 합친 규격의 sha256으로 갱신한다.
    - 규격 `schemas/hejo-wire-v1.json`: 병합별 첫 부모 비교 두 번과 최종 합성 비교 한 번으로 확인한다(spec REQ-TIDY-01 AC-01a, R1-02).
      - 병합 1은 T0 대비 추가만 있어야 한다.
      - 병합 2는 M1에서 텔레그램만 빠져야 한다. AT-HTR-04의 "원격 tip"은 여기서 M1이다.
      - 최종은 T0 + `discord_layout` − 텔레그램이어야 한다.
      - 최종 트리에서는 AT-HTR-04 상시 검사(텔레그램 부재)와 AT-DK-22 6판 구조 검사(a)(b)(c)를 그대로 돌린다.
  - rebase·force는 쓰지 않는다. 두 브랜치 이력은 merge로 보존한다.
- **D-02 정리 시점과 위치.**
  - 앱 시작 직후 한 번, 메인 스레드를 막지 않는 곳에서 돈다. Sparkle 설치 뒤 재실행도 앱 시작이라 같은 경로를 탄다.
  - 설치 위치 판정은 기존 `LoginLaunch.isInstalled`와 같은 기준(두 응용 프로그램 폴더 최상위)을 쓴다. 같은 판정을 두 곳에 복사하지 않는다(공유 또는 재사용).
  - 휴지통 이동은 `FileManager.trashItem`이나 그와 같은 복구 가능한 API로 한다. 영구 삭제는 쓰지 않는다.
  - 시험을 위해 폴더 목록, 자기 정보, 실행 중 번들 목록, 휴지통 처리기를 주입할 수 있게 한다. 이름과 모양은 구현 자유다.
  - 폴더 목록에는 `/Applications`와 `~/Applications`를 모두 넣고, 각각 독립적으로 처리한다(R1-03).
  - 처리 결과는 통합 로그 `Logger(subsystem: 번들 ID, category: "stale-copies")`에 사본마다 한 줄 남긴다. 저장 파일·새 설정은 만들지 않는다.
    - 소비자: M-01 실물 확인과 사용자 문의 진단. `log show --predicate 'subsystem == "io.github.hermes-hejo.hejo" AND category == "stale-copies"'`로 본다.
    - 근거: 에이전트 셸에서는 `~/.Trash`를 읽을 수 없다(TCC, 2026-11-26 확인). 그래서 휴지통 도착 증거는 `trashItem`이 돌려준 결과 경로를 로그에 남기는 것으로 한다.
- **D-03 `get-hejo`는 정리 코드를 갖지 않는다.**
  - 이미 설치 뒤 `open /Applications/hejo.app`을 하므로 앱의 정리가 돈다. 같은 판정을 셸에 복제하면 두 원본이 생긴다(덧대기).
  - 사용자가 고른 "설치 스크립트도"는 이 경로로 충족한다. 수락 시험 AT-TIDY-09가 `get-hejo`의 실행 줄이 남아 있는지 지킨다.
- **D-04 판 비교.**
  - `CFBundleVersion` 정수 비교만 쓴다. 공개 릴리스는 매번 올리는 정수다. 실측: 0.2.7=9, 0.2.8=10.
  - 같은 번호의 개발 빌드는 남긴다. 그 경우는 REQ-TIDY-03 절차로 막는다.
- **D-05 V-4.** `history_queries.py` 176줄 근처에서 이어 붙일 때 멘션 줄의 앞뒤 공백을 뺀 값을 쓴다. 판정 규칙과 300 글자 묶음은 그대로 둔다.
- **D-06 V-3.** 기존 `history_transport_app.py` `test_alert_seen`·`HistoryAlertSeenHarness`에 말풍선·섬 클릭 시나리오를 추가한다. 공개 worktree의 `.build/alert-seen/bubble-probe/`에 있는 보조 시험이 출발점이다. 기대값은 AT-AS-01과 같다.
- **D-08 릴리스(R1-04).** HEJO-RELEASE-20261125 인계 v1·v2와 같은 절차를 쓴다.
  1. 버전 커밋 R(Info.plist 두 값 + `test_ship.py` 버전 단언).
  2. `refs/heads/public` 갱신.
  3. 깨끗한 트리에서 빌드.
  4. `hejo-ship prepare`. 산출물은 zip과 `prepared.json`뿐이다. 서명 검증은 `prepare` 안의 `sign_update --verify`가 한다.
  5. appcast는 사용자의 `hejo-ship publish`가 만든다. 그래서 게시 뒤 관측(spec REQ-TIDY-06 AC-03)으로 분리한다.
- **D-07 코드 정리는 2단계.**
  - 감사 범위는 추적 파일 기준이다(spec REQ-TIDY-07, R1-01). `git ls-files`로 대상 목록을 만들고, 제외한 경로와 이유를 감사 문서 첫 표에 둔다.
  - TASK-05에서 감사 목록만 만든다(코드 변경 없음). 계획 담당이 승인한 뒤 TASK-06에서 지운다.
  - 정리는 REQ-TIDY-01·02·04·05가 반영된 공개 커밋 위에서 한다. 앞 작업과 같은 파일이 겹치지 않게 하기 위해서다.

## 3. 대안

| 대안 | 판정 | 이유 |
|---|---|---|
| 정리를 Sparkle 델리게이트(설치 직후)에서만 실행 | 기각 | `get-hejo`·수동 설치 경로를 놓친다. 앱 시작이 모든 경로를 덮는다 |
| `get-hejo`에 셸 정리 추가 | 기각 | D-03. 판정 원본이 둘이 된다 |
| 이름 패턴(`hejo*.app`)으로 정리 | 기각 | 사용자가 이름을 바꾼 사본을 놓치고, 같은 이름의 다른 앱을 잘못 지울 수 있다. 번들 ID가 정확한 기준이다 |
| 코드 정리를 한 번에 진행 | 기각 | 근거 없는 삭제 위험. 감사 → 승인 → 삭제로 나눈다 |

## 4. 기존 경로 판정

| 경로 | 판정 | 내용 |
|---|---|---|
| 공개 브랜치 `hejo-smooth2-public-20261125`(`f80736c`) | 제거(작업 대상 아님) | 이미 반영됐다(spec 1절). 브랜치 삭제는 사용자 결정이라 손대지 않는다 |
| `get-hejo` 설치 흐름 | 유지 | 끝의 `open`이 정리 경로를 탄다 |
| `LoginLaunch.isInstalled` | 유지·재사용 | 설치 위치 판정의 단일 원본 |
| 수동 설치 백업 습관 | 교체 | REQ-TIDY-03 |

## 5. 실패와 복구

- 정리에서 실패한 사본은 남는다. 다음 실행 때 다시 시도한다.
- 잘못 옮겨졌으면 휴지통에서 되돌린다. 앱 코드 롤백은 이전 릴리스 재설치다.
- 통합 실패(AC-04)는 푸시 전에 멈춘다. 원격에 쓰는 일이 없다.

## 6. 위험도

- **일반.** 여러 모듈, 공개 푸시, 사용자 Mac의 파일 이동이 있다.
- 공통 4절의 "데이터 삭제·비가역"에는 해당하지 않는다. 판단 근거:
  - 이동 대상이 같은 번들 ID의 더 낮은 판 앱 번들로 좁게 정해져 있다.
  - 휴지통으로 옮길 뿐이라 복구할 수 있다.
  - 사용자 자료(`~/Library/Application Support/hejo`)는 건드리지 않는다.
- 필요한 증거 수준:
  - REQ-TIDY-02: 2(대역)와 4(실물 M-01).
  - REQ-TIDY-01·04·05·07: 2.
