# TASK-03D-2-R2 — 등록 관측 설계 제안 인계

**배정된 설계 제안을 작성했다. 현 공개 계약만으로는 전체 관측을 구현할 수 없다는 구체 경계를 반환한다.** [제안서](registration-observation-proposal.md)는 기존 진단 칸의 책임·인증·최소 반환·identity·수명·unknown/실패/복구·조건부 변경 파일과 독립 시험 oracle를 명시한다. 설계 채택/사전 검토는 계획 담당의 판단이며 운영 인계 차단을 해제하지 않았다.

## 받은 범위·현재 상태

[handoff](handoff.md)의 최신 TASK-03D-2-R2와 [verdict](verdict.md)의 V-HNA-D2-01을 따른다. 기존 R1 조사·unknown 종료 계약은 수락된 입력이다. 지정 구현 worktree/브랜치와 HEAD `39f954c1bd3a50fd27d4f11a3b03774d0e74aa41`을 유지했다. 호스트 상태 파일은 읽기만 했으며 active·planConflict/planIssue 없음이었고 직접 수정하지 않았다. 제품/운영 구현 권한이 없는 제안 단계다.

구현자 판단은 **제안 작성 완료·제품 구현 보류**다. 기존 진단 책임 안에 자료 해석을 두는 것은 가능하지만 다음 세 공개 계약이 부족하다.

1. 같은 host/scope에서 현재 선택된 handler/schema와 실제 execution middleware/terminal callback을 함께 읽는 원자적 snapshot.
2. gateway와 profile별 plugin child/proxy 및 실제 selected generation·wrapper·budget/terminal의 결합을 host가 입증하는 계약.
3. 현재 금지된 고객/직원 메시지·실계정 요청 없이 기존 인증을 유지하며 같은 live host 안의 진단을 호출하는 입구.

이 부족분을 private registry import·모듈 성공 플래그·임시 RPC·본체 수정·새 영구 장부로 구현하지 않았다. 공식 지원 계약을 확보하기 전 현 상태 유지/운영 보류를 권고했다. 현 API의 이름/버전/지원 기능을 지어내지 않았고 새 성공 기준을 채택하지 않았다.

## 새로 확인한 근거와 제안의 의미

[계약 감사](logs/task03d-2-r2/contract-audit.json)는18개 소스 파일의 해시·행 번호/발췌, PluginContext 클래스에 선언된 공개 메서드38개의 이름을 보관한다. 기존 공식 경로를 다시 검색한 것이 아니라 등록 handle·실제 소비자·격리·인증의 새 경계 대조다. 감사 스크립트는 제품 모듈을 import하거나 live 질의하지 않는다.

- PluginRegistration/RemoteRegistration.active는 dispose 여부만 읽는다. 실제 selected entry/예상 handler·schema가 현재 남아 있는지는 증명하지 못한다. 이전 handle이 active인 채 다른 generation으로 바뀌는 정적 반례를 코드로 설명했다. 실제 실행한 반례 시험이라고 표시하지 않았다.
- ctx.dispatch_tool은 registry의 handler dispatch 경로다. 이 결과만으로 host execution middleware/preflight/terminal 연결을 입증하지 못한다. 실제 Notion 호출이나 별도 probe action을 우회안으로 삼지 않았다.
- host 격리 모드는 실제 공개 계약에 존재한다. 진단 코드의 os.getpid가 gateway PID라는 가정은 지원되지 않는다. 운영의 실제 isolation 설정은 읽지 않았고 in_process/host 어느 쪽이라고 단정하지 않았다.
- 실제 진단 호출자는 DELEGATION __init__.py의 diagnosis.register(register_tool)이며 등록 함수만 전달한다. 공유 진단에 live PluginContext가 이미 주입돼 있다는 가정도 배제했고 필요한 호출자 파일을 제안서에 추가했다.
- 기존 diagnosis.authorize는 사장/doctor 세션·현재 Slack 메시지 또는 검증된 capability/조직 검토 권한을 요구한다. 설정·비밀/capability·사용자 자료를 실제로 열지 않았으며 환경변수 위조/새 권한을 제안하지 않았다.
- pack/grant wrapper가 tool 등록을 거부하거나 실제 handler를 감싼다. 정상 wrapper를 무시한 단순 함수 identity 비교는 거짓 실패가 될 수 있다. ToolNotes는 도구 등록을 defer하지 않고 전달하는 현재 코드도 확인했다.

제안된 descriptor 필드와 상태명은 현재 API가 아니다. 진단 자체의 미등록/오류·truncated 출력·outer ok만으로 성공 처리하는 결함, 다른 home/구 프로세스·same schema/wrong handler·noop budget·terminal 누락의 거짓 통과를 별도로 다룬다. 기대값은 후보 반환이 아닌 literal 계약과 실제 host harness의 ground truth로 정하는 시험 계획이다. 모든 새 시나리오와 변이는 **명세 제안·미실행**이다.

## 더한 것·보존한 것

추가 파일은 registration-observation-proposal.md, 이 보고, logs/task03d-2-r2/의 읽기 감사/보존·문서 검사 증거다. 기존 spec/design/수락 명세/handoff/tasks/verdict·scope-deployment-plan/final-review·제품 후보/manifest/archive·실행기/기존 시험은 수정하지 않았다. 기존 판정 예시 함수와 해당 시험은 역사 증거로 남기고, 향후 관측 계약 채택 후 새 버전에서 제거/대체할 필요와 호출 시험명을 제안서에 특정했다. 이 단계에서 실제로 제거한 코드는 없다.

제품 패치 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`, 실행기 `910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673`, manifest `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`는 유지한다. 새 제품/본체/임시 RPC 구현·운영 적용/복구·서비스 제어·readiness·실계정·비밀 조회·재시작·sync·커밋·푸시는 없다.

## 검증과 인계

실제 명령·종료 코드는 [계약 감사 실행](logs/task03d-2-r2/contract-audit-run.json), [최종 증거 감사](logs/task03d-2-r2/evidence-check.json), [문서 검사](logs/task03d-2-r2/document-check.json)에 기록한다. 이전 identity 관측과 공식 경로 부재 결론은 R1 증거를 재사용했고 반복 호출하지 않았다. 제품90/474·실행기20개·이전 변이 시험과 archive prepare는 실행하지 않았다. 제품 코드가 없는 설계 제안에 새 mutation 시험을 실행하지 않았으며 독립 oracle를 설계에만 제시했다.

근거 수준은 현재 소스의 공개 계약/소비자 읽기 대조다. 새로운 수준2 동작 시험이나 수준3 live 등록 성공으로 승격하지 않는다. 기존 수락 증거는 보존했다. 본 대화의 자체 조사를 최종 독립 검토라고 표시하지 않는다.

계획 담당은 제안서의 불가능 경계와 대안·필요 공개 계약을 검토하고 설계 채택/사전 검토를 결정한다. 새 진단 구현이 필요해도 기존8파일/재시작 범위 승인으로 소급할 수 없다. V-HNA-D2-01, 실제 등록·연결·AT-HNA-06/10·최종 추가 검토/운영 승인·Git 반영은 미완료로 유지한다. 자동으로 다음 구현/운영 단계에 들어가지 않는다.
