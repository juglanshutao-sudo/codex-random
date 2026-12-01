import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from clock_model import reconstruct
from pgn_reader import PgnError, read_games

BASE = Path(__file__).resolve().parents[1]


def check(moves, control='60+2', headers='', tolerance=0):
    src = f'[TimeControl "{control}"]\n{headers}\n{moves}'
    return reconstruct(next(read_games(io.StringIO(src))), tolerance=tolerance)


def run(*args, data=None):
    return subprocess.run([sys.executable, str(BASE / 'scoresheet.py'), *args],
                          cwd=BASE, input=data, text=True, capture_output=True)


class Timings(unittest.TestCase):
    def test_gap(self):
        report = check('1.e4 {[%clk 0:00:59]} e5 2.Nf3 Nc6 3.Bb5 {[%clk 0:00:51]} *')
        span = report['intervals'][-1]
        self.assertEqual((span['plies'], span['delta_s']), ([3, 5], '12'))
        self.assertEqual([r['elapsed_s'] for r in report['rows']], ['3', None, None, None, None])

    def test_nested_variation_and_comments(self):
        report = check('{ [%clk 0:00:12] } 1.e4 (1.d4 { [%clk 0:00:55] } (1.c4))'
                       ' { \n[%clk 0:01:02]\n } e5 $1 ; [%clk 0:00:57]\n*')
        self.assertEqual([r['elapsed_s'] for r in report['rows']], ['0', '5'])

    def test_emt_and_discrepancy(self):
        moves = '1.e4 {[%clk 0:00:58.001] [%emt 0:00:03.000001]} *'
        r = check(moves)
        self.assertEqual((r['rows'][0]['elapsed_s'], r['issues'][0]['emt_minus_clock_s']),
                         ('3.000001', '-0.998999'))
        self.assertFalse(check(moves, tolerance=998999)['issues'])

    def test_clock_gain_and_reanchor(self):
        report = check('1.e4 {[%clk 0:01:05]} e5 2.Nf3 {[%clk 0:01:04]} *')
        self.assertEqual([r['elapsed_s'] for r in report['rows']], [None, None, '3'])
        self.assertEqual(report['issues'][0]['code'], 'clock_gain')

    def test_unsupported_control_keeps_emt(self):
        for tag, kind in [('40/7200:3600', 'staged'), ('*180', 'hourglass'), ('-', 'untimed'),
                          ('?', 'unknown'), ('300d5', 'unsupported')]:
            with self.subTest(tag):
                r = check('1.d4 {[%emt 0:00:01] [%clk 0:00:59]} *', tag)
                self.assertEqual(r['control']['kind'], kind)
                self.assertEqual(r['rows'][0]['elapsed_s'], '1')
                self.assertFalse(r['intervals'])

    def test_conflict_vs_duplicated_readings(self):
        r = check('1.d4 {[%clk 0:00:58] [%clk 0:00:58]} d5 {[%clk 0:00:00] [%clk 0:00:50]} *')
        self.assertEqual([r['elapsed_s'] for r in r['rows']], ['4', None])
        self.assertEqual(r['issues'][0]['code'], 'conflicting_clk')

    def test_invalid_annotation(self):
        r = check('1.e4 {[%clk 0:99:00] [%emt 0:00:01} *')
        self.assertEqual(r['rows'][0]['issues'], ['invalid_clk', 'invalid_emt'])

    def test_interval_conflict_and_bounds(self):
        prefix = '1.e4 {[%emt 0:00:12]} e5 {[%clk 0:00:55]} 2.Nf3 {[%clk 0:00:56]'
        for suffix, reported, residual, status in [
            ('}', [1], '-8', 'conflict'), (' [%emt 0:00:01]}', [1, 3], '-9', 'conflict')
        ]:
            r = check(prefix + suffix + ' *', control='60+0')
            span = r['intervals'][-1]
            self.assertEqual(span['delta_s'], '4')
            self.assertEqual(span['emt_check']['reported_plies'], reported)
            self.assertEqual(span['emt_check']['residual_s'], residual)
            self.assertEqual(span['emt_check']['status'], status)
            self.assertEqual(r['issues'][-1]['code'], 'interval_emt_disagreement')
        partial = check(prefix.replace('0:00:12', '0:00:02') + '} *', control='60+0')
        self.assertEqual(partial['intervals'][-1]['emt_check']['residual_s'], '2')
        self.assertIsNone(partial['rows'][2]['elapsed_s'])
        short = check(prefix.replace('0:00:12', '0:00:02') + ' [%emt 0:00:01]} *', control='60+0')
        self.assertEqual(short['intervals'][-1]['emt_check']['status'], 'conflict')
        within = check(prefix + '} *', control='60+0', tolerance=8_000_000)
        self.assertFalse(within['issues'])

    def test_fen_black(self):
        r = check('18...Kf8 {[%clk 0:00:51]} 19.Kf2 Kg8 {[%clk 0:00:49]} *',
                  headers='[FEN "4k3/8/8/8/8/8/8/4K3 b - - 0 18"]')
        self.assertEqual([(x['side'], x['move'], x['elapsed_s']) for x in r['rows']],
                         [('black', 18, None), ('white', 19, None), ('black', 19, '4')])

    def test_malformed_structure(self):
        for sample in ('1.e4 (1.d4', '1.e4 }', '1.e4 {', '1.e4 8...e5', '[SetUp "1"]\n1.e4',
                       '1.e4 fantasy', '[FEN "bad"]\n1.e4'):
            with self.subTest(sample):
                with self.assertRaises(PgnError):
                    list(read_games(io.StringIO(sample)))


class Command(unittest.TestCase):
    def test_csv_real_game(self):
        result = run('--strict', '-f', 'csv', 'examples/yyznGmXs.pgn')
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual(len(rows), 37)
        self.assertEqual((rows[0]['elapsed_s'], rows[2]['elapsed_s'], rows[-1]['elapsed_s']), ('', '1', '2'))
        self.assertEqual(sum(int(r['elapsed_s'] or 0) for r in rows if r['side'] == 'white'), 28)
        self.assertEqual(sum(int(r['elapsed_s'] or 0) for r in rows if r['side'] == 'black'), 49)

    def test_game_selector_and_jsonl(self):
        result = run('--game', '2', '-f', 'jsonl', 'examples/missing.pgn')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['game'], 2)
        self.assertEqual(run('--game', '3', 'examples/missing.pgn').returncode, 2)

    def test_errors_and_strict(self):
        self.assertEqual(run('-', data='').returncode, 2)
        self.assertEqual(run('--strict', '-', data='1.e4 *').returncode, 1)
        self.assertEqual(run('--tolerance', 'nan').returncode, 2)
        self.assertEqual(run('-f', 'json', '-', data='1.e4 | *').stdout, '')

    def test_opening_override(self):
        pgn = '[TimeControl "30+1"]\n[Site "https://lichess.org/1234abcd"]\n1.e4 {[%clk 0:00:30]} *'
        result = run('--opening', 'base', '-f', 'json', '-', data=pgn)
        self.assertEqual(json.loads(result.stdout)['games'][0]['rows'][0]['elapsed_s'], '1')


if __name__ == '__main__':
    unittest.main()
