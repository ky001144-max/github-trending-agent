# 구현 및 검증 결과 — 2026-10-26

## GitHub 배포 및 첫 원격 실행 완료

- 비공개 저장소: https://github.com/ky001144-max/github-trending-agent
- 배포 커밋: `17e8a2faf27b53b31f6a1a235d3badfa7174122c` (36개 파일).
- [선택용 Issue #1](https://github.com/ky001144-max/github-trending-agent/issues/1) 생성 및 기본값 적용 완료.
- [첫 Collect 실행](https://github.com/ky001144-max/github-trending-agent/actions/runs/40262414619) 성공: Linux에서 의존성 설치, 22개 테스트, 수집/일간 생성, DB·보고서 원격 커밋, 백업 artifact 업로드까지 통과했습니다.
- [실계정 Sheets 실행](https://github.com/ky001144-max/github-trending-agent/actions/runs/40264274233) 성공 (2026-10-26 12:28 KST 시작): `USE_SHEETS=true`, 인증 정보 적용, 수집 0행/거부 0행. 시트 접근·헤더 확인을 통과했습니다. 인증 원문은 열람하지 않았습니다.

## 실데이터 원격 검증 완료 — 2026-10-26

- **실제 행 수집:** [1차 수집](https://github.com/ky001144-max/github-trending-agent/actions/runs/40265731112)에서 시트 23행 수락/거부 0. 저장소 20개, 추천 이력 23건, 일간 보고서 4개(10-14/15/16/23). 다른 날 다른 출처에서 같은 URL이 나온 경우(`rea`, `orca`)와 같은 날 두 출처가 겹친 경우(`ruflo`)가 각각 저장소 하나로 합쳐졌습니다.
- **중복 방지:** [동일 입력 재수집](https://github.com/ky001144-max/github-trending-agent/actions/runs/40265759267) 후 커밋된 DB를 덤프 비교한 결과 내용 차이 0.
- **시트 정리 후 재수집:** 사용자가 중복 주소 3행을 삭제한 뒤 [재수집](https://github.com/ky001144-max/github-trending-agent/actions/runs/40272699821)에서 20행 수락/거부 0. 수집은 추가 전용이므로 DB의 추천 이력 23건과 저장소 20개는 유지됩니다.
- **실제 댓글 선택:** Issue #1의 `/weekly` 댓글 4개, `/monthly` 댓글 2개가 실제 작성자 권한 API 확인을 거쳐 처리되었습니다(processed_events 6건).
- **주간/월간 보고서:** `weekly-2026-10-16`(16개), `weekly-2026-10-23`(5개), [monthly-2026-11-07](https://github.com/ky001144-max/github-trending-agent/blob/main/reports/monthly/monthly-2026-11-07.md)(10월, 20개). 원격 결과가 원격 DB 사본으로 한 로컬 모의 실행과 내용이 같았습니다.
- **비공개 안전장치:** 저장소를 잠시 공개로 바꾼 동안 `run.yml`의 `private == true` 조건 때문에 모든 작업이 건너뛰어지는 것을 확인했습니다. 비공개로 되돌린 뒤 정상 실행됩니다.
- 기존 AI 예약의 Sheets 쓰기와 예정 시각의 schedule 실행은 아직 미검증입니다.

## 운영 방식 변경 — 시트 행 자동 포함

- 챗봇 예약은 주간(금요일 19:00 KST)이고, 사용자가 챗봇에서 번호를 고르면 챗봇이 시트에 고른 항목만 기록합니다. 시트 행이 곧 사용자 선택이므로 `REPORT_ITEMS=all`(기본)에서 기간 안의 시트 행을 주간·월간에 자동 포함하도록 `src/reports.py`를 바꿨습니다. 기존 댓글 선택 방식은 `REPORT_ITEMS=selected`로 유지됩니다.
- 테스트 24개 통과(새 방식 테스트 2개 추가, 기존 선택 테스트는 `selected` 방식으로 유지).
- 원격 DB 사본에 새 코드로 전체 보고서를 재생성한 결과, 기존 원격 보고서 8개와 내용이 같았습니다.

## 완료한 로컬 작업

- JSON/CSV 입력, 필수 필드·날짜·출처 검증, 잘못된 데이터의 해시/사유 격리.
- GitHub URL 정규화, 반복 수집 멱등성, 날짜·출처·설명·분류별 발견 이력 보존.
- 선택적 GitHub repository ID 조회, URL fallback, 이름 변경 추적, 충돌 격리.
- SQLite schema v1 초기화, 외래키 활성화, 백업/버전 검사.
- 번호 고정 일간 보고서, 주간/월간 선택·취소, 선택한 프로젝트만 보고서에 포함.
- 주간 토요일~금요일 집계, 월간 직전 달/첫 토요일 간 주기 설정, KST 기준 날짜 판정.
- 초기 관심 5개를 운영 `data/trending.db`의 `imported_interest`에 저장. 로컬 `data/trending.db`는 배포 당시 사본이며, 실데이터와 선택이 담긴 최신 DB는 원격 저장소에 있습니다.
- Sheets 읽기 전용 어댑터, 인증 오류 메시지에서 비밀값 제외.
- GitHub Issues 댓글 파서, 전용 Issue/저장소/작성 권한 확인, 이벤트 멱등성.
- Actions 공유 실행기와 일간/주간/월간/댓글 워크플로, 단일 쓰기 그룹, push 충돌 시 재적용, 백업 artifact 및 실패 작업 요약.
- 사용자 설정 체크리스트, 실행·복구 설명, 예약 프롬프트 초안.

## 검증

Python 3.12.14 / Windows에서 단위·통합 테스트 **22개 통과**. 다음 사항을 포함합니다.

- 두 AI의 대소문자/접미사 다른 URL 병합, 세 번 반복 입력에도 중복 없음.
- 날짜별 같은 번호의 독립 매핑, 늦은 추천과 취소 후 번호 보존.
- 일간→주간→월간 선택 제한, 취소 전파, 잘못된 번호 묶음의 원자성.
- 주말/월말/연도/윤년 경계, 첫 토요일 및 UTC→KST 변환.
- Sheets read-only 호출 인자, 오류 정보 비노출, 오류 이후 DB·선택 보존(모의 API).
- 저장소 ID 이름 변경(모의 API), 댓글 권한/Issue 검사와 재처리(모의 권한 조회).
- 백업을 다시 열어 데이터 확인, 악성 Markdown 이스케이프, 깨진 파일 격리.

별도 샘플 E2E 실행 성공: **저장소 2개, 추천 이력 3개, 일간 2개→주간 1개→월간 1개**. 결과는 `demo-output/reports/`에 있습니다. 운영 DB에는 샘플을 넣지 않았습니다.

Sheets 의존성 설치 성공: gspread 6.2.1, google-auth 2.62.0. PyYAML 6.0.3으로 5개 워크플로의 YAML 파싱과 트리거/공유 실행기 연결을 확인했습니다. 이는 GitHub 서버의 워크플로 승인이나 실제 실행 검증을 의미하지 않습니다.

## 외부 설정 후 검증할 항목

- 검증 완료: 비공개 저장소 업로드·원격 커밋, 실계정 Sheets 읽기, 실제 추천 행 수집, 동일 입력 중복 방지, 실제 댓글 작성자 권한 API, 주간/월간 수동 생성.
- GitHub repository ID 응답(`RESOLVE_GITHUB`는 아직 `false`).
- ChatGPT 및 Claude 기존 예약에서 Sheets 쓰기 도구 사용 가능 여부.
- 실제 정기 실행(일간 09:30, 금요일 주간, 첫 토요일 월간 — 첫 월간 예정일 2026-11-07), 원격 push 경쟁/재시도, 업로드 artifact로 복구. 정상 push와 artifact 업로드는 검증 완료.
- GitHub Actions 실패 알림 수신 설정.

로컬 폴더는 여전히 Git 저장소가 아닙니다. 이 PC에는 GitHub CLI(`gh`, `ky001144-max` 로그인)가 설치되어 원격 확인·워크플로 실행·Issue 댓글을 처리할 수 있습니다. Git Bash에서 `gh`로 `/weekly` 같은 댓글을 쓸 때는 경로 자동 변환을 막기 위해 `MSYS_NO_PATHCONV=1`이 필요합니다. 기존 AI 예약 프롬프트와 주기는 수정하지 않았습니다.

## 명시적 제한

- README/계획의 외부 운영 검증 항목은 실계정 확인 전까지 완료 처리하지 않습니다.
- WIF 등 키 없는 인증은 미구현이며 서비스 계정 JSON + GitHub Secrets를 사용합니다.
- schema v1 이후 마이그레이션은 실제 스키마 변경 때 추가해야 합니다.
- 선택 번호가 이미 따로 발급된 두 저장소가 나중에 같은 GitHub ID로 확인되면 자동 병합하지 않고 격리합니다.
- Actions 대기 실행이 교체되거나 일정이 지연/누락될 수 있어 실행 확인과 수동 보충이 필요합니다.
- 일반 일간 수집 시각 09:30 KST는 임시값입니다. 기존 AI 예약 완료 시간을 확인한 후 조정해야 합니다.
- 원본 JSON/Sheets는 발견 이력 재구축용이며 번호·선택·이벤트 이력 복구에는 DB 백업이 필요합니다.

## 파일 구성

- `src/`: 수집, 정규화, DB, 보고서, 선택, CLI, 원격 실행기.
- `tests/test_core.py`: 핵심 테스트.
- `.github/workflows/`: 공유 실행기 포함 5개 워크플로.
- `scripts/`: 충돌 재시도, 샘플 E2E, 선택적 YAML 점검.
- `examples/`, `inbox/`, `config/`, `data/`: 입력 예시/운영 입력/관심 분야/운영 DB.
- `requirements.txt`, `pyproject.toml`, `.env.example`, `.gitignore`: 설치와 환경 설정.
- `USER_ACTIONS.md`, `OPERATIONS.md`, `PROMPT_DRAFTS.md`, 본 문서: 인수인계.
- 원래 요구사항·설계·실행 프롬프트는 보존했고 README에 사용 안내를 추가했습니다.
