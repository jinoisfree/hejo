# TASK-03D-2 적용·복구 준비 보고

[확인] 수락 후보의 적용/복구 준비와 수준2 가짜 경로 검증을 마쳤다. [scope-deployment-plan](scope-deployment-plan.md)과 [최종 추가 검토 화면](final-review.md)을 제출한다. 운영 적용 가능/제품 완료라는 판정은 검토 담당에게 남긴다. 실제 제품 후보는 수정하지 않았다.

고정 제품 패치 SHA-256은 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`다. Git HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`은 설치본/격리 후보와 별도다. [manifest](logs/task03d-2/manifest.json)에8파일 before/after·0644·관련 설치20파일·core 계약10파일·설치 링크6개와 공유 lib 링크를 고정했다. 준비에 사용한 canonical 실제 경로와 서비스 식별자는 worktree의 비추적 `.build/task03d-2-local/paths.json`에만 둔다.

## 실제 산출물과 경계

- 실행기: [deploy-scope.py](logs/task03d-2/deploy-scope.py), SHA-256 `910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673`.
- manifest SHA-256: `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`.
- 별도 비추적 archive: `.build/task03d-2-local/scope-code-archive`, before8/after8/metadata1의17파일. 디렉터리0700·파일0600, canonical 설치 root 해시에 바인딩했다. 제품 패치를 임시 after 코드 트리에 적용해 수락된8 after 해시와 Python 구문을 확인한 뒤 보관했다. 운영 설정/자격/명부/DB는 보관하지 않았다.
- 운영에서 실행한 동작은 코드/링크/모드/host 계약 읽기, inspect/prepare/validate뿐이다. 실제 apply/restore용 readiness는 만들지 않았다. apply/restore 호출은 아래 fake fixture에만 있었다.

새 실행기는 고정8파일 외 임의 대상을 받지 않고 manifest 해시를 확인한다. 적용은 before/모드/경로·관련 source/core 해시를 요구한다. 각 target의 inode/mtime/size/hash/mode를 staging/fsync 뒤 교체 직전에 비교한다. 다중 파일 OS atomic transaction이라고 주장하지 않으며 정지·새 importer 없음의 유지보수 창이 전제다.

복구는 알려진 자기 bytes/stamp만 대상으로 한다. 부분 실패에서 한 파일의 외부 편집 때문에 다른 자기 파일의 안전한 복구를 포기하지 않는다. 교체 직후 관측을 확보하지 못한 target은 unconfirmedFiles로 표시하고 덮지 않는다. explicit restore도 외부 target은 보존하고 나머지를 복구한 뒤 partial_conflict를 반환한다. collection 상태/관련 외부 core 변경을 자기 코드 복구의 전역 blocker로 쓰지 않는다. 실제 실패 airport 종료 코드는 그대로 보존하며, restore는 실패 코드 자체로 막지 않는다. archive/path/link·새 stopped/idle/겹침 없음 증거는 복구에도 필요하다.

scope 저장값은 실행기가 읽거나 쓰지 않는다. 준비 창에서 unchanged-since-baseline을 확인한 경우만 복구 가능하며 DB scope 저장/미확인은 거부한다. 옛 app_setup의 page 필터와 bound search의 pages GET 때문에 새 DB ID/새 하위 발견 의미와 호환되지 않을 수 있다. source rollback을 위해 사용자 값을 자동 초기화·축소·확대하지 않는다.

## 등록 수명 조사와 제안한 재시작 범위

[등록 분석](logs/task03d-2/registration-analysis.json)에서 실제 후보 _register_notion/load_api, core의 home별 PluginManager cache·discover/load와 module eviction, gate/CLI 수명을 대조했다. __init__가 바뀌므로 실행 중인 handler/middleware closure는 파일 교체만으로 새 것이 되지 않는다. force reload는 채택하지 않았다.8파일 모두 byte size가 달라 cold import의 기존 bytecode 검증도 구분되며 캐시 정리는 하지 않는다. GateServer는 gateway adapter에 속하고 연결 CLI는 새 프로세스다. 앱 바이너리는 변경하지 않는다.

[공식 runtime 읽기](logs/task03d-2/runtime-observation.json)는 종료0, fresh/live·served profile6·activeAgents0·activeWork=false를 관측했다. 이는 lease/정지/동시성 증거를 갖춘 readiness가 아니다. 서비스 표의 default label PID를 직접 비교한 결과는 일치하지 않았다([첫 관측](logs/task03d-2/service-observation.json)). 이를 무시하지 않고 process 부모 계보와 launchctl 표를 대조하여 gateway 서비스1개를 식별했다([계보 관측](logs/task03d-2/service-ancestry.json)). plist regular 여부와 metadata만 확인했으며 내용·환경·인수는 읽거나 로그에 옮기지 않았다.

계획한 정상 범위는 식별한 **기존 host 서비스1개, 정지/기동1주기**, 실패 복구가 필요하면 추가 최대1주기다. A를 포함한6프로필의 연결은 잠시 내려갔다 돌아온다. 자격/선택/데이터 변경은 없다. source-only 적용 중 새 import를 막기 위해 host를 먼저 정지하며, 다른 importer나 busy/unknown이면 실행하지 않는다.

공식 gateway start/restart의 plist 재생성/refresh 부작용을 확인하여 기존 service target에 대한 bootout/bootstrap/kickstart만 제안했다. 대상/기존 plist는 로컬 설정에 묶으며 새 정의 생성/편집·force/kill·detached fallback·다른 작업 중지는 없다. raw 명령도 **현재는 미실행**이며 새로운 최종 검토/운영 승인 대상이다. 이전0회 승인을 재사용하지 않는다. 복구 후에도 새 PID와 baseline 등록·채널 복귀/검사를 확인해야 한다. 새 CLI의 plugins/apps 목록만으로 이미 실행 중인 host의 middleware 등록을 입증했다고 보지 않는다. 공식 host 등록 관측이 불가하면 그 제한을 보고한다.

## 명령과 실제 증거

명령의 WORKTREE/LOCAL_PATHS는 로컬 경로 인수다. 공개 로그에는 실제 경로 대신 논리 이름을 썼다.

| 명령 | 실제 결과 | 증거 |
| --- | --- | --- |
| `python3 -B logs/task03d-2/deploy-scope.py inspect --config LOCAL_PATHS` | 종료0, 설치8 BASELINE·모드0644·관련/host 기준 일치 | [inspect-current](logs/task03d-2/inspect-current.json) |
| `python3 -B logs/task03d-2/deploy-scope.py prepare --config LOCAL_PATHS` | 최종 종료0, 별도17파일 archive 생성·sourceWrites0 | [prepare-current](logs/task03d-2/prepare-current.json) |
| `python3 -B logs/task03d-2/deploy-scope.py validate --config LOCAL_PATHS` | 최종 실행기에서 종료0, archive hash/mode/root/manifest 일치 | [validate-current](logs/task03d-2/validate-current.json) |
| `python3 -B logs/task03d-2/test-deploy.py WORKTREE` | 최종 종료0,20개 시험 통과 | [executor-test-run](logs/task03d-2/executor-test-run.json), [원문 stderr](logs/task03d-2/executor-test.stderr.log) |
| 공식 runtime metadata 읽기·launchctl managername/list 표·`ps -p OBSERVED_PID -o ppid=` | 각각 종료0, 읽기만 수행 | 위 runtime/service 관측 |
| collection git status 읽기 | 종료0, 미보존7항목·sync 차단 유지 | [collection-observation](logs/task03d-2/collection-observation.json) |

20개 시험은 round trip/idempotence, fake CLI apply/restore, readiness 없음·busy/unknown/겹침·다른 source/service proof·stale/future/hash/context, target hash/mode/심볼릭 링크·root alias, archive mode/payload/extra/root binding, 무관 collection 보존, 관련/core 변경 시 적용 거부/자기 복구 유지, DB/unknown data 복구 거부, 실제 실패 코드의 복구 허용, 부분 실패 자동 복구, 외부 편집 보존과 나머지 복구, staging 뒤 CAS 거부, 교체 뒤 관측 미확정, 그리고 계획한 cold start/등록 실패/복구 뒤 재등록의 상태 구분을 포함한다.

서비스 상태 시험은 **가짜 서비스의 loaded code snapshot/정지/기동 순서와 실패 상태**를 검증한다. 실제 gateway/launchd를 실행하거나 core의 실제 서비스 성공을 대역으로 주장하지 않는다. 이번 실행기 시험은 Python unittest와 fake 디렉터리만 쓰며 제품 수락90/회귀474를 재실행하지 않았다. R1 후보13파일 해시와 검토15의90개 수락 증거는 보존해 재사용한다.

최초 prepare 종료2는 입력 collection 경로 alias가 canonical root가 아니라는 거부였다([기록](logs/task03d-2/prepare-attempt01.json)). 로컬 설정의 core/collection을 실제 canonical 경로로 정규화하고 원래 입력 alias도 로컬에 남겼다. source/manifest/제품 후보를 바꾸거나 경로 검사를 우회하지 않았고 이후 prepare/validate가 통과했다. executor 초기17개 시험과 후속20개 시험 로그도 별도 시도로 보존했다.

## 보존·미완료·검토 반환

기존571개 산출물 중 명시적으로 갱신한 final-review.md의 원문은 [보존본](logs/task03d-2/final-review-before.md)에 그대로 남겼다. 그 외 기존 문서/증거, 설치539코드, 수락 후보13파일·고정 패치, 기존 archive13+3개 및 수락 명세는 감사로 대조한다. 실제 설치 before와 새 archive17파일의 검증 및 증거/문서 검사는 별도 로그로 제출한다. 기존 수집 미보존7항목의 sync 차단은 source-only 복구와 분리했다.

[미실행] 운영 apply/restore·실제 readiness 생성·airport-check 반복·실제 apps/Notion API·실계정/비밀 조회·자격/범위 입력·서비스 정지/기동/재등록·앱 재시작·sync·개인자료 정리·커밋·푸시. 현재 재시작/재등록 실행은0회다. AT-HNA-06/10과 실제 host 등록·운영 복구 성공, 최종 추가 검토/승인·Git 반영은 남아 있다. 계획 담당은 이 준비서·고정 실행기·실제 변경본과 가짜 시험을 검토한 뒤 구체 운영 인계를 판단해야 한다.

최종 감사 `python3 -B logs/task03d-2/check-evidence.py WORKTREE`는 종료0이었다. 설치539·기존570개 무변경 산출물과 final-review 원문 보존, 후보13·수락 명세·기존 archive16·신규 archive17, 모드/링크/수집 상태·Git HEAD/diff/status를 확인했다([evidence-check](logs/task03d-2/evidence-check.json)). 신규 문서/증거 구문·지정 개인값 패턴·로컬 링크 검사는 `python3 -B logs/task03d-2/check-documents.py`로 수행했다([document-check](logs/task03d-2/document-check.json), [산출물 해시](logs/task03d-2/artifact-hashes.json)).
