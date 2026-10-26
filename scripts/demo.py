"""Run with python -m scripts.demo; examples never enter the production DB."""
from datetime import date
from pathlib import Path
from src.collect import inbox_rows, ingest
from src.db import connect
from src.reports import generate
from src.selections import select


def main():
    root = Path('demo-output')
    db = connect(root / 'trending.db')
    try:
        for _ in range(3):
            ingest(db, inbox_rows(db, 'examples'))
        daily = generate(db, 'daily', date(2026, 10, 26), root / 'reports')
        with db:
            select(db, 'weekly', daily, '1')
        weekly = generate(db, 'weekly', date(2026, 10, 30), root / 'reports')
        with db:
            select(db, 'monthly', weekly, '1')
        monthly = generate(db, 'monthly', date(2026, 11, 7), root / 'reports')
        assert db.execute('SELECT COUNT(*) FROM repositories').fetchone()[0] == 2
        assert db.execute('SELECT COUNT(*) FROM discoveries').fetchone()[0] == 3
        assert db.execute('SELECT COUNT(*) FROM report_items WHERE report_id=? AND active=1', (monthly,)).fetchone()[0] == 1
        print('Demo passed: 2 repositories, 3 discoveries; daily 2 -> weekly 1 -> monthly 1')
        print(root.resolve() / 'reports')
    finally:
        db.close()


if __name__ == '__main__':
    main()
