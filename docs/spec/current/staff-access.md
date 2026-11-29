# 현재 명세: 직원 · 가이드북 · 도구 창고(출입증)

- 적용: 2026-11-27, [HEJO-EQUIP](../../changes/HEJO-EQUIP-20261126/design.md), [ADR-0001](../../decisions/ADR-0001-staff-access-pass.md). 실행 위치는 운영 공항의 team-kit이며 hejo 앱·문은 이 값을 읽지 않는다.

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
