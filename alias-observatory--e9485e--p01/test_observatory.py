import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from demo import replay
from experiment import FREQUENCIES, trial
from observatory import best_slot, fit_pair, forecast, winner
from plan import run

HERE = Path(__file__).resolve().parent


class FitTests(unittest.TestCase):
    def setUp(self):
        self.t = np.array([.1,.8,2.05,3.12,4.1,5.25,6.2,7.04])
        self.s = np.linspace(.3, .8, len(self.t))
        self.y = .7 - 1.1*np.cos(2*np.pi*.22*self.t) + .4*np.sin(2*np.pi*.22*self.t)
        self.slots = np.array([8.01,8.07,8.13])

    def test_analytic_signal_and_prediction_error(self):
        fits = fit_pair(self.t, self.y, self.s, FREQUENCIES)
        self.assertEqual(winner(fits), 0)
        self.assertLess(fits[0].chi2, 1e-24)
        def raw_basis(times):
            a = 2*np.pi*.22*times
            return np.column_stack((np.ones(len(a)),np.cos(a),np.sin(a)))
        x, future = raw_basis(self.t), raw_basis(self.slots)
        oracle = np.linalg.inv(x.T @ np.diag(self.s**-2) @ x)
        mu, var = fits[0].predict(self.slots)
        np.testing.assert_allclose(mu, future @ [.7,-1.1,.4], atol=1e-13)
        np.testing.assert_allclose(var,np.diag(future @ oracle @ future.T),atol=1e-13)

    def test_epoch_offset_scaling_permutation(self):
        def scores(t,y,s,future,errors,freq):
            return forecast(fit_pair(t,y,s,freq),future,errors)[-1]
        errors=np.full(3,.5)
        expected=scores(self.t,self.y,self.s,self.slots,errors,FREQUENCIES)
        shifted=scores(self.t[::-1]+2460000,100+3*self.y[::-1],3*self.s[::-1],
                       self.slots+2460000,3*errors,FREQUENCIES[::-1])
        np.testing.assert_allclose(shifted,expected,rtol=2e-7,atol=2e-7)

    def test_errors_and_rank_failure(self):
        for field,replacement in [(0,[0]*8),(1,[float("nan")]*8),(2,[0]*8),(3,[.2,.2])]:
            args=[self.t,self.y,self.s,FREQUENCIES]
            args[field]=replacement
            with self.subTest(field=field), self.assertRaises(ValueError):
                fit_pair(*args)
        fits=fit_pair(self.t,self.y,self.s,FREQUENCIES)
        with self.assertRaisesRegex(ValueError,"unique"):
            forecast(fits,np.array([9.,9.]),[.3,.3])
        with self.assertRaisesRegex(ValueError,"positive"):
            forecast(fits,self.slots,[-1]*3)

    def test_equal_aliases_from_strictly_integer_days(self):
        t=np.arange(10.)
        fits=fit_pair(t,np.cos(.44*np.pi*t),np.ones(len(t)),FREQUENCIES)
        self.assertIsNone(winner(fits))
        self.assertLess(forecast(fits,np.array([10.,11.]),[1.,1.])[-1].max(),1e-24)
        self.assertEqual(best_slot([5.,4.],[1.,1.]),1)


class IntegrationTests(unittest.TestCase):
    def test_zero_window_identical_potential_outcomes(self):
        rows=trial(41009,"zero")
        for field in ("correct_0","correct_1","correct_2","time_1","time_2","value_1","value_2"):
            self.assertEqual(len({r[field] for r in rows}),1)
        self.assertEqual(rows,trial(41009,"zero"))

    def test_public_csv_cli_replays_failure(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            result=replay(out)
            row=trial(41009,"nominal")[0]
            self.assertEqual(result["final"]["preferred_frequency"],.22)
            self.assertEqual(result["truth_cycles_per_day"],.78)
            self.assertEqual(result["final"]["history_count"],20)
            self.assertAlmostEqual(result["final"]["models"][0]["chi2"],row["chi2_a"])
            self.assertEqual([x["observed"]["time"] for x in result["events"]],
                             [row["time_1"],row["time_2"]])
            output=json.loads((out/"recommendation_1.json").read_text())
            self.assertEqual(output["ranked_slots"][0]["time"],output["recommended_time"])

    def test_reject_invalid_cli_data(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)
            slots=base/"slots.csv"
            slots.write_text("time,sigma\n1,.1\n")
            with self.assertRaisesRegex(ValueError,"later"):
                run(HERE/"examples/history.csv",FREQUENCIES,slots)
            cmd=[sys.executable,str(HERE/"plan.py"),str(slots),"--frequencies",".22",".78"]
            result=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("requires CSV columns",result.stderr)


if __name__ == "__main__":
    unittest.main()
