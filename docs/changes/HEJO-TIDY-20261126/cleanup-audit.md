# TASK-05 공개판 코드 정리 감사

기준은 공개 커밋 `878ce94fe228d274e6a33248e4e7d4a4d8e804d6`이다. 아래 권고는 TASK-06 승인용이다. 삭제할 시험 노드는 0개다.

## 범위

| 추적 경로 | 파일 수 | 검토 내용 또는 제외 이유 |
|---|---:|---|
| app/Sources | 110 | 앱 선언·호출·AppKit 위임·조건부 빌드 |
| app/Tests | 109 | 최상위 102, 성능 fixture 4, 재연결 fixture 3. 시험 등록·선택 인자·캡처 |
| app/Resources | 7 | Info.plist, 연결 안내, Pet 자료 5개. 이미지 4개는 경로·빌드 소비만 검사 |
| app/Tools · app/scripts | 1 + 5 | 도구 진입점과 소스·자원 빌드 인자 |
| gate/ 바로 아래 · gate/tests | 26 + 31 | 문 등록·이력·어댑터, pytest fixture와 별도 실행 하네스 |
| hub | 6 | 서버·저장소 호출과 모듈 진입점 |
| install · scripts | 10 + 4 | 확장자 없는 Python 실행기도 포함. 셸 호출, 설치·빌드·시험·검사 |
| schemas | 5 | 규격 정의·참조 및 앱/문/시험의 직접 선택 |
| tests/acceptance | 45 | 명세와 시험 기대값, 기존 기능 제거 검증 |
| githooks · config | 1 + 1 | pre-commit의 scan_private 실행, 앱 빌드의 Google 설정 읽기 |
| **감사 범위** | **361** | 개별 경로는 증거의 `scope.txt` |
| docs/ | 426 | 지시에서 제외한 설계·작업 문서 |
| evidence/ | 162 | 지시에서 제외한 기존 증거 |
| README.md · AGENTS.md · CLAUDE.md | 3 | 제외한 루트 안내·작업 지침 |
| LICENSE · .gitignore | 2 | 제외한 루트 라이선스·무시 목록 |
| **전체** | **954** | **954 − (426 + 162 + 3 + 2) = 361** |

공개 worktree의 `.build/tidy/task05/`에 재현 스크립트와 출력을 두었다. `inventory.py`는 `git ls-files -z`의 경계를 보존하고 경로별 개수를 검산한다. Swift 선언 단어와 Python AST를 색인하고, `imports.py`는 모듈 안에서 읽히지 않는 import 이름을 찾는다. `control.py`는 Python 문장 목록에서 무조건 종료 직후의 문장과 규격 내부 참조를 조사한다. 단순 상수 조건 및 이 종료 패턴에서는 삭제할 죽은 분기가 나오지 않았다. 수명·외부 호출에 의존하는 분기의 도달 가능성은 이 검색으로 확정할 수 없다.

아래에서 **W(이름)**은 기준 트리 전체의 `git grep -n -w 이름`이다. CU-01~05는 정의만 검색됐고 정의 밖 결과는 각각 0건이다(`word-hits.txt`). 해당 선언은 순수 Swift 메서드로, selector·override·프로토콜 요구·Codable 저장 필드·Info.plist 키에 해당하지 않는다. 문자열 호출과 TestMain 등록도 대조했다. 반면 `menuNeedsUpdate` 같은 AppKit 위임, Hermes의 `register(ctx)`, 이름으로 주입하는 pytest fixture는 호출 수로 미사용 판정을 내리지 않았다. 셸·빌드 인자, Python getattr/등록, JSON 정의의 동적 선택 지점은 `dynamic.txt`에 있다.

## 후보

| ID | 칸 | 경로:줄 | 분류 | 검색 근거와 동적 참조 | 지웠을 때 영향 | 함께 지울 시험 노드 | 권고 |
|---|---|---|---|---|---|---|---|
| CU-01 | 관제 화면(hejo 앱) | `app/Sources/BubbleOpacity.swift:22` | 미사용 | W(worstContrast) 1. 값 타입의 정적 계산 함수. 표시 alpha는 같은 파일 15행에서 별도 계산 | 대비 계산 보조 함수와 전용 주석만 제거. 불투명도 범위·표시는 유지 | 없음 | 삭제 |
| CU-02 | 관제 화면(hejo 앱) | `app/Sources/ConversationModel.swift:708` | 미사용 | W(togglePin) 1. 메뉴는 ConversationView.swift 352~353행의 클로저에서 `pin(_:slot:)`을 호출 | 빈 슬롯을 직접 찾던 이전 메서드만 제거. pin 키·고정 메뉴는 유지 | 없음 | 삭제 |
| CU-03 | 관제 화면(hejo 앱) | `app/Sources/ConversationView.swift:400` | 미사용 | W(deleteSectionPicture) 1. private async 메서드. 섹션 삭제 메뉴는 같은 파일 392행에서 deleteSection을 호출 | 사용되지 않는 사진 단독 삭제 메서드만 제거. 섹션 삭제·사진 선택 경로 보존 | 없음 | 삭제 |
| CU-04 | 관제 화면(hejo 앱) | `app/Sources/ConversationView.swift:1126`, 1127 | 미사용 시험 보조 | W(smoothClearBodies), W(smoothHighlight) 각 1. PERF 빌드 내 선언. TestMain과 추적 시험에 호출 없음. 인접 smoothCopyInputs와 smoothPostPieces는 시험에서 호출 | 두 메서드만 제거. 캐시·강조 표시·기존 성능 시험 유지 | 없음 | 삭제 |
| CU-05 | 관제 화면(hejo 앱) | `app/Sources/ScreenFocus.swift:9` | 미사용 | W(fromOutput) 1. Codable 타입의 정적 메서드. ComputerUseActivity.swift 26행은 observation(from:)의 세 상태를 직접 분기 | 사용되지 않는 optional 변환만 제거. 관측 판정·직렬화 필드 유지 | 없음 | 삭제 |
| CU-06 | 공항 시설 · 탑승교(hejo 문) | `gate/connection_manager.py:2`, 7 · `gate/connections.py:5`, 9 · `gate/connection_runtime.py:3` · `gate/server.py:7` · `gate/adapter.py:22` | 미사용 import 이름 | `python3 imports.py`에서 차례로 asyncio·re, os·quote, timezone, os, thinking의 모듈 내 AST 읽기 0. 단어 검색은 `import-words.txt`. 모듈 한정 접근·from-import 소비, 대상 모듈의 globals/locals·재수출 목록과 플러그인 등록을 확인했다. 등록 대상은 어댑터·팩토리 | 지목한 바인딩만 제거. 같은 줄 datetime·conversation_lines 등과 실제 함수 원본 보존. 비공개 외부 코드가 우연히 이 이름을 import하는지는 확인 범위 밖 | 없음 | 삭제 |
| CU-07 | 공항 시설 · 탑승교(hejo 문) | `gate/context.py:16`, `gate/history_queries.py:17` | 중복 | 첫 줄에 동일 문자 집합·공백·말줄임 규칙을 적용해 bool 반환. 내부 개행을 분리하므로 fullmatch와 양끝 고정 검색 결과가 같다. `python3 thinking.py` 2,304개 입력에서 차이 0. server.py 316행이 history_queries의 이름을 import하고 discord.py는 context에서 가져옴 | context.thinking을 원본으로 사용하고 history_queries의 같은 import 이름을 보존. 요약·전송·Discord 판정 유지 | 없음 | 통합 |
| CU-08 | 관제 화면(hejo 앱) 시험 | `app/Tests/TypingTests.swift:41`, `app/Tests/IslandTests.swift:169` | 중복 | `python3 swift-dupes.py`에서 함수 본문 일치. 같은 UI·펫 레이아웃 순서, 같은 bounds를 PNG로 캐시해 작업 디렉터리의 .build/이름에 기록. 호출은 각 시험의 로컬 capture | app/Tests의 공용 시험 보조 위치(TestMain.swift의 check 옆)에 한 구현. 대상 뷰·파일명을 인자로 넘기고 기존 호출 시점·PNG 이름 보존 | 없음 | 통합 |
| CU-09 | 공항 시설 · 탑승교 / 허브(hejo 서버) | `gate/auth.py:46`, `hub/store.py:64` | 중복 | `inventory.py` AST 본문 일치. 두 read 모두 self.path/name에서 JSON을 읽고 FileNotFoundError에만 default 반환. self.path와 호출 저장소는 다르다 | 한 칸에서 다른 칸의 구현을 import하면 독립 배포 결합이 생긴다. 각 저장소 안의 read를 해당 칸 원본으로 유지 | 없음 | 유지 |
| CU-10 | 공항 시설 · 안내판(통신 규격) | `schemas/hejo-wire-v1.json:1215` | 조사 과제 | W(hookMetadata) 정의 1, 추적 트리 내 외부 참조 0. 규격은 이름으로도 선택된다(gate/server.py 33·35행 등). 공개 규격의 외부 독자는 확인 불가 | 삭제하면 공개 정의와 AT-SM-02 해시가 변한다. 소비자 계약부터 조사. 수락 기대값 변경은 **기획 승인 필요** | 없음 | 조사 |
| CU-11 | 관제 화면(hejo 앱) | `app/Sources/ConversationModel.swift:719`, `app/scripts/test.sh:14`, `app/Tests/HistoryTransport.sh:12` | 레거시 참조 빌드 | HEJO_LEGACY_REFERENCE를 시험 빌드에서 실제로 정의하고 --legacy 인자도 처리. 출시 빌드에서 보이지 않는 분기의 소비자가 확인됨 | 삭제하면 비교 빌드의 과거 동작을 재현할 수 없음 | 없음 | 유지 |
| CU-12 | 공항 시설 · 탑승교(hejo 문) | `gate/adapter.py:955`, 964 | 제거된 기능과 유사한 표기 | Slack 이름은 t()에 넘기는 번역 키다. clarify·confirm 버튼의 native_metadata가 소비한다. gate 등록은 gate/__init__.py 29~32행 | 키를 없애면 현재 버튼 문구가 바뀐다 | 없음 | 유지 |
| CU-13 | 공항 시설 · 탑승교(hejo 문) 수락 시험 | `tests/acceptance/test_telegram_remove.py:28`, 49 | 제거된 기능의 검증 흔적 | pytest가 test 함수를 수집. 문자열로 플랫폼 팩토리 부재를 조회하고 추적 파일 잔재를 검사 | 삭제하면 제거된 기능 재도입을 탐지하지 못한다. 수락 시험 기대값은 **기획 승인 필요** | 없음 | 유지 |

## TASK-06 갈래 제안

| 갈래 | 승인 요청 범위 | 예상 순감소 | 검토할 계약 |
|---|---|---:|---|
| 관제 화면 제품 | CU-01~05 | 약 24줄 | 정의만 삭제. 메뉴 고정·사진·불투명도·화면 관측과 성능 빌드 보존 |
| 관제 화면 시험 | CU-08 | 약 5~6줄 | 두 캡처 본문을 하나로. 기존 시험 이름·PNG 경로와 생성 시점 보존 |
| 공항 시설 · 탑승교 | CU-06·07 | 약 7~9줄 | import 정리와 thinking 통합을 함께 진행. 디스코드·이력·전송 시험 유지 |
| 안내판·허브·정비 격납고 및 수락 시험 | CU-09~13 유지 또는 조사 | 0줄 | 공개 규격·설치·훅·릴리스·수락 시험 기대값 그대로 유지 |

줄 수는 빈 줄과 헬퍼 서명 배치에 따라 달라진다. 승인 목록을 고정한 뒤 AT-TIDY-16에서 전체 시험 노드·결과와 규격 JSON을 비교한다. 단어 검색과 AST 비교는 추적 소스 수준 증거다. 런타임 코드 커버리지나 외부 소비자 조사까지 수행한 결과로 해석하지 않는다.
