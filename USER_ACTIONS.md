# 사용자 작업과 제가 처리한 작업

## GitHub 준비 완료

- 비공개 저장소: https://github.com/ky001144-max/github-trending-agent (2026-10-26 확인을 위해 잠시 공개했다가 다시 **비공개**로 전환)
- 소스·테스트·워크플로·초기 관심 DB 등 36개 파일 업로드 완료.
- [선택용 Issue #1](https://github.com/ky001144-max/github-trending-agent/issues/1) 생성, 선택 Issue 번호 기본값 `1` 적용 완료.
- 이 PC에 GitHub CLI(`gh` 2.103.2)를 설치하고 `ky001144-max` 계정으로 로그인했습니다(`repo`, `workflow` 권한). 저장소가 비공개여도 제가 실행 기록·DB·보고서를 직접 확인하고 워크플로를 실행할 수 있습니다.

자동 작업은 저장소가 **비공개일 때만** 실행됩니다(`run.yml`의 안전장치). 공개로 바꾸면 수집·선택·보고서 작업이 모두 건너뛰어집니다.

## Google 계정 설정 완료

- `AI_GitHub_Trending_Database` 시트의 `Raw_Data` 탭, 서비스 계정(Viewer 공유), Actions Secrets `GOOGLE_CREDENTIALS`·`SHEET_ID`, Variable `USE_SHEETS=true` 설정 완료.
- [빈 시트 연결 확인](https://github.com/ky001144-max/github-trending-agent/actions/runs/40264274233)(12:28 KST): 인증·시트 접근·헤더 검증 통과.

키·비밀번호·서비스 계정 JSON은 채팅으로 보내지 마세요. 시트 연결은 읽기 전용이므로 시트 수정·삭제는 사용자가 직접 합니다.

## 실제 추천 수집 완료 (2026-10-26)

- [1차 수집](https://github.com/ky001144-max/github-trending-agent/actions/runs/40265731112)(12:46 KST): 시트 23행 수락, 거부 0. 저장소 20개, 추천 이력 23건, 일간 보고서 `daily-2026-10-14`/`15`/`16`/`23` 생성.
- [동일 입력 재수집](https://github.com/ky001144-max/github-trending-agent/actions/runs/40265759267)(12:47 KST): DB 내용 차이 0 — 중복 방지 확인.
- 시트 중복 정리 후 [재수집](https://github.com/ky001144-max/github-trending-agent/actions/runs/40272699821)(14:09 KST): 시트 20행 수락, 거부 0. 사용자가 중복 주소 3행(`rea`, `orca`, `ruflo`)을 지운 것을 확인했습니다. 이미 수집된 이력은 DB에 그대로 보존되며 저장소는 20개로 변함없습니다.

## 10월 월간 보고서 완료

시트 내용(20개)을 10월 월간 보고서로 반영했습니다.

1. Issue #1에 `/weekly` 댓글 4개로 일간 4개 보고서의 22개 항목을 주간으로 선택.
2. 주간 보고서 `weekly-2026-10-16`(16개), `weekly-2026-10-23`(5개) 생성.
3. `/monthly` 댓글 2개로 두 주간 보고서의 21개 항목을 월간으로 선택.
4. [monthly-2026-11-07](https://github.com/ky001144-max/github-trending-agent/blob/main/reports/monthly/monthly-2026-11-07.md) 생성: 기간 2026-10-01 ~ 10-31, 저장소 20개. 두 출처에서 겹친 저장소는 한 항목에 설명을 함께 표시합니다.

11월 7일(첫 토요일) 정기 월간 실행 때 같은 보고서가 다시 생성되며 선택 내용은 유지됩니다.

## 매주 운영 흐름 (챗봇 → 시트 → 보고서)

```
금요일 19:00   ChatGPT·Claude 주간 예약이 GitHub 트렌딩 번호 목록 보고
   ↓ 사용자가 챗봇 대화에서 번호 선택 → 챗봇이 Raw_Data에 고른 항목 행 추가
매일 09:30     Collect가 시트를 읽어 DB 갱신, 기존 주간·월간 보고서 재정리
금요일 19:00   주간 보고서(토~금) — 그 주에 시트에 들어온 항목 자동 포함
첫 토요일 19:00 월간 보고서(직전 달) — 그 달에 시트에 들어온 항목 자동 포함
```

- 두 챗봇 모두 대화 중 Sheets 쓰기가 가능하다고 확인했습니다(사용자 확인).
- 시트에 들어온 행은 GitHub에서 다시 고르지 않아도 주간·월간에 들어갑니다(`REPORT_ITEMS=all`). Issue #1 댓글은 선택 사항입니다.

할 일:

- [ ] [프롬프트 추가 문구](PROMPT_DRAFTS.md)를 두 챗봇에 적용합니다.
- [ ] 첫 주에 번호를 고른 뒤 시트에 6칸이 정확히 들어갔는지 확인합니다.

## 운영 중 사용자 결정

- 시트에 넣지 않은 항목을 추가로 넣고 싶으면 [Issue #1](https://github.com/ky001144-max/github-trending-agent/issues/1)에 명령을 쓰거나, 이 채팅에서 보고서 ID와 번호를 알려주시면 제가 처리합니다.
- 초기 관심 5개의 과거 선택 날짜와 단계가 있으면 알려주세요. 확인 전에는 초기 관심으로만 보관합니다.
- 주간 기본은 토요일~금요일, 월간 기본은 직전 달입니다. 다른 기준이 필요하면 제가 수정합니다.
- GitHub 개인 계정의 Actions 실패 알림 수신 설정을 확인합니다.

자세한 명령과 복구 절차는 [OPERATIONS.md](OPERATIONS.md)를 참고하세요.
