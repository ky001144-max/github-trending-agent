# 예약 프롬프트 추가 초안

사용자가 실제 예약 환경의 쓰기를 검증한 뒤 적용할 초안입니다. 기존 예약에는 아직 적용하지 않았습니다.

## Claude

```text
기존 GitHub 트렌딩 조사 분야, 선정 기준, 사용자 보고 방식과 예약 주기는 변경하지 않는다.
기존의 일반적인 게임 엔진/게임 제작 프로젝트 제외 기준을 유지하며 게임 플레이 유틸리티와 서브컬처 도구는 기존 범위에 따라 다룬다.
가능한 분야별 1건 이상, 활발한 분야 2건 이상이라는 기존 선호를 유지하되 개수를 채우기 위해 결과를 만들어 내지 않는다.
조사를 마친 뒤 검증된 쓰기 도구로 AI_GitHub_Trending_Database의 Raw_Data 탭에 새 행을 추가한다.
collected_at,source,repo_name,repo_url,category,summary 순서이며 source는 claude로 고정한다.
collected_at은 KST의 YYYY-MM-DD 날짜이고 repo_url은 실제 확인한 GitHub 저장소 URL이다.
기존 행은 수정하거나 삭제하지 않는다. 추천 원본 보고와 알림도 기존대로 제공한다.
도구 미지원, 권한 또는 저장 오류가 있으면 원인을 명시하고 저장 성공으로 보고하지 않는다.
실패한 경우 같은 6개 필드를 가진 JSON 배열을 사용자가 내보낼 수 있게 제공한다.
```

## ChatGPT

위 초안에서 `source는 claude`를 `source는 chatgpt`로 바꿉니다. 각각의 기존 조사 범위를 별도로 유지합니다. 해당 예약에 쓰기 도구가 제공되지 않으면 문구 추가만으로 자동 연결이 만들어지지 않습니다.

## JSON 입력 예

```json
[
  {
    "collected_at": "2026-10-26",
    "source": "claude",
    "repo_name": "OpenArm",
    "repo_url": "https://github.com/enactic/openarm",
    "category": "로봇/서보/산업 통신",
    "summary": "실제 조사 결과에 근거한 설명을 입력"
  }
]
```
