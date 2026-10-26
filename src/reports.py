import html
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))


def today():
    return datetime.now(KST).date()


def first_saturday(day):
    return day.weekday() == 5 and day.day <= 7


def period(kind, day, monthly_mode=None):
    if kind == 'daily':
        return day, day
    if kind == 'weekly':
        if day.weekday() != 4:
            raise ValueError('weekly report date must be Friday')
        return day - timedelta(days=6), day
    if not first_saturday(day):
        raise ValueError('monthly report date must be first Saturday')
    mode = monthly_mode or os.getenv('MONTHLY_PERIOD', 'calendar')
    if mode == 'cycle':
        previous_month = day.replace(day=1) - timedelta(days=1)
        first = previous_month.replace(day=1)
        return first + timedelta(days=(5 - first.weekday()) % 7), day - timedelta(days=1)
    if mode != 'calendar':
        raise ValueError('MONTHLY_PERIOD must be calendar or cycle')
    end = day.replace(day=1) - timedelta(days=1)
    return end.replace(day=1), end


def escape(value):
    value = html.escape(str(value), quote=True)
    return re.sub(r'([\\`*_{}\[\]()#+.!|>~-])', r'\\\1', value).replace('\n', ' ').replace('\r', ' ').replace('@', '&#64;')


def generate(db, kind, day, output='reports', items_mode=None):
    start, end = period(kind, day)
    # all: every sheet/inbox row is already a user pick; selected: only /weekly, /monthly picks.
    mode = items_mode or os.getenv('REPORT_ITEMS', 'all')
    if mode not in ('all', 'selected'):
        raise ValueError('REPORT_ITEMS must be all or selected')
    report_id = f'{kind}-{day.isoformat()}'
    existing = db.execute('SELECT period_start,period_end FROM reports WHERE id=?', (report_id,)).fetchone()
    if existing:
        # A configuration change must not rewrite the meaning of existing IDs.
        start, end = date.fromisoformat(existing[0]), date.fromisoformat(existing[1])
    if kind == 'daily':
        candidates = db.execute('SELECT DISTINCT repository_id FROM discoveries WHERE collected_at=? ORDER BY repository_id', (day.isoformat(),)).fetchall()
    else:
        sql = '''SELECT DISTINCT s.repository_id FROM selections s
            JOIN reports r ON r.id=s.source_report_id
            JOIN report_items i ON i.report_id=r.id AND i.repository_id=s.repository_id AND i.active=1
            WHERE s.target_stage=? AND r.period_end BETWEEN ? AND ?'''
        params = [kind, start.isoformat(), end.isoformat()]
        if mode == 'all':
            sql += ' UNION SELECT repository_id FROM discoveries WHERE collected_at BETWEEN ? AND ?'
            params += [start.isoformat(), end.isoformat()]
        candidates = db.execute(sql + ' ORDER BY 1', params).fetchall()
    with db:
        db.execute('INSERT OR IGNORE INTO reports VALUES (?,?,?,?,?)', (report_id, kind, start.isoformat(), end.isoformat(), datetime.now(KST).isoformat()))
        number = db.execute('SELECT COALESCE(MAX(display_number),0) FROM report_items WHERE report_id=?', (report_id,)).fetchone()[0]
        db.execute('UPDATE report_items SET active=0 WHERE report_id=?', (report_id,))
        for candidate in candidates:
            rid = candidate[0]
            exists = db.execute('SELECT 1 FROM report_items WHERE report_id=? AND repository_id=?', (report_id, rid)).fetchone()
            if exists:
                db.execute('UPDATE report_items SET active=1 WHERE report_id=? AND repository_id=?', (report_id, rid))
            else:
                number += 1
                db.execute('INSERT INTO report_items VALUES (?,?,?,1)', (report_id, number, rid))
    items = db.execute('SELECT i.display_number,r.* FROM report_items i JOIN repositories r ON r.id=i.repository_id WHERE i.report_id=? AND i.active=1 ORDER BY i.display_number', (report_id,)).fetchall()
    lines = [f'# {report_id}', '', f'기간(KST, 양끝 포함): {start} ~ {end}', '', '번호는 이 보고서 ID와 함께 사용하세요.', '']
    if not items:
        lines.append('해당 기간의 추천/선택 항목이 없습니다.')
    for item in items:
        lines.append(f"## {item['display_number']}. [{escape(item['name'])}]({item['canonical_url']})")
        discoveries = db.execute('SELECT source,collected_at,category,summary FROM discoveries WHERE repository_id=? AND collected_at BETWEEN ? AND ? ORDER BY collected_at,source,summary', (item['id'], start.isoformat(), end.isoformat())).fetchall()
        if not discoveries:
            discoveries = db.execute('SELECT source,collected_at,category,summary FROM discoveries WHERE repository_id=? AND collected_at<=? ORDER BY collected_at DESC LIMIT 2', (item['id'], end.isoformat())).fetchall()
        for row in discoveries:
            lines.append(f"- {row['collected_at']} / {row['source']} / {escape(row['category'])}: {escape(row['summary'])}")
        lines.append('')
    path = Path(output) / kind / f'{report_id}.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    temporary.replace(path)
    return report_id
