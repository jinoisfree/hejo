# HEJO-REF-PHOTO 작업

| TASK | 내용 | REQ/AC · 시험 | 선행 | 위험도·증거 | 상태 |
|---|---|---|---|---|---|
| TASK-01 | 공개 main 문: `owner_message`에 `files` 추가 + 시험 | REQ-RP-01 · AT-RP-01~04 | 없음 | 고위험 · 2 | 검증 통과(`a05c456`, verdict 1회) |
| TASK-02 | 운영 문 줄에 TASK-01 이식 + 시험(릴리스 폴더·설치·재시작 없음) | REQ-RP-01 · AT-RP-01~04(운영 줄) | TASK-01 | 고위험 · 2 | 검증 통과(`8f6315c`) |
| TASK-03 | team-kit worktree: `hejo_source`·`_image`(사진 고르기 함수 정리) + 시험 + 통합 시험(TASK-02 문 코드) | REQ-RP-02·03 · AT-RP-06~14 | TASK-02 | 고위험 · 2 | 검증 통과(team-kit `6a933f47`, 통합 시험 `f7fdc1a`) |
| TASK-04 | 같은 team-kit worktree: cctv 도구 상자에 `cctv_zoom` 추가(새 모듈·등록·`pack.yaml`·팩 README) + 시험 | REQ-RP-05 · AT-RP-18~26(가짜 홈 부분) | TASK-03(같은 사진 고르기 함수) | 고위험 · 2 | 검증 통과(team-kit `f9404832`, verdict 2회) |
| TASK-05 | 운영 적용: 롤백 기록 → team-kit 실행본 교체 → 문 릴리스 설치 → 재시작 1회 → 확인 → `./sync`·`./airport-check`·커밋 | REQ-RP-04 · AT-RP-15~17·26(운영 덤프)·27·28(적용 전 연습) | TASK-04 + 계획 담당 검토 | 고위험 · 3(AT-RP-17·27은 4, 관측 대기 허용) | 1차 적용 → AT-RP-15 기준 밖 3줄로 롤백(verdict 4회). 보완 2회 후 사용자 재승인 대기 |

## 순서와 이유
- TASK-02는 TASK-01과 같은 변경을 운영 줄로 옮긴다. 두 줄의 `owner_message`가 지금 같다(spec 1절 사실 2).
- TASK-03의 통합 시험(AT-RP-14)은 운영 줄 문 코드(TASK-02)를 쓴다. 서버에 실제로 깔리는 문이기 때문이다.
- TASK-04의 사진 고르기는 TASK-03에서 정리한 함수를 그대로 쓴다.
- TASK-05는 문과 team-kit을 한 번의 재시작으로 함께 적용한다. team-kit은 `files`가 없으면 `media=[]`라서(AC-07) 적용 순서가 어긋나도 지금보다 나빠지지 않는다. TASK-05는 TASK-01~04 결과를 계획 담당이 검토한 뒤 따로 인계한다.

## 병렬 갈래
없음(선행 관계: 각 TASK가 앞 결과를 그대로 쓴다. TASK-03·04는 `cctv/reference.py`를 함께 고친다).

## 다른 작업과의 겹침
- 운영 저장소의 팩 이관 작업(같은 날 계획, 작업 이름은 ops-targets.md): team-kit 등록(`__init__.py`)과 instagram·naver 팩을 옮긴다. 이 작업도 `__init__.py`의 `_register_cctv`에 한 줄을 더한다. 착수·적용 때 바꿀 실행본 파일(`learning.py`, `cctv/reference.py`, `cctv/pack.yaml`, `cctv/README.md`, `__init__.py`)의 sha256이 착수 기록과 다르면 멈추고 보고한다. 두 작업의 실제 적용(재시작)은 겹치지 않게 순서를 잡는다.
- HEJO-JUMP-ONCE(hejo 앱): 파일 겹침 없음.
