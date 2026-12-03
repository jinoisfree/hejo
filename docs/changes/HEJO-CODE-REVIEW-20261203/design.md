# 설계와 조사 근거

공개 커밋은 원격 조회와 기존 HEJO-HERMES-FOLLOW 최종 판정으로 확인했다. 기획 폴더의 로컬 main은 텔레그램 처리기를 등록하고 공개판은 디스코드 처리기를 등록한다. 이전 HEJO-TIDY 감사는 더 오래된 공개 커밋이므로 현재 후보는 다시 조사했다. 저장소 내부 정리로 외부 기술 조사는 생략했다.

| 공개 기준 위치 | 판단 | 근거와 구현 경계 |
|---|---|---|
| gate/room_request_service.py:3 및 gate/server.py:8 | 제거 | 각각 asyncio, os 바인딩은 모듈 AST 읽기가 없고 직접 한정 참조·외부 import 검색에서도 소비자를 발견하지 못했다. 배포·동적 참조를 최종 대조한다. |
| install/hejo-install:557 | 대입 제거 | 영수증 복원 분기에서 written을 이후 읽지 않는다. write_config 호출, 실패 시 applied 복귀, 성공 시 removed 기록과 순서는 유지한다. |
| gate/files.py:75 및 gate/journal.py:35 | 통합 후보 | open, fsync, finally close의 AST 본문이 같다. 기존 journal.fsync_directory는 agent_deletion도 사용한다. 기존 책임 위치를 재사용하고 FileStore 호출 계약·대입 대역·import 순환을 점검한다. 모든 호출 횟수·시점·예외 전파 및 닫기 보장이 같을 때만 통합한다. |
| gate/auth.py:46 및 hub/store.py:64 | 유지 | JSON read 본문은 같지만 각각 독립적으로 배포하는 문과 허브에 속한다. |
| app/Sources/MemberState.swift:328,343 | 유지 | 재조회 후 반영 부분은 같지만 sync와 flush는 fetch의 필수 여부, 큐 비우기 조건, 세대 전환 시 반환 경로가 다르다. 일반 정리에서 비동기 경계는 옮기지 않는다. |
| app/Sources/UpdateUserDriver.swift:83 및 gate/command.py:28,40 | 유지 | 이름 검색에서 호출자가 보이지 않아도 Sparkle 위임 및 asyncio 전송 콜백이 소비한다. |
| gate/__init__.py, gate/plugin.yaml, install/hejo-install | 등록·복원 계약 보존 | 플랫폼 register, Discord 등록, factory, 기본 리스너와 보조 전달자, 기존 소유자 설정을 되돌리는 영수증이 소비 경로다. |

선택한 방법은 기존 칸 안에서 호출관계와 실패 동작이 입증된 경로만 정리하는 것이다. 공통 라이브러리를 새로 만들어 문과 허브 저장 함수를 합치는 대안은 독립 배포에 새 의존을 만든다. 다른 정리 후보도 동적 등록·예전 입력·부작용을 확인한 뒤 같은 기준을 적용한다. 제품 결함은 심각도·도달 조건·영향·경로를 보고하고 계약 수정은 별도 판단한다.
