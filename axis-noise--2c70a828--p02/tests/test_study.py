import csv
import gzip
import json
from math import isclose
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model import Scatter, deming, ols, scatter
from probe import rotation, run

PROJECT = Path(__file__).resolve().parents[1]


class Geometry(unittest.TestCase):
    def test_external_and_rational_cases(self):
        self.assertEqual(len(run()),9)

    def test_weak_covariance(self):
        for sign in (-1,1):
            for xx,yy,expected in ((1,4,3e14),(4,1,1e-14/3)):
                b = deming(Scatter(0,0,xx,sign*1e-14,yy),1)
                self.assertTrue(isclose(b,sign*expected,rel_tol=1e-14))

    def test_degenerate_scatter(self):
        for xx,yy,reason in ((1,4,"vertical"),(1,1,"all directions"),(0,0,"coincident")):
            with self.assertRaisesRegex(ValueError, reason):
                deming(Scatter(0,0,xx,0,yy),1)
        self.assertEqual(deming(Scatter(0,0,4,0,1),1),0)

    def test_units_and_noiseless(self):
        xs,ys = [1,2,4,6],[0,-2,-5,-6]
        s = scatter(xs,ys)
        for ratio in (0.01,0.7,2,1000):
            original = deming(s,ratio)
            self.assertTrue(isclose(original,rotation(s,ratio),rel_tol=1e-12))
            scaled = scatter([2*x+5 for x in xs],[7*y-9 for y in ys])
            self.assertTrue(isclose(deming(scaled,ratio*(7/2)**2),original*7/2))
            for slope in (-3,0,4):
                exact = scatter(xs,[1+slope*x for x in xs])
                self.assertTrue(isclose(deming(exact,ratio),slope,rel_tol=1e-12))
                self.assertEqual(ols(exact),slope)


class EndToEnd(unittest.TestCase):
    def cli(self,*args):
        return subprocess.run([sys.executable,"-B",str(PROJECT/"axis_noise.py"),*map(str,args)],
                              cwd=self.tmp,capture_output=True,text=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.config = self.tmp/"study.json"
        self.config.write_text(json.dumps(dict(seeds=[17],sample_sizes=[9],slopes=[-2,2],
             sigma_x=[0.2,1.2],sigma_y=[0.4],ratio_factors=[1,2],repeats=12)))

    def test_export_replay_fit_and_pairing(self):
        out = self.tmp/"new"
        cmd = self.cli("study","--design",self.config,"--out",out)
        self.assertEqual(cmd.returncode,0,cmd.stderr)
        with gzip.open(out/"trials.csv.gz","rt") as f:
            trials = list(csv.DictReader(f))
        self.assertEqual(len(trials),48)
        self.assertEqual(len({r["trial_seed"] for r in trials}),12)
        r = trials[-1]
        cmd = self.cli("replay","--seed",17,"--trial",r["trial"],"--n",9,
                       "--beta",r["beta"],"--sx",r["sx"],"--sy",r["sy"])
        self.assertEqual(cmd.returncode,0,cmd.stderr)
        sample = self.tmp/"sample.csv"
        sample.write_text(cmd.stdout)
        result = self.cli("fit",sample,"--ratio",(float(r["sy"])/float(r["sx"]))**2)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["deming"]["slope"],float(r["deming_x1"]))
        with (out/"summary.csv").open() as f:
            summary = list(csv.DictReader(f))
        self.assertEqual(len(summary),12)
        row = next(x for x in summary if x["method"]=="deming_x1")
        cell = [x for x in trials if x["beta"]==row["beta"] and x["sx"]==row["sx"]]
        b = float(row["beta"])
        delta = sum(abs(float(x["deming_x1"])-b)-abs(float(x["ols"])-b) for x in cell)/12
        self.assertAlmostEqual(float(row["paired_mae_delta"]),delta)
        self.assertNotEqual(self.cli("study","--design",self.config,"--out",out).returncode,0)
        other = self.tmp/"again"
        self.assertEqual(self.cli("study","--design",self.config,"--out",other).returncode,0)
        for file in out.iterdir():
            self.assertEqual(file.read_bytes(),(other/file.name).read_bytes())

    def test_undefined_population_keeps_trials_and_sibling_methods(self):
        for name, expected in (("vertical", "vertical"), ("isotropic", "isotropic"),
                               ("zero", "vertical")):
            with self.subTest(name=name):
                design = PROJECT/"evidence"/"v2"/(name+".json")
                config = json.loads(design.read_text())
                output = self.tmp/name
                result = self.cli("study","--design",design,"--out",output)
                self.assertEqual(result.returncode,0,result.stderr)
                with (output/"summary.csv").open() as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual(len(rows),1+len(config["ratio_factors"]))
                self.assertEqual([r["population_status"] for r in rows if not r["population_slope"]], [expected])
                self.assertTrue(all(float(r["population_slope"]) == 0 for r in rows if r["population_status"] == "finite"))
                with gzip.open(output/"trials.csv.gz","rt") as f:
                    trials = list(csv.DictReader(f))
                self.assertEqual(len(trials),config["repeats"])
                for r in rows:
                    empirical = sum(abs(float(t[r["method"]])) for t in trials)/len(trials)
                    self.assertAlmostEqual(float(r["mae"]),empirical)
                self.assertIn(expected,(output/"report.md").read_text())

    def test_errors_and_fit_status(self):
        path = self.tmp/"sample.csv"
        path.write_text("x,y\n1,1\n1,2\n")
        result = self.cli("fit",path,"--ratio",1)
        self.assertIn("vertical",json.loads(result.stdout)["deming"]["status"])
        path.write_text("x,y\n1,foo\n")
        self.assertIn("line 2",self.cli("fit",path,"--ratio",1).stderr)
        config = json.loads(self.config.read_text())
        config["sigma_x"]=[0]
        self.config.write_text(json.dumps(config))
        self.assertNotEqual(self.cli("study","--design",self.config,"--out","bad").returncode,0)
        self.assertFalse((self.tmp/"bad").exists())


if __name__ == "__main__":
    unittest.main()
