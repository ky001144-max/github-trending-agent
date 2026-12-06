import csv
import tempfile
import unittest
from pathlib import Path

from src import rank_sync

HEADER = rank_sync.HEADER


def row(day='2026-12-06', period='최근 일주일', kind='본', rank='1', repo='a/b', gain='100', cat='', idx='', summary='요약'):
    return [day, period, kind, rank, repo, 'https://github.com/' + repo, gain, cat, idx, summary]


class RankSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_parse_rejects_bad_header(self):
        with self.assertRaises(ValueError):
            rank_sync.parse([['wrong'], row()])

    def test_parse_skips_blank_and_non_github_rows(self):
        bad = row(repo='x/y')
        bad[5] = 'https://example.com/x'
        rows = rank_sync.parse([HEADER, row(), [''] * 14, bad])
        self.assertEqual([r['repo_name'] for r in rows], ['a/b'])

    def test_merge_is_idempotent_and_sheet_wins(self):
        first = rank_sync.parse([HEADER, row(summary='old')])
        again = rank_sync.parse([HEADER, row(summary='new'), row(rank='2', repo='c/d')])
        merged = rank_sync.merge(rank_sync.merge([], first), again)
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0]['summary'], 'new')
        self.assertEqual(rank_sync.merge(merged, again), merged)

    def test_main_writes_csv_and_report_from_local_input(self):
        source = self.root / 'tab.csv'
        with source.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerows([HEADER, row(gain='14537', repo='stablyai/orca'),
                              row(kind='번외', rank='17', repo='blakeblackshear/frigate', gain='210', cat='비전', idx='×70 (평소 3)')])
        out_csv, out_dir = self.root / 'data' / 'rank.csv', self.root / 'reports'
        args = ['--input', str(source), '--csv', str(out_csv), '--reports', str(out_dir)]
        self.assertEqual(rank_sync.main(args), 0)
        report = (out_dir / '2026-12-06.md').read_text(encoding='utf-8')
        self.assertIn('[stablyai/orca](https://github.com/stablyai/orca) | +14,537', report)
        self.assertIn('번외', report)
        self.assertIn('×70', report)
        self.assertEqual(len(rank_sync.read_csv(out_csv)), 2)
        # Second run changes nothing.
        before = out_csv.read_text(encoding='utf-8')
        self.assertEqual(rank_sync.main(args), 0)
        self.assertEqual(out_csv.read_text(encoding='utf-8'), before)


class RankDetailTests(unittest.TestCase):
    def test_old_ten_column_sheet_still_parses(self):
        rows = rank_sync.parse([rank_sync.BASE, row()])
        self.assertEqual(rows[0]['what_it_is'], '')

    def test_detail_columns_render(self):
        detail = row() + ['설명', '기능1, 기능2', 'pip 설치', 'PLC에 응용']
        rows = rank_sync.parse([HEADER, detail])
        text = rank_sync.render('2026-12-06', rows)
        self.assertIn('### 상세 설명', text)
        self.assertIn('- **주요 기능:** 기능1, 기능2', text)
        self.assertIn('- **관심 포인트:** PLC에 응용', text)

    def test_no_detail_section_without_details(self):
        self.assertNotIn('상세 설명', rank_sync.render('2026-12-06', rank_sync.parse([HEADER, row()])))


if __name__ == '__main__':
    unittest.main()
