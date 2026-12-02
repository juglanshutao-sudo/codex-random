import math
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

import witness as w


class Arithmetic(unittest.TestCase):
    def test_local_residual_reconstructs_exact_operation(self):
        values = (-3.7, -1.0, 0.0, 2 ** -65, math.nextafter(1.0, 2), 1.875, 3199.375)
        for a in values:
            for b in values:
                for op, expected in [(w.two_sum, F(a) + F(b)), (w.two_product, F(a) * F(b))]:
                    rounded, residual = op(a, b)
                    self.assertEqual(F(rounded) + F(residual), expected)

    def test_signed_factor_and_transfer_coefficients(self):
        for case in w.cases():
            x = F(case.x)
            value = w.horner(case.coefficients, x)
            self.assertEqual(value, case.factored(x))
            self.assertEqual(len(case.coefficients), case.degree + 1)

    def test_trace_replays_ordinary_and_compensation(self):
        case = next(c for c in w.cases() if c.key == 'main-n10-plus-m23-k12')
        row, steps = w.evaluate(case, trace=True)
        self.assertEqual(len(steps), case.degree)
        self.assertEqual(steps[-1]['rounded_sum'], row['ordinary'])
        self.assertEqual(steps[-1]['rounded_sum'] + steps[-1]['correction'], row['compensated'])

    def test_protocol_ties_and_boundary(self):
        self.assertFalse(w.qualifies(F(0), F(0), F(1)))
        self.assertTrue(w.qualifies(F(100), F(1), F(1_000_001)))
        self.assertFalse(w.qualifies(F(100), F(1), F(1_000_000)))
        self.assertFalse(w.qualifies(F(99), F(1), F(1_000_001)))

    def test_locked_denominator(self):
        rows = [w.evaluate(c)[0] for c in w.cases()]
        self.assertEqual(len(set(r['case'] for r in rows)), len(rows))
        primary = [r for r in rows if r['family'] == 'main']
        self.assertEqual(len(primary), 480)
        self.assertEqual(sum(r['in_primary'] for r in primary),
                         sum(10**8 <= F(r['kappa_exact']) <= 10**24 for r in primary))
        # The protocol treats discrepancies as experimental observations.
        for r in rows:
            exact = F(r['truth'])
            observed = float(w.Decimal(r['decimal160']))
            self.assertEqual(r['decimal_matches'], F(observed) == F(float(exact)))
            if not r['decimal_matches']:
                self.assertEqual((F(observed) + F(float(exact))) / 2, exact)
                self.assertTrue(r['mismatch_at_midpoint'])
        for r in rows:
            if r['family'] == 'root':
                self.assertIsNone(r['comp_rel_error'])
                self.assertFalse(r['in_primary'])

    def test_verdict_requires_every_registered_case_once(self):
        rows = [w.evaluate(c)[0] for c in w.cases()]
        for invalid in ([r for r in rows if r['decimal_matches']], rows + rows[:1],
                        [rows[1], *rows[1:]], rows[:-1]):
            with self.assertRaisesRegex(ValueError, 'grid'):
                w.summarize(invalid)

    def test_written_evidence_is_repeatable(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            rows = [w.evaluate(c)[0] for c in w.cases()]
            w.write_sweep(Path(a), rows)
            w.write_sweep(Path(b), rows)
            for name in ['cases.csv', 'report.md', 'summary.json']:
                self.assertEqual((Path(a) / name).read_bytes(), (Path(b) / name).read_bytes())
