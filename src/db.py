import sqlite3
from pathlib import Path

SCHEMA = '''
CREATE TABLE repositories (
 id INTEGER PRIMARY KEY, github_repo_id INTEGER UNIQUE, canonical_url TEXT NOT NULL UNIQUE,
 name TEXT NOT NULL, category TEXT NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL);
CREATE TABLE aliases (url TEXT PRIMARY KEY, repository_id INTEGER NOT NULL REFERENCES repositories(id));
CREATE TABLE discoveries (
 id INTEGER PRIMARY KEY, repository_id INTEGER NOT NULL REFERENCES repositories(id),
 source TEXT NOT NULL CHECK(source IN ('chatgpt','claude')), collected_at TEXT NOT NULL,
 summary TEXT NOT NULL, category TEXT NOT NULL,
 UNIQUE(repository_id,source,collected_at,summary,category));
CREATE TABLE reports (
 id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('daily','weekly','monthly')),
 period_start TEXT NOT NULL, period_end TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE report_items (
 report_id TEXT NOT NULL REFERENCES reports(id), display_number INTEGER NOT NULL,
 repository_id INTEGER NOT NULL REFERENCES repositories(id), active INTEGER NOT NULL DEFAULT 1,
 PRIMARY KEY(report_id,display_number), UNIQUE(report_id,repository_id));
CREATE TABLE selections (
 source_report_id TEXT NOT NULL REFERENCES reports(id), repository_id INTEGER NOT NULL REFERENCES repositories(id),
 target_stage TEXT NOT NULL CHECK(target_stage IN ('weekly','monthly')), selected_at TEXT NOT NULL,
 PRIMARY KEY(source_report_id,repository_id,target_stage));
CREATE TABLE imported_interest (canonical_url TEXT PRIMARY KEY, provenance TEXT NOT NULL);
CREATE TABLE quarantine (fingerprint TEXT PRIMARY KEY, reason TEXT NOT NULL);
CREATE TABLE processed_events (event_id TEXT PRIMARY KEY);
PRAGMA user_version=1;
'''


def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version == 0:
        db.executescript(SCHEMA)
    elif version != 1:
        db.close()
        raise ValueError('unsupported database schema version')
    return db


def backup(db, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    target = sqlite3.connect(path)
    try:
        db.backup(target)
    finally:
        target.close()
