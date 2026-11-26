# [설계 인계: HEJO-AUTOLOAD TASK-05·06]

0. **기준**: 후속 브랜치 `hejo-autoload-tests-public-20261126`의 `0a20aff1d1c691bd0a20b918d4b25233026d0aac`(원격 `github/main` `2366051` 포함, 아직 미푸시) / 작성 2026-11-26 / 승인: 사용자 "05.06 모두 진행"(2026-11-26) / 운영 모드: 교차 모델
1. **공식 문서**: [verdict.md](verdict.md) 8차 V-14, [tasks.md](tasks.md), [spec.md](spec.md) REQ-ALD-04.AC-08, 수락 시험 [AT-ALD-41](../../../tests/acceptance/HEJO-AUTOLOAD.md).

## TASK-05 — 보낸 답글이 서버 확인 뒤 가끔 밀림(V-14)

- [확인] AT-ALD-41(`anchored-send`)이 간헐 실패한다. 서버 확인 뒤 보낸 글은 화면 안에 남고 순서도 맞지만 화면 내 세로 위치가 130pt→505pt로 바뀐다. 구현 담당 병합 전후 각 5회 중 2회, 검증 담당 5회 중 1회.
- 관련 코드: `app/Sources/NativeThreadList.swift`의 `replyPlacement`·`confirmingReplyAnchor`·`scrollTo`·`prepareLoadViewport`, `HistoryCoordinator.openForReply`의 `onAnchor`.
- 할 일: 실패하는 실행에서 반영 순서(보내는 중 표시, 앵커 없는 열기 반영, 스크롤 이동, 서버 확인 반영, 위치 유지 예약)를 기록해 원인을 찾고 고친다. 스크롤 주체는 대화 목록 하나로 유지한다. 시험 기대값(AT-ALD-41의 두 시점 위치 ±1pt와 조각 순서)은 바꾸지 않는다. 원인이 시험 쪽이면 근거를 보이고 시험만 고친다.
- 완료 조건: `anchored-send` 단독 30회 연속 통과, 기존 69개 통과. 원인과 고친 순서를 impl-report에 적는다.

## TASK-06 — 트랙패드가 없을 때 10초마다 설정을 다시 저장

- [확인] `ThreeTapController.receive`(`app/Sources/ThreeTapController.swift` 80-95행)는 상태를 받을 때마다 `persist`→`LocalStore.update`(`LocalStore.swift` 116-119행)로 `hejo-local.json`을 원자적으로 교체한다. 값이 같아도 저장한다. 트랙패드가 없으면 10초마다 상태가 오므로 설치 앱이 하루 종일 설정 파일을 다시 쓴다(구현 담당 재현 `task04-three-tap-*-device.log`).
- 요구: 저장할 값이 지금 값과 같으면 파일을 쓰지 않는다. 값이 바뀌면 지금처럼 저장하고, 저장 실패 알림도 그대로다.
- 고칠 자리: 같은 값이면 쓰지 않는 판단은 저장 주체 한 곳에 둔다(`LocalStore.update` 또는 `ThreeTapController.persist` 중 구현 담당이 근거와 함께 고름. 다른 설정 저장 경로에 영향이 있으면 적는다). 설정 형식과 파일 위치는 바꾸지 않는다.
- 완료 조건(새 앱 시험, 임시 `LocalStore`만 사용): (가) 트랙패드 없음 상태를 같은 값으로 3번 넣으면 첫 저장 뒤 `hejo-local.json`의 inode·수정 시각이 바뀌지 않는다. (나) 값이 바뀌는 상태를 넣으면 한 번 저장되고 새 값이 다시 읽힌다. (다) 기존 세 손가락 탭 시험이 그대로 통과한다. 변형 점검: 같은 값 판단을 빼면 (가)가 실패함을 보이고 되돌린다.

## 공통

- **작업 위치**: 후속 worktree `/Volumes/ServerData/mac-mini-m4-homeserver/paseo-work/.worktrees/hejo-autoload-tests-public-20261126`의 `0a20aff` 위에 TASK-05, TASK-06을 각각 다른 커밋으로 올린다(amend·rebase·force·push 금지). 커밋 전 `git fetch github main`으로 원격 tip을 확인하고 바뀌었으면 merge한다.
- **유지할 계약**: 수락 시험 기대값, `settings_guard.py` 대상·엄격도, 문(gate)·schemas·install 무변경, 설정 파일 형식.
- **위험도**: 둘 다 일반, 증거 수준 3.
- **실행할 검사**: 위 완료 조건, `pytest app/Tests/HistoryAutoloadFixture.py gate/tests/history_transport_app.py`(짧은 `--basetemp`), 세 손가락 탭 관련 앱 시험, `bash scripts/test.sh`(원격 tip 기준 실패 목록 비교), `bash app/scripts/test.sh`(실제 설정 쓰기를 외부에서 막은 상태, 끝 검사 결과 기록), `python scripts/scan_private.py`. 실제 설정·비밀 파일 내용은 열지 않는다. 실행 중인 hejo 프로세스가 있으면 적는다.
- **보고**: 계획 폴더 `impl-report.md`에 "후속 TASK-05·06" 절(커밋 해시, 변경 파일, 원인, 실행 결과, 로그 경로 worktree `.build/autoload-tests/`, 미검증 범위).
- **병렬 갈래**: 없음(갈래 2개).
