# 상위 범위 후보8파일 — 최종 추가 검토용

**아직 운영 적용·서비스 제어 승인이 아니다.** 기존 A 연결을 보존하면서 B가 page/DB 상위를 명시 선택하고 새 하위를 찾게 하는 후보를 검토한다. 실제 사용자 연결/읽기 AT-HNA-06/10은 이후 별도 단계다.

실제 변경은 [고정 제품 패치](logs/task03d-1-r1/product.patch)의 __init__ 등록부, app_connect/app_scope/app_setup/connection_checks, contracts, Notion api/operations **8파일·0644**다. 관계 label, 실제 검색/children, 기존 scope/shared/private 집행, 호출 예산/쓰기 후 실패 보존을 포함한다. [전후 해시/manifest](logs/task03d-2/manifest.json), [후보 수락 판정](verdict.md), [준비서](scope-deployment-plan.md)를 함께 검토한다.

후보 수준2 수락90개·회귀474개는 기존 증거다. 이번에는 준비 실행기 가짜 경로20묶음과 설치/host/링크·보관본을 확인했다. 실제 apply/restore·airport-check·실계정·재시작은 실행하지 않았다. 별도 비추적 code archive17파일은 코드만 보관하며 기존 여섯/제목 archive와 이전 증거를 보존한다.

검토 후 제안하는 범위는 **공식 idle/turn lease·겹침 없음 → 식별된 기존 host 서비스만 정지 →8파일 CAS → 기존 서비스 정의로 기동 → 새 runtime/등록·원문 검사·공식 apps 읽기 확인**이다. 현재 host는6개 프로필을 서비스하므로 A의 transport도 잠시 단절된다. 앱 재시작0회, host의 명시적 정지·기동은 정상1주기, 실패 복구 시 추가 최대1주기다. 다른 gateway/TUI/cron importer가 있거나 busy/관측 불가면 중단한다. 기존 서비스의 bootout/bootstrap/kickstart만 제안하며 plist 생성/수정·force·전체 서비스 sweep·hot reload·자동 fallback은 포함하지 않는다.

실패 시 정확한 자기 after stamp만 before로 복구하고 외부 편집은 남긴다. **코드 복구 후에도 baseline 등록을 새 process에서 확인해야 복구 성공**이다. DB/새 scope가 저장되거나 저장 여부가 미확인이면 옛 pages-only 동작으로 자동 복구하지 않고 별도 계획으로 반환한다. A/B 자격·grant·저장값·publication DB는 자동 변경하지 않는다.

제품 패치 SHA-256 `22f552a45aaec55dec66f349e515a17d25205d08bbee4a89157f9fa131cd3ae5`.
실행기 SHA-256 `910024a3e1605c6e172f13db5fdfd3aedd6781f598d1b63d171599fe39953673`.
manifest SHA-256 `c390577976551c70ca3f6d7705b495981bbfe4be07fad840e43a63eb58f502e5`.

수집 미보존7항목의 sync 차단·커밋/푸시·실제 B 입력은 별도다. 과거 여섯 파일/제목 수정과 재시작0회 승인으로 이번 범위를 승인했다고 보지 않는다. 이전 최종 검토/승인 기록은 [원문 보존본](logs/task03d-2/final-review-before.md)에 남겼다. 이번 문서는 계획 담당과 최종 추가 검토자에게 넘길 구체 자료이며 구현자의 독립 판정이 아니다.
