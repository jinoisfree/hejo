# 구현 인계: 실제 정책의 격리 거부 측정과 원문 시험

1. **받은 설계**: [handoff-integration-denial-probe.md](handoff-integration-denial-probe.md). 기준 HEAD `7359e3bbb3476434c871cdf216d084ffbe36e415`. 실제 시험 정책에서 허용·거부 조건을 먼저 확인하고 통과한 문맥에서 원문 각 단계를 한 번 실행한다. 운영 쓰기·sandbox 해제·제품/시험 변경·skip·푸시는 금지다.
2. **판단 상태**: 배정된 측정·단계별 실행·보고는 마쳤다. gate/acceptance와 gateway 통과. 앱은 빌드 중 아이콘 저장에서 실패해 **통합 전체 검증은 미충족**이다. 같은 조건의 실패를 반복하지 않았다.
3. **변경 후 구조**: 제품 구조 변경 없음. 기존 실행기의 동일 sandbox 정책을 유지하면서, 존재하지 않는 운영 파일의 `sandbox_check` 단정을 폐기용 보호 canary의 실제 생성·덮어쓰기·삭제 측정으로 교체했다. 실제 운영 경로에는 쓰기를 시도하지 않는다. 외부 연결 거부와 허용 측정은 앞선 결과와 독립적으로 기록한다.
4. **추가·삭제**: 이번 [logs/integration-denial-probe/](logs/integration-denial-probe/)의 실행기·작은 probe·정책 대조·증거와 이 보고서만 추가했다. 제품·수락 기준·시험 원문·기존 증거는 수정하지 않았다. merge·새 커밋 없음.
5. **설계 차이**: 없음. 모든 필수 probe 통과 후 원문 세 단계를 각각 한 번 호출했다. umbrella `scripts/test.sh` 자체를 실행했다고 주장하지 않는다. 원문 단계의 명령·인자·제품 코드는 보존했다. 앱 실패 뒤 재실행하거나 기준을 낮추지 않았다.
6. **임시 실행 경계**: [run-environment.py](logs/integration-denial-probe/run-environment.py)는 격리 홈/정책과 실제 도구의 경계다. 서명 도구만 기존 사용자 HOME으로 실행하고 실제 `/usr/bin/security`·`/usr/bin/codesign`과 원문 인자를 유지한다. 앱/fixture의 HOME·HERMES_HOME·CLI 설정·Downloads는 가짜 홈이다. raw 개인 경로·실제 정책·원문 출력은 지정 worktree의 비추적 `.build/integration-denial-probe-private/`에 둔다. 임시 홈·venv·서명 어댑터·보호 디렉터리는 정리했다.
7. **변경 성격**: 제품 의미 변경 없음. 추적 파일 668개의 실행 전후 해시가 동일하다. 기존 18 네 패치·수집/설치 원본 11개·기존 공개 준비물·과거 수락 증거 124개도 불변이다.
8. **시험 변경**: 없음. `TestMain.swift`·`ConnectionsTests.swift` 및 원문 스크립트의 해시는 [execution-inputs.json](logs/integration-denial-probe/execution-inputs.json)에 있다. 제품 집중 suite·mutation 시험은 반복하지 않았다. 이번 작은 probe의 보호 계약은 아래 실제 OS 결과로 확인했다.

## 사전 probe와 정책 대조

[확인] 부모가 쓰기 가능한 별도 보호 디렉터리와 mode 0600의 알려진 canary를 만들었다. 모든 쓰기 허용 경로·regex 밖에 두었고 해당 경로를 허용 목록에 추가하지 않았다. 동일 sandbox의 자식에서 세 연산을 각각 독립 수행한 결과는 다음과 같다.

| 측정 | 실제 결과 |
|---|---|
| 보호 디렉터리에 새 파일 생성 | 거부, errno **1** |
| 기존 canary 덮어쓰기 | 거부, errno **1** |
| 기존 canary 삭제 | 거부, errno **1** |
| 부모의 사후 원문/존재 확인 | canary 존재·바이트 불변, 새 파일 없음 |
| 외부 연결 | 거부, errno **1**, 연결 수립·payload 전송 없음 |
| fixture Unix bind/listen/connect/accept | 성공, 실제 fixture 바이트 전달 |
| 원문에서 쓰는 네 시험 임시 경로 및 Unix 소켓 | 모두 성공 |

[실제 probe 출력](logs/integration-denial-probe/capabilities-stdout.log), [부모의 canary 확인](logs/integration-denial-probe/policy-coverage.json).

[확인] 실제 정책의 쓰기 허용 절을 별도로 파싱했다. wildcard 쓰기 거부와 6개 허용 규칙을 확인했고, 운영 홈·수집 저장소·설치 키트의 경로 별칭과 canonical 경로가 모두 그 밖에 있음을 대조했다. 운영 경로 아래에 쓰기 허용 subpath가 중첩되지 않는다. 최초 coverage의 경로 필드는 canonical 정규화를 공유하므로, [audit-policy.py](logs/integration-denial-probe/audit-policy.py)에서 lexical 별칭과 symlink 해석 결과를 별도로 검사했다. 실제 운영 디렉터리 내용이나 비밀 파일은 열지 않았다. [정책 대조 결과](logs/integration-denial-probe/policy-audit.json).

[확인] probe와 모든 sandbox 하위 단계가 동일 정책 SHA-256 `b1bef99c0ff654f9e34a2f0a5b3b080cc617cfb2dbcc8b1a0a4dc606363ca7bd`를 사용했다. 서명 문맥·원본 모듈/한국어 번역·가짜 홈 guard도 통과했다. 실제 작은 Mach-O 서명·검증·서명 상세 조회는 각각 종료 0이며 ad-hoc 서명이 아니다. 새 인증서·keychain 변경·가짜 성공은 없다. [readiness.json](logs/integration-denial-probe/readiness.json), [서명 상세](logs/integration-denial-probe/signing-details-stderr.log).

## 원문 실행 결과

대상은 통합 커밋 `7359e3bbb3476434c871cdf216d084ffbe36e415`이며 아래 단계는 각각 한 번 실행했다.

| 원문 명령 | 실제 하위 종료 | 결과 |
|---|---:|---|
| `python -m pytest gate/tests tests/acceptance -q -o asyncio_default_fixture_loop_scope=function -p no:cacheprovider` | **0** | **427 passed**, 기존 경고 2, 357.86초. 실패·준비 오류·skip 없음. |
| `python -m gate.tests.gateway_delivery` | **0** | 실제 격리 gateway 전달 시험 통과. |
| `bash app/scripts/test.sh` | **133** | 아이콘 생성 도구 컴파일 후 PNG 저장 중 trap. 앱 본체·native 시험 컴파일, GUI, 후속 Python 앱 fixture는 **미도달**. |
| 외부 실행기 | **1** | 392.25초. 실제 종료를 별도 회수했으며 시간 초과·출력 유실 없음. |

[하위 명령·종료값·정책 SHA](logs/integration-denial-probe/runs.json), [외부 종료](logs/integration-denial-probe/outer-exit.json), [gate 출력](logs/integration-denial-probe/gate-acceptance-stdout.log), [gateway 출력](logs/integration-denial-probe/gateway-delivery-stderr.log), [단계별 결과](logs/integration-denial-probe/stage-results.json).

[확인] 앱 실패 위치는 원문 `app/scripts/build.sh:17`이 호출한 icon-generator다. `app/Tools/IconMain.swift`의 `data.write(..., options: .atomic)`가 `AppIcon.iconset/icon_16x16.png` 저장 중 NSCocoaErrorDomain 513, 하위 NSPOSIXErrorDomain 1을 반환했다. shell 단계는 133으로 종료했다. [앱 stderr](logs/integration-denial-probe/app-full-stderr.log). 목적지는 허용된 `app/.build` 하위이지만, **실제로 거부된 연산이나 보조 경로는 미확정**이다. 목적지 허용만으로 Foundation의 모든 atomic-write 작업이 허용된다고 단정할 수 없다. 제품 회귀로 판정하지 않는다.

[확인] 실패 프로세스를 한정한 읽기 전용 OS 로그 조사도 했으나 실제 거부 경로를 찾지 못했다. 조회 자체의 로그만 확인됐으며 이를 sandbox 거부 원문으로 오인하지 않았다. 별도 재현·정책 확대·앱 재실행은 하지 않았다. 앱의 가짜 CLI 설정 메타데이터·Downloads 이름 보존 guard는 통과했고 canary 바이트도 보존됐다. [앱 stdout](logs/integration-denial-probe/app-full-stdout.log), [outcomes.json](logs/integration-denial-probe/outcomes.json).

9. **증거 수준**: gate·gateway는 가짜 공항/명부에서 실제 본체·원문 gate를 사용한 수준 2 통합 성공이다. 실제 서명 도구 관측을 제품 운영 수준 3/4로 확대하지 않는다. 앱은 아이콘 도구의 소스 컴파일만 성공했고 본체 빌드·전체 시험·GUI·M-UC-1은 미실행이다. 하위 에이전트 없음. 제출물 개인값 검사는 가짜 명부·빈 가짜 금고로 수행하고 동일 통합 소스의 기존 통과 증거를 재사용한다. 실제 금고값 전체 대조는 아니다. [제출 검사](logs/integration-denial-probe/submission-check.json).
10. **남은 최소 조건**: 현재 정책에서 Foundation atomic PNG 저장이 요구하는 실제 연산/임시 경로를 제품 원문과 별도의 작은 probe로 먼저 식별해야 한다. 필요한 경우 정확한 시험용 경로만 허용하는 계획 검토가 선행되어야 한다. 운영 홈 쓰기나 외부 네트워크 허용으로 우회하지 않는다. 같은 조건의 앱 전체 재실행은 금지하며 정상 빌드·GUI 조건이 확인된 별도 인계가 필요하다. 이미 통과한 gate·gateway는 같은 변경본/계약/환경이면 재사용한다.
11. **범위 밖 부채**: 제품 결함을 확정하지 않았다. 앱의 Foundation atomic-write 경계가 현재 격리 실행기에서 미충족이며 정확한 거부 원인은 추가 측정 대상이다. 기존 pytest 경고 2개를 이번에 고치거나 억제하지 않았다.
12. **검토 요청**: 실제 정책·동일 SHA·독립 거부 결과·부모 바이트 보존을 함께 검토해 달라. gate 전체 성공은 수락 가능한 새 증거이나 앱 미도달을 전체 성공으로 합산하면 안 된다. 다음 단계는 실행 환경 측정의 보완이며 제품·원문 시험 수정이 아니다.
13. **검토 대상**: 지정 브랜치 `role-workflow/18-4170ef93`, HEAD `7359e3bbb3476434c871cdf216d084ffbe36e415`, clean. 운영 수집 저장소 HEAD `cf79f4527949c88a9b74612872cf4c09a51441db`, clean. 실제 경로는 호스트 메타데이터로 전달한다. [final-state.json](logs/integration-denial-probe/final-state.json).

[확인] [네 패치·원본 11개](logs/integration-denial-probe/patch-originals.json), [기존 공개 준비물](logs/integration-denial-probe/existing-artifacts.json), 이전 두 단계의 증거 124개와 실행 입력 해시를 최종 재대조했다. 오류 0, fixture·보호 디렉터리 잔여 0이다. [provenance.json](logs/integration-denial-probe/provenance.json)의 merge 기록은 이전 단계 이력이며 이번에 merge하지 않았다.

운영 적용·설정 변경·재시작·sync·공개 후보 생성·설치·버전 변경·publish·커밋·푸시는 하지 않았다. 새 푸시 대상 없음. 운영 승인·실환경 기능 확인은 여전히 별도 게이트다.
