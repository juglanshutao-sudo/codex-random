import unittest

from dense_audit import config_minima, replay
from study import check_compare_budget


class ReviewTests(unittest.TestCase):
    def test_cli_budget(self):
        check_compare_budget(128, .008)
        for n, t in ((4, 1e308), (10**100, .01), (128, 1e7)):
            with self.assertRaisesRegex(ValueError, "budget"):
                check_compare_budget(n, t)

    def test_dense_early_mixed_flip(self):
        rows = config_minima(128, "early", 4/128**2)
        for method, cost in (("Euler", 11), ("STS", 12)):
            best = min((r for r in rows if r["method"] == method and r["field"] == "mixed"
                        and r["tolerance"] == .0001 and r["calls"] is not None),
                       key=lambda r: r["calls"])
            self.assertEqual(best["calls"], cost)
            self.assertLessEqual(replay(best)[0], .0001)


if __name__ == "__main__":
    unittest.main()
