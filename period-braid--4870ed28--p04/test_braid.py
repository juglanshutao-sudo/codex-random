import unittest

from braid import audit, contrast_weights, dot, schedule


class DesignTests(unittest.TestCase):
    def test_williams_periods_and_ordered_pairs(self):
        for k in range(3, 13):
            rows = schedule(k, "williams")
            self.assertEqual(len(rows), k * (2 if k % 2 else 1))
            self.assertTrue(all(sorted(row) == list(range(k)) for row in rows))
            report = audit(rows)
            self.assertTrue(report["period_balanced"])
            self.assertTrue(report["predecessor_balanced"])

    def test_cyclic_four_has_only_four_directed_transitions(self):
        report = audit(schedule(4, "cyclic"))
        self.assertEqual(report["predecessor_by_current"],
                         [[0, 3, 0, 0], [0, 0, 3, 0], [0, 0, 0, 3], [3, 0, 0, 0]])
        self.assertTrue(report["period_balanced"])
        self.assertFalse(report["predecessor_balanced"])

    def test_preregistered_complete_data_bias(self):
        for k in (4, 5):
            for design in ("cyclic", "williams"):
                rows = schedule(k, design)
                cells = [(s, p, t, row[p-1] if p else -1)
                         for s, row in enumerate(rows) for p, t in enumerate(row)]
                y = [2*s + p/5 + t*1.5/(k-1) + (prev == k-1) for s,p,t,prev in cells]
                for adjusted in (False, True):
                    weights = contrast_weights(cells, k, adjusted)
                    expected = 0 if adjusted else -(1 if design == "williams" else k-1)/k
                    self.assertAlmostEqual(dot(weights, y)-1.5, expected, places=10)

    def test_first_period_only_is_unidentifiable(self):
        cells = [(s, 0, s % 4, -1) for s in range(8)]
        self.assertIsNone(contrast_weights(cells, 4, False))
        self.assertIsNone(contrast_weights(cells, 4, True))


if __name__ == "__main__":
    unittest.main()
