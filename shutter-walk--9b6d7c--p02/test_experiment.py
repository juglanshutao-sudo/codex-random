import csv
import gzip
import math
from pathlib import Path
import statistics as st
import tempfile
import unittest

from model import Camera, crossing, estimates, simulate, theory
from shutter_walk import load_plan, write_results


class CameraTests(unittest.TestCase):
    def test_wick_matches_dense_quadratic_forms(self):
        for frames in (3, 4, 9, 21):
            for d, tau, sigma in [(0, .8, .7), (1.3, 0, .4), (.85, .7, 0)]:
                cam = Camera(d, 1, tau, sigma, frames)
                prediction = theory(cam)
                n = frames-1
                # Derive K from covariances of position observations, independent of
                # increment variance formulas: E[min(s,t)] on equal/disjoint intervals.
                def k(i,j):
                    if i == j:
                        return 2*d*(i+tau/3)+sigma**2
                    return 2*d*(min(i,j)+tau/2)
                cov = [[k(i,j)+k(i+1,j+1)-k(i,j+1)-k(i+1,j)
                        for j in range(n)] for i in range(n)]
                for corrected, label in ((False, "one"), (True, "cve")):
                    def weight(i,j):
                        if i == j:
                            return .5/n
                        if corrected and abs(i-j) == 1:
                            return .5/(n-1)
                        return 0
                    ak = [[sum(weight(i,h)*cov[h][j] for h in range(n))
                           for j in range(n)] for i in range(n)]
                    mean = sum(ak[i][i] for i in range(n))
                    var = 2*sum(ak[i][j]*ak[j][i] for i in range(n) for j in range(n))
                    self.assertAlmostEqual(mean-d, prediction[label+"_bias_exact"])
                    self.assertAlmostEqual(math.sqrt(var+(mean-d)**2), prediction[label+"_rmse_exact"])

    def test_crossover_polynomial(self):
        for frames in (3,4,9,65,101):
            for r in crossing(frames):
                if r is not None and r >= -1/3:
                    pred = theory(Camera(1,1,1,math.sqrt(r+1/3),frames))
                    self.assertAlmostEqual(pred["mse_gap_exact"], 0)
        self.assertIsNone(crossing(3)[1])

    def test_deterministic_edges_and_signed_estimate(self):
        trace = list(simulate(Camera(0, 2, 0, 0, 3), 17))
        self.assertEqual([r[3] for r in trace], [0]*3)
        self.assertEqual(estimates([0,1,0],1), (1,-1,.5,-.5))
        for row in simulate(Camera(1,.5,0,0,18), 34):
            self.assertEqual(row[1],row[2])
            self.assertEqual(row[1],row[3])

    def test_invalid_physics(self):
        for args in [(-1,1,.5,0,3),(1,0,0,0,3),(1,1,2,0,3),(1,1,.5,-1,3),
                     (1,1,.5,0,2),(math.nan,1,0,0,3),(1,math.inf,0,0,3)]:
            with self.assertRaises(ValueError):
                Camera(*args)


def verify_archive(path):
    cases = load_plan(path/"plan.csv")
    with gzip.open(path/"tracks.csv.gz", "rt") as f:
        raw = list(csv.DictReader(f))
    with (path/"summary.csv").open() as f:
        summaries = list(csv.DictReader(f))
    with (path/"example-tracks.csv").open() as f:
        examples = list(csv.DictReader(f))
    assert len(raw) == sum(c[2] for c in cases)
    assert len(examples) == sum(c[1].frames for c in cases)
    for (case,cam,rep,seed), summary in zip(cases, summaries, strict=True):
        assert case == summary["case"]
        rows = [r for r in raw if r["case"] == case]
        assert [int(r["seed"]) for r in rows] == list(range(seed,seed+rep))
        observations = [float(r["observation"]) for r in examples if r["case"] == case]
        assert estimates(observations,cam.interval) == tuple(float(rows[0][k])
                                                             for k in ("step2","lag1","one","cve"))
        one = [float(r["one"]) - cam.diffusion for r in rows]
        cve = [float(r["cve"]) - cam.diffusion for r in rows]
        gaps = [x*x-y*y for x,y in zip(one,cve)]
        se = st.stdev(gaps)/math.sqrt(rep)
        recomputed = dict(mse_gap=st.fmean(gaps), paired_se=se,
                          lo95=st.fmean(gaps)-1.96*se, hi95=st.fmean(gaps)+1.96*se)
        for name, errs in [("one",one), ("cve",cve)]:
            recomputed[name+"_bias"] = st.fmean(errs)
            recomputed[name+"_rmse"] = math.sqrt(st.fmean(e*e for e in errs))
            recomputed[name+"_neg"] = sum(float(r[name]) < 0 for r in rows)/rep
        for key in ("step2", "lag1"):
            recomputed[key] = st.fmean(float(r[key]) for r in rows)
        for key, value in recomputed.items():
            assert math.isclose(float(summary[key]),value,rel_tol=1e-13,abs_tol=1e-15), (case,key)
    return len(cases),len(raw)


class ArtifactTests(unittest.TestCase):
    def test_reference_archive(self):
        self.assertEqual(verify_archive(Path("evidence/v1/study")), (12,11272))

    def test_small_experiment(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            write_results([("demo",Camera(1,.3,.17,.4,5),20,100)],output)
            self.assertEqual(verify_archive(output), (1,20))


if __name__ == "__main__":
    unittest.main(verbosity=2)
