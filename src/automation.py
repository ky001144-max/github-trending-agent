"""Trusted default-branch Actions entry point; never executes comment text."""
import json
import os
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

from .cli import SEEDS
from .collect import github_identity, inbox_rows, ingest, sheet_rows
from .db import backup, connect
from .reports import first_saturday, generate, today
from .selections import parse_comment, select


def apply_event(db, event, repository, issue_number, permission_lookup):
    issue = event.get('issue', {})
    comment = event.get('comment', {})
    if event.get('action') != 'created' or 'pull_request' in issue:
        return 'Ignored non-command event'
    if event.get('repository', {}).get('full_name') != repository or str(issue.get('number')) != str(issue_number):
        raise ValueError('selection issue/repository mismatch')
    login = comment.get('user', {}).get('login', '')
    if not login or permission_lookup(login) not in ('admin', 'maintain', 'write'):
        raise ValueError('comment author needs repository write permission')
    event_id = str(comment['id'])
    if db.execute('SELECT 1 FROM processed_events WHERE event_id=?', (event_id,)).fetchone():
        return 'Already processed comment'
    args = parse_comment(comment.get('body', ''))
    with db:
        select(db, *args)
        db.execute('INSERT INTO processed_events VALUES (?)', (event_id,))
    return 'Selection saved'


def permission(login):
    repo = os.environ['GITHUB_REPOSITORY']
    request = Request(f'https://api.github.com/repos/{repo}/collaborators/{quote(login, safe="")}/permission', headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': 'application/vnd.github+json', 'User-Agent': 'trending-selection'})
    try:
        with urlopen(request, timeout=20) as response:
            return json.load(response)['permission']
    except Exception:
        raise RuntimeError('Unable to verify comment author permission') from None


def run():
    task = os.environ['TASK']
    raw_date = os.getenv('REPORT_DATE', '')
    day = date.fromisoformat(raw_date) if raw_date else today()
    if task == 'monthly' and not raw_date and not first_saturday(day):
        print('Not first Saturday KST; skipped')
        return
    db = connect('data/trending.db')
    try:
        backup(db, 'backups/before-run.db')
        if task == 'collect':
            rows = sheet_rows() if os.getenv('USE_SHEETS') == 'true' else []
            rows.extend(inbox_rows(db, 'inbox'))
            result = ingest(db, rows, github_identity if os.getenv('RESOLVE_GITHUB') == 'true' else None)
            print(result)
            with db:
                db.executemany('INSERT OR IGNORE INTO imported_interest VALUES (?,?)', [('https://github.com/' + name.lower(), 'legacy interest; selection stage/date unverified') for name in SEEDS])
            for row in db.execute('SELECT DISTINCT collected_at FROM discoveries').fetchall():
                generate(db, 'daily', date.fromisoformat(row[0]))
            generate(db, 'daily', day)
        elif task in ('weekly', 'monthly'):
            generate(db, task, day)
        elif task == 'selection':
            event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text(encoding='utf-8'))
            print(apply_event(db, event, os.environ['GITHUB_REPOSITORY'], os.environ['SELECTION_ISSUE_NUMBER'], permission))
        else:
            raise ValueError('unknown automation task')
        # Reconcile existing snapshots after late input or cancelled selections.
        for kind in ('daily', 'weekly', 'monthly'):
            for row in db.execute('SELECT id FROM reports WHERE kind=? ORDER BY period_end', (kind,)).fetchall():
                generate(db, kind, date.fromisoformat(row[0].removeprefix(kind + '-')))
    finally:
        db.close()


if __name__ == '__main__':
    try:
        run()
    except (ValueError, RuntimeError) as error:
        print(str(error))
        raise SystemExit(1)
