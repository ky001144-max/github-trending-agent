import argparse
import json
import sys
from datetime import date

from .collect import github_identity, inbox_rows, ingest, sheet_rows
from .db import backup, connect
from .reports import generate, today
from .selections import select

SEEDS = ['midea-ai/SemaPLC', 'enactic/openarm', 'morluto/rea', 'frzyc/FUXA', 'frzyc/genshin-optimizer']


def main():
    parser = argparse.ArgumentParser(description='GitHub Trending 통합 수집/선택/보고서')
    parser.add_argument('--db', default='data/trending.db')
    commands = parser.add_subparsers(dest='command', required=True)
    collect = commands.add_parser('collect')
    collect.add_argument('--inbox', default='inbox')
    collect.add_argument('--sheets', action='store_true')
    collect.add_argument('--github', action='store_true')
    report = commands.add_parser('report')
    report.add_argument('kind', choices=['daily', 'weekly', 'monthly'])
    report.add_argument('--date', type=date.fromisoformat, default=today())
    report.add_argument('--output', default='reports')
    selection = commands.add_parser('select')
    selection.add_argument('stage', choices=['weekly', 'monthly'])
    selection.add_argument('--report', required=True)
    selection.add_argument('--numbers', required=True)
    selection.add_argument('--cancel', action='store_true')
    commands.add_parser('seed')
    saved = commands.add_parser('backup')
    saved.add_argument('--output', required=True)
    args = parser.parse_args()
    db = connect(args.db)
    try:
        if args.command == 'collect':
            # Read remote input before any mutation; remote errors preserve DB.
            rows = sheet_rows() if args.sheets else []
            rows.extend(inbox_rows(db, args.inbox))
            print(json.dumps(ingest(db, rows, github_identity if args.github else None)))
        elif args.command == 'report':
            print(generate(db, args.kind, args.date, args.output))
        elif args.command == 'select':
            with db:
                select(db, args.stage, args.report, args.numbers, args.cancel)
            print('Selection saved')
        elif args.command == 'seed':
            with db:
                db.executemany('INSERT OR IGNORE INTO imported_interest VALUES (?,?)', [('https://github.com/' + name.lower(), 'legacy interest; selection stage/date unverified') for name in SEEDS])
            print('5 imported interests preserved; not promoted to reports')
        elif args.command == 'backup':
            backup(db, args.output)
    except (ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    finally:
        db.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
