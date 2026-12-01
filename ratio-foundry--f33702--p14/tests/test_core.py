import unittest

from ratio_foundry import solve


class Core(unittest.TestCase):
    def test_repeated_gears_change_exact_feasibility(self):
        job = dict(stock={"20": 2, "80": 2}, target="16", min_stages=1, max_stages=2)
        report = solve(job)
        self.assertEqual([(row["stages"], row["relative_error"]) for row in report["frontier"]],
                         [(1, "3/4"), (2, "0")])
        self.assertEqual(report["frontier"][1]["witnesses"][0]["pairs"], [[20, 80], [20, 80]])
        job["stock"]["20"] = 1
        self.assertEqual([row["stages"] for row in solve(job)["frontier"]], [1])

    def test_reverse_direction_and_speed_ratio(self):
        report = solve(dict(stock={"20": 1, "80": 1}, target="1/4", direction="opposite"))
        witness = report["frontier"][0]["witnesses"][0]
        self.assertEqual((witness["reduction"], witness["signed_output_per_input"]), ("1/4", "-4"))
        self.assertEqual(solve(dict(stock={"20": 1, "80": 1}, target="1", direction="same"))["status"],
                         "infeasible")


if __name__ == "__main__":
    unittest.main()
