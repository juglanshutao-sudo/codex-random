import unittest
from checker import check


class ContextTests(unittest.TestCase):
    def test_skip_false_and_unknown_keep_true(self):
        case = {"domains": {"x": [None, -1, 0, 1]}, "assume": "x >= 0",
                "left": "x = 1", "right": "x IS NOT NULL AND x = 1"}
        r = check(case, verify=True)
        self.assertEqual(r["context"], {"predicate": "x >= 0",
                         "true": 2, "false": 1, "unknown": 1})
        self.assertEqual(r["examined_rows"], 2)
        self.assertTrue(r["expression"]["equivalent"])
        self.assertEqual(r["sqlite"]["checked_rows"], 4)

    def test_impossible_context(self):
        r = check({"domains": {"x": [None, 2]}, "assume": "x <> x",
                   "left": "x = 2", "right": "FALSE"}, verify=True)
        self.assertEqual(r["examined_rows"], 0)
        self.assertIsNone(r["where"]["equivalent"])
        self.assertEqual(sum(sum(c.values()) for c in r["joint_counts"].values()), 0)

    def test_independent_minima(self):
        # First expression difference UNKNOWN/FALSE, later WHERE difference TRUE/FALSE.
        r = check({"domains": {"x": [1, None, -1, 0]}, "assume": "x <> -1 OR x IS NULL",
                   "left": "x >= 1", "right": "FALSE"}, verify=True)
        self.assertEqual(r["expression"]["witness"]["row"], {"x": None})
        self.assertEqual(r["where"]["witness"]["row"], {"x": 1})
        self.assertEqual(r["where"]["witness"]["index"], 4)
