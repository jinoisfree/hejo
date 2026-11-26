# TASK-04b 구현 인계 — 실제 전체 턴의 격리 검증

1. **받은 설계**: [handoff-task04b.md](handoff-task04b.md). 고위험 결합 후보의 누락된 수준 2 증거만 추가한다. hejo 기준은 `0bcf63535df381e491c99af9cbef41179b7cd79f`, 수집 저장소 기준은 `b32048c813aefa72be778eaa7dca51815a9de429`다. [canonical verdict](../4170ef93-9636-4cb2-8302-4a40faedbf44/verdict.md)의 TASK-04 부분 완료와 전체 턴 미실행 지적을 확인하고 착수했다.
2. **구현자 판단**: 배정된 격리 검증·증거 제출을 마쳤다. 제품 전체는 독립 검토·실환경 확인이 남아 있다. 최종 제품 완료나 운영 적용 준비 완료를 선언하지 않는다.
3. **실행 구조**: 실제 `AIAgent.run_conversation → conversation_loop.run_conversation → _run_conversation_turn → build_turn_context → _collect_pre_llm_call_context → lifecycle → 등록된 team-kit 준비 훅`을 실행한다. 이어 실제 `_persist_turn_start → _persist_session → _flush_messages_to_session_db`가 현재 사용자 메시지를 저장하고, 가짜 공급자의 `team_work(action=list)` 호출을 실제 도구 실행기와 등록 핸들러가 처리한다.
4. **변경 위치**: 이 보고서와 [logs/task04b/](logs/task04b/)의 하네스·실행기·로그만 추가했다. TASK-02·03 패치, 기존 증거, 적용 준비서와 제품 파일은 변경하지 않았다. 실행 코드·가짜 홈·명부·문 어댑터·실제 SessionDB는 지정 worktree의 `.build` 임시 폴더에서 만들고 제거했다.
5. **설계와 차이**: 제품 설계 변경 없음. 재사용 음성 시험의 가짜 공급자 응답 지점에서 현재 실행의 `_current_turn_id`만 과거 정상 턴 ID로 고장 주입한다. 현재 세션과 본체 lease는 유지한다. 이는 공급자가 실제로 ID 변경 권한을 가진다는 주장이 아니라, 실제 디스패처에 오래된 증거를 제시하는 격리 시험이다. 권한·준비·저장 함수를 대역으로 바꾸지 않았다.
6. **대역·관측과 수명**: 외부 SDK의 클라이언트 생성과 응답, 모델/도구 노출 설정, 입력 문 어댑터 및 가짜 사장 자료만 대역이다. 시스템 프롬프트는 fixture 값이며 외부 파일/기억 부트스트랩은 생략한다. 실제 플러그인 관리자에 원본 준비 훅과 원본 `W.handle`을 호출하는 관측 핸들러를 등록한다. 호출 프로파일러는 원본 함수를 교체하지 않고 call/return과 현재 메시지 행 유무를 읽는다. 준비 시 실제 영속 증명 및 `W.authorized`를 호출해 거부를 확인한다. 시험에서 현재 사용자 행을 수동 append하거나 준비·저장 핵심 함수를 직접 호출하지 않는다. [최종 실행된 runner](logs/task04b/executed-runner.py)는 이전 시험 함수가 포함되지 않도록 공통 fixture 부분만 가져왔다. 제출 스크립트는 재현 증거이며 제품에 설치하지 않는다.
7. **변경 성격**: 새 제품 의미 변경·리팩토링 없음. 이미 수락한 두 후보의 실제 턴 통합 검증이다. [원본/결합 해시](logs/task04b/combined-hashes.json)는 TASK-04와 동일하다.

## 시험과 실제 결과

8. **보호 계약**: 현재 입력 인증은 DB 저장 전 준비에만 쓰이며, 실제 도구 권한은 저장 후 현재 세션·턴·메시지와 일치해야 한다. 배경·자식 실행에는 이 준비를 열지 않는다. [turn-harness.py](logs/task04b/turn-harness.py)와 [turn-launch.py](logs/task04b/turn-launch.py)가 실행 원본이다.

| 사례 | 실제 준비/저장/도구 결과 |
|---|---|
| 정상 | 현재 DB 사용자 행 없음 → 기억·업무·진단 준비 모두 성공. 준비 중 영속 증명 없음, 업무 권한 거부. 실제 본체 저장 뒤 같은 세션·턴의 `team_work(list)` 성공. |
| 다른 세션의 증거 재사용 | 정상 seed 턴이 실제 저장·도구 성공으로 과거 바인딩을 만든다. 새 세션·새 메시지 턴에 그 바인딩을 주입한다. 현재 DB 저장 후 실제 도구가 `session bound` 오류로 거부한다. |
| 같은 세션의 과거 턴 재사용 | 별도 정상 seed 뒤 새 메시지·새 턴에 과거 바인딩을 주입한다. 현재 DB 저장 후 실제 도구가 `message bound` 오류로 거부한다. 기억 문맥은 같은 세션의 기존 snapshot 중복 억제로 비어 있고 업무·진단 준비는 성공한다. 이는 정상 최초 턴의 세 준비 성공 단정을 대체하지 않는다. |
| 배경 | 실제 세션 문맥에 `cron_session=1`을 넣고 전체 턴에 진입한다. 세 준비 모두 비어 있고 실제 저장 뒤 도구는 human/background 검사로 거부한다. |
| 부모가 있는 자식 실행 | 실제 AIAgent의 `parent_session_id`를 설정하고 전체 턴에 진입한다. 세 준비 모두 비어 있고 실제 저장 뒤 현재 업무 바인딩이 없어 도구를 거부한다. **root 실행기를 호출했다는 사실과 자식의 부모 세션 존재는 별개**이며 로그의 `root_driver`와 `parent_session_present`로 구별했다. |

서로 다른 두 seed도 실제 전체 턴을 실행한다. 최종 합계 **PASS 8 = 목표 사례 5 + 정상 seed 2 + 격리 probe 1**, **OBSERVED 8 = 턴 추적 7 + 격리 효과 관측 1**, FAIL/ERROR/NOT_RUN 0이다. 각 턴의 실제 공급자 응답은 2회이고 실제 도구 핸들러는 1회 실행된다. 재사용 2건은 기존의 유효한 바인딩을 의도적으로 잘못 사용하는 음성 고장 주입이다. 제품 mutant는 새로 만들지 않았으며 이전 권한 경계 mutation 증거를 보존한다. 기존 41·57·226·7건과 준비서·복원 리허설은 반복하지 않았다.

9. **실행 명령과 증거**: 경로는 공개 문서에서 자리표시자로 기록한다. 실제 입력은 로컬 CLI 인자로만 전달했다.

| 명령 | 실제 종료·검증 대상 | 로그 |
|---|---|---|
| `python3 -B turn-launch.py <runtime> <core> <source-kit> <worktree> <documents>` | 최종 외부/하위 **0**, `timedOut=false`, 위 PASS 8·OBSERVED 8. TASK-02 다음 TASK-03을 적용한 같은 결합 후보 | [turn-run.json](logs/task04b/turn-run.json), [stdout](logs/task04b/turn-stdout.jsonl), [stderr](logs/task04b/turn-stderr.log) |
| `python3 -B check-integrity.py <runtime> <core> <source-kit> <worktree> <documents> <installed-kit>` | **0**. 원본 585개 snapshot·후보 11개·두 패치·runtime·관련 core 합계 20개·실행 하네스 해시 일치. 설치 원본 11개 일치, 두 저장소 clean/기준 HEAD 유지, 임시 fixture 0 | [final-integrity.json](logs/task04b/final-integrity.json) |
| `python3 -B check-evidence.py <documents> <worktree>` | 최종 **0**. 제출물 33개, 개인값 패턴·문서 링크·compile 오류 0, 이전 수락 증거 146개 해시 불변 | [evidence-check.json](logs/task04b/evidence-check.json) |

프로파일 추적은 준비 소비자의 반환 시점마다 **현재 메시지의** DB 행과 영속 증명이 없음을 확인한다. 이전 메시지가 존재하는 재사용 시험에서 단순히 DB가 비었는지를 검사하지 않는다. 실제 준비 수집 반환보다 저장 시작이 뒤이며, 실제 저장 반환에 현재 사용자 행이 생기는 순서를 assert한다. 원본 core는 수정하지 않았다. 외부 SDK 생성만 전체 턴 동안 대역으로 두어 본체가 요청마다 새 클라이언트를 만드는 경로도 격리했다.

감사 guard는 임시 폴더 밖 쓰기와 임시 홈·읽기 전용 core/runtime/표준 라이브러리 밖 읽기, 네트워크·자식 프로세스를 거부한다. 격리 probe 뒤 추가로 네트워크 시도 1회·프로세스 시도 1회가 **거부**됐고, 파일 접근 거부 등을 포함한 총 174건을 관측했다. 이 수치를 외부 전송 성공으로 세지 않았다. 실제 외부 통신·운영 실행은 없다. OS 인증서 접근 차단에 따른 truststore 경고는 보존했다. stderr의 `Timeout (0:00:30)!`는 관측용 faulthandler의 스택 덤프이며 실행 제한 초과가 아니다. 최종 실행은 90초 제한 안에 스스로 종료했다.

### 보존한 초기 실패와 보완

- [attempt01](logs/task04b/attempt01/): 외부/하위 종료 1. 기본 tool search가 업무 도구를 deferred로 분류해 가짜 공급자의 직접 도구 호출 조건을 만족하지 못했다. fixture 도구 노출 설정을 명시했다.
- [attempt02](logs/task04b/attempt02/timeout.json): 외부 종료 1, 180초 `TimeoutExpired`. 공급자의 요청별 클라이언트 생성 인터페이스를 대역 범위에 포함하지 못한 fixture 결함이다. 당시 실행기가 예외 전 captured stream을 저장하지 않아 하위 최종 종료 코드·stdout/stderr는 **확인 불가**다. 실행된 runner와 해시는 보존했다. 이후 Popen 종료/출력 수집을 보완했다. 실패 로그가 완전한 것처럼 보고하지 않는다.
- [attempt03-normal](logs/task04b/attempt03-normal/turn-run.json): 정상 단독 외부/하위 종료 0, PASS 2·OBSERVED 1. 같은 실제 경로를 확인한 중간 증거다.
- [attempt04-boundaries](logs/task04b/attempt04-boundaries/turn-run.json): 외부/하위 종료 1, PASS 6·FAIL 2·OBSERVED 7. 세션 자체 변경은 본체 lease가 도구 전에 차단했으며, 같은 세션의 기억 snapshot 중복 억제를 fixture 기대값이 고려하지 못했다. 최종에는 현재 세션/lease를 보존한 과거 바인딩 고장 주입과 명시적인 중복 억제 기대를 사용했다. 정상의 세 준비·저장 순서·같은 턴 도구 성공 단정은 유지했다. 제품 변경으로 통과시킨 것이 아니다.

첫 제출물 검사는 개인값 패턴 검사 종료 0이나 아직 생성되지 않은 자체 결과 링크 1개 때문에 종료 1이었다. [초기 기록](logs/task04b/submission-attempt01.json)을 보존했고 결과 파일 생성 후 최종 제출물을 다시 검사했다.

## 남은 범위와 검토 요청

10. **미실행**: 독립 결합 후보 검토는 배정 근거와 `independent-review.md`를 확인하지 못했다. 호스트 배정 책임을 구현자가 대신하지 않았다. 실제 운영 가이드북/직원 조립·선택값, 실제 Notion/관제 창·사용자 읽기 재시도·선택값 유실 원인, 운영 적용·진행 중 턴 조회·재시작·sync·복원·커밋·푸시는 이번에 실행하지 않았다. 도달한 증거는 **수준 2**, 운영 성공 증거는 아니다.
11. **범위 밖 발견**: 제품 부채 추가 확인 없음. 첫 재사용 구성에서 확인한 lease 차단과 반복 기억 문맥 중복 억제는 기존 보호/동작이다. 과거 문서의 전체 턴 미실행 표시는 당시 기록으로 보존했으며, 최신 canonical 판정의 반영은 계획 담당에게 맡긴다.
12. **검토 요청**: 성공 대역이나 수동 저장 없이 실제 부모 실행 순서를 관측했는지, 과거 세션/턴 고장 주입이 검토 목적에 맞는지, root 실행기와 `parent_session_id` 경계를 분리했는지 확인해 달라. 독립 배정이 계속 없으면 인계서대로 기획 담당이 input으로 배정을 확인하며 같은 준비 작업을 반복하지 않는다. 릴리즈 통합·공유 운영 재시작은 18번 기획 총괄이 맡는다. 이 보고는 운영 변경 승인이나 다른 세션의 완료 확인을 대신하지 않는다.
13. **검토 대상**: 실행 worktree 브랜치 `role-workflow/18-4170ef93`, HEAD `0bcf63535df381e491c99af9cbef41179b7cd79f`. 수집 저장소 HEAD `b32048c813aefa72be778eaa7dca51815a9de429`. 두 저장소의 제품 변경·커밋 없음. 후보 패치 SHA-256은 TASK-02 `5b5f3a5a1cfb0e7b9a3d440241745932a30f408083e6b1b7ad5d6acc2d7be017`, TASK-03 `92acae77372fd74d5cf0022c21e049b36e51e6938c6e623b9e755e77159a5585`로 유지한다. 푸시·운영 반영은 없으며 새 푸시 대상도 만들지 않았다. 다음 담당은 이 증거를 검토해 TASK-04b 판정을 갱신하고 독립 검토·실환경 증거를 처리한다.
