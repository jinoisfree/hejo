# 독립 권고 후속 — 시험 보존과 일반 connect 경계

[권고 처분](independent-review-disposition.md)을 따른다. 제품 후보와 운영 원본은 변경하지 않는다. 기존 지정 worktree의 임시 사본에서만 다음을 수행한다.

1. R2: TASK-02가 변경한 test_hejo_session_proof의 damage 분기에서 background는 _pre_owner 거짓, DB 손상 네 경우는 참으로 명시하고 영속 증명·학습 거부를 유지한다. 기존 패치를 덮어쓰지 말고 두 패치 뒤 적용할 시험 전용 patches/review-tests.patch를 만든다. 제품 9개 파일 해시는 그대로여야 한다. 관련 session proof 및 owner provenance 시험만 실행한다.
2. R3: TASK-03 설정 하네스를 확장해 실제 관제 connected 앱 행동이 settings 또는 resume로 가는지 확인하고, change 없는 일반 app_connect.run(connect)도 별도 실행한다. 미설치/설치 대조군과 두 가짜 프로필을 사용한다. 유효한 기존 범위, 빈 범위, API 선택지에 없는 기존 범위, 자격 확인 실패를 검사한다. 설정의 명시적 선택 제출은 하지 않는다. 정상 기존 토큰 재사용·범위/grant 불변, 빈 범위 자동 선택 없음, 목록 불일치/자격 실패의 명시 오류와 기존 저장값 보존을 assert한다. 반환 상태·commit 여부·journal 및 config 변경 유무를 각각 관측한다. 기존 허용된 연결 트랜잭션과 범위 초기화를 혼동하지 않으며, 토큰/범위 변경이나 불명확한 자동 재연결이 생기면 제품을 고치지 말고 실패 로그와 호출 경로를 보고한다.
3. diagnosis의 비hejo 경로와 app_receipts.begin 원문 입력 소비자를 읽기 검토해 이번 패치 영향 여부를 기록한다. 새로운 제품 범위를 추가하지 않는다. 위험이 확인되면 구체 반례와 최소 보완안을 보고한다.
4. logs/review-followup/과 impl-report-review-followup.md에 실제 명령/종료 코드·시험 diff·원본/후보 해시·관측을 기록한다. 과거 증거는 보존하고 같은 41/226/전체 턴 시험을 이유 없이 반복하지 않는다. 신규 제품 수정·운영 적용·재시작·sync·커밋·푸시 금지.

기획이 이 시험 한정 diff와 결과를 검토한 뒤 독립 검토자에게 처분을 전달한다. 제품 해시가 유지되면 기존 코드 리뷰를 재사용하고, 제품 변경이 필요하면 변경 범위 재검토를 받는다. 17번 종료 전 통합 릴리즈는 시작하지 않는다.
