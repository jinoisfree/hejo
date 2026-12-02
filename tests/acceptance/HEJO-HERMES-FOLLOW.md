# HEJO-HERMES-FOLLOW 수락 시험 명세

- 대상: [spec](../../docs/changes/HEJO-HERMES-FOLLOW-20261202/spec.md) · 기준 공개판 `3546d2c793a6d51b4a495eacf5e406d88342e979`
- 상태: 명세 1판 / 코드 미작성 / 실행 전 / 독립 검토: 계획 검증 대기
- 코드 위치(구현 담당이 정함): 제품 동작 시험은 `gate/tests/`, 비교 도구 시험은 비교 도구 옆 또는 `gate/tests/`. 기대값과 합격 기준은 이 문서가 원본이며 구현 담당이 바꾸지 않는다.
- 공통 조건: 임시 `HERMES_HOME`(짧은 경로, `mktemp -d /tmp/<접두어>.XXXXXX`, 끝나면 지움), 가짜 명부(직원 `alpha`·`beta` 등 자리표시 이름), 개인값 없음. "두 판"은 기준판 Hermes `ebb026eef8`과 후보판 `v0.23.6`(`a6d60eda2aa6`) 소스를 각각 `PYTHONPATH`로 쓴 실행이다. Hermes 소스는 `git -C <Hermes 저장소> archive <커밋>`으로 임시 폴더에 풀어 쓴다(`git worktree add` 금지: Hermes 저장소 메타데이터 쓰기).
- 기대값 출처: 승인 명세의 AC, Hermes 공식 코드의 모듈 위치(spec·design에 적은 위치), 기존 hejo 시험의 기대값(정리 전 기준판 통과 집합).

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-HHF-01 | REQ-HHF-01.AC-01 | 두 판. 환경에 `HEJO_ALLOWED_USERS` 없음, YAML extra `{"allowed_users": ["owner"]}` | 반환 `{"allowed_users": ["owner"]}` |
| AT-HHF-02 | REQ-HHF-01.AC-02 | 두 판. 실행 프로세스 환경 `HEJO_ALLOWED_USERS=someone`과 대조 변수(`csv` 종류, 이름은 시험이 정함)에 같은 값 `someone`. YAML 쪽은 둘 다 `["owner"]`. hejo `apply_yaml_config`와 `apply_yaml_bridge(대조 spec)`을 실행 | 두 변수의 최종 값이 같다. 시험 코드에 "someone이 남아야 한다" 또는 "owner로 바뀌어야 한다" 같은 판별 상수가 없다 |
| AT-HHF-03 | REQ-HHF-01.AC-03 | 두 판. 실제 게이트웨이 실행 경로(기존 `gateway_delivery` 또는 동등한 실행), 유효 기기 출입증, YAML `allowed_users: [owner]`, 직원 하나에게 글 | 직원 턴이 실행되고 답장이 그 직원 표시로 앱에 온다 |
| AT-HHF-04 | REQ-HHF-01.AC-04 | 두 판. 출입증 없음 / 틀린 출입증 | 연결 거부, 직원 턴 0. 기존 시험을 재사용하면 시험 이름을 대응표에 적는다 |
| AT-HHF-05 | REQ-HHF-02.AC-01 | 후보판. `sys.meta_path` 등으로 `tools.approval`·`tools.clarify_gateway`·`tools.slash_confirm`·`tools.url_safety` import를 막는다. 대기 중인 승인·질문(선택)·질문("직접 입력")·명령 확인을 각각 만들고 버튼을 누른다. 안전한 그림 주소 하나, 사설망으로 넘겨지는 그림 주소 하나를 보낸다 | 네 버튼 모두 Hermes 쪽 대기가 해결된다(직접 입력은 글 입력 대기 상태로 바뀜). 안전한 그림은 첨부로 저장, 사설망 대상은 기존 hejo 시험과 같은 거부 결과 |
| AT-HHF-06 | REQ-HHF-02.AC-02 | 기준판. AT-HHF-05와 같은 행동(막기 없음) | 같은 결과 |
| AT-HHF-07 | REQ-HHF-02.AC-03 | 최종 커밋 `gate/`(시험 폴더 제외) | `grep -rnE "from tools\.(approval|clarify_gateway|slash_confirm|url_safety)|import tools\.(approval|clarify_gateway|slash_confirm|url_safety)"` 결과가 주소 결정 파일 한 곳에만 있거나 0건이고, 새 주소 이름은 그 파일에만 있다 |
| AT-HHF-08 | REQ-HHF-03.AC-01·02 | 두 판으로 비교 도구 실행 | `compare.json`·`compare.md` 생성. 머리에 두 판 커밋, Python 버전, hejo 커밋. 모든 시험이 판별 결과 3종과 분류 5종 중 하나 |
| AT-HHF-09 | REQ-HHF-03.AC-03 | 시험용 가짜 시험 파일(제한 시간보다 오래 잠듦)을 추가 목록으로 주고 제한 시간을 짧게(예: 5초) | 그 시험이 `멈춤`, 도구는 제한 시간 + 여유 안에 끝남, 남은 자식 프로세스 0 |
| AT-HHF-10 | REQ-HHF-03.AC-04 | (가) 약속 묶음에 후보판만 실패가 있는 입력, (나) 약속 묶음 밖에만 있는 입력, (다) 차이 없음. 가짜 결과 주입 또는 가짜 시험 파일로 만든다 | (가) 종료 코드 ≠ 0, (나) 0이고 경고 표시, (다) 0 |
| AT-HHF-11 | REQ-HHF-03.AC-05 | 실제 두 판 비교 1회 | 실행 전후 두 Hermes 소스 폴더의 파일 목록·해시가 같다. `/tmp`에 도구가 만든 폴더가 남지 않는다. `~/.hermes` 아래 수정 시각이 실행 중 바뀐 파일 0 |
| AT-HHF-12 | REQ-HHF-03.AC-06, REQ-HHF-05.AC-02 | 최종 커밋 | `scripts/scan_private.py` 통과 |
| AT-HHF-13 | REQ-HHF-04.AC-01·02 | `3546d2c`에서 비교 1회 | 결과표 증거 + 분류표(시험, 판별, 원인 (가)~(라), 근거 위치) |
| AT-HHF-14 | REQ-HHF-04.AC-03·06 | 최종 커밋 비교 | 전체 `후보판만 실패` 0, `멈춤 있음` 0. `gateway_delivery` 두 판 `delivered: 4` |
| AT-HHF-15 | REQ-HHF-04.AC-04·05 | 정리 전·후 기준판 결과 | 후 통과 집합 ⊇ 전 통과 집합(대응표로 이름 변경·교체 연결). 고친 시험마다 "전 확인 → 후 확인" 칸이 비어 있지 않다 |
| AT-HHF-16 | REQ-HHF-05.AC-01·03 | 최종 커밋, 기준판 환경 | `bash scripts/test.sh` 종료 0. `git diff --name-only 3546d2c..<최종> -- schemas app install hub` 출력 없음 |
