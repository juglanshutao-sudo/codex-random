import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from las_data import InputError, display, factor
from grid_quality import grid_fit
from splice import diagnose, snap, write_report

ROOT = Path(__file__).resolve().parents[1]


class SpliceCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        for p in (ROOT/"examples/hand").iterdir():
            shutil.copy(p, self.work)
        self.plan = self.work/"plan.json"
        self.cfg = json.loads(self.plan.read_text())
        self.out = self.work/"out"

    def run_plan(self):
        self.plan.write_text(json.dumps(self.cfg))
        return write_report(self.plan,self.out)

    def rows(self, filename):
        with (self.out/filename).open(newline="") as f:
            return list(csv.DictReader(f))

    def edit(self, name, old, new):
        path = self.work/name
        text = path.read_text()
        self.assertIn(old,text)
        path.write_text(text.replace(old,new))

    def test_hand_and_priority_and_wrapped_locations(self):
        self.assertEqual(self.run_plan()["events"],{"fallback":1,"conflict":2})
        self.assertEqual([r["gamma"] for r in self.rows("depth.csv")],["30","200","10"])
        alts = self.rows("sources.csv")
        self.assertEqual([(r["source"],r["status"]) for r in alts],
                         [("up","selected"),("down","alternate"),("up","null"),("down","selected"),("up","selected"),("down","alternate")])
        self.assertEqual((alts[-2]["lines"],alts[-2]["column"],alts[-2]["raw_depth"]),("17-19","2","100"))

    def test_source_order_reproducible(self):
        self.run_plan()
        a = self.out
        self.out = self.work/"other"
        self.cfg["sources"] = dict(reversed(list(self.cfg["sources"].items())))
        self.run_plan()
        for file in a.iterdir():
            self.assertEqual(file.read_bytes(),(self.out/file.name).read_bytes())

    def test_second_occurrence(self):
        self.cfg["channels"][0]["priority"][0]["occurrence"] = 2
        self.run_plan()
        self.assertEqual(self.rows("depth.csv")[0]["gamma"],"3000")

    def test_ambiguous_mnemonic(self):
        del self.cfg["channels"][0]["priority"][0]["occurrence"]
        with self.assertRaisesRegex(InputError,r"up.las: ambiguous GR, occurrences \[1, 2\]"):
            self.run_plan()
        self.assertFalse(self.out.exists())

    def test_near_is_distinct_and_missing(self):
        self.edit("down.las","30.1752 200","30.1753 200")
        self.edit("down.las","STEP.M 0.3048","STEP.M 0")
        self.run_plan()
        self.assertEqual([(r["depth"],r["gamma"]) for r in self.rows("depth.csv")][1:3],
                         [("30.1752",""),("30.1753","200")])

    def test_explicit_grid(self):
        self.edit("down.las","30.1752 200","30.1753 200")
        self.edit("down.las","STEP.M 0.3048","STEP.M 0")
        self.cfg["grid"] = {"origin":"0","step":"0.3048","tolerance":"0.0001"}
        self.run_plan()
        selected = [r for r in self.rows("sources.csv") if r["measured_depth"]=="30.1753"]
        self.assertEqual((selected[0]["depth"],selected[0]["status"]),("30.1752","selected"))

    def test_collapsing_two_records_rejected(self):
        self.cfg["grid"] = {"origin":"30","step":"2","tolerance":"0.99"}
        with self.assertRaisesRegex(InputError,"map to same grid depth"):
            self.run_plan()

    def test_wrong_identity_or_missing_datum(self):
        self.edit("up.las","LMF. KB","LMF. GL")
        with self.assertRaisesRegex(InputError,"conflicts with datum"):
            self.run_plan()
        self.edit("up.las","LMF. GL","OTHER. GL")
        with self.assertRaisesRegex(InputError,"datum_evidence"):
            self.run_plan()
        self.cfg["sources"]["up"]["datum_evidence"] = "Synthetic field notes confirm KB"
        self.run_plan()

    def test_strong_identifiers_and_endpoint(self):
        self.edit("up.las","~P","API. 123 : API\n~P")
        self.edit("down.las","~P","API. 456 : API\n~P")
        with self.assertRaisesRegex(InputError,"conflicting API"):
            self.run_plan()
        self.edit("down.las","STOP.M 30.48","STOP.M 30.45")
        with self.assertRaisesRegex(InputError,"STRT/STOP"):
            self.run_plan()

    def test_cli_bad_units_and_retry(self):
        self.edit("up.las","GR.GAPI","GR.CPS")
        def cmd():
            return subprocess.run([sys.executable,"-B",str(ROOT/"splice.py"),"merge",str(self.plan),str(self.out)],capture_output=True,text=True)
        proc = cmd()
        self.assertEqual(proc.returncode,2)
        self.assertIn("CPS",proc.stderr)
        self.assertFalse(self.out.exists())
        self.edit("up.las","GR.CPS","GR.GAPI")
        self.assertEqual(cmd().returncode,0)
        preserved = (self.out/"sources.csv").read_bytes()
        self.assertEqual(cmd().returncode,2)
        self.assertEqual((self.out/"sources.csv").read_bytes(),preserved)

    def test_pressure_prefix_and_original_units(self):
        self.edit("up.las","GR.GAPI","GR.mPa")
        self.edit("down.las","GR.GAPI","GR.MPa")
        self.cfg["channels"][0]["unit"] = "MPa"
        self.run_plan()
        self.assertEqual([r["gamma"] for r in self.rows("depth.csv")],["0.00000003","200","0.00000001"])
        self.assertEqual([r["source_unit"] for r in self.rows("sources.csv")][:2],["mPa","MPa"])

    def test_unknown_symbol_requires_exact_spelling(self):
        self.assertEqual(factor("xUnit","xUnit"),1)
        for a,b in [("xUnit","XUNIT"),("MV","mV"),("Mm","mm"),("mpa","MPa")]:
            with self.subTest(a=a,b=b), self.assertRaises(InputError):
                factor(a,b)
        self.assertEqual(factor("mV","V"),Fraction(1,1000))
        self.assertEqual(factor("API","gAPI"),1)
        self.assertEqual(factor("ft","F"),1)

    def test_grid_boundaries_exact_math(self):
        for depth, expected in [("-0.9","-1"),("0.1","0")]:
            self.assertEqual(snap(Fraction(depth),(0,1,Fraction("0.1"))),Fraction(expected))
        for d, t, err in [("0.5","0.5","ambiguous"),("0","1","ambiguous"),("0.5","0.49","off grid")]:
            with self.assertRaisesRegex(InputError,err):
                snap(Fraction(d),(0,1,Fraction(t)))
        for v in ("0.005","-0.005","0.2","-120","1e-40","1e60","1250/381"):
            self.assertEqual(Fraction(display(Fraction(v))),Fraction(v))
        self.assertEqual(factor("mm","in")*factor("in","mm"),1)

    def test_grid_preflight_keeps_all_blockers(self):
        cmd = [sys.executable,"-B",str(ROOT/"splice.py"),"grid-check",str(ROOT/"examples/grid/plan.json"),str(self.out)]
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,3)
        report = self.rows("grid.csv")
        self.assertEqual([r["status"] for r in report],["collision","collision","ambiguous","shifted","exact"])
        self.assertEqual(report[2]["second_distance"],"0.51")
        self.assertEqual([report[2][k] for k in ("candidate_count","first_candidate","last_candidate")],["2","0","1"])
        self.assertEqual([r["records_on_mark"] for r in report[:2]],["2","2"])
        self.assertFalse(json.loads((self.out/"summary.json").read_text())["mergeable"])

    def test_grid_preflight_success_and_offgrid(self):
        self.cfg["grid"] = {"origin":"0","step":"0.3048","tolerance":"0.0001"}
        self.plan.write_text(json.dumps(self.cfg))
        summary = diagnose(self.plan,self.out)
        self.assertTrue(summary["mergeable"])
        self.assertEqual(summary["sources"]["down"]["states"],{"exact":3})
        self.edit("down.las","STEP.M 0.3048","STEP.M 0")
        self.edit("down.las","30.1752 200","30.18 200")
        summary = diagnose(self.plan,self.work/"dq")
        self.assertFalse(summary["mergeable"])
        self.assertEqual(summary["sources"]["down"]["states"],{"exact":2,"off_grid":1})
        with self.assertRaisesRegex(InputError,"off grid"):
            write_report(self.plan,self.work/"no-merge")

    def test_grid_candidates_against_enumeration(self):
        origin, step = Fraction(-3,10), Fraction(7,10)
        marks = [origin+i*step for i in range(-20,21)]
        for depth in (Fraction(k,20) for k in range(-60,61)):
            for tol in (Fraction(0),step/2,step,Fraction(19,10)):
                with self.subTest(depth=depth,tolerance=tol):
                    fit = grid_fit(depth,(origin,step,tol))
                    valid = [m for m in marks if abs(m-depth) <= tol]
                    self.assertEqual(fit.count,len(valid))
                    if valid:
                        self.assertEqual((fit.first,fit.last),(valid[0],valid[-1]))
                    self.assertEqual(sorted([abs(fit.nearest-depth),abs(fit.other-depth)]),
                                     sorted(abs(m-depth) for m in marks)[:2])

    def test_forge_committed_artifacts(self):
        manifest = write_report(ROOT/"examples/forge/plan.json",self.out)
        self.assertEqual((manifest["depth_rows"],manifest["events"]),(12,{"conflict":18,"fallback":2,"no_source":12}))
        for p in (ROOT/"evidence/forge").iterdir():
            self.assertEqual(p.read_bytes(),(self.out/p.name).read_bytes())
        row = self.rows("depth.csv")[2]
        self.assertEqual(row,dict(depth="975.5124",gamma="222.7998",caliper="284.75432",crossplot_porosity=""))
