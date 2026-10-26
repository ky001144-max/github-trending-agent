import copy
import json
import os
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.automation import apply_event
from src.collect import ingest, inbox_rows, sheet_rows
from src.db import connect, backup
from src.normalize import normalize_url
from src.reports import classify, generate, period, first_saturday, KST
from src.selections import select, parse_comment


def record(repo='enactic/openarm', source='chatgpt', day='2026-10-26', summary='summary'):
    return dict(collected_at=day, source=source, repo_name=repo, repo_url='https://github.com/' + repo, category='AI', summary=summary)


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = connect(self.root / 'state.db')

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def report(self, kind, day, mode='selected'):
        return generate(self.db, kind, date.fromisoformat(day), self.root / 'reports', mode)

    def count(self, table):
        return self.db.execute('SELECT COUNT(*) FROM ' + table).fetchone()[0]

    def items(self, report):
        return self.db.execute('SELECT repository_id FROM report_items WHERE report_id=? AND active=1 ORDER BY display_number', (report,)).fetchall()

    def test_url_normalization(self):
        for url in ['https://www.github.com/ENACTIC/OpenArm.git/?ref=1#x', 'http://github.com/enactic/openarm/tree/main', 'https://github.com/enactic/openarm/blob/main/a.py', 'https://github.com/enactic/openarm/issues/1']:
            self.assertEqual(normalize_url(url), 'https://github.com/enactic/openarm')

    def test_url_rejections(self):
        for url in ['https://evil.com/a/b', 'https://github.com.evil.com/a/b', 'https://x@github.com/a/b', 'https://github.com/topics/python', 'https://github.com/a/..', 'https://github.com/a/b/unknown', 'https://github.com/a/%2e%2e', 'file:///a/b', 'https://github.com/a']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                normalize_url(url)

    def test_two_sources_three_runs_idempotent(self):
        rows = [record(), record('ENACTIC/OpenArm.git/', 'claude')]
        for _ in range(3):
            ingest(self.db, rows)
        self.assertEqual(self.count('repositories'), 1)
        self.assertEqual(self.count('discoveries'), 2)
        report = self.report('daily', '2026-10-26')
        self.assertEqual(len(self.items(report)), 1)
        text = (self.root / 'reports/daily' / (report + '.md')).read_text(encoding='utf-8')
        self.assertIn('chatgpt', text)
        self.assertIn('claude', text)

    def test_dates_and_summaries_preserved(self):
        ingest(self.db, [record(), record(day='2026-11-02'), record(summary='other')])
        self.assertEqual(self.count('repositories'), 1)
        self.assertEqual(self.count('discoveries'), 3)

    def test_invalid_records_quarantined(self):
        bad = record(); bad['repo_url'] = 'https://bad.example/a/b'
        result = ingest(self.db, [record(), bad, {}, None, record(day='2026-02-30')])
        self.assertEqual(result, {'accepted': 1, 'rejected': 4})
        self.assertEqual(self.count('repositories'), 1)
        self.assertEqual(self.count('quarantine'), 4)

    def test_late_input_stable_numbers(self):
        ingest(self.db, [record('z/z')])
        report = self.report('daily', '2026-10-26')
        before = self.items(report)[0][0]
        ingest(self.db, [record('a/a')])
        self.report('daily', '2026-10-26')
        self.assertEqual(self.items(report)[0][0], before)
        self.assertEqual(len(self.items(report)), 2)

    def test_same_number_different_reports(self):
        ingest(self.db, [record('a/a'), record('b/b', day='2026-10-27')])
        one = self.report('daily', '2026-10-26')
        two = self.report('daily', '2026-10-27')
        with self.db:
            select(self.db, 'weekly', one, '1')
            select(self.db, 'weekly', two, '1')
        self.assertEqual(self.count('selections'), 2)
        self.assertNotEqual(self.items(one)[0][0], self.items(two)[0][0])

    def test_selection_pipeline_and_cancellation(self):
        ingest(self.db, [record(), record('frzyc/fuxa')])
        daily = self.report('daily', '2026-10-26')
        with self.db:
            select(self.db, 'weekly', daily, '1')
            select(self.db, 'weekly', daily, '1')
        weekly = self.report('weekly', '2026-10-30')
        self.assertEqual(len(self.items(weekly)), 1)
        monthly = self.report('monthly', '2026-11-07')
        self.assertEqual(len(self.items(monthly)), 0)
        with self.db:
            select(self.db, 'monthly', weekly, '1')
        self.report('monthly', '2026-11-07')
        self.assertEqual(len(self.items(monthly)), 1)
        with self.db:
            select(self.db, 'weekly', daily, '1', True)
        self.report('weekly', '2026-10-30')
        self.report('monthly', '2026-11-07')
        self.assertEqual(len(self.items(monthly)), 0)

    def test_all_mode_includes_sheet_rows_without_comments(self):
        ingest(self.db, [record(day='2026-10-30'), record('a/a', 'claude', '2026-10-30'), record(day='2026-10-31', source='claude'), record('b/b', day='2026-11-02')])
        weekly = self.report('weekly', '2026-10-30', 'all')
        self.assertEqual(len(self.items(weekly)), 2)
        monthly = self.report('monthly', '2026-11-07', 'all')
        self.assertEqual(len(self.items(monthly)), 2)
        text = (self.root / 'reports/monthly' / (monthly + '.md')).read_text(encoding='utf-8')
        self.assertEqual(text.count('(https://github.com/enactic/openarm)'), 1)
        self.assertNotIn('b/b', text)

    def test_all_mode_is_default(self):
        ingest(self.db, [record(day='2026-09-30')])
        with patch.dict(os.environ):
            os.environ.pop('REPORT_ITEMS', None)
            weekly = generate(self.db, 'weekly', date(2026, 10, 2), self.root / 'reports')
        self.assertEqual(len(self.items(weekly)), 1)
        with patch.dict(os.environ, {'REPORT_ITEMS': 'bad'}), self.assertRaises(ValueError):
            generate(self.db, 'weekly', date(2026, 10, 2), self.root / 'reports')

    def test_category_classification(self):
        cases = {
            'PLC/래더/산업 자동화': 'PLC/래더/자동제어',
            'HMI/SCADA/산업 통신': 'HMI/SCADA/IoT',
            'SCADA/산업 자동화/IoT': 'HMI/SCADA/IoT',
            '로봇/피지컬 AI': '로봇/서보/산업 통신',
            'AI/AI 에이전트': 'AI/에이전트',
            'AI 에이전트/역공학': 'AI/에이전트',
            'AI 코딩/개발 자동화': '바이브 코딩',
            '바이브코딩/코딩 자동화': '바이브 코딩',
            'AI 개발 도구/다이어그램': 'Python/개발 도구',
            '게임 플레이/게이밍 유틸리티': '게임 플레이 유틸리티',
            '서브컬처 게임/게임 플레이 도구': '서브컬처 게임 플레이 도구',
            'vtuber 도구': 'VTuber/캐릭터 AI',
            '요리 레시피': '기타',
        }
        for text, group in cases.items():
            with self.subTest(text=text):
                self.assertEqual(classify(text), group)

    def test_report_grouped_by_category(self):
        rows = [record('a/plc', day='2026-10-30'), record('b/game', day='2026-10-30'), record('c/other', day='2026-10-30')]
        for row, category in zip(rows, ['PLC/래더/자동제어', '게임 플레이/게이밍 유틸리티', '요리']):
            row['category'] = category
        ingest(self.db, rows)
        report = self.report('daily', '2026-10-30')
        text = (self.root / 'reports/daily' / (report + '.md')).read_text(encoding='utf-8')
        plc, game, other = (text.index(h) for h in ('## PLC/래더/자동제어 (1)', '## 게임 플레이 유틸리티 (1)', '## 기타 (1)'))
        self.assertLess(plc, game)
        self.assertLess(game, other)
        self.assertIn('### 1. [a/plc]', text.replace('\\', ''))

    def test_bad_selection_is_atomic(self):
        ingest(self.db, [record()])
        daily = self.report('daily', '2026-10-26')
        with self.assertRaises(ValueError), self.db:
            select(self.db, 'weekly', daily, '1,99')
        self.assertEqual(self.count('selections'), 0)
        with self.assertRaises(ValueError):
            select(self.db, 'monthly', daily, '1')

    def test_cancelled_number_never_reused(self):
        ingest(self.db, [record('a/a'), record('b/b')])
        daily = self.report('daily', '2026-10-26')
        with self.db:
            select(self.db, 'weekly', daily, '1')
        weekly = self.report('weekly', '2026-10-30')
        with self.db:
            select(self.db, 'weekly', daily, '1', True)
            select(self.db, 'weekly', daily, '2')
        self.report('weekly', '2026-10-30')
        active = self.db.execute('SELECT display_number FROM report_items WHERE report_id=? AND active=1', (weekly,)).fetchone()[0]
        self.assertEqual(active, 2)

    def test_period_boundaries(self):
        self.assertEqual(period('weekly', date(2026, 10, 30)), (date(2026, 10, 24), date(2026, 10, 30)))
        self.assertEqual(period('monthly', date(2026, 11, 7)), (date(2026, 10, 1), date(2026, 10, 31)))
        self.assertEqual(period('monthly', date(2027, 1, 2)), (date(2026, 12, 1), date(2026, 12, 31)))
        self.assertEqual(period('monthly', date(2024, 3, 2))[1], date(2024, 2, 29))
        self.assertFalse(first_saturday(date(2026, 11, 14)))
        with self.assertRaises(ValueError):
            period('monthly', date(2026, 11, 14))
        self.assertEqual(datetime(2026, 10, 30, 10, tzinfo=timezone.utc).astimezone(KST).hour, 19)

    def test_weekly_includes_weekend_excludes_other_week(self):
        for day in ['2026-10-23', '2026-10-24', '2026-10-30', '2026-10-31']:
            ingest(self.db, [record('owner/r' + day, day=day)])
            daily = self.report('daily', day)
            with self.db:
                select(self.db, 'weekly', daily, '1')
        self.assertEqual(len(self.items(self.report('weekly', '2026-10-30'))), 2)

    def test_configurable_monthly_cycle_and_saved_period(self):
        self.assertEqual(period('monthly', date(2026, 11, 7), 'cycle'), (date(2026, 10, 3), date(2026, 11, 6)))
        report = self.report('monthly', '2026-11-07')
        with patch.dict(os.environ, {'MONTHLY_PERIOD': 'cycle'}):
            self.report('monthly', '2026-11-07')
        saved = self.db.execute('SELECT period_start,period_end FROM reports WHERE id=?', (report,)).fetchone()
        self.assertEqual(tuple(saved), ('2026-10-01', '2026-10-31'))

    def test_rename_by_github_id(self):
        ingest(self.db, [record('old/name')], lambda url: (100, url))
        daily = self.report('daily', '2026-10-26')
        original = self.items(daily)[0][0]
        ingest(self.db, [record('new/name', 'claude')], lambda url: (100, url))
        self.assertEqual(self.count('repositories'), 1)
        self.assertEqual(self.items(daily)[0][0], original)
        self.assertEqual(self.db.execute('SELECT canonical_url FROM repositories').fetchone()[0], 'https://github.com/new/name')
        ingest(self.db, [record('old/name')])
        self.assertEqual(self.count('repositories'), 1)

    def test_inbox_bad_file_and_csv(self):
        (self.root / 'bad.json').write_text('{bad', encoding='utf-8')
        (self.root / 'good.json').write_text(json.dumps([record()]), encoding='utf-8')
        (self.root / 'more.csv').write_text('collected_at,source,repo_name,repo_url,category,summary\n2026-10-26,claude,OpenArm,https://github.com/enactic/openarm,robot,test\n', encoding='utf-8')
        ingest(self.db, inbox_rows(self.db, self.root))
        self.assertEqual(self.count('discoveries'), 2)
        self.assertEqual(self.count('quarantine'), 1)

    def test_sheet_readonly_and_error_redaction(self):
        fake = MagicMock()
        fake.service_account_from_dict.return_value.open_by_key.return_value.worksheet.return_value.get_all_values.return_value = [list(record().keys()), list(record().values())]
        with patch.dict('sys.modules', {'gspread': fake}), patch.dict(os.environ, {'GOOGLE_CREDENTIALS': '{}', 'SHEET_ID': 'test'}):
            self.assertEqual(sheet_rows()[0]['source'], 'chatgpt')
            self.assertEqual(fake.service_account_from_dict.call_args.kwargs['scopes'], ['https://www.googleapis.com/auth/spreadsheets.readonly'])
            fake.service_account_from_dict.side_effect = Exception('SECRET_CONTENT')
            with self.assertRaisesRegex(RuntimeError, 'Sheets read failed') as context:
                sheet_rows()
            self.assertNotIn('SECRET_CONTENT', str(context.exception))

    def test_sheet_failure_preserves_state(self):
        ingest(self.db, [record()])
        daily = self.report('daily', '2026-10-26')
        with self.db:
            select(self.db, 'weekly', daily, '1')
        with patch.dict(os.environ, {'GOOGLE_CREDENTIALS': 'invalid'}), self.assertRaises(RuntimeError):
            sheet_rows()
        self.assertEqual(self.count('discoveries'), 1)
        self.assertEqual(self.count('selections'), 1)

    def test_backup_and_schema_reopen(self):
        ingest(self.db, [record()])
        backup(self.db, self.root / 'backup.db')
        other = connect(self.root / 'backup.db')
        self.assertEqual(other.execute('SELECT COUNT(*) FROM discoveries').fetchone()[0], 1)
        self.assertEqual(other.execute('PRAGMA foreign_keys').fetchone()[0], 1)
        other.close()

    def test_markdown_untrusted_text(self):
        ingest(self.db, [record(summary='<script>alert(1)</script> [x](javascript:bad) @all\n# heading')])
        report = self.report('daily', '2026-10-26')
        body = (self.root / 'reports/daily' / (report + '.md')).read_text(encoding='utf-8')
        self.assertNotIn('<script>', body)
        self.assertNotIn('[x](javascript:', body)
        self.assertNotIn('@all', body)

    def test_comment_permissions_issue_and_replay(self):
        ingest(self.db, [record()])
        daily = self.report('daily', '2026-10-26')
        event = {'action': 'created', 'repository': {'full_name': 'owner/private'}, 'issue': {'number': 10}, 'comment': {'id': 123, 'user': {'login': 'owner'}, 'body': '/weekly ' + daily + ' 1'}}
        for issue, permission in [(11, 'write'), (10, 'read')]:
            with self.assertRaises(ValueError):
                apply_event(self.db, event, 'owner/private', issue, lambda _: permission)
        apply_event(self.db, event, 'owner/private', 10, lambda _: 'write')
        with self.db:
            select(self.db, 'weekly', daily, '1', True)
        apply_event(self.db, event, 'owner/private', 10, lambda _: 'write')
        self.assertEqual(self.count('selections'), 0)
        self.assertEqual(self.count('processed_events'), 1)

    def test_comment_injection_rejected(self):
        with self.assertRaises(ValueError):
            parse_comment('/weekly daily-2026-10-26 1; echo bad')
        self.assertEqual(parse_comment('/weekly daily-2026-10-26 1,2 --cancel')[-1], True)

    def test_empty_report(self):
        report = self.report('weekly', '2026-10-30')
        text = (self.root / 'reports/weekly' / (report + '.md')).read_text(encoding='utf-8')
        self.assertIn('항목이 없습니다', text)


if __name__ == '__main__':
    unittest.main()
