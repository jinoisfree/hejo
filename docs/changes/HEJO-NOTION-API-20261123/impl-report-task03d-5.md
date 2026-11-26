# TASK-03D-5 — 기존 A의 APP_SCOPE_REQUIRED 조사

## 결론

현재 기존 A의 Notion 연결 grant는 존재하지만 저장된 선택 `scope`는 **list·0개**다. profile home의 root/profile 매핑과 기존 connection_key는 일치한다. 설치 코드에서 이 조건은 실제 API 전송 전에 APP_SCOPE_REQUIRED를 발생시킨다. 따라서 현재 A에 대해 확인된 직접 차단 조건은 **선택 범위 미완료**다. API 인증 실패나 gateway 장애를 원인으로 확인한 것이 아니다.

실패한 사용자 대화의 실제 tool invocation home/등록 context는 이번에 관측하지 않았다. 대화가 해당 A에 바인딩됐다는 증거까지 확보한 것은 아니므로, 개별 요청의 최종 근본원인을 확정하지 않는다. 응답에서 오류를 보고했다는 계획 담당 기록과 실제 도구 실행 오류 원문은 구분한다.

## 코드 경로와 의미

- `app_registry.runtime_context`는 get_hermes_home으로 얻은 home이 명시 grant 방식이면 AppContext를 만든다. register_tool의 live wrapper는 등록 당시 self._home으로 app_scope.bind를 호출한다. 실제 request의 home과 이 context가 일치했는지는 live 호출 증거가 필요하다.
- `app_scope.selection`은 root_of/profile_of→explicit→grants/capabilities→registry.values의 bundle별 scope를 합친다. Notion connection_key는 별도 변환되지 않는다. `require_selected`는 None(legacy/unbound)과 빈 list(명시 연결이지만 선택 없음)를 구별한다.
- `notion.api.request`는 app_scope.notion_request를 먼저 호출하고 ValueError를 NotionError로 전달한다. `require_selected('notion_pages')`의 빈 목록 거부는 `_request`의 token 읽기와 HTTP보다 앞선다. 이번에는 request/_request/token을 실행하지 않았다.
- `app_connect.settings_for`도 선택이 비면 “선택 필요”를 표시한다. `legacy_values`에는 Notion scope를 기존 writable에서 가져오는 매핑이 없다. 과거 legacy→explicit 전환이 빈 선택의 최초 발생 계기였을 가능성은 있으나, 실제 전환 이력/당시 선택 기준을 확인하지 않았으므로 가설이다.

## 실제 최소 metadata

[현재 metadata](logs/task03d-5/metadata.json), [과거 투영](logs/task03d-5/historical-projection.json).

기존03B의 Notion connected 항목에서 A를 식별했다. 현재 roster의 명시 apps는 list이며 Notion grant가 있다. profile directory 존재, root/profile 역매핑, bundle/connection_key 일치가 확인됐다. owner/vault의 해당 apps/profile/bundle에서 scope 필드 존재·list·0개만 추출했다. 선택 ID·직원 식별자·개인 경로를 공개 산출물에 보존하지 않았다.

메타데이터 추출은 block YAML의 key 경로와 허용된 선택 필드만 투영했다. registry.values 또는 전체 vault YAML 역직렬화를 호출하지 않았으며 다른 필드의 값은 해석·보존하지 않았다. 실제 자격 파일(.env/auth/token), 페이지 제목/내용을 조회하지 않았다. 이 제한된 투영은 임의 YAML 전체 해석기가 아니며 inline 비어 있지 않은 선택은 unverified로 처리한다. 이번 관측 scope는 명시적 빈 list다. 재현은 전부 가짜 registry 입력을 사용했다.

## 회귀·보존 판정

03B 적용 전/후부터 같은 Notion 연결의 “선택 필요”가 기록돼 있었고 D4 복귀 뒤 기록에도 남아 있다. 최근 R4 관측기 변경으로 새로 비워졌다는 증거는 없다. 설치 app_scope/app_registry/app_connect/Notion API/catalog 5파일은 D4 이전 보존 해시와 일치한다. D4는 고정8파일 apply0회였고 이번에도 제품 변경이 없다.

따라서 최근 배포 회귀로 분류할 근거는 없으며 기존 선택 미완료가 확인된다. 과거 “A 보존”은 표시·설정 동일성 증거였지 정상 Notion 읽기 성공을 증명하지 않았다. 과거 실제로 정상 작동했다는 사용자 경험을 부정하지 않으며, 그 시점의 legacy/unbound 또는 다른 scope 정책과 현재 explicit 설정 간 전환 경위는 미확정이다.

## 좁은 재현과 한계

[재현 코드](logs/task03d-5/reproduce.py), [결과](logs/task03d-5/reproduction.json), [명령](logs/task03d-5/run.json). 설치 app_scope와 registry 해석 코드를 사용하고 roster/values 및 send를 가짜로 교체했다. 기존/신규 빈 선택은 모두 APP_SCOPE_REQUIRED·send0, 선택 있음은 fake send1, 다른 명시 profile의 grant 부재도 APP_SCOPE_REQUIRED·send0, legacy 비명시 연결은 fake send1이다. 5사례 종료0. 마지막 두 사례는 실제 요청 바인딩 증거 없이는 오류 문자열만으로 원인을 단정할 수 없음을 보여준다. 실계정·실제 HTTP·등록 host 통합 시험은 아니다.

첫 metadata 실행은 시스템 Python에 ruamel이 없어 종료1이었다. 설치 runtime을 사용한 동일 metadata 투영은 종료0이다. 오류 내용을 성공으로 바꾸거나 데이터/설정을 수정하지 않았다.

## 최소 수정안과 다음 판단

1. 현재 A의 빈 scope를 해결하려면 기존 A의 연결 설정에서 사용자가 사용할 페이지 범위를 명시 선택하는 절차가 필요하다. 기존 연결 해제·자격 재입력·A에서 B로 자격 복사·전체 scope 자동 확대는 필요 근거가 없다. 이번에는 선택 저장이나 실제 페이지 조회를 실행하지 않았다.
2. 실패한 요청이 다른 home에 바인딩된 것으로 확인되면 범위 저장부터 하지 말고 등록 context→request home의 불일치 위치를 좁혀 수정해야 한다. 최소 추가 증거는 해당 요청의 비내용 metadata(등록 profile/root와 호출 home의 일치 여부)다. 메시지 재전송이나 본체 변경은 제안하지 않는다.
3. legacy 마이그레이션 결함이 실제 이력으로 입증되면 app_connect.legacy_values/전환 준비 책임에서 명시 선택을 안내하는 좁은 수정안을 검토한다. require_selected를 우회하거나 빈 scope를 전체 허용으로 바꾸지 않는다. 현재 증거만으로 제품 패치를 만들지 않는다.

## 미실행·인계

제품/본체·운영 설정/DB·scope 저장·연결 해제·권한 확대·API·자격 조회·재시작·메시지 재전송·sync·커밋·푸시 모두 미실행이다. 기존 관측기 R4 보완과 배포 재시도는 진행하지 않았다. 실제 A 요청 바인딩과 과거 정상→현재 빈 선택 전환 경위, B 실제 연결 및 독립 사용자 환경·Git 반영은 남아 있다. 보고는 조사 결과이며 최종 독립 검토나 전체 기능 완료가 아니다.
