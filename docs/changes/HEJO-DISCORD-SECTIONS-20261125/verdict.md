## 검증 판정: HEJO-DISCORD-SECTIONS TASK-01~03 (작업 ID b1828d28-cd1f-413e-9567-455b435dcc8d)

### 1차 (2026-11-26) — 구현 결과 검토

1. **판정: 부분 완료.** 문·규격·앱 코드와 시험은 설계·수락 기준에 맞는다(수준 2). 운영 적용(TASK-03, 수준 3·M1)은 서버 디스크 부족으로 롤백돼 미도달. 앱 배치 계산에 명세 문구 결함 1건(V-01).
2. **검증 조건:** 교차 모델(구현 codex, 검증 계획 담당 Claude). 고위험이며 구현에 참여하지 않은 다른 모델의 검증이다. 공개 `e497ce1a7a51291ff8c71fb720ba15e8fff00a8d`, 운영 후보 `438b711495ae1874e3420eb188856b41b434b9e5`를 읽었다.
3. **설계 적합성:** `gate/discord.py`의 `ChannelSync`가 design 4.3~4.6을 한 책임 안에서 구현했다. 변경 호출과 재시도 직전·직후에 `current(tag)`를 확인하고(`apply`), 3회 뒤 `SyncRateLimited`로 남은 단계를 멈춘 뒤 짝별 재예약 1개를 둔다(`_schedule_sync`). 실제 자식 수로 용량을 계산하고(`reserve`·`children`, 캐시 지연은 `updated_parents`로 보정), 가득 찬 분류 사이 맞바꿈은 `hejo`를 경유한다(`place_rooms`). 보관 포화 때는 채널을 제자리에 두고 `closed`를 유지하며, 문이 관리하는 id만 위치를 바꾸고, 사본에서 빠진 섹션과 빈 `hejo`만 지운다. 덧대기·이중 경로 없음. 기존 단일 분류 루프는 제거됐다.
4. **직접 확인한 것**
   - 규격: `c22e677` 대비 `$defs.discord_layout` 추가, `clientFrame.oneOf`·루트 `oneOf` 끝 참조 추가뿐(JSON 비교, 수준 1).
   - 두 줄 파일 5개 blob 동일: `gate/discord.py` `341c812…`, `gate/server.py` `f7f3124…`, 규격 `702330e…`, 문 시험 `4ff455e…`, AT-SM-02 `02c4a16…`.
   - 시험 로그: 공개 지정 pytest 138 통과(`.build/discord-sections/public-quiet-pytest.log`), 운영 후보 241 통과(`Q-volume-pytest.log`). 전체 시험의 실패 1건은 기준판과 같은 이름(`resumed-gate-failure-comparison.json`, 이 작업 밖). 시험을 다시 돌리지는 않았다(코드·증거 일치, 3.2 재사용).
   - DK-R3-01: AT-DK-30은 자리 확보 뒤 `discord` 조회 프레임으로 `request_sync()`를 직접 일으킨다(`test_discord_sections.py:736`). 충족.
   - AT-DK-21 로그 검사는 fixture 종료 단계에서 모든 시험에 적용된다(`test_discord_sections.py:196-215`).
   - 운영: 적용 중 `~/.hermes/logs/errors.log` 23:42:40 `[Errno 28] No space left on device`(게이트웨이 상태 파일 저장 실패)를 확인했다. 그래서 적용 도구가 재연결을 확인하지 못했다(`operation-Q2-apply.log` `PLATFORMS_NOT_RECONNECTED`). 롤백은 정상이다: `rollback-verified`, 채널 12개 id 불변, 경고 0. 현재(00:23) RELEASE `7617b0d`, 게이트웨이 PID 34187이 00:05부터 유지, 10개 연결 모두 connected, 데이터 볼륨 여유 13 GiB.
5. **지적**
   - V-01(명세 결함, 사용자 결정 D-06로 해소): spec REQ-DK-01.AC-01의 "홈(펫) 방은 넣지 않는다"가 펫 홈으로 지정한 실제 단체방까지 빼는 것으로 구현됐다(`SidebarLayout.discordLayout`의 `room.id != homeChannelID`). 그 결과 그 방은 늘 `hejo` 분류에 남는다. 사용자가 "첫 섹션 분류에(섹션 판정 따름)"를 골랐다. 명세·AT-DK-50을 4판으로 고쳤다. 구현 오류가 아니라 명세 오류다.
   - V-02(환경): 운영 적용 실패는 서버 디스크 부족이 원인이다. 코드 결함 근거는 없다(롤백 뒤에도 같은 RELEASE에서 단절이 반복됐다가 00:05 이후 안정, impl-report 「중단 후 운영 재관찰」).
6. **미검증 범위:** 운영 수준 3·M1, 사장 실물 M2~M4, 앱 릴리스.
7. **미완료 원인 분류:** 환경·외부 시스템 차이(V-02), 수락 기준 오류(V-01 — 사용자 결정으로 기대값 변경).
8. **완료까지 남은 조건:** V-01 앱 수정·AT-DK-50 재실행 → 디스크 여유 확인 뒤 운영 적용 재시도·M1 → 공개 푸시 승인 → 앱 릴리스(TASK-04) → M2~M4 → 현재 명세 반영.

### 2차 (2026-11-26) — 보완 결과 검토

1. **판정: 부분 완료.** V-01 앱 보완은 맞다(수준 2). 운영 적용은 실행되지 않았다. 검토 중 서버 운영 줄이 바뀌어 운영 후보를 다시 만들어야 한다.
2. **검증 조건:** 교차 모델. 공개 `41e6765e811654eb146cd0a49c57306a6ea709c1`(`e497ce1` 대비 앱 3개 파일)을 읽었다.
3. **직접 확인한 것**
   - `git diff e497ce1 41e6765`: `discordLayout`에서 `homeChannelID` 인자와 제외 조건만 빠졌다. 가상 `HomeRoom`과 보관 방 제외는 그대로다. 호출부 1곳과 AT-DK-50 기대값이 4판대로 바뀌었다. 앱 시험 로그 3개(`round2/discord-sections.log`·`discord.log`·`telegram.log`)는 종료 0.
   - 운영 preflight는 `SERVICE_PLIST_CHANGED`로 멈췄다. 서비스 내림·설치는 없었다. 멈춘 것은 옳다.
   - **새 사실:** 서버 문 링크가 `adf54d76c967-telegram-remove`로 바뀌었다(`readlink ~/.hermes/plugins/hejo`, 릴리스 폴더 시각 08:47, RELEASE `adf54d76c967707078f19c7dab09d8a50f44d489`). HEJO-TELEGRAM-REMOVE 운영 적용의 결과다. `adf54d7`은 `7617b0d`의 자식이며, `gate/server.py`와 규격에서 텔레그램을 걷어냈다(규격 193줄 삭제). 그러므로 `7617b0d` 위의 운영 후보 `438b711`을 설치하면 텔레그램 제거가 되돌려진다. **설치 금지**. 게이트웨이 plist 변경도 같은 작업의 결과일 가능성이 높다 [가정].
   - `github/main`은 `c22e677` 위로 11커밋 진행했다. 이번 작업 파일과 겹치는 것은 `app/Sources/ConversationController.swift`(+4/−1)뿐이다.
4. **지적:** V-03(환경 변화) — 운영 기준을 `7617b0d`에서 `adf54d7`로 바꿔 운영 후보를 다시 만든다. 이전 계획의 "두 줄 blob 5개 동일" 조건은 `gate/discord.py`·`tests/acceptance/test_discord_sections.py` 2개로 줄인다. `gate/server.py`·규격·AT-SM-02는 운영 줄 자기 판에 같은 추가분만 넣는다.
5. **완료까지 남은 조건:** 운영 재이식(`adf54d7` 위)·시험·설치·M1 → 공개 브랜치를 `github/main` 최신 위로 올리고 재시험 → 공개 푸시 승인 → 앱 릴리스 → M2~M4 → 현재 명세 반영.

### 3차 (2026-11-26) — 재이식·공개 통합 검토

1. **판정: 부분 완료.** 공개 통합 `1bb44ed9b170096f856986557e1d67da1ddf2f3b`는 통과했다(`github/main` `7540da1`을 부모로 병합, pytest 138·앱 시험 3종·빌드·개인값 검사 종료 0 — `round3/` 로그). 운영 후보 `b79f5c66187cfdf5f5ba9030d75c2d369930dab2`(`adf54d7` 위)는 수락 시험 3건이 기준 충돌로 실패해 설치 전에 멈췄다. 멈춘 것은 옳다.
2. **원인 분류: 수락 시험 오류(V-04).** 세 실패 모두 시험이 "줄 하나"를 전제한 탓이다. 코드 결함이 아니다.
   - AT-DK-22는 공개 기준 `c22e677`만 안다. 운영 줄에서는 텔레그램 제거분까지 차이로 잡힌다. 또 `test_discord_sections.py:592`에 텔레그램 시험 파일 이름이 들어 있어 운영 줄의 AT-HTR-02(추적 파일 `telegram` 문자열 0)에 걸린다.
   - AT-HTR-04는 텔레그램 제거 뒤 규격이 "정확히 같음"을 요구해, 승인된 `discord_layout` 추가를 막는다.
3. **결정(계획 담당, 기대값 소유):** 수락 시험 5판으로 고친다.
   - AT-DK-22: 줄 기준판을 [`c22e677`, `adf54d7`] 중 HEAD의 조상인 첫 커밋으로 둔다. 시험 코드는 텔레그램 시험 파일 이름을 쓰지 않는다(무수정 확인은 검증 담당이 git diff로 한다).
   - AT-HTR-04: `discord_layout` 정의 1개와 끝 참조 2개만 이름을 적어 허용한다.
   - 두 줄의 `test_discord_sections.py`는 같은 blob을 유지한다. 운영 후보의 `test_telegram_remove.py` 수정은 AT-HTR-04 허용 한 곳뿐이어야 한다.
4. **서비스 plist:** 현재 plist 수정 시각이 텔레그램 제거 v7 bootstrap보다 앞선다(`round3/service-definition-history.json`). 그때 이미 실행 중이던 정의이므로 이 정의를 현재 운영 기준으로 받는다. 다만 설치 직전에 다시 해시를 기록하고, 그 뒤 바뀌었으면 멈춘다.
5. **남은 조건:** 시험 5판 반영(두 줄) → 운영 후보 재시험 → 설치 1회·M1 → 공개 푸시 승인 → 앱 릴리스 → M2~M4 → 현재 명세 반영. HEJO-TELEGRAM-REMOVE의 공개 줄 반영 때도 AT-HTR-04 허용 절이 적용된다.

### 4차 (2026-11-26) — 시험 5판·운영 적용 검토

1. **판정: 부분 완료(코드·운영 문 적용 완료, 공개 푸시·앱 릴리스·실물 M2~M4 남음).** TASK-01~03은 요구 증거 수준(2, 운영 3 + M1)에 도달했다.
2. **검증 조건:** 교차 모델(구현 codex, 검증 계획 담당 Claude). 고위험에 필요한 독립 검증을 충족한다. 대상은 공개 `65ad120c865dc955850ec992e7b6918ef64499e9`와 운영 `7a5ef64b19555282a878dc9516be5007cb06ee26`.
3. **직접 확인한 것**
   - 두 줄 `gate/discord.py`(`341c812…`)·`tests/acceptance/test_discord_sections.py`(`70fd1f8…`) blob 같음. 공개 시험 파일에 `telegram` 문자열 없음.
   - 운영 `test_telegram_remove.py` 변경은 AT-HTR-04의 `discord_layout` 걷어내기 4줄뿐이다(`git diff b79f5c6 7a5ef64`). 시험 5판과 맞는다.
   - 공개 줄 `test_discord.py`·`test_telegram.py`는 `c22e677`과 같다(`git diff --exit-code`).
   - `github/main`(`7540da1`)은 `65ad120`의 조상이므로 fast-forward로 올라간다.
   - round4 종료 코드 모두 0: 공개 pytest 138, 운영 pytest 109, Google 호환, scan_private 두 줄, preflight·stage·apply.
   - 서버(11:12): 링크 `7a5ef64b1955-discord-sections`, RELEASE `7a5ef64…`. hejo·discord와 직원 hejo 5개 connected. telegram disconnected는 HEJO-TELEGRAM-REMOVE의 의도된 끄기다(`config.yaml platforms.telegram.enabled: false` 경고, 그 작업 REQ-HTR-07). `shared/hejo/discord/`에 `layout.json` 없음 = 앱 갱신 전 무변화(M1). 설치 뒤 `discord_channel_failed`·Errno 28 새 줄 없음. 여유 82 GiB.
4. **지적:** 없음.
5. **완료까지 남은 조건:** 공개 푸시(사용자 승인) → TASK-04 앱 릴리스 → 사장 앱 갱신 뒤 M2~M4 → TASK-06 현재 명세 반영(공개 줄 문서 커밋 포함).

### 5차 (2026-11-26) — 푸시 전 원격 확인

- `git ls-remote github refs/heads/main` = `f8d91c5082c3fda36ee8223b6adf900348b3909e`. HEJO-OWNER-PROFILE·스크롤 안정화가 먼저 반영됐다. `65ad120`은 더 이상 fast-forward가 아니므로 이 대상으로는 푸시하지 않는다.
- 임시 worktree에서 시험 병합: 충돌은 `tests/acceptance/test_slack_move_gate.py` AT-SM-02 해시 한 줄뿐. 규격(`discord_layout`과 owner 정의)·`gate/discord.py`(owner 라벨 한 줄)·`gate/server.py`·`ConversationController.swift`는 자동 병합된다.
- V-05(수락 시험 오류): AT-DK-22가 `c22e677` 대비 "discord_layout만 추가"를 단언하므로, 다른 작업이 뒤에 정의를 추가하면 거짓 실패한다. 6판에서 구조 검사로 바꿨다. "추가만" 확인은 통합마다 검증 담당이 맡는다.
- 다음: 구현 담당이 `github/main`을 병합하고 AT-SM-02 해시와 AT-DK-22(6판)를 반영한 뒤 재시험한다. 운영 줄에는 같은 시험 blob만 맞추며 재설치하지 않는다(실행 코드 변경 없음). 그 뒤 새 대상으로 푸시 승인을 받는다.

### 6차 (2026-11-26) — 공개 재통합 검토

- **판정: 공개 푸시 후보 확정.** 대상 `a6d5e9a16aa7beb1f7ebb6ad149bb093879dcae9`. 원격 `github/main` `f8d91c5`의 fast-forward 자손이다(`git merge-base --is-ancestor` 참).
- 규격: 원격 tip 대비 `$defs.discord_layout` 추가와 루트·`clientFrame` `oneOf` 끝 참조 추가뿐(JSON 비교). OWNER-PROFILE의 owner 정의는 그대로다. AT-DK-22 6판의 "추가만" 확인 책임을 이것으로 이행했다.
- `gate/discord.py`에 OWNER-PROFILE의 `owner_label` 호출이 남아 있다. 이 때문에 운영 줄(`d0336c8`, 시험 blob만 맞춤)과는 `gate/discord.py` blob이 다르다. 운영 줄에 OWNER-PROFILE이 없어서 생긴 차이이며, 섹션 동기화 부분은 같다.
- round5 종료 코드: 공개 pytest 138·scan_private·앱 빌드·서명·앱 시험 3종 0, 운영 pytest 109 0. `merge-attempt.exit 1`은 예상한 AT-SM-02 해시 충돌 기록이다.
- 운영 릴리스는 `7a5ef64`를 유지한다(재설치 없음).
