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

    def test_adjacent_binary64_positions_survive_csv(self):
        self.call(BASE, "--target", HERE/"examples/near-nodes.csv")
        saved = [float(r["nominal_pct"]) for r in read(self.out/"lut.csv")]
        self.assertEqual(saved, [0, 50, math.nextafter(50.,100.), 100])
        self.verify()

    def test_unrepresentable_interior_plate_is_rejected(self):
        rows=[]
        for x,area in ((0,0),(50,30),(math.nextafter(50.,100.),70),(100,100)):
            r=read(BASE)[0]
            r.update(nominal_pct=x, plate_pct=x, density_D=-math.log10(1-.9*area/100))
            rows.append(r)
        msg=self.call(write(self.root/"adjacent.csv",rows),"--target",TARGET,ok=False)
        self.assertIn("spacing",msg.stderr)
        self.assertFalse(self.out.exists())

    def test_sheet_omissions_match_separate_calibrations(self):
        self.call(BASE,"--target",TARGET)
        sensitivity = read(self.out/"sensitivity.csv")
        self.assertEqual(len(sensitivity),21)
        for sheet in ("S1","S2","S3"):
            remaining=[r for r in read(BASE) if r["sheet"] != sheet]
            self.out=self.root/("without-"+sheet)
            self.call(write(self.root/"filtered.csv",remaining),"--target",TARGET)
            lut=read(self.out/"lut.csv")
            fold=[r for r in sensitivity if r["held_out_sheet"]==sheet]
            for refit,independent in zip(fold,lut,strict=True):
                self.assertEqual(refit["status"],"full grid")
                self.assertEqual(refit["refit_plate_pct"],independent["plate_pct"])
                self.assertEqual(refit["refit_low_pct"],independent["plate_low_pct"])
                self.assertEqual(refit["refit_high_pct"],independent["plate_high_pct"])

    def test_gaps_in_remaining_grid_are_explicit(self):
        readings=[r for r in read(BASE) if r["sheet"]=="S1"
                  or (r["sheet"]=="S2" and r["nominal_pct"] in ("0","25","100"))]
        self.call(write(self.root/"gaps.csv",readings),"--target",TARGET)
        data=json.loads((self.out/"run.json").read_text())["baseline_sheet_sensitivity"]
        self.assertEqual(data["folds"][0]["missing_baseline_nodes"],[10,50,75,90])
        self.assertEqual(data["folds"][0]["coverage"],"reduced grid")
        self.assertEqual(data["worst_full_grid_interior"]["held_out"],"S2")
        row=read(self.out/"sensitivity.csv")[3]
        self.assertEqual(row["status"],"reduced grid")
        self.assertTrue(row["refit_plate_pct"])

    def test_omission_with_only_anchors_has_no_estimate(self):
        rows=[r for r in read(BASE) if r["sheet"]=="S1"
              or (r["sheet"]=="S2" and r["nominal_pct"] in ("0","100"))]
        self.call(write(self.root/"anchors.csv",rows))
        fold=[r for r in read(self.out/"sensitivity.csv") if r["held_out_sheet"]=="S1"]
        self.assertTrue(all(r["refit_plate_pct"]=="" and r["status"]=="no remaining interior" for r in fold))

    def test_public_reference_replays_luminance_and_has_one_reference_series(self):
        self.call(HERE/"examples/gracol/reference.csv")
        self.verify()
        reference=read(HERE/"examples/gracol/black-y.csv")
        source={float(r["K_pct"]):float(r["XYZ_Y"]) for r in reference}
        curve=read(self.out/"curve.csv")
        self.assertEqual(len(curve),21)
        for row in curve:
            y=source[float(row["plate_pct"])]
            area=100*(source[0]-y)/(source[0]-source[100])
            self.assertAlmostEqual(float(row["raw_mean_pct"]),area,places=10)
        summary=json.loads((self.out/"run.json").read_text())
        self.assertIsNone(summary["paired_interior"])
        self.assertIsNone(summary["baseline_sheet_sensitivity"]["worst_full_grid_interior"])
        for r in read(self.out/"sensitivity.csv"):
            self.assertEqual(r["status"],"no remaining sheet")
            self.assertEqual(r["delta_plate_pp"],"")

    def test_existing_directory_preserved(self):
        self.out.mkdir()
        marker=self.out/"keep"
        marker.write_text("keep")
        self.assertIn("exists",self.call(ok=False).stderr)
        self.assertEqual(marker.read_text(),"keep")


if __name__ == "__main__":
    unittest.main()
