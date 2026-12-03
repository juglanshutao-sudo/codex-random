import unittest
from fractions import Fraction

from die import analyze, trace, distribution
from experiments.v0 import trial


class DiceTests(unittest.TestCase):
    def test_enumerated_tapes(self):
        for n, b in [(n, b) for n in range(1, 65) for b in range(7)] + [(3, 14), (17, 14), (63, 14)]:
            for mode in ('block', 'fdr'):
                raw = trial(n, b, mode == 'fdr')
                computed = distribution(n, b, mode)
                self.assertEqual([int(p * (1 << b)) for p in computed['faces']], raw['face_counts'])
                self.assertEqual(computed['timeout'], Fraction(raw['tail']))
                self.assertEqual(computed['stopped_by_depth'],
                                 [Fraction(raw['stopped_at_depth'].get(t, 0), 1 << b) for t in range(b + 1)])

    def test_recovery_trace(self):
        fast = trace(17, 8, '10001011101', 'fdr')
        slow = trace(17, 8, '10001011101', 'block')
        self.assertEqual((fast['used'], fast['face'], fast['unused']), (6, 0, '11101'))
        self.assertEqual((slow['status'], slow['used']), ('预算用尽', 8))
        self.assertEqual(trace(3, 10, '11', 'fdr')['status'], '位串用尽')
        self.assertEqual(trace(1, 0, '000', 'fdr')['unused'], '000')

    def test_bound_and_failure_criterion(self):
        data = analyze(17, 64, '')
        self.assertGreater(data['saved_fraction'][0], Fraction(1, 5))
        for n in (1, 2, 4, 8, 16, 32, 64):
            result = analyze(n, 64, '')
            self.assertEqual(result['saved_bits'], [0, 0])

    def test_bad_inputs(self):
        for bad in [(0, 2, ''), (65, 2, ''), (1, -1, ''), (1, 257, ''), (3, 1, '02')]:
            with self.assertRaises(ValueError):
                analyze(*bad)

    def test_cycle_exact_and_ties(self):
        ties = []
        for n in range(1, 65):
            report = analyze(n, 0, '')
            if report['exact_saved_bits'] == 0:
                ties.append(n)
            self.assertLessEqual(report['cycle']['states'], n - 1)
            for b in (0, 1, 6, 14, 64, 256):
                finite = distribution(n, b, 'fdr')
                self.assertLessEqual(finite['expected_low'], report['cycle']['mean'])
                self.assertLessEqual(report['cycle']['mean'], finite['expected_high'])
        self.assertEqual(ties, [1, 2, 3, 4, 7, 8, 15, 16, 31, 32, 63, 64])
        self.assertEqual(analyze(17, 6, '')['exact_saved_fraction'], Fraction(31, 80))
        self.assertEqual(analyze(6, 3, '')['exact_saved_fraction'], Fraction(1, 12))
        self.assertIsNone(analyze(1, 0, '')['exact_saved_fraction'])

    def test_cycle_limit_boundary(self):
        partial = analyze(61, 14, '', 59)
        complete = analyze(61, 14, '', 60)
        self.assertEqual(partial['cycle']['status'], 'limit')
        self.assertIsNone(partial['exact_saved_bits'])
        self.assertEqual(complete['cycle']['period'], 60)
        exact = complete['cycle']['mean']
        self.assertLessEqual(partial['methods']['fdr']['expected_low'], exact)
        self.assertLessEqual(exact, partial['methods']['fdr']['expected_high'])
        for limit in (-1, 65):
            with self.assertRaises(ValueError):
                analyze(17, 6, '', limit)

    def test_equal_capped_means_and_unequal_timeouts(self):
        methods = analyze(17, 6, '')['methods']
        for item in methods.values():
            self.assertEqual(item['capped_bits'], Fraction(175, 32))
        self.assertEqual(methods['fdr']['timeout'], Fraction(13, 64))
        self.assertEqual(methods['block']['timeout'], Fraction(15, 32))
