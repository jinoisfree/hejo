# 현재 명세: 직원 · 가이드북 · 도구 창고(출입증)

- 적용: 2026-11-27, [HEJO-EQUIP](../../changes/HEJO-EQUIP-20261126/design.md), [ADR-0001](../../decisions/ADR-0001-staff-access-pass.md). 공항의 team-kit이 출입증을 판정하며 hejo 앱·문은 그 출입증 값을 직접 읽지 않는다.

## 원본과 조립 결과
| 정보 | 원본 | 조립 결과 |
|---|---|---|
| 직원이 들어갈 수 있는 창고 칸(출입증) | 명부 `owner/team.yaml` 직원별 `access` | — |
| 멘션 없는 새 글의 기본 담당 | 지시서 `owner/policy.yaml` `routing.default_responder` | — |
| 도구 검색 켜기 | 지시서 `tools.tool_search.enabled`(현재 `auto`) | 직원 `config.yaml` `tools.tool_search.enabled` |
| 칸의 도구 목록·필요 서비스 | `hermes_packs/<칸>/pack.yaml` | `hermes_packs/catalog.json`(`generate_catalog()`) |
| 칸이 필요한 Hermes 기본 도구 | `pack.yaml` `core_toolsets`, 도구 없는 칸은 `roles/<칸>/guide.yaml` | 직원 `config.yaml` `platform_toolsets.slack`·`hejo`의 기본 도구 항목(`hermes-config-assemble`) |
| 가이드북 | 스킬(`roles/<칸>/skills`, `shared/secretary-skills`) | 직원 `skills/` |
| 대화별 도구 범위(사장 대화·읽기 전용 개인·카드·위키·의사 담당) | 공항 시설 `hermes_governance/tool_scope.py` `resolve` 한 곳 | 요청 필터(보이는 도구·열쇠·안내 목록)와 실행 검사가 같은 계산을 읽음 |

## 규칙
- 직책은 저장하지 않는다. 코드는 `team_registry`의 출입증 질문(`has_access`, `access_of`, `home_of_access`, `home_has_access`, `access_hint`, `agents_with`, `first_with`)만 쓴다. 옛 `roles` 키가 남은 명부 항목은 `access`가 있어도 출입증 0이다.
- 기계 검사(`airport-check`): `pack-catalog`(목록표 = 생성 출력), `roster-access`(옛 키 없음), `assembly:hermes-config-assemble`(직원 기본 도구·도구 검색 = 조립 결과).
- 도구 검색이 켜지면 플러그인 도구는 창고에 있고 직원은 열쇠 `tool_search`·`tool_describe`·`tool_call`로 꺼내 쓴다. 범위를 거르는 요청 필터는 열쇠를 지우지 않고, `tool_search` 안내 목록을 범위 안 창고 도구로 다시 만든다(본체 공개 함수 사용).
- 실행 검사(`approval._tool_execution_guard_inner` 맨 앞)는 직접 호출이든 `tool_call`로 꺼낸 호출이든 범위 밖 도구를 처리기 전에 막는다. 범위 계산이 실패하면 막고(닫힘), 안내 목록 재생성이 실패하면 열쇠만 남긴다. 둘 다 경고 1줄을 남긴다. `tool_search` 결과에는 범위 밖 이름이 보일 수 있다(본체가 만듦). 적용: 2026-11-27 HEJO-EQUIP 5단계.
- 계약 이름 예외: 서비스 이름 `role_roster`, 앱 연결 응답 필드 `"role_hint"`(문 허용 목록).
- 범위 밖(현재 직원 설정에 손으로 남은 것): photon·cron·cli 플랫폼 목록, `packs.enabled`.

## 에이전트 카드와 삭제

최신 공개 V-10 적용 후보의 격리 검증 기준이다. 새 쓰기는 운영 배포 전이다. 생성을 포함한 이름·두뇌의 원본은 기존 명부와 조립 서비스에 있다. 사진은 인증된 기존 프로필 사진 경로로 편집한다.

- 문과 앱은 `agent_management`를 협상한다. 생성과 이름·두뇌 편집은 원본 서비스가 준비됐으며 해당 쓰기를 허용할 때 열린다. 앱에서 본인 확인을 거친 요청을 문이 인증한다. 문은 저장의 기준 버전과 요청 ID를 원본 서비스로 보낸다. 결과가 불확실하면 같은 ID로 재시도한다. 적용이 끝나면 문이 명부를 갱신하며 새 에이전트를 바로 방 구성원으로 고를 수 있다. 서비스가 미지원이어도 기존 조회와 사진 경로는 사용할 수 있다. 격리 검증에 사용한 서비스는 기본 프로필을 이름·두뇌 편집 대상에서 제외한다.
- 명부의 `brain` 상태에는 세 가지가 있다. 키가 없는 기존 에이전트는 이름만 고쳐도 프로필의 기존 두뇌를 보존한다. `null`이면 공항 기본을 추종하며 공항 기본 변경은 일반 재조립 후 다음 요청에 적용된다. 공급자·모델·추론을 명시하면 일반 재조립에서도 그 선택을 유지한다. 공급자를 바꾸면 새 공급자의 연결 주소를 해석한다. 시간표 일의 가이드북 지정은 기존 우선순위를 따른다. 이 해석과 조립은 호환 원본 서비스가 설치된 경우 적용된다.
- 삭제 카드에서는 참여 중인 방을 확인하고 개인 대화와 기억을 기본으로 보존한다. 영구 삭제를 선택하면 별도 확인을 거친다. 기본 프로필은 두 방식 모두 보호한다. 두 방식 모두 실행과 예약을 중지하고 명부와 방에서 제외한다. 영구 삭제만 대상 프로필의 개인 자료, 기록장의 개인 대화와 전용 첨부, 연결된 허브 상태와 앱 캐시를 정리한다. 단체방 기록과 공유 참조가 있는 첨부는 남는다. 별도 내보내기나 백업은 이 정리 범위 밖이다. 소유 범위를 확인할 수 없는 자료는 삭제 요청을 수락하기 전에 거부한다. 격리 검증에 사용한 서비스에서 외부 기억을 쓰는 프로필의 영구 삭제나 공용 시간표에 지정된 프로필의 삭제가 이에 해당한다.
- 삭제 쓰기는 방 쓰기 기능과 `agent_management`·`agent_cleanup` 협상, 조립 서비스의 삭제 지원, `extra.agent_deletion_writes: true`가 필요하다. 승인된 요청은 영수증에 저장하고, 원 기기가 사라져도 같은 요청을 문이 재개한다. 앱이 `agent_cleanup_pages`를 지원하면 문이 정리 내역을 나눠 보낸다. 앱과 허브는 정리 페이지를 모두 처리한 뒤 세대를 확정한다. 오프라인 기기는 다음 연결에서 캐시를 정리한다. 기존 최신 이력 조회·검색과 클라이언트 재생에도 같은 삭제가 적용된다. 정리 중 이미 조회한 세션은 무효화되며 지연 응답은 연결과 세션을 다시 확인한다.

세부 프레임과 기존 클라이언트 호환은 [문 README](../../../gate/README.md), 참여·제외·복귀 기준은 [방 구성원 명세](hejo-sidebar.md)에 있다.
