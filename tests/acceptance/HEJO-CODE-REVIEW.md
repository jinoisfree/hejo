# 공개판 코드 정리 수락 절차

| 기준 | 입력과 확인 방법 | 합격 결과 |
|---|---|---|
| REQ-CR-01.AC-01 | 고정된 공개 커밋에서 git ls-tree -rz --name-only로 app, gate, hub, install, scripts, tests, schemas, config, githooks를 열거하고 리뷰 기록과 비교 | 487개 추적 경로를 칸별로 대조하고 소스·시험·자원·계약의 처리 근거와 발견 사항을 남긴다. 삭제 후보마다 선언 밖 호출, 동적 등록·배포·시험 소비 여부가 설명된다. |
| REQ-CR-02.AC-01 | 기준과 후보의 diff 및 동일한 임시 홈 조건의 영향 시험을 비교 | 불용 대입과 import가 제거되고 실제 쓰기·오류 처리는 보존된다. 디렉터리 동기화 통합 시 임시 디렉터리에서 성공과 fsync 예외를 시험하고 fd 닫기와 오류 전파를 확인한다. 기존 호출 지점의 순서와 시험 대역을 대조한다. |
| REQ-CR-03.AC-01 | 임시 기본·보조 프로필로 tests/acceptance/test_install.py 및 정식 gateway_delivery 경로 실행 | 플러그인 등록과 보조 전달자, 반복 설치, 기존 소유자 값 보존, 구성 쓰기 실패·제거·롤백 사례가 통과한다. |
| REQ-CR-02.AC-02 | 후보에서 bash scripts/test.sh, HEJO_SKIP_GOOGLE_SECRET=1 bash app/scripts/build.sh, python3 scripts/scan_private.py 및 git diff --check 실행 | 각 명령 종료 0. 설치·전송은 시험 대역만 사용한다. 환경 실패가 있으면 기준판과 대조하고 미검증 항목과 사유를 보고한다. |
