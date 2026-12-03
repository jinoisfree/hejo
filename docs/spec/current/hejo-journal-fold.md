# 기록장 글 접기와 사장 원본 확인(현재 명세)

- 출처: [HEJO-CLICK-PROOF-20261202](../../changes/HEJO-CLICK-PROOF-20261202/spec.md) REQ-CP-01·02(적용 2026-12-03, 서버 문 줄과 공개 줄)
- 칸: 문(공항 시설) `gate/journal.py` `Journal.message`. 기록장 파일 형식은 바뀌지 않았다.

## 접기 규칙
1. 글 하나의 최신 모습은 첫 `message` 줄에서 시작한다. 같은 글 id의 뒤 줄(`state`·`edit` 등)을 차례로 접는다.
2. `_meta` 밖 필드는 뒤 줄 값이 덮는다(`v`·`type`·`seq` 제외).
3. `_meta`는 **열쇠별로** 합친다. 뒤 줄에 있는 열쇠는 그 값으로 통째로 바뀌고(안쪽은 합치지 않음), 뒤 줄에 없는 열쇠는 남는다. 예: 버튼 답 뒤의 전달 표시 줄(`delivered`)은 수신 직원(`recipients`)·되돌리기(`undo`)를 지우지 않는다.
4. `edit` 줄의 `buttons == []`는 `_meta.buttons`(버튼 연결표)를 지운다.
5. `delete` 줄 뒤나 숨긴 글(지운 글·스레드·방)은 없음이다.
6. 방 요청 흐름의 판정은 합친 모습이 아니라 흐름이 처음 쓴 줄(`first_message`)의 `room_request_v1`로 한다.

## 사장 원본 확인(`owner_message`)
- 방 글은 접은 `_meta.recipients`에 묻는 직원이 있어야 한다. 예외: 같은 `(직원, 방, 스레드, 글 id)`의 인계 전달 문맥 안에서는 방 구성원이면 된다.
- 그래서 방 안 버튼 답도 사장 원본으로 확인된다. team-kit 사장 확인(`hermes_owner_chat`)의 실패 이유 줄은 `hejo_owner_proof_failed reason=…`이다.
