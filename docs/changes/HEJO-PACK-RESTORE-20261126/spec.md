# HEJO-PACK-RESTORE — 앱 연결이 직원 도구 묶음을 꺼 버리는 문제

- 판: 7판(사용자 결정: 동시 작업 변경과 함께 재시작; 2026-11-26, 계획 검증 PR-01~06 + 구현 보고 3회 반영([verdict.md](verdict.md) 1~3회차), [plan-review.md](plan-review.md)) / 상태: 사용자 확인 대기 / 위험도: 일반
- 기준: hejo `16e2630`, 운영 저장소 `87ab7cba4132667429641699cb1411e38c2cbe76`
- 실제 대상 프로필·로그 위치: 비공개 `<운영 저장소>/docs/changes/HEJO-PACK-RESTORE-20261126/ops-targets.md`. 이 문서는 역할 이름(대상 A 등)만 쓴다.
- 계기: hejo에서 일정 담당 직원(대상 A)에게 맡긴 일정 등록이 실패(2026-11-26). 11/24·11/25에도 같은 증상.

## 0. 칸 점검표

| 항목 | 값 |
|---|---|
| 칸 | 시설(team-kit `hermes_facility`): 직원 설정 조립 `config_assembly.py`, 앱 연결 `app_connect.py` |
| 원본 | 설치 때 고른 도구 묶음 = 직원 프로필 `config.yaml`의 `plugins.entries.{team-kit,team-delegation}.settings.packs.enabled`. 앱 연결 = 사장 명부 `owner/team.yaml`의 `agents.<직원>.apps` |
| 쓰기 주체 | `packs.enabled`: 설치(`install_support.py` → `assemble_config(packs=…)`)만. 앱 연결은 기존 목록이 있을 때 `derived_settings`로만 덧붙인다 |
| 수명 | 설치 때 생기고 업데이트 때 보존. 목록이 없으면 "모든 묶음 켬"(옛 설치, `pack_selection.py` docstring) |

hejo 저장소(`gate/`)는 바꾸지 않는다. 고칠 곳은 운영 저장소의 team-kit이며 운영 저장소 규칙(원본 = 실행 파일 `~/.hermes`, `./sync`, `./airport-check`)을 따른다.

## 1. 현황(확인한 사실)

1. [확인] 계기 스레드 기록: 일정 조회는 성공했고, 직원이 없는 도구 `tool_call`을 불러 실패했다. 직원 답: "`personal_work_bundle`도 열려 있지 않습니다".
2. [확인] 대상 A의 첫 요청 도구 기록(team-kit `prompt_probe.py`가 llm_request에서 실제 요청의 도구 이름을 남김): 11/22 17시 세션까지 hejo 요청에 `personal_work_bundle` 등이 있었고, 11/23 0시 세션부터 2026-11-26까지 모든 hejo 세션에서 빠졌다(도구 67 → 56). 빠진 것: `linked-work` 묶음 11개(`common_work_create/get/link/complete`, `knowledge_ref_link/get/unlink`, `mail_work`, `linked_work_read`, `personal_work_bundle`, `personal_work_rollback`)와 `diagnosis` 묶음의 `team_diagnosis_request`. 합계 12개(이하 "복구 도구 12개").
3. [확인] 도구 등록은 `pack_selection.scoped_context()`(team-kit `__init__.py:1255`, team-delegation `__init__.py:2442`)를 거친다. `packs` 설정이 없으면 그대로 통과하고, 목록이 있으면 목록(과 그 `requires`)에 없는 묶음의 도구를 등록하지 않는다(`PackContext.register_tool`).
4. [확인] 실행본으로 계산한 대상 A의 `packs` 값: `['notes','native-tools','files-docs','calendar','mail','notion']`. `linked-work`·`diagnosis`·`sns`·`mac-apps`·`ego-browser`·`cctv`가 없다. 다른 직원 3명의 설정에도 `packs` 목록이 있지만 값이 서로 다르고 생긴 시점도 다르다(4판 정정, 아래 5항). 직원 1명과 루트에는 없다.
5. [확인] 대상 A의 두 목록은 운영 저장소 `340b8274`(2026-11-22 16:57, 실행본 수집 커밋)에서 처음 나타난다. 그 부모 커밋에는 없었다(= 모든 묶음 켬). 다른 직원 3명의 목록은 각각 11/10·11/10·11/22의 더 이른 커밋부터 있었고, 값도 대상 A와 다르다(비공개 증거 `packs-origins.log`). 3판의 "네 직원 모두 340b8274에서 같은 목록"은 틀렸다. 세 목록이 설치 선택인지 앱 연결 결함으로 생긴 것인지는 [미확정]이다. 관찰된 도구 손실도 없어 이 작업에서 건드리지 않는다(12항).
6. [확인] `packs` 목록을 새로 만드는 코드는 `config_assembly.assemble_config()` 98~104행 한 곳이다. `packs` 인자나 `app_settings`가 있으면 `setdefault('packs',{}).setdefault('enabled',[])`로 목록을 만들고 인자의 묶음을 붙인다. `app_connect.py` 431~441행은 앱 연결·해제 때 연결된 앱이 속한 묶음만 모아 이 인자로 넘긴다. 그래서 목록이 없던(모두 켠) 직원에게 앱 연결을 한 번 하면 앱 묶음만 든 목록이 생기고, 앱과 무관한 묶음이 꺼진다.
7. [확인] 런타임에서 앱 묶음을 붙이는 경로가 따로 있다: `app_registry.derived_settings()` 183~190행은 기존 목록이 있을 때만 연결된 앱의 묶음을 붙인다. 앱별 도구는 `AppContext.register_tool`의 `tool_granted()`가 앱 연결 여부로 따로 막는다.
8. [확인] 설치 도구(`starter-templates/install_support.py` 100~104행)는 `assemble_config(packs=v['packs'])`로 설치 때 고른 묶음을 넘긴다. 이 경로는 바뀌지 않아야 한다.
9. [확인] 11/22 17:42 이후 게이트웨이 재시작이 여러 번 있었고, 그 뒤 대상 A의 첫 hejo 세션이 11/23 0시다(`gateway-starts.log`).
10. [미확정] 11/22 어느 앱 연결이 목록을 만들었는지(hejo 연결 관리 화면 또는 CLI). 고치는 방법에는 영향이 없다.
11. [미확정] 직원이 `calendar_direct_mutation`을 바로 부르지 않고 없는 `tool_call`을 부른 이유. 대상 A의 일정 쓰기 지시가 `personal_work_bundle`을 쓰라고 하는데(`owner_context.py` 실행 도구 목록) 그 도구가 사라지자 모델이 길을 잃은 것으로 본다[가정]. AC-06(다)(사장 재요청 세션의 실제 호출·일정 생성)로 확인한다.
12. [미확정] 다른 직원 3명의 기존 `packs` 목록이 의도한 설정인지는 확인하지 못했다. 정리할지는 사용자 결정이 필요한 후속 일이며 이 작업 범위가 아니다.
13. [확인] 루트 설정은 계획 재시작 알림을 억제한다. 이때 본체는 재시작마다 `gateway.error.log`에 `WARNING gateway.run: Dedicated gateway_restart notification was not delivered`를 남긴다(과거 77건, 비공개 증거 `restart-warning-history.log`, `restart-preflight-initial.log`).
14. [확인] team-kit·team-delegation 전체 시험은 격리 홈에서 기준 커밋부터 실패가 있다(운영 프로필 구조를 전제한 기존 시험). 후보와 기준을 같은 환경에서 대조하면 새 실패·오류 노드는 0이다(비공개 증거 `full-suite-comparison.log`).
15. [확인] 루트 설정에서 Telegram 플랫폼이 꺼져 있어, 본체는 재시작마다 `WARNING gateway.config: Platform 'telegram' is explicitly disabled ...` 경고를 남긴다. 이 작업 전부터(2026-11-26 08:50·09:01·11:08 재시작) 있었다. 변경 없는 코드로 한 롤백 재시작에서도 같은 문장이 나왔다(비공개 증거 `resume/telegram-warning-history.log`, `rollback-error-added.log`). 이 작업과 무관하며 HEJO-TELEGRAM-REMOVE 쪽 사안이다.
16. [확인] 본체에는 연속 재시작 보호가 있다. 직전 게이트웨이 시작들 사이 간격이 모두 300초 이하로 3번 이어지면 `WARNING gateway.run: Restart-loop breaker TRIPPED ...`를 남긴다. 그리고 중단된 세션의 자동 재개를 건너뛴다(그 세션은 다음 사용자 메시지에서 이어짐). 보완 2회차 적용 재시작(11:33)이 11:29·11:30 재시작에 이어져 이 경고가 났다. 300초를 넘겨 기다린 롤백 재시작에서는 나지 않았다(비공개 증거 `resume2/restart-error-added.log`, `rollback-cooldown.log`).

## 2. 문제와 목표

- 문제: 사장이 hejo에서 대상 A에게 일정·메모 등록을 맡기면 쓰기 묶음 도구가 등록되지 않아 아무것도 만들지 못한다. 앱을 연결하거나 해제할 때마다 같은 일이 다른 직원에게도 생길 수 있다.
- 목표: 앱 연결·해제가 설치 묶음 목록을 새로 만들지 않는다. 대상 A에게 11/22 결함으로 생긴 목록을 지워 그 전 상태(모두 켬)로 되돌린다. 대상 A의 hejo 요청에 복구 도구 12개가 다시 실린다.

## 3. 요구·수락 기준

- REQ-PR-01 앱 연결은 설치 묶음 목록을 만들지 않는다.
  - AC-01: `packs`가 없는 설정에 `assemble_config(packs=(), app_settings=<packs 없는 값>)` → 결과의 두 플러그인 설정에 `packs` 키가 없다. 나머지 `app_settings` 값은 그대로 들어간다.
  - AC-02: `packs`가 없는 임시 직원에게 `app_connect`로 앱을 연결했다가 해제한다. 앱은 기존 `test_app_connect.py`의 가짜 어댑터를 쓰는 `com.apple.mail`과 `notion.id`(쓰기 범위 값 `["시험범위"]`)다. 연결 직후와 해제 직후 각각:
    - (가) 그 직원 `config.yaml`에 `packs` 키가 없다.
    - (나) 명부 `apps`에 연결 직후엔 그 앱이 있고, 해제 직후엔 없다.
    - (다) 앱별 설정. `com.apple.mail`: 연결 직후 `team-delegation.settings.gmail.mail_app_enabled == true`, 해제 직후 `false`. `notion.id`: 연결 직후 `team-kit.settings.notion`에 `enabled: true`, `token: NOTION_API_KEY`, `full_api: true`, `writable: ["시험범위"]`가 있고, 해제 직후 `enabled: false`다.
    - (라) 같은 시나리오를 기준 커밋 코드로 돌린 결과와 비교하면 저장된 설정·명부·금고의 차이가 `packs` 키뿐이다.
- REQ-PR-02 설치 묶음 목록과 명시 목록은 그대로 동작한다.
  - AC-03: `assemble_config(b'', packs=['notes'])`와 기존 목록이 있는 설정의 결과가 기준 커밋과 같다(기존 `test_config_assembly.py`를 기대값 수정 없이 통과).
  - AC-04: 명시 목록 `['notes']`가 있는 임시 직원에게 `com.apple.iCal`(묶음 `calendar`)를 연결하면 저장된 두 목록이 `['notes','calendar']`다(기존 목록 뒤에 붙음, `derived_settings` 경로). 빠진 묶음 0개.
- REQ-PR-03 이미 생긴 잘못된 목록을 지운다.
  - AC-05: 실행본 대상 A `config.yaml`에서 `plugins.entries.team-kit.settings.packs`와 `plugins.entries.team-delegation.settings.packs`만 사라진다. 변경 전 사본과 파싱 비교하면 그 두 키 말고 차이 0.
  - AC-06: 재시작 뒤 확인.
    - (가) 등록 비교: 같은 읽기 전용 등록 덤프 방법(운영 저장소 `docs/changes/PATH-NFC-20261122/impl-report.md`의 "6개 프로필 등록 도구 전후 diff" 방식)으로 변경 전과 재시작 후 6개 프로필(루트·직원 5명)의 등록 도구를 잰다. 빠진 도구 0개. 대상 A는 복구 도구 12개가 더해진다. 나머지 프로필은 더해지는 도구만 허용한다.
    - (나) 요청 구성: 재시작 뒤 사장이 시작한 대상 A의 hejo 세션의 첫 요청 기록(`prompt_first_calls.jsonl`, 실제 요청 관측)에 복구 도구 12개가 모두 있다. 같은 세션의 `team_delegation.personal ... offered tools` 줄에 `personal_work_bundle`과 `personal_work_rollback`이 있다.
    - (다) 실제 쓰기: 같은 세션에서 사장이 보낸 일정 등록 요청에 대해 ① 직원이 `personal_work_bundle`(또는 일정 쓰기 지시가 허용한 쓰기 도구)을 실제로 호출했고 그 호출이 성공으로 끝났다(`agent.log`의 `tool ... completed`, 같은 세션에 `does not exist`·`returned error` 줄 없음). 사장 승인 단계가 있으면 사장이 승인한 뒤의 결과로 본다. ② 일정 읽기 도구(EventKit 조회, 읽기 전용)로 요청한 날짜·시각·제목의 일정이 1건 있다.
    - (나)·(다)는 사장이 대상 A에게 새 요청을 보내야 관측된다. 그 전에는 "관측 대기"로 기록한다. 이 동안 판정은 "부분 완료"이며 complete를 내지 않는다. 에이전트가 메시지를 대신 보내지 않는다.
- REQ-PR-04 운영 확인.
  - AC-07: 재시작 뒤 새 게이트웨이 프로세스의 시작 시각이 플러그인 파일 수정 시각보다 늦다. `gateway.log`에 재시작 이후 hejo 문·iMessage(photon)·Slack 연결 줄이 있다(13개 연결: hejo 6·Slack 6·photon 1). `gateway.error.log`의 재시작 이후 새 줄은 "기준 재시작 경고"에만 속하고, 각 문장은 최대 1번이다. 그 밖의 새 줄(WARNING·ERROR·Traceback)은 0이다. 기준 재시작 경고는 이 작업의 변경이 없는 코드로 한 마지막 재시작에서 나온 오류 로그 줄의 문장(시각 제외)이다. 2026-11-26 롤백 재시작에서 관측한 두 문장(사실 13의 알림 미발송 경고, 사실 15의 Telegram 비활성 경고)이다. 재시작 전에 이 목록을 증거로 고정한다. 알림 억제·Telegram 설정은 바꾸지 않는다(운영 저장소 AGENTS.md 149~150행).
  - AC-07 전제(재시작 간격): 적용 재시작과 롤백 재시작 모두, 직전 게이트웨이 시작(`gateway-starts.log` 마지막 줄 또는 본체 연속 재시작 기록) 뒤 300초를 넘겨 기다린 다음 실행한다(사실 16). 기다린 시각과 직전 시작 시각을 증거에 남긴다. 이 전제를 지켰는데도 기준 목록 밖 새 줄이 나오면 롤백하고 재시도하지 않는다. 그 줄을 보고하고 멈춘다.
  - AC-08: (가) 관련 시험(`test_app_connect.py`·`test_config_assembly.py`)이 종료 0이다. (나) team-kit·team-delegation 전체 시험을 기준 커밋과 같은 격리 환경에서 돌려 실패·오류 노드를 대조하면 후보에만 있는 노드가 0이다. 전체 종료 0은 요구하지 않는다(사실 14). (다) `./airport-check` 종료 0, `./sync` 토큰 경고 없음.

## 4. 설계

- 바뀐 뒤 책임: 설치 묶음 목록은 설치만 만든다. 앱 연결은 기존 목록이 있을 때만 `derived_settings`를 통해 앱 묶음을 붙인다(한 경로). 앱별 도구 차단은 지금처럼 `tool_granted`가 한다.
- 변경 1(`config_assembly.assemble_config`): `packs` 인자가 비어 있으면 `packs` 키를 만들거나 건드리지 않는다. `app_settings` 적용과 플러그인 `enabled: true` 처리는 그대로. docstring에 "packs는 설치 선택만"을 한 줄로 적는다.
- 변경 2(`app_connect.py`): 연결된 앱의 묶음을 모아 `packs=`로 넘기는 계산을 없앤다. 기존 목록이 있으면 `derived_settings`가 같은 값을 `app_settings`에 담아 저장하므로 결과가 같다(AC-04).
- 변경 3(실행본 정리): 대상 A 설정에서만 두 `packs` 키를 지운다. 다른 직원 3명의 설정은 바꾸지 않는다(사실 5·12). YAML 주석·순서를 보존한다(해당 블록 줄만 삭제).
- 기존 경로 판정: `app_connect`의 묶음 계산 = 제거(같은 일을 `derived_settings`가 함, 사실 7). `assemble_config`의 `packs` 인자 = 유지(설치 경로가 씀).
- 변경 성격: 의미 변경(앱 연결이 더 이상 묶음 목록을 만들지 않음). 비교: AC-02(라) 기준 커밋 대조, AC-03 기존 시험 무수정 통과, AC-06(가) 등록 전후 diff.

### 대안

- 대안 A(기각): `pack_selection`이 앱과 무관한 묶음은 목록과 상관없이 켠다. 설치 때 일부러 끈 묶음까지 켜져 설치 선택의 의미가 깨진다.
- 대안 B(기각): 목록을 새로 만들 때 앱과 무관한 묶음을 미리 채운다. 나중에 새 묶음이 생기면 다시 빠진다. 또 지금 네 목록이 설치 선택인지 앱 연결이 만든 것인지 구분할 수 없어 복구가 추측이 된다.
- 채택: 쓰는 곳을 하나(설치)로 줄이고 잘못 생긴 목록을 지운다. 11/22 이전 동작과 같아지고 새 설정 키가 없다.

## 5. 위험도·롤백

- 위험도 일반: 버그 수정, 되돌릴 수 있는 설정 변경. 승인 경계(쓰기 도구의 사장 승인)·명부·비밀값은 바꾸지 않는다. 다시 켜지는 도구는 11/22까지 쓰던 것이다.
- 운영 영향: 게이트웨이 재시작 1회로 hejo·Slack·iMessage 응답이 잠시 멈춘다. 처리 중인 턴과 다른 작업의 미커밋 플러그인 변경이 없을 때 한다.
- 변경 전 사본(첫 단계): 이 작업이 고칠 실행본 파일을 모두 비공개 백업 폴더 `~/.hermes/backups/pack-restore-<시각>/`에 복사하고 sha256을 `SHA256SUMS`로 남긴다. 대상은 `config_assembly.py`·`app_connect.py`, 네 직원 `config.yaml`(1차 구현이 이미 만든 사본을 그대로 쓴다. 바꾸는 설정은 대상 A뿐이다), 수정할 기존 시험 파일(예: `test_config_assembly.py`·`test_app_connect.py`)이다. 작업 중 새로 만든 실행본 파일(새 시험 등)은 만들 때마다 같은 폴더의 `NEW_FILES`에 경로를 적는다. 사본에 없는 기존 파일을 고쳐야 하면 고치기 전에 사본과 `SHA256SUMS`에 추가한다. 백업 경로와 파일 목록을 impl-report에 적는다(개인 경로는 운영 저장소 작업 폴더에).
- 커밋 범위 일치: ⑧의 커밋 파일 집합은 (사본 대상 중 실제로 바뀐 파일의 저장소 사본: 모듈 2개·`test_app_connect.py`·대상 A 설정) ∪ (`NEW_FILES`의 저장소 사본)과 같아야 한다. 사본에 있지만 바꾸지 않은 다른 직원 설정 3개는 해시가 사본과 같아야 한다. 다르면 커밋하지 않고 보고한다.
- 동시 작업 대기(6판 보충): 재시작 직전에 실행본의 작업 밖 추적 플러그인 파일이 저장소 사본과 다르면(다른 작업의 미커밋 변경), 재시작하지 않는다. 이 작업이 디스크에 올린 변경(모듈 2개·시험 1개·대상 A 설정)을 사본으로 되돌려 두고, 실행 중 코드와 디스크를 같게 맞춘다. 그래야 다른 작업의 재시작에 검증 안 된 변경이 섞이지 않고, 서로를 '작업 밖 변경'으로 막는 교착도 생기지 않는다. 작업 밖 차이가 0이 된 뒤 ①부터 다시 한다.
- 동시 작업 예외(2026-11-26 사용자 결정, 7판 보충): 다른 작업 HEJO-TEST-BASELINE의 미커밋 실행본 변경은 사용자 결정에 따라 이 작업의 재시작에 함께 실린다. 이 변경은 16개 파일이고, 그중 제품은 Notion 도구 설명 축약 1개다. 대상 목록은 운영 작업 폴더 `evidence/resume4/remaining-plugin-paths.txt`다. 재시작 직전에 그 16개 파일의 sha256을 `foreign-frozen.sha256`으로 고정한다. 작업 밖 차이 집합이 정확히 그 16개이고 해시도 같을 때만 재시작한다. 파일이 더 생기거나 해시가 달라지면 멈추고 '동시 작업 대기'를 따른다. 이 파일들은 커밋하지 않는다. 롤백할 때도 건드리지 않는다.
- 순서: ① 사본 → ② 코드 변경·시험(AC-01~04·08 중 시험) → ③ 설정 정리(AC-05) → ④ 등록 덤프(AC-06(가) 변경 전 값은 ① 직후 미리 잰다) → ⑤ 재시작 → ⑥ AC-06(가)·AC-07 확인 → ⑦ `./sync`와 `./airport-check` → ⑧ `git commit --only`. 커밋은 ⑥이 통과한 뒤에만 한다.
- 롤백 조건: AC-06(가) 실패(빠진 도구가 있거나 대상 A의 복구 도구 12개 중 하나라도 없음), AC-07 실패, 또는 커밋 뒤 AC-06(나)가 관측되어 실패(요청에 12개가 실리지 않음). AC-06(나)는 통과했는데 (다)만 실패하면(도구는 실렸으나 없는 도구 호출·쓰기 실패·일정 없음) 롤백하지 않는다. 롤백하면 도구가 다시 빠질 뿐이기 때문이다. 판정은 부분 완료로 두고, 사실 11(모델 호출 경로)을 새 작업으로 진단한다.
- 롤백 절차:
  - 커밋 전(⑥에서 실패): 사본의 모든 파일(모듈·설정·기존 시험)을 원래 실행본 경로로 복사하고 `NEW_FILES`의 실행본 파일을 지운다 → `shasum -a 256 -c SHA256SUMS` 일치 확인 → 운영 저장소 AGENTS.md 149~151행 절차로 게이트웨이를 재시작한다 → 등록 덤프가 ①의 변경 전 값과 같은지, AC-07 기준 로그를 확인한다. 커밋은 만들지 않는다.
  - 커밋 뒤(AC-06(나) 실패): ⓐ 사본의 모든 파일(모듈·설정·기존 시험)을 실행본으로 복원하고 `NEW_FILES`의 실행본 파일을 지운다 → ⓑ `shasum -a 256 -c SHA256SUMS` 일치, `NEW_FILES` 경로 부재 확인 → ⓒ 게이트웨이 재시작·등록 덤프가 ①의 값과 같은지·AC-07 로그 확인 → ⓓ `./sync` → ⓔ 작업 커밋의 경로 목록(`git show --name-only <작업 커밋>`)에 대해 `git diff <작업 커밋>^ -- <그 경로들>`이 비어 있는지 확인한다(= 작업 커밋 전체의 역변경과 같음. 새 시험 삭제·수정 시험 복원 포함) → ⓕ 그 경로들만 `git commit --only`로 되돌림 커밋. 그 경로 밖의 sync 변경은 이 커밋에 넣지 않는다. 푸시는 사용자 승인으로만 한다.
- 증거 수준: AC-01~04·08 = 2(임시 `HERMES_HOME` 시험). AC-05·AC-06(가)·AC-07 = 3(실행 게이트웨이 관측). AC-06(나)·(다) = 4(사장이 시작한 실제 세션 관측).

## 6. 작업

- TASK-01(운영 저장소, 단일 작업): 5절 순서 ①~⑧. 병렬 갈래: 없음(갈래 3개 미만: 코드 2파일 → 설정 정리 → 재시작이 순서로 이어짐).
- 완료 판정: AC-01~05·06(가)·07·08 통과 + 커밋까지면 "부분 완료(AC-06(나)·(다) 관측 대기)". 사장 재요청 세션에서 (나)와 (다)가 모두 확인되면 완료. (나)만 확인되면 부분 완료이고, (다) 실패는 새 진단 작업으로 넘긴다.
- 현재 명세 반영: 묶음 목록 규칙의 원본은 `pack_selection.py` docstring("existing hosts without this setting are unchanged")이며, 이번 변경으로 코드가 그 문장에 맞춰진다. 변경 1의 docstring 한 줄 외에 새 명세 문서는 만들지 않는다.
