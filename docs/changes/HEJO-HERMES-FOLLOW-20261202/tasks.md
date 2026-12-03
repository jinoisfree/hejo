# HEJO-HERMES-FOLLOW 작업

- 명세 [spec.md](spec.md) · 설계 [design.md](design.md) · 인계 [handoff.md](handoff.md) · 수락 시험 [tests/acceptance/HEJO-HERMES-FOLLOW.md](../../../tests/acceptance/HEJO-HERMES-FOLLOW.md)
- worktree: 로컬 `AGENTS.local.md` 참고(공개 `github/main` `3546d2c`에서, 구현 담당이 생성)

| TASK | 내용 | REQ/AC | 선행 | 상태 |
|---|---|---|---|---|
| TASK-01 | 비교 도구 작성, 두 판 실행 환경 준비, 정리 전(`3546d2c`) 비교 결과 측정 | REQ-HHF-03 전체, REQ-HHF-04 AC-01 | 없음 | 검증 완료(4회차, `7794445`) |
| TASK-01b | verdict V-2: 파일 단위 약속도 기준판에서 수집된 시험 이름을 기대 목록으로 써서, 후보판에서 빠진 시험을 `관측 못함`으로 잡는다 | REQ-HHF-03 AC-04 | TASK-01 | 검증 완료(4회차, `7794445`) |
| TASK-02 | 이동 모듈 주소 결정 한 곳 + 5곳 교체 + 두 판 수락 시험 | REQ-HHF-02(AC-04 포함) | TASK-01(측정 뒤) | 검증 완료(4회차, `7794445`) |
| TASK-03 | (3판) 앱→직원 수신 분배 한 곳 + 전달자 등록표 + 턴 주인 기준 정리, 설치 `FORWARDER` 블록과 갱신·제거 인정 | REQ-HHF-06, REQ-HHF-07 | TASK-02 | 검증 완료(4회차, `7794445`) |
| TASK-03b | verdict 2회차 V-4: 새 설치에서 보조 블록 거부 제거(바꾸기 전 값을 영수증에 남기고 교체), `tests/acceptance/test_install.py`의 `seed_existing`·AT-HF-28·38 입력 원복(기대값만 새 보조 블록), AT-HHF-24 (가)~(라) | REQ-HHF-07 AC-03 | TASK-03 | 검증 완료(4회차, `7794445`) |
| TASK-03c | 비교 도구 알려진 막힘 목록(AT-HHF-20 다 한 항목) | REQ-HHF-03 AC-07 | TASK-03b | 검증 완료(4회차, `7794445`) |
| TASK-04 | 실패·멈춤 원인 분류와 시험 정리(허용 사용자 시험·허용 목록 밖 거부 시험, 전달 시험, Discord 두 시험 verdict V-3 포함) | REQ-HHF-01(AC-05 포함), REQ-HHF-04 AC-02·05·06 | TASK-03 | 검증 완료(4회차, `7794445`) |
| TASK-05 | 최종 비교, `scripts/test.sh`, 개인값 검사, 변경 범위 확인 | REQ-HHF-04 AC-03·04, REQ-HHF-05 | TASK-04 | 검증 완료(4회차, `7794445`) |

| TASK-06 | 3회차 V-6·V-7: `app/Tests/`의 Python 연동 대역(`rooms_fixture.py`, `agent_management_fixture.py`, 같은 방식의 다른 대역)이 가짜 보조 직원과 실행 중 만든 직원에게 hejo 전달자를 연결. 로그인 세션에서 `bash scripts/test.sh` 종료 0(실패 시 같은 환경 `3546d2c` 비교) | REQ-HHF-05 AC-01, AT-HHF-16 | TASK-05 | 검증 완료(4회차, `7794445`) |
| TASK-07 | 8회차 V-10·V-11: 공개 worktree에서 프로필 사이 공유 등록 한 곳 + 실제 적재기 다중 홈 시험(AT-HHF-35~37), 기존 AT-HHF-19~23·30 사례 재실행, 두 판 비교 | REQ-HHF-06 AC-08 | 8회차 | 검증 완료(10회차, `2457c10`) |
| TASK-07c | 9회차 V-12·V-13: 모듈 재적재로 살아 있는 등록을 버리지 않게 수정 + 실제 게이트웨이 강제 재탐색 시험(AT-HHF-36 개정) | REQ-HHF-06 AC-08 | TASK-07 | 검증 완료(10회차, `2457c10`) |
| TASK-07b | TASK-07을 서버 줄 후보에 이식, AT-HHF-30 재측정(새 후보). F4b 재시도는 사용자 새 승인 뒤 | REQ-HHF-08 | TASK-07c | 검증 완료(10회차) |
| TASK-07d | 공개 수정(`7d6eeda`의 TASK-07·07c 코드)을 현재 github main `72ad59c` 위에 통합, AT-HHF-16·35~37 재검증, 두 판 비교 → 푸시 승인 | REQ-HHF-06 AC-08 | TASK-07c | 검증 완료(15회차, `ed1aca1`에 포함) |
| TASK-07e | 14회차 V-14: `github/main` `8c0cbe6` 병합, 로그인 `bash scripts/test.sh` 1회 → 푸시 승인 | REQ-HHF-05 | TASK-07d | 완료, github main `eb1d7ee` 반영 확인(2026-12-04) |
| TASK-08 | 사용자 "릴리즈 진행"(2026-12-04): hejo 0.2.17(build 19) 공개 릴리스. github main `eb1d7ee` 위 버전 커밋 P(`Info.plist`, `tests/acceptance/test_ship.py:218`, `app/Tests/ShelfTests.swift:215`, `app/Tests/PictureCropTests.swift:174·176`) → build·test.sh·scan_private → `install/hejo-ship prepare` → P 푸시 승인 → 사장 `hejo-ship publish --prepared … --approve-commit P` | 릴리스 | TASK-07e | 완료(17회차, v0.2.17) |

## 범위 밖 후속 (이 작업에서 하지 않음)

| ID | 내용 | 담당 칸 |
|---|---|---|
| F1 | team-kit 사용량 장부: Hermes가 주는 대로 기록, `usage` 없음은 "없음". 운영 `raw_usage` 유지 수정 폐기 | 운영 저장소(team-kit) |
| F2 | 운영판 본체 수정 처분표(Slack은 버림, 사장 결정 2026-12-02). steer, iMessage(photon), 승인·질문 수정, 재시작 알림 등은 기능별로 team-kit 이전/공식판 대체/버림 결정 | 운영 저장소 |
| F3 | 운영 Hermes 업데이트. **승인 전제: 이 작업 비교 도구 종료 코드 0(F7 해소로 알려진 막힘 0) + F1 증거(가짜 영수증의 값 0과 영수증 미수신 "없음"을 장부가 구별해 기록한 결과)**. 순서: 비교 → 사장 승인 → 직원 기록 백업(저장 형식 변경 여부 확인) → 올리기 → 실물 확인 → 관찰 → 되돌리기 절차 | 운영 저장소 |
| F4 | **완료(13회차): 서버 설치본 `62b0ec1`, [handoff-f4.md](handoff-f4.md), REQ-HHF-08** |
| F4(원문) | 이 작업의 hejo 변경을 서버 문 줄로 옮겨 설치. 보조 프로필 블록 갱신(REQ-HHF-07)을 포함하고, 설치 전후 롤백 절차와 실물 확인(증거 수준 4)을 함께 둔다 | hejo 설치 작업 |
| F5 | 운영 Hermes가 새 주소를 가진 판이 된 뒤 REQ-HHF-02 옛 주소 대체 철거 | hejo |
| F7 | 프로젝트 이어 보내기의 공식판 호환(사용자 결정 2026-12-03): 이어 보내기 메모(`project_continuation`, `project_delivery`)를 공식판이 받아 주는 길로 옮긴다. hejo `deliver_project`와 운영 team-kit `project_dispatch`·`project_referral`을 함께 설계한다. team-kit 자체 경로(Slack 등)의 후보판 동작도 확인한다. 끝나면 비교 도구 알려진 막힘 목록에서 지운다 | hejo + 운영 저장소(team-kit) |
| F6 | 검증 완료 뒤 `docs/spec/current/hermes-follow.md` 반영, ARCHITECTURE 4절 수신 문장 갱신(design 2a) — **완료 2026-12-03** | 기획설계 |
