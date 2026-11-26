# 공개 snapshot 준비

hejo 문서 snapshot 커밋 `dbf947359265ebaaf13d04704f45f0f146b687a0`를 만들었다. 부모는 공개 원격 `dbc512be27804fa5b0dd36507eabc069b93f1293` 한 개이며 tree는 검증된 `e12cbea12fbe1b7749099784020f70c6dfa9463a`다. 개발 커밋 `89def6a433c3f01c4d107486286d611359e2b8f1` 및 개발 checkout은 보존했다. 원격 최신 부모는 ls-remote 종료0으로 확인했다. 기존 AT-UC-32 실패를 전체 통과로 변경하지 않는다.

생성 공개판은 외부 개발 커밋110d2e02b200288c3d6420fa02ab192fa6f6e82a의 별도 로컬 source 복제본과 공개판 복제본을 준비했다. 실제 수집 코드로 기존 build/findings를 실행한401파일 해시가 검토 후보와 모두 같고 findings0이다. 기존 운영 원본 및 공개 checkout은 변경하지 않았다.

기존 `--prepare` 실행은 종료1 `REFUSED: wrong-origin`이다. 실제 fetch 원격은 허용 대상이나 플러그인의 pushInsteadOf가 직접 푸시를 승인 화면 전용 주소로 변환한다. 기존 publish/prepare 공용 검사가 fetch/push 주소 일치를 요구하여 로컬 준비까지 거부했다. 생성 공개 커밋은 아직 없다. 설정 변경·pushurl 조작·직접 push로 우회하지 않았다.

분류는 공개 준비와 푸시 권한 검사의 계약 결합 문제다. 다음은 기존 생성기의 prepare 전용 검사에서 허용 fetch 원격과 명시 pushurl 변조를 계속 검증하면서 플러그인의 직접 푸시 차단을 보존하는 한정 보완이다. publish의 실제 푸시 거부 조건은 유지한다. 정상 prepare·다른 원격/명시 pushurl 거부·차단 설정 불변·원격 쓰기0 회귀를 추가하고 독립 delta 검토 후 다시 준비한다. 현재 푸시 승인 요청 대상은 확정하지 않았다.

[검증 근거](logs/snapshot-preparation/result.json). 전체 판정은 부분 완료다.
