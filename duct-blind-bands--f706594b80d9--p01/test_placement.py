import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path
import unittest

import numpy as np

from placement import TRAIN, HELD_OUT, conditions, ranked_positions


def load_rows(name):
    path = Path("results/placement")/name
    with (gzip.open(path,"rt") if name.endswith(".gz") else path.open()) as f:
        return list(csv.DictReader(f))


def key(r):
    return tuple(r[k] for k in ("layout","x3_mm","true_speed_m_s","third_offset_mm","termination","method"))


class PlacementTests(unittest.TestCase):
    def test_rank_and_gram_condition_against_direct_svd(self):
        # Rank all candidates independently via NumPy's batched 2-column SVD.
        scores = []
        for mm in range(95,176):
            x = [.032,.082,mm/1000]
            v = np.exp(2j*np.pi*np.outer(TRAIN,x)/343)
            direct = np.linalg.cond(np.stack((v, v.conj()),axis=-1))
            stable = conditions(x,TRAIN,343)
            direct[direct>=1e12] = np.inf
            np.testing.assert_allclose(stable,direct,rtol=2e-10)
            scores.append((direct.max(),np.quantile(direct,.95),mm))
        self.assertEqual(min(scores)[2],ranked_positions()[0][2])
        self.assertEqual(int(load_rows("candidates.csv")[0]["x3_mm"]),min(scores)[2])
        self.assertFalse(set(TRAIN) & set(HELD_OUT))

    def test_published_intervals_match_per_frequency_thresholds(self):
        grids = defaultdict(dict)
        for r in load_rows("frequency_errors.csv.gz"):
            k, f = key(r), int(r["frequency_hz"])
            self.assertNotIn(f,grids[k])
            passed = float(r["Rerr_p95"]) < .05
            self.assertEqual(passed,int(r["pass"]))
            grids[k][f] = int(passed)
        self.assertEqual(len(grids),162)
        cover = load_rows("coverage.csv")
        self.assertEqual(len(cover),len(grids))
        self.assertEqual({key(r) for r in cover}, grids.keys())
        for r in cover:
            grid = grids[key(r)]
            self.assertEqual(set(grid),set(HELD_OUT))
            self.assertEqual(sum(grid.values()),int(r["pass_bins"]))
            self.assertEqual(float(r["fraction"]),sum(grid.values())/len(grid))
        restored = defaultdict(dict)
        for r in load_rows("bands.csv"):
            k = key(r)
            span = range(int(r["first_center_hz"]),int(r["last_center_hz"])+1,25)
            self.assertEqual(len(span),int(r["bins"]))
            for f in span:
                self.assertNotIn(f,restored[k])
                restored[k][f] = int(r["pass"])
        self.assertEqual(restored,grids)

    def test_samples_recompute_tail_and_fixed_channel_control(self):
        cfg = json.loads(Path("examples/study.json").read_text())
        raw = defaultdict(dict)
        for r in load_rows("sample_estimates.csv.gz"):
            k, f, seed = key(r), int(r["frequency_hz"]), int(r["seed"])
            truth = complex(*cfg["terminations"][r["termination"]])
            estimate = complex(float(r["R_real"]),float(r["R_imag"]))
            self.assertNotIn(seed,raw[k,f])
            raw[k,f][seed] = abs(estimate-truth)
        self.assertEqual(len(raw),162*5)
        tails = {}
        reference = {}
        for r in load_rows("frequency_errors.csv.gz"):
            k, f = key(r), int(r["frequency_hz"])
            tail = float(r["Rerr_p95"])
            if (k,f) in raw:
                self.assertEqual(set(raw[k,f]),set(range(9031,9067)))
                self.assertAlmostEqual(sorted(raw[k,f].values())[34],tail,places=9)
                tails[k,f] = tail
            if r["method"] == "fixed":
                # Movements of the unused third microphone must leave the
                # first two measurements and their inversion identical.
                k2 = (r["true_speed_m_s"],r["termination"],f)
                self.assertEqual(reference.setdefault(k2,tail),tail)
        self.assertEqual(raw.keys(),tails.keys())
