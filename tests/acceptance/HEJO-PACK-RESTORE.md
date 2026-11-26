# HEJO-PACK-RESTORE 수락 시험 명세

- 대상: [spec](../../docs/changes/HEJO-PACK-RESTORE-20261126/spec.md) 6판 · 운영 저장소 기준 `87ab7cba4132667429641699cb1411e38c2cbe76`
- 상태: 명세 6판(구현 보고 3회 반영: AT-PR-05·07·08 기준 정정, AT-PR-07 재시작 간격 전제 추가) / AT-PR-01~04 코드 작성·실행 통과 / AT-PR-05·06a 2차 구현에서 통과 뒤 롤백(재실행 필요) / AT-PR-07 4판 기준 실패 → 5판 기준으로 재실행 / AT-PR-08(다) 미실행 / 독립 검토: 계획 검증 2회(모두 BLOCKED → 반영)
- 코드 위치(구현 담당이 만듦): 운영 저장소 team-kit 시험(원본은 실행본 `~/.hermes/plugin-store/team-kit/tests/`, 앱 연결 시험은 기존 `test_app_connect.py`의 가짜 어댑터 사용). 기대값과 합격 기준은 이 문서가 원본이다.
- 공통 조건: 자동 시험은 임시 `HERMES_HOME`과 가짜 명부만 쓴다. 실제 사장 설정·명부를 읽거나 쓰지 않는다. 실행 확인(AT-PR-05~07)만 실행본을 본다. 실제 대상 프로필 이름은 비공개 `<운영 저장소>/docs/changes/HEJO-PACK-RESTORE-20261126/ops-targets.md`에 있다.
- 기대값 출처: spec 1절 사실 2·3·6·7·8, `app_registry.derived_settings()`(기준 커밋), 앱 목록 `hermes_packs/mac_apps`의 묶음 값(`com.apple.iCal`=calendar, `com.apple.mail`=mail, `notion.id`=notion).

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-PR-01 | AC-01 | `packs` 없는 설정 바이트, `packs=()`, `app_settings`에 `notion`·`gmail` 값(묶음 없음) | 결과 두 플러그인 설정에 `packs` 키 없음. `app_settings` 값은 들어감 |
| AT-PR-02 | AC-02 | 임시 명부 직원(`apps` 있음, 설정에 `packs` 없음). `com.apple.mail` 연결 → 해제, `notion.id`(쓰기 범위 `["시험범위"]`) 연결 → 해제 | 매 단계 직후: (가) `packs` 키 없음. (나) 명부 `apps`가 연결 때 포함, 해제 때 제외. (다) mail: 연결 `gmail.mail_app_enabled: true`, 해제 `false`. notion: 연결 `notion`에 `enabled: true`, `token: NOTION_API_KEY`, `full_api: true`, `writable: ["시험범위"]`, 해제 `enabled: false`. (라) 같은 시나리오를 기준 커밋 코드로 돌린 결과와 설정·명부·금고 차이가 `packs` 키뿐 |
| AT-PR-03 | AC-03 | 기존 `test_config_assembly.py` 전체 | 기준 커밋과 같은 통과 수로 통과(기대값 수정 0) |
| AT-PR-04 | AC-04 | 명시 목록 `['notes']`가 있는 임시 직원에게 `com.apple.iCal` 연결 | 저장된 두 목록 = `['notes','calendar']`(기존 목록 뒤에 붙음). 빠진 묶음 0 |
| AT-PR-05 | AC-05 | 실행본 대상 A 설정의 변경 전 사본(백업 폴더)과 정리 후. 다른 직원 3명 설정 | 대상 A: 파싱 비교 차이가 두 `packs` 키 삭제뿐. 다른 3명: 사본과 sha256 동일(변경 0). 백업 경로·`SHA256SUMS`를 운영 증거에 적음 |
| AT-PR-06a | AC-06(가) | 같은 읽기 전용 등록 덤프 방법으로 변경 전(사본 직후)과 재시작 후 6개 프로필 측정 | 모든 프로필에서 빠진 도구 0. 대상 A에 복구 도구 12개 추가. 나머지 프로필은 추가만 있음. 실패 시 spec 5절 롤백 |
| AT-PR-06b | AC-06(나) | 재시작 뒤 사장이 시작한 대상 A hejo 세션의 `prompt_first_calls.jsonl` 첫 줄과 `team_delegation.personal ... offered tools` 줄 | 첫 요청 기록에 복구 도구 12개 모두 있음. offered 줄에 `personal_work_bundle`·`personal_work_rollback` 있음. 그런 세션이 아직 없으면 "관측 대기"(판정 부분 완료, complete 아님) |
| AT-PR-06c | AC-06(다) | AT-PR-06b와 같은 세션의 `agent.log`·`errors.log`, 그 뒤 EventKit 읽기 전용 조회(요청한 날짜) | 직원이 일정 쓰기 도구(`personal_work_bundle` 등)를 호출해 `completed`로 끝남(사장 승인 단계가 있으면 승인 뒤). 같은 세션에 `does not exist`·`returned error` 줄 0. 요청한 날짜·시각·제목의 일정 1건. 실패 시 판정 부분 완료, 롤백하지 않고 새 진단 작업으로 넘김. 관측 전에는 "관측 대기" |
| AT-PR-07 | AC-07 | 재시작 직전: 직전 게이트웨이 시작 뒤 300초 초과 확인(시각 기록),  오류 로그 줄 수와 "기준 재시작 경고" 문장 목록(변경 없는 코드로 한 마지막 재시작의 새 줄 문장, 시각 제외)을 증거 파일로 고정. 재시작 뒤: 새 프로세스 시작 시각, 플러그인 파일 수정 시각, `gateway.log`, `gateway.error.log` | 시작 시각 > 수정 시각. gateway.log에 재시작 이후 hejo 6·Slack 6·photon 1 연결 줄. error 새 줄의 문장이 모두 기준 목록 안에 있고 문장마다 최대 1번. 그 밖의 새 줄 0 |
| AT-PR-08 | AC-08 | (가) `test_app_connect.py`·`test_config_assembly.py` (나) team-kit·team-delegation 전체를 기준·후보 같은 격리 환경에서 (다) `./airport-check`, `./sync` | (가) 종료 0. (나) 실패·오류 노드 대조에서 후보에만 있는 노드 0(전체 종료 0은 요구하지 않음). (다) airport-check 종료 0, sync 토큰 경고 없음 |
