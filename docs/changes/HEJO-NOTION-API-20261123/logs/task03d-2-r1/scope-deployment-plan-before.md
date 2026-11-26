# 상위 범위·하위 발견 후보 적용/복구 준비

현재는 **준비 완료·검토 대기**다. 실제 적용·서비스 제어 승인은 없다. 수락된 제품만 고정하며 수락 시험90/관련 회귀474를 반복하지 않았다. 운영자의 최종 추가 검토와 구체 실행 인계 후에만 아래 절차를 실행한다.

## 고정 대상과 보존

제품 패치는 [R1 product.patch](logs/task03d-1-r1/product.patch), SHA-256 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`다. 설치 before와 후보 after는 [manifest](logs/task03d-2/manifest.json)에 고정했다. manifest SHA-256은 `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`다.

대상은 __init__.py, lib/hermes_facility/{app_connect,app_scope,app_setup,connection_checks}.py, lib/hermes_governance/contracts.py, lib/hermes_packs/notion/{api,operations}.py의 **제품8파일·모드0644**다. 시험 파일은 운영 적용 대상이 아니다. 관련 설치20파일·core 계약10파일, plugin-store로 연결되는6개 링크와 공유 lib 링크를 별도로 확인했다. 개인 경로/서비스 식별자는 지정 worktree의 비추적 `.build/task03d-2-local/paths.json`에만 둔다.

별도 비추적 `.build/task03d-2-local/scope-code-archive`는 before8+after8+archive.json, 총17파일이다. 루트/하위 디렉터리0700, 코드/metadata0600으로 보관했다. metadata는 manifest 및 설치 canonical root의 해시에 묶인다. 기존 여섯/제목 archive와 이전 후보는 보존한다. 운영 설정·명부·vault·publication DB·자격을 archive에 넣지 않는다.

## import/register 수명과 서비스 범위

[등록 수명 근거](logs/task03d-2/registration-analysis.json)를 따른다. plugin register가 load_api로 API 인스턴스를 만들고 새 budget middleware/post observer를 등록한다. PluginManager는 home별로 캐시되고 보통 discover는 이미 발견한 상태에서 반환한다. 소스 교체만으로 기존 module/등록 closure가 바뀌지 않는다. force reload 경로는 있으나 이번 절차에서는 쓰지 않는다. 모든8파일의 before/after 크기도 달라 cold start의 Python bytecode 검증에서 옛 내용을 그대로 쓰는 경우를 피한다. 캐시 파일을 직접 삭제하지 않는다.

GateServer는 gateway의 hejo adapter 안에서 실행된다. 연결 CLI는 매번 별도 프로세스이므로 다음 apps/scopes 호출은 새 코드를 읽는다. Swift 앱 코드는 변경하지 않아 앱 재시작은0회이며 gate 연결의 일시 단절/재연결만 예상한다.

현재 공식 runtime은 fresh/live, served profile6개를 보고했다. 단순 root label PID와 runtime PID는 일치하지 않았으므로 그대로 대상을 추정하지 않았다. runtime PID의 부모 계보와 launchctl의 **환경/인수 없는 표**를 대조해 기존 gateway 서비스1개를 식별했다([서비스 계보](logs/task03d-2/service-ancestry.json)). 해당 기존 plist는 regular file임을 stat으로만 확인했고 내용을 읽지 않았다. 대상/도메인/plist/기존 PID/metadata는 LOCAL_PATHS.service에 보관했다. 이 관측은 실제 readiness가 아니다.

새 운영 범위 제안은 **식별한 host 서비스1개의 정지→기동 주기1회**, 실패 복구가 필요하면 **추가 최대1회**다. A를 포함한 현재6개 프로필의 transport가 잠시 중단된다. A의 자격·grant·저장 범위는 변경하지 않는다. 다른 독립 gateway/TUI/cron importer가 관측되거나 소속을 확인하지 못하면 중지하지 말고 실행을 보류한다. 서비스를 무작정 전체 재시작하거나 다른 프로필을 park/unpark하지 않는다.

공식 gateway start/restart는 plist를 재생성/refresh할 수 있으므로 이번 고정8파일 범위에 그대로 포함하지 않는다. 식별한 **기존 서비스 정의만** 재사용하는 아래 launchctl 원시 동작을 최종 검토 범위로 제시한다. 값은 LOCAL_PATHS.service에서 정확히 가져온다. 새 plist 생성/수정, install, force/kill, detached fallback은 없다.

```sh
launchctl bootout "$DEPLOY_SERVICE_TARGET"
# 정지·새 import 없음 확인, 고정 코드 CAS 적용 또는 복구
launchctl bootstrap "$DEPLOY_SERVICE_DOMAIN" "$DEPLOY_EXISTING_PLIST"
launchctl kickstart "$DEPLOY_SERVICE_TARGET"
```

bootout은 KeepAlive job을 내리며 실제 기존 runtime PID와 관련 importer가 사라졌는지 별도로 확인한다. 종료 지연/busy/재기동/관측 불가면 파일을 쓰지 않는다. 위 명령은 각각 승인된 주기에서 한 번만 실행한다. 명령 실패·관측 미확정은 자동 재시도나 CLI fallback으로 우회하지 않는다. 실제 supervisor의 추가 respawn도 성공으로 합산하지 않고 보고한다. 과거 재시작0회 승인은 이 범위의 승인이 아니다.

## 실행기와 새 실제 증거

[deploy-scope.py](logs/task03d-2/deploy-scope.py)는 inspect/prepare/validate/apply/restore만 제공한다. 서비스 명령·sync·계정 호출은 실행하지 않는다. source8 외에는 원자 교체 임시 파일만 만들고 지우며 collection은 git 상태를 읽기만 한다. prepare는 이미 완료했으므로 운영 단계에서 반복하지 않는다.

```sh
python3 -B logs/task03d-2/deploy-scope.py inspect --config LOCAL_PATHS
python3 -B logs/task03d-2/deploy-scope.py validate --config LOCAL_PATHS
python3 -B logs/task03d-2/deploy-scope.py apply --config LOCAL_PATHS --readiness APPLY_READINESS
python3 -B logs/task03d-2/deploy-scope.py restore --config LOCAL_PATHS --readiness RESTORE_READINESS
```

실제 apply/restore 전에 **해당 action의 새 fingerprint**와300초 이내의 새 증거를 준비한다. 이번 준비에서는 실제 READINESS를 만들지 않았다. 가짜 시험의 proof를 재사용하지 않는다.

| 증거 | 출처와 필수 조건 |
| --- | --- |
| airport | 정지 직전 COLLECTION의 실제 `./airport-check` 원문 stdout/stderr와 실제 종료 코드. apply는0 필수, restore는 관측한 실패 코드를 그대로 허용. 정지 때문에 생기는 runtime 부재를 성공으로 꾸미지 않음 |
| 정지 전 idle | 공식 turn lease 읽기 가능·runningTurnCount0, runtime fresh/live·active_agents0·active_work false. 현재 준비 관측으로 대체하지 않음 |
| busy | 정지 직후 같은 sourceRoot/serviceTarget 해시, officialIdleBeforeStop 확인, targetProcessGone=true·serviceStopped=true·runningTurnCount 정수0·otherImportWriters 정수0. service 단절/unknown/다른 importer는 거부 |
| concurrent | 기존 서비스 정의 metadata·대상 경로 안정성, 겹치는 작업 없음과 writer 정수0. 체크 직후부터 기동 확인까지 조정자가 유지보수 창을 유지 |
| dataState | `unchanged-since-baseline`만 허용. 이번 창에서 사용자 범위/자격/DB 입력이 없었음의 확인. DB 저장/변경 여부가 unknown이면 복구도 보류 |

READINESS는 fingerprint, dataState, airport/busy/concurrent의 observedAt·증거 상대 경로·SHA-256, airport command/exitCode를 가진다. 각 실제 증거 파일의 바이트 해시와 시점을 확인한다. busy 증거 파일에는 위 source/service 해시와 정지 관측 필드를, concurrent에는 overlap=false와 writers 정수0을 기록한다. 실제 private 증거는 비추적 로컬 폴더에서 관리하고 공개 로그에는 허용된 결과/해시만 남긴다.

각 파일은 canonical 경로·regular file·hash·mode·device/inode/mtime/size를 확인하고, 같은 디렉터리에 fsync한 뒤 교체 직전에 CAS를 다시 확인한다. **8파일 전체가 하나의 OS atomic transaction인 것은 아니다.** 정지한 host와 새 importer가 없는 창이 전제다. 이 창을 확보할 수 없으면 적용하지 않는다.

## 순서와 사후 관측

1. 최종 추가 검토/구체 인계와 실행기·manifest·패치·archive 해시를 확인한다. 기존 서비스 대상과 현재 runtime 계보/기존 plist metadata를 새로 대조한다. 이름이 같다는 이유만으로 이전 PID/서비스를 재사용하지 않는다.
2. 실제 airport-check 원문, 공식 idle/turn lease, 겹침 없음·다른 importer 없음 증거를 모은다. 하나라도 unknown/busy/충돌이면 보고만 한다.
3. 승인된 기존 서비스만 bootout하고 PID 소멸·재생성 없음·turn lease0을 확인한다. 새 inspect fingerprint와 정지 증거로 실제 APPLY_READINESS를 만든다. code apply는 한 번이다.
4. 후보8해시·0644·관련/링크 보존 및 collection 상태 해시 불변을 확인한다. 실패하면 다음 복구 절차로 간다. 파일이 이미 후보면 반복 쓰기를 하지 않으며 등록 확인이 남았음을 보고한다.
5. 기존 plist metadata가 동일할 때 bootstrap/kickstart 각1회. 새 PID/start identity·fresh/live·기존6 프로필/채널 복귀, plugin 로드 오류 부재와 해당 host의 등록 도구/스키마 진단을 확인한다. `_register_notion`은 budget 등록 다음에 handler를 등록하므로 새 process+고정 code+Notion handler/children schema의 동일 host 관측을 함께 요구한다. 별도 CLI plugins list/소스상의 함수 존재만으로 실제 host 등록을 수락하지 않는다. 공식 진단이 등록 관측을 제공하지 않으면 미확인으로 반환하고 임시 RPC/실계정 API로 대체하지 않는다.
6. 재기동 후 실제 airport-check 원문·공식 apps 읽기 결과와 보존을 기록한다. apps는 새 CLI 관측이며 live middleware 증거와 구분한다. 이 단계에서 B 자격/범위 입력이나 실제 Notion 요청은 하지 않는다. AT-HNA-06/10은 별도 사용자 단계다.

## 실패·복구와 데이터 경계

- 쓰기 중 오류: 기록된 자기 after stamp와 정확히 일치하는 파일만 기존 바이트로 복구한다. 다른 파일의 복구를 계속하며 외부 편집/모드/경로 변경은 보존·보고한다. 교체는 끝났지만 stamp 관측이 실패한 파일은 unconfirmedFiles로 남겨 자동 덮어쓰지 않는다. 새 관측/RESTORE_READINESS가 필요하다.
- 사후 검사/기동/등록 실패: 실제 실패 코드와 process 상태를 보존한다. 새 host가 살아 있으면 승인된 복구 주기에서 같은 서비스를 한 번 정지하고, stopped·idle·겹침 없음과 최신 fingerprints.restore로 복구한다. 서비스가 이미 멈췄으면 불필요한 stop을 반복하지 않는다.
- restore는 알려진 자기 after만 before로 바꾸며 이미 before는 건너뛴다. 다른 target의 외부 편집은 그대로 두고 안전한 나머지를 복구해 partial_conflict로 보고한다. 외부 편집이나 mixed 상태가 남으면 서비스를 임의 기동하지 않는다. archive/모드/링크가 불안전하면 쓰지 않는다.
- 코드가 before로 복구돼도 캐시된 candidate 등록이 없어졌다는 뜻은 아니다. 복구 후 기존 서비스 정의로 새 process를 기동하고 baseline 등록·채널 복귀·원문 검사까지 확인해야 복구 성공이다. 추가 재기동/등록 실패 시 코드/실행기를 보존하고 보고한다. 최대2주기 이상 자동 반복하지 않는다.
- **DB 상위 선택 저장 전:** scope/자격/데이터가 baseline 이후 그대로임을 확인한 source-only 창에서는8파일 before 복구가 가능하다.
- **DB scope 또는 새 범위 저장 후/미확인:** 옛 app_setup은 pages-only이고 옛 bound search는 선택 ID를 pages 경로로 조회한다. DB ID를 pages로 오해하거나 새 하위 발견 의미를 잃을 수 있어 코드만 자동 롤백하지 않는다. 실행기는 이 dataState를 거부한다. 값을 초기화·축소·확대·자격 복사하지 않고 현재 후보/데이터를 보존한 채 forward fix 또는 사용자 명시 변경의 별도 계획을 받는다.

수집의 미보존7항목은 여전히 sync 차단이다([관측](logs/task03d-2/collection-observation.json)). source-only 자기 코드 복구의 전역 blocker로 쓰지 않는다. 커밋·푸시는 이번 범위 밖이며 전체 제품 완료도 아니다.
