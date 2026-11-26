# 상위 범위·하위 발견 후보 적용/복구 준비

현재는 **단계별 검증 전환·고정8파일 운영 적용 사용자 승인 완료**다. [승인 범위](staged-validation-review.md)를 따른다. 내부 등록 직접 관측은 unavailable로 유지하고 코드·서비스 반영과 실제 기능 확인을 구분한다. 본체 수정은 금지한다. 정상 정지/기동1주기·실패 복구 추가 최대1주기만 허용한다. 현재 readiness는 새로 확인해야 한다.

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

## 승인된 순서와 사후 관측

1. 최신 handoff TASK-03D-3의 이식성 사전 점검과 고정 실행기/manifest/패치/archive 일치를 확인한다. 실제 서비스 identity·기존 plist metadata를 다시 대조한다. 관련 원본 변경·서비스 불명·busy·다른 importer는 적용 전 차단이다.
2. 실제 airport-check 원문, 공식 idle/turn lease0, 동시 쓰기/겹침 없음 증거를 확보한다. 기존 준비 관측을 현재 readiness로 재사용하지 않는다.
3. 기존 서비스만 bootout하고 PID 소멸·재생성 없음·lease0을 확인한다. 최신 apply fingerprint·정지 증거·데이터 불변으로 실제 READINESS를 만들고 고정 실행기로 apply를 한 번 실행한다. 이미 후보면 재적용하지 말고 남은 관측만 수행한다.
4. 8파일 해시/0644·관련 링크/코드 보존·수집 상태 불변을 확인한다. 기존 plist metadata가 같으면 bootstrap/kickstart 각1회로 기동한다. 새 identity·fresh/live·기존 프로필/채널 복귀·원문 airport-check·공식 apps 보존을 확인한다.
5. 공식 identify→status→identify의 같은 PID/start/home 및 answering_pid 결합은 서버 identity 증거다. 내부 handler/schema/budget 등록 증거는 아니다. registration_result 함수에 임의 값을 넣거나 호출하여 성공을 만들지 않는다. 등록 직접 관측은 unavailable로 기록하되 이것만으로 정상 서비스 자동 롤백을 하지 않는다.
6. 결과 명칭은 코드·서비스 반영 확인이다. AT-HNA-06/10 및 다른 사람/컴퓨터의 실제 연결은 별도 미완료로 남긴다. 사용자 선택·자격 입력·실제 Notion 요청을 이번 배포 단계에서 대신 실행하지 않는다.

## 실패·복구와 데이터 경계

코드/기동/검사 등 실제 실패는 원래 종료 코드·관측을 보존한다. 같은 서비스 identity·새 idle/lease0·다른 importer 없음·데이터 불변·자기 after CAS가 확인될 때만 실패 복구 추가 최대1주기를 사용한다. 이미 정지했으면 stop을 반복하지 않는다. 복구 후 before 해시·새 process/채널 복귀·원문 검사를 확인하고 내부 등록 직접 관측은 미확인으로 남긴다. 코드 복구와 전체 기능 복구를 구분한다.

DB/새 범위 저장 후 또는 저장 여부 미확인은 자동 코드 롤백 금지다. 자격/grant/scope를 초기화·축소·확대하지 않는다. 타 작업 편집은 보존하며 mixed/partial conflict 상태를 임의 기동하지 않는다. 서비스 상태/복구 안전 조건 자체가 불명이면 현재 코드·데이터·관측 상태를 보존하고 보고한다. 세 번째 주기·force·fallback·plist 생성/수정은 없다.

등록 unknown 단독 차단/복구 조건은 위 승인으로 대체됐다. 지원하지 않는 등록 직접 검사를 완료했다고 주장하지 않는다. 수집 미보존7항목의 sync 차단, 본체 수정 금지 및 커밋/푸시 별도 절차는 유지한다.
