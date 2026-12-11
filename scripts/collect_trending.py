"""GitHub 주간 트렌딩 수집 스크립트 (GitHub Actions에서 실행)."""

import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime("%Y-%m-%d")
CUTOFF = datetime.now(timezone.utc) - timedelta(days=7)

LANGS = [
    "", "python", "typescript", "javascript", "rust", "go", "c++", "c", "c%23",
    "jupyter-notebook", "java", "swift", "kotlin", "html", "shell", "vue", "lua", "dart",
]

INTEREST_TOPICS = {
    "PLC / 래더 / 자동제어": ["plc", "ladder-logic", "industrial-automation"],
    "로봇 / 서보 / 산업용 통신": ["robotics", "ros2", "modbus", "ethercat", "opcua"],
    "AI / AI 에이전트": ["ai-agents", "llm-agent"],
    "Python / 개발 도구": ["developer-tools", "python-tool"],
    "바이브코딩 / 코딩 자동화": ["vibe-coding", "ai-coding", "coding-agent"],
    "디지털 트윈 / 시뮬레이션": ["digital-twin", "simulation"],
    "HMI / SCADA / IoT": ["scada", "hmi", "iot"],
    "게임 플레이 / 게이밍 유틸리티": ["game-tools", "game-utility"],
    "서브컬처 / 애니메이션 / 만화": ["anime", "manga"],
    "서브컬처 게임 플레이 도구": ["genshin-impact", "honkai-star-rail", "blue-archive"],
    "VTuber / 캐릭터 AI": ["vtuber", "character-ai"],
    "피지컬 AI": ["physical-ai", "embodied-ai"],
    "비전 카메라 / 머신비전": ["machine-vision", "computer-vision"],
    "딥러닝": ["deep-learning"],
}

TOKEN = os.environ.get("GITHUB_TOKEN", "")
WEB = requests.Session()
WEB.headers["User-Agent"] = "github-trending-agent"
API = requests.Session()
API.headers.update({
    "User-Agent": "github-trending-agent",
    "Accept": "application/vnd.github+json",
    **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
})


def num(text):
    m = re.search(r"[\d,]+", text or "")
    return int(m.group().replace(",", "")) if m else 0


def parse_trending(lang):
    url = f"https://github.com/trending/{lang}?since=weekly" if lang else "https://github.com/trending?since=weekly"
    r = WEB.get(url, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    rows = []
    for art in soup.select("article.Box-row"):
        a = art.select_one("h2 a")
        if not a:
            continue
        full = a["href"].strip("/")
        desc = art.select_one("p")
        lang_el = art.select_one('[itemprop="programmingLanguage"]')
        total_el = art.select_one('a[href$="/stargazers"]')
        week_el = art.find(string=re.compile(r"stars? this week"))
        rows.append({
            "repo": full,
            "url": f"https://github.com/{full}",
            "description": desc.get_text(" ", strip=True) if desc else "",
            "language": lang_el.get_text(strip=True) if lang_el else "",
            "total_stars": num(total_el.get_text() if total_el else ""),
            "stars_this_week": num(week_el),
            "found_in": lang or "all",
        })
    return rows


def api_get(url, **kw):
    for _ in range(3):
        r = API.get(url, timeout=30, **kw)
        if r.status_code in (403, 429) and "rate limit" in r.text.lower():
            time.sleep(30)
            continue
        return r
    return r


def repo_details(full):
    out = {}
    r = api_get(f"https://api.github.com/repos/{full}")
    if r.ok:
        d = r.json()
        out.update({
            "topics": d.get("topics", []),
            "homepage": d.get("homepage") or "",
            "pushed_at": d.get("pushed_at"),
            "created_at": d.get("created_at"),
            "license": (d.get("license") or {}).get("spdx_id"),
        })
    r = api_get(f"https://api.github.com/repos/{full}/releases/latest")
    if r.ok:
        d = r.json()
        out["latest_release"] = {"tag": d.get("tag_name"), "published_at": d.get("published_at")}
    r = api_get(f"https://api.github.com/repos/{full}/readme",
                headers={"Accept": "application/vnd.github.raw+json"})
    if r.ok:
        out["readme_excerpt"] = r.text[:8000]
    return out


def stars_last_7_days(full, total):
    if total == 0:
        return 0
    per = 100
    last_page = max(1, -(-total // per))
    if last_page > 400:
        return None
    count = 0
    for page in range(last_page, max(0, last_page - 6), -1):
        r = api_get(f"https://api.github.com/repos/{full}/stargazers",
                    params={"per_page": per, "page": page},
                    headers={"Accept": "application/vnd.github.star+json"})
        if not r.ok:
            return None
        items = r.json()
        recent = [s for s in items
                  if datetime.fromisoformat(s["starred_at"].replace("Z", "+00:00")) >= CUTOFF]
        count += len(recent)
        if len(recent) < len(items):
            return count
    return count


def topic_samples():
    since = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%d")
    result = {}
    for field, topics in INTEREST_TOPICS.items():
        seen, samples = set(), []
        for t in topics:
            r = api_get("https://api.github.com/search/repositories",
                        params={"q": f"topic:{t} pushed:>={since} stars:>=20",
                                "sort": "updated", "order": "desc", "per_page": 6})
            if not r.ok:
                continue
            for it in r.json().get("items", []):
                if it["full_name"] in seen:
                    continue
                seen.add(it["full_name"])
                gain = stars_last_7_days(it["full_name"], it["stargazers_count"])
                if gain is not None:
                    samples.append({"repo": it["full_name"], "topic": t,
                                    "total_stars": it["stargazers_count"], "stars_7d": gain})
            time.sleep(2)
        result[field] = samples
    return result


def main():
    merged = {}
    pages = {}
    for lang in LANGS:
        try:
            rows = parse_trending(lang)
        except Exception as e:
            pages[lang or "all"] = f"error: {e}"
            continue
        pages[lang or "all"] = len(rows)
        for row in rows:
            cur = merged.get(row["repo"])
            if cur is None or row["stars_this_week"] > cur["stars_this_week"]:
                merged[row["repo"]] = row
        time.sleep(1)

    repos = sorted(merged.values(), key=lambda x: x["stars_this_week"], reverse=True)
    if not repos:
        raise SystemExit("트렌딩 데이터를 하나도 파싱하지 못했습니다.")

    for r in repos[:40]:
        r.update(repo_details(r["repo"]))

    data = {
        "collected_at": TODAY,
        "collected_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "https://github.com/trending?since=weekly",
        "pages": pages,
        "repos": repos,
        "interest_topic_samples": topic_samples(),
    }
    out = Path("data/trending")
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=1)
    (out / "latest.json").write_text(text, encoding="utf-8")
    (out / f"{TODAY}.json").write_text(text, encoding="utf-8")
    print(f"{len(repos)} repos saved, top: {repos[0]['repo']} +{repos[0]['stars_this_week']}")


if __name__ == "__main__":
    main()
