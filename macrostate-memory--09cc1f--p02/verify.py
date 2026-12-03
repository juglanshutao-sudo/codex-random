"""Verify the mechanisms, boundary cases and the saved full experiment."""
import csv
import itertools
import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from chain_checks import near_check, xor_check
from experiment import one_seed
from model import (counts, filter_loss, generated, initial_distribution, normalize_counts,
                   stationary, stationary_diagnostics, validate)

HERE = Path(__file__).resolve().parent


class Mechanisms(unittest.TestCase):
    def test_filter_vs_complete_path_enumeration(self):
        p,g = generated(.13,.68,.34)
        rho = np.array([.1,.2,.3,.4])
        obs = np.array([[1,0,0,1,1],[0,1,1,1,0]])
        def mass(y):
            total = 0.
            for path in itertools.product(range(4),repeat=len(y)):
                if all(g[s]==v for s,v in zip(path,y)):
                    total += rho[path[0]] * np.prod([p[a,b] for a,b in zip(path,path[1:])])
            return total
        exact = -sum(np.log(mass(y)/mass(y[:2])) for y in obs)/6
        self.assertAlmostEqual(filter_loss(p,g,rho,obs),exact,places=13)

    def test_transient_groups_and_sparse_chain(self):
        p,g = validate([[0,1,0,0],[0,0,1,0],[0,0,0,1],[0,0,1,0]],[0,1,2,3])
        info = stationary_diagnostics(p,g)
        np.testing.assert_allclose(info["stationary"],[0,0,.5,.5])
        self.assertEqual(info["positive_groups"],[False,False,True,True])
        rows,_ = one_seed(p,g,initial_distribution("point",p),[1,13],7,5,3)
        self.assertEqual(rows[0]["filter"],0)
        self.assertEqual(rows[0]["unseen_histories"],15)
        self.assertTrue(all(r["loss2"]>=0 for r in rows))

    def test_weak_bridge_stationary_and_conditional_information(self):
        evidence = near_check()
        self.assertEqual(evidence["max_abs_error"],0)
        self.assertGreater(evidence["diagnostics"]["cmi"],0)

    def test_stationary_mass_below_output_range(self):
        e = 2.**-600
        p,g = validate([[1,e,0,0],[.5,.5,e,0],[0,.5,.5,e],[0,0,.5,.5]],[0,0,1,1])
        with self.assertRaisesRegex(ValueError,"output range"):
            stationary(p)

    def test_xor_false_negative_and_third_lag(self):
        report = xor_check()
        self.assertEqual(len(report["paired_scores"]),48)
        self.assertEqual([s["order2_wins"] for s in report["means"]],[16,16,16])
        self.assertAlmostEqual(report["diagnostics"]["lag_scan"][1]["ck_max"],.18)

    def test_invalid_inputs(self):
        p,g = generated(.05,0,.5)
        for matrix,groups in [(p[:-1],g),(p,[0,0,2,3]),(p*2,g),(p,[0.,0.,1.,1.])]:
            with self.assertRaises(ValueError):
                validate(matrix,groups)
        with self.assertRaises(ValueError):
            stationary(np.eye(4))
        with self.assertRaises(ValueError):
            initial_distribution([.1,0,0,0],p)
        with self.assertRaises(ValueError):
            one_seed(p,g,stationary(p),[0],42)

    def test_cli_custom_and_error(self):
        cmd = [sys.executable,"-B",str(HERE/"study.py"),"run"]
        run = subprocess.run(cmd+["--input",str(HERE/"examples/three-groups.json"),"--lengths","7"],
                             capture_output=True,text=True,check=True)
        doc = json.loads(run.stdout)
        self.assertEqual(len(doc["exact_episode_triples"]),3)
        self.assertEqual(doc["paired_scores"][0]["n"],7)
        error = subprocess.run(cmd+["--lengths","-1"],capture_output=True,text=True)
        self.assertEqual(error.returncode,2)
        bad_lag = subprocess.run(cmd+["--lags","0"],capture_output=True,text=True)
        self.assertEqual(bad_lag.returncode,2)

    def test_training_prefix_and_independent_test(self):
        p,g = generated(.4,.45,.5)
        rho = stationary(p)
        rows,small = one_seed(p,g,rho,[7],15,5,4)
        rows2,large = one_seed(p,g,rho,[7,71],15,5,4)
        self.assertEqual(rows[0],rows2[0])
        self.assertEqual(small,large)
        self.assertNotEqual(small["first_training_path"],small["first_test_path"])


class Archive(unittest.TestCase):
    def test_all_recorded_first_and_second_order_scores(self):
        base = HERE/"evidence/study"
        with np.load(base/"paths.npz") as data, (base/"paired.csv").open() as f:
            lookup = {tuple(x):i for i,x in enumerate(data["grid"])}
            starts, seeds = list(data["starts"]),list(data["seeds"])
            train = np.unpackbits(data["train"],axis=-1,count=27)
            test = np.unpackbits(data["test"],axis=-1,count=27)
            checked = 0
            for row in csv.DictReader(f):
                idx = (lookup[tuple(float(row[k]) for k in ["mix","contrast","balance"])],
                       starts.index(row["initial"]),seeds.index(int(row["seed"])))
                n = int(row["n"])
                a,b,c = [v.ravel() for v in (test[idx][:,:-2],test[idx][:,1:-1],test[idx][:,2:])]
                hist = counts(train[idx].astype(int),2,n)
                q1, q2 = normalize_counts(hist.sum(0)+.5),normalize_counts(hist+.5)
                for field,loss in [("loss1",-np.log(q1[b,c]).mean()),("loss2",-np.log(q2[a,b,c]).mean())]:
                    self.assertAlmostEqual(float(row[field]),loss,places=12)
                checked += 1
            self.assertEqual(checked,1728)
        for start in ["stationary","point"]:
            self.assertTrue(ET.parse(base/f"{start}.svg").getroot().tag.endswith("svg"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
