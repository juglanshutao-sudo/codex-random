import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from die import FAIR, explain, fit, tables
from studio import read_records, records_csv

ROOT = Path(__file__).resolve().parents[1]


class Inference(unittest.TestCase):
    def test_all_count_marginals_against_ordered_outcomes(self):
        p = (.05, .15, .30, .10, .15, .25)
        for n in (1, 2, 3):
            for s in range(n, 6*n+1):
                weights = [(seq, math.prod(p[j-1] for j in seq)) for seq in
                           itertools.product(range(1,7), repeat=n) if sum(seq) == s]
                norm = sum(w for _,w in weights)
                actual = explain(p,n,s)
                counts = actual["expected_counts"]
                self.assertAlmostEqual(sum(counts), n, places=12)
                self.assertAlmostEqual(sum(j*x for j,x in enumerate(counts,1)), s, places=12)
                for j, marginal in enumerate(actual["count_probabilities"],1):
                    for k in range(n+1):
                        mass = sum(w for seq,w in weights if seq.count(j)==k)
                        self.assertAlmostEqual(marginal[k],mass/norm,places=12)

    def test_max_rolls_and_tiny_probabilities(self):
        p = (1e-200, .2, .2, .2, .2, .2)
        data = explain(p,12,12)
        self.assertTrue(math.isfinite(data["log_probability"]))
        self.assertAlmostEqual(data["count_probabilities"][0][12],1,places=9)
        self.assertAlmostEqual(sum(math.exp(v) for v in tables(FAIR,12)[12]),1)

    def test_regularized_fit_on_single_rolls_known_solution(self):
        rows = [(str(i),1,s) for i,s in enumerate((1,1,4,5,6))]
        model = fit(rows)
        for got, expected in zip(model["p"],(2.5,.5,.5,1.5,1.5,1.5)):
            self.assertAlmostEqual(got,expected/8)


class Workflow(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.rows = [("a",2,7),("b",3,17),("c",2,5),("d",3,6)]
        self.csv = self.root/"train.csv"
        self.csv.write_text(records_csv(self.rows))
        self.model = self.root/"model.json"

    def cli(self, *args, ok=True):
        call = subprocess.run([sys.executable,"-B",str(ROOT/"studio.py"),*map(str,args)],
                              text=True,capture_output=True)
        self.assertEqual(call.returncode,0 if ok else 2,call.stderr)
        return json.loads(call.stdout) if ok else call.stderr

    def test_correction_retrain_and_holdout(self):
        old = self.cli("train", self.csv, self.model)
        dist = self.cli("predict",self.model,2)["outcomes"]
        self.assertAlmostEqual(sum(r["probability"] for r in dist),1)
        post = self.cli("explain",self.model,self.csv,"a")
        self.assertEqual(post["total"],7)
        self.assertIn("overlaps",self.cli("score",self.model,self.csv,ok=False))
        revised = self.root/"revised.csv"
        self.cli("revise",self.csv,"a",12,revised)
        new = self.cli("train",revised,self.model)
        self.assertNotEqual(old["training_sha256"],new["training_sha256"])
        self.assertNotEqual(dist,self.cli("predict",self.model,2)["outcomes"])
        self.assertEqual(read_records(self.csv),self.rows)
        self.assertEqual(self.cli("explain",self.model,revised,"a")["expected_counts"][-1],2)
        heldout = self.root/"hold.csv"
        heldout.write_text(records_csv([("test1",2,6)]))
        score = self.cli("score",self.model,heldout)
        self.assertAlmostEqual(score["fair_nll"],-math.log(5/36))

    def test_rejections_preserve_existing_files(self):
        self.model.write_text("sentinel")
        for body in ("id,rolls,total\nx,2,13\n", "id,rolls,total\nx,0,0\n",
                     "id,rolls,total\nx,13,13\n", "id,rolls,total\nx,2,3\nx,2,4\n",
                     "id,rolls,total\n", "oops\na,2,3\n"):
            self.csv.write_text(body)
            self.cli("train",self.csv,self.model,ok=False)
            self.assertEqual(self.model.read_text(),"sentinel")
        self.csv.write_text(records_csv(self.rows))
        self.cli("revise",self.csv,"a",13,self.csv,ok=False)
        self.cli("revise",self.csv,"a",4,self.csv,ok=False)
        self.cli("revise",self.csv,"unknown",4,self.model,ok=False)
        self.cli("predict",self.model,2,ok=False)
        self.assertEqual(read_records(self.csv),self.rows)
        self.assertEqual(self.model.read_text(),"sentinel")


if __name__ == "__main__":
    unittest.main()
