# GitHub Trending 통합 자동화 — 에이전트 시작 가이드

## 구현된 프로그램 사용하기

2026-10-26: 비공개 GitHub 저장소 배포와 첫 Actions 실행을 완료했습니다. 원격 테스트·DB/보고서 저장·백업 업로드가 성공했고, [실계정 Sheets 읽기](https://github.com/ky001144-max/github-trending-agent/actions/runs/40264274233)도 빈 시트로 검증했습니다. 실제 추천 행 수집과 AI 예약의 자동 쓰기, 예정 시각의 정기 실행은 추가 검증이 필요합니다. [첫 실행 결과](https://github.com/ky001144-max/github-trending-agent/actions/runs/40262414619) · [선택 Issue #1](https://github.com/ky001144-max/github-trending-agent/issues/1)

- **사용자가 할 일:** [USER_ACTIONS.md](USER_ACTIONS.md)
- 설치·명령·집계 기준·복구: [OPERATIONS.md](OPERATIONS.md)
- 검증 결과와 제한사항: [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)
- 예약에 추가할 문구 초안: [PROMPT_DRAFTS.md](PROMPT_DRAFTS.md)
- **주간 보고서(2026-12-06~)** — 트렌딩 TOP 15 + 번외(`Trending_Rank` 탭 → `reports/trending-rank/`): [TRENDING_RANK.md](TRENDING_RANK.md). 기존 Raw_Data 주간 보고서는 수동 실행만 가능

Python 3.11 이상에서 폴더를 열고 실행합니다. 로컬 기능/테스트는 표준 라이브러리만 사용합니다.

```powershell
python -m unittest discover -s tests -v
python -m scripts.demo
python -m src.cli seed
python -m src.cli collect
python -m src.cli report daily --date 2026-10-26
```

`scripts.demo`는 샘플 전용 `demo-output/`에만 데이터를 생성합니다. 운영 DB의 기존 관심 5개에는 주간/월간 선택을 임의로 부여하지 않았습니다.

이 PC의 기본 `python` 명령은 실행되지 않아 아래 설치된 Python으로 검증했습니다. 필요하면 이후 명령의 `python` 대신 `$PythonExe`를 사용하세요.

```powershell
$PythonExe = 'C:\Users\user\AppData\Roaming\uv\python\cpython-3.12.14-windows-x86_64-none\python.exe'
& $PythonExe -m unittest discover -s tests -v
& $PythonExe -m scripts.demo
```

## 목표
기존 **ChatGPT 예약 작업**과 **Claude 앱 Scheduled/Cowork 예약 작업**을 가능하면 유지하면서, 두 출처의 GitHub 추천 프로젝트를 Python으로 수집·정규화·중복 제거하고 선택한 항목을 주간·월간 보고서로 관리한다.

> 핵심 주의: ChatGPT/Claude의 기존 예약 결과를 외부로 자동 쓰기 할 수 있는지는 계정, 연결 앱 권한, 예약 환경에 따라 다르다. **연결이 검증되기 전에는 자동 수집 완료로 간주하지 말 것.** API 대체 실행은 기존 앱 예약을 대체/보완하는 별도 옵션이며 추가 API 비용이 있을 수 있다.

## 이 폴더의 문서
1. [`01_REQUIREMENTS.md`](01_REQUIREMENTS.md): 요구사항, 데이터 규칙, 보존할 기능 및 수락 기준.
2. [`02_ARCHITECTURE.md`](02_ARCHITECTURE.md): 데이터 모델, 연동, 보안, 스케줄, 예외 처리.
3. [`03_IMPLEMENTATION_PLAN.md`](03_IMPLEMENTATION_PLAN.md): 구현 단계별 작업 목록·테스트 절차.
4. [`04_AGENT_PROMPT.md`](04_AGENT_PROMPT.md): 코딩 에이전트에 그대로 전달할 작업 프롬프트.

## 우선 결정된 사항
- 실행 환경: Python 3.11+, GitHub 비공개 저장소, GitHub Actions, SQLite.
- 입력 중계의 1순위 후보: Google Sheets (`AI_GitHub_Trending_Database` / `Raw_Data`).
- 원본 보고서: ChatGPT/Claude의 기존 알림에서 계속 수신. 통합 보고서는 별도 생성.
- 고유 프로젝트 식별: GitHub repo URL 정규화 및 가능한 경우 GitHub repository ID.
- 선택 단계: 챗봇에서 고른 항목이 시트에 기록되면 그 주의 주간·그 달의 월간 보고서에 자동 포함(`REPORT_ITEMS=all`). 일간 보고서 파일은 만들지 않습니다. 초기 설계의 일간 → 주간 → 월간 댓글 선택은 `REPORT_ITEMS=selected`로 사용할 수 있습니다.
- 보고 시각: **매주 금요일 19:00 KST**, **매월 첫 번째 토요일 19:00 KST**.
- 기존 관심 프로젝트 초기 가져오기: SemaPLC, OpenArm, REA, FUXA, Genshin Optimizer. 관심 목록 초기값으로 보존하되 어떤 주간/월간 보고에 포함할지 이력 확인 후 반영.

## 에이전트 실행 순서
1. `04_AGENT_PROMPT.md`를 읽고 나머지 문서를 모두 참조.
2. Claude Cowork/ChatGPT 예약 결과의 Google Sheets **실제 자동 쓰기 가능성**을 검증하는 체크리스트 제시. 사용자의 계정 로그인·권한 승인은 사용자에게 요청.
3. 연동이 미확인이어도 JSON/CSV 파일을 `inbox/`에 넣는 로컬 개발 경로부터 구현.
4. DB, 중복 제거, 번호 관리, 선택 기록, 보고서, 테스트 작성.
5. Google Sheets 읽기 연동과 GitHub Actions를 추가하고 end-to-end 테스트.
6. 마지막에 설정 가이드와 장애 복구 방법을 정리.

## 완료 판정
동일 프로젝트가 양쪽 AI에서 추천돼도 **통합 목록은 1건**이고 추천 출처 둘 다 남는다. 날짜별 표시 번호로 정확한 프로젝트를 선택하고, 주간/월간 보고에 선택 프로젝트만 들어간다. 여러 번 실행해도 데이터가 중복 누적되지 않으며 PC가 꺼져 있어도 원격 스케줄이 실행될 수 있다(플랫폼 지연 가능).
