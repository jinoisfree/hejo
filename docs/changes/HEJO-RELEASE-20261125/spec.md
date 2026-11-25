# hejo 0.2.8 릴리즈 — v2

상태: 제안. 2026-11-25. 사용자 요청: "최신 정보 체크해서 버전 업하자, 릴리즈".

## 칸·원본·쓰기 주체·수명
| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 앱 버전 | 관제 화면 | `app/Resources/Info.plist` | 구현 담당(커밋), 사용자(푸시·게시 승인) | 영구 |
| 배포 묶음·업데이트 안내 | 배포 | `install/hejo-ship prepare` 출력, GitHub 릴리스 | 구현 담당(준비), 사용자(게시) | 영구 |

## 확인한 현황
- [확인] 공개 원격 `github/main` = `dee9247f7db71c3bba289a6a43961a38617ee770`. 마지막 릴리스 `v0.2.7`(2026-11-22, 공개 스냅숏 `740f5be`) 뒤 24커밋: 화면 버벅임 해소(HEJO-SMOOTH·SMOOTH2), 최근 대화 먼저 불러오기(HISTORY), 디스코드 포럼, 재연결 묶음 처리, 연결 수정, 펫 위치, 사이드바 선택, 입력 개선, 시안 개인값 가명화 등.
- [확인] `Info.plist`는 `0.2.7`/빌드 `9`. 로컬 `refs/heads/public` = `740f5be`(0.2.7).
- [확인] 절차(`install/hejo-ship`): `prepare`는 깨끗한 트리, `refs/heads/public`의 트리 = HEAD 트리, 앱 BuildInfo 트리 = 공개 트리·dirty false, Info.plist 값 일치, 키체인 공개 키 = 앱 공개 키, 직전 공개본보다 버전·빌드가 클 것을 확인한 뒤 zip·서명·`prepared.json`을 만든다. `publish`는 "사장 전용 GitHub 원격 쓰기"로, 승인 커밋 = 원격 main, 같은 태그 없음, 서명 확인 뒤 초안 릴리스·자산·appcast를 올리고 공개한다.

## 요구와 수락 기준
| 요구 | 수락 기준 |
|---|---|
| REQ-RL-01 버전 | AC-01: 릴리스 커밋 R은 `dee9247`의 자식이며 차이는 `Info.plist`의 `0.2.8`/빌드 `10`과 배포 시험 AT-84(`tests/acceptance/test_ship.py`)의 같은 버전 기대값뿐이다(v2: 이전 릴리스와 같은 방식). |
| REQ-RL-02 검증 | AC-02: R에서 전체 시험 두 명령의 실패가 `dee9247`의 실패 집합과 같다. 개인값 검사 통과. |
| REQ-RL-03 배포 준비 | AC-03: R의 깨끗한 트리로 배포 빌드, `hejo-ship prepare` 종료 0, `prepared.json`의 commit = R, version 0.2.8, build 10. |
| REQ-RL-04 반영·게시 | AC-04: 사용자 화면 승인으로 R을 `github/main`에 푸시. 그 뒤 사용자가 직접 `install/hejo-ship publish --approve-commit R`로 게시. 설치된 앱(0.2.7)이 업데이트 0.2.8을 받는지 사용자 확인. |

## 범위 밖
기능 변경, 원격 태그·릴리스를 에이전트가 직접 만드는 것, 서버·운영 설정, 다른 작업 공간.
