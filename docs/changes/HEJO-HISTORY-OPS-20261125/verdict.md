# 판정 1회 — HEJO-HISTORY-OPS TASK-01·02 (2026-11-25)

검토 대상: 운영 worktree 브랜치 `hejo-history-ops-20261125`, HEAD C1 `542e3aceb3d0d78c9734ebf11a0ac9e0efc647b5`(부모 `632d090`), 미커밋 C2 후보 6파일. 구현 보고는 `.build/history-ops/impl-report.md`(추적 제외)에 있다. 운영 모드: 교차 모델.

## 직접 확인
- C1: `git log` 결과 `542e3ac` → `632d090`이다. 보고서의 AT-HO-01 비교 로그(`ops-c1-diff.log`, 22개 경로가 원본과 일치하고 지정 3파일은 바이트가 같음)를 확인했다. 운영 쓰기 흔적은 없다.
- C2 후보 diff는 `history_search.clusters`를 CoreFoundation `CFStringGetRangeOfComposedCharactersAtIndex`로 바꾸고 regex import를 없앴다. 인계 9-(2) 그대로다.
- AT-HO-03 실패는 재현된다. 계획 담당이 24개 문자열로 더 넓게 조사한 결과(`.build/history-ops/planner-probe-*`), CoreFoundation 합성 문자 범위는 Swift와 **6종에서 다르다**:
  - CRLF, `\r\r\n\n`
  - 제어문자+결합 부호(`\t́`)
  - 태국어 SpacingMark(`กำ`)
  - Prepend(`؀١`)
  - 일반 글자 사이 ZWJ(`a‍b`)
  
  즉 CoreFoundation은 확장 표시 문자(UAX #29) 분리가 아니다.
- 같은 24개를 macOS 기본 라이브러리 `/usr/lib/libicucore.A.dylib`의 `ubrk_open(UBRK_CHARACTER)`로 나누면 Swift와 **24/24 일치**한다(시스템 Python `-I`, macOS 27.2).
- AT-HO-04b의 설정 오류는 코드 결함이 아니다. 진단 플러그인으로 잡은 최초 예외는 `gate/local.py:88` `socket.bind`의 `OSError: AF_UNIX path too long`이다. pytest 기본 임시 경로가 길어서 생긴 일이다. `--basetemp`를 짧은 `/tmp` 아래로 주자 `gate/tests/test_history_transport.py`가 **13개 모두 통과**했다(새 503 시험 포함, C2 후보 트리).

## 원인 분류
설계 오류(계획 담당). D-02는 "CoreFoundation 합성 문자 범위 = Swift 표시 문자"라고 가정했는데 이 가정이 틀렸다. 구현은 인계서의 중단 조건을 지켜 멈췄다. 시험 임시 경로 길이는 인계서에 없던 환경 조건이다(계획 보완).

## 설계 적합성(4.2)
C1은 범위·금지 사항을 지켰다. C2 후보도 지시된 방식대로 만들었고, 대체 알고리즘을 덧대지 않고 멈췄다. 적합하다.

| 기준 | 판정 |
|---|---|
| AC-01 | 통과(C1) |
| AC-02~04 | 미충족 — 분리 방식 교체 필요 |
| AC-05·06 | 미착수(TASK-02) |

## 결론
미완료. 보완 계획 3판: 분리 함수를 ICU 글자 경계(`libicucore`)로 바꾸고, 시험 문자열 묶음을 넓히고, pytest 임시 경로를 짧게 고정한다. [handoff.md](handoff.md) 3판, [tasks.md](tasks.md) D-03을 따른다.

# 판정 2회 — TASK-01·02 (handoff 3판) (2026-11-25)

검토 대상:
- 운영 브랜치 `hejo-history-ops-20261125`: C1 `542e3ac`, C2 `6f4c4b85a20d708a96aceda05f0230e7dfe1bc35`
- 공개 브랜치 `hejo-history-public-20261125`: `93dfad6`(문) → U `cad31dc2254b3df1325a1530c117e97a92aa7699`(앱), 부모 `570c611`

구현 보고: `.build/history-ops/impl-report.md`(추적 제외)

## 직접 확인
- **C2 코드:** `clusters`는 `/usr/lib/libicucore.A.dylib`의 `ubrk_open(UBRK_CHARACTER)`·`ubrk_next`·`ubrk_close`를 쓰고, 입력은 `utf-16-le` `surrogatepass`다. 오류 상태이거나 반복자가 없으면 `HistoryError('unavailable', 503)`. `available()` = CF와 ICU가 모두 있을 때. `prefix`는 `clusters(limit=)`를 쓴다. `check_requirements`=`("aiohttp","jsonschema")`, `requirements.txt`에 regex 없음. HEAD의 `gate/`에서 regex 참조는 시험 보조 `history_baseline.py`의 문자열뿐이다(AC-02, AT-HO-02).
- **계획 담당이 직접 다시 실행:**
  - C2 트리, Hermes 시험 환경, `--basetemp=/tmp/hho.*`로 `test_grapheme_parity.py`·`test_history_transport.py`·`test_history_queries.py`·`test_history_index.py` → **73 passed**. 조사 묶음 24개, 홀로 선 서로게이트 2개, ICU·CF 각각 부재 시 503 포함(AT-HO-03·04b).
  - 실행 환경 Python `-I -B`, `sys.path` 인자 방식으로 C2와 공개 후보 각각 `check_requirements()` 참, `import gate.server` 성공. `gate.__file__`이 각 후보 아래에 있음(AT-HO-04 가).
- **보고 증거 확인:**
  - 텔레그램 댓글을 포함한 기록 시험 176 passed(`ops-history-telegram.log`, 실행 환경 경로 포함). 계획 담당 환경에서는 `telegram` 모듈 경로가 없어 그 파일만 수집 오류가 났고, 이것은 환경 차이다.
  - 전체 pytest 대조(`ops-normalized-comparison.log`, 짧은 basetemp): `632d090` 50 실패/765 통과, C2 50 실패/838 통과, **실패 집합 동일**. 모두 Google legacy 수락 시험 49개와 `test_delivery_parity` 1개로, 이 작업과 무관한 기존 실패다(AT-HO-04 나).
  - Google 호환 검사 `GOOGLE_COMPAT_OK`. 임시 조립본 `RELEASE` = C2, 조립본 requirements에 regex 없음, 조립본 import 종료 0.
- **공개 줄:**
  - 문 5개 파일이 C2와 바이트가 같다. `gate/__init__.py`는 공개 줄의 디스코드 등록 2줄만 다르다(기대대로).
  - 앱 diff: 섬의 `connectionProblem`에서 `.updateRequired`는 action nil·red, 상태가 바뀌면 끊김·복구 표시를 지운다. 서랍 `warning`은 updateRequired를 우선하고 `GateClient.status`를 읽기만 하며 새 원본이 없다.
  - `app/.build/app-tests` 단독 종료 0, `AT-HO-05 DRAWER PASS`·`ISLAND PASS`(AT-HO-05·06b).
  - `scripts/test.sh`는 기준·후보 같은 1 실패(설정 보호)이고, 빌드·개인값 검사는 종료 0(AT-HO-06).
- 원격·운영 쓰기 없음. 공개 기준 `570c611`은 그대로다(`public-remote-final.log`).

## 사소한 지적(차단 아님)
- `gate/requirements.txt`에 지운 regex를 설명하던 주석 한 줄("Extended grapheme clusters…")이 남았다. 기능 영향은 없다. TASK-04 릴리스 전 정리 대상으로 기록한다.

| 기준 | 판정 |
|---|---|
| AC-01~04 | 통과(TASK-01, 증거 수준 3) |
| AC-05·06 | 통과(TASK-02, 수준 2·1) |
| AC-07 | 미착수 — TASK-03 |

## 설계 적합성(4.2)
- D-03대로 ICU 한 곳에서 분리하고 덧대기 규칙은 없다. 운영판 기능은 그대로다. 앱은 기존 상태 원본만 읽는다.
- 금지 범위(운영 쓰기·설치·원격) 준수. 적합.

## 결론
TASK-01·02 **완료**. 작업 전체는 **부분 완료**다. 사장의 실제 문제(빈 화면)는 서버 적용 TASK-03 전까지 남아 있다. [handoff-task03.md](handoff-task03.md)로 진행한다.

# 판정 3회 — TASK-03 (handoff-task03 1판) (2026-11-25)

검토 대상: 구현 보고 `.build/history-ops/impl-report-task03.md`와 `task03/` 증거. 운영 쓰기는 없었다(보고와 플러그인 수집 모두 변경 없음).

## 직접 확인
- **설치 단위:** C2 `install/hejo-install`의 기존 영수증 경로(900~915행)는 루트 영수증 하나로 `update_code_links` → `upgrade_home_channels` → `admin_support.prepare`를 실행한다. 보고서가 짚은 대로 링크 6개는 루트 1회 실행으로 함께 바뀐다. 인계서 1판의 "홈마다 6회"는 잘못이다.
- **보호 파일:** `upgrade_home_channels`/`reconcile_home_channels`(522~607행)는 config를 읽고, 영수증의 hejo 소유 대상이 `pending`이거나 빠진 경우에만 그 키를 쓴다. 기본 모드의 호환 검사는 금고를 읽고, 관리 상태가 applied면 `admin.json` 지문을 비교한다. 인계서 1판의 "config·금고 열람 금지"는 정식 설치기 실행과 양립할 수 없었다.
- **사전 확인:** 유휴 상태(활성 에이전트 0), round22와 같은 홈·링크·영수증, 기존 capabilities 404를 확인했다(`task03/preflight.json`, `baseline-capabilities.log`). PID 판정을 한 번 고친 과정도 기록돼 있다.

## 원인 분류
설계 오류(계획 담당). 인계서 1판이 설치 단위와 설치기의 보호 파일 동작을 잘못 적었다. 구현은 멈춤 조건을 정확히 지켰다.

## 사용자 결정 D-04(2026-11-25)
정식 설치기의 정상 동작(보호 파일 자동 읽기, hejo 소유 키 조정)을 허가한다. 에이전트는 내용 열람·출력 금지를 유지하고 파일 해시만 전후로 기록한다.

## 설계 적합성(4.2)
멈춤·기록이 적절했다. 적합.

## 결론
미완료(미착수 적용). [handoff-task03.md](handoff-task03.md) 2판: 루트 1회 전환·루트 1회 되돌리기, D-04 허가 범위로 진행한다.

# 판정 4회 — TASK-03 서버 적용 (handoff-task03 2판) (2026-11-25)

검토 대상: `.build/history-ops/impl-report-task03.md`, `task03/` 증거, 실제 서버 상태.

## 직접 확인(계획 담당, 2026-11-25 20:10)
- **운영 문:** `~/.hermes/plugins/hejo` → `/Users/Shared/hejo-releases/6f4c4b85a20d-history-ops/hejo/gate`, 그 릴리스의 `RELEASE` = C2 `6f4c4b85…`. round21 폴더는 그대로 남아 있다(되돌리기 원본).
- **기록 경로:** `curl http://127.0.0.1:47820/v1/history/capabilities`가 `version 1, mode history-v1`을 돌려준다.
- **보호 파일:** `hashes-before-v2.json`과 `hashes-after-v2.json`의 SHA-256 항목을 비교했다. 바뀐 것은 루트 `install-receipt.json` 하나뿐이고, 금고·admin·각 config는 그대로다(D-04 범위 안).
- **절차:** `operation-v2.jsonl` 기준으로 서비스 내림·올림 순서, 설치기 루트 1회 실행(종료 0), 기존 플랫폼 9항목 재연결, 새 ERROR 0, 허브 PID 81252 유지.
- **서버 화면:** 전체 화면 캡처(`task03/planner-screen-verdict4.png`)에서 서버 hejo 0.2.8에 방 목록·대화 카드·알림 2가 보인다(AC-07 서버 부분).

## 새 관측 GAP-HO-02
문을 갱신한 뒤에도, 이미 떠 있던 0.2.8 앱은 빈 화면 그대로였다. 앱을 다시 실행해야 회복됐다. 원인은 소스 흐름에서 확인했다: `GateClient.swift:163`이 404를 받으면 `updateRequired`로 연결 작업을 끝내고 다시 시도하지 않는다. 그래서 **맥북 hejo도 한 번 종료 후 다시 실행해야 한다.** 공개 사용자도 문을 갱신한 뒤 같은 일을 겪는다.

| 기준 | 판정 |
|---|---|
| AC-07 서버 | 통과(증거 수준 3·4: 실제 운영 응답, 서버 화면) |
| AC-07 맥북 | 사장 확인 대기 |

## 설계 적합성(4.2)
- 루트 1회 전환, D-04 범위의 보호 파일 해시 비교, 되돌리기 원본 보존을 지켰다.
- 앱 재실행은 사장 승인("기존 앱만 다시 열기")에 따른 것이고, 앱 교체는 없었다.
- 허브·team-kit·venv 설치·원격 쓰기는 없었다. 적합.

## 결론
TASK-03 서버 적용 **완료**. 작업 전체는 **부분 완료**이며 남은 일은 셋이다.
1. 사장의 맥북 확인(앱을 종료 후 다시 실행)
2. TASK-04 0.2.9: 공개 후보 `cad31dc`, requirements 주석 정리, GAP-HO-02 처리 여부
3. HEJO-DISCORD 03a 기준을 C2로 갱신

# 판정 5회 — TASK-03 권한 보정 (2026-11-25)

배경: 사장이 같은 서버의 다른 Mac 계정에서도 자기 Hermes로 hejo를 쓸 예정이라고 했다. 그런데 새 공용 릴리스 상위 폴더가 0700이어서 다른 계정이 읽을 수 없었다(TASK-03 실행 결함. round21 폴더는 0755).

## 직접 확인
- `/Users/Shared/hejo-releases/6f4c4b85a20d-history-ops`와 그 아래 `hejo`가 `drwxr-xr-x`다.
- `find <릴리스> ! -perm -o+r` 0건, 디렉터리 `! -perm -o+x` 0건이다.
- 플러그인 링크는 그대로이고 capabilities는 200이다. 보고 로그 `task03/perm-fix.log`에 따르면 하위 모드·소유·크기는 전후가 같다.

## 설계 적합성(4.2)
상위 폴더 한 곳만 바꿨다. 링크·영수증·서비스·재시작은 건드리지 않았다. 적합.

## 결론
보정 완료. 다른 계정은 이 릴리스의 `install/hejo-join`으로 연결한다(`/Users/Shared/hejo`는 기록 전송이 없는 예전 사본이다). 이 작업에 남은 것은 사장의 맥북 확인이다(hejo를 종료 후 다시 실행).

# 판정 6회 — 공개 푸시 준비 (2026-11-25)

배경: 사장이 같은 서버의 다른 계정은 GitHub 공개 코드로 설치한다고 정했다. 그런데 공개 main `570c611`의 문은 `regex`가 없으면 켜지지 않는다. 그래서 검증된 공개 후보 `cad31dc`(판정 2회)를 푸시한다. 0.2.9 출시는 하지 않는다.

## 직접 확인
- 구현 worktree `role-workflow/39-06912d2a`의 HEAD는 개발 main과 같은 `57e8f924…`다(빨리감기, 차이는 문서 11개뿐).
- 공개 worktree HEAD는 `cad31dc…`이고 깨끗하다. 원격 `github/main`은 `570c611`이며 `cad31dc`의 조상이다(빨리감기 푸시).
- 플러그인이 수집한 main 작업 폴더의 미커밋 변경(gate/telegram*, 다른 작업 문서)은 이 대화가 시작될 때부터 있던 **다른 작업**의 변경이다. 이 작업의 변경이 아니고 푸시 대상에도 들어가지 않는다.

## 설계 적합성(4.2)
개발 이력과 공개 이력을 합치지 않았다. publicIntegration 대상으로 제시한다. 적합.

## 결론
푸시 준비 완료(사장 화면 승인 대기). 작업 완료 조건은 두 가지다: 원격 포함 확인, 사장의 맥북 확인.
