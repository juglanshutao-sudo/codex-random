"""Numerical checks against expanded-row estimators, plus seeded replay."""
import csv
import gzip
import sys
import unittest
from pathlib import Path

import numpy as np

from agreement import METHODS, Z, PartMoments, estimates, intervals
from study import CASES, TRUE, load_sample, sample, stream


class CheckMethods(unittest.TestCase):
    def test_fixed_picks_against_explicit_expansion(self):
        parts = [np.array([1., 4.]), np.array([8.]), np.array([-2., 0., 5.])]
        p = PartMoments.from_pairs(np.repeat([0,1,2], [2,1,3]),
                                   np.concatenate(parts), np.zeros(6))
        picks = np.array([[1,0,1],[2,2,0],[1,1,1],[2,1,0]])
        row, unit, _ = estimates(p, picks)
        for i, draw in enumerate(picks):
            chunks = [parts[j] for j in draw]
            d = np.concatenate(chunks)
            np.testing.assert_allclose(row[i], [d.mean()-Z*d.std(ddof=1),d.mean()+Z*d.std(ddof=1)])
            means = np.array([chunk.mean() for chunk in chunks])
            within = np.mean([np.mean((c-c.mean())**2) for c in chunks])
            sigma = np.sqrt(within + means.var(ddof=1))
            np.testing.assert_allclose(unit[i], [means.mean()-Z*sigma,means.mean()+Z*sigma])

    def test_one_repeat_all_methods_bootstrap_identity(self):
        case = CASES["single"]
        p = PartMoments.from_pairs(*sample(case, 832, 0))
        fit = intervals(p, stream(832, case, 0, 1), 201)
        np.testing.assert_allclose(fit["cluster_rows"], fit["cluster_parts"], atol=1e-12)

    def test_duplicate_pairs_do_not_change_part_estimator(self):
        a = np.array([2.,6.,7.,8.,11.,12.,21.,28.])
        base = PartMoments.from_pairs(np.arange(8), a, a*0)
        copied = PartMoments.from_pairs(np.repeat(np.arange(8), 10), np.repeat(a,10), np.zeros(80))
        def fit(p):
            return intervals(p, np.random.default_rng(22), 199)
        first, second = fit(base), fit(copied)
        np.testing.assert_allclose(first["cluster_parts"], second["cluster_parts"], atol=1e-11)
        self.assertLess(np.diff([second["iid_rows"][1][0], second["iid_rows"][2][0]])[0],
                        np.diff([first["iid_rows"][1][0], first["iid_rows"][2][0]])[0] / 2)

    def test_outlier_resampling_matches_independent_expansion_and_cli(self):
        import subprocess
        sample_path = Path(__file__).parent / "evidence/regression/outlier.csv"
        p = load_sample(sample_path)
        values = np.array([1e8, 0, .25, .5])
        picks = np.random.default_rng(1).integers(4, size=(10000, 4))
        expanded = values[picks]
        expected = np.stack((expanded.mean(1) - Z * expanded.std(1, ddof=1),
                             expanded.mean(1) + Z * expanded.std(1, ddof=1)), axis=1)
        row, part, _ = estimates(p, picks)
        np.testing.assert_allclose(row, expected, atol=1e-12, rtol=1e-14)
        np.testing.assert_allclose(part, expected, atol=1e-12, rtol=1e-14)
        result = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("study.py")),
                                 "analyze", str(sample_path), "--seed", "1", "--draws", "10000"],
                                check=True, capture_output=True, text=True)
        ci = np.quantile(expected, [.025, .975], axis=0)
        for k, line in enumerate(result.stdout.splitlines()[2:]):
            e = k % 2
            self.assertIn(f"[{ci[0,e]:.6f}, {ci[1,e]:.6f}]", line)

    def test_input_and_zero_spread(self):
        with self.assertRaises(ValueError):
            PartMoments.from_pairs(["a","a"], [1,2], [0,0])
        with self.assertRaises(ValueError):
            PartMoments.from_pairs(["a","b"], [np.nan,2], [0,0])
        p = PartMoments.from_pairs([0,0,1,1], [5,5,5,5], [3,3,3,3])
        for values in intervals(p, np.random.default_rng(1), 99).values():
            np.testing.assert_array_equal(values, np.full((3,2), 2.0))

    def test_target_and_informative_row_shift(self):
        # Half-normal sign split changes E[U] for rows; the part-first marginal stays unchanged.
        from scipy.integrate import quad
        from scipy.stats import norm
        tau = np.sqrt(0.8)
        row_mean = sum(m*quad(lambda x: x*norm.pdf(x,scale=tau), l,h)[0]
                       for l,h,m in [(-np.inf,0,2),(0,np.inf,8)]) / 5
        self.assertAlmostEqual(row_mean, .6*tau*np.sqrt(2/np.pi), places=12)
        self.assertAlmostEqual(norm.cdf(TRUE[1]-.4)-norm.cdf(TRUE[0]-.4), .95)


def verify_output(path):
    import json
    import math
    from collections import defaultdict
    totals = defaultdict(list)
    details = {}
    manifest = json.loads((path/"run.json").read_text())
    with gzip.open(path/"trials.csv.gz", "rt") as file:
        for row in csv.DictReader(file):
            name, method, end = row["scenario"], row["method"], row["endpoint"]
            seed, trial = int(row["seed"]), int(row["trial"])
            e = int(end == "upper")
            point, low, high = [float(row[key]) for key in ("point","ci_low","ci_high")]
            key = (name,seed,trial,method,end)
            if key in details or low>high or not all(math.isfinite(x) for x in (point,low,high)):
                raise ValueError(f"invalid record {key}")
            details[key] = (point,low,high)
            for label in (str(seed),"all"):
                totals[(name,label,method,end)].append((low<=TRUE[e]<=high,point-TRUE[e],high-low))
    expected = len(CASES)*len(manifest["seeds"])*manifest["trials_per_seed"]*len(METHODS)*2
    assert len(details) == expected
    with (path/"summary.csv").open() as file:
        summary = list(csv.DictReader(file))
    assert len(summary) == len(totals)
    for row in summary:
        data = np.array(totals[(row["scenario"],row["seed"],row["method"],row["endpoint"])])
        np.testing.assert_allclose(data.mean(axis=0), [float(row[f]) for f in ("coverage","bias","mean_width")], atol=1e-12)
        assert int(row["trials"]) == len(data) and int(row["hits"]) == data[:,0].sum()
    seed = manifest["seeds"][0]
    p = load_sample(path/"sample.csv")
    fit = intervals(p, stream(seed,CASES["informative"],0,1), manifest["bootstrap_draws"])
    for method, triple in fit.items():
        for e, end in enumerate(("lower","upper")):
            np.testing.assert_allclose(np.array(triple)[:,e],details[("informative",seed,0,method,end)],atol=1e-12)
    print(f"Verified {expected} unique endpoint records, {len(summary)} summary rows and six replayed sample intervals.")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CheckMethods)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if len(sys.argv) == 2:
        verify_output(Path(sys.argv[1]))
