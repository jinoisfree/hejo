## 검증 판정: HEJO-DIAG-ROOM-20261203 / TASK-01 (1회차)

1. **판정: 미완료(정당한 멈춤).** AC-05 멈춤 조건대로 구현이 멈췄다. 원인은 코드가 아니라 고객 담당 직원 설정의 도구함 목록(`packs.enabled`)에 `diagnosis`가 없는 것이다. 원인 분류: **요구 변경 필요(사장 칸 값)** → 사용자에게 물었다.
2. **검증 조건:** 교차 모델. 운영 작업본 `9ba92fee`, 추적 변경 없음. 증거는 `.build/diag-room/`.
3. **설계 적합성(4.2):** 진단 방법이 명세 AC-04와 맞다(가짜 홈 재현 + 실제는 읽기 전용, 금고는 열지 않음).
4. **직접 확인한 것:**
   - `cause.log` 세 줄: 도구함 없음 → 미등록, 도구함 추가 → 등록, 업무 담당(필터 없음) → 등록. 나머지 조건은 모두 참이다.
   - `pack_selection.py` `PackContext.register_tool`은 도구가 속한 도구함이 켜져 있지 않으면 등록하지 않는다(45~51행).
   - `diagnosis/pack.yaml` 도구 목록에 `team_diagnosis_request`가 있다.
   - 실제 고객 담당 설정 `packs.enabled`에 `files-docs`·`cctv`만 있다(config 256~259행).
5. **사용자 결정(2026-12-03):** "흑우에 진단 도구함 켜기". 재시작 1회를 함께 허가했다(선택지 설명에 명시).
6. **다음:** 명세 2판(AC-05 수정, AC-06 추가)으로 TASK-01을 이어 간다.

---

## 검증 판정: HEJO-DIAG-ROOM-20261203 / TASK-01 문구·시험 (2회차)

1. **판정: 부분 완료.** TASK-01은 완료 조건(증거 수준 2)을 충족한다. 남은 것은 TASK-02 서버 적용(수준 3)과 실제 도구 목록 확인이다.
2. **검증 조건:** 교차 모델. 운영 작업본 브랜치 `hermes-hejo-jino-diag-room-20261203`의 `da8381aa2c8e63e360538b9146d22275edb0baea`(부모 `9ba92fee`, 2파일: `diagnosis_requests.py` +30/-6, 새 시험 209줄). 작업 트리 깨끗.
3. **설계 적합성(4.2):**
   - hejo 공항만 새 설명문을 쓴다. Slack 공항은 `worded(DESCRIPTION, profile)`이고 문자열 내용도 같다(`DESCRIPTION`은 같은 문자열을 나눠 이었을 뿐).
   - 허용 방은 `request_channels(profile,'hejo')` 한 곳에서 얻는다(두 번째 판정 없음).
   - 거부 문구만 한국어로 바뀌었고, 거부 조건은 그대로다(AC-03).
   - 방 이름은 등록 시점에 방 제목 출처가 없어, 명세가 허용한 대체 문구 "<직원 표시 이름>의 기본 방"을 쓴다(AC-01).
   - 등록 코드(`__init__.py`)는 바뀌지 않았다.
4. **직접 확인한 것:**
   - `git diff 9ba92fee da8381aa -- diagnosis_requests.py`를 읽었다.
   - `run-tests.sh -q test_diagnosis_hejo_room.py test_diagnosis_requests.py`: 종료 0, 98 통과.
   - `suite-comparison.log`: 후보 신규 실패 0. team-delegation의 공통 실패 1건은 기준에도 있는 설치 경로 시험이다(작업본 경로를 지정하면 통과, 보고).
   - TASK-02 사전 조건: 실행 원본 `diagnosis_requests.py` = 기준(`cmp` 일치), 게이트웨이 PID 19428.
5. **지적:**
   - V-1(비차단, 기록): 대체 방 이름("<직원>의 기본 방")은 사장이 보는 실제 방 제목과 다를 수 있다. 실제 제목을 쓰려면 문 기록장의 방 제목을 읽어야 해서 이번 범위 밖이다.
   - 동시 작업 주의: 다른 작업(HEJO-HERMES-FOLLOW F4b)이 서버 적용(재시작)을 계획 중이다. TASK-02는 시작 직전에 게이트웨이 PID·문 링크·실행 원본이 사전 값과 같은지 확인하고, 다르거나 다른 적용이 진행 중이면 멈춘다.
6. **다음:** TASK-02.
