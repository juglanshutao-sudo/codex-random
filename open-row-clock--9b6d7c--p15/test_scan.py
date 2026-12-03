"""V3: hand-analysis of a moving tail plus an independent cost experiment."""
import unittest

from arrival_scan import finish_order, scan
from clock import load_json


class ScanTests(unittest.TestCase):
    def test_piecewise_tail(self):
        data = load_json('examples/late.json')
        for r in scan(data, 'A3', 3, 35):
            t = r['arrival']
            # The pre-tail FIFO finishes A2@23 retaining A. Hit-first either
            # selects A3 by t=5, or finishes B1@11 retaining B.
            self.assertEqual(r['fifo_finish'], max(23, t) + 1)
            self.assertEqual(r['hit_first_finish'], 12 if t <= 5 else max(11, t)+5)
            self.assertEqual(r['delta_finish'], r['delta_busy']+r['delta_idle'])
            self.assertEqual(r['delta_busy'], -4*r['delta_hits'])
        self.assertEqual(data, load_json('examples/late.json'))

    def test_regimes_and_boundary_neighbors(self):
        data = load_json('examples/late.json')
        rows = list(scan(data, 'A3', 18, 20))
        self.assertEqual([finish_order(r) for r in rows], ['命中优先较早', '同时完成', 'FIFO 较早'])
        self.assertEqual([r['delta_finish'] for r in rows], [-1, 0, 1])
        self.assertEqual([(r['delta_busy'], r['delta_idle']) for r in rows],
                         [(-8, 7), (-8, 8), (-8, 9)])

    def test_modified_costs(self):
        data = load_json('examples/late.json')
        data['costs']['PRE'] = 4
        # At late t, FIFO begins its final A hit at max(31,t); hit-first had
        # drained B at 13. A conflicting A now takes 7 rather than 5.
        by_time = {r['arrival']:r for r in scan(data, 'A3', 20, 36)}
        self.assertEqual(by_time[25]['delta_finish'], 0)
        self.assertEqual(by_time[24]['delta_finish'], -1)
        self.assertEqual(by_time[26]['delta_finish'], 1)
        self.assertEqual(by_time[36]['fifo_finish'], 37)
        self.assertEqual(by_time[36]['hit_first_finish'], 43)

    def test_validation(self):
        data = load_json('examples/late.json')
        for args in [('absent', 0, 0), ('A3', 3, 2), ('A3', -1, 2),
                     ('A3', 3, 10001), ('A3', 0, 256)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                list(scan(data, *args))
        self.assertEqual(len(list(scan(data, 'A3', 10000, 10000))), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
