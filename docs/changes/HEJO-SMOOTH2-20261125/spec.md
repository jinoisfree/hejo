# 버벅임 후속 — 개발 main 통합과 남은 지연 — v1

## 칸·원본·쓰기 주체·수명
| 다루는 것 | 칸 | 원본 위치 | 쓰기 주체 | 수명 |
|---|---|---|---|---|
| 개발 main 통합 | 관제 화면과 작업 문서 | 개발 저장소 `main` | 구현 담당 | 영구(이력) |
| 남은 지연의 계측 | 관제 화면 | app/Tests의 기존 계측 하네스, 증거는 작업 공간 `app/.build/` | 구현 담당 | 작업 중 |

상태: 제안. 2026-11-25. 앞선 작업: [HEJO-SMOOTH](../HEJO-SMOOTH-20261124/verdict.md)(완료, 공개 main 반영 `27e0e95fab5de0294ae925c188bb50f5ba361411`).
근간: [ARCHITECTURE](../../ARCHITECTURE.md), [현재 갱신 계약](../../spec/current/hejo-performance.md).

## 사용자 요청(2026-11-25)
HEJO-SMOOTH의 남은 일 네 가지를 모두 진행한다: 개발 main 통합, 처음 보는 방 전환 약 0.35초, 알림 클릭 창 열림 프레임 끊김, 방 재방문 남은 비용.

## 확인한 현황
- [확인] 개발 `main`(현재 `431d0dd…`)에는 지난 성능 개선(`221e840…`), 입력 개선(`404c831…`), 버벅임 해소(`fc756976ff5e52ed7498fcfd8231a37f05fdc59f`)가 없다. 세 변경은 개발 브랜치 `hejo-smooth-20261124`에 이어져 있고, 그 브랜치는 `236b017…`에서 갈라졌다. 그 뒤 `main`은 문서만 바뀌었다(`app/` 변경 없음).
- [확인] **그 브랜치에는 문서 되돌림이 섞여 있다.** `ac212cf…`("docs: preserve public baseline…")가 `README.md`, `docs/ARCHITECTURE.md`, `docs/changes/HEJO-TELEGRAM-20261122/`, `docs/changes/HEJO-SIDEBAR-SELECTION-20261123/`, `docs/changes/HEJO-UI-CLEAN-20261123/verdict.md`를 공개 기준의 옛 내용으로 바꿨다. 예: ARCHITECTURE의 텔레그램 문 설명이 아이메시지로 돌아간다. 그대로 합치면 `main`의 문서가 퇴보한다.
- [확인] 계획 담당 체크아웃(`main`)에는 다른 작업의 미커밋 변경이 있다: `docs/ARCHITECTURE.md`, `docs/changes/HEJO-DISCORD-20261124/impl-report.md`, `docs/changes/HEJO-FOUNDATION-20261114/spec.md`, 스테이징된 `gate/` 파일들. 그리고 들어올 커밋과 경로가 겹치는 미추적 문서 20개가 있다. 그중 17개는 들어올 내용과 같고, `docs/changes/60f149af-…/handoff.md`·`verdict.md`, `docs/spec/current/hejo-performance.md`는 체크아웃 쪽이 더 새 내용이다. Git은 내용이 같아도 미추적 파일이 있으면 빨리감기를 거절한다(임시 저장소로 확인).
- [확인] 다른 작업 #37(디스코드)이 별도 작업 공간에서 진행 중이며 `main`을 자기 브랜치로 합쳐 가며 일한다.
- [확인] 남은 지연(공개 기준 최종 계측, 중앙값): 처음 보는 방 0.356초, 방 재방문 0.064초, 창 전환 프레임 간격 합격 4/5. 원인은 HEJO-SMOOTH verdict 4·5회와 구현 보고에 관측으로만 있고 확정되지 않았다.

## 요구와 수락 기준
| 요구 | 수락 기준 | 시험 |
|---|---|---|
| REQ-S2-01 통합 | AC-01: 개발 `main`이 `hejo-smooth-20261124`의 제품·시험 변경을 모두 포함한다. `app/`의 결과 트리가 `fc75697…`의 `app/`과 같다(`main`이 그 뒤 `app/`을 바꾸지 않았으므로). | `git diff fc75697 <통합 커밋> -- app` 출력 없음 |
| REQ-S2-02 문서 비퇴보 | AC-02: 통합 뒤 `README.md`, `docs/ARCHITECTURE.md`, `docs/changes/HEJO-TELEGRAM-20261122/`, `docs/changes/HEJO-SIDEBAR-SELECTION-20261123/`, `docs/changes/HEJO-UI-CLEAN-20261123/verdict.md`, 그리고 `main`이 그 사이 바꾼 모든 문서가 `main`의 내용과 같다. | `git diff 431d0dd <통합 커밋> -- <해당 경로>` 출력 없음 |
| REQ-S2-03 작업 기록 보존 | AC-03: HEJO-SMOOTH 작업 문서, `tests/acceptance/HEJO-SMOOTH.md`, 현재 명세(HEJO-SMOOTH 절 포함), 지난 성능·입력 작업 문서가 계획 담당 체크아웃의 최신 내용으로 들어간다. | 경로별 내용 비교 |
| REQ-S2-04 다른 작업 보호 | AC-04: 계획 담당 체크아웃의 다른 작업 미커밋·스테이징 변경이 통합 전후로 바이트 단위로 같다. 겹치는 미추적 문서는 들어올 내용과 같음을 확인한 뒤에만 치우고, 다르면 멈춘다. | 전후 해시 비교 |
| REQ-S2-05 회귀 | AC-05: 통합 커밋에서 전체 시험의 실패 집합이 `fc75697…`에서의 실패 집합과 같다. 의미 동결 58단계 일치. | 전체 시험·독립 묶음 |
| REQ-S2-06 남은 지연 원인 | AC-06: 세 항목 각각의 주 스레드 시간을 구간별로 나눠 계측하고, 가장 큰 구간과 그 함수, 줄일 수 있는 방법의 후보와 각 방법이 바꾸는 동작을 보고한다. 제품은 바꾸지 않는다. | 계측 원시 자료 |

제품 지연 개선의 요구와 예산은 AC-06 결과를 본 뒤 정한다. 처음 보는 방은 지금까지 금지한 방법(미리 계산, 나중 계산, 보이는 부분만 계산) 없이는 줄이기 어려울 수 있어, 방법을 사용자와 정해야 한다.

## 범위 밖
공개 저장소 변경과 푸시, 설치 앱 교체, 서버·문·운영 설정, 디스코드 작업의 파일.
