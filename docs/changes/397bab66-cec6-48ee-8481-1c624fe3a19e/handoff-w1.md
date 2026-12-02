[설계 인계: 방 작업실 후속 W1 / hejo 0.2.15 공개 후보] · 1판

전체 계획과 칸 표는 [design-followups.md](design-followups.md)에 있다. 이 문서는 W1만 다룬다.

## 0. 기준

- 공개 `github/main` = `refs/heads/public` = `3eb97e1d7f3980b4394d034ebd287a610376fd9c`(0.2.14 게시본).
- 작업본: `AGENTS.local.md`의 "W1 작업본"(브랜치 `hejo-followups-public-20261202`, 시작 `3eb97e1`). 구현 담당이 만든다.
- 시험 도구는 S0 격리 실행기, 시간 제약 25노드 목록, 짧은 임시 루트를 그대로 쓴다(APP.4와 같다). 기준 실패는 E_PUB 4쌍이다.

## 1. 요구와 수락 기준

REQ-RSL-W1: 공개 main을 한 커밋 빨리 감기로 전진시키는 0.2.15(빌드 17) 후보를 만든다.

### AC-W1-a 구글 연결 해제 의미 전송(차단급)

설계 원본: `docs/changes/HEJO-GOOGLE-DISCONNECT-20261124/design.md` 77행. 참고 구현: 개발 커밋 `73f31ef`의 `app/Sources/ConnectionModels.swift:54`, `ConnectionsWindow.swift:139·160·178`. 문 쪽 집행: 서버 줄 `hejo-server-line-20261202`의 `gate/connection_manager.py` 370~380행.

1. 연결 행 모델이 `disconnect_mode: String?`를 읽는다.
2. 앱이 아는 의미 목록은 `["forget_account"]` 하나다. 행 id를 고정하지 않는다. 문이 이름을 고정하지 않기 때문이다(HAF-04). 73f31ef의 `team:google-personal` 고정은 옮기지 않는다.
3. 행에 아는 의미가 선언돼 있을 때
   - 해제 확인 문구는 73f31ef의 삭제 문구를 쓰되, "Google 개인"을 행 이름(`target.label`)으로 바꿔 이름을 고정하지 않는다: `"\(직원 이름)의 \(행 이름) 계정 연결·이메일·전용 인증 정보를 지웁니다. 다른 직원과 회사 연결은 유지합니다. 다음 연결에서 계정을 다시 선택해 주세요."`
   - 기존의 "넣어 둔 값은 남아…" 보존 문구는 쓰지 않는다.
   - 확인과 재인증 뒤 `values: {"disconnect_mode": <선언값>}`, `reauth: true`로 보낸다.
4. 행에 모르는 값이 선언돼 있을 때
   - 프레임을 보내지 않는다.
   - "앱을 최신 판으로 업데이트한 뒤 해제할 수 있어요"를 알린다. 문구는 구현 담당이 정하되 기존 안내 문구체를 따른다.
5. 선언이 없을 때는 지금의 문구와 프레임을 바이트 그대로 유지한다(`values` 키 없음).
6. 시험
   - Swift 시험: 세 경우 각각의 확인 문구, 전송 프레임(값·`reauth`), 미전송을 단언한다. 실제 화면 조작 경로를 쓰고, 모델 값을 직접 대입하는 것으로 대체하지 않는다.
   - 루프백 시험: 서버 줄 `9047ebc`의 `gate/`와 가짜 team-kit(임시 홈, 행에 `disconnect_mode` 선언)으로 앱 프레임을 처리한다. 결과 `done`이고 가짜 키트 인자에 `--disconnect-mode forget_account`가 있어야 한다. 같은 시험에서 0.2.14 프레임(값 없음)은 `UPDATE_REQUIRED`여야 한다.
   - 공개 문(3eb97e1)에 새 프레임을 보내도 기존처럼 해제가 성공해야 한다.
   - 공개 문이 새 프레임을 거절하면 멈추고 보고한다.

### AC-W1-b 붙여넣은 방 사진도 자르기 창

- `app/Sources/RoomSettingsActions.swift` 241행 부근의 자동 가운데 자르기(`PictureCrop(imageSize:)`)를 `PictureCropDialog.choose(image:)`로 바꾼다.
- 취소하면 업로드 0건, 확인하면 고른 자르기의 PNG를 기존 `changePicture(kind:"room")`로 보낸다.
- 시험: 대화상자 선택기를 주입해 취소·확인 두 경우를 확인한다. 취소는 `changePicture` 0회, 확인은 1회이고 PNG가 선택 자르기와 같아야 한다.
- 공개 `docs/spec/current`의 방 사진 문장(C-3 "자동 자르기 유지")을 고친다.

### AC-W1-c 방 요청 쓰기를 기록 경로로(독립 검토 3)

- `gate/room_request_flow.py`가 `adapter._record`(`gate/adapter.py:242`)를 거치지 않고 기록장에 쓰는 곳을 모두 목록으로 만들어 보고한다. 그 쓰기를 `_record`로 보내서 기록 잠금(`history_locked`·`blocked`)과 디스코드 미러가 똑같이 적용되게 한다.
- 수락 기준
  - 기록 잠금 중: 방 요청 쓰기 0건. 흐름은 반쯤 쓴 상태를 남기지 않고 끝난다. 시작 전달은 하지 않고 턴 표지도 정리한다.
  - 디스코드 미러: 방 요청 질문이 다른 직원 글과 같은 방식으로 그 방의 디스코드 글 묶음에 나타난다(가짜 디스코드 대역으로 확인).
  - 디스코드에서 방 요청 버튼을 누르면 지금처럼 승인으로 기록되지 않는다(`button_expired` 유지). 두 승인은 앱에서만 한다.
  - 기존 방 시험 3파일(guards·button_turns·routes)과 `seq`·메타 순서가 그대로다.
- 경로를 바꾸면 `seq` 순서나 메타 계약이 달라지는 경우 멈추고 보고한다.

### AC-W1-d 방 요청 CLI가 없으면 실행하지 않기(독립 검토 8)

- 사장 글마다 CLI를 띄우기 전에 실행 파일이 있는지(`os.access(..., X_OK)`) 확인하고, 없으면 띄우지 않는다.
- 상태를 기억해 두지 않고 매번 확인한다. 그래서 키트가 나중에 설치되면 문을 재시작하지 않아도 다음 글부터 동작한다.
- 시험: CLI가 없을 때 사장 글 3건에서 실행 0회. 파일을 만든 뒤 다음 글에서 1회 실행.

### AC-W1-e 첫 message 행 색인(선형 탐색 권고)

- 클릭 훅(`adapter.py` `click`)과 로컬 PATCH(`local.py` `patch`)가 첫 message 행을 찾는 선형 탐색을 메시지 id 색인으로 바꾼다.
- 색인은 기록장을 읽을 때 만들고, 쓸 때 갱신한다. 메모리에만 둔다.
- 시험: 고침·삭제·다른 방 행이 섞인 가짜 기록장에서 모든 id에 대해 색인 결과가 선형 탐색 결과와 같아야 한다. 기존 방 시험도 통과해야 한다.

### AC-W1-f 버전(시험 단언 변경 사전 승인)

다음을 0.2.15/17로 맞춘다.
- `Info.plist`
- `tests/acceptance/test_ship.py` 218행
- `app/Tests/ShelfTests.swift:215`
- `app/Tests/PictureCropTests.swift:174·176`

### AC-W1-g 회귀와 후보

- 후보 공개 스냅샷 P에서 다음을 확인한다.
  - pytest(`gate/tests tests/acceptance`): 비통과 (노드, 유형) 집합이 E_PUB 4쌍과 같다. 새 시험은 모두 통과한다.
  - `build.sh` 종료 0
  - `test.sh`(짧은 임시 경로) 종료 0
  - `scan_private`가 3eb97e1과 정렬 diff 0
- `install/hejo-publish`로 부모가 3eb97e1 하나인 P를 만들고, detach한 뒤 `hejo-ship prepare --output <W1 작업본>/.build/ship-0.2.15`를 실행한다.
- `publish`는 하지 않는다.
- 결함 주입: a(값을 빼고 전송), c(`_record` 우회 복구), d(존재 확인 제거)를 각각 되돌렸을 때 새 시험이 실패하는지 확인한 뒤 원상 복구한다.

## 2. 절차

AC마다 커밋한다(a → b → c → d → e → f). 그다음 P를 만들고 g를 수행한다. 보고는 impl-report.md의 `W1` 절에 쓰고 그 파일만 `git commit --only`로 커밋한다.

## 3. 금지

- git push, `hejo-ship publish`
- 서버·`<HOME>`·공용 릴리스·게이트웨이 변경
- 서버 줄 브랜치 수정
- 다른 세션 증거 수정
- 실시간 대기
- 범위 밖의 제품 변경
- 문 쪽 `disconnect_mode` 집행(서버 층)을 공개판에 옮기는 것(사용자 결정: 서버 층은 공개에서 제외)

## 4. 위험도·병렬

- 위험도: 보통이다. 인증 경계는 문이 집행하고, 앱은 원 설계대로 의미 값을 명시할 뿐이다. 재인증은 그대로다.
- 병렬 갈래: 없음(한 작업본에서 순서대로).
