"""Trending_Rank sync: a separate pipeline from the Raw_Data/SQLite flow.

Reads the `Trending_Rank` tab of the same spreadsheet (TOP 15 by star gain +
"번외" interest-category spikes) and stores it as plain text files:

- data/trending_rank.csv            all rows, de-duplicated, sorted
- reports/trending-rank/<date>.md   one Markdown report per collected_at

It never touches data/trending.db or the Raw_Data based reports.
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

BASE = ['collected_at', 'period', 'type', 'rank', 'repo_name', 'repo_url',
        'stars_gain', 'category', 'category_index', 'summary']
DETAIL = ['what_it_is', 'key_features', 'how_to_use', 'interest_point']
HEADER = BASE + DETAIL
DETAIL_LABELS = {'summary': '한 줄 설명', 'what_it_is': '무엇인가', 'key_features': '주요 기능',
                 'how_to_use': '쓰려면', 'interest_point': '관심 포인트'}
TAB = 'Trending_Rank'
KEY = ('collected_at', 'period', 'type', 'repo_url')


def sheet_rows():
    try:
        import gspread
        client = gspread.service_account_from_dict(
            json.loads(os.environ['GOOGLE_CREDENTIALS']),
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly'])
        values = client.open_by_key(os.environ['SHEET_ID']).worksheet(TAB).get_all_values()
    except Exception:
        raise RuntimeError(f'Sheets read failed: check credentials, Viewer sharing, SHEET_ID and the {TAB} tab') from None
    return parse(values)


def parse(values):
    head = [h.strip() for h in values[0]] if values else []
    if head[:len(BASE)] != BASE or (len(head) > len(BASE) and any(head[len(BASE):len(HEADER)]) and head[len(BASE):len(HEADER)] != DETAIL[:len(head[len(BASE):len(HEADER)])]):
        raise ValueError(f'invalid {TAB} header; expected: ' + ', '.join(HEADER))
    rows = []
    for raw in values[1:]:
        if not any(cell.strip() for cell in raw):
            continue
        cells = [cell.strip() for cell in raw[:len(HEADER)]]
        row = dict(zip(HEADER, cells + [''] * (len(HEADER) - len(cells))))
        if not row['collected_at'] or not row['repo_url'].startswith('https://github.com/'):
            continue
        rows.append(row)
    return rows


def _num(value):
    try:
        return int(float(str(value).replace(',', '').replace('+', '')))
    except ValueError:
        return 0


def _sort_key(row):
    return (row['collected_at'], row['period'], row['type'] != '본', _num(row['rank']), row['repo_name'].lower())


def merge(existing, incoming):
    """Sheet rows win for the same key; rows only in the CSV are kept."""
    merged = {tuple(r[k] for k in KEY): r for r in existing}
    for row in incoming:
        merged[tuple(row[k] for k in KEY)] = row
    return sorted(merged.values(), key=_sort_key)


def read_csv(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(encoding='utf-8', newline='') as handle:
        return [{key: (row.get(key) or '') for key in HEADER} for row in csv.DictReader(handle)]


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def _cell(text):
    return str(text).replace('|', '\\|').replace('\n', ' ')


def render(day, rows):
    lines = [f'# GitHub 트렌딩 순위 — {day}', '',
             '본 목록: 분야 무관 스타 증가 TOP 15 · 번외: 관심 분야 평소 대비 ×30 이상', '']
    for period in dict.fromkeys(r['period'] for r in rows):
        lines += [f'## {period}', '']
        for kind, title in (('본', 'TOP 15'), ('번외', '번외 — 관심 분야 급상승')):
            part = [r for r in rows if r['period'] == period and r['type'] == kind]
            if not part:
                continue
            lines += [f'### {title}', '']
            if kind == '본':
                lines += ['| # | 저장소 | 스타 증가 | 한 줄 설명 |', '|---|---|---|---|']
                lines += [f"| {r['rank']} | [{_cell(r['repo_name'])}]({r['repo_url']}) | +{_num(r['stars_gain']):,} | {_cell(r['summary'])} |" for r in part]
            else:
                lines += ['| # | 저장소 | 분야 | 스타 증가 | 지수 | 한 줄 설명 |', '|---|---|---|---|---|---|']
                lines += [f"| {r['rank']} | [{_cell(r['repo_name'])}]({r['repo_url']}) | {_cell(r['category'])} | +{_num(r['stars_gain']):,} | {_cell(r['category_index'])} | {_cell(r['summary'])} |" for r in part]
            lines.append('')
        detailed = [r for r in rows if r['period'] == period and any(r[k] for k in DETAIL)]
        if detailed:
            lines += ['### 상세 설명', '']
            for r in detailed:
                tag = '' if r['type'] == '본' else f" · 번외 {r['category']} {r['category_index']}".rstrip()
                lines += [f"#### {r['rank']}. [{r['repo_name']}]({r['repo_url']})", '',
                          f"★ +{_num(r['stars_gain']):,}{tag}", '']
                lines += [f'- **{DETAIL_LABELS[k]}:** {r[k]}' for k in ['summary'] + DETAIL if r[k]]
                lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def write_reports(rows, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for day in sorted({r['collected_at'] for r in rows}):
        path = out_dir / f'{day}.md'
        text = render(day, [r for r in rows if r['collected_at'] == day])
        if not path.exists() or path.read_text(encoding='utf-8') != text:
            path.write_text(text, encoding='utf-8')
            written.append(str(path))
    return written


def main(argv=None):
    parser = argparse.ArgumentParser(description='Sync the Trending_Rank sheet tab into CSV + Markdown')
    parser.add_argument('--csv', default='data/trending_rank.csv')
    parser.add_argument('--reports', default='reports/trending-rank')
    parser.add_argument('--input', help='local CSV export of the tab instead of Google Sheets (for testing)')
    args = parser.parse_args(argv)
    try:
        if args.input:
            with open(args.input, encoding='utf-8', newline='') as handle:
                incoming = parse(list(csv.reader(handle)))
        else:
            incoming = sheet_rows()
        rows = merge(read_csv(args.csv), incoming)
        write_csv(args.csv, rows)
        written = write_reports(rows, args.reports)
    except (ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    print(json.dumps({'sheet_rows': len(incoming), 'total_rows': len(rows), 'reports_written': written}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
