# 개발 기준 포함 및 공개 tree 준비

두 개발 브랜치를 최신 로컬 개발 main으로 fast-forward했다. 외부 기준은4bbc16ddba02236fe4645ab7244603c44a78af91,hejo 기준은236b0177468b90d9ea23a1b1190e996db78a0694다. 공개 이력을 개발에 merge하지 않았다. 제품20파일과 제외 원본5시험 해시는 그대로다. [기준 포함](logs/base-integration/merge.json).

확정 문서49개와 목록 자체만 지정 hejo 개발 worktree에 exclusive 복사했다. 원격 공개dbc512be27804fa5b0dd36507eabc069b93f1293의 tree를 임시 index에 읽고 이50파일만 추가해 후보 tree를 만들었다. diff-tree의 변경 경로가 정확히50파일과 같아 나머지 공개 blob은 보존됨을 검증했다. 공개 checkout 및 실제 index는 변경하지 않았다. 후보 tree는 커밋이나 푸시 대상이 아니다. [공개 tree](logs/base-integration/public-tree.json).

기준 포함 뒤 외부 관련164시험은 종료0. hejo gate/수락427시험은 종료0(경고1)이다. 첫 시도는 긴 임시 Unix 소켓 경로,시험 의존 yaml 누락,설치 runtime과 저장소 지정 Hermes 소스의 locale 차이로 실패했다. 짧은 임시 경로와 기존 검증용 의존성·문서화된 소스 경로를 사용해 최종 통과했다. 본체나 제품을 고쳐 통과시킨 것이 아니다. 원문은 로컬0600 보존했다. [검사](logs/base-integration/checks.json).

Swift 앱 빌드/서명검사는 통과했으나 개발 기준의 AppKit 전체시험은 검색 선택·알림 읽음 처리 경로에서 장시간 진행되지 않았다. 시험 프로세스217초 시점에 스택을 확보한 뒤 해당 시험만 TERM으로 중단했고 실행기 종료143이다. 설정 metadata·Downloads 목록 보존 guard는 통과했다. 운영 앱/서비스를 중단한 것이 아니다. 단정적인 timeout 또는 성공으로 기록하지 않는다.

실제 공개 원격에는 후속 UI/성능 수정이 있어 개발 기준과 다르다. 이번 Notion 배포에서 이 코드들을 다시 구현하거나 공개 이력을 개발에 병합하지 않는다. 다음 검증은 준비한 실제 공개 tree의 격리 실행과 기존 개발 기준 실패의 관계 확인이다. 그 결과 전까지 전체검증/커밋준비 완료로 선언하지 않는다. merge는 완료했고 stage·commit·push는 아직 실행하지 않았다.
