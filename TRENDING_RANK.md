# Trending_Rank 연동 — 현재 주간 보고서

2026-12-06부터 **주간 보고서는 이 방식(TOP 15 + 번외)으로 교체**했습니다.
기존 `Raw_Data` 기반 주간 보고서(`weekly.yml`)는 자동 실행을 끄고 수동 실행만 남겼습니다.
월간 보고서(`monthly.yml`, 번호로 고른 항목 = Raw_Data)와 매일 수집(`collect.yml`)은 그대로입니다.
이 파이프라인은 `data/trending.db`를 읽거나 쓰지 않습니다.

## 흐름

```
Claude 금요일 예약 작업 / 수동 조사
  → Google Sheets "AI_GitHub_Trending_Database" 의 Trending_Rank 탭
  → GitHub Actions "Trending rank sync" (.github/workflows/trending-rank.yml)
  → data/trending_rank.csv            (전체 누적, 중복 제거)
  → reports/trending-rank/<날짜>.md    (수집일별 보고서)
```

- **본 목록**: 분야 무관, 기간 내 스타 증가 TOP 15
- **번외**: 관심 분야 저장소 중 분야 평소 증가량 대비 ×30 이상

## 시트 형식 (`Trending_Rank` 탭, 1행 머리글 고정)

| collected_at | period | type | rank | repo_name | repo_url | stars_gain | category | category_index | summary |
|---|---|---|---|---|---|---|---|---|---|
| 2026-12-06 | 최근 일주일 | 본 | 1 | stablyai/orca | https://github.com/stablyai/orca | 14537 | | | 코딩 에이전트 여러 개를 함께 운용 |

- 11~14열(선택): `what_it_is`(무엇인가), `key_features`(주요 기능), `how_to_use`(쓰려면), `interest_point`(관심 포인트). 값이 있으면 보고서 아래 **상세 설명**에 항목별로 들어갑니다. 10열짜리 예전 행도 그대로 읽힙니다.
- 같은 `collected_at + period + type + repo_url` 행은 1건으로 합쳐지고, 시트 값이 우선합니다.
- 시트에서 행을 지워도 CSV에 이미 들어간 행은 남습니다(누적 보관).

## 실행

- 자동: 매주 금요일 20:37 KST, 매일 10:17 KST(늦은 수정 반영). 바뀐 게 없으면 커밋하지 않습니다.
- 수동: Actions → **Trending rank sync** → Run workflow
- 로컬 테스트: `python -m src.rank_sync --input 내보낸파일.csv` / `python -m unittest tests.test_rank_sync -v`

기존 Secrets `SHEET_ID`, `GOOGLE_CREDENTIALS`를 그대로 씁니다(같은 스프레드시트, 서비스 계정 Viewer 공유로 새 탭도 읽힘).
