import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from attribution import attribution
from bench import experiment

ROOT = Path(__file__).resolve().parent
SHEET = ROOT/"results/followup/separate.csv"
FOCUS = ["A","BD","CE"]


class AttributionTest(unittest.TestCase):
    def test_read_back_with_new_coefficients(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"fresh.csv"
            with SHEET.open() as stream:
                records = list(csv.DictReader(stream))
            # Include nuisance DE so independent recovery must survive full-model fitting.
            for row in records:
                a,b,c,dv,e = [int(row[f]) for f in "ABCDE"]
                row["y"] = 11+3*a-4*b*dv+0.75*c*e+7*dv*e
            with path.open("w",newline="") as stream:
                writer = csv.DictWriter(stream,fieldnames=list(records[0]))
                writer.writeheader()
                writer.writerows(records)
            stages = attribution(path,FOCUS)["stages"]
            self.assertEqual([s["rank"] for s in stages],[8,13,16])
            self.assertEqual(stages[1]["cumulative_ols"],{"A":3,"BD":None,"CE":None})
            self.assertEqual(stages[2]["cumulative_ols"],{"A":3,"BD":-4,"CE":0.75})
            t0,ta,tb = [s["block_contrast"]["A"] for s in stages]
            self.assertEqual(((t0+ta)/2,(t0-tb)/2,(tb-ta)/2),(3,-4,0.75))

    def test_matched_budget(self):
        for plan,rank,fit in [("repeat_twice",8,[None,None,None]),("repeat_A",13,[0,None,None]),
                              ("separate",16,[0,2,-0.5])]:
            stages = attribution(SHEET.with_name(plan+".csv"),FOCUS)["stages"]
            final = stages[-1]
            self.assertEqual((final["total_runs"],final["rank"]),(24,rank))
            self.assertEqual(list(final["cumulative_ols"].values()),fit)

    def test_equal_sixteen_run_counterexample(self):
        for name,rank,fit in (("mixed_prefix",14,[0,2,-0.5]),("mixed_parity",15,[None,2,None])):
            final = attribution(SHEET.with_name(name+".csv"),FOCUS)["stages"][-1]
            self.assertEqual((final["total_runs"],final["rank"]),(16,rank))
            self.assertEqual(list(final["cumulative_ols"].values()),fit)

    def test_seven_factor_numeric_source(self):
        spec = json.loads((ROOT/"examples/nist-seven.json").read_text())
        result = experiment(spec)
        original = result["run_sheet"][:8]
        folded = result["run_sheet"][8:]
        # Table 3.36 rows, in its published A-fast order. Levels are packed as sign strings.
        # Numeric transcription with spaces separating the three free / four generated signs.
        published = {s.replace(" ","") for s in [
            "--- -++-", "+-- +-++", "-+- ++-+", "++- --- -",
            "--+ ---+", "+-+ ++--", "-++ +-+-", "+++ -+++"]}
        actual = {"".join("+" if r[f]==1 else "-" for f in "ABCDEFG") for r in folded}
        self.assertEqual(actual,published)
        self.assertTrue(all(r["D"]==r["A"]*r["B"] and r["E"]==r["A"]*r["C"] for r in original))
        self.assertEqual((result["before"]["rank"],result["after"]["rank"]),(8,15))
        self.assertEqual(set(result["after"]["estimable"]),{"1","D","AD","BD","CD","DE","DF","DG"})
        self.assertIn(["+AB","+CG","+EF"],result["after"]["signed_aliases"])

    def test_invalid_files_and_input_protection(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"runs.csv"
            for content in ("block,A,y\n", "block,A,y\na,1,nan\n","block,A,y\na,0,1\n",
                            "block,A,y\na,1,1\nb,-1,2\na,1,3\n","block,A,y\na,-1,2,3\n"):
                path.write_text(content)
                with self.assertRaises(ValueError):
                    attribution(path,["A"])
            path.write_bytes(SHEET.read_bytes())
            p = subprocess.run([sys.executable,"-B",ROOT/"attribution.py",path,"--focus","A,BD,CE",
                                "-o",path],capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertEqual(path.read_bytes(),SHEET.read_bytes())
