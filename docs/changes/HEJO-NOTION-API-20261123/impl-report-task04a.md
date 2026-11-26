# TASK-04A — 수집·공개 CLI 설치 격리 구현

사용자 ‘진행’으로 [계획](distribution-plan.md)의 외부 저장소 격리 구현·가짜 시험 범위를 승인했다. 현재 대화가 직접 구현했으며 자체 점검·증거 수준2다. 운영 적용/전체 완료/독립 최종 검토를 의미하지 않는다.

## 변경본과 책임

기준 커밋 `cf79f4527949c88a9b74612872cf4c09a51441db`, 격리 브랜치 `notion-distribution-c704553b`. 정확한 로컬 경로는 기존 지정 worktree의 비추적 `.build/task04a-local/paths.json`에 기록했다. 기존 hejo worktree·운영 checkout은 보존했다. [후보7파일 해시](logs/task04a/candidate-hashes.json), [전체 패치](logs/task04a/candidate.patch).

- sync: `--code-plan`으로 명시한 team-kit 코드만 수집한다. 경로/링크·해시·모드·재확인 조건, 비대상 무쓰기, 부분 실패 시 자기 변경 복구를 추가했다. dry-run은 export_core/rmtree 전에 반환한다. commit/split/core-only와 함께 사용할 수 없다. 기존 전체 수집 경로는 유지한다.
- 공개 manifest와 새 commands 템플릿: 사용자 값 없는 CLI 진입 코드를 포함한다. 실제 연결 로직은 기존 connections.main 한 곳이다. 운영 bin 전체 복사나 필터 완화는 없다.
- install_support: 기존 runtime_python 선택 결과로 로컬 launcher를 만들고0755·해시/모드를 관리한다. plugin-store 전용 보호와 bin 실행 파일을 구별한다. 비관리 파일/링크·외부 수정은 거부하고 자기 설치 실패는 복구한다. 사라진 runtime은 자동 다운로드/fallback 없이 실패한다.
- 시험3파일: 수집 보호·manifest·CLI 설치/실행·이전 영수증 업데이트·모드 손실·충돌/복구를 추가했다. 계획 밖 제품 파일 변경은 없다.

## 실제 검증과 한계

| 검증 | 실제 결과 | 증거 |
|---|---|---|
| 관련3시험 파일 | 종료0,130 passed | [시험 기록](logs/task04a/tests.json) 및 stdout/stderr |
| 실제 hejo TeamKit→새 CLI | 종료0, 가짜 홈2·각기 선택된 runtime launcher2로 apps 요청 도달 | [통합](logs/task04a/integration.json) |
| CAS 제거 변이 | 의도한 종료1, hash/mode 단언2개 실패 | [변이](logs/task04a/mutation-cas.json) |
| 기존 파일 보호 제거 변이 | 의도한 종료1, 비관리 파일/링크 단언2개 실패 | [변이](logs/task04a/mutation-clobber.json) |
| 구문·diff·원본 보존 | 종료0,7파일 해시 일치·운영 checkout의 기존6파일 무변경 | [최종 검사](logs/task04a/final-check.json) |

최초 시스템 Python pytest 호출은 pytest 미설치로 종료1이었다. 다음 실행은124통과·2실패였으며 격리 sys.path의 schedule 라이브러리와 선택 Python의 YAML 의존성 누락이었다. 기존 검증용 pytest 경로와 의존성이 있는 runtime을 사용해 교정했다. 이 초기 터미널 실행에는 별도 원문 파일이 없으며 명령 출력에서 확인한 환경 오류로 기록한다. 최종130시험과 변이 원문은 별도 보존했다. 변이는 임시 사본에서만 실행하여 제출 후보를 수정하지 않았다.

통합의 gate 호출자·launcher/subprocess는 실제 코드다. connection module 응답과 명부는 가짜이며 실제 API·자격 제출·다른 컴퓨터 성공을 증명하지 않는다. 후보가 같던 Notion90/474시험과 운영 airport-check는 반복하지 않았다. 수락8조건 중 두 홈 root/runtime 경계·기존 파일 보존을 검증했지만 실제 사용자 자격 분리는 기존 Notion 시험 근거와 별개로 유지한다. 신규 설치 전체 UI·실제 계정 실사용·동시 외부 writer가 있는 운영 한정 수집은 미실행이다.

## 안전 경계와 다음 단계

실제 sync/공개 생성/설치·서비스 제어·실계정·본체 수정·커밋·푸시는0회다. 현재 정상 Notion 연결은 변경하지 않았다. 추가한 worktree 안의 격리 fixture와 작업 문서만 썼다. 작업장 생성에 필요한 Git worktree metadata만 변경했다.

설계 책임은 기존 수집기/공개 설치기에 유지했다. 좁은 수집 모드는 전체 수집과 입력 범위가 다르며 임의 경로 쓰기 수단으로 사용할 수 없다. 코드 교체 직전 재확인은 운영 writer 배출을 대신하는 잠금이 아니므로 실제 수집 인계에서 타 작업 겹침을 다시 판단해야 한다. scope 저장 이후 과거 적용 readiness를 재사용하거나 정상 서비스를 다시 제어하지 않는다.

다음은 현재 대화의 변경본 검토와 운영 수집을 하지 않는 공개 입력 준비 방안 확정이다. 수집 사본13파일과 추가 후보 시험의 실제 반영, 생성 공개판 검사·설치 실사용, 최종 검토 및 Git/플러그인 푸시는 남아 있다.
