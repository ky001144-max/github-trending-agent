import csv
import hashlib
import json
import logging
import os
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

from .normalize import normalize_url

FIELDS = ('collected_at', 'source', 'repo_name', 'repo_url', 'category', 'summary')


def github_identity(url):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'trending-collector'}
    if os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    try:
        request = Request('https://api.github.com/repos/' + url.removeprefix('https://github.com/'), headers=headers)
        with urlopen(request, timeout=15) as response:
            data = json.load(response)
        return int(data['id']), normalize_url(data['html_url'])
    except Exception:
        logging.warning('GitHub identity lookup unavailable; using canonical URL')
        return None, url


def quarantine(db, raw, reason):
    fingerprint = hashlib.sha256(json.dumps(raw, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    db.execute('INSERT OR IGNORE INTO quarantine VALUES (?,?)', (fingerprint, reason))
    logging.warning('Rejected input: %s (%s)', reason, fingerprint[:12])


def ingest(db, rows, resolver=None):
    accepted = rejected = 0
    with db:
        for raw in rows:
            try:
                if not isinstance(raw, dict) or any(not isinstance(raw.get(k), str) or not raw[k].strip() for k in FIELDS):
                    raise ValueError('missing or invalid required field')
                row = {k: raw[k].strip() for k in FIELDS}
                day = date.fromisoformat(row['collected_at'])
                if day.isoformat() != row['collected_at'] or row['source'] not in ('chatgpt', 'claude'):
                    raise ValueError('invalid date or source')
                url = normalize_url(row['repo_url'])
            except (ValueError, TypeError):
                quarantine(db, raw, 'invalid record schema, date, source or repository URL')
                rejected += 1
                continue
            gid, canonical = resolver(url) if resolver else (None, url)
            by_url = db.execute('SELECT r.* FROM repositories r LEFT JOIN aliases a ON a.repository_id=r.id WHERE r.canonical_url=? OR a.url=?', (url, url)).fetchone()
            by_id = db.execute('SELECT * FROM repositories WHERE github_repo_id=?', (gid,)).fetchone() if gid else None
            # Never silently merge already-numbered distinct local identities.
            if by_url and by_id and by_url['id'] != by_id['id']:
                quarantine(db, raw, 'repository identity conflict; manual review required')
                rejected += 1
                continue
            repo = by_id or by_url
            collision = db.execute('SELECT id FROM repositories WHERE canonical_url=?', (canonical,)).fetchone()
            if collision and repo and collision['id'] != repo['id']:
                quarantine(db, raw, 'canonical repository identity conflict')
                rejected += 1
                continue
            repo = repo or (db.execute('SELECT * FROM repositories WHERE canonical_url=?', (canonical,)).fetchone())
            if repo:
                rid = repo['id']
                if gid is None:
                    canonical = repo['canonical_url']
                db.execute('UPDATE repositories SET github_repo_id=COALESCE(?,github_repo_id), canonical_url=?, first_seen=MIN(first_seen,?),last_seen=MAX(last_seen,?) WHERE id=?', (gid, canonical, day.isoformat(), day.isoformat(), rid))
            else:
                rid = db.execute('INSERT INTO repositories(github_repo_id,canonical_url,name,category,first_seen,last_seen) VALUES (?,?,?,?,?,?)', (gid, canonical, row['repo_name'], row['category'], day.isoformat(), day.isoformat())).lastrowid
            for alias in (url, canonical):
                db.execute('INSERT OR IGNORE INTO aliases VALUES (?,?)', (alias, rid))
            db.execute('INSERT OR IGNORE INTO discoveries(repository_id,source,collected_at,summary,category) VALUES (?,?,?,?,?)', (rid, row['source'], day.isoformat(), row['summary'], row['category']))
            accepted += 1
    return {'accepted': accepted, 'rejected': rejected}


def inbox_rows(db, root):
    rows = []
    for path in sorted(Path(root).rglob('*')):
        if path.suffix.lower() not in ('.json', '.csv') or not path.is_file():
            continue
        try:
            with path.open(encoding='utf-8-sig', newline='') as handle:
                data = list(csv.DictReader(handle)) if path.suffix.lower() == '.csv' else json.load(handle)
            data = data if isinstance(data, list) else [data]
            for row in data:
                if path.parent.name in ('chatgpt', 'claude') and isinstance(row, dict) and row.get('source') != path.parent.name:
                    raise ValueError('folder/source mismatch')
            rows.extend(data)
        except (ValueError, UnicodeError, OSError):
            with db:
                quarantine(db, str(path), 'unreadable file or folder/source mismatch')
    return rows


def sheet_rows():
    try:
        import gspread
        client = gspread.service_account_from_dict(json.loads(os.environ['GOOGLE_CREDENTIALS']), scopes=['https://www.googleapis.com/auth/spreadsheets.readonly'])
        values = client.open_by_key(os.environ['SHEET_ID']).worksheet('Raw_Data').get_all_values()
        if not values or values[0][:6] != list(FIELDS):
            raise ValueError('invalid sheet header')
        return [dict(zip(FIELDS, row[:6])) for row in values[1:] if any(row)]
    except Exception:
        raise RuntimeError('Sheets read failed: check credentials, Viewer sharing, SHEET_ID and Raw_Data headers') from None
