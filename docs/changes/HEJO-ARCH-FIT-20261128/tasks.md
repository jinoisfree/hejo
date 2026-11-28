# HEJO-ARCH-FIT 작업

| TASK | 담당 | 내용 | REQ | 상태 |
|---|---|---|---|---|
| TASK-01 | 계획 | 개발 체크아웃의 ARCHITECTURE·README·현재 명세를 공개판 기준으로 맞추고 칸 표·2절·4절·5절 6번·6절·7절을 실제에 맞춤 | REQ-HAF-07 | 완료(개발 `main` `40b4d26`, 2026-11-28) |
| TASK-02 | 구현 | 공개 worktree에서 REQ-HAF-01~06 구현·시험, TASK-01 문서와 작업 문서를 공개 커밋에 싣기 | REQ-HAF-01~07 | 인계([handoff.md](handoff.md)) |
| TASK-03 | 계획(검증) | 결과 검토, `verdict.md` | 전부 | 대기 |
| TASK-04 | 계획 | 현재 명세 반영: ARCHITECTURE 허브 행에 "다시 알림", `docs/spec/current/hejo-discord.md`에 FOLLOW·버튼·배치 사본, 허브·회원 상태 현재 명세 신설 여부 결정 | REQ-HAF-02·03 | 대기 |

## 결정 기록

- D-01~D-06: [design.md](design.md) 2절.
- 범위 밖으로 미룸: 개인값 검사의 전체 git 이력 검사와 패턴 보강(3단계 공개 검토), 공개 키트(3단계), 서버 운영판 줄 이식과 0.2.12 배포(별도 작업), GAP-01.
- 조립기 확인: team-kit `config_assembly.py`는 `missing_merge`로 빠진 키만 채운다(`<운영 저장소>/hermes/plugin-store/team-kit/lib/hermes_facility/config_assembly.py:58`). 설치 도우미의 hejo 키를 덮어쓴다는 근거는 찾지 못했다 [확인: 코드 읽기만, 실행 안 함].
