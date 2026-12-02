# HEJO-HERMES-FOLLOW 인계서

```text
[설계 인계: TASK-01~04 / hejo가 Hermes 공식 안정판을 따라가기 위한 정리]
```

## 0. 기준

- base_commit: 공개 `github/main` `3546d2c793a6d51b4a495eacf5e406d88342e979`(hejo 0.2.16). 개발 `main`과 이력이 다르므로 개발 `main`에서 시작하지 않는다.
- 기준판 Hermes: `~/.hermes/hermes-agent` 커밋 `ebb026eef8`. 후보판 Hermes: 같은 저장소의 태그 `v0.23.6`(`a6d60eda2aa6`).
- 문서: spec·design 3판(2026-12-03, 1회차 판정 [verdict.md](verdict.md) V-1에 대한 사용자 결정 반영), 승인 상태: 사용자 방향 승인(추천안 선택), 3판 계획 검증 대기.
- 3.3판(2026-12-03): 3회차 판정 V-6(앱 연동 대역 범위 허가)·V-7(전체 검사 실행 환경) 반영. 구현 기준은 `55dd31c`이고 남은 일은 TASK-06이다.
- 3.2판(2026-12-03): 2회차 판정 [verdict.md](verdict.md) V-4(설치 문장 수정)·V-5(사용자 결정: 프로젝트 이어 보내기 분리, F7) 반영.
- 이미 끝난 것: TASK-01·01b·02·03 구현 커밋 `4a8b30c`(2회차 검증으로 동작 확인). 다음 구현은 이 커밋 위에서 TASK-03b → 03c → AT-HHF-21 → 04 → 05.
- (이전 기록) TASK-01 구현 커밋 `8eaed11`(worktree 브랜치 `hejo-hermes-follow-public-20261202`). 다음 구현은 이 커밋 위에서 이어 간다. 운영 모드: 연합개발(교차 모델).

## 1. 공식 문서

- 근간 [ARCHITECTURE.md](../../ARCHITECTURE.md) 3·4절, 원칙 [ADR-0002](../../decisions/ADR-0002-hermes-core-first.md)
- [brainstorm.md](brainstorm.md) · [spec.md](spec.md) · [design.md](design.md) · [tasks.md](tasks.md)
- 수락 시험 [tests/acceptance/HEJO-HERMES-FOLLOW.md](../../../tests/acceptance/HEJO-HERMES-FOLLOW.md)

## 2. 요구와 수락 기준

REQ-HHF-01~05(spec). 핵심:
- 허용 사용자 우선순위는 Hermes가 정하고, hejo 시험은 그 결과를 상수로 고정하지 않는다.
- 이동한 Hermes 모듈 4개는 새 주소를 먼저 쓰고, 옛 주소는 모듈이 없을 때만 쓴다. 주소 결정은 한 곳에만 둔다.
- 두 판 비교 도구를 만들고, 약속 시험이 후보판에서 `통과`로 관측되지 않으면(실패·두 판 공통 실패·멈춤·건너뜀·수집 오류·누락) 0이 아닌 값으로 끝나게 한다. 시험 자식 프로세스는 임시 `HOME`·`HERMES_HOME`과 쓰기 감시로 돌린다.
- 유효 출입증이어도 최종 허용 목록에 `owner`가 없으면 Hermes가 거부해 직원 턴이 0임을 두 판에서 확인한다(REQ-HHF-01 AC-05).
- 주소 결정은 `ModuleNotFoundError.name`이 새 주소 자신이거나 상위 패키지일 때만 옛 주소로 넘어간다(design 2절).
- (3판) 앱→보조 직원 글은 그 직원 프로필의 hejo 전달자 `handle_message`로 넣는다. 수신 분배는 한 곳이고, 전달자가 없으면 실패하며 기본 어댑터로 대신 넣지 않는다. 설치 `FORWARDER` 블록에 `allowed_users: [owner]`를 넣고, 옛 블록은 갱신 때 hejo 값으로 인정한다(spec REQ-HHF-06·07, design 2a).
- 정리 뒤 후보판 차이 0, 기준판 회귀 0. 시험을 약화하지 않는다(대응표).

## 3. 반드시 유지할 기존 계약

`schemas/` 전체, 앱 프레임, 버튼 메타데이터(`gate/buttons.py` `native_metadata`), 설정 키 `platforms.hejo.extra.allowed_users`·`HEJO_ALLOWED_USERS`, `gate/__init__.py` `register` 인자, `scripts/test.sh` 기존 실행 내용, "기본 프로필 어댑터만 포트를 연다"(ARCHITECTURE 4절).

## 4. 변경 후 책임과 흐름

버튼 처리와 그림 안전 검사는 `gate/` 안 한 파일의 주소 결정 함수로 Hermes 모듈을 받는다. 비교 도구(`scripts/`)는 같은 hejo 작업본을 두 Hermes 소스로 각각 시험하고, 결과를 분류해 판정한다(design 2절).

## 5. 기존 경로 판정

design 4절. `from tools.*` 5곳은 교체(같은 변경에서 직접 import 제거). 옛 주소 대체는 임시 공존이며 종료 조건은 tasks F5다. `test_yaml_env_precedence`는 교체한다. 나머지 시험은 분류 (가)~(라)에 따라 교체한다.

## 6. 위험도·증거

- 위험도 **고위험**(3판, 권한 경로). 필요한 증거 수준 3(두 판 실제 다중 프로필 게이트웨이). 실물(4)은 F4. 고위험이므로 impl-report에 수신 분배·보조 블록의 mutation check(분배를 기본 어댑터로 되돌리면 AT-HHF-19가 후보판에서 실패, 보조 블록 허용 목록을 빼면 AT-HHF-26대로 거부)를 적는다.
- 고위험으로 바뀌는 조건: 분류 (다)에서 REQ-HHF-02 밖의 hejo 제품 변경이 필요해지거나, 인가·출입증 동작을 바꿔야 할 때. 이때는 **멈추고 보고**한다.

## 7. 변경 성격

제품 코드는 동작 보존 리팩토링이고, 나머지는 시험 정리다. 비교 방법은 기준판 정리 전·후 통과 집합 비교와 후보판 차이 0이다.

## 8. 수락 시험

AT-HHF-01~26(3판). AT-HHF-08~13은 `8eaed11`에 코드가 있고, 나머지는 코드 미작성·실행 전이다. 기대값의 원본은 수락 시험 문서이며, 구현 담당은 코드로 옮기되 기대값을 바꾸지 않는다.

## 9. 작업 범위·금지·순서

- 순서: TASK-01b → 02 → 03 → 04 → 05(tasks.md). TASK-01은 끝났다.
- 병렬 갈래: 없음(파일 겹침과 선행 관계). TASK-03은 TASK-01의 실패 목록과 TASK-02의 주소 결정 결과를 쓰고, TASK-02·03 모두 `gate/tests/`를 고친다.
- worktree: `../.worktrees/hejo-hermes-follow-public-20261202`(브랜치 같은 이름, 시작 `3546d2c`). 증거는 그 worktree의 `.build/hermes-follow/`에 둔다.
- 두 판 실행 환경:
  - Hermes 소스는 `git -C ~/.hermes/hermes-agent archive <커밋> | tar -x -C <임시>`로 푼다.
  - 기준판 Python은 기존 Hermes 시험 venv를 읽기 전용으로 쓴다(`~/.hermes/installs/*/test-environment/gen-*/venv/bin/python`, 설치 금지).
  - 후보판 Python은 임시 폴더에 v0.23.6 의존성으로 새 venv를 만든다(네트워크 허용, `~/.hermes/installs`에 쓰기 금지).
  - 만든 명령과 Python 버전을 impl-report에 적는다. 짧은 임시 루트 `/tmp`(AF_UNIX 경로 한도)를 쓴다. 끝나면 임시 폴더를 지우되, 후보판 venv는 검증 때 재사용할 수 있게 경로·크기·지울 시점을 적어 남겨도 된다.
- 금지:
  - Hermes 본체와 `~/.hermes`의 쓰기·설정 변경·게이트웨이 재시작
  - `~/.hermes/hermes-agent`에서 `git worktree add`·`fetch`·checkout
  - 비밀 파일(`.env`, `auth.json`, 토큰 파일) 열기
  - 실제 Slack·디스코드·고객 메시지 전송
  - `app/`·`schemas/`·`hub/` 변경(예외: 3.3판에서 `app/Tests/`의 Python 연동 대역이 가짜 보조 직원의 hejo 전달자를 연결하는 변경만 허가. Swift 코드·앱 제품·앱 번들 설정은 금지), REQ-HHF-07 밖의 `install/` 변경
  - team-kit·운영 저장소 변경
  - 수락 시험 기대값 변경
  - git push

## 10. 가정·미확정과 차단 범위

- [확인] 정리 전 실패 목록은 `8eaed11`의 `.build/hermes-follow/measured-before/`에 있다. 원인 분류는 impl-report 표를 이어 쓴다. Discord 두 시험(verdict V-3)은 TASK-04에서 분류한다.
- [미확정] 보조 전달자 처리기 경로가 기준판에서도 같은 결과인지 → TASK-03에서 두 판으로 확인한다. 기준판에서 다르게 동작하면 멈추고 보고한다.
- [미확정] 원인 분류 세부 → TASK-04에서 확정한다. 분류 (다)가 REQ-HHF-02 밖이면 그 시험만 보류하고 멈춤 보고를 한다. 나머지 작업은 계속한다.
- [가정] 후보판 의존성이 이 Mac에서 설치된다. 안 되면 TASK-01에서 멈추고 보고한다.
- [미확정] `gateway_delivery` 멈춤 원인 → TASK-04에서 확인한다(1회차 보고: Hermes 자체 API 포트까지 센 시험 장치 문제). "기본 프로필만 포트" 확인을 빼는 해결은 안 된다.

## 11. 사용자 확인

- 브레인스토밍에서 목적·원칙·범위를 사용자가 결정했다(brainstorm.md).
- 같은 대화의 끝내기 질문(2026-12-02)에서 사용자가 `진행 방식 = 연합개발`, `계획 검증 = 켜기`를 골랐다. 이것이 브레인스토밍 단계의 "파일 수정 없음" 제약을 끝내고 구현으로 넘어가는 사용자 결정이다(15-design-guide 5절).
- 첫 요청의 나머지 금지(Hermes 업데이트, 운영 설정 변경, 게이트웨이 재시작, 실제 메시지 전송, 비밀 파일 열기)는 이 구현에도 그대로 적용한다(9번 금지 목록).
- 구현은 계획 검증 통과 뒤 호스트가 예약된 구현 담당에게 전달할 때 시작한다.

## 인계 전 점검

- 현재 공개 tip `3546d2c`가 base_commit과 같다([확인] `git ls-remote github refs/heads/main`, 2026-12-02).
- G1: 요구·범위·제외·AC·미확정 표시가 있다. G2: 현황 근거(모듈 위치·메서드 대조·커밋)와 경로 판정이 있다. G3: AC↔AT 대응이 있고, 독립 검토는 계획 검증 대기다. G4: 위험도 근거, 순서, 기준 커밋이 있다.
