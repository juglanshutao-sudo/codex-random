import csv
import gzip
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from risk import PairLoss, summarize

ROOT = Path(__file__).resolve().parents[1]


class LossRisk(unittest.TestCase):
    def test_one_observation_and_tie(self):
        loss = PairLoss(0,0.125,0.125,1,1.625)
        summary = summarize(1,3,1.5,1,1,[loss])
        self.assertIsNone(summary["delta_without_worst"])
        self.assertEqual((summary["ties"],summary["deming_wins"]),(1,0))

    def test_seed8_from_raw_output(self):
        run = ROOT/"evidence/v3/seed8"
        cmd = subprocess.run([sys.executable,"-B",str(ROOT/"axis_noise.py"),"risk",str(run)],
                             check=True,capture_output=True,text=True)
        rows = list(csv.DictReader(io.StringIO(cmd.stdout)))
        with gzip.open(run/"trials.csv.gz","rt") as f:
            trials = list(csv.DictReader(f))
        for row in rows:
            matching = [r for r in trials if all(r[k] == row[k] for k in ("seed","n","beta","sx","sy"))]
            beta = float(row["beta"])
            gains = [abs(float(r["deming_x1"])-beta)-abs(float(r["ols"])-beta) for r in matching]
            self.assertEqual(len(gains),int(row["repeats"]))
            self.assertAlmostEqual(sum(gains)/len(gains),float(row["delta_mae"]))
            self.assertEqual(gains.index(max(gains)),int(row["worst_trial"]))
            self.assertAlmostEqual((sum(gains)-max(gains))/(len(gains)-1),float(row["delta_without_worst"]))
        positive = next(r for r in rows if r["n"]=="24" and r["beta"]=="1.5" and r["sx"]=="1.15")
        self.assertEqual((positive["deming_wins"],positive["worst_trial"]),("219","82"))
        self.assertGreater(float(positive["delta_mae"]),0)
        self.assertLess(float(positive["delta_without_worst"]),0)

    def test_incomplete_source_fails_without_partial_report(self):
        source = ROOT/"evidence"/"v2"/"zero"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            shutil.copy(source/"design.json",path/"design.json")
            with gzip.open(source/"trials.csv.gz","rt") as f:
                lines = f.readlines()
            for bad,reason in ((lines[:-1],"incomplete"),(lines+[lines[1]],"duplicate")):
                with gzip.open(path/"trials.csv.gz","wt") as f:
                    f.writelines(bad)
                result = subprocess.run([sys.executable,"-B",str(ROOT/"axis_noise.py"),"risk",tmp],
                                        capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0)
                self.assertIn(reason,result.stderr)
                self.assertEqual(result.stdout,"")


if __name__ == "__main__":
    unittest.main()
