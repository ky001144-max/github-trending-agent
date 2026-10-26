# 설치 및 운영

## 설치

Python 3.11 이상에서 저장소 루트를 작업 폴더로 사용합니다. 로컬 수집/보고/테스트는 추가 패키지가 필요 없습니다. Sheets 연결 시에만 다음 의존성을 설치합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

이후 `python` 대신 `.\.venv\Scripts\python.exe`를 사용할 수 있습니다. 현재 PC의 기본 Python 실행 별칭 문제와 대체 실행 경로는 README를 참조하세요. `.env.example`은 변수 설명용이며 자동 로딩하지 않습니다.

## 입력과 수집

`examples/`의 스키마에 맞는 UTF-8 JSON 배열 또는 헤더를 가진 CSV를 `inbox/chatgpt/`, `inbox/claude/`에 둡니다. 파일 이름은 자유이며 폴더명과 source가 일치해야 합니다. 날짜는 KST `YYYY-MM-DD`입니다. 필수 6개 필드는 모두 비어 있지 않은 문자열이어야 합니다.

```powershell
python -m src.cli collect
python -m src.cli collect --sheets
python -m src.cli collect --sheets --github
```

`--sheets`는 환경변수의 인증 정보를 사용하고 로컬 inbox도 함께 읽습니다. `--github`는 저장소 ID/이름 변경 확인을 위한 선택 기능입니다. API 실패 시 URL 기준으로 처리합니다. Actions의 수집은 DB만 갱신하고 일간 보고서 파일은 만들지 않습니다(챗봇 선택이 주 1회라 주간과 겹침). 기존 주간/월간 보고서는 수집 후 자동으로 다시 정리됩니다. 아래 일간 명령은 로컬에서 `selected` 방식을 쓸 때만 필요합니다.

잘못된 행은 건너뛰고 `quarantine`에 원본의 해시와 사유만 기록합니다. 원문은 저장하지 않으며 원래 inbox/Sheets에서 수정합니다. URL 형식 검증은 저장소의 실재/공개 여부 확인을 뜻하지 않습니다. ID 조회를 켜도 실패한 항목은 URL로 처리되므로 실제 URL 확인은 원본 조사 작업의 책임입니다.

## 선택과 보고서

```powershell
python -m src.cli report daily --date 2026-10-26
python -m src.cli select weekly --report daily-2026-10-26 --numbers 1,3
python -m src.cli report weekly --date 2026-10-30
python -m src.cli select monthly --report weekly-2026-10-30 --numbers 1
python -m src.cli report monthly --date 2026-11-07
python -m src.cli select weekly --report daily-2026-10-26 --numbers 3 --cancel
```

위 번호는 예시입니다. 실제 보고서에 있는 번호를 사용합니다. 선택은 묶음 전체를 검증한 후 저장하며, 중복 선택은 한 번만 남습니다. 취소 후 보고서를 다시 생성해야 결과가 반영됩니다. 로컬 CLI는 하위 보고서를 자동 재생성하지 않으므로 주간→월간 순서로 재실행합니다. Actions는 기존 보고서를 이 순서로 갱신합니다.

번호는 영구 매핑입니다. 새 항목은 끝에 붙고 취소된 항목의 번호를 다른 프로젝트에 재사용하지 않아 중간 번호가 비어 있을 수 있습니다. 원본 주간 항목이 비활성화되면 월간에서도 제외되며, 나중에 같은 주간 항목을 다시 활성화하면 기존 월간 선택은 유지됩니다. 이 동작을 원하지 않으면 월간 선택도 별도로 취소합니다.

주간/월간에 넣을 항목은 환경변수/Actions Variable `REPORT_ITEMS`로 정합니다.

- `all` (기본): 시트·inbox의 모든 행을 사용자가 이미 고른 항목으로 보고, `collected_at`이 기간 안에 있으면 주간·월간에 자동 포함합니다. `/weekly`, `/monthly` 선택도 함께 반영되지만, 자동 포함된 항목은 `--cancel`로 빠지지 않습니다. 빼려면 원본 행을 정리하는 대신 `selected` 방식을 사용해야 합니다(수집은 추가 전용이라 시트에서 지워도 DB 이력은 남습니다).
- `selected`: 위 명령으로 고른 항목만 포함합니다(초기 설계 방식).

보고서는 분야별로 묶어 표시합니다. 분야 목록과 순서는 [config/categories.json](config/categories.json)의 `categories`이며, 챗봇이 자유롭게 쓴 `category` 문구는 `keywords`로 가장 가까운 분야에 자동 분류하고 맞지 않으면 `기타`로 둡니다. 원래 문구는 각 항목 줄에 그대로 표시됩니다. 분류가 틀리면 그 파일의 키워드를 고친 뒤 아무 워크플로나 실행하면 기존 보고서까지 다시 정리됩니다. 항목 번호는 분야와 무관한 영구 번호라 분야 안에서 순서가 띄엄띄엄일 수 있습니다.

보고서는 `reports/{weekly,monthly}/`에 저장합니다(`reports/daily/`는 로컬 CLI 사용 시에만 생김). 주간은 토요일~금요일, 월간 기본은 직전 달입니다. 선택을 언제 클릭했는지가 아니라 **원본 보고서 종료일**로 기간을 판정합니다. 범위를 벗어난 항목은 들어가지 않습니다.

월간의 환경변수/Actions Variable `MONTHLY_PERIOD`:

- `calendar` (기본): 직전 달 1일~말일.
- `cycle`: 이전 달 첫 토요일~이번 첫 토요일 전날.

이미 생성된 보고서는 DB에 저장된 기간을 유지합니다. 설정 변경은 새 월간 보고서에 적용됩니다. 주간은 금요일, 월간은 첫 토요일 날짜만 허용하며 과거 날짜로 재실행할 수 있습니다. 기존 보고서는 선택 변경에 따라 갱신되는 자료입니다. 과거 고정본은 Git 이력에서 확인합니다.

## GitHub Issues

지정한 Issue에서 저장소 write/maintain/admin 권한을 가진 작성자의 새 댓글만 처리합니다. PR 댓글, 다른 Issue, 잘못된 명령, 권한 없는 작성자는 반영하지 않습니다. 댓글 본문을 셸에 전달하지 않습니다.

```text
/monthly weekly-2026-10-30 1
```

시트 행은 자동으로 주간·월간에 들어가므로 댓글은 보통 필요 없습니다. 새 일간 보고서가 만들어지지 않으므로 `/weekly daily-...` 명령은 2026-10-26 이전에 생성된 일간 보고서에만 사용할 수 있습니다.

실패 이유는 Actions 로그와 작업 요약에 나옵니다. 자동 답글은 보내지 않습니다. 동일 댓글 이벤트 재실행은 재적용하지 않습니다. 명령을 수정하려면 기존 댓글을 편집하지 말고 새 댓글을 작성하세요.

## 원격 실행과 상태 보존

`main`의 소스·inbox·수집 워크플로 변경 시에도 Collect가 실행됩니다. 보고서/DB만 변경되는 봇 커밋은 이 트리거에 포함되지 않습니다. 이 배포의 선택 Issue 기본값은 `1`이며, 다른 저장소로 옮길 때는 `SELECTION_ISSUE_NUMBER` 변수를 해당 Issue 번호로 지정하세요. Sheets와 GitHub ID 조회는 변수 미설정 시 꺼져 있습니다.

UTC cron을 명시해 매일 수집 00:30 UTC=09:30 KST, 금요일 10:00 UTC=19:00 KST, 토요일 10:00 UTC=19:00 KST로 설정했습니다. 월간은 실행 코드에서 KST 첫 토요일인지 검사합니다. Actions 기본 UTC와 실행 지연 가능성은 [공식 이벤트 문서](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)를 참조했습니다.

모든 작업은 같은 concurrency 그룹을 사용합니다. DB와 보고서를 비공개 저장소 기본 브랜치에 함께 커밋합니다. push 경쟁이 생기면 일회용 Actions 체크아웃을 최신 원격 상태로 되돌리고 작업 전체를 최대 3회 재적용합니다. SQLite 바이너리를 병합하지 않습니다. 재시도 전 상태와 실행 전 백업, 최종 상태는 30일 보존 artifact로 업로드합니다. 이 artifact와 Git 저장소에는 비공개 추천 내용이 포함됩니다.

GitHub concurrency는 여러 대기 실행을 모두 보존하는 큐가 아닙니다. 짧은 시간에 많은 댓글을 보내면 대기 실행이 취소될 수 있습니다. 한 댓글에 여러 번호를 넣고 완료를 확인하세요. 누락된 댓글은 해당 실행 재실행 또는 새 댓글로 처리합니다. 일정 지연/누락은 Actions에서 해당 날짜를 지정하여 보충합니다. [공식 concurrency 설명](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#concurrency)을 참조하세요.

## 백업과 복구

```powershell
python -m src.cli backup --output backups/manual.db
```

1. 문제가 생기면 자동 실행을 일시 중지하고 최신 artifact와 `data/trending.db`를 보관합니다.
2. Sheets 권한/헤더 문제는 설정을 고친 뒤 Collect를 다시 실행합니다. 기존 데이터와 선택은 유지됩니다.
3. 잘못된 번호는 올바른 보고서를 확인한 후 새 선택/취소 명령으로 정정합니다.
4. DB 손상은 실행이 없는 상태에서 검증된 artifact의 DB 또는 이전 Git 커밋의 DB를 복원하고 관련 보고서를 함께 재생성합니다.
5. push가 3회 실패하면 artifact를 먼저 확보하고 브랜치 정책/권한을 수정한 다음 실패한 작업을 재실행합니다. 원격에 저장되지 않은 결과를 완료로 취급하지 않습니다.
6. 원본만으로 DB를 재구축하면 추천은 되살릴 수 있지만 번호/선택/댓글 처리 이력은 원본에 없습니다. 이 정보는 반드시 DB 백업에서 복구합니다.

현재 schema version은 1이며 신규 DB를 자동 초기화합니다. 다른 버전은 거부합니다. 향후 스키마 변경 시 버전별 마이그레이션을 추가해야 합니다. rename 확인 전에 두 URL이 이미 별도 ID로 번호를 받은 경우 자동 병합 대신 격리하여 잘못된 선택 연결을 방지합니다.

Sheets 인증은 [gspread 공식 API](https://docs.gspread.org/en/latest/api/auth.html)의 서비스 계정 방식과 [Google Sheets 읽기 전용 scope](https://developers.google.com/workspace/sheets/api/scopes)를 사용합니다. 의존성은 호환 범위 지정이며 정밀한 버전 고정/키 없는 인증/외부 DB 전환은 추후 운영 강화 항목입니다.
