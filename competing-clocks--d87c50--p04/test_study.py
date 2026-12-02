import unittest
from study import classify, interval

class DecisionTests(unittest.TestCase):
    def test_intervals_measure_uncertainty_of_mean(self):
        mean, lo, hi = interval([1.0, 3.0, 2.0])
        self.assertEqual(mean, 2)
        self.assertAlmostEqual(hi - mean, 2.497705474412374 / (3 ** 0.5))
        self.assertAlmostEqual(mean - lo, hi - mean)

    def test_boundaries_do_not_sneak_through(self):
        self.assertEqual(classify(-.009, .009, -.01, .01), "supported")
        self.assertEqual(classify(-.01, .01, -.01, .01), "inconclusive")
        self.assertEqual(classify(.011, .012, -.01, .01), "contradicted")
        self.assertEqual(classify(.03, .039, .04, None), "contradicted")
        self.assertEqual(classify(.041, .06, .04, None), "supported")

    def test_all_competitor_fleet_keeps_aj_endpoint_in_registered_decision(self):
        import csv
        import tempfile
        from collections import defaultdict
        from pathlib import Path
        from clocks import curve
        from study import write_analysis

        groups = defaultdict(list)
        with (Path(__file__).parent / "results/fleets.csv").open() as stream:
            for row in csv.DictReader(stream):
                for key in ("replicate", "seed", "horizon", "n", "at_risk"):
                    row[key] = int(row[key])
                for key in ("aj", "aj_other", "survival", "one_minus_km", "truth", "net_truth"):
                    row[key] = float(row[key])
                if row["scenario"] == "strong" and row["replicate"] == 0:
                    at = curve([(1, 2)] * 320).at(row["horizon"])
                    row.update(zip(("at_risk","aj","aj_other","survival","one_minus_km"), at))
                groups[row["scenario"], row["horizon"]].append(row)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            write_analysis(groups, path)
            def read(name):
                with (path / name).open() as stream:
                    return list(csv.DictReader(stream))
            decisions = {r["id"]:r for r in read("decisions.csv")}
            summaries = read("summary.csv")
            missing = read("unsupported.csv")
        self.assertEqual(decisions["H1"]["decision"], "supported")
        self.assertEqual(decisions["H2"]["decision"], "invalid")
        row = next(r for r in summaries if r["scenario"] == "strong" and r["horizon"] == "5")
        self.assertEqual([row[key] for key in ("aj_supported","km_supported","paired_supported")],
                         ["512","511","511"])
        self.assertAlmostEqual(float(row["aj_bias"]), float(decisions["H1"]["mean"]))
        self.assertEqual([(r["horizon"],r["estimator"]) for r in missing],
                         [("2","one_minus_km"),("3","one_minus_km"),("5","one_minus_km")])
