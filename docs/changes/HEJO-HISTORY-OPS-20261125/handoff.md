# 설계 인계: HEJO-HISTORY-OPS TASK-01·02 (2판, 2026-11-25 — 계획 검증 1회차 R1~R3 반영: [plan-review](plan-review.md))

```text
[설계 인계: HEJO-HISTORY-OPS TASK-01·02 / 운영판 기록 전송 이식, regex 제거, 문 업데이트 안내]
0. 기준: 계획 문서 = 이 인계서를 담은 main 커밋. 운영판 = 632d0907d0dd2ccf665ecedb8fef268d157d5d5d(서버 공용 릴리스
   RELEASE 값). 이식 원본 = 59589595bf769badfc7928ab1203f0b915cd3710(부모 27e0e95). 공개 기준 = github/main
   570c611f11fb531a8a98eff9823348ea5c0d9f37(착수 때 ls-remote로 재확인, 다르면 멈춤).
   승인: 사장 결정 D-01(tasks.md). 운영 모드: 연합개발(교차 모델).
1. 공식 문서: spec.md, tasks.md, tests/acceptance/HEJO-HISTORY-OPS.md. 기록 전송 계약 =
   docs/changes/d84e08ca-7d9c-4171-bf9d-ec5eb3a3eb98/protocol.md(9·13·112행: 구 문 자동 대체 금지, CF 없으면 503).
2. 요구와 수락 기준: REQ-HO-01~04, AC-01~06. 핵심 실패 동작: CoreFoundation이 없으면 capabilities 503(조용한 대체 없음),
   updateRequired는 안내만 하고 다시 연결 동작을 붙이지 않는다.
3. 유지할 계약: 운영판 gate·install 전부(텔레그램 댓글, Google 호환 설치·지원 선언 무변경), 기록 전송 응답 계약
   (schemas/hejo-history-v1.json 무변경), 구 앱 legacy replay, 통신 규격(추가 없음), 허브 무변경.
4. 흐름: 운영판 632d090 → C1(5958959의 문 쪽 변경) → C2(분리 함수를 CoreFoundation으로, regex 제거) → 같은 C2 변경을
   공개 main 위로 옮기고 앱 안내(섬·서랍)를 더한 커밋 U.
5. 경로 판정: 교체 — regex 기반 grapheme 분리 2곳을 history_search.py의 CF 분리 함수 하나로(history_queries.py는 그
   함수를 씀). 제거 — requirements.txt·check_requirements·README의 regex. 유지 — 그 밖 전부.
6. 위험도: TASK-01 고위험(운영에 들어갈 문 코드), TASK-02 일반. 증거 수준: TASK-01 = 3(실제 Hermes 시험·실행 환경),
   TASK-02 = 2(앱 시험)·1(빌드). 운영 쓰기 없음 → 롤백 대상 없음(TASK-03에서 정함).
7. 변경 성격: C1 = 의미 변경 이식(비교 AT-HO-01), C2 = 동작 보존 교체(비교 AT-HO-03 Swift 동등), U의 앱 = 의미 변경(표시).
8. 수락 시험: AT-HO-01~06b(tests/acceptance/HEJO-HISTORY-OPS.md). AT-HO-03·04b·05의 시험 코드는 구현 담당이 쓴다
   (gate/tests/test_grapheme_parity.py 등, app/Tests의 기존 섬·서랍 시험 파일에 추가). 기대값 출처는 명세 표.
9. 작업 범위와 절차(증거 로그: main 작업 폴더의 추적 제외 .build/history-ops/):
   공통: Hermes 시험 환경 PY_T = ~/.hermes/installs/*/test-environment/gen-*/venv/bin/python, 실행 환경 PY_R =
   ~/.hermes/installs/*/environments/*/venv/bin/python, PYTHONPATH = 실행 환경 workspace(착수 때 실제 경로 확인·기록).
   두 환경에 아무것도 설치하지 않는다. 커밋은 git commit --only.
   TASK-01(worktree·브랜치는 AGENTS.local.md의 HEJO-HISTORY-OPS 항목, 시작점 632d090, 공유 main 작업 폴더에서 하지 않음):
   (1) C1: git diff 27e0e95 5958959 -- gate schemas tests/acceptance/test_slack_move_gate.py 를 git apply -3로 적용
       (계획 담당 merge-tree 확인: 충돌 없음). 다른 파일은 고치지 않는다. 커밋 메시지 예 "Port history transport to
       the operating hejo gate".
   (2) C2: gate/history_search.py에 CoreFoundation 합성 문자 범위(CFStringGetRangeOfComposedCharactersAtIndex 등,
       기존 _cf 적재를 재사용)로 표시 문자 목록을 돌려주는 함수 하나를 두고 regex.findall(r'\X') 자리를 바꾼다.
       history_queries.py의 앞 N개 자르기는 그 함수를 쓴다. regex import·requirements 줄·check_requirements 항목·
       README(문 의존성·시험 Python 설명)의 regex를 지운다. CF가 없을 때의 기존 503 경로를 유지한다.
       gate/tests/test_grapheme_parity.py(AT-HO-03)와 CF 부재 시 capabilities 503 시험(AT-HO-04b)을 함께 커밋한다. Swift와 하나라도 다르면 고치려 애쓰지 말고
       멈춰서 다른 문자열과 두 결과를 보고한다(D-02 대안은 사장 결정).
   (3) C2 확정: 깨끗한 트리에서 git rev-parse HEAD를 기록. 아래 검사는 모두 이 C2에서. 코드 수정이 필요해지면 멈춰 보고.
   (4) AT-HO-01·02·03·04·04b 실행, 결과·종료 코드 기록. 운영판 기준 632d090에서도 같은 pytest를 돌려 실패 집합 비교.
   (5) Google 호환 검사: "$PY_R" -I -B install/check_google_compat.py --component hejo --target <C2 트리> --validate-build
       종료 0. 이어 HEJO_PYTHON="$PY_R" install/hejo-release <.build/history-ops/release-candidate/hejo>(새 빈 경로,
       공용 폴더 아님) 종료 0, 조립본 RELEASE = C2, gate/에 history*.py·telegram_comments.py 모두 있음, requirements에
       regex 없음. AT-HO-04(가)를 조립본에도 실행한다. -I는 PYTHONPATH를 무시하므로 조립본 경로와 runtime workspace를
       명령 인자로 sys.path 앞에 넣고(수락 시험 명령 그대로), 출력된 gate.__file__이 조립본 아래인지 기록한다.
   (6) 읽기 전용 조사(TASK-03 준비): C2의 install/hejo-install에서 "이미 운영판이 설치된 홈들을 새 불변 릴리스 폴더로
       바꾸는" 정상 경로와 되돌리기 명령을 코드 행 번호와 함께 보고서에 적는다. 소스 판독만(--check 포함 어떤 모드로도
       운영 홈에 실행하지 않음 — check_google_compat.deployment_guard가 운영 홈에 잠금을 만든다).
   TASK-02(worktree·브랜치는 AGENTS.local.md, 시작점 github/main 570c611):
   (7) C2의 문 변경(gate/·README·gate/tests/test_grapheme_parity.py)을 cherry-pick. 충돌은 C2 의미 그대로 정리,
       의도 판단이 필요하면 멈춤.
   (8) 앱: IslandModel의 문제 상태 목록에 .updateRequired를 넣되 action은 nil(다시 연결 없음), 톤 red. TodoDrawerModel의
       경고는 status가 .updateRequired면 그 status.text를 우선(서랍 Snapshot이 status를 알 수 있게 입력을 더하는 방식은
       구현 담당 판단, 새 상태 원본을 만들지 않고 GateClient.status를 읽는다). AT-HO-05 시험 추가. 버전 값은 바꾸지 않음.
   (9) AT-HO-06과 AT-HO-06b 실행(570c611 대조 포함). 앱 시험은 scripts/test.sh와 별도로 bash app/scripts/test.sh를
       단독 실행해 AT-HO-05 통과를 로그로 보인다.
   (10) 보고: worktree 커밋 외 추가 커밋 없음. 보고서는 main 작업 폴더 .build/history-ops/impl-report.md(추적 제외).
        계획 담당이 검증 때 impl-report.md로 옮긴다.
   금지: ~/.hermes 쓰기(플러그인 링크·설정·.env·금고), 공용 릴리스 폴더(/Users/Shared/hejo*) 쓰기, 게이트웨이·허브 재시작,
   hejo-install·team-kit 실행, 어떤 venv에도 꾸러미 설치, 비밀 파일 열기, 실제 메시지, 설치된 앱 교체,
   Hermes 본체·ddots·운영 저장소 수정, 원격 쓰기(push·태그·릴리스), 다른 작업 브랜치·main 작업 폴더의 남의 변경 수정.
   병렬 갈래: 없음(TASK-02가 C2에 의존).
10. 가정·미확정:
    - [가정] CF 합성 문자 범위가 AC-03 묶음에서 Swift와 같다. 틀리면 AT-HO-03이 잡고 구현은 멈춘다.
    - [미확정] 운영 정상 갱신 경로 — (6) 결과로 TASK-03을 설계한다. 착수는 막지 않는다.
    - [확인] HEJO-DISCORD TASK-03a는 아직 착수 전이며 사장 결정으로 이 작업 뒤로 미뤘다(그 tasks.md D-04).
11. 사용자 확인: 사장 2026-11-25 D-01. 운영 쓰기는 이 인계에 없다.

[인계 전 점검]
- 632d090·5958959·27e0e95·570c611 모두 로컬에 있음. 문 쪽 3자 병합 충돌 없음(merge-tree).
- G1 REQ/AC·범위 위. G2 칸·경로 판정 위. G3 AT-HO-01~06b 명세, 계획 검증 1회차 반영. G4 위험도·증거 수준·운영 쓰기 없음.
```
