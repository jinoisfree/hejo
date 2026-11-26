# TASK-03D-3-R1 구현 담당 보고

[확인] 독립 runtime 5개의 역할을 좁혔으나 **관련 독립 importer 1개와 미확인 2개가 남아 적용 전에 중단**했다. 기존 승인 서비스에 포함 1개, 근거 있는 무관 1개다. 운영 코드 변경·서비스 제어·정상/복구 주기는 각각 0이며, 기존 고정8파일 승인과 정상1/실패복구 추가 최대1주기는 사용하지 않았다. 이 보고는 구현 담당의 관측·자체 점검이며 독립 검토나 전체 완료 판정이 아니다.

## 범위와 원본

원래 목표는 기존 A 연결을 보존하면서 다른 기존 직원 B의 명시적 상위 page/DB 선택과 하위 발견을 지원하는 것이다. 이번 범위는 [handoff의 TASK-03D-3-R1](handoff.md#task-03d-3-r1--독립-runtime-역할-판별-후-승인된-적용-재개)과 [직전 판정](verdict.md), [적용 준비서](scope-deployment-plan.md)에 따른 유지보수 방해 대상 판별이다. 제품 후보·설계·시험 원본·manifest·archive를 바꾸지 않았다. 이식성 점검과 기존 제품 시험은 반복하지 않았다.

지정 worktree의 HEAD는 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`다. 고정 제품 패치 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`, 실행기 `910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673`, manifest `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`는 그대로다. 새 파일은 이 보고와 `logs/task03d-3-r1/`의 조사·자체 시험 증거뿐이다. 정확한 로컬 서비스 이름·PID·생성시각·경로는 지정 worktree의 비추적 `.build/task03d-3-r1-local/maintenance-targets.json`에 0600으로 보존했다.

## 실제 판별

최종 프로세스 재확인 시각은 2026-11-23 12:08:46 UTC다. 다섯 항목 모두 이전 PID/생성시각과 같고, 이번 관측 전후 identity 및 최소 진입점/cwd가 유지됐다. 같은 실행 파일을 쓰는 새 독립 runtime은 0개였다. 전체 argv·추가 인수·사용자 payload는 출력/저장하지 않았으며 `-c` 내용도 남기지 않았다. 열린 파일은 경로 메타데이터만 확인했고 내용은 읽지 않았다.

| 항목 | 역할과 판정 | 근거와 한계 | 필요한 유지보수 조건·영향 |
|---|---|---|---|
| prior-1 | 메일 변화 감시·예약 실행 신호 생산자. **미확인** | `MAIL_ENTRY:19,82`의 프로필 team-kit 링크가 설치 source와 일치. `:154~187,190~217`에서 감시 → trigger → 기존 gateway의 예약 작업 대기를 만든다. mail namespace의 `app_scope` import 가능 경로(`KIT/lib/hermes_packs/mail/__init__.py:520~521`)는 확인했지만 이 감시자가 고정8파일을 실제 사용한 사실은 관측하지 않았다. | 유지보수 중 새 예약 실행 신호를 만들지 않도록 소유자가 실행 종료/생산 중지 범위를 정해야 한다. 중단한다면 메일 변화의 즉시 감지·실행 신호가 지연된다. 기존 cron·대기 작업·fallback이 함께 정지한다고 가정할 수 없으며 이미 대기 중인 작업의 배출은 별도 idle 확인이 필요하다. |
| prior-2 | 공식 spawn 기록의 관리자 `serve`. **미확인** | PID+생성시각·목적 `serve`와 별도 서비스 소속은 결합됐다. 다만 공식 기록의 install 식별자가 현재 조사한 CORE canonical 경로의 `install_id`와 **불일치**했다. 현재 CORE의 `main.py:2748~2756,2819~2822`는 serve 준비에서 plugin discovery를 하고, web server는 plugin API·agent 경로를 가진다. 이를 다른 install의 live serve가 실제 실행한 증거로 승격하지 않았다. | 관리자 backend를 유지보수에 포함하거나 그 backend의 정확한 설치·plugin/agent 경로를 소유자가 확인해야 한다. 해당 backend를 중지한다면 관리자 웹/API·PTY/그 backend의 in-process 대화가 끊기거나 사용할 수 없을 수 있다. 별도 gateway와 동일 프로세스라고 가정하지 않는다. |
| prior-3 | hejo 회원/기기 허브. **근거 있는 무관** | `-m hub`·서비스·cwd를 결합해 식별한 설치 허브 6모듈이 worktree와 바이트 일치한다. 전체 first-party import 그래프는 표준 라이브러리·aiohttp·동일 hub 모듈이며 Hermes/team-kit import, 동적 Python loader, 프로세스 실행 경로가 없다. 회원/기기·허브 상태 HTTP 처리가 책임이다. | 이번 team-kit importer 유지보수 대상으로 포함할 근거가 없다. 허브를 중지하지 않는다. live module cache·임의 Python injection까지 관측한 것은 아니다. |
| prior-4 | 고객 상담 bridge와 새 모델 child의 생산자. **관련 독립 importer** | `BRIDGE_ENTRY:53~58`의 공유 라이브러리 링크가 설치 source에 결합된다. `:264~303`은 별도 interpreter child를 생성하고 agent·Hermes CLI를 새로 import한다. `:586~594`에는 설치 team-kit 코드의 반복 동적 import도 있다. 실제 Notion 실행이나 현재 tool 활성화를 주장하지 않는다. | 별도 bridge 서비스와 진행 중 child의 배출/신규 child 방지를 유지보수 범위에 포함해야 한다. 중단한다면 고객 상담 수신·응답/초안 생성 경로에 영향이 있으므로 소유자의 유지보수 조율이 필요하다. 고객 요청을 보내거나 대화/작업 내용을 조회해 확인하지 않았다. |
| prior-5 | 승인 gateway의 중간 launcher. **승인 서비스에 포함** | 공식 owner home의 identify→status→identify가 동일 PID/start/home 및 answering_pid에 결합됐다. 그 host의 부모 계보에 이 PID+생성시각과 승인된 launch 서비스가 모두 존재하며 plist metadata도 기존 승인본과 같다. 이전 descendant-only 탐색이 launcher 조상을 독립 항목으로 센 경우다. inline 실행 내용 없이 소속을 확인했다. | 이미 승인된 gateway 정상1주기의 대상 계보에 포함된다. 별도 중지 대상이나 새 서비스 승인 대상으로 늘리지 않는다. |

코드 위치의 원본 해시·참조 줄은 [source-roles.json](logs/task03d-3-r1/source-roles.json), 실제 identity/분류는 [role-results.json](logs/task03d-3-r1/role-results.json), 공식 host/service 결합은 [service-binding.json](logs/task03d-3-r1/service-binding.json)에 있다. 위 분류는 실행 중 source writer를 발견했다는 뜻이 아니다. import 후 파일이 닫히는 특성과 새 child/import 가능성 때문에 파일 교체 중 혼합 코드·구 등록부가 남을 위험을 구별한 것이다.

## 실제 명령과 결과

아래 `RUNTIME`, `WORKTREE`는 기존 비추적 로컬 설정의 실행 파일·지정 worktree다. 관측 스크립트는 읽기만 하고, 가짜 시험은 프로세스·HTTP·계정에 접근하지 않는다.

| 명령 | 실제 종료 코드 | 결과·증거 |
|---|---|---|
| `RUNTIME -I -B logs/task03d-3-r1/observe-identities.py WORKTREE` | 0 | 기존5 identity stable, 새 독립0. [실행 기록](logs/task03d-3-r1/identity-run.json), [최초 관측](logs/task03d-3-r1/identity-observations.json). 역할 판정 자체는 후속 코드 근거와 결합. |
| `RUNTIME -I -B logs/task03d-3-r1/observe-service-binding.py WORKTREE` | 0 | 공식 읽기3회와 launchctl 표·plist stat·부모 identity 결합. [실행 기록](logs/task03d-3-r1/service-binding-run.json). readiness 생성/idle 판정은 하지 않음. |
| `python3 -B logs/task03d-3-r1/source-roles.py WORKTREE` 첫 시도 | 1 | serve install 결합 단언 불일치. [실패 기록](logs/task03d-3-r1/source-roles-attempt01-run.json)과 [당시 코드](logs/task03d-3-r1/source-roles-attempt01.py) 보존. 설치 미확인을 숨기지 않고 해당 항목을 unknown으로 남김. |
| 같은 명령 최종 조사 | 0 | 15제품 파일의 hash/줄·허브6모듈 그래프 기록. install 불일치는 `false`로 명시하며 성공으로 바꾸지 않음. [실행 기록](logs/task03d-3-r1/source-roles-run.json). |
| `python3 -B logs/task03d-3-r1/test-process-rules.py` | 0 | 새 경계 9개 통과. 같은 exe/열린 파일0으로 허용 금지, 코드 근거가 있는 무관/관련 importer, AccessDenied, PID 재사용, 관측 중 identity 변경, gateway 조상 결합, 종료, 최소 argv 비노출. [실행 기록](logs/task03d-3-r1/process-tests-run.json). 실제 importer의 안전성을 가짜 시험으로 입증한 것은 아님. |
| `RUNTIME -I -B logs/task03d-3-r1/finalize-roles.py WORKTREE` | 0 | PID/생성시각·진입점·서비스 표 재확인, 1관련+2unknown으로 maintenance gate blocked. [실행 기록](logs/task03d-3-r1/role-results-run.json). 명령 성공은 배포 허용 성공과 다름. |
| `python3 -B logs/task03d-3-r1/check-evidence.py WORKTREE` | 아래 보존 감사 기록 참조 | 기존 산출물·제품·archive·링크·Git 및 새 문서의 보존/구문 검사. [감사 기록](logs/task03d-3-r1/evidence-check.json), [문서 검사](logs/task03d-3-r1/document-check.json). |

## 보존·종료·다음 판단

[확인] 고정8파일은 설치 BASELINE이다. 적용/restore·airport-check·공식 apps 조회·서비스 제어·readiness 생성은 이번에 실행하지 않았다. 기존 여섯 후보와 제목 delta, 수락 후보13파일, 여섯/제목/scope 코드 archive, 관련 host 계약·링크와 과거 증거를 보존했다. 설치 source의 코드 hash·mode·mtime 및 수집 Git 상태를 보존 감사로 대조한다. 기존 A 연결/자격/DB 내용을 열거나 저장하지 않았고, 해당 값 자체의 무결성을 비밀 읽기로 시험했다고 주장하지 않는다.

[미실행] 관련/미확인 항목이 남아 있으므로 다른 서비스를 자동 중지하거나 gateway만 재시작해 우회하지 않는다. 본체/제품 수정·실계정 요청·비밀 조회·대화 읽기·권한 확대·sync·개인자료 정리·커밋·푸시는 0회다. 내부 등록 unavailable은 별도 한계이며 이번 중단 사유가 아니다. 미확인 DB scope 저장 상태를 추정해 자동 복구하지 않는다.

[반환] 필요한 추가 조치는 **고객 상담 bridge의 신규 모델 child·동적 import 차단/진행 작업 배출**, **관리자 serve의 설치 확인 또는 backend 유지보수 포함**, **메일 감시의 예약 신호 생산 중지 범위와 기존 대기 실행 배출 조율**이다. 정확한 대상 식별자는 비추적 `maintenance-targets.json`에 있다. 현재 승인으로 타 서비스 제어 권한을 확장하지 않는다. 계획 담당이 이 영향 범위를 검토하고 필요한 유지보수 결정을 사용자에게 제시할 수 있게 반환한다. 동일 조사 반복이나 다른 서비스를 끄는 자동 후속 배정은 제안하지 않는다.

유지보수 조건이 정해진 뒤에도 이전 identity/idle을 재사용하지 않고 최신 서비스·process 집합·readiness·실제 airport-check부터 재개해야 한다. 정상1/실제 실패복구 추가 최대1주기 한도는 그대로다. 실제 Notion 연결/읽기 AT-HNA-06/10, 다른 사람의 지원 기기·자기 계정에서의 설치/신규 연결, 공개 배포물·Git 반영/푸시는 미완료로 유지한다. 이 Mac의 준비/분류를 해당 완료 증거로 사용하지 않는다.
