# HEJO-HERMES-FOLLOW 수락 시험 명세

- 대상: [spec](../../docs/changes/HEJO-HERMES-FOLLOW-20261202/spec.md) · 기준 공개판 `3546d2c793a6d51b4a495eacf5e406d88342e979`
- 상태: 명세 3.3판(F4: AT-HHF-30~34 추가, 2026-12-03) / 3.2판(V-5 결정: AT-HHF-20 (다) 기준판 전용, AT-HHF-27 추가, AT-HHF-14 수정. 3.1판: 2회차 판정 V-4로 AT-HHF-24 문장 수정. 3판: AT-HHF-19~26 추가, AT-HHF-16 수정) / AT-HHF-08~13 코드 작성(`8eaed11`, 1회차 검증 확인) / 나머지 코드 미작성 / 독립 검토: 2판 계획 검증 2회차 통과, 3판 계획 검증 대기
- 코드 위치(구현 담당이 정함): 제품 동작 시험은 `gate/tests/`, 비교 도구 시험은 비교 도구 옆 또는 `gate/tests/`. 기대값과 합격 기준은 이 문서가 원본이며 구현 담당이 바꾸지 않는다.
- 공통 조건: 임시 `HERMES_HOME`(짧은 경로, `mktemp -d /tmp/<접두어>.XXXXXX`, 끝나면 지움), 가짜 명부(직원 `alpha`·`beta` 등 자리표시 이름), 개인값 없음. "두 판"은 기준판 Hermes `ebb026eef8`과 후보판 `v0.23.6`(`a6d60eda2aa6`) 소스를 각각 `PYTHONPATH`로 쓴 실행이다. Hermes 소스는 `git -C <Hermes 저장소> archive <커밋>`으로 임시 폴더에 풀어 쓴다(`git worktree add` 금지: Hermes 저장소 메타데이터 쓰기).
- 기대값 출처: 승인 명세의 AC, Hermes 공식 코드의 모듈 위치(spec·design에 적은 위치), 기존 hejo 시험의 기대값(정리 전 기준판 통과 집합).

| 시험 | AC | 입력 | 합격 기준 |
|---|---|---|---|
| AT-HHF-01 | REQ-HHF-01.AC-01 | 두 판. 환경에 `HEJO_ALLOWED_USERS` 없음, YAML extra `{"allowed_users": ["owner"]}` | 반환 `{"allowed_users": ["owner"]}` |
| AT-HHF-02 | REQ-HHF-01.AC-02 | 두 판. 실행 프로세스 환경 `HEJO_ALLOWED_USERS=someone`과 대조 변수(`csv` 종류, 이름은 시험이 정함)에 같은 값 `someone`. YAML 쪽은 둘 다 `["owner"]`. hejo `apply_yaml_config`와 `apply_yaml_bridge(대조 spec)`을 실행 | 두 변수의 최종 값이 같다. 시험 코드에 "someone이 남아야 한다" 또는 "owner로 바뀌어야 한다" 같은 판별 상수가 없다 |
| AT-HHF-03 | REQ-HHF-01.AC-03 | 두 판. 실제 게이트웨이 실행 경로(기존 `gateway_delivery` 또는 동등한 실행), 유효 기기 출입증, YAML `allowed_users: [owner]`, 직원 하나에게 글 | 직원 턴이 실행되고 답장이 그 직원 표시로 앱에 온다 |
| AT-HHF-04 | REQ-HHF-01.AC-04 | 두 판. 출입증 없음 / 틀린 출입증 | 연결 거부, 직원 턴 0. 기존 시험을 재사용하면 시험 이름을 대응표에 적는다 |
| AT-HHF-17 | REQ-HHF-01.AC-05 | 두 판. 실제 게이트웨이 실행 경로, 유효 기기 출입증, YAML `allowed_users: [someone-else]`(`owner` 없음), 환경 `HEJO_ALLOWED_USERS` 없음, 직원 하나에게 글 | 직원 턴 0, 직원 답장 0. 앱이 받은 프레임(거부 알림 유무)을 두 판 각각 기록. 시험이 hejo 쪽 우회 허용을 넣지 않는다 |
| AT-HHF-05 | REQ-HHF-02.AC-01 | 후보판. `sys.meta_path` 등으로 `tools.approval`·`tools.clarify_gateway`·`tools.slash_confirm`·`tools.url_safety` import를 막는다. 대기 중인 승인·질문(선택)·질문("직접 입력")·명령 확인을 각각 만들고 버튼을 누른다. 안전한 그림 주소 하나, 사설망으로 넘겨지는 그림 주소 하나를 보낸다 | 네 버튼 모두 Hermes 쪽 대기가 해결된다(직접 입력은 글 입력 대기 상태로 바뀜). 안전한 그림은 첨부로 저장, 사설망 대상은 기존 hejo 시험과 같은 거부 결과 |
| AT-HHF-06 | REQ-HHF-02.AC-02 | 기준판. AT-HHF-05와 같은 행동(막기 없음) | 같은 결과 |
| AT-HHF-18 | REQ-HHF-02.AC-04 | 시험이 임시 `sys.path`에 가짜 패키지를 만든다. (가) 새 주소의 상위 패키지 없음, (가′) 상위 이름이 패키지가 아닌 모듈(`<상위>.py`), (나) 새 주소 모듈은 있으나 import 중 `import <관계없는 이름>`으로 `ModuleNotFoundError`. 옛 주소 모듈은 표지값을 가진 가짜 | (가)·(가′) 옛 주소 가짜 모듈의 표지값을 받는다. (나) `ModuleNotFoundError`가 올라오고 그 `name`이 관계없는 이름이며 옛 주소 모듈은 import되지 않는다(`sys.modules`에 없음) |
| AT-HHF-07 | REQ-HHF-02.AC-03 | 최종 커밋 `gate/`(시험 폴더 제외) | `grep -rnE "from tools\.(approval|clarify_gateway|slash_confirm|url_safety)|import tools\.(approval|clarify_gateway|slash_confirm|url_safety)"` 결과가 주소 결정 파일 한 곳에만 있거나 0건이고, 새 주소 이름은 그 파일에만 있다 |
| AT-HHF-08 | REQ-HHF-03.AC-01·02 | 두 판으로 비교 도구 실행 | `compare.json`·`compare.md` 생성. 머리에 두 판 커밋, Python 버전, hejo 커밋. 모든 시험이 판별 결과 4종과 분류 6종 중 하나이고, 시험마다 "기준판 원래 실패"·"후보판 약속 입증" 칸이 있다 |
| AT-HHF-09 | REQ-HHF-03.AC-03 | 시험용 가짜 시험 파일(제한 시간보다 오래 잠듦)을 추가 목록으로 주고 제한 시간을 짧게(예: 5초) | 그 시험이 `멈춤`, 도구는 제한 시간 + 여유 안에 끝남, 남은 자식 프로세스 0 |
| AT-HHF-10 | REQ-HHF-03.AC-04 | 가짜 결과 주입 또는 가짜 시험 파일로: (가) 약속 시험 후보판만 실패, (나) 약속 묶음 밖에만 후보판만 실패, (다) 차이 없음·약속 모두 통과, (라) 약속 시험이 두 판 모두 실패, (마) 약속 시험이 후보판에서 건너뜀(skip), (바) 약속 시험 파일 수집 오류, (사) 약속 묶음 목록의 시험이 결과에 없음, (아) 약속 시험 후보판 멈춤 | (가)(라)(마)(바)(사)(아) 종료 코드 ≠ 0이고 결과표에 "보류: 약속 미입증"과 해당 시험. (나) 0이고 경고 표시. (다) 0 |
| AT-HHF-11 | REQ-HHF-03.AC-05 | (가) 실제 두 판 비교 1회. (나) 감시 동작 확인: 가짜 시험 파일이 인자로 준 "실제 Hermes 홈" 자리(시험이 만든 임시 폴더로 대신 지정)에 파일을 쓰려 한다 | (가) 시험 자식 프로세스의 `HOME`·`HERMES_HOME`이 임시 폴더였다는 기록, 쓰기 감시 기록 0건, 두 Hermes 소스 폴더 파일 목록·해시 전후 동일, `/tmp`에 도구가 만든 폴더가 남지 않음. (나) 감시 기록 1건 이상이 결과표에 나오고 종료 코드 ≠ 0. 운영 홈의 수정 시각은 판정에 쓰지 않는다 |
| AT-HHF-12 | REQ-HHF-03.AC-06, REQ-HHF-05.AC-02 | 최종 커밋 | `scripts/scan_private.py` 통과 |
| AT-HHF-13 | REQ-HHF-04.AC-01·02 | `3546d2c`에서 비교 1회 | 결과표 증거 + 분류표(시험, 판별, 원인 (가)~(라), 근거 위치) |
| AT-HHF-14 | REQ-HHF-04.AC-03·06 | 최종 커밋 비교 | 약속 시험 중 후보판 `통과`가 아닌 것은 알려진 막힘 목록 항목(AT-HHF-20 다)뿐이다. 그래서 종료 코드 ≠ 0의 원인이 그 항목 하나다. 전체 `후보판만 실패` 0, `멈춤 있음` 0(알려진 막힘 제외). 약속 묶음 밖 `둘 다 실패`·`관측 못함`은 시험 이름과 원인을 impl-report에 적는다. `gateway_delivery` 두 판 `delivered: 4` |
| AT-HHF-15 | REQ-HHF-04.AC-04·05 | 정리 전·후 기준판 결과 | 후 통과 집합 ⊇ 전 통과 집합(대응표로 이름 변경·교체 연결). 고친 시험마다 "전 확인 → 후 확인" 칸이 비어 있지 않다 |
| AT-HHF-16 | REQ-HHF-05.AC-01·03 | 최종 커밋, 기준판 환경 | `bash scripts/test.sh` 종료 0. `git diff --name-only 3546d2c..<최종> -- schemas app hub` 출력은 `app/Tests/`의 Python 연동 대역 파일뿐이고, 그 diff는 가짜·새 직원의 hejo 전달자 연결에만 닿는다(3.3판). 실행은 기존 hejo 작업과 같은 로그인 세션(실제 `HOME`, 로그인 키체인)에서 한다. `install/` diff는 `FORWARDER` 블록 값과 그 갱신·제거 인정에만 닿는다 |
| AT-HHF-19 | REQ-HHF-06.AC-01 | 두 판. 실제 멀티플렉스 게이트웨이(기본+`beta`, 둘 다 hejo 켬, 보조 블록에 `allowed_users: [owner]`), 가짜 모델, 유효 출입증. 앱이 `beta`에게 1:1 글 | `beta` 홈 직원 턴 1, 앱이 받은 답장 1건이 `beta` 표시. 게이트웨이 로그에 `profile_mismatch` 0 |
| AT-HHF-20 | REQ-HHF-06.AC-02·07 | AT-HHF-19 환경. (가) `beta`가 받을 직원인 방 글, (나) `beta` 방 요청 시작 전달, (다) `beta`로의 프로젝트 이어 보내기, (라) 기본 프로필 직원에게 1:1 글 | (가)(나)(라): 두 판 모두 해당 직원 홈 턴 1·답장 1, (라)는 기본 프로필 처리기 경유. (다): 기준판 턴 1·답장 1. 후보판 (다)는 알려진 막힘 F7(AT-HHF-27)으로 관측만 기록 |
| AT-HHF-21 | REQ-HHF-06.AC-03 | AT-HHF-19 환경, 가짜 모델이 첫 턴을 붙잡는다. 같은 `beta` 스레드에 둘째 사장 글 → 그 뒤 앱 멈춤. 동시에 기본 직원 스레드 하나가 돈다 | 둘째 글이 버려지지 않고 Hermes 바쁜 대화 경로로 들어간다(두 판 각각 관찰한 처리 결과를 기록). 멈춤 뒤 `beta` 턴 종료, 기본 직원 턴은 계속 돌아 답장 도착, `beta` 진행 표시 정리됨 |
| AT-HHF-22 | REQ-HHF-06.AC-04 | 두 판. `beta` 프로필의 hejo를 끈 게이트웨이(전달자 없음). 앱이 `beta`에게 글 | 직원 턴 0, 기본 프로필 턴 0, 앱에 실패 알림 1, 로그에 종류 이름만(본문 없음) |
| AT-HHF-23 | REQ-HHF-06.AC-05·06 | 최종 커밋 `gate/`(시험 제외) | `grep -rn "self.handle_message(" gate --include=*.py`(시험 폴더 제외)가 분배 함수 한 곳에만 있다. 두 판 게이트웨이에서 hejo TCP 리스너 1개, 보조 전달자의 리스너·기록장 0 |
| AT-HHF-24 | REQ-HHF-07.AC-01·02·03 | 가짜 홈 4종: (가) 새 홈, (나) 2판 설치로 보조 블록이 옛 값인 설치된 홈에 재설치(갱신), (다) 설치된 홈에서 설치 뒤 사장이 보조 블록을 고침(예: 다른 `allowed_users`) → 재설치, (라) 새 설치 전부터 보조 블록이 있던 홈(예: `{enabled: false, extra: {port: 1}}`) | (가)(나)(라): 보조 블록이 새 값, 영수증에 바꾸기 전 값. (다): 충돌 보고, 블록 그대로. 기존 AT-HF-27·28·38의 입력은 바꾸지 않고 기대값만 REQ-HHF-07 AC-01(새 보조 블록 값)에 맞춘다 |
| AT-HHF-25 | REQ-HHF-07.AC-04 | AT-HHF-24의 새 홈·옛 값 홈에서 제거 | 영수증대로 hejo 키가 설치 전 상태로 돌아간다 |
| AT-HHF-26 | REQ-HHF-07.AC-05 | 두 판. AT-HHF-19 환경에서 보조 블록의 `allowed_users`만 뺀다 | `beta`에게 보낸 글의 직원 턴 0(Hermes 인가 거부). `gate/`에 보조 허용 목록 기본값을 만드는 코드 없음(`grep -rn "allowed_users" gate --include=*.py`(시험 제외)는 YAML 다리 표 한 곳) |
| AT-HHF-27 | REQ-HHF-03.AC-07 | 가짜 결과 주입: (가) 알려진 막힘 항목만 후보판 실패, (나) 알려진 막힘 항목 후보판 통과, (다) 알려진 막힘 + 다른 약속 시험 실패 | (가) 결과표에 `알려진 막힘(F7)` 1건, 종료 코드 ≠ 0, "보류: 약속 미입증"과 구별되는 표시. (나) "막힘 해소됨: 목록에서 지울 것" 경고, 다른 약속이 모두 통과면 종료 코드 0. (다) 종료 코드 ≠ 0, 두 항목이 각각 따로 표시 |
| AT-HHF-30 | REQ-HHF-08.AC-01 | 서버 줄 후보(F4a)와 시작점 `4763b72`를 같은 로그인 세션·같은 입력(기준판 archive, 서버 줄 GD 시험 키트 입력)으로 | `bash scripts/test.sh`(또는 같은 단계 분할 실행)에서 후보의 실패 집합 ⊆ 시작점의 실패 집합, 후보만 실패 0. 앱 단계 `settings_guard` 실패는 달라진 항목 이름이 실제 앱·에이전트가 쓰는 위치(예: `hejo` 앱 지원 폴더, `.codex`·`.claude`)일 때만 환경으로 인정하고, 시작점에서도 같은 방식으로 재현되거나 그 항목이 시험 프로세스의 쓰기 기록에 없어야 한다. `gateway_delivery` 사례: owner_allowed 1, owner_excluded·forwarder_missing·forwarder_allowlist_missing 0, project 1, stop 동작. `gate/journal.py`는 시작점과 같다 |
| AT-HHF-31 | REQ-HHF-08.AC-02 | 서버 설치 직후(F4b) | `hejo-install --check` 0, 모든 프로필 문 링크 = 후보 릴리스, 보조 프로필 hejo 블록 = 새 값(값만 대조), 영수증의 그 대상 이전 값 = 옛 블록 |
| AT-HHF-32 | REQ-HHF-08.AC-03 | 재시작 뒤 10분 | `gateway.log` 새 줄 중 `profile_mismatch`·`hejo_profile_unserved`·`hejo_start_failed` 0, 연결 프로필 수 = 재시작 전 |
| AT-HHF-33 | REQ-HHF-08.AC-05 | 실패 시 | 롤백 뒤 링크 = `4763b7238b6e-click-proof`, `--check` 0, 보조 블록 = 옛 값 |
| AT-HHF-34 | REQ-HHF-08.AC-04 | 사장이 앱에서 보조 직원 1명·기본 직원 1명에게 글(구현 담당은 보내지 않음) | 기록장 사본·로그에서 두 글 각각 그 직원 턴 1·답장 1 |
| AT-HHF-35 | REQ-HHF-06.AC-08 | 두 판. 실제 Hermes 플러그인 적재기(`hermes_cli/plugins_loader`)가 기본 홈과 `beta` 홈을 각각 적재해, hejo 모듈 이름이 `hermes_plugins.hejo`와 `hermes_plugins.hejo__home_<digest>`로 다름을 시험이 먼저 단언한다. 각 홈의 `plugins/hejo`는 설치 도우미처럼 같은 릴리스를 가리키는 링크 | (가) 앱→`beta` 1:1 글: `beta` 턴 1·답장 1, `hejo_profile_unserved` 0. (나) `beta` 직원이 먼저 보내는 글(예: `send` 또는 시스템 알림): 앱 1건, `hejo_primary_unavailable` 0. (다) AT-HHF-20 (가)(나)(라)·AT-HHF-21·22도 이 환경에서 같은 결과. 모듈 이름이 같게 나오면 시험 실패(재현 조건 불충족) |
| AT-HHF-36 | REQ-HHF-06.AC-08 | 가짜 적재: 같은 패키지를 두 모듈 이름으로 import, 한쪽 모듈을 다시 적재(`_evict_modules`와 같은 방식) 또는 전달자 연결 해제 | 다시 적재·해제 뒤 공유 등록표에 옛 객체가 남지 않는다(해제는 등록한 객체 자신일 때만 지움). 등록표 판 번호가 다르면 `hejo_profile_unserved`처럼 종류 이름만 남기고 대신 넣지 않음 |
| AT-HHF-37 | REQ-HHF-06.AC-08 | 최종 커밋 `gate/`(시험 제외) | 프로필 사이 객체 조회(`_primary`·`_forwarders` 또는 대체 이름)는 공유 등록 한 곳을 거친다. `from .adapter import _primary`처럼 모듈 전역을 직접 읽는 곳 0 |
