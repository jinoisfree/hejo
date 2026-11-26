[설계 인계: HEJO-PACK-RESTORE TASK-01 / 앱 연결이 직원 도구 묶음을 꺼 버리는 문제]

0. 기준: hejo `16e2630`(문서), 운영 저장소 `87ab7cba4132667429641699cb1411e38c2cbe76`(코드 원본은 실행본 `~/.hermes/plugin-store/team-kit`, 저장소 사본과 `config_assembly.py` 동일 확인) / spec 6판 / 2026-11-26 / 계획 검증 2회 반영([plan-review.md](plan-review.md)), 사용자가 계획을 보고 구현 담당을 고르면 승인 / 연합개발
1. 공식 문서: [spec.md](spec.md), 수락 시험 [tests/acceptance/HEJO-PACK-RESTORE.md](../../../tests/acceptance/HEJO-PACK-RESTORE.md), 실제 대상 대응표(비공개) `<운영 저장소>/docs/changes/HEJO-PACK-RESTORE-20261126/ops-targets.md`, 운영 저장소 `AGENTS.md`(원본=실행본, `./sync`, `./airport-check`, 40~53행·148~151행 재시작 절차), 등록 덤프 방법 `<운영 저장소>/docs/changes/PATH-NFC-20261122/impl-report.md`
2. 요구와 수락 기준: REQ-PR-01~04, AC-01~08(spec 3절). 핵심 실패: 앱 연결·해제 뒤 직원 설정에 `packs` 목록이 새로 생기거나, 앱별 설정이 기준 커밋과 달라지거나, 재시작 뒤 등록 도구가 하나라도 빠지면 실패.
3. 유지할 계약: 설치 도구의 `assemble_config(packs=[...])` 결과(기존 시험 그대로), 명시 목록이 있는 설치의 앱 묶음 추가(`derived_settings`), 앱별 설정·도구 차단(`tool_granted`), 쓰기 도구의 사장 승인, 명부·금고·비밀값.
4. 책임과 흐름: `packs.enabled`는 설치만 만든다. 앱 연결은 기존 목록이 있을 때만 `derived_settings` → `app_settings`로 묶음을 붙인다.
5. 기존 경로 판정: `app_connect.py` 431~441행의 묶음 계산과 `packs=` 전달 = 제거. `assemble_config`의 `packs` 인자 = 유지(빈 값이면 `packs` 키를 만들지 않음).
6. 위험도: 일반(spec 5절). 증거 수준: AC-01~04·08 = 2, AC-05·06(가)·07 = 3, AC-06(나)·(다) = 4. 변경 전 사본(기존 시험 파일 포함)·`NEW_FILES` 기록·커밋 범위 일치·순서·롤백 조건과 커밋 전/후 롤백 절차는 spec 5절이 원본이다. 커밋은 AC-06(가)·AC-07 통과 뒤에만 한다.
7. 변경 성격: 의미 변경. 비교: AC-02(라) 기준 커밋 대조, AC-03 기존 시험 무수정, AC-06(가) 등록 전후 diff.
8. 수락 시험: `tests/acceptance/HEJO-PACK-RESTORE.md` AT-PR-01~08(06a·06b·06c), 명세 6판·코드 미작성·미실행, 계획 검증 2회 반영.
9. 작업 범위: 실행본 `~/.hermes/plugin-store/team-kit/lib/hermes_facility/{config_assembly.py,app_connect.py}`와 그 시험, 대응표의 대상 A `config.yaml`에서만 두 `packs` 키 삭제(다른 직원 3명 설정은 바꾸지 않음), 게이트웨이 재시작 1회(운영 저장소 AGENTS.md 149~151행 절차, 이 인계서가 허가. 롤백 때의 재시작 1회 추가 허가. 2차 구현에서 쓴 2회와 별도로 보완 2회차에서 다시 같은 한도. 보완 3회차도 같은 한도이며, 각 재시작은 직전 게이트웨이 시작 뒤 300초 초과에서만 한다), `./sync`, 운영 저장소 커밋(`git commit --only`, 다른 작업·자동 기록 파일 제외). impl-report는 이 폴더에 쓰되 실제 프로필 이름·세션 id·개인 경로를 적지 않는다(역할 이름과 대응표 참조만). 실제 값이 필요한 증거는 운영 저장소 같은 작업 폴더에 둔다. 금지: hejo 저장소 코드, Hermes 본체, `pack_selection.py` 규칙 변경, 명부·금고·비밀 파일 열기, 실제 Slack·hejo·고객 메시지 보내기, git push, `--rebaseline`. 선행: 없음. 병렬 갈래: 없음(갈래 3개 미만: 코드 2파일 → 설정 정리 → 재시작이 순서로 이어짐).
10. 가정·미확정: spec 1절 10·11. 11은 착수 차단 아님. AC-06(나)·(다)는 사장 재요청을 기다리는 관측이다. 구현 담당은 "관측 대기"로 보고하고 대신 메시지를 보내지 않는다. 재시작 시점에 처리 중인 턴이나 다른 작업의 미커밋 플러그인 변경이 있으면 재시작을 멈추고 result로 보고한다.
11. 사용자 확인: 첫 plan 화면에서 계획을 보고 구현 담당을 고르는 것으로 범위·재시작을 승인한다.

[인계 전 점검]
- 실행본 `config_assembly.py`와 운영 저장소 사본이 같다(`diff -q` 확인). 착수 때 운영 저장소 HEAD가 기준과 다르면 두 파일·`app_registry.py`·`pack_selection.py` 변경 여부만 확인하고, 영향이 없으면 기준만 갱신한다.
- G1~G4: spec 1~6절과 수락 시험으로 충족.
