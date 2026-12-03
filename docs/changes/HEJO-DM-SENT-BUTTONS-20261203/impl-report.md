# 무승인 발송 후 원글 기본 버튼 · 구현 인계

제품 커밋 `afad7f7dcbc8f789fb07a77ea1003338af7e111c`. 공개 기준과 한 줄 차이다. `gate/history_queries.py`의 `has_default_buttons`에서 원글의 현재 상태가 closed이면 기본 버튼을 합성하지 않는다. 명시 버튼·체크리스트 판정과 질문 분류는 그대로 사용한다. 문은 기존 이력 조회에서 빈 배열을 반환한다. 실시간 갱신에서도 HistoryIndex가 전후 차이를 계산하고 GateServer.project가 빈 배열을 전달한다. 앱의 ConversationModel이 이 배열을 적용한다.

## 자체 시험

모든 경로는 이 제품 작업 트리 기준이다. 가짜 직원·격리 홈을 사용했다. 다음은 제품 커밋의 검증 결과다.

| 검사 | 종료 코드 | 관측과 로컬 증거 |
|---|---:|---|
| python tests/acceptance/test_dm_sent_buttons.py -v | 0 | 5건 통과. 닫힌 원글 최초 표시·종료·재개, 실패·부분·불명 대조, 명시 버튼 보존. `.build/dsb/acceptance.log` |
| python -m pytest -q tests/acceptance/test_dm_sent_buttons.py gate/tests/test_{guide_buttons,result_done,defer_contract}.py | 0 | 총 42건 및 하위 시험 5건 통과. 버전 있는 글과 없는 글, 결과 확인·되돌리기, 회원 보류 포함. `.build/dsb/target-ref.log` |
| conversationUnitTests의 closed 명시 버튼 단언 재생 | 0 | 기존 검사에서 상태 프레임 뒤 같은 식별자의 버튼으로 클릭을 생성했다. `.build/dsb/Explicit.swift`, `.build/dsb/explicit.log` |
| bash app/scripts/build.sh | 0 | 설치된 로컬 개발 서명으로 빌드 및 서명 검증 성공. `.build/dsb/build.log` |
| python3 scripts/scan_private.py | 0 | 격리 홈에서 추적 파일 검사. `.build/dsb/check3.log` |
| python3 app/Tests/hejo_perf.py check --evidence .build/hejo-perf-evidence/dm-sent | 1 | 비교 전 Swift 컴파일 중단. AgentDeletionTests가 LocalStore.records와 append를 참조하지만 공식 check의 빌드에는 HEJO_LEGACY_REFERENCE가 없다. 해당 시험·앱 소스·하네스·동결 입력은 공개 기준과 동일하다. `.build/hejo-perf-evidence/dm-sent/compile.log` |
| 공개 기준의 기존 app-tests --hejo-perf 의미 재생 및 cmp | 0 | 보조 관측에서 동결된 expected.json과 observed.json의 58단계 전 필드 및 파일 바이트가 일치했다. `.build/dsb/perf-observation.log`, `.build/dsb/perf-observation/observed.json` |

초기 전체 시험에서는 긴 임시 소켓 경로로 문 초기화가 실패했다. 짧은 소켓 경로에서도 구형 team-kit 시험 라이브러리로 실행한 경우 50건이 실패했다. 공개 기준의 시험 인터프리터·Hermes 소스 아카이브·team-kit과 짧은 전용 임시 디렉터리를 사용한 결과를 아래에 기록한다.

- 실제 AppKit 클라이언트와 로컬 문을 연결해 같은 스레드의 가짜 미결 원글 두 건을 열었다. 첫 원글과 별도 성공 알림을 작성하고 첫 원글을 편집·종료했다. 원글의 승인 동작 4개가 0개가 되고 다른 요청의 의견 버튼은 활성 상태였다. 편집된 원문과 성공 결과도 확인했다. 빈 캐시로 새 클라이언트를 연결해 같은 조건을 다시 확인했다. 검사 종료 0. `.build/dsb/test_replay5.py`, `.build/dsb/Probe.swift`, `.build/dsb/replay5.log`.
- AppKit의 질문 행은 버튼이 없어도 레이아웃 컨테이너를 유지할 수 있다. 초기 관측은 컨테이너까지 없어져야 한다고 검사해 실패했다. 최종 관측은 실제 버튼 수·메시지 모델·표시할 본문과 다른 요청의 활성 버튼을 확인한다.
- 공개 기준 환경에서 첫 전체 시험은 마감 CLI 대용량 출력의 실패 사유 단언 1건으로 종료 1(1,259건 통과). 같은 환경에서 해당 시험군을 다시 실행해 6건 모두 통과했다. `.build/dsb/reference-env-full.log`, `.build/dsb/deadline-rerun.log`.
- 전체 명령 재실행은 마감 시험을 통과했으나 Discord 프레임 순서 단언에서 종료 1(1,259건 통과). 다른 변경을 적용하지 않고 해당 단독 시험을 다시 실행해 통과했다. 두 전체 실행의 실패 항목은 겹치지 않는다. `.build/dsb/full-rerun.log`, `.build/dsb/discord-rerun.log`. 별도로 `python -m gate.tests.gateway_delivery`를 실행해 종료 0과 격리 게이트웨이 정상 종료를 확인했다. `.build/dsb/delivery.log`.
- 후보 커밋에서도 표준 앱 시험의 컴파일 옵션인 `-D HEJO_LEGACY_REFERENCE`를 추가해 HejoPerf check를 격리 재실행했다. 기존 하네스가 새로운 증거 디렉터리에서 58단계 관측을 수행한 뒤 동결 파일과 바이트 단위로 일치해 종료 0이었다. 모든 단계·필드의 차이가 0이다. 이 옵션은 보조 시험 빌드 한 번에만 적용했다. `.build/dsb/perf_legacy_check.py`, `.build/dsb/perf-legacy.log`, `.build/hejo-perf-evidence/dm-sent-reference-mode/check/`.
- `bash app/scripts/test.sh` 별도 실행에서 conversationUnitTests가 포함된 AppKit 시험을 통과한 뒤 스크롤 시험 창 활성화 대기에서 종료 1이었다. 같은 빌드로 실패한 wait-jitter 하위 명령을 다시 실행해 종료 0이었다. `.build/dsb/swift-suite.log`, `.build/dsb/window-retry.log`. 전체 스크립트의 마지막 결과 버튼 시험도 별도로 실행해 RESULT_DONE_WIRE_PASS를 확인했다(`.build/dsb/buttons.log`).
- 창 활성화 시험 다음 줄부터 앱 스크립트의 나머지 명령을 이어 실행해 종료 0을 확인했다. 버튼 hover, 이력 기반 의견 입력, 서랍 및 disconnect-mode 루프백을 포함한다. `.build/dsb/app-remaining.sh`, `.build/dsb/app-remaining.log`.

최종 검토에서 전체 시험의 단일 실행 실패와 공식 HejoPerf 컴파일 옵션 차이를 판정하고 현재 명세를 갱신한다. 운영 릴리스·설치 및 원격 푸시는 별도 단계다.
