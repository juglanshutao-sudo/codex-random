import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from boundary import FEATURES, Model, alternative, project, raw_input
from cellar import parse_movable
from wine_data import data, fit


class Geometry(unittest.TestCase):
    def test_intersection_requires_two_faces(self):
        d = project(np.array([[1., 0.], [-1., 1.]]), np.array([1., 0.]))
        np.testing.assert_allclose(d, [1, 1])

    def test_parallel_faces_and_impossible_intervals(self):
        np.testing.assert_allclose(project(np.array([[1.], [2.]]), np.array([2., 5.])), [2.5])
        self.assertIsNone(project(np.array([[1.], [-1.]]), np.array([1., 1.])))
        self.assertIsNone(project(np.zeros((2, 0)), np.ones(2)))

    def test_feature_controls(self):
        self.assertEqual(parse_movable("ash,hue", None), [2,10])
        self.assertNotIn(2, parse_movable(None,"ash"))
        self.assertEqual(parse_movable(None, "all"), [])
        with self.assertRaises(ValueError):
            parse_movable("bad", None)
        with self.assertRaises(ValueError):
            parse_movable("ash,ash", None)


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state, cls.metrics = fit()
        cls.model = Model(cls.state)
        cls.x, cls.labels = data()

    def test_roundtrip_pipeline_and_split(self):
        tr = np.array(self.state["split"]["train_rows"]) - 1
        te = np.array(self.state["split"]["holdout_rows"]) - 1
        self.assertEqual(len(set(tr) | set(te)), 178)
        self.assertTrue(set(tr).isdisjoint(te))
        self.assertGreaterEqual(self.metrics["accuracy"], .85)
        self.assertGreater(self.metrics["accuracy"], self.metrics["majority_accuracy"])
        sc = StandardScaler().fit(self.x[tr])
        np.testing.assert_allclose(sc.mean_,self.model.mean)
        independent = LogisticRegression(C=1, max_iter=1000, tol=1e-9).fit(sc.transform(self.x[tr]), self.labels[tr])
        np.testing.assert_allclose([self.model.scores(row) for row in self.x],
                                   independent.decision_function(sc.transform(self.x)), atol=1e-6)
        np.testing.assert_array_equal([self.model.predict(row) for row in self.x],
                                      independent.predict(sc.transform(self.x)))

    def test_units_and_gap_accounting(self):
        before = self.x[6]
        a = alternative(self.model, before, 2, [0, 10])
        self.assertAlmostEqual(a["original_gap"], a["gap_intercept"]+sum(a["gap_contributions"].values()))
        new_state = self.state.copy()
        for key in ("mean", "scale", "low", "high"):
            new_state[key] = self.state[key].copy()
            new_state[key][0] *= 100
        after = before.copy()
        after[0] *= 100
        b = alternative(Model(new_state), after, 2, [0, 10])
        self.assertEqual(a["prediction"], b["prediction"])
        self.assertAlmostEqual(a["distance"], b["distance"])
        self.assertAlmostEqual(100*a["candidate"]["alcohol"], b["candidate"]["alcohol"])

    def test_bad_model_and_sample(self):
        with self.assertRaises(ValueError):
            Model(dict(self.state, scale=[0]*13))
        with self.assertRaises(ValueError):
            raw_input(dict.fromkeys(FEATURES, float("nan")))

    def test_raw_input_cli_roundtrip(self):
        script = str(Path(__file__).with_name("cellar.py"))
        # Temporary artifacts stay in the project; shell and cross-command state are unnecessary.
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            def call(*args, ok=True):
                result = subprocess.run([sys.executable, script, *args], cwd=folder, capture_output=True,
                                        text=True, env=dict(os.environ, OPENBLAS_NUM_THREADS="1"))
                self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
                return json.loads(result.stdout) if ok else result.stderr
            call("train", "--model", "model.json")
            export = call("audit", "--model", "model.json", "--row", "7", "--allow", "total_phenols",
                          "--out", "report.json")
            self.assertEqual(export, json.loads((Path(folder)/"report.json").read_text()))
            missed, verified = export["alternatives"]
            self.assertEqual((missed["pair_prediction"], missed["status"]), (3, "unreachable"))
            (Path(folder)/"sample.json").write_text(json.dumps(verified["candidate"]))
            result = call("predict", "--model", "model.json", "--sample", "sample.json")
            self.assertEqual(result["prediction"], 3)
            self.assertEqual(verified["outside_training_range"], ["total_phenols"])
            all_locked = call("audit", "--model", "model.json", "--row", "7", "--freeze", "all")
            self.assertTrue(all(a["reason"]=="all_features_frozen" for a in all_locked["alternatives"]))
            call("audit", "--model", "model.json", "--row", "0", ok=False)
            call("predict", "--model", "model.json", "--row", "7", "--out", "model.json", ok=False)


if __name__ == "__main__":
    unittest.main()
