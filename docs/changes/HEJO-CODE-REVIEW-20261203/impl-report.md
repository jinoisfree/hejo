# 공개판 전체 코드 리뷰 구현 인계

[인계서](handoff.md) 기준 연합개발, 위험도 일반. 공개 기준은 `7794445ab14976d2630d49a6033ea4b080978ee2`이며 브랜치는 `hejo-code-review-20261203`이다. 제품·시험 변경의 마지막 커밋은 `ef095a1072c0e0c3a90403c8f8cfdb0a74bcfebd`다. 공개 원격 대상은 github/main이다.

## TASK-CR-01 범위와 판단

[경로별 조사표](review-scope.tsv)는 기준 아카이브의 파일, 선언·계약 키, 정적 파일명 언급·빌드 입력과 Python import 소비자를 기록한다. 파일명 언급은 호출의 단서다. 아래 판단에는 실제 진입점·등록 계약도 사용했다. 아카이브 순회 결과를 기준 Git 트리와 양방향 비교한 결과 누락·초과·중복 모두 0건이었다. 과거 작업 문서와 증거는 소비 경로를 찾는 데만 사용했다.

|범위|경로 수|진입점·소비자와 처리|
|---|---:|---|
|app|277|AppMain 및 Sources 전체가 AppKit 실행 파일에 링크된다. IconMain은 빌드 중 별도 실행되며 Pet·안내 HTML·plist는 번들 복사 대상이다. Swift 시험은 TestMain, Python 루프백 대역은 app/scripts/test.sh 및 개별 성능 도구에서 실행한다. MemberState.sync는 첫 fetch 및 큐 반복, flush는 비어 있지 않은 큐와 선택적 fetch를 전제로 하므로 보존했다. UpdateUserDriver의 feedURLString은 Sparkle 위임 호출이다.|
|gate|114|plugin.yaml의 platform과 register가 Discord 처리기와 hejo 어댑터 팩토리를 등록한다. 기본 문은 리스너·기록장을 열고 보조 문은 전달자로 연결된다. command의 pipe_data_received와 connection_lost는 asyncio가 호출한다. pytest conftest와 시험 모듈이 노출하는 fixture는 함수 인수명으로 탐색되므로 유지했다.|
|hub|6|python -m hub → Hub.start → 서버·회원 저장소. gate/auth와 hub/store의 JSON 읽기는 서로 독립 배포되는 두 저장소에서 사용한다. 통합하면 문만 설치한 환경에 허브 의존성이 생긴다.|
|install|10|설치·제거·재설치 진입점, 관리 도구와 배포 명령을 대조했다. 소유권의 원본은 영수증이다. 문 설정을 쓰는 호출과 예외 후 영수증 복원은 유지했다.|
|scripts 및 githooks|7 + 1|test.sh가 pytest, 실제 gateway_delivery, 앱 시험을 연결한다. build_info는 앱 빌드에서, scan_private는 pre-commit에서도 호출한다. hermes_compare와 audit는 호환성 조사 명령의 입력이다.|
|tests|63|수락 문서와 pytest·공유 대역을 대조했다. 설치 실패·이전 영수증·소유자 변경·반복 제거 사례가 test_install에 있다. fixture 재노출과 수락 단언을 보존했다.|
|schemas 및 config|8 + 1|wire와 HTTP·방 요청 버전별 규격은 프레임 검증 및 기존 클라이언트 계약이다. files·pictures 문서는 메타데이터 및 조회 계약이다. 공개 OAuth 설정은 앱 빌드가 읽는다.|

기준본 Python AST의 읽기 없는 import와 같은 본문 후보는 `.build/review/audit.log`에 있다. 서로 다른 대역이 캡처하는 소켓·서비스·상위 메서드가 다른 경우(예: test_room_request_flow의 두 alternative) 각각의 주입 지점을 보존했다. Swift private 함수 단일 출현은 소스·시험 전체의 이름을 센 뒤 파일 내 가시성과 호출을 확인했다.

## TASK-CR-02 정리 diff

`git diff 7794445 ef095a1 -- app gate install`에서 실제 변경을 볼 수 있다.

- gate/room_request_service의 asyncio와 gate/server의 os는 모듈 안에서 읽지 않았고 선언 밖 한정 참조·재노출·플러그인 메타데이터 소비가 없었다. install/hejo-install의 remove_home_channels에서는 write_config 반환값 대입만 제거했다. 실패하면 applied로 되돌린 뒤 영수증을 저장하고, 성공하면 removed를 기록한다.
- gate/files의 디렉터리 동기화 구현을 기존 journal.fsync_directory에 연결했다. FileStore.fsync_dir의 정적 호출과 인스턴스별 대역 교체를 유지했다. stage·승격·롤백·정리의 일곱 호출 위치와 순서는 그대로다. journal의 하위 import에서 files로 되돌아가는 경로가 없고 두 모듈은 같은 문에 배포된다.
- 계획 후보 밖에서 앱·문 시험 파일 13개의 미사용 표준 라이브러리 import 18개를 제거했다. 대상별 위치는 `git show 5ff7616`에 있다. fixture 등록, 단언, 하위 프로세스 명령은 보존했다.
- CardDoneTests의 private 전역 함수 loseWriteCompletion과 전용 ObjectiveC import를 제거했다. 호출과 등록이 없어 가짜 게이트나 실제 URLSession에 설치되지 않던 코드였다. 실행되는 cardDoneTests와 오류 단언은 그대로다.
- gate/tests/test_files_sync.py에서 실제 임시 디렉터리 fd와 대상 inode를 대조한다. 정상 fsync와 주입한 OSError 양쪽에서 fd 폐쇄를 확인하고 예외 객체 동일성도 검사한다. 복제한 변경본에서 finally의 close만 제거하자 두 사례가 모두 실패했다. 변이는 시험 사본에만 적용했다.

## TASK-CR-03 검증

로그 경로는 격리 작업본 기준 `.build/review/` 아래다. Python 3.14.7 시험 환경, 운영 기준과 동일한 Hermes 소스 아카이브, 가짜 명부, 임시 HERMES_HOME, 짧은 임시 소켓 경로를 사용했다. 앱 빌드는 설치된 로컬 개발 서명과 지문 검증된 Sparkle 아카이브를 사용했다. 제품 설치와 운영 적용은 범위 밖이다.

|명령|변경본|종료|관측·로그|
|---|---|---:|---|
|python3 .build/review/audit.py|7794445|0|487개 집합 대조, audit.log|
|python3 .build/review/consumers.py|7794445|0|제출한 TSV와 Git 트리의 양방향 대조, consumers.log|
|python3 -m pytest -q scripts/test_hermes_compare.py|ef095a1|0|6건과 하위 단언 11건, tool-tests.log|
|python3 -m pytest -q tests/acceptance/test_install.py gate/tests/test_room_request_service.py gate/tests/test_boundaries.py gate/tests/test_files_sync.py|7794445 + 새 시험 / 3965145|0 / 0|각 101건, before.log / after.log|
|python3 -m pytest -q gate/tests/test_files_sync.py|ef095a1의 close 누락 변이 사본|1|의도한 실패 2건, mutant.log|
|python3 -m gate.tests.gateway_delivery|5ff7616|0|AT99_OFFICIAL_DELIVERY_PASS 및 격리 게이트웨이 종료, delivery.log|
|HEJO_SKIP_GOOGLE_SECRET=1 bash app/scripts/build.sh|3965145와 동일한 앱 제품 소스|0|서명 검증 및 BUILD_OK, build.log|
|paseo plugin ls|호스트 조회|0|role-workflow running / enabled yes, plugin.log|

환경 진단 시 일반 Hermes venv에 pytest가 없어 종료 1(base.log), 기본 임시 경로에서 기준판 문 연결 실패로 종료 1(baseline.log)이었다. 시험 venv와 짧은 basetemp로 정리 전후를 같은 조건에서 재검증했다. 중간 전체 시험은 시험 import 정리 반영을 위해 중단했다(full.log, 종료 2). 해당 중간 결과는 합격 근거에서 제외했다.

빌드에 남은 기존 경고 중 HejoButton.draw의 counting 대입은 isCounting을 통해 주입된 remaining 클로저를 호출한다. 해당 호출 횟수를 바꾸는 정리는 보류했다. Swift 동시성 경고도 이번 변경 대상 밖이다. 운영 소유자 자료·실제 서비스 연결·앱 설치는 시험하지 않았다.

### 최종 자체 시험 결과

- `bash scripts/test.sh` 종료 0. Python 1,255건과 하위 단언 62건, 공식 게이트웨이, 서명한 앱과 AppKit·루프백 시험, 마지막 버튼 전달까지 실행했다. 로그는 `.build/review/final-full.log`다. 시작 시점은 5ff7616이며 유일한 후속 소스 변경인 CardDoneTests 정리는 해당 Swift 시험의 컴파일 전에 반영했다. 검증한 최종 제품·시험 트리는 ef095a1이다.
- 가짜 명부의 임시 홈에서 `python3 scripts/scan_private.py`와 `git diff --check 7794445`를 전체 제출 파일에 실행했다. 두 명령 모두 종료 0이며 로그는 각각 `.build/review/scan-final.log`, `.build/review/diff-final.log`다.
- 구현자 판단은 TASK-CR-01~03 구현 및 자체 시험 완료다. 수락 절차의 대역 통합(수준 2)과 격리된 실제 게이트웨이·AppKit·디렉터리 fd 실행(수준 3)을 확인했다. 검토 시 공개판 기준 diff와 fsync 변이 실패, 소유자 변경 보존 시험, 전체 시험 종료 코드를 대조한다. 원격 반영은 별도 승인 대기다.
