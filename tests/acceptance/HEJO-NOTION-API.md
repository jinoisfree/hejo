# HEJO-NOTION-API 수락 시험 명세 v1

기대값 원본: [spec](../../docs/changes/HEJO-NOTION-API-20261123/spec.md). 명세 완료. TASK-01 실패 재현 이후 TASK-02 하네스로 AT-HNA-01~05를 실행했고 격리 후보 검토에서 수락했다([판정](../../docs/changes/HEJO-NOTION-API-20261123/verdict.md)). 최종 독립 검토 대기, AT-HNA-06 운영 실행은 미실행이다. 아래 기대값은 그대로 유지한다.

| 시험 | Given / When | Then |
|---|---|---|
| AT-HNA-01 / AC-01 | 가짜 A는 연결됨, B는 미연결. Notion 설치 유/무로 목록 및 관제 행동 조회 | A는 기존 설정, B는 신규 연결 행동. 연결키당 항목 하나. 조회 전후 grant·저장값 불변. 앱 미설치를 API 불가 사유로 쓰지 않음 |
| AT-HNA-02 / AC-02 | B의 명시 connect, 자격 없음/가짜 유효 자격/무효 자격·네트워크 오류 | 없음은 기존 자격 입력 단계, 유효는 페이지 선택 단계, 오류는 정확한 기존 오류. 미설치 APP_MISSING으로 끝나지 않음. 사용자 선택 전 grant 생성 없음 |
| AT-HNA-03 / AC-03 | A/B의 가짜 자격과 범위를 다르게 구성. B 연결 시작·실패·취소·사용자 선택 확정 | A의 슬롯·자격·명부 항목·config·기존 journal 불변. 공유 파일은 A 슬롯 비교와 관련 없는 슬롯 보존을 확인. B는 자신의 자격만 사용. 전체 파일 바이트 비교는 공유 파일에서 B의 승인된 변경을 실패로 오판하지 않음 |
| AT-HNA-04 / AC-04 | 미인증·재확인 없음·미연결 B의 change 요청/도구 호출·빈 범위·범위 밖 요청·위조 옵션 | 기존 경계에서 거부. 후보 목록 표시가 grant나 범위 확대를 만들지 않음. 명시 선택과 기존 트랜잭션 성공 뒤에만 B의 연결 사용 가능 |
| AT-HNA-05 / AC-05 | 미설치 로컬 필수 앱·모르는 앱, 기존 Notion 설정, 설치 Notion, 기존 미완료 설정 | 기존 거부·설정·취소·이어서 하기 유지. 설치/가상 항목 중복 없음. 이전 작업의 미연결 Notion 거부 시험은 역사적 증거로 보존하고 새 요구의 별도 목표 시험 사용 |
| AT-HNA-06 / AC-06 | 후속 승인된 실제 적용본. 사용자가 기존 직원 B와 자격·페이지를 선택 | 실제 앱에서 신규 연결 완료 및 선택 범위 읽기 성공, 기존 직원 A 연결 보존. 자격/범위 원문을 로그에 남기지 않음. 미실행·외부 실패·범위 미선택을 제품 성공으로 처리하지 않음 |

공통: 임시 HERMES_HOME과 가짜 명부·자격만 사용한다. 운영 자격·명부·DB를 fixture로 복사하지 않는다. 실제 제품 상태/설정 진입 함수를 성공 대역으로 바꾸지 않는다. 외부 API와 설치 발견을 대역으로 한 성공은 수준 2다. 실제 선택·쓰기·재시작은 이번 TASK-01에 없다.

## 제목 표시 수락 보완 — AC-02/06, V-HNA-06/07

원시 Notion page 형식의 properties 안 title형 속성을 사용하여 옵션 제목을 표시해야 한다. 속성 이름 변경·여러 rich-text 조각·한글을 처리한다. 제목이 없는 경우와 동일 제목의 여러 페이지는 선택 대상을 구별할 안정적인 표시가 있어야 한다. label은 문자열이며 기존 옵션 ID/value·선택 범위는 변하지 않는다. 실제 구조 fixture에서 옛 최상위 title 해석은 실패해야 한다. 사용자 명시 선택 전 자동 grant/전체 선택이 없고, 취소 시 A 및 무관 슬롯 보존을 확인한다. 이 보완은 기존 기대값을 낮추지 않는다.


## 상위 범위·미래 하위 발견 — 승인된 v2 수락 명세

요구 원본: 작업 spec.md REQ-HNA-07~10. 코드 미작성·사전 검토 대기. 아래 이름은 모두 가짜 fixture다.

| 시험 | 입력·행동 | 독립 기대값 |
|---|---|---|
| AT-HNA-07 | 검색 첫 응답 leaf, 두 번째 응답 parent-page/단일 DB, 빈 제목/동명과 부모 미확인 객체. 기존 저장 leaf로 다시 연결 | 부모/DB도 선택 가능, 종류·확인 관계 식별, 기존 옵션 ID/value 유지, 자동 상위 치환 없음. 미확인 부모를 최상위로 표시하지 않음 |
| AT-HNA-07 오류 | 반복 cursor·중간 HTTP 실패·가짜 clock deadline·과대 출력 | 목록 완전 성공/저장으로 처리하지 않음. 기존 B 값·A/공유 슬롯 보존 |
| AT-HNA-08 | 루트 선택 뒤 새 자식/DB 행 추가. 검색 첫 페이지 범위 밖만, 둘째 페이지 새 자식. 별도로 검색 인덱스에서 새 자식 제외 | 빈 첫 필터 결과에도 다음 cursor 유지, 둘째에서 새 자식 발견. 인덱스 제외 때 직접 children/query의 다음 cursor로 발견. 재연결·범위 저장 없음 |
| AT-HNA-09 | 루트 밖 형제·상위·다른 루트, 조회 사이 자식 이동/철회, 부모 순환/한도, 부모 증명 실패 | 밖의 객체/본문 도구 노출 없음. 현재 부모 증명 실패는 거부. 범위 밖 mutation 전송 0. 새 자식도 기존 쓰기 승인·공유 작업·snapshot/undo 정책을 우회하지 않음 |
| AT-HNA-09 호환 | DB 루트를 selected scope 및 derived writable로 전달. 기존 leaf 선택 취소/재선택, 지원 불가 버전 응답 | DB의 read/query 및 승인된 write 경로가 올바른 객체 종류를 사용. 기존 저장값/A 보존. 지원 불가를 성공으로 오인하지 않음 |
| AT-HNA-10 | 후속 운영 적용 후 사용자 명시 상위 선택 및 새 하위 생성·조회 | 실제 새 하위 발견/읽기·A 보존. 운영 권한 없는 이번 검토에서 실행하지 않음 |

변이: root-only 검색 복원 시 AT-HNA-08 실패, ancestry 필터 제거 시 AT-HNA-09 실패. 직접 children 동작도 기존 request/app_scope 및 공유 작업 제한을 지나야 한다. 과거 증거/기대값은 덮어쓰지 않고 새 시험에서 계약 변경 이유를 기록한다.

### v2.1 사전 검토 보완 — D0-01~05

기존 AT-HNA-07~10 기대값을 완화하지 않는다. 아래는 같은 AC의 추가 관측이며 아직 코드/실행 미완료다.

- AT-HNA-08/09 분류: 실제 등록 handler와 미들웨어에서 허용된 children은 read로 실행되어 불필요한 외부 동작 승인이 없다. grant 없음은 거부한다. 기존 write/delete/미등록 동작의 분류는 그대로다. children read 분류 제거 변이가 실패한다.
- AT-HNA-09 소속: 가짜 work 역할에서 shared common_id의 root 및 도달 가능한 자식은 성공. common_id 없음/private/unpublished/다른 root/연결 철회는 raw와 children 모두 거부한다. 일반 역할의 기존 정책은 유지한다. 공통 guard를 항상 허용하는 변이가 실패해야 한다.
- AT-HNA-09 응답: 허용 DB/페이지 아래 shared/private 참조가 섞인 고정 응답을 search/query/children/raw 각각 반환한다. private 참조가 있는 응답 전체는 PRIVATE_WORK_NOTION_REFUSED 일반 오류로 끝나며 결과·cursor·ID·제목·본문·원문 오류가 출력/로그에 없다. private가 없는 응답은 성공해야 한다. publication 변경 후 새 호출은 재평가한다. 응답 검사 제거 변이가 실패한다. 알려진 private 조상의 하위 접근도 기존 부모 조회 정책에서 거부한다.
- AT-HNA-08 출력: 범위 밖 항목만 있는 정상 검색 페이지는 results=[]와 has_more=true 및 다음 cursor를 유지한다. 위 private 오류와 구분한다. 최종 공개 도구 JSON에서 검증한다.
- AT-HNA-07/09 버전: 2022 page/database/database_id와 raw 2026 page/data_source/data_source_id fixture를 분리하고 실제 요청 header/path까지 대조한다. 2022 검색 누락을 특정 DB 지원 불가 증거라고 주장하지 않는다. 명시 호환 오류와 raw 쓰기 제한은 유지한다.
- AT-HNA-07/09 한계: 가짜 clock으로 setup120초/도구60초, 증명 HTTP100회, 중첩 예산 비갱신, 다른 부모 체인, 반복 shared cursor, 비정상 목록, 원시 JSON1,000,000바이트 초과를 검증한다. 실제 sleep 없음. 조상 반복의 root 확인을 포함하여 현 read20/write10의 허용/거부 경계를 고정한다. final encoded connect/tool 출력 999,999바이트 이하는 다른 조건 충족 시 통과, 1,000,000바이트는 거부한다. CLI/UI/wire 각 소비자 한계도 따로 검증한다.
- AT-HNA-09 쓰기: 적법한 새 자식의 기존 고수준 승인 쓰기 성공과 snapshot/undo를 양성으로 둔다. 부적법한 호출은 mutation0, 외부 편집 후 undo는 덮어쓰지 않는다. 모든 쓰기를 거부해 음성만 통과하는 구현을 수락하지 않는다.

### v2.2 R1-01/02 수락 oracle

아래는 AT-HNA-07/09의 구체 실패 주입 명세다. 실제 mutation은 가짜 HTTP 전송에만 있으며 운영 시험이 아니다. 기존 helper 결과를 예상값으로 재사용하지 않고 전송 기록·journal/receipt 전후·최종 출력으로 판정한다.

| 주입 위치 | 독립 기대값 |
|---|---|
| mutation 직전 정책/예산 거부 | fake mutation 0, 저장된 성공 없음, 기존 A/범위 유지 |
| mutation 전송 후 응답 timeout | fake mutation 1, pending 보존, unknown·반영 미확정·재시도 금지. zero-write 및 자동 재전송 없음 |
| 고수준 create/update/append의 성공 응답 후 verification 또는 capture | 각 위치에 private 거부/예산 초과를 별도 주입. fake mutation 1, 후속 재전송 0, 확보한 inverse/receipt 보존, 고수준 반영 결과와 verification 미확정을 구분, complete/app_ready false. 실패 주입 없이 정상 검증/undo는 성공 |
| raw 성공 응답 후 readback/capture 실패 | fake mutation 1, result/기존 journal 보존, status unknown/write_performed true, 실제 준비되지 않은 rollback은 false. 정상 raw data 포장은 유지 |
| 쓰기 결과 최종 출력 초과 | fake mutation 1, 자동 재전송 0, 작은 상태 요약에 반영/미확정·검증 상태·안전한 기존 복구 단서 유지. 금지 자료 없음, 기록 삭제 없음. 고수준 ok와 raw 상태 oracle는 각각 유지 |
| batch 일부 성공 후 실패 | 앞선 성공/현재 unknown 또는 검증 미완료/후속 미실행 구분, 후속 mutation 0, 기록 보존 |
| 2022 및 raw2026 읽기의 HTTP403/404/5xx 오류 | 가짜 private ID/제목을 넣은 오류 body가 출력/로그에 없음. HTTP status/안전 오류·unknown 의미 보존. 정상 성공 JSON 경로와 별도 검사 |
| 오류 body 과대/비정상 JSON·정책 DB 실패 | 유한 읽기/종료, 일반 오류, 빈 결과/성공 아님. 원문 유출 없음 |
| setup→connect→gate private 오류 | PERMISSION_REQUIRED 및 고정 안내. 인증/일반 처리 실패는 기존 안전 분류. 기존 범위/A 보존, 자동 권한 요청·SCOPE_EMPTY·부분 목록 저장 없음 |

변이: 후속 실패를 zero-write로 바꾸기, inverse/pending 삭제, app_ready 강제 true, 오류 message 노출, 출력 초과 시 일반 읽기 오류로 덮기를 각각 검출한다. 시험용 기대 출력에 실제 개인자료를 넣지 않는다. HTTPError의 새로운 원문 제거로 mutation 상태/unknown 의미를 잃지 않는 회귀도 포함한다. 코드 작성·실행·독립 판정은 아직 미완료다.
