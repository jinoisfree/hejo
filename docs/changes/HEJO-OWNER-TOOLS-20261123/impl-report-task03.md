# TASK-03 구현 인계 — 기존 Notion 연결의 설정 접근 후보

1. **받은 설계**: [handoff-task03.md](handoff-task03.md). hejo 기준 `0bcf63535df381e491c99af9cbef41179b7cd79f`, team-kit 원본 저장소 기준 `b32048c813aefa72be778eaa7dca51815a9de429`. 고위험 변경의 임시 후보·자체 시험만 허용되며 필요한 증거는 수준 2다. 기존 TASK-02 후보와 과거 증거는 보존했다.
2. **구현자 판단**: 요청한 격리 후보와 자체 시험을 마쳐 검토에 제출한다. 실제 제품 적용·전체 작업 완료 판정은 아니다.
3. **변경 후 구조**: 기존 catalog가 설치 의존성의 원본이다. discovery와 실제 `app_connect.run`이 같은 catalog 판정을 소비하고, discovery의 설정 목록이 변경하지 않은 관제 문서·행동·CLI·설정 흐름으로 이어진다. 금고·명부·범위 검사·도구 장착 구조는 그대로다.
4. **더한 것/뺀 것**: 제품 후보 4개 파일만 변경했다. [패치](patches/task03-teamkit.patch), [파일별 원본/후보 해시](logs/task03/candidate-hashes.json)를 제출한다. hejo/gate 및 네이티브 제품 패치는 필요하지 않았다.
5. **설계 차이**: 없음. handoff의 선택지에 따라 기존 catalog에 필드 하나를 추가했다. 테스트 실행 환경 보완과 기존 네이티브 모델의 격리 시험을 아래에 기록했다.
6. **형태와 수명**: `catalog.remote_app`은 등록된 capability에서 부재 앱 표현을 만드는 책임을 맡는다. 기존 연결 여부는 각 소비자가 기존 registry로 별도 확인한다. 후보 생성기·실행기·HTTP/명부/금고/설치 fixture는 검토용 증거이며 제품에 넣지 않는다. 실행 때 만든 소스·홈·DB·mutant·네이티브 바이너리는 제거했다.
7. **변경 성격**: 의미 변경. 기존에는 설치 앱 탐색에 없으면 설정이 생략되고 실제 진입도 `APP_MISSING`이었다. 후보는 이미 연결된 Notion API 경로에서 설치 정보와 설정 접근을 분리한다. 선택값 없음은 선택 필요로 표시한다. 알 수 없는 앱·미연결 원격 앱·설치 필수 앱의 부재 거부는 유지한다.

## 메타데이터와 실제 소비자

`route='tool'`만으로 원격성을 정할 수 없다. 같은 route에 로컬 Mail/Notes/Synology 기능도 있고, `app_setup.Adapters`는 각 서비스의 로컬 실행·동기화·API 경로를 분기한다. 따라서 `app_catalog.json`의 **Notion 한 항목**에 `local_install_required: false`를 선언했다. 필드 생략은 `catalog.remote_app`에서 설치 필수로 해석한다. 다른 서비스 허용 목록을 추가하지 않았다.

| 파일 | 책임과 변화 |
|---|---|
| `lib/hermes_packs/mac_apps/app_catalog.json` | 기존 Notion API capability에 설치 비필수 의미를 한 번 선언 |
| `lib/hermes_packs/mac_apps/catalog.py` | 등록 여부와 설치 의존성의 공통 판정. 미등록/필드 생략 항목은 반환하지 않음 |
| `lib/hermes_packs/mac_apps/discovery.py` | 기존 프로필의 grant 중 미발견 앱만 판정. 대상 원격 연결에는 같은 프로필의 기존 저장값으로 settings와 진행 정보를 생성. `app_missing` 정보는 유지 |
| `lib/hermes_facility/app_connect.py` | 기존 grant가 있는 미발견 앱만 같은 catalog 판정으로 진입. `settings_for`는 빈 `notion_pages`에 “쓸 곳 / 선택 필요”를 추가. 다른 scope의 표시 동작은 변경하지 않음 |

실제 호출 경로는 `discovery.installed_apps → Connections.document → Connections.perform/execute → connections.build_parser/run_command → app_connect.run → 실제 app_setup.Adapters.credentials/scopes → 실제 Notion api.request`다. 금고/명부는 가짜 파일, 설치 탐색은 대역, 최종 HTTP opener는 가짜다. discovery·관제 문서·설정 상태 함수 전체를 성공값으로 대체하지 않았다. 관제와 CLI 사이의 프로세스 경계만 인프로세스 연결하여 실제 CLI parser/dispatcher를 실행했다.

## 시험과 실행 결과

8. **추가 시험**: [settings-harness.py](logs/task03/settings-harness.py)는 두 가짜 직원 × 범위 있음/없음 × 설치 있음/없음의 8개 조합을 독립 기대값으로 검사한다. 다른 직원의 범위는 현재 직원의 빈 범위에서도 남겨 두어 혼입을 검출한다. 같은 프로필의 선택 ID 유지, 빈 선택의 자동 선택 없음, 실제 관제 행동에서 범위 단계 도달, 금고·명부·config·가짜 자격 파일의 바이트 불변을 assert한다. 빈 범위 도구는 `APP_SCOPE_REQUIRED`, 읽기 0회다.

알 수 없는 연결, 미연결 Notion, 미설치 Notes·Synology는 `APP_MISSING`과 무변경을 assert한다. 미설치 원격 연결의 미완료 진행 기록이 그대로 표시되는지도 검사했다. 기존 T04b 결함 관측은 이번 목표 시험으로 재사용하지 않았다.

9. **실행 검증**: 모두 작업 worktree 아래 임시 사본에서 수행했다. 아래의 경로 표기는 로컬 입력 자리표시자이며, 실행기에서 runtime/core/source/worktree/logs 인자를 받는다. 재실행 방법은 [candidate-launch.py](logs/task03/candidate-launch.py), 패치 검사는 [verify-artifacts.py](logs/task03/verify-artifacts.py)에 있다.

| 명령/검사 | 실제 결과 | 증거 |
|---|---|---|
| `python3 candidate-launch.py <runtime> <core> <source-kit> <worktree> <logs> candidate` | 외부/하위 종료 0, PASS 14 = T04c 13 + 격리 차단 probe 1 | [candidate-run.json](logs/task03/candidate-run.json), [stdout](logs/task03/candidate-stdout.jsonl) |
| 같은 실행기 `combined` | 종료 0, PASS 41. TASK-02를 적용한 사본에서 T01/T02·T03a/b·T04a·T05 및 T04c 실행. FAIL/ERROR/NOT_RUN 0 | [combined-run.json](logs/task03/combined-run.json), [stdout](logs/task03/combined-stdout.jsonl), [시험 diff](logs/task03/harness.diff) |
| 같은 실행기 `regressions <pytest-library>` | 종료 0, 기존 catalog/app_connect/discovery/registry 시험 **57 passed**, skip/xfail 없음 | [regressions-run.json](logs/task03/regressions-run.json), [stdout](logs/task03/regressions-stdout.jsonl), [실행된 선택 목록](logs/task03/regressions-runner.py) |
| 같은 실행기 `mutation-dependency` | 종료 1, PASS 12 / 의도한 FAIL 2. 설치 필수 판정을 없애자 미설치 Notes·Synology 거부 단정이 실패 | [run](logs/task03/mutation-dependency-run.json), [stdout](logs/task03/mutation-dependency-stdout.jsonl), [변이 diff](logs/task03/mutation-dependency.diff) |
| 같은 실행기 `mutation-profile` | 종료 1, PASS 10 / 의도한 FAIL 4. discovery 조회 프로필을 고정하자 두 번째 직원의 범위 유무×설치 유무 네 단정이 실패 | [run](logs/task03/mutation-profile-run.json), [stdout](logs/task03/mutation-profile-stdout.jsonl), [변이 diff](logs/task03/mutation-profile.diff) |
| `sandbox-exec … xcrun swiftc …`; 격리 네이티브 모델 실행 | 컴파일 0, 실행 0, **8개 통과**. 설정 단계 payload·선택 복원·취소 후 무전송 검사. 저장 파일 81개의 바이트 불변 | [native-run.json](logs/task03/native-run.json), [stdout](logs/task03/native-stdout.log), [시험](logs/task03/native-test.swift), [실행기](logs/task03/native-launch.py) |
| `patch -p1 --dry-run`; `patch -p1`; compile/JSON parse | TASK-03 단독 및 TASK-02 후 적용 각각 종료 0, 4개 후보 해시 일치, Python 3개 compile 및 catalog JSON parse 성공 | [patch-check.json](logs/task03/patch-check.json) |
| `airport-check --snapshot <fixture> --fast` | 종료 0. boundary 55, 문서/칸 표 오류 0, 원본 대비 신규 boundary 0. 기준선 수정 없음 | [stdout](logs/task03/airport-check-stdout.log), [범위/결과](logs/task03/patch-check.json) |
| Git 상태·HEAD·585개 원본 파일 snapshot 및 core 해시 | 종료 0, 두 저장소 깨끗함, 기준 HEAD 유지, 원본과 시험 snapshot 일치, fixture 잔여 0 | [integrity.json](logs/task03/integrity.json) |

TASK-02 회귀 226개와 별도 경계 8개의 기존 증거는 보존했다. 이번 변경이 건드리지 않는 전체 226개를 중복 실행하지 않았으며, 결합 시험에서 요청받은 T01/T02·T03a/b·T04a·T05 경로를 다시 실행했다. 새 시험·패치·보고서의 개인값 패턴/링크/이전 증거 해시 대조 결과는 [evidence-check.json](logs/task03/evidence-check.json)에 있다. 실제 금고값 전체 대조는 하지 않았다. 최초 증거 검사는 아직 생성 전인 자체 결과 파일 링크 한 건으로 종료 1이었다. 결과 파일을 만든 뒤 재검사했으며 [최초 기록](logs/task03/initial-evidence-check.json)을 보존했다.

### 격리와 네이티브 취소의 확인 범위

Python 하위 프로세스는 깨끗한 환경·임시 HOME/HERMES_HOME·가짜 명부/금고/SessionDB를 사용했다. audit hook이 네트워크, 외부 프로세스, fixture 밖 쓰기 및 허용하지 않은 읽기를 차단하며 probe로 차단을 확인했다. 이는 OS 전체 sandbox라고 주장하지 않는다. HTTP 대역으로만 `users/me`와 `search`를 처리했고 실제 네트워크 전송은 없었다. 설정 진입의 자격 확인은 기존 저장값을 읽을 뿐 재입력·저장을 요구하지 않았다.

네이티브 검사는 `ConnectionsWindow.swift`에서 **완전한 기존 ConnectionsModel 클래스**를 수정 없이 복사하고 실제 ConnectionModels·GateFailure를 사용했다. 사용하지 않는 그리기 자료형 ProfileAvatar만 빈 fixture다. Python 실제 경로가 만든 문서·응답 8개를 모델에 공급하여 설정 행동, `change("values")`, `closeInput()`, 취소 뒤 `submit()`을 실행했다. 취소 후 요청 0회와 입력 상태 제거를 확인했다. `sandbox-exec`로 네트워크·운영자 홈 읽기·fixture 밖 쓰기를 차단했다. 실제 창·설치 앱·운영 관제 UI를 실행한 것은 아니다.

### 초기 실패와 보완

최초 기존 회귀는 44 passed/13 failed였다. 명세서만 보완한 두 실행은 각각 45 passed/12 failed, 다음 실행은 46 passed/11 failed였다. 원인은 fixture에 빠진 team-delegation 명세서/진입 파일과 격리 guard의 상대 심볼릭 링크 대상 해석이었다. fixture의 필요한 소스 두 파일을 복사하고, 테스트용 명부·금고·정책을 가짜로 교체했으며, 설치 탐색의 기본 위치를 fixture의 빈 목록으로 한정했다. 심볼릭 링크 대상은 링크 위치 기준으로 해석하도록 guard를 고쳤다. fixture 밖 링크/쓰기 차단은 유지했다. 제품 함수·기존 시험 단정·검사 기준은 완화하지 않았다. [초기](logs/task03/initial-attempt/regressions-run.json), [두 번째](logs/task03/second-attempt/regressions-run.json), [진단](logs/task03/diagnostic-attempt/regressions-run.json), [격리 원인](logs/task03/isolation-diagnostic/regressions-run.json)을 보존했다.

최초 airport snapshot은 내부 호환 링크를 생략해 기존 지적의 논리 경로가 바뀌면서 fixed_home 7건을 새 지적으로 보았다. 내부 링크를 보존해 원본과 같은 topology로 검사하자 통과했다. [최초 로그](logs/task03/airport-initial/airport-check-stdout.log)를 보존했고 rebaseline/shrink는 실행하지 않았다. 초기 candidate 증거도 [initial-candidate](logs/task03/initial-candidate/candidate-run.json)에 남겼으며, 최종 대상은 위 표의 루트 로그다.

## 적용 순서와 남은 경계

10. **미검증/위험**: 도달한 증거는 수준 2 자체 시험이다. 독립 검토, 운영 환경 확인, 실제 선택값 유실 원인 확정, Notion 최상위 콘텐츠 핸들러 전체 및 실제 관제 창 동작은 남아 있다. 전체 hejo 제품 시험과 운영 assembler는 미실행이다. airport 검사는 결합 team-kit 코드·승인 기준선·구조 문서와 가짜 owner를 담은 snapshot 범위이며 운영 저장소 전체 통과를 주장하지 않는다. 현재 연결의 자격 확인과 선택 목록 열거에 필요한 원격 API 동작은 외부 대역까지만 확인했다.
11. **범위 밖 기술 부채**: 실제 저장값 유실은 여전히 미확정이다. 이번에는 상태/설정 접근을 복구하는 후보만 만들었고 값을 복구·선택·확대하지 않았다. 새로 확인한 별도 제품 결함 없음.
12. **검토 요청**: catalog의 기본 설치 필수 의미, 기존 grant 선조건, 미설치 표시와 빈 범위의 독립성, 프로필별 값 및 credential 사용, 임시 네이티브 모델 검증의 경계를 확인해 달라. TASK-02와 이번 후보의 독립 고위험 검토 및 적용/롤백 승인은 별도로 필요하다.
13. **검토 대상 상태**: 실행 worktree 브랜치는 `role-workflow/18-4170ef93`, HEAD는 위 기준 그대로다. 제품 코드·운영 원본/사본·설정·본체 변경 및 재시작·커밋·푸시 없음. 문서 산출물만 계획 담당 폴더에 기록했다. 권장 검토/향후 적용 순서는 **TASK-02 → TASK-03**이다. 두 패치는 수정 파일이 겹치지 않아 TASK-03 단독 적용도 동일 해시로 가능하며, 동작 회귀는 결합 사본 기준으로 검증했다. 실제 적용은 이번 인계에 포함되지 않는다.

최종 TASK-03 패치 SHA-256: `92acae77372fd74d5cf0022c21e049b36e51e6938c6e623b9e755e77159a5585`.
