import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
BASE = HERE/'examples/baseline.csv'
TARGET = HERE/'examples/target.csv'
REPRINT = HERE/'examples/reprint.csv'


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


class PressJob(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.out = self.root/"run"

    def call(self, base=BASE, *args, ok=True):
        r = subprocess.run([sys.executable, str(HERE/"tone.py"), str(base), *map(str,args),
                            "--out",str(self.out)], capture_output=True,text=True)
        if ok:
            self.assertEqual(r.returncode,0,r.stderr)
        else:
            self.assertEqual(r.returncode,2,r.stderr)
            self.assertNotIn("Traceback",r.stderr)
        return r

    def verify(self, ok=True):
        r = subprocess.run([sys.executable,str(HERE/"verify_lut.py"),str(self.out)],
                           capture_output=True,text=True)
        self.assertEqual(r.returncode==0,ok,r.stderr)

    def test_blind_job(self):
        self.call(BASE,"--target",TARGET,"--reprint",REPRINT)
        self.verify()
        summary=json.loads((self.out/"run.json").read_text())
        self.assertEqual(summary["paired_interior"]["before"]["count"],5)
        self.assertAlmostEqual(summary["paired_interior"]["before"]["max_abs_pp"],11.3)
        self.assertLess(summary["paired_interior"]["after"]["max_abs_pp"],0.78)
        middle=read(self.out/"lut.csv")[3]
        self.assertAlmostEqual(float(middle["plate_pct"]),25+(68.7-45)*25/(80-45))
        self.assertEqual(len(read(self.out/"normalized.csv")),42)

    def test_prediction_only_default_linear(self):
        r=self.call()
        self.assertIn("model output",r.stdout)
        self.assertIsNone(json.loads((self.out/"run.json").read_text())["paired_interior"])
        self.assertTrue(all(row["reprint_pct"]=="" for row in read(self.out/"comparison.csv")))
        self.verify()

    def test_one_sheets_missing_reference(self):
        rows=[r for r in read(BASE) if (r["sheet"],r["nominal_pct"]) != ("S2","100")]
        r=self.call(write(self.root/"input.csv",rows),ok=False)
        self.assertIn("S2",r.stderr)
        self.assertFalse(self.out.exists())

    def test_reversed_anchors(self):
        rows=read(BASE)
        rows[0]["density_D"]="2"
        self.assertIn("solid density",self.call(write(self.root/"bad.csv",rows),ok=False).stderr)

    def test_mismatched_identity_batch_and_plate(self):
        for key,value,which in (("ink","C","match"),("batch","SIM-B01","distinct"),("plate_pct","50","differs")):
            rows=read(REPRINT)
            for r in rows:
                if key!="plate_pct" or r["nominal_pct"]=="50":
                    r[key]=value
            with self.subTest(key=key):
                msg=self.call(BASE,"--target",TARGET,"--reprint",write(self.root/"bad.csv",rows),ok=False).stderr
                self.assertIn(which,msg)

    def test_replicate_weighted_reversal_plateau(self):
        # Independent known areas at 25 and 50 are 70, 55, 55; weighted PAVA=60.
        rows=[]
        for x,area in [(0,0),(25,70),(50,55),(50,55),(100,100)]:
            r=read(BASE)[0]
            r.update(nominal_pct=x,plate_pct=x,density_D=-math.log10((1-area/100)*0.8+area/100*0.1))
            rows.append(r)
        target=write(self.root/"goal.csv", [{"nominal_pct":x,"target_pct":y} for x,y in ((0,0),(50,60),(100,100))])
        self.call(write(self.root/"patches.csv",rows),"--target",target)
        middle=read(self.out/"lut.csv")[1]
        self.assertEqual([float(middle[k]) for k in ("plate_low_pct","plate_pct","plate_high_pct")],[25,37.5,50])
        self.assertEqual(len(json.loads((self.out/"run.json").read_text())["warnings"]),2)
        self.verify()
        lut=read(self.out/"lut.csv")
        lut[1]["plate_low_pct"]="37.5"
        write(self.out/"lut.csv",lut)
        self.verify(ok=False)

    def test_partial_reprint(self):
        rows=[r for r in read(REPRINT) if r["nominal_pct"] in ("0","50","100")]
        r=self.call(BASE,"--target",TARGET,"--reprint",write(self.root/"partial.csv",rows))
        self.assertIn("1/5",r.stdout)
        self.assertEqual(read(self.out/"comparison.csv")[1]["reprint_pct"],"")

    def test_nonfinite_duplicate_and_descending_target(self):
        for changes in ({"target_pct":"NaN"},{"nominal_pct":"25"},{"target_pct":"93"}):
            rows=read(TARGET)
            rows[3].update(changes)
            with self.subTest(changes=changes):
                self.call(BASE,"--target",write(self.root/"bad.csv",rows),ok=False)
                self.assertFalse(self.out.exists())

    def test_existing_directory_preserved(self):
        self.out.mkdir()
        marker=self.out/"keep"
        marker.write_text("keep")
        self.assertIn("exists",self.call(ok=False).stderr)
        self.assertEqual(marker.read_text(),"keep")


if __name__ == "__main__":
    unittest.main()
