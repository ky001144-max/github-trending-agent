import re
from datetime import datetime
from .reports import KST


def select(db, stage, report_id, numbers, cancel=False):
    if not re.fullmatch(r'[1-9][0-9]*(,[1-9][0-9]*)*', numbers):
        raise ValueError('numbers must be comma-separated positive integers')
    report = db.execute('SELECT kind FROM reports WHERE id=?', (report_id,)).fetchone()
    expected = {'weekly': 'daily', 'monthly': 'weekly'}.get(stage)
    if not report or report['kind'] != expected:
        raise ValueError('report missing or invalid selection stage')
    ids = []
    for number in set(map(int, numbers.split(','))):
        item = db.execute('SELECT repository_id FROM report_items WHERE report_id=? AND display_number=? AND active=1', (report_id, number)).fetchone()
        if not item:
            raise ValueError('unknown/inactive report number; no selections changed')
        ids.append(item[0])
    # Caller controls transaction, including event replay marker.
    for rid in ids:
        if cancel:
            db.execute('DELETE FROM selections WHERE source_report_id=? AND repository_id=? AND target_stage=?', (report_id, rid, stage))
        else:
            db.execute('INSERT OR IGNORE INTO selections VALUES (?,?,?,?)', (report_id, rid, stage, datetime.now(KST).isoformat()))


def parse_comment(body):
    match = re.fullmatch(r'/(weekly|monthly)\s+((?:daily|weekly)-\d{4}-\d{2}-\d{2})\s+([1-9][0-9]*(?:,[1-9][0-9]*)*)(\s+--cancel)?', body.strip())
    if not match:
        raise ValueError('use /weekly daily-YYYY-MM-DD 1,3 or /monthly weekly-YYYY-MM-DD 2; optional --cancel')
    return match[1], match[2], match[3], bool(match[4])
