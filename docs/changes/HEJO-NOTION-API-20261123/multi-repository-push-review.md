# 다중 저장소 승인 준비 보완

기존 공개 통합 계약은 유지하고, 명시 등록된 외부 저장소의 기준을 해당 저장소에서 검증하도록 플러그인을 보완했다. 외부 checkout HEAD와 대상 commit 일치, clean 상태, local destination branch 및 tracking 포함, 실제 remote 포함을 요구한다. 미등록 저장소는 차단한다.

JS 1426+1, Python 142, typecheck 및 격리 e2e 종료 0. 실제 세 후보의 읽기 기준 검사 ok=true. 공식 plugin reload 종료 0, running 확인. 직접 push와 상태 파일 편집은 실행하지 않았다. 플러그인 변경은 로컬 미커밋이다.

공개 hejo 후보는 c880e52c15a5ffafb187f04d7236232e40a5af08, publicBase 6a4e09b60312b579dbb3bb603f96984aaf536205, 개발 HEAD 89def6a433c3f01c4d107486286d611359e2b8f1이다. 이전 snapshot 대상은 이 publicIntegration 대상으로 교체해야 한다. 외부 개발 238ce40624883908be9d0748bd3126045b6f7ca8 및 생성 공개 4477cb3681d4049f9726d1a39e2cbd2d39215882는 유지한다.

전체 Notion 작업은 부분 완료다. 기존 AT-UC-32 실패, 독립 실컴퓨터 실계정 확인의 한계는 유지한다. 정상 연결과 서비스를 변경하지 않았다.
