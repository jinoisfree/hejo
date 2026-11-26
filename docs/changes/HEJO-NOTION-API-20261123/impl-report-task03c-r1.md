# TASK-03C-R1 구현·자체 시험 보고

페이지 제목 표시 후보를 격리 사본에 구현했다. 기존 Notion 제목 helper를 재사용하여 실제 `properties` 구조를 읽고, 빈/동일 제목은 기존 옵션 식별자로 구분한다. 실제 setup→app_connect→gate 전달과 취소·선택 범위·A 보존을 검증했다. 연결 흐름 시험 PASS 12, 관련 회귀 67개 통과이며 옛 제목 코드 변이는 종료 1로 검출됐다. 고위험 보완의 증거 수준은 **2**이고, 운영에는 이번 변경을 적용하지 않았다. V-HNA-06/07의 최종 처분과 새 후보의 독립 검토는 검토 담당에게 남긴다.

## 변경본과 원인 처분

원인은 `app_setup.Adapters.scopes`의 Notion 검색 결과 변환이다. 원시 page의 최상위 `title`을 읽어 실제 페이지들이 같은 fallback으로 표시됐다(V-HNA-06). 이전 TASK-02 FakeOpener도 실제 구조와 다른 최상위 title 문자열을 반환해 결함을 가렸다(V-HNA-07). 기존 보고·하네스·증거는 수정하지 않고 새 별도 하네스에서 응답 구조와 제목 단언을 고쳤다.

제품 변경은 `lib/hermes_facility/app_setup.py` 한 파일이다. 기존 `notion/api.py::_title_of`와 그 안의 `_plain`을 그대로 사용하며 helper 자체는 변경하지 않았다. title형 속성의 이름은 하드코딩하지 않는다. 정상 제목은 rich-text 조각을 이어 표시하고, 공백뿐이거나 없는 제목은 `제목 없음`으로 표시한다. 빈 제목 또는 동일 표시 제목에는 기존 옵션 ID 24자를 붙인다. 검색 순서가 달라도 같은 옵션에는 같은 표시가 나온다. 옵션 생성의 기존 id/value를 바꾸거나 label을 저장 범위로 사용하지 않는다.

- [제품 패치](logs/task03c-r1/candidate.patch) SHA-256: `3d9af993854f242ff7dc45b8a1c334bdf8988e04636a0ae1614956c699a87203`.
- app_setup before: `c9e8fc068f37bcd6e1c3ac74570b0c42f75e895d6eeab97b6c780f8c5a4b0ea4`.
- app_setup candidate: `d3acf2ad4031c7a86736204604fd5c86f90bfd03b143d8d012e620e9127bef7f`.
- [전후 해시](logs/task03c-r1/candidate-hashes.json). 기존 제목 helper의 해시는 `0790b5b85190de5ed7d90baa852b7fa822b3d30325268c3d31caa9869d0825c3`으로 유지했다.
- [시험 패치](logs/task03c-r1/tests.patch)는 새 `tests/title_fixtures.py`, `tests/test_notion_scope_labels.py`를 추가한다. SHA-256: `6078a4fad3ff4797f79ab5251db347003d1c0738e8f4fb853279b27281ab5345`.

API 버전·검색 요청/필터·페이지네이션·권한·저장 형식·gate/UI는 바꾸지 않았다. 본문 추가 조회·자동 전체 선택·자격 복사·새 요청 경로를 추가하지 않았다. 실제 gate 응답은 기존처럼 id/label만 전달하고 내부 value는 노출하지 않는다.

## 시험 입력과 대역 경계

[새 fixture](logs/task03c-r1/title_fixtures.py)는 페이지 9개와 비페이지 database 1개다. 일반 `title` 속성, 이름을 바꾼 title형 속성, `Name` 속성, 여러 rich-text 조각, 한글, 빈 배열·누락 속성·공백 제목, 같은 제목의 서로 다른 페이지, fallback과 같은 실제 제목을 포함한다. 모든 페이지의 제목은 `properties.<임의 이름>.type=title` 및 `title` rich-text 배열에 있고 최상위 title 문자열은 없다. 이름과 식별자는 모두 합성값이다.

[개정 연결 하네스](logs/task03c-r1/harness.py)는 과거 TASK-02 구조를 재사용하되 FakeOpener를 이 fixture로 바꿨다. 검색 요청의 filter/body가 그대로인지도 단언한다. B에는 실제 구조의 선택지 9개, 기존 A에는 자기 가짜 페이지 한 개만 반환한다. A/B의 자격 경로를 구분해 B가 A의 자격을 사용하지 않는지 검사했다.

설치 탐색, 외부 HTTP 응답, admin/CLI 프로세스 transport만 대역이다. 실제 setup adapter·제목 helper·app_connect·CLI parser/dispatcher·gate 문서/perform·트랜잭션·registry·범위 집행은 격리 사본의 제품 코드를 실행했다. 단위 시험의 request 대역도 외부 API 경계에만 있다. 제품 성공 콜백을 대역으로 바꾸지 않았다.

깨끗한 환경과 임시 HOME/HERMES_HOME·가짜 명부/자격을 사용했다. 감사 guard가 네트워크·하위 프로세스·fixture 밖 쓰기·운영 데이터 읽기를 차단한다. 허용 읽기는 fixture, 런타임 라이브러리와 import용 core 코드 등이다. 명시 격리 probe는 통과했고 core 버전 조회의 git 시도는 기존처럼 차단된 예상 probe로 분리했다. 예상 밖 거부는 0이다. 실제 소켓 인증 종단 간·AppKit 조작·Notion API·재시작은 검증하지 않았다.

## 실제 명령과 결과

WORKTREE는 호스트가 지정한 구현 worktree다. 실행기에서 비추적 로컬 경로 설정을 읽으며 공개 산출물에는 실제 개인 경로를 기록하지 않았다.

| 명령 | 실제 결과 | 증거 |
|---|---|---|
| `python3 -B logs/task03c-r1/launch.py WORKTREE acceptance` | 종료 0, PASS 12(격리 probe·summary 포함), 오류 0 | [실행](logs/task03c-r1/acceptance-run.json), [stdout](logs/task03c-r1/acceptance-stdout.log), [stderr](logs/task03c-r1/acceptance-stderr.log) |
| `python3 -B logs/task03c-r1/launch.py WORKTREE regressions` | 종료 0, 67 passed, 예상 밖 격리 거부 0 | [실행](logs/task03c-r1/regressions-run.json), [stdout](logs/task03c-r1/regressions-stdout.log), [stderr](logs/task03c-r1/regressions-stderr.log) |
| `python3 -B logs/task03c-r1/launch.py WORKTREE mutation-title` | 의도한 종료 1, title-pipeline 단언 1개가 옛 코드 결함 검출 | [실행](logs/task03c-r1/mutation-title-run.json), [stdout](logs/task03c-r1/mutation-title-stdout.log), [stderr](logs/task03c-r1/mutation-title-stderr.log) |
| `python3 -B logs/task03c-r1/check-evidence.py WORKTREE` | 종료 0, 결과/소스/구문/기존 증거·archive 보존 확인 | [검사 결과](logs/task03c-r1/evidence-check.json) |
| 검사기 내부 임시 경로의 두 패치 dry-run·적용·역복원 | 총 6명령 각각 종료 0, 제품 전후 해시·새 시험 바이트 일치, fixture 제거 | 같은 검사 결과 `patchReplay` |
| worktree `git diff --exit-code`·`git status --porcelain`·`git rev-parse HEAD` | 각각 종료 0, diff/status 출력 없음, HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41` | 같은 검사 결과 `gitChecks` |

관련 pytest 범위는 `test_app_connect.py`, `test_app_scope.py`, `test_app_scope_unicode.py`, `test_app_setup.py`와 새 제목 시험 5개다. 기존 전체 97개 회귀나 발견 목록 전체 시험을 반복한 것은 아니다. 이번 실행의 예상 밖 실패는 없고 mutation-title의 종료 1만 의도한 결함 검출이다.

실제 구조의 옵션 9개가 문자열·고유 label을 가지며 id/value는 기존 계산과 동일했다. 속성 이름 변경·rich-text 조각·한글·빈/동일 제목·비페이지 제외와 검색 순서 독립성을 확인했다. setup 원본 옵션의 id/label이 실제 app_connect 응답 및 gate 공개 응답과 같았다. 선택 전 selected는 빈 배열이고 B grant는 0이었다.

설치 유/무로 명시 입력→staging→재개→취소 및 명시 선택→저장→undo를 실행했다. forged option·기존 grant 없는 change·재확인 없음·미연결/철회된 도구·빈/범위 밖 요청은 거부됐다. B는 선택한 페이지 value만 저장했고 A의 로컬 바이트·명부/공유 A 슬롯·기존 journal과 무관한 공유 슬롯을 보존했다. 취소는 B의 staged 자격·journal·draft만 정리했다. RESTART_REQUIRED는 미실행으로 유지했다.

변이는 새 후보의 Notion 옵션 변환 블록을 옛 최상위 title 코드로 되돌린다. 새 실제 구조 fixture에서 label들이 다시 같은 fallback이 되어 `blank/duplicate titles must remain distinguishable` 단언이 실패했다. 다른 권한·취소 흐름은 통과했으므로 제목 단언이 과거 결함을 검출한다는 근거다. summary ERROR는 단언 수에 중복 산입하지 않았다.

## 보존과 미완료

[보존 전 목록](logs/task03c-r1/preservation-before.json)과 대조해 기존 TASK-02/03A/R1/03B 및 review06 산출물 105개가 그대로다. 각 실행에서 복사한 원본 코드와 import한 core 코드 해시를 확인했고, 운영 여섯 파일은 TASK-03B manifest의 after 해시로 유지됐다. 기존 manifest·패치·코드 archive 13파일은 변경하지 않았다. 운영 app_setup은 아직 before 해시이며 제목 결함이 남아 있다.

변경의 실체는 임시 사본에서 만든 재적용 패치와 새 시험·증거다. 임시 fixture는 각 실행 뒤 제거했다. 운영 쓰기·실계정 요청·비밀 파일 직접 읽기·재시작·sync·커밋·푸시·운영 airport-check·전체 앱 빌드는 실행하지 않았다. Git worktree의 제품 코드도 변경하지 않았다. 판정 문서와 수락 기대값은 수정하지 않았다.

다음 담당은 V-HNA-06/07 후보와 증거를 독립 검토하고, 새 `app_setup.py` delta의 적용 대상·before/after 해시·코드 보관/복구·최신 검사/idle 경계를 별도로 인계해야 한다. 과거 여섯 파일 적용 승인을 새 파일에 재사용하지 않는다. AT-HNA-06 실제 사용자 연결/읽기와 수집·커밋·푸시는 미완료다. 사용자의 취소 보고를 실제 서버 staging 정리 관측으로 바꾸지 않는다.
