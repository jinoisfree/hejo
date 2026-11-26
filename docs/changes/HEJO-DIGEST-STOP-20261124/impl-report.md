# 구현 인계: 미답변 정기 목록 중단 · TASK-01

## 판단과 기준
[확인] **구현 완료·자체 검증 완료, 최종 검토·푸시 승인 대기.** 인스타그램·네이버 톡톡 미답변 정기 목록 전체를 중단했다. 실제 서비스의 disabled 상태와 미등록, 실행 plist·수집본 부재, 활성 catalog 대상 행 철거를 확인했다. 최종 완료 판정은 검토 담당의 몫이다.

받은 설계는 [handoff](handoff.md)의 TASK-01과 마지막 작업 위치 예외 승인 절, spec/design 3판이다. 공개 기준은 `236b0177468b90d9ea23a1b1190e996db78a0694`, 운영 기준은 `cf79f4527949c88a9b74612872cf4c09a51441db`, 일반 위험·필요 증거 수준 3·연합개발이다. V-01 위치 충돌에 따른 1회차 무변경 보류는 사용자 예외 승인으로 해소됐다. 기능·AC·수락 검사 변경은 없다. 이전 정적 재검증 증거는 배정 worktree의 `.build/digest-stop-revalidation/`에 보존했다.

## 변경과 보존
운영 시간표의 전용 서비스 하나만 disable 후 bootout했다. 미등록 확인 다음에 실행 plist를 제거하고 해당 수집본에도 삭제를 반영했다. 실행 원본 owner/report-catalog.json에서 해당 launch 행 하나를 제거한 뒤 그 파일만 수집했다. 별도 예약 원본이나 제품 우회 경로를 만들지 않았다.

운영 커밋은 전용 plist 수집본 삭제, catalog 대상 행 삭제, 직원 운영 안내·백그라운드 작업 목록·docs/보고-운영.md 갱신의 5개 파일뿐이다. 세 안내에는 중단 날짜·범위·명시적 enable을 포함한 복구 절차를 반영했다. 현행 문서가 실제 owner catalog를 가리키도록 참조를 맞추고, 중지 cron 보존 규칙에서 전용 launchd 철거를 구분했다. 다른 보고 행과 직원 안내의 날짜별 과거 이력은 그대로다. 정확한 운영 파일 목록은 로컬 commit-evidence.json에 있다.

DM 감시·초안·답장·피드·톡톡 브리지·다른 정기 보고·기존 보고 ✅ 갱신 코드는 바꾸지 않았다. 대상 외 관련 서비스 등록·disabled 상태와 plist·관련 코드 46개 해시의 일치를 확인했다. 고객 데이터·보고 이력에 쓰기하는 명령, digest 직접 실행·시험 발송·전체 sync·게이트웨이 재시작·enable·bootstrap·kickstart는 실행하지 않았다. 다른 작업의 미커밋 변경은 보존했다.

## 실제 적용 시각
아래는 2026-11-24 KST 시작 시각이다. 전체 시작/종료 시각·argv·종료 코드는 로컬 commands.json에 있다.

| 단계 | 시각 | 실제 종료 코드·결과 |
|---|---|---|
| disable | 00:40:55.870669 | 0 |
| bootout | 00:40:55.874282 | 0 |
| 제거 전 launchctl print | 00:40:55.877916 | 113, Could not find service 확인 |
| 실행 정의·catalog 철거 종료 | 00:40:55.882474 | 실행 위치·수집본 plist 부재 기록 |
| 운영 파일 commit --only | 00:43:35.153594 | 0, 지정한 5개 파일만 포함 |

착수 직전 대상 5개 경로의 status·unstaged/staged diff가 비었고 전용 plist의 Label·watch.py --digest·직원 홈·catalog가 일치했다. 서비스는 등록·비실행 상태였다. 실행 원본·수집본·Git 복구 내용의 바이트 일치와 원래 Git blob 식별자를 recovery.json에 기록했다. 별도 백업 plist는 만들지 않았다.

## 수락 검사
증거 폴더는 **배정 worktree의 `.build/digest-stop-checks/`**다. 개인정보가 있을 수 있는 OS·inventory 출력은 추적 제외 로컬 로그로만 보존한다.

| 검사 | 관측·판정 | 근거 파일 |
|---|---|---|
| AT-DS-01 | 전 print 0, 후 print 113과 대상 미등록 오류, print-disabled의 disabled 확인. 실행/수집본 철거와 Git 복구 plist 유효성·해시 확인 | before/after-print.log, before/after-disabled.log, recovery.json, removal.json |
| AT-DS-02 | 다른 서비스·보호 파일 불변. 실제 doctor.check_launchd 전후 ok. inventory --check 전후 종료 1·기존 지적 15건 동일, 대상만 목록에서 제외 | before/after.json, before/after-doctor.json, before/after-inventory.log, acceptance-comparison.json |
| AT-DS-03 | disable·bootout 정상 종료와 미등록 확인 뒤 철거. 복구·실패 처리 절차 검토, 운영 장애 주입과 재활성화 없음 | commands.json, unregistered-before-removal.log, 운영 기준 문서 복구 절 |
| AT-DS-04 | catalog는 대상 행만 삭제. 다른 보고 행·과거 이력 유지. 세 안내의 중단·사유·복구 링크 확인. 지정 파일만 커밋 | document-check.json/log, target-diff-check.log, committed-show.log, commit-evidence.json |
| AT-DS-05 | 임시 홈·가짜 명부·label/catalog의 기준/철거 상태 검사. 다른 서비스 미등록은 doctor가, 다른 plist 누락은 inventory가 각각 고장으로 탐지 | check_consumers.py, consumers.log |
| AT-DS-06 | 임시 restore_live의 소스 부재 시 삭제·반복 호출·소스 존재 시 복사 확인. OS 비활성 지속 계약은 로컬 매뉴얼로 확인 | consumers.log, launchctl-manual.log 90~95행, after-disabled.log |

일회성 검사는 원본 함수 AST를 그대로 읽어 실행하며 운영 모듈 초기화의 금고·명부 접근을 피했다. doctor의 owner 표식과 inventory의 vault 확장만 가짜 입력 경계로 대체했다. 검사 중 파일 접근은 임시 HERMES_HOME으로 한정하고 네트워크·하위 프로세스·고객 DB 연결을 차단했다. 운영 doctor도 check_launchd와 그 순수 의존 함수만 격리해 실행했으며 prepare/run은 호출하지 않았다. 실제 inventory 명령은 읽기 전용으로 실행했다.

`check_consumers.py` SHA-256: `a2f414aa4d68cbf52de26dacfa9af5ab69482de656f93d3a822b57985df77f89`. 명령은 Hermes Python의 `check_consumers.py --services <실행 team-kit/lib/hermes_team_services>`, 종료 0이다. 고장 통제 검사로 탐지를 확인했으며 제품 코드 mutation은 하지 않았다. team-kit 코드·tests·fixture는 변경하지 않았다. 스크립트·증거는 검토 종료까지 보존하며 커밋하지 않는다.

## 추가 검사와 실패 처분
- 기존 test_doctor.py·test_report_inventory.py·test_owner_vault_values.py: 임시 HERMES_HOME·가짜 명부에서 **37 passed**, 종료 0. 실제 Hermes Python과 지정 pytest 경로를 사용했다. commands.json·related-pytest.log에 있다. 제품·시험 코드 불변이므로 같은 검사를 반복하지 않았다.
- 운영 `./airport-check`: 변경 전후 각각 종료 0. boundary·document·compartments·조립기 3개 모두 통과, 기준선 변경 없음. before/after-airport.log에 있다. 정상 커밋 훅의 snapshot 검사도 통과했다(commit.log).
- 대상 `git diff --check`와 커밋 `git show --check`: 종료 0. 커밋 tree 변경 경로는 허용 5개와 정확히 같다. 대상 경로의 status·HEAD 대비 diff는 비었다. 기존 다른 변경은 커밋하지 않았다.
- 공개 추적 파일의 scripts/scan_private.py: 가짜 owner 입력과 Hermes Python으로 종료 0. public-private-scan.json/log에 있다. 새 작업 문서의 별도 임시 Git 검사 결과·명령·보고서 해시는 report-validation.json에 기록한다. 공개 검사에 실제 운영 금고 값은 사용하지 않았다.

초기 일회성 검사 실행은 모든 단언 뒤 tempfile 정리의 descriptor-relative open을 격리 장치가 차단해 종료 1이었다. 검사 구간 종료 뒤 정리 장치를 종료하도록 수정하고 Hermes Python으로 재실행해 종료 0을 확인했다. 첫 로그 consumers-attempt1.log를 보존했다.

초기 운영 비교도 종료 1이었다. 로컬 launchctl 출력이 true/false 대신 enabled/disabled여서 검사 파서가 이를 놓쳤다. 실제 disable·bootout은 각각 종료 0이었다. 파서를 두 형식에 맞추고 원래 변경 전 OS 로그에서 disabled 목록을 다시 해석했으며 수락 기준은 유지했다. 운영 중단 명령은 반복하지 않았다. comparison-attempt1.json·disabled-normalization.json·after-check.log·compare-check.log를 보존했다.

## 증거 수준·제한·검토 요청
필요 수준 3에 도달했다. 실제 사용자 launchd 도메인 상태와 실제 소비자 실행 결과가 있다. 임시 환경 회귀는 수준 2로 구분한다. 재로그인·재부팅·다음 정각 장기 관찰, 과거 plist의 운영 bootstrap 실험, 실제 보고 발송과 롤백은 미실행이다. disable이 명시적 enable 전까지 로드를 막고 재부팅 뒤에도 유지된다는 계약은 로컬 launchctl 매뉴얼 90~95행으로 확인했다.

inventory의 기존 지적 15건은 그대로이며 이번 범위에서 숨기거나 수정하지 않았다. 범위 밖 기술 부채 수정과 하위 에이전트 사용은 없다. 검토 담당은 실제 중단 순서·미등록/disabled 로그, 기존 15건 동일성, 다른 서비스/파일 보존, 운영 커밋의 파일 범위와 복구 설명을 직접 확인한다.

## 커밋과 다음 단계
검토 대상은 운영 저장소 main의 **`4bbc16ddba02236fe4645ab7244603c44a78af91`**이다. `git commit --only`로 명시적 5개 경로만 기록했다. 실제 저장소 위치와 origin/main 푸시 후보는 로컬 push-candidate.json에 있다. 공개 배정 worktree는 제품 변경·커밋 없이 검사·증거 공간으로 유지했다.

원격 읽기 확인 시 origin/main은 운영 기준 커밋이었고 대상은 아직 원격에 포함되지 않았다. 로컬 기준과 원격 추적 tip은 대상의 조상이다. 푸시는 실행하지 않았다. 검토 담당이 결과와 최종 판정을 확인한 뒤 실제 운영 저장소·origin·main·위 전체 커밋을 사용자 화면 승인 대상으로 제시한다.
