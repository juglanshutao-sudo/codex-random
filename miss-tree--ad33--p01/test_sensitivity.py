import unittest

from sensitivity import envelope, hit_only_costs


class SensitivityTests(unittest.TestCase):
    def test_root_stays_fixed_while_path_changes(self):
        r = envelope([1, 6, 8, 0, 3, 5, 3], [3, 8, 7, 2, 6, 3, 7, 4], 3, 40)
        self.assertEqual(r["shapes"], 429)
        self.assertEqual({row["root"] for row in r["samples"]}, {2})
        self.assertEqual([(s["after"], s["before"], s["base"], s["depth"]) for s in r["segments"]],
                         [("0", "4", 172, 4), ("4", "17", 176, 3), ("17", None, 193, 2)])
        by_t = {r["t"]: r for r in r["samples"]}
        self.assertEqual((by_t["4"]["optimal_depths"], by_t["17"]["optimal_depths"]), ([3, 4], [2, 3]))
        self.assertEqual((by_t["0"]["path"], by_t["4"]["path"], by_t["17"]["path"]),
                         ([2, 5, 4, 3], [2, 5, 3], [2, 3]))

    def test_boundary_ties_and_empty_tree(self):
        r = envelope([0] * 4, [0] * 5, 2, 2)
        zero = r["samples"][0]
        self.assertEqual((zero["optimal_depths"], zero["optimal_shapes"]), ([2, 3, 4], 14))
        r = envelope([], [3], 0, 2)
        self.assertTrue(all(row["cost"] == "0" and row["root"] is None for row in r["samples"]))

    def test_hit_only_costs_replayed_on_same_workload(self):
        r = hit_only_costs(127)
        self.assertEqual((r["hit_only"]["cost"], r["combined"]["cost"], r["extra_comparisons"]),
                         (700000769, 100000889, 599999880))
