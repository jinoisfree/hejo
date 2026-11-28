[설계 인계: HEJO-ARCH-FIT TASK-02 / 0.2.11을 공항 설계에 맞추기]

0. 기준: base_commit = 공개 `github/main` `8d623e3326484401921d31bd94a44623fd3066e3` / spec 1판·design 1판 / 2026-11-28 / 승인(사용자) / 연합개발(교차 모델)

1. 공식 문서
   - 근간: 개발 체크아웃 `docs/ARCHITECTURE.md`(TASK-01 개정본, 개발 `main` 커밋 `40b4d26`의 내용). 공개 커밋에 이 파일을 그대로 싣는다.
   - 작업: [spec.md](spec.md), [design.md](design.md)(1절 칸 표·2절 결정), [tasks.md](tasks.md)
   - 현재 명세: `docs/spec/current/hejo-thread-status.md`(판정 원본은 문), `docs/spec/current/hejo-discord.md`

2. 요구와 수락 기준: spec 3절 REQ-HAF-01~07 전부.
   - 핵심 정상: 홈 찾기는 `HERMES_HOME` → 기본 위치. 다시 알림은 `remind:<글 id>`(10진 기한) 회원 상태. 연결 이름은 형식 검사만.
   - 핵심 실패: 이관 실패 때 로컬 값 보존. 허브는 잘못된 `remind:` 값이면 `bad_state`. 형식 틀린 연결 이름은 team-kit을 실행하지 않음.

3. 반드시 유지할 기존 계약
   - 앱↔문 프레임 규격(`schemas/hejo-wire-v1.json`)은 바꾸지 않는다.
   - 허브 회원 상태 문서 형식(`{rev, items:{key:{v,at,dev}}}`)과 기존 키의 검사·승리 규칙을 유지한다.
   - team-kit `hermes-connections` 인자 형식은 고정 이름에 대해 글자 그대로 같아야 한다.
   - 재확인(`reauth`)과 행동 기록(`shared/hejo/actions.jsonl`)을 유지한다.
   - 문 `historyContext`로 보내는 회원 상태 키 목록(`ConversationModel.swift:493`)에 `remind:`를 넣지 않는다.
   - 번들 ID·키체인 서비스 이름을 유지한다.

4. 변경 후 책임과 흐름
   - 앱 말풍선은 회원 상태(`MemberState`)에서 `remind:`를 읽고 쓰며, 허브가 기기 사이를 맞춘다.
   - 문은 연결 이름 형식만 보고 team-kit에 넘긴다.
   - 앱 스레드 판정은 옛 기준본 빌드에만 있다.

5. 기존 경로 판정: design 4절. `reminders` 로컬 필드는 이관 읽기용으로만 남긴다. 고정 연결 이름 집합은 지운다.

6. 위험도와 증거
   - 위험도는 일반이다(design 3절).
   - 필요한 증거는 1과 2(공통 5절)다. 조건은 `bash scripts/test.sh` 전체와 `scan_private` 통과다. 3 이상은 요구하지 않는다.
   - 서버 설치, 앱 설치·교체, 실제 허브·Slack·디스코드 전송은 금지다.

7. 변경 성격
   - REQ-HAF-02·04는 의미 변경이다. 비교는 수락 시험으로 한다.
   - REQ-HAF-01·05·06은 기본 경우의 동작을 보존한다. 기존 시험이 통과해야 하고, REQ-HAF-05는 배포 빌드 성공과 앱 시험 통과로 비교한다.
   - REQ-HAF-03은 검증이 우선이다. 시험이 실패할 때만 앱을 고친다.

8. 수락 시험: 코드 미작성. 기대값 출처는 spec 3절이다. 구현 담당이 아래 위치에 쓴다.
   - REQ-HAF-01: `app/Tests/`. `HERMES_HOME` 설정·미설정·빈 값·`~` 시작, 파일 없음.
   - REQ-HAF-02
     - 허브 쪽은 `hub` 시험 위치(`tests/acceptance/` 또는 기존 허브 시험 옆). `remind:` 정상·`bad_state`(문자, 17자리, 2^53, 음수)·1000개 제한.
     - 앱 쪽은 `app/Tests/`. 쓰기·지우기, 다른 기기 문서로 말풍선, 이관(성공·이미 있음·실패 시 보존·한 번만), 기존 걸러내기 회귀.
   - REQ-HAF-03: `app/Tests/`(새 연결 뒤 `discord_layout` 1회) + `gate/tests/`(파일 없음 → 받은 값 저장).
   - REQ-HAF-04: `gate/tests/`. 가짜 실행 파일이 argv를 기록하게 해서 AC-01~04를 확인한다.
   - REQ-HAF-05·06: 빌드와 `rg` 확인을 `impl-report.md`에 기록한다.
   - REQ-HAF-07: 공개 커밋과 개발 체크아웃의 세 파일을 `diff`로 비교한다.

9. 작업 범위·금지·선행·병렬
   - worktree
     - 공개 worktree `../.worktrees/hejo-arch-fit-public-20261128`(브랜치 같은 이름, 시작 `github/main` `8d623e3`)를 구현 담당이 만든다.
     - 증거는 그 worktree의 `.build/arch-fit/`에 둔다.
     - 개발 체크아웃(공유)에서는 merge·commit 하지 않는다.
   - 커밋
     - 제품+시험 커밋 1개 이상을 만든 뒤, 마지막 문서 커밋을 따로 만든다. 문서 커밋에는 개발 체크아웃의 `docs/ARCHITECTURE.md`·`README.md`·`docs/spec/current/staff-access.md`와 `docs/changes/HEJO-ARCH-FIT-20261128/` 전체를 복사한다.
     - README에는 REQ-HAF-06 빌드 안내 문구만 더한다.
     - 다른 현재 명세는 이미 공개판과 같으므로 복사하지 않는다.
     - `docs/spec/current/google-connections.md`는 싣지 않는다.
     - 자기 경로만 `git commit --only`로 커밋한다.
   - 금지
     - `~/.hermes`의 설정·비밀 파일, Hermes 본체, ddots, team-kit·운영 저장소는 건드리지 않는다.
     - git push 하지 않는다.
     - 앱을 `/Applications`에 설치하지 않는다.
   - 선행: 없음(TASK-01 완료).
   - 병렬 갈래: 있음. 갈래끼리 파일이 겹치지 않고 각각 따로 시험할 수 있다.
     - (a) REQ-HAF-01: `AirportFinder.swift`, 시험. 단순.
     - (b) REQ-HAF-02: `BubbleReveal.swift`, `LocalStore.swift`, `MemberState.swift`, `hub/state.py`, 시험. 보통.
     - (c) REQ-HAF-04: `gate/connection_runtime.py`, gate 시험. 단순.
     - (d) REQ-HAF-05: `ThreadTools.swift`(필요하면 `ConversationModel.swift`의 레거시 블록만). 단순.
     - (e) REQ-HAF-06: `app/scripts/build.sh`·`test.sh`, README. 단순.
     - (f) REQ-HAF-03: `DiscordState.swift`, `gate/tests/`. 단순.
     - 문서 커밋은 모든 갈래가 끝난 뒤에 만든다.
   - 검사 명령(메모리 기준, 경로는 Hermes 갱신마다 바뀜)
     - `scan_private`는 Hermes 실행 venv의 Python으로 돌린다.
     - `scripts/test.sh`는 `HEJO_PYTHON=<Hermes 시험 venv python>`, `PYTHONPATH=<Hermes 실행 workspace>`로 돌린다.
     - 서명은 `HEJO_SIGNING_IDENTITY`로 운영자 기존 인증서를 넘긴다.
     - 시험이 만든 임시 폴더는 끝나면 지운다.

10. 가정·미확정
    - [미확정] REQ-HAF-03: `DiscordState.reset()` 뒤 지원 응답(`support = .supported`)이 재생 완료보다 늦게 오는 순서를 반드시 시험한다(design D-02). 그때 보내지 않으면 지원 응답을 받은 시점에도 `layoutChanged()`를 부르도록 앱을 고치고 보고한다.
    - 다시 알림은 모든 Mac이 함께 다시 알리는 것을 사용자가 받아들였다(design D-01 재확인). 말풍선 `openedQuestions`는 바꾸지 않는다.
    - [미확정] 앱 UI나 시험에 연결 이름 고정 목록이 따로 있으면 이번에는 바꾸지 말고 위치를 보고한다.
    - [미확정] `ThreadAssessment.Result`·`assessment(_:)`가 배포 빌드에서 실제로 쓰이는지 확인한다. 쓰이면 형식은 남기고 `assess`만 옮긴다.
    - 이관 중 허브 로그인 전(회원 상태를 아직 못 받음)에는 이관하지 않는다.

11. 사용자 확인: 2026-11-28 사용자가 추천안 전체를 승인했다("너의 추천대로 진행하자").

[인계 전 점검]
- `github/main`이 `8d623e3`인지 착수 때 `git ls-remote github refs/heads/main`으로 확인한다. 다르면 바뀐 파일이 위 영향 파일과 겹치는지 보고한다.
- G1~G4: 요구·AC 확정, 현황 근거(파일:줄), AC↔시험 대응(8번), 위험도·증거·금지 범위를 기록했다.
