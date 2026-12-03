# HEJO-HERMES-FOLLOW F4 인계서: 서버 문 줄 적용

```text
[설계 인계: TASK-F4a·F4b / 이번 hejo 변경을 서버 문 줄에 옮겨 설치]
```

## 0. 기준

- 공개 반영본: `github/main` `7794445ab14976d2630d49a6033ea4b080978ee2`. 이 작업 커밋은 `8eaed11`~`7794445`(8개)이고 시작점은 `3546d2c`다.
- 서버 문 줄(현재 설치본): `4763b7238b6edb261d13d1d2fe6f2693f34f0bca`(HEJO-CLICK-PROOF, 릴리스 `4763b7238b6e-click-proof`, 2026-12-03 확인). `3546d2c`를 조상으로 포함하고, `3546d2c` 대비 차이는 `gate/adapter.py` 9줄·`install/hejo-install` 184줄이다.
- 운영 Hermes: `ebb026eef8`(공식판 업데이트는 하지 않음. F7·F1 전 보류 유지).
- 승인 상태: 사용자 "할 일을 진행하자"(2026-12-03)는 계획 작성 지시다. **이 인계서의 운영 작업(설치, 보조 프로필 hejo 블록 갱신, 게이트웨이 재시작 1회, 실패 시 롤백 1회)은 계획 검증 뒤 사용자 화면 계획 승인으로 허가된다.**
- 운영 모드: 연합개발(교차 모델). 위험도: **고위험**(권한 경로, 운영 설정, 게이트웨이 재시작). 증거 수준: F4a = 3, F4b = 3(서버 실제 실행) + 사장 관측 4.

- **F4b 운영 허가: 2026-12-03 사용자 채팅 "진행해"**(F4a 6회차 판정 `944aea1` 뒤). 허가 범위는 설치, 보조 프로필 hejo 블록 갱신, 게이트웨이 재시작 1회, 실패 시 롤백 1회다. 후보는 `453057ef925eaf4bf393c4a80590ee01c326324b`다.
- 1차 시도 결과: 실패·롤백(8회차). 이 허가는 소진됐다.
- **F4b 재시도 운영 허가: 2026-12-03 사용자 채팅 "승인"**(11회차 판정 `e6021d5`의 질문에 대한 답). 허가 범위는 1차와 같다: 설치, 보조 프로필 hejo 블록 갱신, 게이트웨이 재시작 1회, 실패 시 `4763b7238b6e-click-proof` 롤백 1회. 후보는 `62b0ec1122edcf24c5082526fc272a8e6ab486c7`, 백업 이름은 `hermes-follow-62b0ec11`이다. 1차 백업 `hermes-follow-453057ef`는 지우지 않는다.
- 재시도 추가 확인(5단계): `gateway.log` 새 줄에서 `hejo_primary_unavailable`·`hejo_registry_version_mismatch`도 0이어야 한다. 관찰 중 재시작이나 정지가 없으면 정지 알림 경로는 확인할 수 없다. 이 경우 `hejo_primary_unavailable`는 "관측 기회 없음"으로 기록한다.

## 1. 공식 문서

[현재 명세 hermes-follow.md](../../spec/current/hermes-follow.md) · [spec.md](spec.md) REQ-HHF-08 · [verdict.md](verdict.md) 4회차 · 절차 원본 [397bab66 handoff-w5 "절차"](../397bab66-cec6-48ee-8481-1c624fe3a19e/handoff-w5.md) · 직전 적용 예 [CLICK-PROOF handoff TASK-02](../HEJO-CLICK-PROOF-20261202/handoff.md) · 수락 시험 [AT-HHF-30~34](../../../tests/acceptance/HEJO-HERMES-FOLLOW.md)

## 2. 요구

REQ-HHF-08(spec). 서버 문 줄에 이번 변경을 옮겨 설치하면 다음이 성립해야 한다.
- 모든 보조 직원 프로필의 hejo 블록에 허용 목록이 들어간다.
- 보조 직원에게 보낸 앱 글이 그 직원의 전달자로 처리된다.
- 설치 뒤 `gateway.log`에 `profile_mismatch`·`hejo_profile_unserved`가 새로 생기지 않는다.

## 3. 유지할 계약

- CLICK-PROOF 서버 줄 변경(`gate/journal.py` 접기, 서버 줄 설치 모드)
- 기록장·금고·명부·사물함(설치는 hejo 키만 바꿈, ARCHITECTURE 6절)
- 운영 키트(바꾸지 않음)
- Hermes 본체(바꾸지 않음)

## 4. 순서

**TASK-F4a 서버 줄 후보 만들기(운영 변경 없음)**
1. worktree `../.worktrees/hejo-hermes-follow-server-20261203`(브랜치 `hejo-server-line-20261203-hhf`, 시작 `4763b72`)에서 `8eaed11`~`7794445`를 차례로 cherry-pick한다.
2. 충돌이 나면 다음과 같이 한다.
   - `install/hejo-install`: 서버 줄 설치 모드와 이번 보조 블록 규칙을 둘 다 살린다.
   - 의도 판단이 필요한 충돌은 멈추고 보고한다.
3. 시험: 로그인 세션, 짧은 임시 경로, 기준판 `ebb026eef8` archive, PyYAML 임시 사본(공개 4회차 검증과 같은 조건)으로 실행한다.
   - `bash scripts/test.sh` 종료 0
   - `python -m gate.tests.gateway_delivery` 사례 결과(`owner_allowed` 1, `owner_excluded`·`forwarder_missing`·`forwarder_allowlist_missing` 0, `project` 1, `stop` 동작)
   - 설치 수락 시험(AT-HHF-24·25)과 서버 줄 설치 시험
4. 개인값 검사 종료 0, `git diff --check` 0을 확인하고 커밋한다(`git commit --only`).
5. 여기서 결과를 보고하고 멈춘다. 계획 담당 검증 뒤 TASK-F4b로 간다.

**TASK-F4b 서버 적용(계획 담당이 F4a를 검증하고 지시한 뒤에만)**

w5 절차 1·2·3·5·6·7을 따르되 다음이 다르다.
1. **사전 대조** — 하나라도 다르면 멈춘다.
   - 문 링크 전부 = `4763b7238b6e-click-proof`
   - 서비스 running, 처리 중 작업 0
   - `profiles_to_serve`의 모든 보조 프로필에 hejo 링크와 hejo 블록이 있고, 블록이 옛 값(`{"enabled": true, "extra": {"role": "forwarder"}}`)이다. 사장이 고친 블록이 있으면 멈추고 그 프로필 이름만 보고한다.
2. **정지·백업**
   - 백업 이름 `hermes-follow-<후보 짧은 해시>`(0700, `~/Library/Application Support/hejo-backups/`)
   - 대상: 문 링크 대상, 영수증, 모든 프로필 `config.yaml`의 hejo 키
   - 키트는 바꾸지 않으므로 키트 갱신 단계는 없다.
3. **문 설치:** 후보 커밋에서 `hejo-release` → `hejo-install --home <루트 홈>` → `--check` 종료 0.
   - 링크·영수증이 후보를 가리킨다.
   - 모든 보조 프로필 hejo 블록이 새 값이다(값만 확인하고 다른 키는 출력하지 않는다).
4. **재개:** 원래 plist로 `bootstrap`하고, 서비스·런타임 PID·연결 프로필 수를 확인한다.
5. **실물 확인(읽기만, AT-HHF-31~33)**
   - 재시작 뒤 `gateway.log`의 `profile_mismatch`·`hejo_profile_unserved`·`hejo_start_failed` 새 줄 0
   - 연결 프로필 수가 재시작 전과 같다.
   - 기록장은 임시 사본으로만 읽는다.
6. **사장 관측(AT-HHF-34):** 사장이 앱에서 보조 직원 한 명과 기본 직원에게 각각 글을 하나씩 보내고 답을 받는다.
   - 구현 담당은 실제 메시지를 만들지 않는다.
   - 사장 관측 뒤 로그·기록장 사본으로 턴과 답장을 확인한다.
7. **실패 시 복원(롤백 1회)**
   - 게이트웨이 정지 상태를 유지한다.
   - `4763b7238b6e-click-proof`로 `hejo-install` → `--check`를 한다.
   - 백업의 hejo 키가 영수증 복원과 다르면 백업으로 맞춘다.
   - 재시작한다.

## 5. 기존 경로 판정

- 서버 줄 설치본: 교체(직전 릴리스 보존, 롤백 대상)
- 보조 프로필 hejo 블록: 교체(옛 값 → 새 값, 영수증에 이전 값)

## 6. 위험도·증거

- 고위험. 근거: 권한(허용 목록), 운영 설정, 재시작.
- 실패 영향: 보조 직원 대화가 막히거나, 허용되지 않은 글이 들어간다.
- 막는 방법: F4a 두 판 시험, 사전 대조, 실물 로그 확인, 사장 관측, 롤백.
- 판정은 교차 모델 검증 뒤에만 한다.

## 7. 변경 성격

공개판 동작을 서버 줄로 옮기는 이식이다(의미 변경은 공개판에서 이미 검증됨). 비교 방법: F4a 시험 결과를 공개 4회차 결과와 대조한다.

## 8. 수락 시험

AT-HHF-30~34. 명세는 완성, 코드는 해당 없음(기존 시험과 실물 확인).

## 9. 범위·금지·병렬

- 범위: 서버 줄 worktree, 공용 릴리스 폴더, 각 프로필 문 링크·`config.yaml` hejo 키, 게이트웨이 정지·시작 1회(실패 시 롤백 재시작 1회 추가)
- 금지:
  - Hermes 본체·업데이트
  - 키트 변경
  - 비밀 파일 열기
  - 실제 메시지 생성
  - 프로필 `.env` 읽기
  - hejo 키 밖 설정 변경
  - git push
- 병렬 갈래: 없음(F4a→F4b 선행 관계, 갈래 2개)

## 10. 미확정과 차단

- [미확정] 어떤 보조 프로필의 `.env`에 `HEJO_ALLOWED_USERS`가 따로 있으면 Hermes 규칙상 그 값이 이길 수 있다(`.env`는 읽지 않음). 실물 확인 5·6에서 그 직원 글이 거부되면 롤백하고 보고한다.
- [확인] HEJO-CLICK-PROOF의 공개 푸시 후보 `dfcd17d`는 `github/main`(`7794445`)의 조상이 아니다. 그 작업의 공개 반영은 이번 main 위로 다시 통합해야 한다. 이 인계와는 별개이며, 서버 줄은 CLICK-PROOF 설치본 `4763b72`에서 시작한다.

## 11. 사용자 확인

계획 검증 뒤 사용자 화면 승인이 F4b 운영 작업 허가다. 승인 전에는 F4a만 한다.
