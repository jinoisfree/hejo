# TASK-03D-1 재현

입력 원본은 [baseline.json](baseline.json), 최종 변경은 [candidate-hashes.json](candidate-hashes.json)이다. 설치본은 이전 여섯 파일 후보와 제목 후보가 반영된 코드이며 Git HEAD만으로 재구성하지 않는다.

지정 worktree의 `.build/task03d-1-local/before`는 코드·시험 539파일 사본이다. 같은 위치 `kit`은 후보, `hejo`는 변경하지 않은 gate/schemas 사본이다. 루트 Python facade 92개는 설치본의 코드 대상에 대한 상대 링크다. 운영 설정·명부·publication DB·자격은 복사하지 않았다. 필요한 명부·DB·가짜 자격은 시험마다 임시 홈에 생성한다. 로컬 `config.json`은 실행 위치와 Python/core 경로만 제공하는 비추적 설정이며 공개 로그에 포함하지 않는다.

기존 격리 사본에서 실행:

```sh
python3 -B logs/task03d-1/run.py WORKTREE acceptance
python3 -B logs/task03d-1/run.py WORKTREE regressions
python3 -B logs/task03d-1/mutations.py WORKTREE
python3 -B logs/task03d-1/check-evidence.py WORKTREE
```

위 경로는 작업 문서 폴더 기준이다. WORKTREE는 실제 지정 worktree 인수로 치환한다. run.py는 로컬 경로를 로그에서 치환하고, 각 시도마다 원문 stdout/stderr·종료 코드·후보 해시를 별도 보존한다. 후기 실행에는 해당 시점 product/tests 패치와 runner도 함께 보존한다. 기존 전체 시험을 재실행하라는 운영 지시는 아니다.

다른 임시 사본에서는 before와 같은 파일 해시를 먼저 확인한 뒤 `patch --batch --dry-run -p1 -i PRODUCT_PATCH`, 실제 적용, tests.patch 적용 순서로 후보를 만든다. check-evidence.py가 동일 과정을 별도 임시 폴더에서 실행하고 역패치와 전후 바이트 일치를 검증했다. 없는 신규 시험 파일은 역패치 시 제거된다. 운영 경로에 패치를 적용하지 않는다.

대역은 HTTP 응답·clock·가짜 host 등록 수집기·관리 API·CLI 프로세스 전송뿐이다. request/scope/private/shared/분류/승인/journal/undo/공개 gate 변환은 실제 후보 코드를 실행한다. 실제 process/network/outside fixture 접근은 차단된다. core의 컨테이너 탐지와 urllib3 IPv6 탐색 등 사전에 식별한 선택 환경 탐지도 허용하지 않고 차단한 채 예상 시도로 구별한다.

Swift UI와 wire 한계는 변경하지 않은 소스/스키마 대조이며, 이 Python 실행기로 Swift 화면·실제 websocket을 실행했다는 뜻이 아니다. 실제 계정 연결과 AT-HNA-06/10은 후속이다.
