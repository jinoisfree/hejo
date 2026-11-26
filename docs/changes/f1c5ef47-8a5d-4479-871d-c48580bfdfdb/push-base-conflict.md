# 푸시 기준 이력 충돌

제품 검증·설치 완료와 후보 3b0006179eef606ba3f3bf1de5230e8338f9cea7은 변경 없음.
호스트가 합치라고 지시한 로컬 main은 236b0177468b90d9ea23a1b1190e996db78a0694다. 읽기 검증 결과 후보와 merge-base가 없다(종료 1). 이는 같은 이력에서 기준이 앞선 상황이 아니다.
실제 공개 github/main은 c880e52c15a5ffafb187f04d7236232e40a5af08이며 후보의 조상이다(종료 0). 원격 조회도 종료 0, 공개 worktree 깨끗함. 로그는 공개 작업 공간 app/.build/connection-stuck-evidence/planner-base-conflict.log.
일반 merge는 이 관계를 해결하지 못한다. unrelated-history 병합은 개발 이력을 공개에 포함시키는 별도 의도 결정이며, 승인된 공개판에 이번 수정만 이식하는 방식과 다르다. rebase·force·설정/호스트 상태 변경으로 우회하지 않는다.
권고: 호스트에서 공개 기준을 사용하는 별도 작업/푸시 대상으로 연결해 기존 검증 후보를 승인한다. 호스트 기준 변경 방법과 권한은 미확인이다. 사용자 결정 전 구현 담당에게 잘못된 선행관계의 merge를 지시하지 않는다. 원격 쓰기 없음.

## 사용자 진행 승인 후 해소
현재 실행 플러그인의 shared/artifacts.ts 및 server/worktree.ts에서 publicIntegration 필드를 확인했다. developmentCommit과 publicBase를 함께 지정하면 개발 기준은 개발 worktree에, 공개 기준은 공개 후보에 각각 포함되는지 검사하고 개발 체크아웃·증거를 보존한다. 사용자는 공개 기준으로 진행하는 것을 승인했다. 새 작업 생성·호스트 상태 수정·플러그인 변경 없이 기존 검증 후보의 pushTargets에 이 공식 필드를 지정한다.
개발 HEAD fd49c1de12d3328a956df118bac8ffd3e6e7a6fe와 공개 HEAD 3b0006179eef606ba3f3bf1de5230e8338f9cea7, 두 worktree의 깨끗한 상태·공통 저장소, 개발 main 포함·공개 추적 tip 포함·publicBase 포함·실제 원격 기준 일치를 읽기 검사로 확인했다. public-integration-preflight.log에 보존. 최종 실행은 사용자 화면 승인 뒤 플러그인이 담당한다.
