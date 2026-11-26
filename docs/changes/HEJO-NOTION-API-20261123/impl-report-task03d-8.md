# TASK-03D-8 — 상위 범위 후보 운영 적용 완료, 실사용 확인 대기

사용자 승인된 예약6종과 기존4서비스 각1주기 범위를 현재 대화가 직접 실행했다. 기존 검토된 제품8파일을 변경 없이 적용했으며 본 실행 검증은 자체 점검이다. 제품 최종 완료·독립 검증으로 표시하지 않는다.

## 적용 및 복귀

- 예약6종 모두 등록돼 있으나 실행 중 PID가 없고, 다음5분의 calendar 실행이 없음을 확인했다. 원래 정의 해시를 대조한 뒤 예약6종 bootout 각각 종료0. 서비스 정의/설정은 편집하지 않았다.
- 고정 archive validate 및 R6 capture 종료0. MAIL→BRIDGE→ADMIN stop 각각0, airport 단계0, gateway stop0, apply-ready0으로 새 proof 생성.
- 고정 deploy-scope apply 종료0, 제품8파일 적용1회·collectionWrites0. [적용 결과](logs/task03d-8/apply.json). [직접 사후 검증](logs/task03d-8/verification.json)에서8파일의 SHA-256·0644·구문이 수락 manifest after와 일치한다. 관련 source/core 기준과 수집 status도 유지됐다.
- gateway bootstrap0. 처음 starting 관측은 종료1로 기록했으며, 후속 공식 관측은 새 identity·running/idle·9 connected로 종료0이다. 실제 원문 airport 사후 검사0. 내부 등록 직접 관측 unavailable은 성공으로 바꾸지 않았다.
- ADMIN→BRIDGE→MAIL bootstrap 각각0, 예약6종 역순 bootstrap 각각0. [예약 명령 결과](logs/task03d-8/scheduled-commands.json). 예약 중단 약80초, 원래 loaded 정의 복귀 확인. RunAtLoad 작업은 원래 동작대로 재개된다. 실제 고객 메시지를 시험 전송하지 않았다. 업무별 기능 성공까지 증명한 것은 아니다.
- 기존 공식 apps와 사후 apps는 scanned_at 외 동일하다. 기존 연결·자격·선택 scope를 변경하지 않았다. 새 선택을 대신 저장하지 않았다.

제품 패치22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5, R6 adapter cc81737781f5a234e2f33d54612d4ba0792f4b8bca30a1d434997abd9abea954, 고정 deploy-scope910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673 및 manifest c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5를 사용했다. 새 제품 후보를 만들지 않았다. D8 기록 경로를 분리한 기존 service/runtime/관측 runner와 예약 명령 기록을 사용했다.

## 한도·보존·남은 조건

예약6종 및 기존4서비스 정상 중단·복귀 각각1회 사용. 코드 restore0·실패복구주기0·kickstart0. 정상 사후 검사로 자동 복구하지 않았다. 본체·자격·scope·sync·커밋·푸시 변경 없음. Git 추적 변경 없고 HEAD39f954c1bd3a50fd27d4f11a3b03774d0e74aa41이다. 원문/identity·기존 명령은 지정 worktree `.build/task03d-8-local`의 비추적0600에 있다.

도달 증거는 수준3 실제 코드 적용/런타임 복귀다. 제품90/474 및 관측66시험은 동일 후보라 반복하지 않았다. 사용자가 연결 창을 다시 열어 상위 DB 표시를 확인해야 한다. 이후 사용자가 원하는 범위를 명시 선택하고 실제 읽기·미래 하위 발견을 확인해야 AT-HNA-06/10을 충족한다. 다른 사용자 환경 및 공개 배포/Git 반영도 남아 있다. 기존 A 빈 scope를 자동 복구하지 않는다.


## 후속 사용자 확인
사용자 “보이고 설정했고 정상작동중”으로 상위 DB 표시·직접 설정·정상 사용을 확인했다. 위 미실행/미완료는 실행 보고 당시 상태이며 최신 대조는 [사용자 확인](user-confirmation.md)을 따른다. 사후 apps 동일성 증거는 사용자 저장 전 관측이다. 추가 운영 실행은 하지 않았다.
