# TASK-03D-2-R1 — 동일 host 등록 관측 조사·미확인 처분

**조사와 문서 보완을 마쳤으며 운영 인계는 보류한다.** 확인한 기존 공식 읽기 경로에서 동일 live host/profile의 Notion handler·children schema 등록을 입증할 방법을 찾지 못했다. 성공 기준은 유지했다. V-HNA-D2-01의 관측 출처는 잔존하며 이 보고와 종료 상태 제안을 계획 담당의 판단으로 반환한다. 실제 운영 적용·서비스 제어를 요청하거나 실행하지 않았다.

## 받은 범위와 변경본

[handoff](handoff.md)의 TASK-03D-2-R1, [verdict](verdict.md)의 V-HNA-D2-01만 다룬다. 고위험 준비 단계다. 지정 구현 worktree/브랜치를 유지했고 기준 HEAD는 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`이다. 제품 후보·실행기·판정 코드·수락 기준은 수정하지 않았다.

추가한 것은 이 보고와 [조사 증거](logs/task03d-2-r1/source-audit.json), 읽기 조사 도구·실행 기록이다. [scope-deployment-plan](scope-deployment-plan.md)과 [final-review](final-review.md)는 등록 관측의 한계·적용 전 차단·unknown 종료/복구 설명만 보완했다. 두 문서의 이전 바이트는 [준비서 원문](logs/task03d-2-r1/scope-deployment-plan-before.md)과 [최종 검토 원문](logs/task03d-2-r1/final-review-before.md)에 보존했다. 새 RPC·진단 장부·임시 제품 코드·대체 등록 경로는 없다.

## 조사 결과와 코드 근거

아래 CORE/SOURCE/GATE는 [소스 감사](logs/task03d-2-r1/source-audit.json)의 논리 루트다. 실제 개인 경로는 문서에 넣지 않았다. 감사는18개 파일 해시·행 번호/원문 발췌와3개 rg 검색 결과를 보관한다. 현재 설치 버전의 확인한 경로에 대한 결론이며 다른 버전/외부 제품 전체에 대한 부재 증명은 아니다.

| 기존 경로·명령 | 생산 필드와 process 결합 | 등록 증거로 쓸 수 없는 이유 |
| --- | --- | --- |
| `gateway.control_socket.query_gateway_control(OWNER_HOME, "identify", timeout=2.0)` 및 `"status"` | identify: protocol, kind, pid, start_time, hermes_home, supervisor, code_sha/code_version, served_profiles. status: runtime 필드와 answering_pid/answered_at. identify→status→identify로 같은 pid/start/home 및 answering_pid를 결합 가능 | handler/schema/middleware 등록 필드가 없다. code_sha는 CORE install stamp/git identity이며 플러그인8파일의 loaded-byte hash가 아니다 |
| `hermes plugins list --json` | name/status/version/description/source/removed | `plugins_cmd_listing.py:40~70`은 설치 발견/설정·catalog 목록이다. live host registry를 조회하지 않으며 네트워크 catalog 해석도 가능하므로 이번에 실행하지 않았다 |
| 프로세스 내부 `get_plugin_manager().list_plugins()` | name/key/enabled와 tools/hooks/middleware 개수·error 등 | `plugins.py:1605~1615,1769~1788`의 home별 **프로세스 내부** manager다. 별도 CLI의 import로 gateway registry를 볼 수 없다. 개수도 handler/children schema나 특정 budget callback을 증명하지 않는다 |
| `GET /api/dashboard/plugins`, `/api/dashboard/plugins/hub` | dashboard extension metadata, 설치/활성 설정 기반 hub 상태 | dashboard_ui.py:131~166 및 web_server_dashboard.py:680~752. live gateway의 handler 등록을 읽지 않는다. hub의 runtime_status라는 이름을 실제 등록 성공으로 해석하면 거짓 통과다 |
| `GET /api/tools/toolsets` | name/enabled/configured/tools | web_routers/tools.py:230~277은 config와 resolve_toolset의 이름 목록이다. 등록 schema/handler와 gateway process identity가 없다. 자격 존재 확인도 하므로 실행하지 않았다 |
| gateway API `GET /health/detailed`, `GET /v1/toolsets` | health는 answering process pid·readiness/runtime, toolsets는 config/enabled/configured/tool names | api_server.py:2452~2499,2968~2994. 전자는 등록 없음, 후자는 schema 없음·별도 identity 필드 없음. Bearer 자격을 조회하거나 HTTP 요청하지 않았다 |
| `diagnosis_deployment_read` | source hashes, process age/reconnect/error evidence, `runtime_schema_verified: false` | SOURCE diagnosis_review.py:10~57가 스스로 schema 증거가 아님을 명시한다. 진단 실행은 process command/log 원문까지 읽으므로 이번에는 코드만 확인했다 |
| control socket `reload-plugins` / `reload_gateway_plugins(...)` | reloaded, plugins, activations, adapters_rewired | **읽기 진단이 아니다.** run_plugin_rewire.py:89~117은 discover_plugins(force=True)로 등록을 바꾼다. tools/prompt는 next session에 적용하는 계약이며 지금의 등록 관측을 대신할 수 없다. 호출하지 않았다 |
| hejo 공식 apps 읽기 | gate TeamKit.run이 매번 설치 CLI subprocess를 시작 | GATE connection_runtime.py:148~188. 현재 소스 준비/연결 목록을 볼 수 있어도 기존 live gateway middleware 등록 증거가 아니다. 이번에 재실행하지 않았다 |

control socket의 실제 등록 verb 표도 확인했다(CORE gateway/run.py:5695~5704). 읽기 identify/status 외에는 pause/rescan/serve/unserve/identity 변경/reload 제어이며 읽기 전용 tool-registry verb는 없다. `/api/plugins/...`는 플러그인이 제공하는 개별 API를 마운트하는 경로이지 임의 registry introspection API가 아니다. 내부 `model_tools.get_tool_definitions` 소비자(gateway/run.py:973~983)는 시작 warmup 경로이며 외부 읽기 진단이 아니다.

추가로 CANDIDATE __init__.py:869~886,1326~1329에서 `_register_notion`이 설정에 따라 조용히 반환하거나 예외가 로깅된 뒤 다른 plugin 등록이 진행될 수 있음을 확인했다. CORE plugins.py:479~498에서는 tool 등록이 충돌로 거부될 수도 있다. 따라서 새 PID·해시·일반 plugin 활성·로그 오류 부재만 조합해 Notion 등록 성공으로 올리지 않는다. 등록은 home별 scope도 구별해야 한다.

## 실제 읽기 관측과 한계

[RUNTIME 실행 기록](logs/task03d-2-r1/identity-run.json)의 실제 종료 코드는0이다. 공식 `read_runtime_status().hermes_home`을 owner endpoint로 사용해 **identify→status→identify 세 번만** 호출했다(각 timeout2초, 실행 호출자 전체12초 상한). 모두 응답했고 두 identify의 PID/start/home이 같았으며 status의 answering_pid/pid/start/home과 protocol=1도 일치했다. runtime metadata PID는 앞서 식별한 서비스 PID와도 같았다. [필드 이름·identity 해시](logs/task03d-2-r1/identity-observation.json)를 남겼고 개인 profile 이름·PID 원문·argv·platform 원문은 저장하지 않았다.

이것은 해당 조회 시점의 동일 host identity 관측이다. 등록 검증 성공·준비 readiness·서비스 제어 승인·AT-HNA-06/10 증거가 아니다. 반환 key 목록에도 등록 handler/schema/middleware 정보가 없었다. 다른 served profile별 registry 상태까지 확인한 것이 아니다.

첫 시도는 LOCAL_PATHS.root가 운영 home이라고 잘못 해석해 로컬 준비 폴더에 질의했고 세 응답이 unavailable이었다. 실행기 종료는0이지만 유효한 운영 endpoint 관측이 아니므로 제외했다. [attempt01 도구](logs/task03d-2-r1/identity-query-attempt01.py), [실행](logs/task03d-2-r1/identity-run-attempt01.json), [결과](logs/task03d-2-r1/identity-observation-attempt01.json)를 보존했다. 이를 host 장애나 등록 실패 근거로 쓰지 않았다. 수정한 조사 도구만 공식 owner home을 사용한다.

오류 처리의 실제 계약은 control_socket.py:273~315다. 소켓 부재/권한 거부·connect/read timeout·잘못된 응답·`ok:false`가 `None`으로 합쳐진다. 이 helper만으로 권한 거부와 명시 등록 실패를 분리할 수 없다. unavailable로 기록하고 우회/반복 호출/새 RPC/자격 조회를 하지 않는다. 외부 명령의 종료0은 helper 실행 완료일 뿐 의미상 성공이 아니다. 기동 후 identity가 바뀌거나 필수 필드가 없으면 이전 성공 응답을 재사용하지 않는다.

## 종료·복구 처분 제안 — 계획 담당 검토 필요

현재 실행기의 `registration_result`는 주어진 불리언을 분류하는 순수 함수이며 관측기가 아니다. 추가로 deploy-scope.py:175~178은 fresh/newIdentity가 true일 때 `registrationMatchesCode` 누락/None도 `REGISTRATION_FAILED`로 묶는다. 이는 unknown과 명시 실패를 구분하는 아래 제안을 아직 구현하지 않은 경계다. main의 inspect/prepare/validate/apply/restore는 이 예시 함수를 호출하지 않아 CAS 코드 실행과는 별개다. 누락 값을 false로 채워 명시 실패 증거로 쓰거나 문서의 제안 상태가 이미 실행된다고 주장하지 않는다. 관측 출처와 의미 계약이 정해진 뒤 이 함수의 좁은 수정/영향 시험이 필요한지는 계획 담당이 판단해야 한다. 이를 변경하거나 가짜 `registrationMatchesCode=true`를 생성하지 않았다. 아래는 실제 실행 결과가 아니라 운영 인계가 확정해야 할 **처분 제안**이다. 새로운 등록 성공 기준은 만들지 않았다.

| 상황 | 실행 가능한 종료 상태와 처분 |
| --- | --- |
| 현재처럼 적용 전 등록 읽기 경로가 미확정 | `blocked_before_stop` 제안. 서비스·소스 그대로, readiness 생성/서비스 중단/apply 없음. 관측 경로 또는 승인된 설계 처분이 정해지기 전 운영 인계를 활성화하지 않음 |
| 향후 승인 실행에서 등록과 identity가 모두 확인됨 | 코드/채널/원문 검사·보존까지 확인한 범위만 성공. 별도 실계정 연결 AT-HNA-06/10을 충족했다고 쓰지 않음 |
| 동일 host/profile에 결합된 명시 등록 오류·사후 검사 실패 | 검증 실패로 종료. 실제 명령/exit/identity/시각을 보존. 새 idle/lease0·같은 서비스·다른 importer 없음·dataState 불변·자기 after CAS가 모두 확인될 때만 승인된 복구 추가 최대1주기 수행. 이미 정지했으면 불필요한 stop 없이 복구 |
| 향후 기동 뒤 등록 응답 unavailable/unknown | 명시 등록 실패와 구분하되 성공 처리하지 않음. 무한 대기/자동 reload 없이 검사 종료. 위 안전 조건이 모두 충족되면 baseline 한정 복구. 안전 조건 자체가 미확인·busy면 현재 코드/데이터/실제 서비스 상태를 보존하고 복구 차단 보고. 가동 중인 서비스를 근거 없이 죽이지 않고 정지 중인 서비스를 임의 기동하지 않음 |
| DB/새 범위 저장 후 또는 저장 여부 미확인 | 자동 rollback/저장값 수정 금지. candidate와 사용자 데이터를 보존하고 서비스의 관측된 상태를 보고. forward fix 또는 명시적 데이터 처리의 별도 계획 필요 |
| 외부 편집/partial conflict/경로·archive 불안전 | 외부 파일을 보존. 안전한 자기 파일만 기존 CAS 절차로 복구 가능한 범위를 보고. mixed 상태의 서비스를 임의 기동하지 않음. 서비스 정지 근거도 없으면 쓰지 않음 |
| 복구 후 baseline live지만 등록 unknown | `baseline_running_registration_unknown` 제안. baseline 서비스를 유지하되 복구 성공으로 표시하지 않음. 추가 제어 없이 계획 담당에게 반환 |
| 복구 후 baseline 등록 명시 실패 / 기동 실패 / 서비스 identity 불명 | 각각 `baseline_registration_failed` / 정지가 확인된 `baseline_stopped_start_failed` / `service_state_unknown` 제안. 실제 상태를 보존·보고. 세 번째 stop/start·force·fallback 없음 |

정상 host1주기+복구 추가 최대1주기, 앱 재시작0회는 기존 제안 범위를 유지한다. 이번에 그 어느 주기도 실행하지 않았다. baseline의 실제 등록 관측 경로도 미확정이므로 **코드 before 복구만으로 전체 복구 성공을 약속할 수 없다.** 이 한계를 최종 검토 화면에도 노출했다. 서비스 제어 또는 데이터 처리의 범위를 늘리는 판단은 구현자가 대신하지 않는다.

## 검증·보존·미완료

최종 감사 첫 실행은 보존한 문서 원문의 상대 링크를 새 로그 폴더 기준으로 검사하여 종료1이었다. 원문 내용은 바꾸지 않고 두 보존 문서의 링크 기준만 원래 TASK 폴더로 바로잡았다([실패 기록](logs/task03d-2-r1/evidence-run-attempt01.json)). traceback의 개인 경로는 공개 로그에서 논리 TASK로 치환했고 원문은 비추적 로컬 폴더에 보존했다.

실제 실행 결과는 [source audit run](logs/task03d-2-r1/source-audit-run.json), [identity run](logs/task03d-2-r1/identity-run.json), [최종 증거 감사](logs/task03d-2-r1/evidence-check.json), [문서 검사](logs/task03d-2-r1/document-check.json)에 기록한다. 상태/관측 판정 코드는 무변경이므로 영향 시험과 mutation은 새로 실행하지 않았다. 기존20개 실행기 시험 및 제품90/474는 수락된 대상의 기존 증거로 보존하며 재실행하지 않았다.

고정 제품 패치 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`, 실행기 `910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673`, manifest `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`는 유지한다. 설치 코드·격리 후보·기존 여섯/제목/현재 archive·과거 증거와 수집 상태 보존은 최종 증거 감사에서 대조한다. 기존 A/B 자격·grant·범위와 DB는 읽거나 복사하지 않았다.

신규 증거의 한계: 소스 대조와 같은 host의 공식 identity 읽기까지이며 실제 등록/운영 적용 수준3 성공은 확보하지 않았다. 기존 수준2 실행기 준비 증거는 무변경으로 유지한다. 자신의 조사 결과를 최종 독립 검토로 표시하지 않았다. V-HNA-D2-01의 관측 경로 및 unknown 분리 계약 미확정·운영 승인·실제 등록/연결·AT-HNA-06/10·Git 반영이 남는다. 운영 apply/restore·실제 readiness·서비스 제어·실계정 요청·비밀 파일/자격 조회·재시작·sync·커밋·푸시는 실행하지 않았다.

계획 담당은 기존 성공 기준을 유지한 채 미확정 관측 경계와 위 종료 처분을 판단해야 한다. 그 전에는 새로운 운영 실행을 인계하지 않는 것을 권고한다. TASK-03D-3 등 후속 실행은 자동 착수하지 않는다.
