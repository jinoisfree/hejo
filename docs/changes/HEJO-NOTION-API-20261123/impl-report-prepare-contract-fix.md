# 로컬 공개 준비 계약 보완

기존 starter-public.py의 prepare 분기만 보완했다. 허용 fetch origin 검사를 유지하며 명시 pushurl 및 설정 조회 오류를 거부한다. 준비는 push 전송을 사용하지 않으므로 승인용 pushInsteadOf를 변경하지 않고 유지한다. 실제 publish의 resolved push origin 일치 조건은 그대로다. 제품 변경은 생성기 한 파일, 회귀 시험 한 파일이다.

관련106시험 종료0, 최종 공개 생성기28시험 종료0. 첫 시스템 Python 실행은 pytest 부재로 종료1이었으며 기존 시험 runtime에서 실행했다. 독립 검토자가 책임 분리 및 변경을 읽고 수락했다. 비차단 제안에 따라 성공 fixture에도 base.git 직접 push 금지 단언을 추가했고 최종28시험을 재실행했다. 독립 시험 실행은 아니다.

개발 커밋238ce40624883908be9d0748bd3126045b6f7ca8에 기록했다. 기존 커밋 snapshot 검사 통과. 고정 source 복제본을 ff-only한 뒤 기존 --prepare가 종료0으로 공개 커밋4477cb3681d4049f9726d1a39e2cbd2d39215882를 생성했다. 부모는fe52d5a97739c71fae6ccd1b936a6f73cecd56ae 하나다. 출력401파일은 기존 수락 후보와 동일하며 공개 검사 및 커밋 이력 검사가 통과했다. 생성기 설치 hook은 보존한 고정 source 복제본을 검사한다. 원래 운영 source/공개 checkout을 수정하지 않았다.

hejo 문서 snapshot dbf947359265ebaaf13d04704f45f0f146b687a0은 검증 tree와 공개 단일 부모를 유지한다. 개발 기준 포함과 실제 원격 부모를 재확인했다. 기존 AT-UC-32 실패는 미해결이며 전체 AppKit 통과로 표시하지 않는다. Notion 사용자 정상 사용 및 두 임시 홈 검증을 실제 다른 컴퓨터 실사용으로 확대 해석하지 않는다.

[근거](logs/prepare-contract-fix/result.json). 로컬 배포 준비는 완료했으며 세 대상의 플러그인 승인 푸시가 남았다. 직접 push·차단 설정 변경·서비스 변경은 없다.
