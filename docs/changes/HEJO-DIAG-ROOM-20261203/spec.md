# HEJO-DIAG-ROOM 명세·설계·인계

- 2판 · 상태: 초안 · 2026-12-03 · 사용자 결정: "안내만 바로잡기"(허용 방은 그대로, 안내를 hejo 실제와 맞춤), "흑우에 진단 도구함 켜기"(TASK-01 진단 뒤, [verdict](verdict.md) 1회차)
- 앞선 작업: [HEJO-CLICK-PROOF](../HEJO-CLICK-PROOF-20261202/verdict.md)의 후속 후보 2개.
  - 직원 기억의 '버튼 승인 실패' 메모는 [HEJO-MEMO-TIDY](../HEJO-MEMO-TIDY-20261203/verdict.md)가 이미 고쳤다(완료). **이 작업에서 다시 하지 않는다.**
  - 이 작업은 남은 하나인 "진단 요청" 안내를 다룬다.
- 실제 대상(직원 id·방 id·로그 시각): 운영 저장소 `docs/changes/HEJO-DIAG-ROOM-20261203/ops-targets.md`
- 기준: 운영 저장소 main `9ba92feeff62ea2e906f3cef998c160545a66835`. 실행 원본의 `team-kit/__init__.py`·`lib/hermes_packs/diagnosis/diagnosis_requests.py`가 이 커밋과 바이트가 같다(2026-12-03 확인).
- 위험도: **일반**(도구 설명·거부 문구, 등록 조건 진단). 허용 방(권한)은 바꾸지 않는다. 서버 적용 때 게이트웨이를 1회 다시 시작한다(사용자 승인 필요, TASK-02).

## 0. 칸·원본·쓰기 주체·수명

| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 진단 요청 도구 설명·거부 문구·허용 방 판정 | 공항 시설·기본 선반(team-kit) | `<HOME>/plugin-store/team-kit/lib/hermes_packs/diagnosis/diagnosis_requests.py` | 개발 | 갱신 때 교체 |
| 진단 요청 도구 등록 | 같은 칸 | `<HOME>/plugin-store/team-kit/__init__.py`(등록 블록) | 개발 | 갱신 때 교체 |
| hejo 허용 방(역할별 방) | 금고 | 사장 금고의 hejo 방 값(`delivery.target`) | 사장 | 이번에 바꾸지 않음 |
| 방 제목 | 공용 창고 | 문 기록장 | 문 | 이번에 바꾸지 않음 |

점검표(ARCHITECTURE 8절):
1. 새 칸·두 번째 원본 없음. 허용 방 판정은 `request_channels` 한 곳에 있고, 설명문도 그 결과로 만든다.
2. 시설이 사장 칸(금고)을 쓰지 않는다. 읽기만 한다.
3. 갱신: 파일 교체 + 재시작. 롤백: 백업 복원 + 재시작.
4. 개인값: 코드·시험에 실제 이름·방 id를 넣지 않는다(명부·금고에서 읽는다).
5. 다른 공항에서도 같은 코드로 동작한다.

## 1. 현황 [확인]

1. 메일 담당 직원은 실패 보고에서 "이 DM에서는 <진단 담당>에게 진단을 요청할 수 없습니다. <자기 이름>방이나 <사장 이름>-world 스레드에서 다시 말씀해 주시면…"이라고 안내했다(12-03 08:22). 고객 담당 직원은 학습 보고 실패에서 "<진단 담당>에게 진단 요청할까?"를 선택지로 냈다(11-30, 12-03 09:36).
2. 도구 설명문 `DESCRIPTION`(`diagnosis_requests.py` 52행)은 Slack 문구("<<customers_name>>방이나 #<<owner_label_lower>>-world의 소유자 스레드에서만")다. 등록할 때(`__init__.py` 1440~1448행) 이 설명을 공항의 전송 스위치와 관계없이 쓴다.
3. 실제 hejo 판정(`diagnosis_requests.py` 254~264행, `request_channels(profile, 'hejo')`)은 요청자 역할의 방 **하나**(고객 담당 = `customer_room`, 업무 담당 = `work_room`)만 허용한다. 사장 공통 방·학습 보고 방은 허용되지 않는다. 거부 문구는 영어("An authenticated owner message in the requester's hejo room is required")다.
4. 고객 담당 직원에게는 이 도구가 **등록돼 있지 않다**. 11-30 08:43 그 직원의 `tool_search`에서 "team diagnosis request"를 찾았지만 일치 항목이 0이었다(team-kit 도구 25개). 로그 전체에서 그 직원의 `team_diagnosis_request` 호출은 0건이다. 설정은 `diagnosis_request.enabled: true`다. 등록 조건(`team.has_access(…,'customers','work')`, 설정 켜짐, `requester in REQUESTERS`) 중 어느 것이 거짓인지는 **[미확정]**이다(TASK-01이 진단).
5. 그 직원 기억에는 "실패 보고 후 <진단 담당> 진단 요청 제안" 메모가 두 줄 있다. 도구가 등록되면 이 메모는 자기 방에서는 맞는 말이 된다. 이번 작업에서는 고치지 않는다.

## 2. 요구와 수락 기준

**REQ-DR-01 hejo 공항에서 진단 요청 안내는 실제 허용 방과 같다.**
- AC-01: 전송 스위치가 hejo인 공항(`delivery.platform(home) == 'hejo'`)에서 등록하는 `team_diagnosis_request` 설명문은 다음을 지킨다.
  - Slack 채널 문구(`#…-world`, "…방이나")가 없다.
  - 허용 방 하나를 사장이 알아볼 이름으로 적는다. 방 이름은 새 원본을 만들지 말고 기존 읽기 경로로 얻는다. 없으면 "<직원 표시 이름>의 기본 방"으로 적는다. 구현 담당이 이름 출처를 보고한다.
  - "그 방이 아닌 곳에서는 진단 요청을 선택지로 내밀지 않는다. 필요하면 '그 방에서 말씀하시면 진단을 요청할 수 있다'고만 안내한다"는 뜻의 문장이 있다.
  - Slack 공항의 설명문은 지금과 바이트가 같다.
- AC-02: hejo에서 허용 방 밖이거나 사장 원본이 확인되지 않아 거부할 때, 문구는 한국어이고 허용 방 이름(AC-01과 같은 출처)을 담는다. 예외 종류와 거부 조건은 바뀌지 않는다.
- AC-03(권한 불변): `request_channels`·`handle`·야간 일괄 판정의 허용 판정 결과는 기준과 같다(같은 입력 → 같은 허용/거부).

**REQ-DR-02 고객 담당 직원에게 도구가 등록되지 않는 원인을 확정하고, 설정 의도대로 등록되게 한다.**
- AC-04(진단): 임시 홈·가짜 명부·가짜 금고로 등록 블록을 재현하고, 실제 서버에서는 읽기 전용으로 확인해 등록 조건 셋 중 무엇이 거짓인지 보고한다. 실제 금고·비밀 파일을 열지 않고, 값을 출력하지 않는다. 판정은 참/거짓과 근거 줄만 적는다.
- AC-05(진단 결과, 확정): 원인은 고객 담당 직원 설정 `plugins.entries.team-kit.settings.packs.enabled`에 `diagnosis`가 없어서 `PackContext.register_tool`이 거부한 것이다. 코드 결함이 아니다.
- AC-06(설정, 사장 승인 2026-12-03): 고객 담당 직원 설정의 `packs.enabled`에 `diagnosis` **하나만** 더한다(서버 적용 단계 TASK-02). 그 결과:
  - 고객 담당에게 `team_diagnosis_request`가 등록된다.
  - `diagnosis_*_read` 등 진단 담당 전용 도구는 고객 담당에게 **등록되지 않는다**. 후보 단계에서 가짜 공항으로 확인하고, 등록되면 멈추고 보고한다.
  - 다른 도구함과 다른 직원의 등록 목록은 바뀌지 않는다.

## 3. 설계
- 설명문·거부 문구: `diagnosis_requests.py`에 hejo용 문구 함수 하나를 두고, `description(profile)`이 공항 전송 스위치로 고른다. 허용 방은 `request_channels(profile, 'hejo')`와 같은 값에서 얻는다(두 번째 판정 없음).
- 등록: `__init__.py` 등록 블록은 `description(requester)`를 그대로 부른다. 등록 코드는 바꾸지 않는다(원인이 설정이므로 AC-06의 설정 한 줄로 푼다).
- 대안(기각): 허용 방을 넓히기(사용자가 고르지 않음). 직원 기억 고치기(HEJO-MEMO-TIDY 범위, 이미 완료).

## 4. 수락 시험(명세 확정, 코드 미작성 → 운영 worktree `team-kit/tests/test_diagnosis_hejo_room.py`)
| ID | AC | 입력 | 기대 |
|---|---|---|---|
| AT-DR-01 | AC-01 | 가짜 hejo 공항, 업무 담당·고객 담당 각각 | 설명문에 `#`·"-world"·"방이나" 없음. 허용 방 이름(또는 대체 문구)과 "다른 방에서는 제안하지 않는다" 뜻의 문장이 있음 |
| AT-DR-02 | AC-01 | 가짜 Slack 공항 | 설명문 == 기준 `worded(DESCRIPTION, profile)` |
| AT-DR-03 | AC-02 | hejo, 허용 방 밖의 방 / 사장 원본 없음 | `ValueError`, 메시지가 한국어이고 허용 방 이름 포함 |
| AT-DR-04 | AC-03 | 기준과 같은 허용·거부 입력 집합(기존 `test_diagnosis_requests.py` 포함) | 결과 동일, 기존 시험 기대값 변경 없이 통과 |
| AT-DR-05 | AC-05·06 | 가짜 공항에서 고객 담당의 `packs.enabled`를 [files-docs, cctv] / [files-docs, cctv, diagnosis]로 둠 | 앞: `team_diagnosis_request` 미등록. 뒤: 등록되고 `diagnosis_*_read`는 미등록, 다른 도구 목록은 앞과 같음. 업무 담당 결과는 기준과 같음 |

## 5. 작업
- **TASK-01(후보, 운영 저장소):** worktree = AGENTS.local.md의 HEJO-DIAG-ROOM 줄(운영 `9ba92fee`에서). AC-04 진단은 완료됐다(verdict 1회차). 이어서 AC-01·02 고침 → AT-DR-01~05 → diagnosis 관련 시험 전부를 기준·후보로 비교 → `./airport-check`(`--rebaseline` 금지) → 고친 파일·새 시험만 `git commit --only`. 실제 설정은 이 단계에서 바꾸지 않는다. 증거 수준 2. 증거 = worktree의 `.build/diag-room/`.
- **TASK-02(서버 적용, 계획 담당 검증 뒤. 사장이 재시작 1회·롤백 1회를 허가함, 2026-12-03):**
  - 백업: 실행 원본 `diagnosis_requests.py`와 고객 담당 `config.yaml`을 0700 폴더에 둔다.
  - `diagnosis_requests.py`를 교체한다.
  - 고객 담당 `config.yaml`의 `packs.enabled`에 `diagnosis` 한 줄만 더한다. 다른 줄은 바이트가 같아야 한다.
  - `hermes-plugin-store --check` → 재시작 1회.
  - 확인(읽기): 고객 담당의 도구 목록에 `team_diagnosis_request`가 있고 `diagnosis_*_read`는 없다. 설명문에 Slack 문구가 없다.
  - 실패하면 백업 두 개를 복원하고 재시작한다. 증거 수준 3.
- 병렬 갈래: 없음(갈래 3개 미만: TASK 2개, 선행 의존).
- 금지: 허용 방 변경, 금고·명부 쓰기, TASK-02의 한 줄 외의 설정 쓰기, 직원 기억 쓰기, git push, 운영 main 커밋·`./sync`, TASK-01 단계의 실행 원본 변경·재시작.
