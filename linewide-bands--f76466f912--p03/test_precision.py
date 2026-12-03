import json
from pathlib import Path
import subprocess
import sys
import unittest

import numpy as np

from bands import Design, fit, generate, interval_score, projection


class Precision(unittest.TestCase):
    def test_all_trials_translation(self):
        for x in ([0,2,4,6],[0,0,2]*4):
            plain, moved = [Design.build(np.asarray(x)+k) for k in (0.,1e16)]
            a,_,e = generate(plain,"gaussian",311,16000,include_error=True)
            b,y,ee = generate(moved,"gaussian",311,16000,include_error=True)
            np.testing.assert_array_equal(a,b)
            np.testing.assert_array_equal(e,ee)
            np.testing.assert_allclose(np.column_stack(fit(moved,ee[None,:]))[0],b[0])
            self.assertGreater(np.max(abs(ee-(y-(1.5-.75*moved.x)))),.01)
            self.assertEqual(moved.standardize(None),0.)
            self.assertEqual(plain.standardize("1.5"),moved.standardize("10000000000000001.5"))

    def test_cli_anchored_query_and_zero_width(self):
        here = Path(__file__).parent
        results = []
        for anchor in (0,10**16):
            values = ",".join(str(anchor+i) for i in (0,2,4,6))
            q = str(anchor+3)
            output = subprocess.check_output([sys.executable,"-B",str(here/"run.py"),
                "--design="+values,"--interval",q,q,"--point",q,"--seed","311","--reps","2000"])
            results.append(json.loads(output))
        self.assertEqual(results[0]["domains"],results[1]["domains"])
        for out in results:
            self.assertEqual(out["point_z"],0)
            point,interval,_=out["domains"]
            self.assertEqual(point["t_hits"],interval["t_hits"])
            self.assertEqual(point["WH_hits"],interval["WH_hits"])
        x = results[1]["first_fit"]["estimates"][0]
        self.assertEqual(x["z"],0)
        self.assertEqual(x["x_offset"],3)
        self.assertIn("limits_minus_mean",x)

    def test_degenerate_interval_is_exact_projection(self):
        a,b = np.random.default_rng(9).normal(size=(2,1000))
        np.testing.assert_array_equal(interval_score(a,b,2.5,2.5),projection(a,b,2.5))
