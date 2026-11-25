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
