# 03. 구현 계획 — 체크리스트

## Phase 0. 사전 확인 (외부 연결 게이트)
- [ ] 사용자의 GitHub 비공개 저장소 이름 및 권한 확인.
- [ ] 사용자 본인이 Claude `Customize → Connectors`에서 Google Sheets 쓰기 가능한 연결 도구를 확인·연결.
- [ ] 일반 Cowork에서 테스트 행 append 성공 여부 확인.
- [ ] **Claude Scheduled 예약 `Run now`에서도** append 성공 여부 확인.
- [ ] ChatGPT 기존 예약에서도 쓰기 가능한 경로 확인; 실패 시 유효한 백업 입력 경로 설계.
- [ ] 어느 서비스에서도 기존 예약 프롬프트·주기는 **사용자 동의 없이 변경하지 않음**.
- [ ] Sheets 연동 불가면 왜 불가능한지 적고 로컬 JSON inbox 수집으로 개발 지속.

## Phase 1. 코어 엔진 (외부 권한 없이 구현)
- [ ] Python 프로젝트, requirements/pyproject 및 `.env.example` 작성.
- [ ] JSON 입력 파서와 Google Sheets row 변환기.
- [ ] URL 정규화(대소문자, `.git`, `/`, query, blob/tree/issues 경로, www 등).
- [ ] GitHub ID 조회 로직은 선택적(비인가/속도 제한 시 fallback).
- [ ] SQLite 스키마, 자동 생성/마이그레이션.
- [ ] 복수 AI / 복수 날짜 / 반복 입력 멱등성 테스트.
- [ ] 잘못된 URL 격리 로그·건너뛰기.

## Phase 2. 보고서 / 관심 등록
- [ ] 일간 리포트 생성 및 고정된 `report_id` 부여.
- [ ] `report_items`에 번호↔repository 매핑 저장.
- [ ] `select weekly --report ... --numbers ...` CLI 작성.
- [ ] 주간 보고서는 **일간에서 주간 선택된 항목만** 표시.
- [ ] `select monthly --report ... --numbers ...` CLI 작성.
- [ ] 월간 보고서는 **주간에서 월간 선택된 항목만** 표시.
- [ ] 취소/중복 선택, 기간 경계, 빈 리포트 테스트.
- [ ] 기존 관심 5개 저장소 import seed 스크립트(초기 관심 기록임을 표시).

## Phase 3. 외부 연동 및 자동화
- [ ] Google Sheets API readonly 수집 구현 및 테스트.
- [ ] Secrets: `SHEET_ID`, `GOOGLE_CREDENTIALS` 또는 키 없는 인증.
- [ ] GitHub Actions collect/weekly/monthly 각각 `workflow_dispatch` 테스트.
- [ ] KST 기준 일정 테스트, 첫 토요일 판정.
- [ ] DB 영속 보관, 백업, race condition 방지 및 conflict retry.
- [ ] GitHub Issues 댓글 selection 파싱 / 권한 검사.
- [ ] 실패 알림 / 작업 요약 / 중복 실행 안전성.

## Phase 4. 운영 검증
- [ ] Claude 하나만 들어오는 날 처리.
- [ ] ChatGPT 하나만 들어오는 날 처리.
- [ ] 양쪽에서 동일 저장소를 추천한 날 처리.
- [ ] 이미 추천된 저장소가 다음 주에 재등장한 경우.
- [ ] 정상 예약 결과가 늦게 도착한 경우 다음 수집 때 반영.
- [ ] Sheets API 일시 장애 시 과거 데이터와 선택 이력 보존.
- [ ] 분실된 run에 대한 `workflow_dispatch` 재실행 테스트.
- [ ] 사용자 입장에서 번호 선택→주간→월간 E2E 테스트.

## 작업 결과물
- 실행 가능한 소스 및 테스트
- `README.md` 설치/권한/운영 절차
- `.env.example`와 Actions workflow
- Claude/ChatGPT 예약 추가 프롬프트 초안
- 시드 프로젝트 및 샘플 입력
- 알려진 제한사항과 확실히 검증한 기능을 구분한 결과 보고서

## Claude 예약 프롬프트에 추가할 문구 (연결 검증 후 적용)
```text
기존 GitHub 트렌딩 조사 분야, 선정 기준, 사용자 보고 방식과 예약 주기는 변경하지 않는다.
이번 조사 결과를 완료한 뒤, 연결된 Google Sheets의
'AI_GitHub_Trending_Database' > 'Raw_Data' 탭에
collected_at,source,repo_name,repo_url,category,summary 순서로
각 프로젝트를 새 행에 기록한다. source는 'claude'로 고정한다.
기존 행은 수정·삭제하지 않는다. 연결 권한 문제 또는 저장 실패 시
성공한 척하지 말고 실패를 명시한다.
```

## ChatGPT 예약 프롬프트에 추가할 문구 (쓰기 기능 검증 후 적용)
Claude 프롬프트와 동일하되 source=`chatgpt`로 고정. 해당 예약에서 외부 데이터 쓰기를 지원하지 않으면 이 문구를 적용하는 것만으로 자동 수집이 이루어진다고 가정하지 않는다.
