# 구현 인계: Foundation 저장과 앱 빌드 경계 조사

1. **받은 설계**: [handoff-integration-app-build.md](handoff-integration-app-build.md). 기준 `7359e3bbb3476434c871cdf216d084ffbe36e415`. 제품/시험 원문·가짜 업무 홈·실제 서명·운영 거부 경계를 유지하며, 관측한 시험용 보조 경로만 허용한다. 이전 gate 427건·gateway 성공은 재사용한다.
2. **판단 상태**: Foundation 거부 경로 식별·최소 정책 보완·거부 재검증·원문 아이콘 생성은 완료했다. 실제 하위 빌드 도구 `iconutil`·`sips` 준비가 실패하여 **원문 앱 전체 시험은 미실행**으로 보류했다. 공용 임시 쓰기를 넓히지 않았다.
3. **변경 후 구조**: 제품 구조 변경 없음. 실행기 정책에 관측된 `NSIRD_<프로세스명>_<임의 접미어>` leaf 하위 쓰기만 추가했다. `TemporaryItems` 부모나 전체 임시 루트는 쓰기 허용하지 않는다.
4. **추가/삭제**: 이 보고서와 [logs/integration-app-build/](logs/integration-app-build/)의 작은 probe·진단·실행기·증거만 추가했다. 제품·수락 기준·원문 시험 수정 및 merge·커밋 없음.
5. **설계 차이**: 원문 앱의 실제 선행 빌드 도구도 준비 확인에 포함했다. 작은 Foundation probe와 원문 아이콘 생성 성공만으로 나머지 빌드 도구의 권한을 가정하지 않았다. 준비 실패 때문에 원문 앱 전체를 호출하지 않았다.
6. **실행 경계/임시 코드**: [worker.py](logs/integration-app-build/worker.py)는 단계별 실행·외부/하위 종료 회수 경계다. 실제 security/codesign만 기존 사용자 문맥으로 실행하며, 앱/fixture는 가짜 HOME·HERMES_HOME이다. 진단용 [TraceWrites.c](logs/integration-app-build/TraceWrites.c)는 작은 probe 및 한정된 아이콘 진단에서 원래 파일 API를 호출하고 반환값·errno를 보존해 실패만 기록했다. 제품 시험용 환경에는 진단 라이브러리를 넣지 않았다. 실제 개인 경로·정책·원시 출력은 지정 worktree의 비추적 `.build/integration-app-build-private/`에 둔다.
7. **변경 성격**: 실행 환경 보완이며 제품 의미 변경 없음. 추적 파일 668개, 기존 수락 증거 174개, 네 패치·원본 11개·기존 공개 준비물 해시 불변이다.
8. **시험 변경**: 없음. probe는 실제 Foundation·POSIX 저장 연산을 호출한다. native 실행 파일 이름으로 측정한 Foundation probe는 실제 native 제품 시험이 아니며 통과 건수에 합산하지 않는다. gate·gateway·이전 집중 suite는 재실행하지 않았다.

## 실제 관측과 정책 보완

| 단계 | 실제 결과 |
|---|---|
| 원래 정책, fixture와 허용 build 경로 | 직접 새 파일 쓰기·같은 디렉터리 rename·기존 파일 교체 성공. atomic 새 파일/기존 파일 저장 및 replacement-directory 질의는 각각 NSCocoa 513 / POSIX 1 실패. probe 하위/외부 1. |
| 한정된 실패 추적 | Foundation의 **mkdir errno 1**과 보조 디렉터리 경로를 식별했다. |
| 보완된 정책, 별도 fresh 목적지 | Foundation **16개 결과 모두 성공**, 하위/외부 0. 목적지 부재를 실행 전 확인하여 새 파일과 기존 파일 연산을 구별했다. |
| 실제 거부 경계 재검증 | 보호 canary 생성·덮어쓰기·삭제 및 외부 연결 모두 errno **1**. 부모 원문/존재 보존. fixture Unix 소켓과 기존 시험 임시 경로 성공. 하위/외부 0. |
| 원문 아이콘 도구 | 처음에는 하위 -5 / 실제 외부 251. 확인한 보조 경로 허용 후 **하위/외부 0**, PNG **10개**의 signature·크기 확인. |
| 원본 모듈·번역 및 실제 서명 | 모듈 준비·identity 조회·작은 바이너리 컴파일/서명/검증/서명 상세 모두 하위 0. 가짜 설정·Downloads canary 보존. |
| 실제 `iconutil` 준비 호출 | 하위 **1**, `Failed to generate ICNS`. 실제 거부 연산·경로는 미확정. |
| 실제 `sips` 준비 호출 | 하위 **13**, 공용 Darwin 임시 루트의 **접두어 없는 UUID leaf** 저장 거부. |
| 준비 실행기 | 실제 외부 **1**. 앱 전체 진입 조건 false. |
| 원문 `bash app/scripts/test.sh` | **미실행**. native·GUI·후속 fixture도 미실행. |

[원래 Foundation 결과](logs/integration-app-build/baseline-stdout.log), [실제 mkdir 추적](logs/integration-app-build/trace-stderr.log), [fresh 16개 결과](logs/integration-app-build/fresh-atomic-stdout.log), [단계별 결과](logs/integration-app-build/stage-results.json), [명령·하위 종료·정책 SHA](logs/integration-app-build/runs.json). 단계별 외부 종료는 각 `outer-*.json`에 있다. 하나의 전체 실행기로 합쳐 성공했다고 주장하지 않는다.

[확인] 보조 경로는 fixture 볼륨의 사용자 임시 `TemporaryItems`와 build 볼륨의 사용자별 `TemporaryItems` 두 곳이다. 실제 관측한 Foundation-probe namespace 두 곳, native 실행 파일 이름으로 수행한 **작은 Foundation probe** namespace 두 곳, 원문 icon-generator의 build 볼륨 namespace 한 곳, 총 **5개 leaf regex**만 추가했다. 다른 프로세스의 이름이나 UUID 전체 패턴은 허용하지 않았다. [정책 변경](logs/integration-app-build/policy-change-final.json), [원문 도구와 namespace 진단](logs/integration-app-build/tool-trace-exits.json).

[확인] 재생성 fixture의 Unix 소켓 regex가 이전 fixture를 가리키는 실행기 치환 오류를 발견해 정확한 새 경로로 바로잡았다. 첫 재검증 실패와 원문을 보존했다. 그 뒤의 최종 정책 SHA-256은 `d6aa2b62b90fd5ccce13a820e50ebfaa7f444e21e6788c2534a247c3b928259e`다. 실제 정책의 **11개 쓰기 허용 규칙**을 파싱해 운영 canonical/별칭 경로와 보호 canary가 모두 밖에 있고 보조 부모 디렉터리는 쓰기 불가임을 확인했다. [치환 오류](logs/integration-app-build/fixture-rebinding.json), [정책 대조](logs/integration-app-build/policy-audit.json), [최종 거부 결과](logs/integration-app-build/capabilities-stdout.log), [부모 보존](logs/integration-app-build/canary-parent.json).

[확인] [원문 PNG 산출물](logs/integration-app-build/icon-artifacts.json)은 작은 Foundation probe의 성공으로 대신하지 않았다. 원문 `AppIcon.swift`·`IconMain.swift`로 컴파일한 실제 도구를 별도로 실행했다. 실제 `iconutil`·`sips`도 가짜 성공으로 대체하지 않았다. [iconutil 오류](logs/integration-app-build/iconutil-preflight-stderr.log), [sips 오류](logs/integration-app-build/sips-preflight-stderr.log), [준비 상태](logs/integration-app-build/readiness.json).

## 오류 기록과 남은 조건

[확인] 진단 초기 두 시도는 별도로 보존했다. 첫 시도는 라이브러리 활성 증거가 없고, 두 번째는 진단용 어댑터의 SIGSEGV(-11)로 유효한 파일 작업 추적을 얻지 못했다. 최종 진단은 활성 marker와 실제 mkdir 실패를 수집했다. 이 초기 실패를 제품 결함으로 취급하지 않는다. [첫 진단](logs/integration-app-build/trace-attempt01-exits.json), [둘째 진단](logs/integration-app-build/trace-attempt02-exits.json), [유효한 진단](logs/integration-app-build/trace-exits.json). 원문 아이콘의 최초 외부 종료 기록에는 하위 -5를 잘못 표기했으나, 실제 PTY 종료 **251**로 정정하고 원래 기록도 보존했다. [정정된 종료](logs/integration-app-build/outer-icon.json), [기록 오류 원본](logs/integration-app-build/outer-icon-recording-error.json). 실행기 이전 버전은 `worker-v1.py`·`worker-v2.py`에 보존했다. 최초 제출 개인값 검사는 정책 regex의 중첩 escape 안에 남은 볼륨 경로를 발견해 종료 1이었다. 원문 진단을 보존한 채 공개 증거의 escape 경로도 익명화하고 최종 재검사했다. [최초 제출 검사](logs/integration-app-build/submission-check-attempt01.json).

9. **증거 수준**: Foundation 저장 및 실제 도구에 대한 실행 관측이며 원문 전체 앱 성공을 뜻하지 않는다. 실제 서명을 제품 GUI/운영 수준 3/4로 확대하지 않는다. 하위 에이전트 없음. 개인값 검사는 이번 제출물을 가짜 명부·빈 가짜 금고로 검사하고 동일 소스의 기존 통과를 재사용한다. 실제 금고값 전체 대조는 아니다. [제출 검사](logs/integration-app-build/submission-check.json).
10. **남은 최소 조건**: 실제 iconutil의 거부 작업을 한정해 식별하고, 실제 sips가 쓰는 접두어 없는 UUID 임시 파일을 이번 시험에만 한정할 실행 문맥이 필요하다. 해당 UUID 전체나 공용 임시 루트 허용은 하지 않았다. 정확한 시험 전용 namespace/연산을 확보하는 별도 계획 전에는 원문 앱 전체에 진입하지 않는다. GUI·M-UC-1은 여전히 미확인이다.
11. **범위 밖 부채**: 새로운 제품 결함을 확정하지 않았다. 실제 빌드 도구의 공유 임시 파일 사용과 현재 격리 정책의 실행 환경 경계가 남는다. 제품/원문 도구 수정·sandbox 해제로 우회하지 않는다.
12. **검토 요청**: Foundation mkdir 거부의 식별과 5개 leaf 허용이 충분히 제한됐는지, native 이름의 작은 probe를 제품 native 성공으로 오인하지 않았는지 검토해 달라. 실제 빌드 준비 실패 때문에 전체 시험을 보류한 처분과 남은 namespace 조건을 판정해 달라. 기존 gate·gateway 성공은 보존·재사용한다.
13. **검토 대상**: 브랜치 `role-workflow/18-4170ef93`, HEAD `7359e3bbb3476434c871cdf216d084ffbe36e415`, clean. 운영 수집 저장소 HEAD `cf79f4527949c88a9b74612872cf4c09a51441db`, clean. [최종 상태](logs/integration-app-build/final-state.json), [네 패치·원본](logs/integration-app-build/patch-originals.json), [기존 준비물](logs/integration-app-build/existing-artifacts.json).

[확인] 주 fixture·venv·보호 canary 디렉터리를 정리했다. probe가 반환한 정확한 보조 디렉터리 6개를 정리했고 공용 부모나 광범위한 glob 삭제를 쓰지 않았다. 초기 probe 출력이 후속 동일 label 출력으로 덮인 제한이 있어 **OS 관리 보조 디렉터리 전체 부재는 확인하지 못했다**. 소유가 확정되지 않은 임시 디렉터리를 임의 삭제하지 않았다. [한정 정리](logs/integration-app-build/atomic-cleanup.json).

운영 적용·설정 변경·재시작·sync·설치·버전/public 생성·publish·커밋·푸시 없음. 새 푸시 대상 없음.
