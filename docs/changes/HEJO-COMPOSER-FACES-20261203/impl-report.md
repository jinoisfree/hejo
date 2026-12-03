# 홈 작성기 얼굴과 클릭 멘션 구현 인계

[승인 설계](handoff.md) · [2회차 판정과 R5~R7](../fa5a65e8-40ac-4b3f-b727-c5883c0cb09a/plan-review.md) · [수락 조건](../../../tests/acceptance/HEJO-COMPOSER-FACES.md)

## 변경본

공개 기준은 `5310bd161289346c48ad25689e6b547063715274`, 브랜치는 `hejo-composer-faces-20261203`, 작업본은 기획 저장소 기준 `../.worktrees/hejo-composer-faces-20261203`이다. 제품 변경은 `e0008882a2ab2c378de8afacfe223d7047f349dd`, 기록 모드 사진 시험은 `d8cd4f85f343b3963833373124fa8f36a1a96219`, 실패 복구 시험까지 포함한 검토 대상은 `8f8102ad178d39738274e4af553764af341ec99a`다. 작업 중 조회한 공개 main `a475f51b35f90821b703751c1befff5629cddf09`과 기준의 제품 차이는 종료된 질문의 기본 버튼 조건이었다. 기준 브랜치는 인계서대로 유지했다.

연합개발, 일반 위험도. 작성기와 격리 전송 경로를 구현했다. 실제 설치 앱에서 신고된 사진 누락은 TASK-CF-01의 운영 진단 분기로 인계한다.

## 변경 전후

- 기준 앱은 고정 방에 저장된 6명을 모두 그렸다. 현재 명부가 1명일 때 남은 5개 버튼은 사진과 클릭 대상을 찾을 수 없었다. 변경 후에는 방 순서를 유지하면서 현재 직원만 표시한다. 최신 명부가 도착하면 여섯 사진이 복구된다.
- 기준 앱에서 일반 홈 버튼 중앙의 실제 마우스 클릭은 선택 ID를 바꿨으나 입력란에 @이름이 보이지 않았다. ConversationView는 같은 초안의 선택자로 입력란 왼쪽에 @이름을 표시한다. 선택 교체와 해제는 편집 본문·첨부·포커스를 유지한다. 고정 방에서 수동 멘션을 입력하면 자동 표시가 사라지며 링은 클릭한 사람에게 남는다.
- ConversationController는 접두어를 만들기 전에 빈 입력을 확인한다. 고정 방 전송 직전에도 선택자가 현재 구성원인지 확인한다. 전송 실패 시 작성자가 입력한 본문과 선택을 복구한다. 일반 홈 DM에는 원문을 보내며 고정 방에서는 기존 channelPost가 한 번만 접두어를 붙인다.
- ComposerFacesTests.swift와 composer_faces_fixture.py가 AppKit 창, 실제 인증된 문, 임시 프로필의 직원 처리기를 연결한다. TestMain.swift와 app/scripts/test.sh에 시험 진입점을 추가했다. RoomsTests.swift와 rooms_fixture.py에서는 빈 고정 방 입력을 보내던 예전 기대를 무전송으로 바꿨다.
- 명부·사진 원본과 문 인증 및 전송 형식은 기존 계약을 따른다. 영속 데이터 이관은 없다.

## 운영 관측과 남은 범위

읽기 전용 확인 시 설치 앱 0.2.16의 clean tree는 `06fd2bb80b8926c31b67abfef9c21631273a78a9`였다. 로컬 문의 배포 식별자는 `4763b7238b6e-click-proof`였다. 배포본 roster.py·pictures.py의 SHA-256은 공개 기준과 같고 adapter.py 전체 해시는 다르다. 두 adapter의 직원 선택 함수에서 서비스 중 프로필과 삭제 처리 목록으로 거르는 동작을 확인했다.

게이트웨이 상태 파일은 관측 당시 14초 전 갱신됐고 서비스 중인 프로필은 6개였다. 6개 모두 사진 경로의 일반 파일·심볼릭 링크 검사 조건을 만족했다. 배포본의 HTTP access log는 꺼져 있다. 설치 앱이 맺은 세션의 welcome/roster 직원 수, 사진 URL 수, 인증 GET 결과는 미확인이다. 격리 환경에서 6명 명부의 사진 원본·전송·표시는 정상이었다. 실제 현상의 최초 실패 경계는 아직 특정할 수 없어 운영 서버·사진·앱 설치를 변경하지 않았다. 다음 운영 확인에서는 해당 세션의 위 세 집계와 버튼 표시 수를 같은 시각에 대조한다.

## 자체 시험

아래 로그는 모두 작업본의 `.build/composer-faces/` 기준이다. 임시 HERMES_HOME, 루프백, 가짜 직원, 지문 확인된 Sparkle과 로컬 개발 서명을 사용했다. 전체 시험은 공개 기준 시험에 대응하는 Hermes·team-kit 소스와 짧은 pytest 임시 경로에서 실행했다. 실행 환경 설정은 추적 제외 `env`에 있다. 재실행 시 해당 실행에서 만든 TMPDIR는 종료 후 정리한다.

| 확인 | 실제 명령 | 종료 | 로그 |
|---|---|---:|---|
| 기준 마우스 선택·표시 불일치 | 기준 앱 소스와 시험으로 컴파일한 뒤 `python app/Tests/composer_faces_fixture.py <기준 시험 실행 파일>` | 1 (회귀 재현) | baseline-history.log |
| 제품 서명 빌드 | `bash app/scripts/build.sh` | 0 | build-signed.log |
| 기록 모드 수락 시험 | `python app/Tests/composer_faces_fixture.py app/.build/cf-tests` | 0 | recovery.log |
| 개인값 검사 | `python3 scripts/scan_private.py` | 0 | scan-final.log |
| 전체 시험 | `bash scripts/test.sh` | 0 | test-final.log |
| 운영 상태·설치 파일 읽기 전용 대조 | 버전·tree·해시와 서비스/사진 개수 집계 | 0 | observation.log, install.log |

- AC-01 · AppKit 실행(수준 3). 일반 홈·고정 방·일반 단체방의 각 사진 뷰 중앙 픽셀을 각 직원의 독립 PNG 원본과 대조했다. 늦게 도착한 명부와 재연결 뒤에도 여섯 개가 일치했다. 사진이 없는 직원도 이니셜로 선택했다. 화면 증거는 home.png, pinned.png, group.png와 재연결 캡처다.
- AC-02 · AppKit 실행(수준 3). 실제 창의 버튼 중앙에 마우스 다운·업 이벤트를 전달했다. 링·멘션·포커스·교체·해제와 직접 작성한 멘션 및 첨부 보존을 확인했다.
- AC-03·04 · 대역 통합(수준 2). 승인된 기대표 6행, 명부에서 선택자를 제거한 뒤 두 홈에서 재선택하여 보낸 2건, 첨부만 보낸 2건을 확인했다. 문이 받은 프레임, 기록장의 사장 글, 가짜 직원 처리기의 본문·수신자·스레드·첨부 수를 대조했다. 빈 Return과 소실된 선택자에 대한 전송은 추가 수신을 만들지 않았다. 별도의 저장 거절 프레임 1건은 기록·수신이 없었고 초안 복구 및 다른 직원으로의 변경이 성공했다.
- 최초 기본 이름의 서명 인증서는 없어 빌드가 종료 1이었다(build.log). 실제 설치된 개발 인증서로 재실행했다. 동일한 최종 사진·멘션 단언을 기존 제품 소스에서 실행해 명부 탈락과 멘션 누락을 검출했다. 긴 임시 소켓 경로와 다른 버전의 team-kit로 실행한 예비 전체 시험은 실패했다(test.log, test-short.log). 최종 전체 시험은 종료 0이었다. gate·수락 pytest 1,255건과 하위 검사 62건, 실제 AppKit 창 및 루프백 전송, 기존 대화·사진 권한·입력·성능 회귀를 실행했다. 선택적 기준 이미지가 없어 기존 호버 정지 화면, 서랍 픽셀 및 밝은/어두운 레일 기하의 기준판 비교는 스크립트가 생략했다. 이번 얼굴 행의 원본 PNG 대조는 여섯 자리 모두 실행했다.

검토자는 고정 방의 수동 멘션 우선순위, 명부 탈락 시 초안 보존, 사진 누락의 운영 미확인 범위를 함께 확인한다. 별도 운영 배포와 사용자 확인이 남아 있다.

## 2회차 보완 · 첨부 업로드 중 수신 자격 변경

검토 기준은 `e764220fde531a03a3c70d56700378ee87de112c`, 보완 제품·시험 커밋은 `362ebf133c46b969c290aaff3b621ad238d899aa`다. 브랜치와 작업본은 위 변경본 절과 같다.

HomeRoom.channelPost는 자동 접두어를 생성한 경우 본문과 선택한 직원 ID를 함께 반환한다. ConversationController는 이 ID로 기존 명시 대상 프레임과 첨부 업로드 대상을 구성하고, 업로드가 끝나면 원래 방의 구성원과 최신 명부를 다시 확인한다. 문은 기존 수신 검사에서 해당 직원의 자격을 확인한 뒤 기록한다. 직접 쓴 멘션은 기존 문의 멘션 해석을 거친다. 방 대표가 다른 직원이어도 클릭 선택과 수동 다중 호출이 각각 기존 계약에 따라 처리되는지 검사했다. 문 코드·스키마·설정 변경은 없다.

| 격리 시험 조건 | 관측한 결과 |
|---|---|
| 파일 업로드 응답을 보류하고 앱 명부에서 선택자를 제외한 뒤 업로드 재개 | 앱이 send를 보내기 전에 중단. 신규 사장 글 0건, 직원 수신 0건 |
| 같은 업로드 시점에 문의 명부만 갱신 | 선택자 지정 send 1건, 실제 문이 unknown_employee로 거절. 신규 사장 글 0건, 직원 수신 0건 |
| 각 실패에서 되살리기 후 다른 얼굴 클릭 | 두 경우 모두 원문·첨부·기존 선택 복구. 원문과 첨부를 유지한 채 새 대상 선택 성공 |
| 클릭 후 수동 멘션 두 개 입력 | 기존 방 시험에서 두 직원이 각각 수신. 일반 글·직접 멘션·첨부의 기존 10건도 프레임·기록·처리기 입력 일치 |

실행 증거는 작업본의 `.build/composer-faces/v02/`에 있다. 지연 업로드 시험은 AppKit 실제 창·루프백 문·가짜 직원 처리기를 사용했다. 앱에서는 파일 업로드가 보류됐음을 확인한 뒤 명부를 변경했다. 문만 갱신하는 시험은 앱에 새 명부를 보내지 않았다. 각 경로에서 복구된 초안과 첨부를 검사하고, 문에서 받은 프레임과 실제 기록·수신 건수를 대조했다.

| 명령 | 종료 | 로그 |
|---|---:|---|
| `bash .build/composer-faces/compile` | 0 | compile-final.log |
| `python app/Tests/composer_faces_fixture.py app/.build/cf-tests` | 0 | acceptance-final.log |
| `python app/Tests/rooms_fixture.py app/.build/cf-tests` | 0 | rooms.log |
| `bash app/scripts/build.sh` | 0 | build-final.log |
| `python3 scripts/scan_private.py` | 0 | scan.log |
| `bash scripts/test.sh` 첫 실행 | 1 | full.log |
| `bash scripts/test.sh` 재실행 | 1 | full-retry.log |
| `python -m gate.tests.gateway_delivery` | 0 | delivery.log |
| `bash app/scripts/test.sh` | 0 | app-suite.log |
| `HEJO_BUTTON_SNAP="$PWD/.build/buttons/snap" python app/Tests/result_done_fixture.py app/.build/app-tests buttons` | 0 | buttons.log |

전체 시험 첫 실행에서 Discord 재시작 후 기대한 상태 프레임 한 건이 없었다. 해당 Python 시험을 변경 전 e764220 및 보완 커밋에서 단독 실행했을 때 같은 단언이 각각 종료 1이었다(discord-base.log, discord-retry.log). 전체 재실행의 Python 단계는 1,255건과 하위 검사 62건이 통과했다. 이어진 AppKit 단계에서는 기존 AT92 창 포커스 검사로 중단됐다. AppKit 실행 파일 단독 재시도에서는 AT-CS-02 확인 창 키 입력 검사가 실패했다(app-focus-retry.log). 후속 AppKit 묶음 실행에서 두 구간과 나머지 회귀를 통과했다. 전체 스크립트의 모든 구성 단계는 분리 실행까지 합쳐 통과했고, 한 번의 일괄 실행으로 종료 0을 얻지는 못했다. 선택적 호버·서랍 기준 이미지 비교의 생략 범위는 1회차와 같다. 초기 서명 빌드는 컴파일 도중 소스가 변경돼 종료 1이었고 최종 제품 커밋에서 다시 빌드했다.

### V-03 운영 읽기 전용 관측

2026-12-03 03:12:41 UTC에 게이트웨이 상태와 설치 앱의 접근성 트리를 함께 조회했다(session-observation.log). 상태 파일 기준 서비스 중 프로필 6개와 사진 경로 조건을 만족한 파일 6개를 확인했다. 실행 앱 1개에서 조회된 창은 256×189포인트 한 개였고, 노출된 접근성 트리에서 식별된 작성기 얼굴 버튼은 0개였다. 열린 채팅 작성기의 사진 픽셀 수를 관측할 수 없는 상태였다.

설치 앱의 welcome/roster 수와 사진 URL 수는 접근성 트리에 노출되지 않는다. 배포 문의 HTTP 접근 로그도 꺼져 있어 같은 세션의 인증 GET 건수·상태를 대조하지 못했다. 서비스 중인 프로필 수는 그 세션의 명부 수를 입증하지 않는다. 창 열기, 연결 변경, 추가 진단 설정, 운영 메시지 전송 없이 조회를 마쳤다. 실제 운영 사진이 처음 누락되는 단계는 미확정이다.

## V-05 공개 앱과 F4 문 조합

공개 앱 기준은 `c30999346410bd449704b78772d48da201cfc1da`다. `5476e1acd99d7f2a14dacdee5cdf1d3bb0d2efd7`에서 F4 서버 줄의 안내 커밋 `08f03b4d4c5c715da0a6db077a3a4221fceddc46`을 이식했다. `940e43a401d8a406667e8fa1867a727bd9035dec`에서 대응 AppKit 시험만 옮겼고, 통합 시험은 `15234fb4e3ae156790ad501fffa21492539c3ba2`다. 공개 앱 제품 소스 차이는 미전달 안내 5줄이다. 이전 얼굴·멘션과 지연 업로드 보호를 유지한다.

짝을 이룬 서버 후보는 F4 기준 `0aa030db9a0010258240addc311f3e3d025a209d`에서 갈라진 `f84cb06c5e37c32161e4f2cb2f5f0bce7496e333`이다. 서버 작업본 `../.worktrees/hejo-forwarder-registration-20261203`의 문과 스키마를 실제 Hermes 디렉터리 로더가 읽었다. 서버 후보 코드와 커밋은 그대로다. 앱 시험 실행 파일의 SHA-256은 `.build/composer-faces/v05/test-binary.sha256`에 있으며 두 사진 시험과 미전달 시험에 같은 파일을 사용했다. AppKit 시험 바이너리는 제품 기록 모드를 실행했다. 별도의 제품 번들도 서명 빌드했다.

- 통합 시험은 실제 창의 일반 홈과 고정 방에서 사진 두 자리의 렌더링 픽셀을 각 원본과 비교했다. 실제 버튼 클릭으로 선택자 멘션을 표시했다. 연결 중과 재연결 후 각각 선택한 보조 직원 처리기가 한 번 호출됐고 앱은 같은 방·스레드에서 직원 답변을 한 건씩 받았다. 미연결 글은 한 번 저장됐고 작성기 배너가 이를 알렸다. 실패 초안이나 원글의 재전송은 없었다. 방에 저장된 사장 글 총 3건과 보조 직원 응답 총 2건을 문 기록장에서 확인했다. 초기 통합 시도 두 건은 시험 관측 함수가 응답값을 반환하지 않아 종료 1이었다. 관측 함수를 바로잡았으며 제품 코드는 동일하다.
- 여섯 명으로 구성한 기존 사진·선택 시험과 전송 10건, 업로드 도중 명부가 바뀌는 두 경우에는 기존 공개 문의 루프백 시험을 같은 앱 시험 실행 파일로 실행했다. 별도 AppKit 소켓 시험에서도 사장 글 저장 프레임 뒤 오류가 오면 안내를 표시하고 재전송 초안을 만들지 않았다.
- 서버의 이전 준비 오류 41건은 F4에서 지문을 기록해 둔 팀 키트 리비전 `5fc52892650f064b6c699181bee941e25bc350c9`의 사본과 일치하는 `hermes-room-request` CLI를 모아 임시 환경에서 본문까지 실행했다. 준비 오류 0건, 통과 35건, 실패 6건이었다. 실패 식별자 6개는 같은 입력을 준 F4 기준에서도 재현됐다. 관련 내용은 기존 Google 묶음의 구형 역할 설정과 매니페스트 단언이다. 이번에는 이전의 전체 서버·앱 회귀 명령을 다시 실행하지 않았다.

| 명령 | 종료 | 로그 |
|---|---:|---|
| `bash .build/composer-faces/compile` | 0 | v05/compile.log |
| `python app/Tests/composer_faces_directory_fixture.py app/.build/cf-tests <F4 서버 작업본>` | 0 | v05/combined.log |
| `python app/Tests/composer_faces_fixture.py app/.build/cf-tests` | 0 | v05/faces.log |
| `python app/Tests/composer_target_fixture.py app/.build/cf-tests` | 0 | v05/notice.log |
| `bash app/scripts/build.sh` | 0 | v05/build.log |
| `python3 scripts/scan_private.py` | 0 | v05/scan.log |
| F4 후보에서 이전 준비 오류 41개에 `python -m pytest` | 1 | 서버의 .build/forwarder-registration/v05/candidate.log |
| F4 기준에서 위 실패 6개에 `python -m pytest` | 1 | 서버의 .build/forwarder-registration/v05/base.log |

운영 배포 대상으로 삼을 때는 서버와 앱의 실제 대상 및 승인 절차를 분리한다. 서버는 기본 및 보조 다섯 프로필의 문 링크와 게이트웨이 서비스다. 적용 전 현 F4 릴리스 `453057ef925e-hermes-follow` 링크·설치 영수증·각 프로필 hejo 키를 백업한다. 복귀가 필요하면 기존 릴리스로 복원하고 링크와 설치 검사·서비스 복귀를 확인한다. 앱은 설치된 hejo 번들이다. 교체 전 기존 앱을 응용 프로그램 폴더 밖의 규정된 백업 위치에 보관하고 복귀 시 해당 번들을 복원한다. 서버와 앱 적용 후 확인에는 승인된 새 글만 사용한다. 운영 설치·재시작·기존 글 재전송은 미실행이다.

V-03은 정적 주소 6개까지 확인됐으며 설치 앱 세션의 사진 GET 및 실제 표시 수는 여전히 미관측이다.

## V-06 공개 체크아웃 일반 설치 조합

공개 기준은 `7c4a64e68d97cb60fe13f02ebfd546c919b371d5`다. 테스트 준비 커밋 `38f88caf012b0d36164e9c01a693c885e1ad2a9b`에서 F4의 디렉터리 로더 회귀를 먼저 옮기고, 앱 조합 시험을 실제 설치기로 전환했다. 제품·시험 커밋 `4ff4f77ba757d0cfbc4d206836cf1ddf73ba471d`는 수락된 F4의 실행기별 연결 및 턴 문맥, Discord 기본 문 조회, Unix 삭제의 문맥과 연결 경계 시험을 공개 문에 옮겼다. 공개판 `owner_message`의 기존 반환 형식과 권한 검사는 보존했다. 별도 F4 줄의 사진 첨부 반환 변경과 CLICK-PROOF 시험은 이식 범위에 포함하지 않았다. 시험 커밋 `504d8ae7a8be9da190dff4eff8514a79b79df699`는 공개 wire 및 history 스키마 양쪽의 소스를 검증한다.

공개 앱 제품 소스, 설치기와 스키마의 제품 차이는 없다. V-05의 앱 바이너리를 그대로 사용했다. 두 회차 시험 바이너리 SHA-256은 일치한다. 별도 F4 서버 작업본 `hejo-forwarder-registration-20261203`은 수락한 `f84cb06c5e37c32161e4f2cb2f5f0bce7496e333`에서 깨끗한 상태다.

### 기준판과 수정판

임시 HERMES_HOME에서 실제 `install/hejo-install` 설치와 `--check`를 실행했다. 시험에서는 포트만 바인딩 시 자동 배정하고 Tailscale 주소 조회를 비활성화했다. 기본·보조 링크, 로드된 어댑터 파일과 문이 파싱한 wire·history 스키마가 모두 시험 대상 체크아웃을 가리키는지 확인했다.

- 기준판에서 모듈별 실제 팩토리로 보조 전달자가 연결된 뒤 기본 문에서 보조 전달자를 찾지 못했다. 문 단독 시험은 `hejo_profile_unserved`로 종료 1이었다. 같은 앱과 일반 설치 조합에서도 사장 글이 저장되고 직원 응답이 없어 종료 1이었다. 최신 조합 시험으로 재현할 때 기준 커밋의 문·스키마·설치기를 임시 아카이브로 풀고 시험 장치만 함께 사용했다.
- 수정판의 일반 설치 링크로 기동한 조합에서는 홈·고정 방의 사진 두 자리와 클릭 멘션을 확인했다. 최초 연결과 재연결 후 같은 방과 스레드에 각각 답변 한 건이 왔다. 미연결 글은 사장 글 한 건과 보이는 실패 배너를 만들고, 직원 전달과 재연결 자동 전송은 없었다. 전체 사장 글 3건, 보조 직원 응답 2건이다.
- 같은 앱 바이너리의 여섯 사진·선택·지연 업로드와 작성기 안내는 공개 문과 연동하여 회귀 시험을 통과했다.

| 실행 | 종료 | 앱 작업본의 .build/composer-faces/v06 아래 로그 |
|---|---:|---|
| 기준 `python -m gate.tests.gateway_delivery --case directory-loader` | 1 | baseline-directory.log |
| 기준 `python app/Tests/composer_faces_directory_fixture.py app/.build/cf-tests <기준 임시 체크아웃>` | 1 | baseline-final.log |
| 공개 수정판 `python -m gate.tests.gateway_delivery` | 0 | gateway.log |
| 공개 수정판 `python app/Tests/composer_faces_directory_fixture.py app/.build/cf-tests .` | 0 | combined.log |
| `python app/Tests/composer_faces_fixture.py app/.build/cf-tests` | 0 | faces.log |
| `python app/Tests/composer_target_fixture.py app/.build/cf-tests` | 0 | notice.log |
| 방 요청·보류 pytest | 0 | room-requests.log |
| 전달·권한·설치 pytest | 1 | related.log, related-retry.log |
| `python3 scripts/scan_private.py` | 0 | scan.log |

방 요청·보류 pytest는 `gate/tests/test_room_request*.py gate/tests/test_defer_contract.py`를 실행해 232건 및 하위 검사 40건이 통과했다. 전달·권한·설치 묶음은 `bash .build/composer-faces/v06/run.sh related`로 두 번 실행했다. 모두 173건 통과 및 Discord AT-HD-46 상태 프레임 단언 1건 실패였다. 기준 임시 아카이브의 첫 비교에서도 같은 Discord 단언이 실패했다(base-related.log). 그 실행에 빠졌던 hub 소스를 포함한 기준 비교는 173건 통과였다(base-related-final.log, 종료 0). 기준·수정판에서 Discord 시험을 각각 단독 재실행했을 때도 통과했다(base-discord.log, candidate-discord.log). 전체 회귀 명령은 이번에 실행하지 않았다.

완료된 V-05 서명 빌드의 앱 소스가 그대로여서 새 앱 번들 빌드는 생략했다. V-06의 일반 설치 조합을 위한 운영 배포·재시작은 실시하지 않았다. 별도 F4 배포의 적용·롤백 인계를 유지한다. 실제 설치 앱의 사진 GET과 표시 수는 여전히 미관측이다.
