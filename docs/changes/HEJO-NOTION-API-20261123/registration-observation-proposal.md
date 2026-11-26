# 동일 live host/profile의 Notion 등록 관측 — 설계 제안

**현 공개 계약만으로는 요구한 관측을 완성할 수 없다.** 진단 책임은 기존 공항 진단 칸에 두되, 실제 선택된 handler/schema와 budget middleware/terminal hook을 함께 확인할 공개 계약 및 메시지 없는 인증된 live 입구가 부족하다. 아래는 그 경계와 조건부 설계안이며 채택·구현 승인이 아니다. 현재 제품 후보/8파일 실행기/manifest/archive는 변경하지 않는다. 운영 인계 차단을 유지한다.

## 범위와 근거

[현재 인계](handoff.md)의 TASK-03D-2-R2와 [판정](verdict.md)을 따른다. 기존 공식 경로의 부재 조사는 [R1 보고](impl-report-task03d-2-r1.md)를 재사용한다. identify/status·CLI 목록 검색·live 조회와 기존 시험은 반복하지 않았다. 이번에는 공개 등록 handle, 실제 소비자, 격리 프로세스, 진단 인증의 **새 계약 경계**만 소스와 대조했다. [계약 감사](logs/task03d-2-r2/contract-audit.json)는18파일 해시·행 번호/원문, PluginContext 클래스에 선언된 공개 메서드 이름38개를 담는다. 이 목록은 동적/상속 전체 API나 live capability 검사가 아니다.

CORE/SOURCE/CANDIDATE/DELEGATION은 감사의 논리 루트다. source file의 메서드 이름에 밑줄이 없다는 사실만으로 플러그인 공개 지원 계약이라고 간주하지 않는다.

## 현 계약의 가능한 범위와 부족한 증거

| 경계 | 확인한 기존 계약 | 요구를 충족하지 못하는 이유 |
| --- | --- | --- |
| 도구 등록 | CORE plugins.py:456~498 `ctx.register_tool`은 실제 등록을 추적하는 handle 또는 None을 반환 | 성공 당시 handle은 얻을 수 있으나 현재 선택 entry/handler/schema 재조회·snapshot epoch·loaded generation의 공개 증명은 아니다 |
| handle 수명 | plugins_ledger.py:28~59 `PluginRegistration.active`는 `not _disposed`; plugin_host_child.py:41~56의 RemoteRegistration도 같은 로컬 판정 | 새 등록이 옛 slot을 덮어도 옛 handle이 dispose되지 않으면 active일 수 있다. registration_lifecycle.py:53~61은 새 generation을 추가하며 predecessor를 즉시 dispose하지 않는다. 저장한 active=true는 현재 binding 증거가 아니다 |
| budget·terminal 등록 | `ctx.register_middleware('tool_execution', ...)`, `ctx.register_hook('post_tool_call', ...)`은 handle을 반환(plugins.py:975~997) | callback이 현재 executor/terminal 소비자 목록에 실제 남아 있는지, 같은 scope/API generation인지 읽는 공개 snapshot이 없다. 알 수 없는 kind도 저장하므로 handle 존재 자체가 소비 경로 연결을 입증하지 않는다 |
| 실제 소비자 | middleware.py:161~168은 `_delivery_manager()._middleware`를 읽고, handler는 registry.dispatch에서 실행 | `ctx._manager`, `_hooks`, `_middleware`, host ledger·proxy 내부를 제품에서 직접 읽는 것은 이 작업의 플러그인 공개 계약 밖이다 |
| public dispatch | `ctx.dispatch_tool`(plugins.py:704~714) → registry.dispatch(893~921) → selected handler | handler를 직접 dispatch하며 실제 tool_execution middleware/preflight/terminal pipeline을 검증하지 않는다. 등록 확인용 실제 Notion 실행도 금지된다 |
| schema getter | CORE tools/registry.py에 get_schema/get_entry/snapshot_registration이 존재 | PluginContext의 동일 gateway/profile 관측 facade가 아니다. 다른 프로세스/다른 scope의 전역 registry import를 live host 증거로 쓸 수 없다. handler getter만으로 middleware/terminal 연결도 입증하지 못한다 |
| 격리 수명 | plugins/AGENTS.md:101~126, plugins_loader.py:454~468, plugin_host.py:1~18/370~384 | host 모드에서는 사용자 코드는 profile별 child에 있고 gateway는 proxy를 등록한다. 플러그인 os.getpid/start는 gateway identity가 아니다. RemoteRegistration.active도 gateway에 실시간 조회하지 않는다. 실제 운영 격리 설정은 읽거나 변경하지 않았다 |
| 기존 wrapper | SOURCE pack_selection.py:35~66, app_registry.py:202~249, prompt_guidance.py:39~52 | pack/grant가 tool 등록을 None으로 거부하거나 AppContext가 실제 handler를 감싼다. ToolNotes는 prompt만 묶으며 도구 등록은 전달한다. 원래 lambda의 identity만 비교하면 정상 wrapper를 실패로 오판할 수 있다 |
| 기존 진단 입구 | SOURCE diagnosis.py:63~102/935~946, diagnosis_requests.py:226~243 | 실제 사장 Slack 세션/현재 inbound 메시지 또는 검증된 요청 capability·조직 검토 실행 권한을 요구한다. 별도 CLI 환경변수를 채워 권한/동일 host를 만들 수 없다. capability 실행도 gateway 동일 프로세스임을 보장하지 않는다 |

CANDIDATE api.py:111~144의 register_budget은 현재 두 등록 handle을 반환/보존하지 않는다. 이를 반환하게 하는 작은 변경만으로도 위 actual-selection/identity 경계는 남는다. 모듈 변수에 등록 성공·예상 hash를 저장해 반환하는 설계는 채택하지 않는다. file hash·process age·오류 로그 부재가 등록 증명이 아닌 기존 결론도 유지한다.

DELEGATION __init__.py:2439~2452/2462~2471/2504~2517은 실제 기존 진단 등록 호출자다. scoped_context와 manifest provides_tools 필터를 거쳐 공유 diagnosis.register(register_tool)를 호출한다. 현재 진단 모듈에는 PluginContext 전체가 아니라 등록 함수만 전달된다. 그러므로 기존 진단 코드에 ctx snapshot이 이미 주입된다고 가정할 수 없다. 두 플러그인의 모듈 전역을 서로 읽거나 등록 함수 closure를 해체하는 결합도 공개 계약이 아니다.

## 칸 배치와 조건부 자료 흐름

기존 진단의 `diagnosis_deployment_read`가 관측 결과를 해석·최소화하는 유일한 제품 책임 자리다. 새로운 등록 원장·상태 파일·자격 원본·RPC 서버를 만들지 않는다. 실제 registry/수명 사실은 Hermes host가 소유한다. 플러그인이 자체 ledger를 만들어 사실을 대신하지 않는다.

향후 필요한 공개 host 계약이 제공된다면 다음 흐름을 검토할 수 있다. **현재 지원되는 호출 이름이나 구현 경로가 아니다.**

1. 기존 사장 인증과 target-profile 정보 접근 권한을 확인한 **같은 live gateway의 기존 진단 실행 입구**가 요청을 받는다. 특정 직원의 profile을 자동 선택하거나 doctor 권한을 임의의 profile 실행 권한으로 확대하지 않는다.
2. host가 현재 선택된 tool entry, handler/proxy generation, schema의 안전한 구조, 실제 소비되는 middleware/terminal callback 목록을 동일 scope/동일 epoch의 읽기 snapshot으로 제공한다. 플러그인이 발급받은 등록 handle은 조회 대상 식별에만 쓰며 handle.active를 결과로 쓰지 않는다. 일반 권한 우회·도구 실행·Notion HTTP 없이 조회해야 한다.
3. 기존 진단 모듈이 독립적으로 고정한 expected descriptor와 비교한다. 전달된 handler는 AppContext 등 기존 wrapper를 포함하므로 host가 지원하는 owner/generation 관계가 필요하다. private closure/reflection으로 해체하지 않는다. budget의 execution/terminal이 같은 API generation 및 target scope를 가리키는지도 host의 실제 binding에 근거해야 한다. caller가 보낸 group 명칭이나 plugin의 자체 성공 선언은 근거가 아니다.
4. authenticated consumer가 기존 공식 host identity와 요청 nonce·관측 epoch를 결합한 최소 결과를 받는다. unknown을 성공으로 바꾸지 않는다.

**부족한 공개 계약 세 가지:** (a) tool/middleware/hook을 실제 선택 상태로 함께 읽는 snapshot, (b) gateway↔profile child↔등록 generation 및 wrapper/budget/terminal 관계의 host-owned 식별, (c) 고객/직원 메시지·실계정 요청 없이 해당 host 안에서 기존 인증을 수행해 진단을 호출할 입구. 공개 계약이 추가돼도 셋 중 하나가 없으면 이 설계는 여전히 실행 불가다. 현재 core 내부 자료에 접근할 수 있다는 이유로 이를 지원 계약이라고 바꾸지 않는다.

## 인증과 입구 — 현재 실행 불가 경계

기존 `diagnosis.authorize`의 사장/doctor/진단 enabled/현재 메시지/백그라운드 거부와 capability의 실행 상태·기한·권한 확인을 유지한다. 새 모드가 익명/로컬 사용자라는 이유만으로 건너뛰지 않는다. 설정/권한 확인은 기존 인증 소유자의 일이며 진단 반환에는 포함하지 않는다. 인증 인프라 자체의 기존 capability 처리를 “비밀을 전혀 사용하지 않는 입구”라고 주장하지 않는다. 이 작업은 그런 capability·설정·비밀을 읽거나 실행하지 않았다.

현 Slack 입구는 실제 메시지 경계를 요구하므로 **이 배정의 무메시지·무실계정 조건에서는 호출할 수 없다.** capability/조직 검토 runner도 다른 프로세스에서 실행될 수 있어 same-live-host 증거를 대신하지 못한다. hejo의 기존 직원 글 Unix 입구나 connections CLI를 새 진단 RPC처럼 사용하지 않는다. core control socket의 identify/status로 registry를 운반하지 않고, reload/rescan을 진단으로 실행하지 않는다.

미래 입구를 채택할 경우 인증 실패는 고정 denied만 반환하고 target 존재/등록/identity를 먼저 조회하거나 노출하지 않는다. 요청 target은 이미 허가된 운영 대상의 논리 식별자로 한정한다. arbitrary path·module name·eval·callback·schema를 입력받지 않는다. caller가 주장한 profile/host 값을 권한 근거로 사용하지 않는다. 기존 인증/실행 입구의 **추가 공개 계약이 필요하다는 사실**을 계획 담당에게 반환한다.

## 최소 반환 계약 제안

아래 이름은 검토용 새 descriptor이며 현재 API 필드가 아니다. 기존 진단 도구를 확장하더라도 파일 비교의 기본 동작과 기존 `path` 입력/응답은 유지해야 한다. 별도 최상위 endpoint/도구를 임시로 만들지 않는다. 예를 들어 deployment 읽기에 선택적인 registration 모드를 추가하려면 기존 properties/required 조건과 소비자까지 별도 명세·사전 검토가 필요하다.

| 제안 메타데이터 | 의미·노출 제한 |
| --- | --- |
| observation_version | 이 descriptor의 고정 해석 버전. 전역 plugin API 버전으로 오용하지 않음 |
| state, reason | matched / mismatch / absent / unknown / unavailable / denied 중 하나와 고정 reason enum. 원시 exception/traceback을 내보내지 않음 |
| request_nonce, observed_at, snapshot_epoch | 이번 인증된 읽기의 짧은 수명/재생 방지 결합. nonce는 인증 토큰이 아니며 echo만으로 live 증명이 되지 않음. replay cache나 영구 장부를 새로 만들지 않음 |
| host_identity_digest, scope_digest | host가 실제 gateway process/start/owner-home 및 실제 조회 scope로 계산. caller가 입력한 값을 그대로 돌려주지 않음. 기존 identify 전후 identity와 로컬에서 결합. 공개 보고에는 profile·home·PID 원문/매핑을 넣지 않음. hash도 개인값의 익명화를 보장하지 않으므로 비공개 운영 비교용으로 제한 |
| tool_binding / execution_binding / terminal_binding | 각각 present/absent/unknown의 현재 snapshot 결과와 host-owned generation digest. tool은 target Notion handler, execution은 budget middleware, terminal은 post_tool_call 연결. plugin에 저장된 true가 아님 |
| schema_shape_digest, binding_generation_digest | 고정 canonical 규칙의 안전한 구조 hash 및 실제 selected binding의 계보. page/DB ID·이름·defaults·설명·설정·자격을 hash 입력에서 제외. on-disk 파일 hash로 loaded binding을 대체하지 않음 |

schema shape 비교는 고정 action enum의 children, block_id 입력 등 검토된 구조만 사용한다. 예상 descriptor/hash는 독립된 literal 계약 fixture와 승인된 변경본에서 오프라인으로 정한다. 후보가 반환한 schema/hash로 기대값을 만들지 않는다. schema 구조가 같아도 잘못된 handler 또는 noop budget이면 matched가 되어서는 안 된다. host가 코드/proxy generation과 실제 callback 소유 관계를 입증하지 못하면 unknown이다. 현재 공개 계약은 이 필드를 생산하지 못한다.

성공 descriptor는4KiB 이내·1개 target·1개 snapshot으로 제한하는 방안을 제안한다. 기존 진단 output의 `ok:true`는 wrapper 완료일 뿐이다. truncated=true·필수 필드 없음·모르는 버전·over-limit은 성공으로 해석하지 않고 unknown으로 종료한다. 결과 자체를 성공처럼 잘라 전달하지 않는다. 외부 query는 각2초·전체12초 이내의 고정 상한 제안을 유지하며 초과 시 재시도 루프 없이 unavailable이다. 이 수치는 새 관측 계약/실행 입구가 채택될 때 검토할 한도이지 현재 구현된 진단 명령이 아니다.

## 상태·수명·실패·복구

| 상황 | 판정 제안 |
| --- | --- |
| 등록 도중/스냅샷 epoch 불안정/host 교체 | unknown. 서로 다른 시점·home의 조각을 합쳐 matched로 만들지 않음 |
| host가 실제 slot 부재를 확인 | absent. 예상 descriptor에서 등록 필수인 경우에만 명시 실패; 설정상 등록하지 않는 baseline이면 그 기대와 비교. configured/disabled를 추측하지 않음 |
| 올바른 host/scope에서 실제 selected handler·schema·budget·terminal이 expected revision과 모두 일치 | matched. 실제 Notion 연결 성공·권한 유효성·AT-HNA-06/10 증거와 구분 |
| 실제 selected binding 또는 구조/계보가 기대와 다름·충돌·terminal 누락 | mismatch. 안전한 고정 reason만 반환. generic plugin loaded나 handle.active로 덮어쓰지 않음 |
| 다른 home/구 프로세스/낡은 child proxy/모르는 generation | unknown. 대상에 대한 명시 부재로 오판하지 않음 |
| 진단 자체 미등록·호출 오류·timeout·권한 거부 | 미응답은 unavailable, 인증 거부는 denied. 다른 입구로 우회하지 않음. 전체 적용 검증은 성공 아님 |

진단 descriptor는 요청 수명 안에서만 존재하며 디스크에 등록 상태를 쓰지 않는다. reload/unload/restart 시 옛 handle/descriptor를 재사용하지 않는다. 현재8파일 후보의 register_budget은 별도 API 인스턴스를 만들므로 같은 파일명이라는 이유만으로 profile 간 callback을 같은 것으로 취급하지 않는다. 진단이 자기 등록 성공 플래그를 반환하는 순환 검증은 금지한다. host snapshot 자체의 가용성과 인증된 입구도 독립 소비자가 확인해야 한다.

기존 [R1 종료 처분](impl-report-task03d-2-r1.md)을 유지한다. 현재는 **blocked_before_stop**이다. 향후 승인된 실행 중 unavailable/unknown 또는 명시 실패가 생기면 성공 판정을 종료한다. 새 idle/lease0·서비스 identity·다른 importer 없음·dataState 불변·자기 after CAS가 확인될 때만 정상1주기 외 추가 최대1주기로 한정 복구한다. 관측 불가/busy/외부 편집/DB 새 범위 저장 또는 미확인이면 코드·데이터·실제 서비스 상태를 보존하고 보고한다. 사용자 값을 초기화/확대/축소하지 않는다.

baseline 복구는 후보의 budget이 없을 수 있으므로 **baseline용 독립 기대값**으로 판정한다. budget 부재를 무조건 성공이나 실패로 고정하지 않는다. baseline에 진단 코드가 없거나 관측 입구가 사라지면 unavailable이며 코드 before 일치만으로 복구 성공을 쓰지 않는다. 미래 observer는 후보/기준 어느 쪽의 자체 성공 선언에도 의존하지 않는 host 공개 계약으로 유지돼야 한다. 진단 추가 파일을 baseline에도 남기는 선택은 별도 변경·archive·롤백 범위이며 이번 승인에 포함되지 않는다. baseline live/등록 unknown이면 가동 상태를 유지하되 복구 미검증으로 반환하고 세 번째 제어 주기를 실행하지 않는다.

## 필요한 파일과 기존 호출자 — 조건부, 이번 변경 없음

| 위치 | 향후 채택 시 필요한 일/계약 경계 |
| --- | --- |
| SOURCE lib/hermes_packs/diagnosis/diagnosis.py | 기존 diagnosis_deployment_read의 선택 모드·엄격한 입력·인증 먼저·고정 오류/최소 반환. 기존 파일 비교와 handle/output 소비자 유지 |
| SOURCE lib/hermes_packs/diagnosis/diagnosis_review.py | 기존 deployment 책임 안에서 host의 공개 snapshot을 읽고 해석. 실제 지원 계약이 제공되지 않으면 unknown. 내부 registry import나 새 상태 저장 금지 |
| DELEGATION __init__.py | 실제 diagnosis.register(register_tool) 호출자. 공식 관측 facade가 생긴 경우에만 명시적으로 좁은 읽기 의존성을 전달하는 변경을 검토. manifest/pack/profile 필터를 우회하지 않음. 현재 등록 함수 closure를 들여다보지 않음 |
| SOURCE __init__.py 및 lib/hermes_packs/notion/api.py | 필요 시 공개 등록 handle을 받아 진단 대상 참조로 전달하고 unload 수명에 묶음. handler/schema와 budget/terminal이 같은 generation인지 host 계약으로 검증할 수 있을 때만. 기존 setup/connect/권한·HTTP 경로 변경은 별도 범위 |
| SOURCE pack_selection.py / app_registry.py / prompt_guidance.py | 현 wrapper/등록 거부 근거. 기본 변경 대상 아님. 진단이 wrapper를 건너뛰어 권한을 확대하지 않게 시험 |
| TASK logs/task03d-2/deploy-scope.py 및 test-deploy.py | 원본은 역사 증거로 유지. 새 관측 계약 채택 후 새 버전에서 미사용 registration_result와 직접 불리언을 넣는 등록 예시 단언을 제거/대체. 기존 CAS/부분 복구 시험은 보존. 특히 test_planned_cold_start_and_recovery_sequence, test_failed_start_leaves_code_for_fresh_restore_before_second_start, test_registration_and_restart_outcomes_are_not_code_success의 해당 분류 단언만 영향 검토 |
| 신규 격리 진단 계약 시험 파일(기존 diagnosis 시험 칸) | 아래 독립 oracle/실패 변이 시험. 실제 파일명·명세 ID는 계획 담당이 확정. 현재 수락 명세 수정 없음 |
| CORE PluginContext/등록 ledger/registry/middleware/host bridge | 실제 선택 snapshot·scope/host identity·generation/소비자 연결의 공식 지원 계약이 필요한 위치. **현 작업의 변경 허용 대상이 아님.** upstream 지원을 요청할 경계로만 제시. core fork/private 결합으로 구현하지 않음 |
| 기존 인증된 live 진단 입구 | 무메시지 호출과 profile 권한·same-host 증명 계약이 추가로 필요. 현재 제품 파일 하나를 지정해 임의 RPC를 얹을 수 없음. 입구가 확정되지 않았으므로 운영 호출 명령도 미확정 |

새 진단 제품 파일이 필요해지면 현재 고정8파일 manifest/archive를 수정하지 않고 별도 revision/사전 검토·적용/복구 범위를 준비해야 한다. 기존 승인이나 재시작 한도를 소급하지 않는다. 후보를 바꾸지 않은 이번 제안으로 기존90/474/20 시험을 다시 돌릴 이유는 없다.

## 독립 시험 oracle 제안 — 모두 미실행

등록 관측의 정답은 후보 진단 출력에서 만들지 않는다. 가짜 홈 A/B와 실제 host 등록·dispatch 소비자를 쓰는 격리 harness가 ground truth를 갖고, literal 계약 fixture가 기대 schema 구조를 정한다. 시험 harness 안에서만 host 내부 selected entry/callback을 직접 관측해 제품 진단과 비교할 수 있다. 이는 제품의 private API 사용 허가가 아니다. 가짜 HTTP/clock은 송신 금지와 timeout을 확인하고 자격은 가짜 sentinel로 둔다. 같은 fingerprint를 후보와 oracle이 공유해서 자기 비교로 통과시키지 않는다.

| 새 시험 시나리오 | 독립 정답/검출할 거짓 통과·실패 |
| --- | --- |
| 정상 등록과 실제 소비 pipeline | host harness가 선택한 실제 handler·middleware·terminal의 identity/generation과 literal children 구조를 확인. 진단이 matched이며 HTTP/메시지0인지 별도 계수 |
| register_tool None / pack·grant 거부 / 등록 전 | host slot 부재를 oracle로 사용. 저장된 성공 플래그가 true여도 matched 금지. 비활성 baseline은 별도 expected descriptor로 비교 |
| tool을 뒤에 다른 handler로 덮음 | 옛 handle.active=true여도 host selected entry가 바뀐 사실로 mismatch. 자기 handle만 읽는 변이는 실패해야 함 |
| schema 동일·잘못된 handler / schema 구버전 | schema hash만 맞춰 통과하는 변이 검출. wrapper 정상 계보는 허용하고 다른 revision/handler는 거부 |
| middleware/terminal 하나 누락·다른 kind·noop 대체 | 실제 host execution/terminal pipeline을 fake invocation으로 통과시켜 callback trace·정리 효과를 독립 확인. handle/개수/모듈 플래그만 보는 변이 검출 |
| 취소·예외·실행 생략과 지연 terminal | 가짜 clock/실제 종료 경로로 단일 invocation 수명·late worker가 다시 열리지 않음을 관측. 기존 제품 수명 시험을 그대로 반복하지 않고 진단이 그 binding을 거짓 matched로 읽는 결함에 한정 |
| 같은 이름 다른 home / doctor와 B / A 보존 | 실제 host scope A/B를 다르게 등록. target 응답이 다른 scope의 snapshot이면 unknown. 다른 홈 자료·권한 변경/파일 쓰기0을 독립 관측 |
| stale parent/child proxy·host 교체·epoch 변화 | parent/child identity와 scope binding을 harness가 소유. os.getpid 또는 새 CLI import만 쓰는 변이는 실패. 재생 응답/nonce echo만으로 성공 금지 |
| 진단 미등록·등록 중 실패·callback 예외 | 호출자 자체의 unavailable 판정이 필요. 기존 module success=true만 남긴 변이와 예외를 ok로 삼키는 변이 검출 |
| 인증 실패·위조 env/capability·백그라운드 | 기존 실제 authorize 경계는 fake session/가짜 권한 저장소로 검증. 검증된 authority 없이 registry를 읽지 않고 고정 denied만 반환. 실계정·비밀 파일0 |
| missing/None/형식 오류·알 수 없는 버전/출력 초과 | fresh/newIdentity만 true여도 unknown. 누락을 명시 실패로 바꾸는 옛 분류 및 outer ok=true만 보는 소비자 변이 검출 |
| timeout·관측 불가·명시 mismatch·복구 | 명시 mismatch와 unavailable을 분리. 안전 조건 충족 시에만 좁은 복구 제안이 선택되고 busy/DB 저장·unknown/외부 편집은 보존. baseline용 oracle로 복구 등록을 검증 |
| 최소 반환·미송신 | schema/config/페이지명/토큰 sentinel·원시 exception이 응답/hash 입력에 없음을 검사. HTTP/메시지 spy를 구현과 독립적으로 둬서0 확인 |

이 시험이 향후 통과해도 수준2 격리 증거다. 실제 live 등록은 별도 승인 후 동일 host/profile과 실제 consumer를 관측해야 하며 AT-HNA-06/10 실제 연결/읽기를 대신하지 않는다. 이번에 위 시험·변이·실제 호출을 실행했다고 표시하지 않는다.

## 대안과 기획 결정 요청

| 대안 | 필요한 범위 | 관측 한계·권고 |
| --- | --- | --- |
| 현 계약 유지·운영 보류 | 제품 변경0. 수락 후보/기존 증거 보존 | 현재 기준에 적합한 즉시 처분. 기능 후보는 수락 상태지만 등록 검증/운영 완료는 주장하지 않음. **현재 권고** |
| 공식 공개 snapshot·identity·인증 입구 지원을 upstream에서 확보한 뒤 기존 진단 확장 | host 소유 공개 계약과 격리 bridge/권한 계약·독립 시험, 제품 진단 파일의 별도 검토/승인 | 기능적으로 필요한 방향이나 현 core 수정 금지 범위 안에서는 구현 불가. 정확한 지원 계약·버전·입구를 확인한 후에만 후속 계획 가능. 임의 메서드명/지원 버전을 만들지 않음 |
| 공개 handle·hash·process만 진단에 노출 | 기존 플러그인 내부 메타데이터만 추가 가능 | 현재 binding/terminal·같은 gateway를 입증 못함. 보조 정보로도 새 구현 승인 필요하며 운영 성공 기준의 대체로 채택하지 않음 |
| 실제 tool invocation 또는 새 probe action으로 확인 | 실제 live 실행 권한·인증 입구·제품/schema 변경 필요 | ctx.dispatch_tool은 middleware를 우회하고, 실제 Notion/메시지 또는 별도 probe도 이번 금지 범위. terminal 완료를 자기 handler 응답만으로 증명 못하므로 우회안으로 채택하지 않음 |

사전 검토의 판단 대상은 “현 제약에서 구현 불가한 구체 경계”와 위 조건부 방향이다. 기존 기준을 낮추거나 새 RPC/장부/본체 패치를 만들 권한은 요청·추정하지 않는다. 선택된 계획 담당이 설계 채택·범위 변경 여부를 판단한다. 그 전까지 V-HNA-D2-01·운영 인계 차단·실제 연결 미완료 상태를 유지한다.
