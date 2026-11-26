# TASK-03D-1-R1 구현·자체 시험 보고

[확인] V-HNA-D1-01/02와 비차단 보완을 지정 worktree의 별도 격리 후보에서 수정했다. 직전 후보의 hint-only 표시와 종료되지 않는 preflight 기록을 대체했다. 자체 시험 수준2의 결과를 검토로 반환하며 최종 독립 판정·운영 적용 성공으로 표시하지 않는다.

후보는 `WORKTREE/.build/task03d-1-r1-local/kit`이다. 직전 `task03d-1-local/kit`과 기존 증거는 보존했다. HEAD는 `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`이며 Git diff/status는 비어 있다. 기획/설계/수락 명세 원본은 수정하지 않았다.

## 제출 변경본

| 산출물 | 적용 시작점 | SHA-256 |
| --- | --- | --- |
| [product.patch](logs/task03d-1-r1/product.patch) | 고정된 설치 before, 제품 누적 8파일 | `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5` |
| [tests.patch](logs/task03d-1-r1/tests.patch) | 같은 before, 시험 누적 5파일 | `a2e37f8afd0446e556f8b16274ab19f17cbfcf5237aad322d6b1bfe32b75990e` |
| [product-delta.patch](logs/task03d-1-r1/product-delta.patch) | 검토된 직전 D1 후보, 제품 3파일 | `06b834ce4ce378af56fe72fd22233b0b122deb55ea754cd6e5eca3238f13a24d` |
| [tests-delta.patch](logs/task03d-1-r1/tests-delta.patch) | 같은 직전 후보, 시험 3파일 | `ecc68f2e2b9f234a2c0a1d9893a49c670d930d4334ad04323455775c226d903c` |

설치 기준과 Git HEAD는 다르므로 HEAD만으로 before를 재구성하지 않는다. 파일별 전후 해시·신규 파일은 [누적 해시](logs/task03d-1-r1/candidate-hashes.json), [R1 해시](logs/task03d-1-r1/delta-hashes.json)에 있다. 두 패치 쌍을 연달아 중복 적용하지 않는다. 코드 변경은 기존 `__init__.py`, `app_setup.py`, `notion/api.py` 세 책임 자리에 한정했다.

## 지적별 수정과 계약 근거

**V-HNA-D1-01 — 표시 소비자 연결 보완.** app_setup의 확인된 부모·최상위·미확인 안내를 기존 label에 결합했다. UUID value, 옵션 ID 계산·동명 구별·선택 원본은 그대로다. 문자열 추가 후 기존 출력 한도를 검사하므로 늘어난 label도 한도에 포함된다. 실제 setup→connect→gate의 선택 options를 시험하고, 가짜 gate JSON을 변경하지 않은 Swift `ConnectionModels.swift`와 함께 컴파일해 실제 `ConnectionNext.Option.label`로 디코딩했다. `ConnectionsWindow`의 `Toggle(option.label, ...)` 소비도 소스로 대조했다. 부모 문구·미확인 안내·DB 종류와 빈 selected가 유지됐다. AppKit 화면을 띄우거나 실제 사용자 선택을 한 증거는 아니다.

**V-HNA-D1-02 — 호출 수명 연결 보완.** 실제 host `agent/tool_executor`와 `hermes_cli/middleware`에서 tool_execution은 preflight/승인/dispatch 전체를 감싸고, dispatch는 단일 사용임을 확인했다. plugins_dispatch는 hook worker에 Context를 복사한다. terminal post_tool_call은 정상 결과뿐 아니라 오류·생략·취소 및 포기한 worker에도 전달하는 관측 계약이다. 해당 core 소스의 해시는 [감사](logs/task03d-1-r1/evidence-check.json)의 coreContractHashes에 기록했다.

기존 Notion 등록 함수가 동일 API 인스턴스의 budget 미들웨어와 post observer를 등록한다. middleware 진입에서 독립 invocation 예산을 만들고, guard/handle/중첩 부모·공유 증명은 같은 ContextVar 객체를 쓴다. preflight 자체는 더 이상 전역 대기 기록을 만들지 않는다. 기존 메모리 map에는 실행 중인 middleware frame만 최대128건 인덱싱하며, 성공·예외·BaseException 취소·실행 생략 모두 finally에서 닫고 제거한다. 별도 영구/공개 장부나 본체 변경은 없다.

terminal observer는 정확한 home/session/turn/tool_call_id의 객체만 닫아 인덱스에서 제거한다. 포기된 worker가 계속 살아 있어도 복사한 Context의 같은 객체에는 closed 표시가 남는다. 중첩 read_budget나 늦은 handle이 이를 새 예산으로 바꾸지 못한다. 정상 finally가 뒤늦게 실행돼도 다른 frame을 제거하지 않는다. 종료 문맥의 예산 오류에는 middleware_hard_stop을 지정하여 host의 오류 복구가 dispatch를 재개하지 못하게 한다. HTTP 카운터 확인/증가는 기존 lock으로 묶어 공유 hook worker 간100회 초과를 막았다.

활성128건은 deadline이 지났다는 이유만으로 임의 퇴출하지 않는다. 그동안129번째 진입은 한정 거부하고, frame/terminal 종료로 정리되면 새 호출은 새 예산으로 진행한다. 종료된 동일 문맥의 늦은 worker와 새 독립 호출을 구별한다. 실제 host가 보장하는 단일 middleware 진입/동일 호출 ID 전달 계약에 연결한 것이며 임의의 외부 코드가 종료된 ID로 middleware 자체를 재호출하는 별도 프로토콜은 만들지 않았다.

**비차단 보완.** 중복 common_id 키를 기존 한 정의로 합쳐 work 역할 block 읽기와 기존 private 정책 설명을 함께 유지했다. readonly/일반/full_api note와 schema 설명에 children의 직접 자식 목록·cursor/has_more, 기존 page의 본문 요약, DB 행의 query 경로를 구분했다.

## 실제 검증과 도달 범위

| 항목 | oracle·실행 경로 | 결과 |
| --- | --- | --- |
| AT-HNA-07~09 | 기존79개 수락 단언을 유지. 부모/미확인 단언은 앱이 소비하는 label을 검사. preflight→handle deadline 시험은 실제 host middleware 안에서 같은 무전송 실패를 검사 | 최종 수락90 passed에 포함 |
| 중단 수명 | 성공·예외·asyncio.CancelledError·실행 생략 각각130회 preflight. 매번 clock deadline 경과·동일 문맥 재충전 거부·종료 후 map0. 새 호출 및 다른 홈 성공 | 통과 |
| 활성 상한 | 별도 Context로128개 활성 frame을 유지하고 deadline 경과. 활성 객체 비퇴출·129번째 한정 거부·종료 후 기록0과 새 호출 성공 | 통과 |
| 늦은 worker | 실제 host middleware에서 실행 중인 thread에 terminal 취소 통지. 무관 ID 통지는 영향 없음. 취소 객체를 유지한 worker의 늦은 handle은 HTTP0으로 거부, 독립 호출 성공 | 통과 |
| 동시성 | hook의 Context 복사와 동일하게4 thread가 한 객체를 공유. 시도120회 중 HTTP100회만 전송. 소진된 문맥에서 중첩 재시도 거부 | 통과 |
| 취소 직전 race | middleware 입장 후 dispatch 전 취소. 실제 host chain의 fail-open 복구 없이 hard stop, handler 미실행 | 통과 |
| 등록 경로 | 실제 plugin `_register_notion`이 같은 API 인스턴스의 tool_execution/post_tool_call을 등록. 기존 전체 plugin 등록 회귀도 유지 | 통과 |
| Swift 소비자 | 실제 gate choices→변경하지 않은 Swift Option 디코딩→label 및 selected 확인. Toggle은 동일 필드 사용 | 컴파일/실행 각각0. 실제 화면 조작 미실행 |
| 보호/쓰기 회귀 | scope/shared/private·호환·승인·journal/undo·실패 후 batch 중단·안전 출력 등 기존 영향12파일 | 474 passed |

기존 수락 명세의 기대값·skip/xfail·보호 경계는 완화하지 않았다. 기존 plugin 등록 시험의 가짜 host에는 실제 host의 필수 register_middleware를 추가했으며 도구 등록/비활성/배경 쓰기 거부 단언은 그대로다. 실제 네트워크·서브프로세스·fixture 밖 데이터 접근은 Python 실행기에서 차단했고 예상 밖 거부는0이다. clock·HTTP·가짜 명부/DB·host 등록 수집기 및 CLI 전송만 대역이다. 예산·분류·scope/shared/private·승인/저장/undo 코드를 성공 대역으로 치환하지 않았다.

명령은 작업 문서 폴더 기준이며 WORKTREE 인수는 지정 구현 worktree다.

| 명령 | 실제 종료/결과 | 로그 |
| --- | --- | --- |
| `python3 -B logs/task03d-1-r1/run.py WORKTREE acceptance` | 최종 종료0,90 passed, 최종 후보 해시 일치 | [acceptance-04](logs/task03d-1-r1/acceptance-04-run.json), [stdout](logs/task03d-1-r1/acceptance-04-stdout.log) |
| `python3 -B logs/task03d-1-r1/run.py WORKTREE regressions` | 최종 종료0,474 passed, 최종 제품/시험 해시 일치 | [regressions-02](logs/task03d-1-r1/regressions-02-run.json), [stdout](logs/task03d-1-r1/regressions-02-stdout.log) |
| `python3 -B logs/task03d-1-r1/run-swift.py WORKTREE` | swiftc 종료0, 실행0 | [swift-run](logs/task03d-1-r1/swift-run.json) |
| `python3 -B logs/task03d-1-r1/mutations.py WORKTREE` | 실행기 종료0,7종 각각 pytest 종료1·의도 단언 실패, 바이트 복원 | [변이 결과](logs/task03d-1-r1/mutation-results.json) |
| `python3 -B logs/task03d-1-r1/check-evidence.py WORKTREE` | 최종 종료0, 누적/델타 dry-run·적용·역복원12명령 각각0, 전후 바이트 일치 | [최종 감사](logs/task03d-1-r1/evidence-check.json) |

새 변이는 hint-only3개, 수명 등록 제거1개, finally 정리 누락9개, closed 무시/늦은 재충전2개, 중첩 예산 초기화19개, 활성 상한 우회1개, 다른 호출 종료1개를 검출했다. import/collection 실패를 검출로 세지 않았고 예상 밖 격리 거부는0이다. 초기11종 중 중첩 예산 초기화는 변경 영향으로 이번에 재검증했다. 나머지 root-only/ancestry/중앙 read/shared/private/쓰기 상태·inverse/app_ready/HTTP 원문/출력 fallback 변이는 기존 D1 증거를 보존·참조한다. 해당 제품 분기들은 R1 delta에서 바꾸지 않았고 전체 수락·관련 회귀로 영향 경로를 다시 확인했다. fixture에 host 계약 메서드를 추가한 마지막 변경은 새 변이 대상 함수나 R1 시험을 바꾸지 않았다.

## 실패 시도·보존·다음 경계

acceptance-01 종료1은128개 Context를 중첩한 시험에서 가짜 manager의 `_report_hook_failure` 부재가 표면화된 실패다. 원 로그에 RecursionError 자체는 남지 않았다. 같은 제품 후보에서 시험의 재귀 한도만 늘리고 finally로 복원한 acceptance-02가 통과했으므로, 깊은 중첩의 시험 구성 영향으로 추정·분류한다. 제품 오류라고 단정하거나 최초 원인이 직접 기록됐다고 표시하지 않는다. regressions-01 종료1은 기존 가짜 host의 register_middleware 누락1건으로, 위 fixture 보완 뒤 통과했다. 최초 패치 감사는 명령들이 종료0이어도 문맥 없는 delta 역패치의 줄 위치가 달라지는 것을 해시로 검출해 종료1이었다. [실패 증거](logs/task03d-1-r1/replay-attempt01.json)를 보존했다. 제품 패치에 문맥3줄을 포함하고 다시 검사하여 누적/델타 역복원 바이트까지 일치시켰다. 이 과정은 임시 사본에만 쓰며 제품 후보를 바꾸지 않았다. 최초 문서 검사 종료1은 아직 생성 전인 검사 결과/해시 목록 링크2개를 발견한 생성 순서 오류였다. document-attempt01.json에 보존하고 산출물 생성 순서를 정리한 뒤 재검사했다.

[baseline](logs/task03d-1-r1/baseline.json)과 최종 감사에서 설치 코드539개·검토26개·gate/UI4개·기존 작업 산출물463개·기존 archive13+3개 및 직전 후보11파일을 보존했다. 부모 자료와 기존 manifest/archive/제출 패치는 덮어쓰지 않았다. 새 보고/로그는 이 R1 폴더에만 추가했다. Swift 모델과 화면 소스도 변경하지 않았다.

[미실행] 운영 apply/restore·공유 수집 편집·실계정/API·비밀 조회·권한 확대·재시작(0회)·sync·개인자료 정리·커밋·푸시. AT-HNA-06/10 실제 연결/읽기는 미충족으로 유지한다. 이 결과는 고위험 운영 준비나 최종 독립 검토를 대신하지 않는다. 계획 담당은 실제 R1 delta·수명 계약·시험/변이 증거를 재검토해 지적 해소 여부를 판정해야 한다. 이후 단계로 자동 진입하지 않는다.

신규 보고·증거의 Python/JSON 구문·지정 개인값 패턴·로컬 링크는 `python3 -B logs/task03d-1-r1/check-documents.py`로 검사했다. 결과는 [document-check](logs/task03d-1-r1/document-check.json), 전체 제출 산출물 해시는 [artifact-hashes](logs/task03d-1-r1/artifact-hashes.json)에 있다.
