import json
from collections import Counter
from fractions import Fraction
from itertools import permutations
from pathlib import Path
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dimer import deposit, geometry, save_output
from terminal import ring_law

ROOT = Path(__file__).resolve().parents[1]


def invoke(*args):
    return subprocess.run([sys.executable, '-B', str(ROOT / 'dimer.py'), *args],
                          capture_output=True, text=True)


class FollowupTests(unittest.TestCase):
    def test_unusable_parent_recovery(self):
        with TemporaryDirectory() as temp:
            parent = Path(temp) / 'original'
            parent.write_text('keep')
            command = ['layout', '--gaps', '4', '--seeds', '1', '--reps', '2', '--out']
            failed = invoke(*command, parent / 'nested')
            self.assertEqual(failed.returncode, 2)
            self.assertIn('输出失败', failed.stderr)
            self.assertNotIn('Traceback', failed.stderr)
            self.assertEqual(parent.read_text(), 'keep')
            target = Path(temp) / 'fresh' / 'result'
            self.assertEqual(invoke(*command, target).returncode, 0)
            self.assertTrue((target / 'summary.json').is_file())

    def test_interrupted_bundle(self):
        with TemporaryDirectory() as temp:
            target = Path(temp) / 'study'
            with patch.object(Path, 'write_text', side_effect=OSError('disk full')):
                with self.assertRaises(OSError):
                    save_output(target, [], {}, 'report')
            self.assertEqual(list(Path(temp).iterdir()), [])
            save_output(target, [], {}, 'report')
            self.assertEqual(len(list(target.iterdir())), 3)

    def test_variance_matched_design(self):
        with TemporaryDirectory() as temp:
            target = Path(temp) / 'control'
            run = invoke('explore', '--out', target)
            self.assertEqual(run.returncode, 0, run.stderr)
            summary = json.loads((target / 'summary.json').read_text())
            expected = [Fraction(55,6), Fraction(185,189)]
            for index, exact in enumerate(expected):
                m = summary['contrasts'][2*index]['mean_gap']
                even, odd = summary['layouts'][3*index:3*index+2]
                for group in (even, odd):
                    self.assertEqual(statistics.pvariance(group['gaps']), 1)
                    self.assertEqual(group['free_sites'], 8*m)
                    self.assertEqual(group['total_sites'], 8*m+8)
                self.assertTrue(all(x%2 == 0 for x in even['gaps']))
                self.assertTrue(all(x%2 == 1 for x in odd['gaps']))
                self.assertEqual(Fraction(summary['contrasts'][2*index]['exact_difference_pp']),exact)

            self.assertEqual(summary['contrasts'][-1]['exact_difference_pp'], '5/126')
            for a in summary['layouts']:
                d = a['terminal_distribution']
                self.assertEqual(sum(o['draws'] for o in d['outcomes']), 1200)
                self.assertEqual(sum(Fraction(o['probability']) for o in d['outcomes']), 1)
            self.assertEqual(summary['layouts'][1]['terminal_distribution']['variance_sites_squared'],'0')
            self.assertEqual(summary['layouts'][2]['terminal_distribution']['variance_sites_squared'],'64/9')

    def test_distribution_against_all_ring_permutations(self):
        for gaps in ([0, 4], [4, 2], [5, 0], [3], [0, 1]):
            cells = geometry(gaps)
            hist = Counter(deposit(cells, order).count(1) for order in permutations(range(len(cells))))
            truth = {k: Fraction(count, hist.total()) for k, count in hist.items()}
            self.assertEqual(ring_law(gaps), truth)
