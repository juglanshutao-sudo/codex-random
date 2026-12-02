import csv
import io
import itertools
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from experiment import BASE, counter, run
from ledger import HOUR, read_anchors, reconstruct, shares


class LedgerTests(unittest.TestCase):
    def test_sharp_bounds_and_rounded_allocation(self):
        for width in range(1, 5):
            cap = 3
            possible = {}
            for x in itertools.product(range(cap + 1), repeat=width):
                possible.setdefault(sum(x), []).append(x)
            for total, vectors in possible.items():
                anchors = [(BASE, 65), (BASE + width * HOUR, 65 + total)]
                rows = list(reconstruct(anchors, cap=cap))
                for col, row in enumerate(rows):
                    self.assertEqual((row['lower_ticks'], row['upper_ticks']),
                                     (min(v[col] for v in vectors), max(v[col] for v in vectors)))
                for w in itertools.product(range(3), repeat=width):
                    self.assertIn(tuple(shares(total, w, cap)), vectors)

    def test_sparse_history_and_no_history(self):
        history = counter([0] * 72)
        target = counter([1, 3], *history[-1])
        sparse = [target[0], target[-1]]
        self.assertEqual(next(reconstruct(sparse, history))['basis'], 'uniform_zero_history')
        self.assertEqual(next(reconstruct(sparse))['basis'], 'uniform_sparse_history')

    def test_reject_lookahead(self):
        with self.assertRaisesRegex(ValueError, 'extends past'):
            list(reconstruct(counter([1]), counter([1])))

    def test_history_and_target_are_one_counter(self):
        for delta, first in [(0, 11), (0, 9), (1, 9)]:
            target = [(BASE + delta*HOUR, first), (BASE + (delta+1)*HOUR, first+3)]
            with self.subTest(delta=delta, first=first), self.assertRaises(ValueError):
                list(reconstruct(target, [(BASE-HOUR, 0), (BASE, 10)]))

    def test_submicrosecond_time_is_not_on_grid(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "anchors.csv"
            p.write_text("time,reading_ticks\n2024-01-01T00:00:00.0000009Z,0\n2024-01-01T01:00Z,1\n")
            with self.assertRaises(ValueError):
                read_anchors(p)

    def test_huge_counter_precision(self):
        n = 10 ** 24
        rows = list(reconstruct([(BASE, n), (BASE + 4 * HOUR, n + 7)]))
        self.assertEqual([r['estimate_ticks'] for r in rows], [2, 2, 2, 1])

    def test_fractional_utc_offset(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'anchors.csv'
            for value, valid in [('00:00:00+00:00:00.5', False),
                                 ('00:00:00.500000+00:00:00.500000', True),
                                 ('00:59:59.500000-00:00:00.5', True)]:
                with self.subTest(value=value):
                    p.write_text('time,reading_ticks\n2024-01-01T' + value +
                                 ',0\n2024-01-01T02:00Z,1\n')
                    if valid:
                        self.assertEqual(read_anchors(p)[0][0].microsecond, 0)
                    else:
                        with self.assertRaisesRegex(ValueError, 'off the UTC hour'):
                            read_anchors(p)

    def test_invalid_input_preserves_report(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'out.csv'
            inp = Path(d) / 'in.csv'
            out.write_text('prior report')
            inp.write_text('time,reading_ticks\n2024-01-01T00:00Z,0\n2024-01-01T01:00Z,1\n2024-01-01T03:00Z,12\n')
            p = subprocess.run([sys.executable, 'ledger.py', str(inp), '--max-per-hour', '2',
                                '--output', str(out)], capture_output=True, text=True)
            self.assertEqual((p.returncode, out.read_text(), p.stdout), (2, 'prior report', ''))
            self.assertIn('exceeds capacity', p.stderr)

    def test_offsets_repeated_time_and_reset(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'in.csv'
            header = 'time,reading_ticks\n2024-01-01T00:00Z,5\n'
            for line in ['2024-01-01T01:00+01:00,5', '2024-01-01T01:00Z,4',
                         '2024-01-01T01:30Z,6', '2024-01-01T01:00,6']:
                p.write_text(header + line + '\n')
                with self.assertRaises(ValueError):
                    read_anchors(p)
            p.write_text(header + '2024-01-01T02:00+01:00,9\n')
            self.assertEqual(next(reconstruct(read_anchors(p)))['estimate_ticks'], 4)

    def test_paired_challenge(self):
        records = run()
        self.assertEqual([records[s]['phase_wins'] for s in ['stable', 'phase_shift', 'flat']], [12, 0, 0])


if __name__ == '__main__':
    unittest.main()
