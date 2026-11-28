## 구현 인계: HEJO-PROFILE-FIX TASK-01~03 / 사장 이름·사진 저장 서버 적용 + 사진 자르기 창

1. 받은 설계: [handoff.md](handoff.md), [spec.md](spec.md), [tasks.md](tasks.md), [수락 시험](../../../tests/acceptance/HEJO-PROFILE-FIX.md). 기준 커밋: 운영 문 줄 `d97e47dc37b59cef43f0fd475e829b5a03b9d19e`, 공개 `github/main` `8d623e3326484401921d31bd94a44623fd3066e3`. 위험도 고위험. 필요한 증거 수준 TASK-01 3, TASK-02 4, TASK-03 3. 운영 모드 교차 모델 연합개발.

2. 구현자 판단 상태: **구현 완료**(TASK-01·02·03). 사장 확인(AT-PF-05)과 0.2.12 게시·설치 뒤 자르기 확인은 사장·계획 담당 몫으로 남음.

3. 변경 후 구조
   - 문: 운영 줄 `gate/owner.py`(사장 프로필 원본 `<HOME>/shared/hejo/owner.json`)와 `adapter.owner_label` 한 곳이 표시 이름을 정하고 `server.py`가 `PUT/GET /v1/owner`·`/v1/pictures/owner/owner`를 받는다. 서버는 새 공용 릴리스로 연결됨.
   - 앱: 사진 고르기 → `PictureCropDialog`(`PictureCropControls`·`PictureCropStage`) → `PictureCodec.png(CGImage, crop:)`가 256×256 PNG 한 가지를 만들어 `changePicture(kind:id:png:)`로 올림. 자르기 위치·확대는 `PictureCrop` 값 형식이 한 곳에서 계산(저장 안 함). 문이 404·405면 `OwnerProfileFailure.unsupported` → 안내 문구.

4. 더한 것 / 뺀 것
   - **TASK-01(운영 worktree `hejo-profile-fix-ops-20261128`, 커밋 `3fa3461fe95f0039428310f85aa206da885fd024`)**: `a6266cd`의 `gate/{buttons,context,journal,owner,pictures,rooms,server}.py`·`schemas/{hejo-wire-v1.json,pictures.md}`·`gate/tests/test_owner_profile.py`를 옮김. `adapter.py`·`discord.py`·`tests/acceptance/test_slack_move_gate.py`는 충돌이라 같은 뜻으로 손으로 맞춤(아래 5). 뺌: `gate/telegram.py`, 텔레그램 시험, `tests/acceptance/HEJO-OWNER-PROFILE.md`(공개판 문서, 운영 줄에 두지 않음). 시험 파일은 공개 `github/main`의 텔레그램 제거 뒤 모양(`gate/tests/test_owner_profile.py`)을 그대로 씀(공개 시험과 diff = 0).
   - **TASK-02(서버)**: 공용 릴리스 `<공용 릴리스 폴더>/3fa3461fe95f-owner/hejo` 생성, `hejo-install --home <루트 홈>` 1회, 게이트웨이 재시작 1회. 운영 저장소 커밋 `bd34ee39`(`docs/changes/HEJO-PROFILE-FIX-20261128/ops-targets.md`만). 실제 값은 그 파일에만 있음.
   - **TASK-03(공개 worktree `hejo-profile-fix-public-20261128`, 커밋 `d8336b4cd22b22cea4007a925626b42ec12107f7`)**:
     - 새: `app/Sources/PictureCropDialog.swift`, `app/Tests/PictureCropTests.swift`, `app/Tests/owner_status_fixture.py`.
     - 바꿈: `Pictures.swift`(`PictureCrop`, `PictureCodec.decode`, `PictureCodec.png(_:crop:)`), `ConversationController.swift`(`croppedPicture`, `changePicture(kind:id:png:)`, 사진 실패 문구 한 곳 `pictureProblem`, `gateTooOld`), `ConversationModel.swift`(`OwnerProfileFailure.unsupported`), `GateHTTP.swift`(`checkOwner`), `ConversationView.swift`·`PetSettingsWindow.swift`(두 입구가 창을 거침), `LetterPictureDialog.swift`·`RoomDialogs.swift`(호출 모양), `Info.plist` 0.2.12/14, `scripts/test.sh`(AT-PF-17 등록), `Tests/TestMain.swift`.
     - 지운 옛 경로: `PictureCodec.png(Data)`(가운데 자동 자르기)와 `changePicture(url:)`의 파일 읽기·변환 — 호출부 전부 이관(`ConversationView.choosePicture`, `OwnerProfileSection.selectPicture`, 지우기 3곳 `png:nil`, 시험 3곳).
     - 기존 시험 이관(기대값 그대로): `HomeRoomTests`(기본 자르기 PNG 도우미 `defaultCroppedPNG` 사용), `PicturesSidebarTests`(AT68), `OptionWindowTests`(자르기 창을 "넣기"로 주입), `OwnerProfileTests`(소유자 입구가 창을 거침 + 취소 확인 추가), `tests/acceptance/test_ship.py` 218행 판 번호 기대값 0.2.11/13 → 0.2.12/14(이전 판 올림마다 하던 같은 편집).

5. 설계와 달라진 점
   - 운영 줄 충돌 지점은 [가정]대로 표시 이름 자리뿐이었다. `adapter.py`에서 `owner_label` 추가·`conversation_lines(owner=…)` 2곳·`user_name` 전달 외에 **운영 줄에만 있는 질문 답 결정 문구**(`native_buttons.decision(mapping)`, 공개판에는 없던 자리)에도 `owner_label("나")`를 넣었다(handoff "버튼 결정 문구" 항목). `discord.py`는 라벨 한 줄(`owner_label('사장')`). `adapter.py`에 `reply_rules` import 유지.
   - 앱: 자르기 창은 사진 전체를 보이고 네모 밖을 어둡게 하는 방식(설계는 "정사각형 틀 미리보기"). 안내 문구가 288pt에 한 줄로 안 들어가 두 줄 줄바꿈을 허용했다(문구는 그대로).
   - `changePicture`의 시작 부분 연결 확인(`connection == profileConnection`)은 파일을 읽는 비동기 구간이 사라져 의미가 없어서 지우고 소유자 연결 확인과 보낸 뒤 확인만 남겼다.
   - AT-PF-04는 설치 전(릴리스 폴더)과 설치 후(링크 경유) 두 번, 재시작 앞에서 했다(재시작 전 확인이 안전해서). 관측 결과는 같다.
   - 승인한 사람: 위 항목은 handoff 범위 안의 구현 판단이다(별도 승인 없음). 승인이 필요한 변경은 없었다.

6. 6절 형태: 없음. 임시 코드 없음. 옛 동작을 기본값으로 둔 플래그 없음("넣기"만 누르면 이전 결과와 같은 바이트이며 별도 경로가 아님).

7. 변경 성격: 운영 줄은 공개판 기능 이식(의미 변경, 비교는 AT-PF-02), 앱은 의미 변경(자르기 창). 비교 증거: AT-PF-02는 `.build/profile-fix/baseline-failed.txt` ↔ `candidate-failed.txt`(운영 worktree), AT-PF-10은 기준 알고리즘을 시험 파일에 그대로 적은 참조 함수와 PNG 바이트 같음.

8. 시험
   - `gate/tests/test_owner_profile.py`(17, 공개판과 같은 기대값): 사장 이름·사진·welcome/roster·디스코드 표기·직원 맥락·`user_name`·결정 문구(AT-PF-01).
   - `PictureCropTests.swift` `pictureCropTests`: AT-PF-10(3장 바이트 같음), 11(끝에서 멈춤), 12(4배·0.5→1·5→4), 13(500회 무작위 확대·끌기 모두 그림 안, 1픽셀 그림), 14(직원·방·홈 입구 세 곳: 창 형식·취소 0회·넣기 1회·창이 만든 PNG = 보낸 PNG), 15(이미지 아님), 16(옛 경로 정규식 0건), 18(판 번호). `pictureCropCapture`: AT-PF-19.
   - `OwnerProfileTests.swift`: 소유자 입구도 창을 거침(취소 시 사진 불변)(AT-PF-14의 사장 입구, 실제 문 + 앱 컨트롤러 둘).
   - `owner_status_fixture.py`+`ownerGateStatusTests`: AT-PF-17(404·405·400·401·500, 이름·사장 사진 PUT·DELETE·직원 사진).
   - Mutation check: `PictureCrop.fit`의 경계 맞춤을 지우면 AT-PF-11이 실패(`AT-PF-11 square stops at the right edge`)함을 확인하고 원복. 나머지(문구 매핑 등)는 시험 대상이 값 비교라 생략.
   - 지우거나 합친 시험 없음.

9. 실행한 검증과 도달 수준
   - TASK-01(수준 3): 운영 worktree `hejo-profile-fix-ops-20261128`에서 문 pytest 전체. 기준 `d97e47d`: 11 failed·949 passed, 후보: 11 failed·966 passed. 실패 목록 동일(11개 전부 `test_google_bundle`·`test_google_legacy*`, team-kit 라이브러리 편차로 기준에서도 실패). 통과 수 증가 17 = 새 시험 수. 새 실패 0. 환경: 운영 줄 `.build/buttons` 방식(Hermes 시험 venv + `HEJO_TEAM_KIT_LIB` = 직전 BUTTONS가 쓴 team-kit 사본 worktree). `scripts/scan_private.py`(Hermes 런타임 venv) 종료 0.
   - TASK-02(수준 4, 실서버 관측): 사전 확인(유휴·300초 초과·링크·설정 보류 0·롤백 릴리스 `gate/*.py` = `d97e47d` 확인) → 릴리스 생성(파일 52개가 후보 트리와 일치) → `hejo-install` 1회 → 재시작 1회(pid 37109 → 12291) → 연결 수 {hejo 6, slack 6, photon 1, discord 1} 전후 같음, 새 문 로그 경고·오류 0, 새 오류 줄 2개는 기존 재시작 때마다 나던 경고. 인증 없는 `GET /v1/owner`·`/v1/pictures/owner/owner` = 401(이전엔 404). AT-PF-04(임시 홈) 통과, 실서버 `shared/hejo` 변화 0. 롤백 0회. 증거: 운영 worktree `.build/profile-fix/`(`preflight.log`, `observe-base.log`, `observe-after.log`, `at-pf-04-installed.log`, `release.log`, `install.log`, `restart.log`).
   - TASK-03(수준 3): 공개 worktree `hejo-profile-fix-public-20261128`. 전체 `bash scripts/test.sh`는 문 pytest에서 **기준에서도 실패하는 1건**(`test_telegram_remove.py::test_at_htr_02_tracked_sources`, `docs`의 `HEJO-TIDY.md` 텔레그램 문구)으로 `set -e`에서 멈춰 앱 시험까지 가지 못한다(기준 `8d623e3`: 1 failed·713 passed, 후보: 1 failed·713 passed, 같은 1건). 그래서 앱 쪽은 `bash app/scripts/test.sh`를 따로 돌렸다: 기준 종료 0, 후보 종료 0(AT-PF-10~16·18 통과, AT-PF-17 5개 상태 통과, `OwnerProfileTransport` 4 passed, 기존 전체 포함). 후보 첫 실행은 `--wait-jitter ... --trace-subset`의 "wheel target window is unavailable"(창 활성화 시험, 환경 포커스 의존)로 종료 1이었고 같은 단계를 단독 재실행하면 후보·기준 모두 통과, 전체를 다시 돌려 종료 0이다. 기준·후보 양쪽 로그가 `.build/profile-fix/`에 있다(`baseline-app.log`, `candidate-app.log`, 첫 실행 `candidate-app-run1.log`).
   - AT-PF-19 캡처(라이트·다크, 합성 그림): 공개 worktree `.build/profile-fix/crop-light.png`·`crop-dark.png`. 틀·막대·안내(두 줄)·버튼이 잘리지 않음을 눈으로 확인.
   - 정적 분석: `scripts/scan_private.py`(공개 worktree) 종료 0. 컴파일 경고 6개는 모두 기존 파일(`AirportFinder`·`StatusMonitor`·`ConversationView:80` 등)이고 이번 변경 파일에는 없음.
   - 하위 에이전트: 사용하지 않음(직접 구현).
   - 증거 수준: TASK-01 3 도달, TASK-02 4 도달(AT-PF-03·04, AT-PF-05는 사장), TASK-03 3 도달.

10. 미검증 범위와 남은 위험
   - AT-PF-05(사장, 0.2.11 앱으로 이름 저장·사진 고르기)와 0.2.12 앱의 실제 자르기 사용감은 사장 몫. 서버에는 아직 `owner.json`·`owner.png`가 없다(AT-PF-04는 임시 홈).
   - 앱 창 끌기는 `NSEvent` 합성이 아니라 `PictureCropControls.move(dx:dy:)`로 시험했다. 마우스 좌표 → 그림 픽셀 변환(`PictureCropStage.mouseDragged`)은 화면 캡처로만 확인했다.
   - 운영 줄은 공개판과 병합하지 않았다. 공개 쪽 문은 바꾸지 않음.

11. 범위 밖 기술 부채
   - `scripts/test.sh`는 문 pytest 한 건이라도 실패하면 앱 시험을 건너뛴다. 기준에서 이미 실패하는 `test_at_htr_02_tracked_sources`(`HEJO-TIDY.md` 텔레그램 문구) 정리 필요.
   - `--trace-subset` 휠 시험은 앱 활성화에 의존해 가끔 실패할 수 있다.
   - 운영 줄 시험 환경의 Google 번들 시험 11건이 team-kit 편차로 기준에서도 실패(BUTTONS 때부터 기록된 상태).

12. 검증 역할이 특히 봐 줬으면 하는 곳
   - 운영 줄 `adapter.py`의 결정 문구 자리(`native_buttons.decision(mapping, self.owner_label("나"))`)가 공개판에 없던 자리라 의미가 맞는지.
   - `PictureCrop.pixelRect`의 반올림 규칙(정수 정사각형, 경계 안)과 AT-PF-13 무작위 시험의 충분성.
   - `ConversationController.changePicture` 시작 연결 확인 제거(5절).

13. 검토 대상 코드 상태
   - 운영 문 후보: 커밋 `3fa3461fe95f0039428310f85aa206da885fd024`, 브랜치 `hejo-profile-fix-ops-20261128`, worktree `../.worktrees/hejo-profile-fix-ops-20261128`(시작 `d97e47d`). 서버 설치 릴리스 = 이 커밋.
   - 공개 앱 후보: 커밋 `d8336b4cd22b22cea4007a925626b42ec12107f7`, 브랜치 `hejo-profile-fix-public-20261128`, worktree `../.worktrees/hejo-profile-fix-public-20261128`(시작 `github/main` `8d623e3`). 푸시하지 않음.
   - 운영 저장소 main: 커밋 `bd34ee39`(ops-targets.md만).
   - 개발 main에는 이 보고서만 커밋.

## 보완 1 (verdict 1회차 V-1·V-2)

원인 분류: 구현 오류(작음). 서버·운영 worktree·앱 설치는 건드리지 않았고 재시작·푸시 0회.

- **V-1 (사장 사진 창 앞뒤 연결 재확인)**: `PetSettingsWindow.swift` `selectPicture`가 자르기 창을 열기 전에 `주소·출입증·connectionEpoch` 세 값을 잡아 두고, 창이 닫힌 뒤 하나라도 다르면 올리지 않고 조용히 끝낸다(`ConversationView.choosePicture`와 같은 동작). 파일을 고르는 경우(`url != nil`)에만 해당하고 지우기는 창이 없어 그대로다.
  - 시험: `OwnerProfileTests.swift`(실제 문 + 앱 컨트롤러 둘)에서 주입한 표시 함수 안에서 연결 값을 바꾼다. **epoch는 `GateClient`에서 `private(set)`이라 시험이 직접 바꿀 수 없어 세 값 중 주소를 바꿨다**(재접속을 일으키지 않고 세 값 비교 하나를 흔드는 가장 작은 방법). `pictureSender`로 보내기 횟수를 세어 0회, 사장 사진 그대로(두 기기 모두)를 확인하고 주소를 되돌린다. 기존 수락 시험 기대값은 바꾸지 않았다(AT-PF-14 사장 입구 항목의 번호만 이어 붙임: 창 횟수 확인값 3→4 등 한 줄씩 조정).
  - mutation check: 가드를 `address == address`로 바꾼 실행 파일로 `owner_profile_transport_app.py -k 35`가 `APP_TEST_FAILED ... AT-PF-14 account change while the crop window is open sends no picture ...`로 실패함을 확인했다. 원복한 실행 파일로는 같은 시험 4개 통과. (처음 만든 시험은 주소를 바꾸면 실제 업로드가 연결 실패로 끝나 가드가 없어도 통과해서 약했다. `pictureSender` 횟수로 고쳤다.)
  - 커밋: 공개 worktree `hejo-profile-fix-public-20261128` `1edbdf9e0ec707de5bd88673c31e30f16292a0b1`(부모 `d8336b4`), `git commit --only app/Sources/PetSettingsWindow.swift app/Tests/OwnerProfileTests.swift`.
- **V-2 (/tmp 임시 폴더)**: 이 작업 env.sh가 만든 `/tmp/pf.XXXXXX`·`/tmp/pft.XXXXXX`·`/tmp/hejo-pf.XXXXXX`(이름 형식이 정확히 일치하는 45개, 소유자·다른 작업 env.sh의 접두어와 겹치지 않음 확인)를 지웠다. 다른 작업 폴더는 건드리지 않았다. 두 worktree의 `.build/profile-fix/env.sh`는 이제 `mktemp`를 쓰지 않고 worktree마다 고정된 짧은 폴더(`/tmp/hejo-pf-ops`, `/tmp/hejo-pf-public`; 게이트 소켓 경로가 짧아야 해서 `.build` 아래로는 못 둠)를 `source` 때 비우고 다시 만들며, 셸 종료 때 `trap`으로 지운다(`pf_clean`). 시험 스크립트의 자체 `trap`은 자식 프로세스라 이와 겹치지 않는다. 확인: 시험 실행 뒤 `ls /tmp/hejo-pf-*`, `/tmp/pf.*`, `/tmp/pft.*`, `/tmp/hejo-pf.*` 모두 없음. env.sh는 `.build` 아래라 커밋 대상이 아니다.
- **시험 실행**: `bash app/scripts/test.sh` 전체(공개 `1edbdf9`). 한 번은 `--wait-jitter … --trace-subset`가 "wheel target window is unavailable"(창 활성화 포커스 의존, 같은 시각에 다른 작업의 시험이 도는 환경)로 종료 1이었다. 그 단계(활성·비활성 실행 + 해시 비교)를 단독으로 다시 돌려 통과(앞 단계 전부 같은 실행에서 통과, 로그 `.build/profile-fix/candidate-app-v1.log`). 직전 판에서 같은 시험이 기준 실행에서도 포커스에 따라 갈린 전례가 있다. 처음 한 번은 새 env.sh의 pytest basetemp 경로 설정 실수로 카드 알림 pytest가 `FileNotFoundError`로 종료 1이어서 env.sh를 고쳐 다시 돌렸다(코드 문제 아님). `scripts/scan_private.py`(공개 worktree) 종료 0.
- 증거 수준 3 도달(실제 앱 코드 + 실제 문 통합 시험 + mutation).

## 보완 2 (verdict 1회차 보충 V-3, 2회차 V-2 잔여)

원인 분류: 구현 오류(작음). 서버·운영 worktree·앱 설치·재시작·푸시 0회.

- **V-3 (끌기·막대 UI 경로 시험)**: `PictureCropTests.swift`에 `pictureCropUITests`를 더했다(`pictureCropTests` 끝에서 호출). 화면 밖(−4000,−4000) `NSWindow`에 `PictureCropControls`를 넣고 `PictureCropStage`에 `NSEvent.mouseEvent`로 만든 합성 `mouseDown`·`mouseDragged`·`mouseUp`(창 좌표)을 보낸다. 1600×900 합성 그림, `scale`=288/1600.
  - 오른쪽 30pt 끌기: `rect.minX`가 `30/scale`(≈166.7)픽셀 늘고 `minY`·변은 그대로(허용 1픽셀). `stage.crop == controls.crop`.
  - 슬라이더 `doubleValue=2` + `NSApp.sendAction(action, to: target, from:)`: `zoom==2`, 변 450 = 짧은 변(900)/2.
  - 확대 뒤 아래 30pt 끌기: `rect.minY`가 `30/scale` 늘고 `minX` 그대로.
  - 마우스 이벤트는 `NSWindow.sendEvent`가 아니라 `stage.mouseDown(with:)` 등을 직접 호출한다(화면 밖 창은 hit test가 불안정). 환산은 `mouseDragged`가 하는 일이라 같은 코드 경로다.
  - mutation 3개를 각각 만들어 모두 `APP_TEST_FAILED`로 잡힘을 확인하고 원복했다: (1) x 부호 반전(350→183.3), (2) scale을 2배로(350→433.3), (3) y 부호 반전(minY 225→58.3).
  - 기존 수락 시험 기대값은 바꾸지 않았다.
- **V-2 잔여**: `/tmp/pf-a6266cd.patch`, `/tmp/pf-public-op.py` 삭제. 같은 작업이 만든 `/tmp/Pictures.swift.orig`, `/tmp/psw.orig`(mutation 원복용 사본)도 지웠다(지시 밖이지만 내가 만든 임시 파일이라 함께 정리, 다른 이름은 건드리지 않음). 시험 뒤 `ls /tmp | grep -E "^pf|hejo-pf"` 비어 있음. mutation 원복 사본은 `$TMPDIR`(env.sh 고정 폴더, 셸 종료 때 삭제)에만 둔다.
- **시험 실행**: `bash app/scripts/test.sh` 전체 종료 0(이번에는 포커스 의존 wait-jitter 단계도 통과, 단독 재실행 필요 없음; 로그 `.build/profile-fix/candidate-app-v2.log`). `scripts/scan_private.py` 종료 0.
- 커밋: 공개 worktree 브랜치 `hejo-profile-fix-public-20261128`, `git commit --only app/Tests/PictureCropTests.swift`(소스 변경 없음, 시험만). 증거 수준 3 도달.
