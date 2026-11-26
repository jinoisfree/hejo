# HEJO-EQUIP 근간 개정안: 직원은 장착한 것으로 일한다

- 상태: 개정안 1판 · 사용자 승인 대기 · 2026-11-26
- 진행 방식: 연합개발(사용자 선택). 근간 개정은 사용자 결정 사항이다(15-design-guide 3절).
- 출발점: [HEJO-REF-PHOTO brainstorm "추가 요청"](../HEJO-REF-PHOTO-20261126/brainstorm.md), [HEJO-REF-PHOTO verdict T-1](../HEJO-REF-PHOTO-20261126/verdict.md)
- 실제 직원·값은 비공개 `<운영 저장소>/docs/changes/HEJO-EQUIP-20261126/ops-targets.md`에 둔다(작성 예정).

## 1. 사용자 결정 (2026-11-26)
| 질문 | 결정 |
|---|---|
| 장착의 원본 | **직원 명부의 장착 목록**. 직책은 저장하지 않고 장착에서 계산한다 |
| 코드의 직책 질문 약 300곳 | **단계 이관**. 먼저 명부 읽기 한 곳만 바꿔 동작을 보존하고, 이후 팩별로 옮긴다 |
| Hermes 기본 도구(vision·web·terminal·file …) | **팩이 선언**. 장착한 팩의 선언을 모아 조립기가 직원 설정을 만든다 |
| 팩 도구 목록의 원본 | 사용자가 에이전트에게 맡김("최선의 방법"). **에이전트 선택: `pack.yaml`이 원본, `catalog.json`은 생성 결과** |

## 2. 실측 [확인] 2026-11-26
1. "누가 무엇을 가졌나"가 세 곳에 나뉘어 있다. 명부 `owner/team.yaml`의 `roles`·`apps`, 직원 `config.yaml`의 `plugins.entries.team-kit.settings.packs.enabled`(조립 결과)다. 팩 목록이 없는 직원은 팩 필터가 꺼져(`pack_selection.scoped_context`가 원래 context를 돌려줌) 모든 팩 도구가 등록되고, 실제 제한은 코드의 직책 검사가 한다(예: cctv 도구는 `home_has_role(home, 'customers')`, `team-kit/__init__.py` `_register_cctv`).
2. 직책 질문 함수 호출 수(team-kit·team-delegation, 시험 제외): `has_role` 158, `first_with` 54, `home_has_role` 46, `home_of_role` 41, `agents_with` 8, `roles_of` 2, `role_hint` 2. 문자열 기준으로는 personal 84, work 83, doctor 78, customers 24, sns 5, standby 2, wiki 1. `team_registry`를 거치지 않고 명부 `roles`를 직접 읽는 파일이 7개 있다(`hermes_router/owner_contract.py`, `hermes_schedule/catalog.py`, `hermes_team_services/{file_drop_review,file_drop_suggest,work_metrics}.py`, `hermes_governance/app_undo.py`, `hermes_facility/app_registry.py`). 조립기 3개(`hermes-{soul,skill,schedule}-assemble`)도 명부를 읽는다.
3. 시험 58개 파일이 `roles`를 쓴다(가짜 명부 포함).
4. 직책 명세서 폴더 `roles/<직책>/`에는 지금 `skills/`만 있다(personal·work·doctor·wiki·standby). customers·sns·responder는 명세서 폴더가 없는 직책 이름이다. responder는 일이 아니라 "멘션 없는 새 글의 기본 담당"이라는 경로 결정이다.
5. Hermes 기본 도구 목록(`platform_toolsets`)은 직원 `config.yaml`에만 있고 원본 칸이 없다. 조립기는 slack 목록을 hejo로 복사만 한다(`config_assembly.py` 118-123행).
6. 팩 도구 목록은 `hermes_packs/<팩>/pack.yaml`과 `hermes_packs/catalog.json` 두 곳에 있다. 등록 필터는 catalog를 읽고, `generate_catalog()`는 일부 팩만 갱신한다(HEJO-REF-PHOTO V-1).
7. hejo 앱·문·허브는 명부 `roles`를 읽지 않는다(검색 0건). hejo 근간의 직원 명부 칸에는 이미 "장착 목록", 핵심 단어에는 "직무는 저장하지 않는다(가진 가이드북이 직무)"가 적혀 있다.
8. 운영 근간의 직책 명세서 칸에는 이미 "직책이 챙길 팩·매뉴얼·시간표 틀·연계"가 적혀 있지만 실제 파일은 없다.

## 3. 개정 후 칸 (제안)
| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 직원이 장착한 것(가이드북·팩) | 직원 명부 | `owner/team.yaml` 직원별 `equip`(새 키, `roles` 대체) | 사장(앱 경유) | 영구 |
| 가이드북 = 직책 명세서: 일하는 방식·매뉴얼·필요한 팩·시간표 틀 | 직책 명세서(매뉴얼 서가와 함께) | `roles/<가이드북>/guide.yaml`(새 파일: 필요한 팩 목록) + 기존 `skills/` | 개발 | 갱신 때 교체 |
| 팩의 도구 목록·필요한 Hermes 기본 도구 | 도구 창고 | `hermes_packs/<팩>/pack.yaml`의 `tools`, 새 키 `core_toolsets` | 개발 | 갱신 때 교체 |
| 팩 목록표(등록 필터의 입력) | 조립 결과(칸 아님) | `hermes_packs/catalog.json` — 생성기가 모든 `pack.yaml`에서 만들고, 검사가 어긋남을 잡는다 | 생성기 | 갱신 때 다시 생성 |
| 직원 설정의 팩 목록·기본 도구 목록 | 조립 결과(칸 아님) | 직원 `config.yaml`의 `packs.enabled`·`platform_toolsets` | 조립기 | 조립 때 다시 생성 |
| 멘션 없는 새 글의 기본 담당 | 사장 지시서 | `owner/policy.yaml`의 경로 결정 키(이름은 2단계 설계) | 사장 | 영구 |
| 직책 이름(예: 고객 응대, 진단) | 저장하지 않음 | 장착한 가이드북에서 계산 | — | — |

원칙 문장(두 근간에 넣을 것): **직원은 빈 사람이다. 장착한 가이드북이 직무이고, 가이드북은 필요한 팩을, 팩은 필요한 도구와 Hermes 기본 도구를 선언한다. 직원 설정은 이 장착에서 조립된다.**

## 4. 단계 (각 단계는 따로 계획·검증·적용)
| 단계 | 내용 | 동작 변화 | 위험도 |
|---|---|---|---|
| 0 근간 반영 | 두 근간 문서(운영 저장소 `docs/ARCHITECTURE.md`, hejo `docs/ARCHITECTURE.md`)에 3절 칸과 원칙 문장 반영, 결정 기록(ADR) | 없음(문서) | 경미 |
| 1 팩 목록 단일 원본 | 모든 팩의 `pack.yaml`에 `tools`를 두고 `catalog.json`을 전부 생성. 검사가 어긋남을 실패로 잡음 | 없음(같은 목록) | 일반 |
| 2 명부 장착 이관 | 명부 `roles` → `equip`. `team_registry`가 장착에서 직책을 계산해 기존 함수에 같은 답을 줌. 명부를 직접 읽는 7개 파일과 조립기 3개는 `team_registry`를 거치게 함. responder는 지시서로. 시험의 가짜 명부도 이관. 옛 `roles` 키는 이관 뒤 거부(이중 경로 없음) | 없음(직책 답 동일) | 고위험(권한 판정 입력) |
| 3 가이드북→팩→기본 도구 조립 | `roles/<가이드북>/guide.yaml`(필요 팩), `pack.yaml` `core_toolsets`. 조립기가 직원 `config.yaml`의 `packs.enabled`·`platform_toolsets`를 장착에서 생성. 현재 값과 다르면 차이 표를 사장 승인 뒤 적용 | 직원별 도구 목록이 장착 기준으로 정리됨(차이는 사장 승인) | 고위험 |
| 4… 팩별 직책 질문 전환 | 팩마다 `has_role(…'customers')` 같은 질문을 "이 팩을 장착했나"로 바꿈(예: cctv 등록은 cctv 팩 장착 여부로) | 팩별 | 팩별 판단 |

## 5. 대안과 기각
- 직책을 유지하고 직책 = 팩 묶음: 사용자가 "도구를 들면 직책이 된다"를 택해 기각했다.
- 한 번에 300곳 전환: 사용자가 단계 이관을 택해 기각했다.
- 명부에 기본 도구를 직접 적기: 팩과 그 팩에 필요한 기본 도구가 따로 놀아서 기각했다(사용자 선택: 팩이 선언).
- `catalog.json` 원본: 도구 창고 칸(팩 폴더의 선언)과 어긋나 기각했다.

## 6. 다른 작업과의 순서
- 운영 저장소의 팩 이관 작업(같은 날, 판정 "보류")이 team-kit 등록과 팩을 옮긴다. 1단계부터는 그 작업과 같은 파일(`catalog.json`, `__init__.py`, 팩 폴더)을 건드리므로, 그 작업이 끝나거나 접힌 뒤 착수한다.
- HEJO-REF-PHOTO는 실물 관측만 남았고 파일 겹침이 없다.

## 7. 열린 질문(각 단계 설계 때 정함)
- `equip` 항목이 가이드북만인지, 가이드북 없이 팩만 따로 장착할 수도 있는지(2단계). 지금 제안은 둘 다 허용하는 것이다. 가이드북이 없는 customers·sns는 3단계에서 가이드북 폴더를 만든다.
- 3단계에서 현재 직원 도구 목록과 조립 결과가 다를 때의 처리(사장 승인 화면).
