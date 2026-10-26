# 챗봇 프롬프트 추가 문구

매주 금요일 19:00 KST 챗봇 예약이 GitHub 트렌딩 결과를 번호 목록으로 알려주면, 사용자가 대화에서 번호를 고릅니다. 챗봇은 고른 항목만 Google Sheets `Raw_Data`에 행으로 추가합니다. 시스템은 시트에 들어온 행을 다음 수집(매일 09:30 KST) 때 가져와 주간·월간 보고서에 자동으로 넣습니다(`REPORT_ITEMS=all`). GitHub Issue 댓글은 필요 없습니다.

기존 예약의 조사 분야·선정 기준·주기는 바꾸지 않고, 아래 문구를 예약 프롬프트 끝(또는 챗봇의 사용자 지침)에 추가합니다.

## Claude

```text
[선택 항목 시트 기록]
주간 GitHub 트렌딩 결과는 지금처럼 번호를 붙여 보고한다.
내가 대화에서 번호를 고르면(예: "3, 5, 7"), 고른 항목만 Google Sheets의
AI_GitHub_Trending_Database 파일 Raw_Data 탭 마지막 행 아래에 한 항목당 한 행씩 추가한다.

열 순서(A~F): collected_at, source, repo_name, repo_url, category, summary
- collected_at: 그 주간 결과를 보고한 날짜, KST YYYY-MM-DD (번호를 고른 날이 아님)
- source: claude (소문자 고정)
- repo_name: 저장소 이름
- repo_url: https://github.com/소유자/저장소 형식의 실제 저장소 URL
- category: 보고서에 쓴 분야
- summary: 보고서에 쓴 한 줄 설명
6칸을 모두 채운다.

1행 머리글과 기존 행은 수정하거나 삭제하지 않는다.
같은 collected_at에 같은 repo_url 행이 이미 있으면 추가하지 않는다.
추가한 뒤 실제로 기록된 행 수와 저장소 이름을 알려준다.
도구 오류나 권한 문제로 쓰지 못했으면 성공으로 보고하지 말고, 원인과 함께
같은 6칸을 탭으로 구분한 행을 보여줘서 내가 시트 A열에 붙여넣을 수 있게 한다.
```

## ChatGPT

위 문구에서 `source: claude`를 `source: chatgpt`로 바꿔 사용합니다.

## 확인 방법

1. 처음 한 번은 번호를 고른 뒤 시트에 행이 6칸 모두 정확히 들어갔는지 직접 확인합니다. 머리글(1행)이 바뀌면 수집이 실패합니다.
2. 다음 날 09:30 이후 해당 주의 [주간 보고서](https://github.com/ky001144-max/github-trending-agent/tree/main/reports/weekly)에 항목이 생기면 정상입니다. 바로 반영하려면 [Collect recommendations](https://github.com/ky001144-max/github-trending-agent/actions/workflows/collect.yml)를 수동 실행합니다.

챗봇은 사용자의 Google 계정 연결로 시트에 씁니다. 시스템의 서비스 계정은 계속 읽기 전용(Viewer)입니다.
