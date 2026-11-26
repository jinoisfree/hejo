# 실제 공개 후보 검증 및 개발 커밋

공개 후보 tree `e12cbea12fbe1b7749099784020f70c6dfa9463a`를 격리 디렉터리에 내보내 757 blob을 대조했다. 확정 문서50파일 외 공개 부모의 모든 blob은 보존된다. [tree 근거](logs/public-candidate/tree-check.json).

AppKit 빌드·서명은 통과했다. 전체 시험은 종료1이며 `AT-UC-32 four word-only judgment buttons without image`에서 실패했다. 기존 `--ui-clean-polish` 단독 실행도 같은 실패다. 해당 앱 코드와 시험은 공개 부모와 동일하며 이번 Notion 변경으로 추가된 코드는 아니다. 원인 자체는 미확정이며 전체 AppKit 통과로 승격하지 않는다.

검색 시험은 전체 시험에서 도달하지 못했다. 기존 `--task26-capture` 진입점을 별도 실행해 종료0, `AT-HF-77/78/79 WORKSPACE PASS`, `APP_TEST_OK`를 확인했다. 개발 기준에서 관측한 검색 장시간 실행은 공개 후보의 이 시험에서 재현되지 않았다. 특정 후속 수정이 원인이라고 단정하지 않는다. [코드 비교](logs/public-candidate/ui-source-comparison.json), [실행 결과와 로컬 원문 해시](logs/public-candidate/results.json).

외부 제품20파일은 독립 검토·기준 포함 후164시험과 기존 pre-commit snapshot 검사를 통과해 개발 커밋했다. hejo는 코드 변경 없이 확정 문서50파일만 개발 커밋했다. 제외 시험5원본과 private 실행 증거를 로컬 보존했다. 기존 공개 UI 실패는 범위 밖 잔여로 기록하며 시험을 완화하거나 UI 코드를 수정하지 않았다.

설계 적합성은 기존 수집·설치 책임 및 개발/공개 snapshot 분리를 유지하는 범위에서 수락한다. 전체 배포는 부분 완료다. 공개 snapshot 커밋·생성 공개판 반영/기존 검사 연결·최종 원격 부모 확인·사용자 플러그인 푸시 승인이 남았다. 개발 커밋을 푸시 대상으로 혼동하지 않는다. 정상 운영·서비스·자격·공개 checkout과 원격은 변경하지 않았다.
