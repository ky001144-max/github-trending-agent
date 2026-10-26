# 사용자 작업과 제가 처리한 작업

## GitHub 준비 완료

- 비공개 저장소: https://github.com/ky001144-max/github-trending-agent
- GitHub 연결·저장소 읽기/쓰기 권한 확인 완료. 이전 404 문제는 해결되었습니다.
- 소스·테스트·워크플로·초기 관심 DB 등 36개 파일 업로드 완료.
- [선택용 Issue #1](https://github.com/ky001144-max/github-trending-agent/issues/1) 생성 완료.
- 선택 Issue 번호 기본값 `1` 적용 완료. 사용자가 `USE_SHEETS=true`를 설정했고 실제 Sheets 읽기를 확인했습니다. GitHub ID 조회 기본값은 `false`입니다.
- 첫 [Collect 실행](https://github.com/ky001144-max/github-trending-agent/actions/runs/40262414619)이 성공했습니다. 원격 테스트 22개, DB/일간 보고서 커밋, 백업 업로드까지 확인했습니다.

저장소를 다시 만들거나 코드를 직접 업로드할 필요가 없습니다. 오류 분석·코드 수정·지원되는 Actions 재실행은 제가 처리합니다.

## Google 계정 설정 완료

2026-10-26 12:28 KST에 시작한 [실제 Sheets 수집 실행](https://github.com/ky001144-max/github-trending-agent/actions/runs/40264274233)이 성공했습니다. 로그에서 `USE_SHEETS=true`, 인증 정보 적용, `accepted: 0, rejected: 0`을 확인했습니다. 현재 데이터 행은 0개이며, 인증·시트 접근·헤더 검증이 통과했습니다. 아래는 이미 완료한 설정의 참고 기록입니다.

1. Google Sheets에 `AI_GitHub_Trending_Database` 파일과 `Raw_Data` 탭을 만듭니다.
2. A1:F1에 각각 `collected_at`, `source`, `repo_name`, `repo_url`, `category`, `summary`를 넣습니다.
3. Google Cloud에서 Sheets API를 활성화하고 전용 서비스 계정을 만듭니다.
4. 시트를 그 서비스 계정 이메일에 **Viewer**로 공유합니다.
5. [저장소 Actions Secrets](https://github.com/ky001144-max/github-trending-agent/settings/secrets/actions)에 다음 두 값을 직접 등록합니다.
   - `GOOGLE_CREDENTIALS`: 서비스 계정 JSON 전체
   - `SHEET_ID`: 시트 URL의 `/d/` 다음에 있는 ID
6. [Actions Variables](https://github.com/ky001144-max/github-trending-agent/settings/variables/actions)에 `USE_SHEETS=true`를 설정합니다.

키·비밀번호·서비스 계정 JSON은 채팅으로 보내지 마세요. 인증 원문을 읽거나 로컬에 저장하지 않고 GitHub Actions의 실행 결과로 연결을 검증했습니다.

## 다음 단계: 실제 추천 한 건 수집

1. 기존 ChatGPT 또는 Claude 결과에서 실제 추천 한 건을 골라 `Raw_Data`의 2행에 넣습니다. 날짜/출처/이름/URL/분야/설명 6개 값이 모두 필요합니다.
2. [Collect recommendations](https://github.com/ky001144-max/github-trending-agent/actions/workflows/collect.yml)에서 `Run workflow`를 실행합니다.
3. 완료되었다고 알려주시면 제가 실행 로그와 생성된 보고서를 확인합니다. 동일 입력 재수집 시 중복 방지도 이어서 검증합니다.

실제 입력이 없는 상태에서는 연결 성공만 확인할 수 있으므로, 실제 추천 수집·중복 방지의 원격 검증은 아직 완료로 표시하지 않습니다.

Sheets 없이도 실제 추천 JSON/CSV를 주시면 제가 입력을 점검하고 inbox에 반영할 수 있습니다. 기존 샘플은 운영 추천으로 넣지 않았습니다.

## 기존 ChatGPT / Claude 예약 확인

- [ ] 각 서비스에서 필요한 로그인·연결 권한을 승인합니다.
- [ ] 실제 예약 실행 환경에서 Sheets 행 추가를 지원하는지 확인합니다. 일반 대화 성공만으로 예약 연동을 완료 처리하지 않습니다.
- [ ] 두 예약의 실행 시각과 통상 완료 시각을 알려주세요. 현재 수집은 예시 시각인 09:30 KST이며 제가 조정할 수 있습니다.
- [ ] 예약 쓰기가 확인된 서비스에 한해 [프롬프트 초안](PROMPT_DRAFTS.md)을 검토하여 적용합니다.

현재 저는 기존 예약을 열거나 직접 실행할 도구가 없습니다. 기존 조사 범위·알림·예약 주기는 변경하지 않았습니다. Python의 시트 읽기 권한과 AI 예약의 쓰기 권한은 별개입니다.

## 운영 중 사용자 결정

- 주간/월간에 넣을 프로젝트의 보고서 ID와 번호를 선택합니다. [Issue #1](https://github.com/ky001144-max/github-trending-agent/issues/1)에 명령을 쓰거나, 이 채팅에서 선택할 항목을 알려주시면 됩니다.
- 초기 관심 5개의 과거 선택 날짜와 단계가 있으면 알려주세요. 확인 전에는 초기 관심으로만 보관합니다.
- 주간 기본은 토요일~금요일, 월간 기본은 직전 달입니다. 다른 기준이 필요하면 제가 수정합니다.
- GitHub 개인 계정의 Actions 실패 알림 수신 설정을 확인합니다.

GitHub 자동화는 입력이 없으면 빈 보고서를 만듭니다. 이는 예약 추천의 자동 수집 연결 완료를 뜻하지 않습니다. 자세한 명령과 복구 절차는 [OPERATIONS.md](OPERATIONS.md)를 참고하세요.
