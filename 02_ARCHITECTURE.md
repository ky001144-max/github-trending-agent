# 02. 설계 및 연동 명세

## 1. 아키텍처
```
ChatGPT 기존 예약 ──[검증된 Sheets append 또는 JSON export]──┐
                                                          ├── Google Sheets / Raw_Data ── Python Collector
Claude Cowork 기존 예약 ──[검증된 Sheets append 또는 JSON export]┘                                │
                                                 URL 정규화, GitHub ID 확인
                                                                │
                                                       SQLite (persistent)
                                                                │
                     daily.md ← report generator → weekly.md → monthly.md
                                                                │
                                        GitHub Issues 명령 / 선택 기록
```

**연동 확인이 가장 큰 게이트:** Claude Cowork의 커넥터가 일반 대화와 Scheduled 작업에서 모두 Google Sheets 행 추가를 지원하는지 확인. ChatGPT 예약도 별도로 확인. 기본 예약 완료 이메일이 **전체 보고서 원문을 포함한다는 가정은 하지 말 것**. 지원 안 하면 명시적 수집 경로 변경 및 사용자 승인 필요.

## 2. Google Sheets 원본 스키마
- 파일: `AI_GitHub_Trending_Database`
- 탭: `Raw_Data`
- 컬럼(A~F): `collected_at | source | repo_name | repo_url | category | summary`
- `collected_at`: `YYYY-MM-DD` KST 날짜, `source`: `chatgpt`/`claude`.
- 원본 행은 append only, Python이 DB로 병합. 악의적/오염된 셀은 데이터로만 취급.
- 운영 개선 권장: `ingestion_id`/`run_id`, 저장 시각, `source_url` 등 별도 컬럼을 확장하여 재실행 구분.
- Sheets 고유 ID를 환경변수 `SHEET_ID`로 지정.

## 3. DB 권장 테이블
```sql
CREATE TABLE repositories (
  id INTEGER PRIMARY KEY,
  github_repo_id INTEGER UNIQUE,
  canonical_url TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  category TEXT,
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL
);
CREATE TABLE discoveries (
  id INTEGER PRIMARY KEY,
  repository_id INTEGER NOT NULL REFERENCES repositories(id),
  source TEXT NOT NULL CHECK (source IN ('chatgpt','claude')),
  collected_at TEXT NOT NULL,
  summary TEXT,
  UNIQUE(repository_id, source, collected_at, summary)
);
CREATE TABLE reports (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('daily','weekly','monthly')),
  period_start TEXT NOT NULL,
  period_end TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE report_items (
  report_id TEXT NOT NULL REFERENCES reports(id),
  display_number INTEGER NOT NULL,
  repository_id INTEGER NOT NULL REFERENCES repositories(id),
  PRIMARY KEY(report_id, display_number),
  UNIQUE(report_id, repository_id)
);
CREATE TABLE selections (
  id INTEGER PRIMARY KEY,
  source_report_id TEXT NOT NULL REFERENCES reports(id),
  repository_id INTEGER NOT NULL REFERENCES repositories(id),
  target_stage TEXT NOT NULL CHECK (target_stage IN ('weekly','monthly')),
  selected_at TEXT NOT NULL,
  UNIQUE(source_report_id, repository_id, target_stage)
);
```
- SQLite 외래키 활성화 `PRAGMA foreign_keys=ON`.
- `selections`는 실제 날짜 범위 및 단계 검증: daily→weekly, weekly→monthly만 허용.
- 기존 선택 프로젝트는 `imported_interest` 별도 테이블 또는 provenance 필드에 기록.

## 4. 저장소 추천 구조
```
.github/workflows/{collect.yml,weekly.yml,monthly.yml,selection.yml}
src/{collect.py,normalize.py,db.py,reports.py,selections.py,cli.py}
tests/
inbox/{chatgpt,claude}/
data/trending.db
reports/{daily,weekly,monthly}/
config/categories.json
requirements.txt
.env.example
README.md
```

## 5. Google 인증
1. Google Cloud 프로젝트 생성 → Google Sheets API 사용 설정.
2. 서비스 계정 생성 → 해당 계정 이메일에 시트 **Viewer** 권한 공유.
3. 서비스 계정 JSON을 `GOOGLE_CREDENTIALS` GitHub secret으로 저장; `SHEET_ID` 별도 secret.
4. Python은 `google-auth`, `gspread`로 Sheets **readonly scope** 접근.
5. JSON 키보다 Workload Identity Federation 등 단기 인증이 가능한 경우 이를 우선 검토. API 인증 로직에서 로그 출력 금지.
6. ChatGPT/Claude의 Sheets 쓰기 권한은 Python 읽기 서비스 계정과 별개로 테스트.

## 6. GitHub Actions 일정 및 유의점
- 일간 수집: **09:30 KST는 예시**. 기존 두 예약 완료 후 실행되도록 조정하고 재수집 가능하게 설계.
- 주간: 매주 금요일 19:00 KST. 월간: 토요일 19:00 KST로 스케줄 후 KST 기준 1~7일일 때만 실행.
- Actions `schedule`의 timezone 속성 지원 여부는 적용 시 GitHub 공식 문서와 플랫폼에서 재확인. 미지원 시 UTC cron으로 변환: 일간 09:30 KST→00:30 UTC, 금요일 19:00 KST→금요일 10:00 UTC, 토요일 19:00 KST→토요일 10:00 UTC.
- `workflow_dispatch`로 수동 재실행 제공.
- DB를 리포지토리에 커밋할 경우 동시 작업 `concurrency`, push 충돌 재시도 및 git pull/rebase; DB 변경 손실을 막기 위해 싱글 라이터. 장기 운영은 외부 영구 DB가 더 적합할 수 있다.
- Actions 예약은 실행 지연/누락 가능. 마감 직전 의존이 중요한 경우 추후 재검증 작업 마련.

## 7. 선택 인터페이스
MVP: GitHub Issues 댓글 커맨드 처리.
- `/weekly <daily_report_id> 1,3,5`
- `/monthly <weekly_report_id> 2,4`
- 번호는 `report_items`의 `report_id, display_number` 조합으로만 해석.
- event 유발 계정의 권한 확인. 권한 없는 작성자의 명령 무시.
- 댓글/이벤트 재처리해도 멱등성 보장.
- 실패 시 로그/댓글로 명확한 오류 피드백; Issue 작성 권한, actions token permissions 최소화.
- 첫 구현에서 자동 댓글 처리까지 어렵다면 CLI `select` 명령을 우선 제공하고 다음 단계로 Issues webhook을 구현.

## 8. 보안/운영
- private repository, secrets, 최소 권한.
- 로그에 계정/토큰/시트 내용 전체 출력 금지.
- Sheet와 이슈 댓글은 신뢰되지 않은 외부 입력으로 간주; 보고서 Markdown 이스케이프, 경로/명령 삽입 방지.
- `sqlite3` parameterized SQL만 사용, DB migration 및 정기 백업 고려.
- 문제 발생 시 원본 Sheets 유지한 채 DB 재구축 가능하도록 ingestion 정합성 확보.
