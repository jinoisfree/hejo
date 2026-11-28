## 검증 판정: HEJO-PROFILE-FIX (작업 ID 4af92a46-32a1-4c80-b614-1c822fd2658f)

### 1회차 (2026-11-28)

1. **판정: 부분 완료.** 서버 문 적용(이름·사진 저장의 원인 해소)과 앱 자르기 창은 승인 기준대로 구현·검증됐다. 남은 것은 사장 실물 확인(AT-PF-05), V-1 수정, 그리고 독립 검토 결과 반영이다.
2. **검증 조건**: 교차 모델(구현 claude-sonnet-5-5, 검증은 계획 담당 Claude Opus가 같은 대화에서 수행. handoff·impl-report·diff를 처음부터 다시 읽음). 고위험이고 설계자가 검증했으므로, 설계에 참여하지 않은 별도 리뷰 세션을 요청했다. 결과는 아직 받지 못했고 다음 회차에 반영한다. 대상: 운영 `3fa3461fe95f0039428310f85aa206da885fd024`, 공개 `d8336b4cd22b22cea4007a925626b42ec12107f7`, 운영 저장소 `bd34ee39`.
3. **설계 적합성(4.2)**: 맞음.
   - 운영 줄의 사장 표시 이름이 `owner_label` 한 곳에서 나온다. 이 이름은 맥락 2곳, `user_name`, 디스코드 라벨, 결정 문구에 쓰인다. 운영 줄에만 있는 결정 문구 자리(`adapter.py` 784행)에 `owner_label("나")`를 넣은 것은 REQ-OP-03.AC-04(버튼 결정 문구)의 뜻과 맞다. `buttons.decision(button, owner="나")`의 서명도 확인했다.
   - 원본은 공용 창고 `owner.json`·`owner.png` 하나다. 자르기 값은 메모리에만 있다. 옛 가운데 자동 자르기와 `changePicture(url:)`는 지워졌다(4.4 판정 이행, `grep` 결과 0건).
   - 설계와 달라진 점은 두 가지다. 미리보기가 "틀만"이 아니라 "사진 전체 + 바깥 어둡게"로 바뀌었고, 안내가 두 줄이다. 둘 다 AC-01의 요소(틀·막대·안내·버튼)를 지키므로 수용한다.
4. **직접 확인한 것**
   - 운영 worktree `gate/tests/test_owner_profile.py` 17 passed(env.sh 환경). 공개 `github/main`의 같은 시험 파일과 diff 0. `baseline-failed.txt` = `candidate-failed.txt`(11건, Google 번들). 수준 3.
   - `readlink <HOME>/plugins/hejo` → `3fa3461fe95f-owner` 릴리스, RELEASE = 후보 커밋. `observe-after.log`: pid 바뀜, 연결 수 같음, 문 경고·오류 0. `at-pf-04-installed.log`: 사장 프로필 PUT/GET 200, 사진 PUT·GET·DELETE·GET이 기대대로, 임시 홈 삭제, 실서버 `shared` 변화 0. 수준 4(AT-PF-03·04). 이후 다른 작업(APPROVE-RESULT·BOOKING-UA)이 다시 시작했지만 문 릴리스는 그대로다.
   - 공개: `app/.build/app-tests --picture-crop`을 직접 실행해 AT-PF-10..16·18 통과(바이너리가 소스보다 새로움, 커밋 시각보다 앞선 빌드지만 그 뒤 바뀐 소스 없음). `Tests/owner_status_fixture.py` AT-PF-17 통과. 참조 알고리즘(AT-PF-10)은 기준 코드를 시험 파일에 그대로 옮겨 적은 독립 사본이다. `crop-light.png`에서 틀·막대·안내·버튼을 확인했다. 수준 3.
   - `PictureCrop.pixelRect`: 원점은 `fit`으로 0 이상이고, 반올림한 변은 짧은 변 이하로 묶이며, 원점은 `크기-변` 이하로 묶인다. 따라서 언제나 그림 안이다. 기본 사각형의 내림은 옛 정수 나눗셈과 같다.
5. **지적**
   - V-1(비차단, 구현): `PetSettingsWindow.swift` `selectPicture`. 자르기 창(모달) 앞뒤로 계정·연결이 그대로인지 확인하지 않는다. `changePicture`는 창이 닫힌 뒤에야 연결 값을 잡고, 옛 시작 확인도 지워졌다. 그래서 창이 열린 동안 계정이나 출입증이 바뀌면 새 연결로 사장 사진이 올라갈 수 있다. `ConversationView.choosePicture`는 창 뒤에 주소·출입증·epoch를 다시 확인한다. 같은 방식으로 맞춘다.
   - V-2(비차단, 구현): 공통 3.1 위반. `/tmp`에 `pf.*`·`pft.*`·`hejo-pf.*` 임시 폴더가 45개 남았다(env.sh가 source할 때마다 만들고 지우지 않음. 검증 담당의 실행도 일부 포함).
   - 참고: 자르기 창 알림 아이콘이 폴더 모양이다(`NSAlert` 기본). 색과 글자 창과 같은 방식이라 이번 범위 밖이다.
6. **기획설계로 넘긴 것**: 없음.
7. **미검증 범위**: AT-PF-05(사장 실물: 0.2.11 앱에서 이름·사진 저장, 디스코드 표기). 0.2.12 게시·설치 뒤 실제 끌기. 마우스 좌표 변환은 시험이 아니라 캡처로만 확인했다. 서버에는 아직 실제 `owner.json`이 없다.
8. **원인 분류**: 구현 오류(V-1·V-2, 작음)와 사장 확인 대기. 완료까지 남은 조건: V-1·V-2 보완 → 재검토 → 독립 리뷰 결과 처분 → AT-PF-05 → 완료.
9. 현재 명세 반영: 완료 판정 뒤에 한다.
