# HEJO-LINK-TALK 구현 보고 (TASK-01 team-kit · TASK-02 hejo 문)

2026-11-29 · 구현·자체 시험 담당 · spec 4판(2a절 우선) · 서버 적용(TASK-03)·재시작·실제 글·실제 삭제·푸시는 하지 않았다. 완료 판정은 검증 담당 몫이다.

사실 표기: `[확인]` 실행·코드로 본 것, `[미실행]` 하지 않은 것(사유 적음).

## 1. 커밋

| 몫 | 저장소 · 브랜치 | 시작 | 커밋 |
|---|---|---|---|
| TASK-01 team-kit | 운영 저장소 `hermes-hejo-jino-link-talk-20261129` | `ee4ab72b` | `0d4995ef8fbc53912052b4af438a8cc7b0844839`, `8e7a65934ab832a9fa974dfed990858f42c3b228`(실제 호출 길 시험) |
| TASK-02 공개 문 | hejo `hejo-link-talk-public-20261129` | `github/main` `f85f205` | `40ca6cc6c58d41de27fb24feb95af9fc9797025a` |
| TASK-02 운영 문 줄 | hejo `hejo-link-talk-ops-20261129` | `392c23f` | `73f31ef5c9382ef3498767f92cecf248656fd412` |

모두 각 worktree 브랜치에 `git commit --only`로 커밋했다. 푸시 없음. 후보 패치·sha256: 각 worktree `.build/link-talk/candidate/`(team-kit `team-kit-link-talk.patch` sha256 `8b63110f…`). 증거: 각 worktree `.build/link-talk/`(README.md가 파일별 설명).

## 2. 바꾼 것

### TASK-01 (team-kit, `hermes/plugin-store/team-kit/lib/…`, 원본 한 벌 `team-delegation`은 링크라 사본 없음)
- **새** `hermes_packs/linked_work/work_forget.py` — 조정자. `find`(읽기만: 장부 + 모든 저장소 + 원본 앱 목록 → 체크 이름·본문 줄·"확인하지 못한 곳"), `forget`(순서 a→c→b→d→e, 단계 전·후 `deleted_rows`·`forget.done` 저장, 이어 하기), `restore`, `main`(되살리기 명령). 저장소 목록 `REPOS`만 갖고 파일 형식은 모른다.
- 저장소별 `forget_snapshot`/`forget_remove`/`forget_restore`를 그 저장소를 쓰는 기존 모듈에 추가: `work_content`(공통 `works` 도우미), `work_sync`(S1·S9), `work_capture`(S2 미완료만·M-2), `notion_completion_sync`(S3, 감시와 같은 `.lock` 사용), `link_decisions`(S4, 질문 항목 유지), `conflict_decisions`(M-1), `work_runtime`(S5 참조만), `wait_jobs`(S6, 크론 작업 제거), `project_links`(S7, 프로젝트 저장소 두 곳), `gap_review`(S8), `obsidian_notes`(S10 `common_id` 속성 비움), `diagnosis_requests`(D1 `.checks` 포함)·`diagnosis_records`(D2 줄). 장부는 `common_work_links.CommonWorkStore.forget_*`(자식 표 → 영수증 → `common_work`, 한 트랜잭션).
- `link_decisions.py`: 판정(삭제·거절·제목 하나·안내), 체크 목록 질문(🔴, `[[체크: …]]`, `제출:` 없음), 열린 질문의 답(`선택: …`, `건너뛰기`·`취소`, 다섯 이름 밖 낱말 무시), 질문 하나만 열림, `handle`을 잠금 안 판정 + 잠금 밖 작업(원본 삭제는 잠금 밖), 결과·되돌림 문장, `default_call_tool`. `Decisions` 생성자에 `source`·`call_tool`·`owner_check`·`clock`(기존 호출은 그대로).
- 체크 목록 허용(D4-1): `button_policy.SCRIPT_CHECKLISTS`+`script_checklist_allowed`, `guard`, `reply_buttons.extract_checklist(script=…)`, `delivery.presentation`·`slack_blocks.apply`가 스크립트 이름을 넘긴다. 운영 정책 파일은 열기만 했고 바꾸지 않았다.
- `hermes/bin/hermes-work-forget`(되살리기 명령, `--restore <결정키> [--yes]`). 서버에는 TASK-03에서 설치한다.
- 문서: 보고 담당 직원 설명서(삭제 흐름 절), `docs/학습과-알림.md`(스크립트 소유 체크 목록), `ops-targets.md`(되살리기 절차·연습 기록).
- 시험 `team-kit/tests/test_link_talk.py` 34개.

### TASK-02 (hejo 문, 공개·운영 줄 같은 변경)
- `gate/discord.py`: `waiting_card`가 체크 목록 글도 포함, `checklist_view`(Select min 0·max n + `작성`·(`can_skip`이면) `건너뛰기`), `checklist_interaction`(방법 A: 고르면 `interaction.response.edit_message`로 고른 옵션 `default`를 다시 그림, `작성`은 `interaction.message.components`의 `default`로 읽어 앱과 같은 `선택: …`을 `adapter.receive`로 사장 글로 넣음, `건너뛰기`는 `건너뛰기`), `component_signature`가 Select를 읽음(`default` 제외). 새 레코드 종류·통신 규격 변경 없음. 두 줄의 `gate/discord.py`는 바이트 동일.
- `gate/README.md`에 디스코드 체크 목록 설명. 시험 `tests/acceptance/test_discord_checklist.py` 9개, `gate/tests/test_checklist_questions.py` 4개(앱이 쓰는 "대기" 판정).

## 3. 계획과 달라진 점·판단

1. **원본 삭제의 `td`**: `td`를 얻는 길을 찾는 대신 호스트의 공식 진입 `model_tools.handle_function_call(name, args, skip_pre_tool_call_hook=True)`을 쓴다(승인 단추 검사만 건너뛰고 실행 미들웨어는 그대로, `app_tools.source`+`host_source`로 이벤트 `source`의 소유자 대화를 묶음, 호출마다 `owner_chat` 확인). 등록되지 않은 도구는 `LookupError`로 그 원본이 실패한다. 이 길의 실제 호출은 [미실행](§5).
2. **시험 위치**: 수락 시험 명세는 문 시험을 `gate/tests/`로 적었으나 디스코드 시험 도구(`gate`·`lab`·`FollowHook`)는 `tests/acceptance/`에 있어 같은 자리에 두었다. 도구가 필요 없는 투영 시험만 `gate/tests/`.
3. **재고가 spec 사례와 다른 점**(`.build/link-talk/inventory.md`): 실제 항목에 프로젝트 저장소(S7) 한 행과 장부 영수증 한 행이 있고, D2는 3줄(한 줄은 본문에도 id), S9 `task-reminders-sync.json`은 `works[id]`와 본문 문자열 안에 id가 있다. 모두 코드에 반영했다. 다른 직원 홈에는 같은 id가 없다.
4. 재확인은 "체크 이름 + 원본 목록"만 비교한다(개수 비교는 감시 작업이 사이에 기록을 만들어 괜한 재질문이 나서 뺌).
5. 기다림 작업(S6)은 되살릴 때 취소된 기록으로만 돌아온다(크론 작업은 다시 만들지 않음 → 저절로 울리지 않음).
6. 앱 되돌리기 장부(M-3)는 지우지 않고 "남김"이다(spec 2a D4-5).

## 4. 시험 결과

| 시험 | 기준(시작 커밋) | 후보 | 비고 |
|---|---|---|---|
| team-kit `tests/test_link_talk.py` | — | **34 통과** | AT-LT-01·02·03·05~19(13b·13c·13d 포함), 임시 `HOME` |
| team-kit 전체 `tests` | 10 실패·5655 통과 | 10 실패·5688 통과(+33, 이후 +1 추가 시험) | 실패 목록 같음(hna·live_soul, `diff` 없음) |
| team-delegation 전체 | 7 실패·3240 통과 | 7 실패·3240 통과 | 실패 목록 같음 |
| `./airport-check` | 종료 0, boundary 79 | 종료 0, boundary 79 | 기준선 증가 없음 |
| 운영 저장소 `tests/` 일부(starter·plugin_store·sync·shelf·public_installation) | — | 185 통과 | |
| 공개 문 `gate/tests tests/acceptance` | 7 실패·867 통과 | 6 실패·881 통과 | 후보 실패 ⊂ 기준 실패(`test_at_hd_46`은 기준에서 불안정) |
| 운영 문 줄 같은 시험 | 5 실패·787 통과·211 오류 | 5 실패·800 통과·211 오류 | 실패·오류 목록 같음(오류는 `HEJO_TEAM_KIT_LIB` 없음 등 시작 커밋부터) |
| 새 문 시험 | — | 디스코드 9·투영 4, 두 줄 모두 | 기존 `test_discord_buttons.py` 15개도 통과 |
| `scripts/scan_private.py` | — | 공개·운영 줄 종료 0 | |

**실제 데이터 해시**(`real-before.txt`/`real-after.txt`): 시험 실행 앞뒤 15초 안에 잰 실제 장부(읽기 전용 행 해시)·직원 상태·진단 요청·진단 기록·정책 파일 sha256이 같다. 앞뒤를 길게 띄운 첫 시도는 살아 있는 감시 크론(`work-sync.json`·장부)의 변화가 잡혀 다르게 나왔고(`*-first-attempt.txt`), 시험은 빈 임시 `HOME`에서만 돌아 그 폴더는 실행 뒤에도 비어 있었다.

## 5. 미실행·한계

- **원본 삭제 실호출** `[미실행]`: 실제 캘린더·메모·Notion 삭제와 `handle_function_call` 경로는 실제 호스트에서 돌리지 않았다(실제 삭제 금지). 가짜 호출·가짜 `model_tools`로 인자·문맥·승인 요약·순서만 시험했다. TASK-03에서 서버 읽기 전용 찾기(AT-LT-21)만 한다. 이 경로가 실서버에서 안 맞으면 원본 줄만 실패("앱에서 직접 지워 주세요")하고 업무 기록은 그대로다.
- **디스코드 실제 상호작용** `[미실행]`: 방법 A는 가짜 SDK의 `edit_message`·`components`로 시험했다. 실제 디스코드가 웹후크가 올린 글을 상호작용 응답으로 다시 그리는 동작은 TASK-03 뒤 사장 관측(AT-LT-30)에서 확인한다. 방법 B(메모리 사전)는 만들지 않았다.
- `scripts/test.sh` 전체: 첫 단계(pytest)가 시작 커밋부터 있던 실패로 `set -e`에서 끝나 다음 단계에 닿지 않는다. 첫 단계는 같은 명령으로 따로 돌려 비교했다. `gate.tests.gateway_delivery`는 환경에 `yaml`이 없어 시작 커밋에서도 실행되지 않는다. `app/scripts/test.sh`(앱 빌드·서명)는 `app/`을 바꾸지 않아 실행하지 않았다.
- 공개·운영 `gate` 시험은 `HEJO_PYTHON`(테스트 환경 venv)+`PYTHONPATH`(최신 설치 workspace)+짧은 `--basetemp`가 필요하다(기본 임시 경로가 길어 Unix 소켓 경로 초과). `[확인]`
- 앱 쪽 `ThreadAssessment`는 보지 않았다(원본은 `gate/history_queries.py`). 질문이 🔴가 아니면 앱에 체크 목록이 안 그려지므로 질문 제목 🔴를 시험으로 고정했다(`test_at_lt_05…`, `test_checklist_questions.py`).
- 실제 직원 홈은 보고 담당 직원 홈 하나만 대상이다(재고에서 다른 홈에 id가 없었음). 다른 직원 홈의 상태는 찾지 않는다.

## 6. TASK-03 사전 확인용

- 바뀌는 team-kit 파일 18개의 시작 커밋 sha256은 서버 실행 원본과 같다(`candidate/base-vs-installed.txt`, 18줄 모두 `same`). 새 파일 `work_forget.py`, 새 명령 `hermes/bin/hermes-work-forget`.
- 문은 운영 문 줄 `73f31ef5c9382ef3498767f92cecf248656fd412`(시작 `392c23f`)로 새 릴리스를 만든다. 공개 줄은 `40ca6cc6c58d41de27fb24feb95af9fc9797025a`(시작 `f85f205`, 빨리 감기 가능)로 TASK-04의 푸시 대상이 된다.
- 설치·재시작·`./sync`·운영 저장소 main 커밋·`config.yaml` 확인은 이 보고에서 하지 않았다.

## 7. TASK-03 서버 적용 결과 (2026-11-29, 실제 값은 운영 저장소 `ops-targets.md` '적용 결과')

### 커밋·푸시 대상
| 저장소 | 커밋 | 비고 |
|---|---|---|
| 운영 저장소 main | `5fc52892650f064b6c699181bee941e25bc350c9`(부모 `ee4ab72b`) | team-kit 실행 원본 미러 21개(수정 18·새 3) + 문서 3개(`ops-targets.md`·보고 담당 직원 설명서·`학습과-알림.md`), 24개 파일. 원격은 `c0f142df`라 빨리 감기 |
| 공개 hejo(이 저장소) | `40ca6cc6c58d41de27fb24feb95af9fc9797025a` | TASK-02 공개 줄. `github/main`(`f85f205`)이 조상이라 빨리 감기. 서버에는 설치하지 않는다(서버는 운영 문 줄 `73f31ef5c9382ef3498767f92cecf248656fd412`) |

### 한 일
1. **사전 확인** 통과: 운영 main이 시작 커밋 그대로, 바꿀 18개 실행 원본의 sha256이 기준과 모두 일치(심링크 0), 새 파일 3개는 실행 원본에 없음, 문 설치 링크 6개가 모두 이전 릴리스, 게이트웨이 `running`·진행 중 턴·작업 0·재시작 요청 없음, `hermes-plugin-store --check` 종료 0.
2. **보관·롤백 연습**: 바뀔 18개 파일과 링크 목록을 `.build/link-talk/backup/`(0700)에 sha256과 함께 보관. 0700 임시 사본에서 적용 → 복원하고 전체 파일 해시가 보관본과 같음을 확인한 뒤 임시 사본 삭제. 첫 연습은 인자 누락으로 적용이 실행되지 않아 무효로 버리고 다시 했다.
3. **문**: 운영 문 줄 `73f31ef`로 새 공용 릴리스 폴더를 만들고(`hejo-release`, 53개 파일이 커밋 트리와 일치, 이전 릴리스와 다른 파일은 `RELEASE`·`gate/README.md`·`gate/discord.py` 셋), `hejo-install --home` 1회로 링크 6개를 옮겼다. 루트·프로필 `config.yaml` 수정 시각 불변.
4. **team-kit**: 후보 21개를 임시 파일 + 이름 바꾸기로 교체(권한 유지, 새 명령만 0755). `hermes-plugin-store --check` 전·후 종료 0. 재시작 전에 실행 원본 lib로 가져오기 시험 통과.
5. **재시작 1회**(종료 0), 롤백 0회. 새 프로세스의 hejo 6·Slack·photon·Discord 연결이 이전과 같고, 새 로그 구간의 경고 2종은 이전부터 매 재시작에 나던 것이며 `hejo`·`gate`·`discord` 관련 경고·오류·Traceback은 0.
6. **AT-LT-21(읽기만)**: 대상 항목에 `work_forget.find`를 실행 중 게이트웨이와 같은 환경으로 실행. 찾은 체크 이름은 `업무 기록`·`진단 기록` 두 개이고 원본 앱 항목은 0(장부 `source_links` 0과 일치), 읽지 못한 곳 0. 장부 행 `common_work` 1·`source_health` 2·`common_work_events` 11·`knowledge_refs` 0·`source_links` 0·영수증 1. 저장소별 개수는 `ops-targets.md`. 실제 장부 행·상태·진단·정책 파일의 sha256(96줄)이 전후 같고 장부 파일 sha256도 같다. 글 게시·삭제·되살리기 0.
7. **`link_decisions.enabled()`**: 보고 담당 직원 홈에서 `True`(결과만).
8. **`./sync`** 종료 0, 수집된 변경 = 후보 21개와 같음(sha256 불일치 0)에 이전부터 있던 서비스 정의(plist) 변경 한 건뿐(이 작업 몫 아님, 커밋하지 않음). `./airport-check` 종료 0(PASS 10건, boundary 기준선과 같음, 커밋 훅 안에서는 80으로 한 번 더 PASS). 운영 main에 `git commit --only`(24개 경로).

### 확인된 것·확인하지 못한 것
- `[확인]` 원본 삭제 도구 이름 3개(캘린더·애플 메모·Notion)는 보고 담당 직원 홈 기준의 새 프로세스(게이트웨이와 같은 파이썬·부트스트랩)에서 모두 registry에 있다.
- `[미확인]` 실행 중인 게이트웨이 프로세스 안에서 사장 대화로 도구가 불릴 때 `notion`이 보이는지: 루트 홈 기준 새 프로세스에서는 캘린더·메모만 있고 `notion`은 없었고(`notion`은 직원 홈에 따라 등록되는 팩), 다른 직원 홈은 셋 다 없다. 호출은 실제 삭제라 하지 않았다. 없으면 코드가 `LookupError`로 실패 처리하고 "지우지 못한 원본은 앱에서 직접 지워 주세요"를 안내한다(시험으로 확인된 안전한 실패). 사장 관측(AT-LT-30)에서 Notion 원본을 체크했을 때 확인한다.
- `[미실행]` 실제 스레드 글·실제 삭제·되살리기 실행·실제 디스코드 상호작용(방법 A)은 하지 않았다. 사장 관측 AT-LT-30 몫이다.
- 이 작업에서 `git push`는 하지 않았다. 푸시 대상은 위 표의 두 커밋이며 사용자 승인(플러그인) 뒤에만 나간다.
