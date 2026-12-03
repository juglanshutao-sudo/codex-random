import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

import numpy as np

from exact import compatible, readings
from tach import TAU, fit, nearest_arc


def sample(middle=3, angles=None, window=None, kappa=12):
    return dict(times=[0, middle, 8], angles=angles if angles is not None else [.125,.275,.525],
                window=window if window is not None else [-.5,.5], kappa=kappa)


class TachTests(unittest.TestCase):
    def test_against_exact_oracle_with_nonzero_time_origin(self):
        for m in range(1,8):
            for speed in [F(-1,2), F(-17,50), F(1,20), F(47,100)]:
                t = [10, 10+m, 18]
                y = readings(t, F(1,8), speed)
                oracle = compatible(t, y, F(-1,2), F(1,2))
                case = sample(m, list(map(float,y)))
                case["times"] = t
                result = fit(case)
                np.testing.assert_allclose(result["best_speeds"], list(map(float,oracle)), atol=1e-12)
                for peak in result["peaks"]:
                    if peak["speed"] in result["best_speeds"]:
                        np.testing.assert_allclose(np.diff(case["angles"])+peak["wraps"],
                                                   np.diff(t)*peak["speed"], atol=1e-12)

    def test_full_profile_vs_independent_dense_scan(self):
        rng = np.random.default_rng(11)
        for m in range(1,8):
            times = np.array([0,m,8])
            grid = np.linspace(-.5,.5,8192,endpoint=False)
            basis = np.exp(-1j*TAU*grid[:,None]*times)
            for angles in rng.random((6,3)):
                score = np.abs(np.sum(basis*np.exp(1j*TAU*angles),axis=1))
                maxima = grid[(score>=np.roll(score,1)) & (score>np.roll(score,-1))]
                result = fit(sample(m,angles.tolist()))
                interior = [p["speed"] for p in result["peaks"] if p["kind"] == "interior"]
                self.assertEqual(len(interior),len(maxima))
                for v in interior:
                    self.assertLess(np.min(abs((maxima-v+.5)%1-.5)),1/8192)

    def test_direction_and_origin(self):
        times = np.array([0,3,8])
        y = (.17 + .31*times + [.002,-.011,.02]) % 1
        v = fit(sample(3,y.tolist()))["best_speeds"][0]
        for sign in [-1,1]:
            shifted = (sign*y + .43)%1
            p = fit(sample(3,shifted.tolist()))["best_speeds"][0]
            self.assertAlmostEqual(p,sign*v)

    def test_one_sided_window_and_uniform_density(self):
        case = sample(window=[0,.025])
        self.assertEqual(fit(case)["status"], "unattained_upper_limit")
        self.assertEqual(fit(case)["upper_limit"]["speed"], .025)
        case["window"] = [.055,.06]
        self.assertEqual(fit(case)["best_speeds"], [.055])
        case["kappa"] = 0
        self.assertEqual(fit(case)["continuum"], [.055,.06])

    def test_flat_edge_and_wide_window(self):
        self.assertEqual(fit(sample(window=[0,.05]))["status"],"unattained_upper_limit")
        result = fit(sample(4,[.125,.325,.525],[-1,1]))
        self.assertEqual(len(result["best_speeds"]),8)
        self.assertEqual(result["gap_log_likelihood"],0)

    def test_baseline_can_lose_full_turn(self):
        y = [(0.125+.3*t)%1 for t in [0,4,8]]
        self.assertAlmostEqual(nearest_arc([0,4,8],y,-.5,.5),.05)
        self.assertEqual(fit(sample(4,y))["status"],"tied_peaks")

    def test_acceleration_residual(self):
        case = json.loads(Path("examples/acceleration.json").read_text())
        self.assertFalse(fit(case)["within_rms_limit"])

    def test_independent_review_oracle(self):
        from review_oracle import verify
        report = verify()
        self.assertEqual(len(report),6)
        self.assertEqual(report["valley_left"]["status"],"unique_peak")
        self.assertEqual(report["valley_right"]["status"],"unattained_upper_limit")
        self.assertEqual(report["valley_reflected"]["status"],"unique_peak")
        self.assertEqual(report["peak_excluded"]["status"],"unattained_upper_limit")
        self.assertAlmostEqual(report["independent_peaks"]["gap_log_likelihood"],1.2454902737036658)
        self.assertEqual(report["exact_reflection"]["gap_log_likelihood"],0)

    def test_structural_alias_vs_equal_reflected_peaks(self):
        cases = json.loads(Path("examples/review-cases.json").read_text())
        self.assertIsNone(fit(cases["exact_reflection"])["tie_witness"])
        case = sample(4,[0,.317,.485],kappa=1e12)
        result = fit(case)
        self.assertEqual(len(result["best_speeds"]),4)
        self.assertIsNotNone(result["tie_witness"])
        self.assertEqual(result["gap_log_likelihood"],0)
        self.assertEqual(len({r["relative_log_likelihood_decimal"] for r in result["peaks"]
                              if r["speed"] in result["best_speeds"]}),1)

    def test_zero_residual_does_not_identify_dynamics(self):
        from quadratics import trajectories
        case = json.loads(Path("examples/hidden-acceleration.json").read_text())
        constant = fit(case)
        self.assertTrue(constant["within_rms_limit"])
        self.assertFalse(constant["dynamics_identified_by_three_readings"])
        self.assertEqual(constant["status"],"unique_peak")
        rows = trajectories(case,4)["branches"]
        self.assertEqual(len(rows),8)
        self.assertEqual(len({tuple(r["readings"]) for r in rows}),1)
        self.assertEqual(len({r["extra_reading"] for r in rows}),8)
        witness = next(r for r in rows if r["lifts_from_first"] == [0,1])
        self.assertEqual((witness["initial_speed"],witness["final_speed"]),("-1/40","3/8"))
        self.assertEqual((witness["displacement"],witness["extra_reading"]),("7/5","17/40"))

    def test_v4_endpoint_cases(self):
        from endpoint_oracle import verify
        report = verify()
        self.assertEqual(len(report),21)
        self.assertEqual(report["reflected_equal"]["best_speeds"],[.05])
        self.assertEqual(report["stationary_upper_longer"]["best_speeds"],[.0625,.125])
        self.assertEqual(report["interior_rational_equal"]["best_speeds"],[-.5])

    def test_distinguishes_nearly_reflected_endpoints(self):
        for hi,expected in [
            (.0749999,"unique_peak"), (.0750001,"unattained_upper_limit"),
            (float(np.nextafter(.075,0)),"unique_peak"),
            (float(np.nextafter(.075,1)),"unattained_upper_limit"),
        ]:
            case = sample(4,[0,.25,0],[.05,hi],1e12)
            self.assertEqual(fit(case)["status"],expected)

    def test_sparse_and_dense_cyclotomic_certificates(self):
        from endpoint_oracle import difference_remainder
        from precision import exact_scores
        speeds = {i:F(i,40) for i in range(-16,17)}
        equal,distinct = 0,0
        for m in range(1,8):
            case=sample(m,[.125,.75,.625])
            s=exact_scores(case,speeds)
            for i,v in speeds.items():
                for j,w in speeds.items():
                    if i >= j:
                        continue
                    _,rem = difference_remainder(case,v,w)
                    self.assertEqual(s[i] == s[j],not rem)
                    if rem:
                        distinct += 1
                    else:
                        equal += 1
        self.assertGreater(equal,0)
        self.assertGreater(distinct,0)

    def test_invalid_input_and_cli_recovery(self):
        invalid = [("angles",[0,0,1]),("angles",[0,0,float("nan")]),("kappa",-1),
                   ("window",[.5,-.5]),("times",[0,2.5,8]),("times",[0,0,8])]
        for field,value in invalid:
            with self.subTest(field=field), self.assertRaises(ValueError):
                fit({**sample(),field:value})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"case.json"
            path.write_text("{")
            args = [sys.executable,"tach.py",str(path)]
            bad = subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(bad.returncode,2)
            self.assertIn("measurement error",bad.stderr)
            path.write_text(json.dumps(sample()))
            good = subprocess.run(args,check=True,capture_output=True,text=True)
            self.assertEqual(json.loads(good.stdout)["status"], "unique_peak")


if __name__ == "__main__":
    unittest.main()
