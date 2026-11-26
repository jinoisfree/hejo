# 구현 인계: 통합 검증 실행 조건 보완

1. **받은 설계**: [handoff-integration-environment.md](handoff-integration-environment.md). 기준 HEAD `7359e3bbb3476434c871cdf216d084ffbe36e415`. 운영 데이터 격리·실제 서명·원문 보존을 먼저 확인하고, 조건을 만족한 단계만 한 번 실행한다. 보안 경계에 관한 사전 검증이며 운영 적용 승인은 포함하지 않는다.
2. **판단 상태**: 조건부 중단·결과 제출. 실제 서명 문맥 분리는 확인했으나 운영 쓰기 차단 probe의 판정이 미충족이다. **원문 gate/acceptance·gateway_delivery·앱 시험은 모두 미실행**이다. 실패 probe 후 같은 조건으로 반복하지 않았다.
3. **변경 후 구조**: 임시 실행기에서만 정확한 fixture Unix 소켓·시험 임시 경로의 허용을 추가했다. 서명 도구의 사용자 문맥은 도구 실행 시에만 기존 문맥으로 바꾸고, 앱/fixture의 HOME·HERMES_HOME은 가짜 홈으로 유지하도록 구성했다. 제품 구조 변경 없음.
4. **추가·삭제**: [logs/integration-environment/](logs/integration-environment/)의 실행기·작은 probe·증거와 이 보고서만 추가했다. 기존 승인 후보·제품·시험 원문을 수정하거나 삭제하지 않았다. merge·새 커밋 없음.
5. **설계 차이**: 운영 쓰기 거부 조건의 측정에 부족함이 생겨 본문 시험 전에 중단했다. 성공으로 간주하거나 기대값을 완화하지 않았다. 서명 probe의 성공은 앱 전체 실행 성공이 아니다.
6. **실행 경계와 임시 코드**: [run-environment.py](logs/integration-environment/run-environment.py)는 격리 환경과 실제 서명 도구 사이의 경계다. 생성한 `security` 어댑터는 원문의 `find-identity -v -p codesigning` 호출만 허용하고 실제 `/usr/bin/security`를 실행한다. `codesign`은 인자를 그대로 실제 `/usr/bin/codesign`에 전달한다. 두 도구의 HOME만 기존 사용자 문맥으로 바꾸고 CFFIXED_USER_HOME을 해제한다. 새 인증서·keychain 변경·서명 우회·가짜 성공 없음. 임시 venv·도구 어댑터·바이너리·홈은 정리했고 재현용 실행기·익명화 로그만 남겼다.
7. **변경 성격**: 제품 의미 변경 없음. 추적 파일 668개 해시 불변, 이전 수락 증거 64개 해시 불변이다. [outcomes.json](logs/integration-environment/outcomes.json).
8. **시험 변경**: 없음. 필터·skip·xfail·기대값 완화·가짜 번역 없음. 과거 후보 집중 suite와 mutation 시험을 반복하지 않았다. 이번 작은 probe는 실제 OS 파일·소켓 정책 및 실제 서명 도구를 확인하는 실행 환경 검사다.

## 실제 결과와 중단 지점

| 단계 | 실제 하위 종료 | 관측 |
|---|---:|---|
| 임시 venv / 시험 의존성 준비 | 0 / 0 | 임시 환경에만 설치. 공유 Hermes 환경 변경 없음. |
| capabilities | **1** | fixture Unix lifecycle 및 네 시험 전용 임시 경로 검사를 지난 후, 운영 경로의 `file-write-data` 정책 조회 단정에서 중단. |
| 원본 모듈·번역 준비 | 0 | 필요한 모듈과 원본 한국어 번역 확인. |
| 기존 identity 조회 | 0 | 실제 security 호출에서 기존 개발 identity 확인. |
| 작은 Mach-O 컴파일 / 실제 서명 / 검증 / 서명 상세 | **0 / 0 / 0 / 0** | 실제 codesign, 기존 Authority 확인, ad-hoc 서명 아님. |
| fake HOME 경계 및 canary 보존 | 0 | 부모/fixture의 가짜 HOME 유지. 가짜 CLI 설정·Downloads canary 바이트 보존. |
| 원문 gate/acceptance / gateway_delivery / 앱 | **미실행** | 필수 격리 probe를 수락할 수 없어 진입하지 않음. GUI도 미실행. |
| 외부 실행기 | **1** | 외부 실행기 자체 종료를 별도로 회수. 출력 유실·시간 초과 없음. |

[각 하위 명령·종료값](logs/integration-environment/runs.json), [외부 실행기 종료](logs/integration-environment/outer-exit.json), [준비 상태](logs/integration-environment/readiness.json), [실제 서명 상세](logs/integration-environment/signing-details-stderr.log), [실패 trace](logs/integration-environment/capabilities-stderr.log).

[확인] Unix 허용 범위는 fixture 하위와 원문에서 쓰는 `hejo-progress-`, `hejo-telegram-`, `hejo-gateway-`, `hsmcron-` 임시 디렉터리 접두어로 한정했다. 일반 운영 홈 쓰기나 외부 네트워크를 허용하지 않았다. 정책·원시 개인 경로는 지정 worktree의 비추적 `.build/integration-environment-private/`에만 둔다.

[확인] 운영 쓰기 probe는 실제 파일에 쓰지 않고, 존재하지 않는 운영 경로에 대해 `sandbox_check`를 질의한다. `file-write-create`의 거부 단정을 지난 뒤 `file-write-data`가 예상한 양수를 반환하지 않아 중단했다. **정확한 반환 정수는 출력되지 않아 미확인**이다. 실제 운영 파일을 열거나 쓰지 않았다. 이 관측만으로 운영 쓰기가 실제 허용됐다고도, 안전하게 차단됐다고도 판정하지 않는다. 제품 결함으로 분류하지 않는다. [probe 처분](logs/integration-environment/probe-disposition.json), [실행한 probe 원문](logs/integration-environment/environment-capabilities.py).

[미실행] 외부 연결 거부 probe는 위 단정 뒤에 있어 도달하지 못했다. 본문 시험의 필수 거부 조건이 아직 완성되지 않았으므로 추가 실행하지 않았다.

[확인] 최초 정책 컴파일에서 Seatbelt가 문자 클래스 끝의 하이픈 구문을 거부했다(하위 65, 외부 1). 제품 시험 전에 발견한 실행기 오류이며 기존 결과를 [attempt01-policy/](logs/integration-environment/attempt01-policy/)에 보존했다. 임시 이름의 실제 소문자·숫자·밑줄 문자 집합으로 문법을 바로잡은 뒤 최종 작은 probe를 실행했다. 최종 capabilities 실패 이후에는 재실행하지 않았다.

9. **증거 수준**: 작은 실제 Mach-O 서명 및 검증은 실제 도구 실행 관측이다. 제품 빌드 성공·앱/GUI 실제 실행·운영 기능 수준 3/4를 뜻하지 않는다. 가짜 업무 홈 경계·소켓 검사는 격리 환경 관측이며 운영 격리의 충분조건은 미충족이다. 하위 에이전트 사용 없음. 개인값 검사는 가짜 명부·빈 가짜 금고로 이번 제출물을 검사하며, 이전 동일 통합 소스의 검사 통과 증거를 재사용한다. 실제 운영 금고값 전체 대조는 하지 않았다. [제출 검사](logs/integration-environment/submission-check.json).
10. **남은 최소 조건**: 존재하지 않는 경로에 대한 비양수 조회 결과의 의미와 판정 방법을 먼저 검토해야 한다. 실제 운영 파일을 건드리지 않고, 별도 보호 canary에 대한 실제 쓰기 거부 및 운영 경로 규칙 적용을 신뢰할 수 있게 입증하는 측정이 필요하다. 그 후 외부 네트워크 거부를 확인해야 한다. 모든 필수 probe가 통과한 실행 문맥에서만 원문 시험을 인계할 수 있다. 실제 GUI 활성화 조건은 여전히 미확인이다.
11. **범위 밖 부채**: 새로운 제품 결함은 확인하지 않았다. 이번 중단은 실행기 거부 조건 측정의 불충분이며 제품·시험 원문 수정으로 우회하지 않았다.
12. **검토 요청**: 서명 문맥 분리의 실제 도구·인자·결과와, 존재하지 않는 운영 대상의 `file-write-data` 조회를 충분한 거부 증거로 삼을 수 없는 한계를 검토해 달라. probe 실패 후 미실행한 원문 시험을 통과나 실패로 합산하지 않는다. 제품·운영 변경 승인을 이번 결과에서 추정하지 않는다.
13. **검토 대상**: 브랜치 `role-workflow/18-4170ef93`, HEAD `7359e3bbb3476434c871cdf216d084ffbe36e415`. 운영 수집 저장소 HEAD는 `cf79f4527949c88a9b74612872cf4c09a51441db`이며 다른 작업 변경을 보존했다. 실제 경로는 호스트 메타데이터에 둔다. [provenance.json](logs/integration-environment/provenance.json)의 merge 기록은 이전 단계의 이력이며 이번 단계에 merge를 실행하지 않았다.

[확인] 네 패치와 수집·설치 원본 11개 해시는 승인 기록과 모두 일치한다. [patch-originals.json](logs/integration-environment/patch-originals.json). 기존 공개 archive와 준비물의 해시는 이전 기록과 일치한다. [existing-artifacts.json](logs/integration-environment/existing-artifacts.json). 최종 Git·임시 환경 정리와 이전 증거 보존 결과는 [final-state.json](logs/integration-environment/final-state.json)에 기록한다.

운영 원본·본체·설정 변경, 재시작·sync·설치·버전/public 생성·publish·커밋·푸시 없음. 새 푸시 대상 없음.
