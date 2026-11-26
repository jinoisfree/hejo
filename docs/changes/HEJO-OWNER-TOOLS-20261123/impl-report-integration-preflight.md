# 구현 인계: 통합 릴리즈 사전 검증

1. **받은 설계**: [handoff-integration-preflight.md](handoff-integration-preflight.md). 기준은 `0bcf63535df381e491c99af9cbef41179b7cd79f`, 운영 무변경·격리 실행이다. 이번 단계는 고위험 운영 변경의 사전 증거 준비이며 운영 실행 승인을 포함하지 않는다. 목표는 통합 변경본의 원문 전체 시험 증거다.
2. **구현자 판단**: 사전 조사·결과 제출 완료, 통합 검증은 미충족이다. 시험 환경 제약이 남아 릴리즈 가능으로 판정하지 않는다. 동일 조건 전체 실행을 반복하지 않았다.
3. **변경 후 구조**: 기존 main의 공개 앱·gate 구조를 그대로 사용했다. 18의 운영 후보는 기존 네 패치로만 보존하며 이번 공개 소스에 적용하지 않았다.
4. **더한 것 / 뺀 것**: 지정 브랜치에서 `git merge --no-edit main`을 실행해 `7359e3bbb3476434c871cdf216d084ffbe36e415`로 fast-forward했다(종료 0, 충돌 없음). 별도 merge commit은 생기지 않았다. 17 병합 `49c6d18d46f7d918eb1291b08b6f60a36981598f`가 포함되며 앱은 17 최종 구현 `31b9d92ce45432902febcdc89b10d8aa09b2d873`와 동일하다. 새 실행기·진단·익명화 증거는 [logs/integration-preflight/](logs/integration-preflight/)에만 추가했다. 제품 수정·새 제품 커밋 없음.
5. **설계와 달라진 점**: `scripts/test.sh`의 세 원문 단계를 동일 인자로 각각 호출했다. 앞 단계 실패 후에도 앱 도달 여부를 기록하기 위한 실행 경계 분리이며 원문 umbrella 자체를 실행했다고 주장하지 않는다. 어느 단계에도 필터·skip·기대값 변경을 넣지 않았다. 앱 단계는 서명 확인에서 막혀 원문 전체 앱 시험 성공 증거를 얻지 못했다.
6. **임시 실행 코드**: [run-preflight.py](logs/integration-preflight/run-preflight.py)는 임시 홈·의존성·원본 키트 사본과 sandbox 사이의 실행 경계다. 제품 진입점에 추가되지 않는다. 실행 후 임시 fixture와 의존성을 삭제했으며 재현용 코드와 제출 증거만 보존했다. 개인 경로가 있는 원문 로그·실행 설정은 지정 worktree의 비추적 `.build/integration-preflight-private/`에만 둔다.
7. **변경 성격**: 승인된 main 통합과 검증 준비다. 새로운 제품 의미 변경 없음. 실행 전후 추적 파일 668개의 바이트 해시가 동일하고 Git 작업 상태는 clean이다. [test-summary.json](logs/integration-preflight/test-summary.json), [provenance.json](logs/integration-preflight/provenance.json).
8. **시험 변경**: 없음. `TestMain.swift`의 전체 호출과 `ConnectionsTests.swift`를 원문 그대로 유지했다. 기존 18 집중 suite와 mutation 시험을 반복하지 않았다. 시험 변경이 없어 새 mutation 검사도 하지 않았다.

## 실제 실행 결과

다음 세 명령은 통합 커밋 `7359e3bbb3476434c871cdf216d084ffbe36e415`와 동일한 임시 홈·의존성·sandbox에서 각각 한 번 실행했다. 실제 하위 종료 코드는 실행기가 직접 회수했다. 외부 PTY 최종 종료 상태는 별도로 회수하지 못했으며 하위 결과와 구별한다.

| 원문 단계 | 실제 종료 | 결과 / 미도달 |
|---|---:|---|
| `python -m pytest gate/tests tests/acceptance -q -o asyncio_default_fixture_loop_scope=function -p no:cacheprovider` | 1 | 427건 수집, **240 passed / 3 failed / 184 errors**, 경고 2. 184개 오류는 모두 `support.py:41`의 adapter 연결 준비 단정이다. |
| `python -m gate.tests.gateway_delivery` | 1 | 격리 gateway에서 hejo 어댑터가 시작되지 않아 마지막 `Platform.HEJO` 조회가 KeyError로 종료했다. |
| `bash app/scripts/test.sh` | 1 | 기존 개발 서명 인증서를 찾지 못해 build 진입 후 종료. Swift 컴파일·native 전체·AT-HC-27 GUI·후속 Python 앱 fixture 모두 **미도달**. 설정 메타데이터·Downloads 이름 보존 guard는 통과했다. |

[실제 명령·종료값](logs/integration-preflight/runs.json), [결과 분류](logs/integration-preflight/outcomes.json), [gate 원문 출력](logs/integration-preflight/gate-acceptance-stdout.log), [gateway stderr](logs/integration-preflight/gateway-delivery-stderr.log), [앱 stderr](logs/integration-preflight/app-full-stderr.log), [앱 stdout](logs/integration-preflight/app-full-stdout.log).

9. **검증·증거 수준**: 원문 전체 명령을 호출했으나 준비 오류가 있어 성공 증거 수준에 도달하지 않았다. gate 일부만 수준 2 실행 관측이며 앱 GUI·운영 수준 3은 미실행이다. 하위 에이전트 사용 없음. 통합 소스와 이번 제출물에 `scan_private.py`를 가짜 명부·빈 가짜 금고로 실행한 실제 결과는 [submission-check.json](logs/integration-preflight/submission-check.json)에 둔다. 운영 금고값 전체 대조를 의미하지 않는다.

### 환경 비교와 실패 처분

- 15의 보존 TASK-07b 증거는 gate 427 passed, 앱·gateway 각각 종료 0이다. 실행 환경은 이전 pytest/task 의존성 경로와 team-kit lib 경로를 포함한다. 17의 보존 환경은 `PYTHONPATH`·team-kit 경로가 없고 PyYAML이 빠졌다. 보존 gate 결과는 422 passed / 5 failed이며, 앱은 후보·기준 모두 비활성 창 상태에서 AT-HC-27이 막혔다. 이후 connections 호출 제외 실행은 원문 전체 성공으로 합산하지 않았다.
- 현재 두 런타임은 Python 3.14.7이며 모두 원본 `ko.yaml`에서 `취소`를 정상 로딩했다. 원본 카탈로그 SHA-256은 `3c568a0a1f5398ce20d896c16611e6975b0ab9a6065f09e4f314fe722e1a9eb0`이다. 과거 번역 실패의 정확한 캐시·상속 환경은 미확정이다. 가짜 번역을 추가하지 않았다.
- 이번 임시 venv에만 pytest 9.2.0, pytest-asyncio 1.5.0, PyYAML 6.0.3을 설치했다. 원본 team-kit의 추적 파일 사본 lib와 core·기존 런타임 site-packages를 읽기 경로로 제공했고 필요한 모듈과 원문 번역 준비 확인은 종료 0이다. 공유 venv에는 설치하지 않았다. [환경 비교](logs/integration-preflight/environment-comparison.json), [최종 모듈 경로](logs/integration-preflight/environment.json).
- **이번 환경 결함**: 실행기의 sandbox는 loopback TCP bind를 허용하지만 임시 fixture 안의 Unix socket bind/listen은 errno 1로 거부했다. gate의 LocalIngress와 gateway 제어 소켓은 이 경로를 사용한다. 184개 준비 오류와 두 gateway 경로 실패는 어댑터 시작 불가와 일치한다. 나머지 `test_real_gateway_progress` 실패는 원문이 명시한 `/tmp` 임시 디렉터리 생성을 sandbox가 막은 것이다. 제품 결함으로 단정하지 않는다. [capability-probe.json](logs/integration-preflight/capability-probe.json).
- **앱 실행 조건**: 읽기 전용 `security find-identity`는 현재 사용자 문맥에서 기존 개발 identity를 찾았지만 가짜 HOME에서는 찾지 못했다. CFFIXED_USER_HOME 제거만으로도 해결되지 않았다. 인증서 부재를 제품 회귀나 GUI 실패로 보고하지 않는다. 새 인증서 생성·가져오기, keychain 변경, 서명 우회는 하지 않았다. [signing-context-probe.json](logs/integration-preflight/signing-context-probe.json).
- 초기 준비 실패도 보존했다. [attempt01-environment/](logs/integration-preflight/attempt01-environment/)는 sandbox의 base Python 읽기 누락으로 준비 확인 이전 종료 1이다. [attempt02-environment/](logs/integration-preflight/attempt02-environment/)는 `/dev/null`, gateway 임시 경로, Darwin mktemp 경로 제한 때문에 시험 본문 이전에 각 명령이 막혔다. 실행기 권한만 보완한 최종 시도에서 gate 전체 수집을 실행했다. 이 최종 본문 실패 이후에는 재시도하지 않았다. 최초 제출 검사는 자체 결과 파일 생성 전 링크 검사 순서 때문에 종료 1이었다. 소스·제출물 개인값 검사는 이미 각각 0이었고 결과 파일 생성 후 제출 검사를 보완했다. [최초 제출 검사](logs/integration-preflight/submission-check-attempt01.json).

## 남은 조건과 보존 확인

10. **미검증·위험**: 정상 환경 원문 gate 전체 성공, 앱 컴파일·전체 실행·M-UC-1, 운영 적용 후 실제 기능 확인이 남는다. 후속 실행에는 (a) 임시 fixture의 Unix 소켓과 원문이 생성하는 시험용 `/tmp` 경로만 허용하는 격리 정책, (b) 가짜 업무 홈·설정 보존을 유지하며 기존 서명 identity를 사용할 수 있는 실행 문맥, (c) 원문 GUI 활성화 조건을 관측할 정상 사용자 세션이 필요하다. 이 조건이 준비된 별도 인계 전까지 같은 환경 전체 시험을 반복하지 않는다.
11. **범위 밖 부채**: 기존 원문 시험의 고정 `/tmp` 사용과 fake HOME에서의 서명 identity 가시성은 이번 실행 환경과 맞지 않았다. 제품·시험 원문은 고치지 않았다. 과거 번역 실패의 정확한 원인은 확정하지 못했다.
12. **검토 요청**: 실패를 제품 회귀로 취급하지 않고 격리 실행기의 허용 경계와 서명 문맥을 먼저 검토해 달라. 미도달 앱 시험을 통과로 합산하지 말아야 한다. 통합 릴리즈·공개 후보 생성·운영 승인 단계는 아직 진행할 수 없다.
13. **검토 대상 상태**: 지정 브랜치 `role-workflow/18-4170ef93`, HEAD `7359e3bbb3476434c871cdf216d084ffbe36e415`, clean. 로컬 main을 포함하며 17 최종 앱과 동일하다. 운영 수집 저장소는 다른 작업의 새 HEAD `cf79f4527949c88a9b74612872cf4c09a51441db`에서 clean이며 보존했다. 실제 경로는 호스트 인계 메타데이터로 전달한다.

실제 `ls-remote github refs/heads/main refs/heads/public`의 종료는 0이며 원격 main은 기존 공개 후보 `3f5cb6bd35c6f57e862d09f809f9b1e2b1dd1f9c`다. public ref 출력은 없었다. 로컬 `github/main`은 이전 tip이므로 원격 판단에 쓰지 않았다. 두 이력의 ancestor 검사는 각각 1이며, 통합 커밋의 원격 포함을 주장하지 않는다. 기존 공개 후보와 통합 앱은 **22개 파일 차이**다. 준비된 0.2.7/build 9 archive SHA-256 `2c14ae9b872ef33312a21582e0953ac11873dbf00793d7fe139f32382fe78967`은 보존 기록과 일치하고 준비물·기존 증거의 전후 해시도 같다. 이 옛 후보를 최종 통합 후보로 재사용하지 않았다. [공개 이력·원문 시험 해시](logs/integration-preflight/provenance.json), [기존 준비물 보존](logs/integration-preflight/artifact-preservation.json).

18 네 패치는 승인된 해시와 일치하고 적용 대상 11개의 수집·설치 원본도 모두 일치한다. [patch-originals.json](logs/integration-preflight/patch-originals.json). 후보 suite는 재실행하지 않았다. 운영 원본·본체·설정 변경, 재시작·sync·설치·공개 후보 생성·publish·새 커밋·푸시는 하지 않았다. 새 승인 요청용 푸시 대상 없음.
