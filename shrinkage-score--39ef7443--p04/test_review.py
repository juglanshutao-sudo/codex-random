import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from study import do_run, summarize
from shrinkage import cv_scores, data_seed, draw, fit_sample, population
import numpy as np


class ReviewChecks(unittest.TestCase):
    def test_manifest_key_order_and_legacy_raw(self):
        with tempfile.TemporaryDirectory() as root, patch("study.plot"):
            out = Path(root)
            do_run(out, [("gaussian","spike",16,21,.75)], 3, 394404)
            csvs = list(out.glob("*.csv"))
            expected = {p: p.read_bytes() for p in csvs}
            manifest = out/"manifest.json"
            manifest.write_text(json.dumps(json.loads(manifest.read_text()),sort_keys=True))
            summarize(out)
            self.assertEqual({p:p.read_bytes() for p in csvs},expected)
            with np.load(out/"raw.npz") as arrays:
                v1 = {k: arrays[k] for k in arrays.files if k != "fold_rank"}
            np.savez(out/"raw.npz",**v1)
            summarize(out)
            self.assertEqual((out/"conditions.csv").read_bytes(),expected[out/"conditions.csv"])
            self.assertIn("15/16/16/16,1,,3,3", (out/"fold_boundary.csv").read_text())

    def test_fold_ranks(self):
        x = np.random.default_rng(54).normal(size=(21,16))
        cv, status = cv_scores(x,return_ranks=True)
        self.assertEqual(status,["structural","ok","ok","ok"])
        self.assertEqual(fit_sample(x).alpha0,"ok")
        self.assertTrue(np.isinf(cv[0]))
        _, status = cv_scores(np.ones((21,4)),return_ranks=True)
        self.assertEqual(status,["numerical"]*4)
