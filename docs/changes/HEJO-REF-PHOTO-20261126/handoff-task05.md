[설계 인계: HEJO-REF-PHOTO TASK-05 / 운영 적용 · 롤백 연습 · 실물 관측]

0. 기준: spec 3판, 수락 시험 명세 3판(+RP-04 반영), [verdict.md](verdict.md) 2회(TASK-01~04 통과) / 2026-11-26 / 사용자 승인 뒤에만 착수 / 연합개발
   후보: 운영 문 `f7fdc1a6a43e04a34dc90385fe3193427d393414`(작업 트리 `../.worktrees/hejo-ref-photo-ops-20261126`). team-kit `f94048324427b8f75a1c547f75cbfa50fe55c294`(작업 트리 `../.worktrees/hermes-hejo-jino-ref-photo-20261126`).
   적용 전·후보 sha256 표: [impl-report.md](impl-report.md) "TASK-05 최종 후보 파일 SHA-256"(기존 6개 + NEW_FILES 4개, 문 소스 4개). 이 표가 적용·롤백의 입력 원본이다.
   현재 문 릴리스: `<HOME>/plugins/hejo` → 공용 릴리스 `7a5ef64b1955-discord-sections`(착수 때 다시 확인).
1. 공식 문서: [spec.md](spec.md) 4절(AC-15~17·26(다)·27·28)·5.5(롤백), [수락 시험](../../../tests/acceptance/HEJO-REF-PHOTO.md) AT-RP-15~17·26(다)·27·28, 문 설치 절차 [HEJO-DISCORD handoff-task03b.md](../HEJO-DISCORD-20261124/handoff-task03b.md) (1)~(5)와 그 원본 [HEJO-HISTORY-OPS handoff-task03.md](../HEJO-HISTORY-OPS-20261125/handoff-task03.md), team-kit 교체 절차 [HEJO-CONNECTIONS design 7.2](../HEJO-CONNECTIONS-20261120/design.md), 운영 저장소 `AGENTS.md`(재시작 148~151행, `./sync`, `./airport-check`), 등록 덤프 방법 `<운영 저장소>/docs/changes/PATH-NFC-20261122/impl-report.md`, 실제 대상 `<운영 저장소>/docs/changes/HEJO-REF-PHOTO-20261126/ops-targets.md`
2. 요구와 수락 기준: REQ-RP-04·05의 운영 부분. AC-15·16·17·26(다)·27·28.
3. 유지할 계약: TASK-01~04 인계서 3번 전부. 다른 직원의 도구·설정은 바뀌지 않는다. 금고·`.env`·`config.yaml`은 열지 않는다.
4. 흐름: (1) 사전 확인 → (2) 롤백 연습(임시 사본) → (3) 기록·보관 → (4) 내림 → (5) 문 릴리스 전환 + team-kit 교체 → (6) 올림(재시작 1회) → (7) 확인 → (8) 수집·커밋 → (9) 관측 대기.
5. 단계
   (1) 사전 확인: 유휴(진행 중 턴·작업 0, 선례 preflight 방식), 직전 게이트웨이 시작 뒤 300초 초과. 실행본 기존 6개 파일 sha256 = 표의 "적용 전" 값, NEW_FILES 4개 부재, `<HOME>/plugins/hejo` 대상 기록. 하나라도 다르면 멈추고 보고한다. 운영 저장소의 다른 작업이 team-kit 실행본을 바꾸는 중이어도 멈춘다.
   (2) 롤백 연습(AT-RP-28, 재시작 없음): 0700 임시 폴더에 team-kit 실행본을 복사한다 → 후보를 적용한다 → spec 5.5 롤백(기존 6개 복원, NEW_FILES와 그 `__pycache__` 삭제)을 한다 → 기존 6개 sha256 = 적용 전, NEW_FILES 0개를 확인한다. 임시 폴더는 판정 뒤 지운다.
   (3) 기록·보관: 기존 6개 실행본을 작업 문서 밖 0700 폴더에 보관한다(경로·sha256). 재시작 전 등록 덤프(6개 프로필), 오류 로그 줄 수, 기준 경고 문장 목록, 연결 줄 수를 증거 파일로 고정한다.
   (4) 내림: 선례 순서(메일 신호 → gateway).
   (5) 전환: `install/hejo-release /Users/Shared/hejo-releases/<f7fdc1a 앞 12자>-ref-photo/hejo`로 운영 문 후보 릴리스를 만들고 조립본 import를 확인한다. 보호 파일 해시를 전후로 기록하고, 새 릴리스의 `hejo-install --home <루트 홈>` 기본 모드를 1회 실행한다(선례 (4b)와 같음). team-kit은 표의 파일마다 임시 파일 + 이름 바꾸기로 교체하고 NEW_FILES를 만든다. 교체 뒤 각 sha256 = 후보.
   (6) 올림: gateway → 메일 신호. 운영 저장소 `AGENTS.md` 149행 재시작 절차를 따른다. 새 프로세스 시작 시각 > 교체 파일 수정 시각.
   (7) 확인: AT-RP-15(연결 줄 수·새 오류 문장), AT-RP-26 (다)(등록 덤프 차이 = CCTV 담당 직원의 `cctv_zoom` 하나), `<HOME>/plugins/hejo` RELEASE = `f7fdc1a…`. 실패하면 spec 5.5로 두 쪽 모두 되돌린다. 롤백 재시작 1회 허가. 롤백 뒤 AT-RP-28 실제 롤백 판정(등록 덤프 = 적용 전)을 하고 멈춰 보고한다.
   (8) 수집·커밋: 운영 저장소 main에서 `./sync` → `./airport-check` → `git commit --only <AC-16 목록 경로 + 이 작업 운영 문서>`(AT-RP-16). 다른 작업·자동 기록 파일은 넣지 않는다. 푸시하지 않는다.
   (9) 관측 대기: AT-RP-17·27은 사장이 hejo에서 실제로 요청한 뒤에만 판정한다. 구현 담당은 메시지를 보내지 않는다. 요청 전이면 "관측 대기"로 result를 낸다. AT-RP-27은 RP-04를 반영해 같은 턴(그 사장 글 다음, 다음 사장 글 전)의 마지막 assistant 행이자 사용자에게 보낸 답(도구 호출 없는 행)을 고른다.
6. 위험도: 고위험. 증거 수준: AC-15·16·26(다) = 3, AC-28 = 2(연습) 또는 3(실제 롤백), AC-17·27 = 4.
7. 변경 성격: 운영 적용(코드 변경 없음). 비교: 적용 전후 sha256·등록 덤프·연결 줄 수.
8. 수락 시험: AT-RP-15~17·26(다)·27·28. 미실행.
9. 범위·금지: 허가는 위 단계의 실행본 교체, 문 릴리스 생성·`hejo-install` 1회, 게이트웨이 재시작 1회(롤백 때 1회 추가), 운영 저장소 `./sync`·커밋. 금지: 제품 코드 수정(후보 커밋 그대로), 다른 직원 설정, 금고·`.env`·`config.yaml`·비밀 파일 열기, 실제 Slack·hejo·고객 메시지 발송, git push, `--rebaseline`, 허브·앱 변경. 병렬 갈래: 없음(단일 운영 절차).
10. 가정·미확정: 실물 관측(AC-17·27)은 사장 행동에 달려 있다. 사장 요청 전에는 판정 부분 완료다.
11. 사용자 확인: 사용자가 2026-11-26 "진행"으로 이 절차의 운영 적용(게이트웨이 재시작 1회, 실패 시 롤백 재시작 1회 포함)을 승인했다.

[보완 1회 · 2026-11-26 · verdict 3회 V-3]
- 운영 저장소 수집: 전체 `./sync`(기본 모드)를 쓴다. `--code-plan`은 쓰지 않는다. `hermes/`·`launchd/`는 실행 원본의 미러라서 범위 밖 미커밋 변경(착수 점검의 7개 등)은 `./sync`가 원본에서 다시 만든다. 보존을 위해 멈출 대상이 아니다. 커밋은 `git commit --only`로 AC-16 목록의 미러 경로(`hermes/plugin-store/team-kit/…` 기존 6개 + NEW_FILES 4개)와 이 작업 운영 문서만 넣는다. 그 밖의 미러 변경은 커밋하지 않고 남긴다(매일 자동 기록이 처리).
- `./airport-check`: 운영 저장소 기본 모드로 실행한다(선례 HEJO-PACK-RESTORE와 같음). 이 검사기가 내부에서 금고를 읽는 것은 허용한다. 에이전트가 금고·`.env`·`config.yaml` 내용을 직접 열거나 출력하지는 않는다. 커밋 훅도 기본 그대로 둔다.
- 재시작 전 조건(운영 `AGENTS.md` 149행)의 판정: (가) 진행 중 턴·작업 0 (나) team-kit·team-delegation 실행본에 이 작업 밖 변경 0(착수 때 실행본 해시 표와 운영 저장소 `git status`의 `hermes/plugin-store/` 경로로 확인) (다) 실행 원본 `config.yaml`·gateway plist의 수정 시각이 현재 게이트웨이 시작 시각보다 앞섬(뒤면 다른 작업의 보류 변경이 켜지므로 멈추고 보고). 이 세 가지가 맞으면 운영 저장소의 다른 미러 변경은 재시작을 막지 않는다.
- 재개 순서: (1) 사전 확인을 다시 한다(유휴, 300초, 해시, 링크, 위 (나)(다)). (2) 롤백 연습은 이미 통과했으므로(`rollback-rehearsal.json`) 실행본·후보 해시가 그대로면 다시 하지 않는다. (3)부터 이어 간다.

[보완 2회 · 2026-11-26 · verdict 4회 V-4·V-5]
- AT-RP-15 판정(수락 시험 명세 4판과 같음): 재기동 뒤 새 오류 줄은 (가) 기준 경고 문장 목록 안이거나 (나) `discord.http: We are being rate limited. PUT …/thread-members/… responded with 429. Retrying in` 형태여야 한다. (나)는 같은 기동 이후 `gateway.log`·`gateway.error.log`에 `discord_follow_failed`가 0건일 때만 허용한다. 그 밖의 새 줄이 1줄이라도 있으면 롤백한다. 연결 수 조건은 그대로다.
- 실행 환경: 기동(적용·롤백) 뒤 모든 확인은 그 시점에 실행 중인 게이트웨이 프로세스의 Python 환경을 다시 찾아서 쓴다. 기동 전에 고른 환경을 고정하지 않는다. Hermes 자동 의존성 처리로 환경이 바뀌는 것은 실패가 아니며, 바뀐 경로를 기록한다.
- 후보 릴리스: 이미 만든 공용 릴리스 `f7fdc1a6a43e-ref-photo`를 재사용한다. 재사용 전에 RELEASE = `f7fdc1a6a43e04a34dc90385fe3193427d393414`이고 `gate/` 파일 해시가 운영 문 작업 트리 `f7fdc1a`와 같은지 확인한다. 다르면 새로 만들지 말고 멈춘다.
- 재시작 허가: 사용자 재승인 뒤 적용 1회 + 실패 시 롤백 1회. 앞서 쓴 2회와 별개다. 각 재기동은 직전 게이트웨이 시작 뒤 300초 초과에서만 한다.
- 나머지 단계와 금지는 본문·보완 1회와 같다. 롤백 연습은 해시가 그대로면 재사용하고, 실제 롤백 증거(AT-RP-28 수준 3)는 이미 있다.
