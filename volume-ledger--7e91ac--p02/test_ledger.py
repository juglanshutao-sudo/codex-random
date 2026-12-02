import itertools
import json
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import unittest

from ledger import analyze, load_case, operator, transfer

HERE = Path(__file__).parent
S = (F(0), F(1, 4), F(1, 2), F(3, 4), F(1))
T = (F(0), F(1, 5), F(1, 2), F(9, 10), F(1))


class LedgerTests(unittest.TestCase):
    def test_hand_case(self):
        result = analyze(*load_case(HERE / 'examples/pulse.json'))
        self.assertEqual(result['source_mass'], F(1, 4))
        a, b = result['methods'].values()
        self.assertEqual(a['target_averages'], (0, 0, F(5, 8), 0))
        self.assertEqual(b['target_averages'], (0, 0, F(7, 10), 0))
        self.assertEqual(b['target_mass'], F(7, 25))
        self.assertEqual(b['defect'], (F(-1, 50), F(1, 50), F(3, 100), F(-3, 100)))
        self.assertEqual(b['unit_box_max_abs_error'], F(1, 20))
        self.assertEqual(b['witness'], (0, 1, 1, 0))

    def test_exact_cube_oracle(self):
        result = analyze(S, T, (0, 0, 0, 0))
        for method, row in result['methods'].items():
            P = operator(S, T, method)
            actual = []
            for u in itertools.product((0, 1), repeat=4):
                y = transfer(P, u)
                actual.append(abs(sum((b-a)*v for a,b,v in zip(T,T[1:],y)) - sum(u, F(0))/4))
            self.assertEqual(max(actual), row['unit_box_max_abs_error'])

    def test_split_merge_and_singleton(self):
        u = (F(-3),)
        for method in ('overlap', 'centers'):
            self.assertEqual(transfer(operator((F(0), F(1)), T, method), u), (-3,)*4)
            self.assertEqual(transfer(operator(T, T, method), (1,3,2,-2)), (1,3,2,-2))
        self.assertEqual(transfer(operator(S, (F(0), F(1)), 'overlap'), (1,2,3,4)), (F(5,2),))

    def test_bad_input(self):
        for s, t, u in [(S, (0,2), (1,2,3,4)), (S, (0,0,1), (1,2,3,4)),
                          (S, T, (1,2)), ((0,), T, ()), (S, (1,0), (1,2,3,4))]:
            with self.assertRaises(ValueError):
                analyze(s, t, u)

    def test_cli_prints_exact_json(self):
        run = subprocess.run([sys.executable, str(HERE/'ledger.py'), str(HERE/'examples/pulse.json')],
                             text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout)['methods']['centers']['unit_box_max_abs_error'], '1/20')


if __name__ == '__main__':
    unittest.main()
