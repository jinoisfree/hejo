# TASK-04 구현 인계 — 적용 준비와 부족한 격리 증거

1. **받은 설계**: [handoff-task04.md](handoff-task04.md). 현재 [판정](../4170ef93-9636-4cb2-8302-4a40faedbf44/verdict.md)은 결합 후보 수락·전체 부분 완료다. hejo 기준 `0bcf63535df381e491c99af9cbef41179b7cd79f`, team-kit 수집 저장소 기준 `b32048c813aefa72be778eaa7dca51815a9de429`. 고위험 변경이며 이번 실행은 임시 사본의 수준 2 검증과 읽기 조사·적용 준비 문서에 한정한다.
2. **구현자 판단**: 적용 준비 산출물과 추가 격리 검증을 제출한다. 독립 검토와 전체 부모 턴 실행기·실환경 증거는 미충족이다. 운영 적용 준비 완료나 제품 완료를 선언하지 않는다.
3. **변경 후 구조**: 제품 후보는 TASK-02·03 그대로다. [deployment-plan.md](deployment-plan.md)가 코드 원본 한 곳과 수집 사본의 책임, 보존·적용·재시작·실패 시 복원·사용자 읽기 재시도를 구체화한다. 새 제품 경로나 설정 원본은 만들지 않았다.
4. **더한 것/뺀 것**: 이 보고서·적용 준비서와 `logs/task04/`의 검증 소스·실행 증거만 추가했다. 기존 패치·보고·로그는 보존했다. 새 제품 패치는 없다. 최종 원본/런타임 바이너리 hash 및 Git 상태 확인은 [final-integrity.json](logs/task04/final-integrity.json)에 기록했다.
5. **설계와 달라진 점**: 없음. 호스트의 독립 검토 배정을 구현자가 대신하지 않았으며, 미배정/미확인 상태를 미실행으로 기록했다. 아래의 전체 부모 실행기 부족 범위는 숨기지 않는다.
6. **임시 코드와 수명**: 기존 fixture/audit helper를 복사한 실행기와 최종 외부 HTTP 대역만 사용했다. 실제 Notion 등록·핸들러·라우터·범위 집행과 실제 조립기·관리 함수는 바꾸지 않았다. 리허설 archive·결합 코드·가짜 홈·DB는 지정 worktree의 임시 폴더에서 실행 뒤 제거했다. 제출된 실행기는 증거용이며 제품에 포함하지 않는다.
7. **변경 성격**: 제품 변경 없음. 후보 해시와 원본 해시를 유지하며 미검증 경계를 좁히는 시험/조사·운영 계획 문서 추가다.

## 추가한 격리 검증

8. **새 시험의 보호 계약**: [remaining-harness.py](logs/task04/remaining-harness.py), [실제 실행된 전체 runner](logs/task04/executed-runner.py)를 제출한다. 기존 41·57·226건을 재실행하지 않았다.

- 실제 `pack_selection.scoped_context → app_registry.AppContext → team-kit._register_notion → 등록 handler → notion.api.handle → operations.handle → api.request → app_scope.notion_request → api._request`를 실행했다. 두 가짜 프로필의 범위 있음/없음 4개 사례다. 최종 HTTP transport만 대역으로 바꾸었다. 허용 하위 페이지는 원 콘텐츠를 반환하고, 상위 판정 응답의 표식은 반환하지 않는다. 범위 밖 원 GET은 없으며 `APP_OUT_OF_SCOPE`, 빈 선택은 HTTP 0회와 `APP_SCOPE_REQUIRED`다. 실제 헤더가 같은 프로필의 가짜 자격값을 쓰는지 확인했고 금고·명부·config·가짜 자격 파일 바이트를 보존했다. 실제 네트워크 전송은 0회다.
- 수집 저장소의 실제 `hermes-soul-assemble`, `hermes-skill-assemble` 소스를 임시 폴더로 복사해 두 가짜 직원의 `write → check → lint`를 실행했다. 기존 registry의 선택값으로 실제 `config_assembly.assemble_config`도 실행해 선택 범위와 기존 활성 설정을 보존하는지 확인했다. 학습된 스킬은 조립 덮어쓰기를 거부하고 바이트를 유지한다. source 조각·가이드 내용·명부·금고는 모두 fixture이며 **운영 가이드북 내용이나 운영 조립 결과를 검증한 것은 아니다**.
- 실제 SessionDB lease API로 진행 중 턴을 만들고 실제 `gateway_restart.running_turns/restart`가 `BUSY`로 거부하는지 확인했다. 만료 lease와 손상 DB를 구별하고 손상 DB에서는 `BUSY_CHECK_FAILED`다. restart runner 호출은 0회다.
- [rollback-rehearsal.py](logs/task04/rollback-rehearsal.py)는 임시 사본의 원본 11개만 tar로 보존하고 두 패치 dry-run/적용·compile·해시 확인 후 archive에서 복원했다. 해시·mode 원상복원과 금고·명부·설정·DB fixture 무변경을 assert한다. 이 리허설은 실제 재시작이나 운영 코드 적용을 포함하지 않는다.

## 실행 결과와 재사용한 증거

9. **실행 검증**: 로컬 경로 입력은 실제 경로 대신 자리표시자로 남긴다. 명령의 인자·격리·redaction은 제출 실행기에 있다.

| 실행 | 실제 결과 | 증거 |
|---|---|---|
| `python3 -B remaining-launch.py <runtime> <core> <source-kit> <worktree> <documents>` | 최종 외부/하위 종료 **0**, **PASS 7**, FAIL/ERROR/NOT_RUN 0. 신규 6개 사례와 격리 probe 1개 | [remaining-run.json](logs/task04/remaining-run.json), [stdout](logs/task04/remaining-stdout.jsonl), [실행기](logs/task04/remaining-launch.py) |
| 최초 같은 실행 | 종료 **1**, PASS 6 / ERROR 1. fixture가 본체의 4열 lease 스키마에 2열 INSERT를 시도했다. 실제 SessionDB lease API로 fixture를 수정하고 재검사함. 제품·단정 변경 없음 | [최초 메타데이터](logs/task04/initial-attempt/remaining-run.json), [최초 로그](logs/task04/initial-attempt/remaining-stdout.jsonl) |
| `python3 -B rollback-rehearsal.py <source-kit> <worktree> <documents>` | 종료 **0**, archive 멤버 11개, 두 패치 dry-run·적용 종료 0, Python compile 성공, 원본 해시·mode 복원, 보호 fixture 4개 불변 | [rollback-rehearsal.json](logs/task04/rollback-rehearsal.json) |
| 읽기 전용 hash/alias·Git 상태 조사 | 종료 **0**. 운영 코드 11개가 원본 해시와 일치, 공유 alias 6개 모두 canonical 일치. 두 저장소 status 비어 있고 기준 HEAD 유지 | [read-only-research.json](logs/task04/read-only-research.json) |
| 제출 증거·개인값 패턴·링크·compile·이전 증거 해시 검사 | 최종 종료 **0**, 제출 파일 **18개**의 패턴/링크/compile 오류 0, 이전 수락 증거 **128개** 해시 불변 | [evidence-check.json](logs/task04/evidence-check.json) |

[결합 파일 해시](logs/task04/combined-hashes.json)는 이전 후보 그대로다. TASK-02 패치는 `5b5f3a5a1cfb0e7b9a3d440241745932a30f408083e6b1b7ad5d6acc2d7be017`, TASK-03은 `92acae77372fd74d5cf0022c21e049b36e51e6938c6e623b9e755e77159a5585`다.

기존 TASK-03의 결합 PASS 41, 회귀 57 passed, 네이티브 모델 8건, 의도한 mutation 실패 2/4건과 TASK-02 회귀 226 passed는 원본·환경·계약이 같아 재사용한다. 이번 신규 사례는 이전 41건에 더해 한 번에 실행한 전체 suite라는 뜻이 아니다. 새 mutation은 제품 변경이 없고 기존 권한 경계 mutant가 보존되므로 추가하지 않았다.

기존 snapshot `airport-check`는 결합 team-kit 코드·승인 기준선·구조 문서·가짜 owner 입력에서 종료 0이었다. 관련 원본 코드/패치 해시 불변을 확인했으므로 같은 snapshot을 반복하지 않았다. 이번에 추가한 실제 조립기 시험도 가짜 source/owner 기준이다. 운영 `./airport-check`, 운영 owner 값 대조, 운영 assembler는 **미실행**이다. 개인값 검사는 신규 제출물과 가짜 owner 입력 범위이며 실제 금고 전체 대조가 아니다.

## 읽기 조사로 구체화한 적용·복원 책임

실행 중 공유 `plugin-store/team-kit`이 코드 원본이고 운영 저장소 `hermes/plugin-store/team-kit`은 기존 `./sync` 수집 결과다. 설치 원본 11개를 읽어 원본 해시와 비교했지만 운영 금고·명부·설정·비밀 파일·대화 DB는 읽지 않았다. 수집 사본을 먼저 고치는 절차는 넣지 않았다. `./sync`는 본체 보관과 여러 수집 폴더 재생성을 포함하므로 후속 승인 범위를 명시하도록 했다.

재시작은 기존 관제/고정 CLI 관리 경로, 진행 중 턴과 active work 거부, 새 runtime의 실제 시작 시각·플랫폼 writer 일치 확인을 사용한다. 상태 미확인을 성공으로 바꾸지 않는다. 1시간 재시작 제한 때문에 복원 후 필요한 두 번째 재시작 경로까지 최초 승인에 명시해야 한다. 자동 우회·임의 kill·다시 연결·범위 재설정은 하지 않는다. 코드 복원은 11개 archive만 대상으로 하며 금고·대화·직원 설정은 롤백하지 않는다. 자세한 명령과 실패 조건은 적용 준비서가 원본이다.

## 미실행·부족 범위와 인계

10. **미검증/남은 위험**:

| 경계 | 상태와 구체 이유 |
|---|---|
| 독립 결합 후보 검토 | **미실행**. 최신 인계는 호스트 배정을 요구한다. 현재 독립 검토 artifact가 없고 새 배정 근거를 확인하지 못했다. 상태 파일의 기존 reviewer 기록은 이전 계획 검토를 설명하므로 제품 결합 독립 검토로 세지 않았다. 이 구현 담당은 다른 에이전트를 실행하거나 자기 후보를 독립 승인하지 않았다. |
| 전체 부모 턴 실행기 | **미실행**. 기존 하네스는 실제 `_collect_pre_llm_call_context`에서 시작하고 실제 SessionDB 저장 API를 수동 호출한다. `conversation_loop.run_conversation → _run_conversation_turn → build_turn_context → _persist_turn_start` 전체 호출은 실행하지 않았다. 이 경로는 AIAgent 인스턴스·공급자 응답 루프·세션 admission/finalization fixture가 필요하며 현재 하네스에 없다. 새로운 Notion/조립 성공은 이 순서 증거를 대신하지 않는다. 소스 읽기만으로 통과라 하지 않는다. |
| 실제 가이드북·직원 조립 | **미실행**. 실제 조립 함수 경로는 fixture로 통과했지만 실제 운영 조각·선택 목록·개인 정책의 호환성은 확인하지 않았다. 운영 입력 조립/쓰기는 이번 허용 범위가 아니다. |
| 실제 Notion·관제 창·사용자 읽기 재시도 | **미실행**. 상위 handler는 최종 HTTP 대역까지이고 실제 자격/선택값·API는 사용하지 않았다. 실제 선택값 유실은 여전히 미확정이다. |
| 실제 적용·진행 중 턴 조회·재시작·복원·sync·커밋·푸시 | **미실행**. 이번 인계에서 금지. 관리 경로·busy 검사는 코드 조사와 fixture 증거다. |

11. **범위 밖 상태/부채**: `tasks.md`의 수락 시험 상태 문구는 T04b 미해결을 남기고 있으나 최신 canonical verdict는 TASK-03의 T04c 후보 수락이다. 현재 인계와 verdict에 따라 진행했고 계획 문서는 수정하지 않았다. 기획 담당이 과거 T04b 관측과 현재 후보 상태 표현을 정리할 수 있다. 새 제품 결함을 확인한 것은 아니다.
12. **검토 요청**: 독립 검토 배정과 실제 부모 실행기 증거의 추가 필요성을 처분하고, 공유 코드 원본/수집 사본 책임·수집 범위·복원용 재시작 승인 단위를 확인해 달라. 수준 2 준비 결과를 운영 성공으로 확대하지 않는다.
13. **검토 대상 상태**: 실행 worktree 브랜치 `role-workflow/18-4170ef93`, HEAD `0bcf63535df381e491c99af9cbef41179b7cd79f` 그대로다. 운영 저장소 HEAD도 위 기준 그대로다. 제품 원본/수집 사본/본체/운영 설정 수정, 운영 적용·재시작·커밋·푸시는 없다. 작업 산출물은 계획 담당 문서 폴더에만 기록했다. 다음 담당은 이 보고서와 적용 준비서를 검토하고 호스트 독립 검토 및 미충족 증거를 처리한 뒤 별도 운영 승인 절차를 정한다.
