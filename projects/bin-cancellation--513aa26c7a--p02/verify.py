"""Run from a clean checkout with python -B verify.py."""
import csv
import json
import random
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from calibration import Stratum, bin_ids, certificate, choose_edges, load_table, simulate_null
from null_grid import reference

ROOT = Path(__file__).resolve().parent


class CalibrationTests(unittest.TestCase):
    def test_verification_pair(self):
        rows = load_table(ROOT/"examples/cancellation.csv")
        for edges, pair in [([F(0),F(1)], (0,F(9,50))),
                            ([F(0),F(9,20),F(1)], (F(9,50),0))]:
            strata, bins, scores = certificate(rows, edges)
            self.assertEqual((scores["coarse"],scores["cancelled"]),pair)
            self.assertEqual(scores["fine"],F(9,50))
            self.assertEqual(scores["brier"],F(1287,5000))
            self.assertEqual(sum(r["n"] for r in strata),200)
            self.assertEqual(sum(b["cancelled"] for b in bins),scores["cancelled"])

    def test_boundary_and_empty(self):
        ps = [F(0), F(1,2), F(1)]
        rows = [Stratum(p,10,5) for p in ps]
        edges = choose_edges(rows, width="1/4")
        self.assertEqual(bin_ids(rows,edges),[0,2,3])
        _, bins, scores = certificate(rows,edges)
        self.assertIsNone(bins[1]["p_mean"])
        self.assertIsNone(bins[1]["rate"])
        self.assertEqual(bins[1]["fine"],0)
        self.assertEqual(scores["n"],30)
        self.assertEqual(choose_edges(rows,width="3/5"),[0,F(3,5),1])

    def test_duplicate_probability_and_quantile(self):
        with TemporaryDirectory() as temp:
            source = Path(temp)/"in.csv"
            source.write_text("p,n,events\n0.1,30,1\n1/10,60,8\n0.6,9,5\n1,1,1\n")
            rows = load_table(source)
        self.assertEqual(rows[0],Stratum(F(1,10),90,9))
        self.assertEqual(choose_edges(rows,quantiles=4),[0,F(7,20),1])
        self.assertEqual(choose_edges(rows[-1:],quantiles=8),[0,1])

    def test_quantile_rules_and_attainability(self):
        for f, fine, brier in [("rank-imbalance.csv", 0, F(1,8)), ("rank-signed.csv", F(1,5), F(9,40))]:
            rows = load_table(ROOT/"examples"/f)
            for rule, gap, masses in [("crossing", F(3,4), [99,1]), ("nearest", F(1,4), [49,51])]:
                edges = choose_edges(rows, quantiles=2, quantile_rule=rule)
                self.assertEqual(edges, [0, gap, 1])
                _, bins, scores = certificate(rows, edges)
                self.assertEqual([b["n"] for b in bins], masses)
                self.assertEqual(scores["brier"], brier)
                self.assertEqual(scores["fine"], fine)
                self.assertEqual(scores["cancelled"], fine if rule == "crossing" else 0)
        rows = load_table(ROOT/"examples/single-probability.csv")
        for rule in ("nearest", "crossing"):
            edges = choose_edges(rows, quantiles=4, quantile_rule=rule)
            self.assertEqual(edges, [0,1])

    def test_nearest_binary_optimum_and_distinct_bins(self):
        rng = random.Random(479)
        for _ in range(100):
            sizes = [rng.randrange(1,30) for _ in range(rng.randrange(2,10))]
            rows = [Stratum(F(i,len(sizes)), count, 0) for i,count in enumerate(sizes)]
            total = sum(sizes)
            edges = choose_edges(rows, quantiles=2, quantile_rule="nearest")
            _, bins, _ = certificate(rows,edges)
            candidates = [sum(sizes[:i]) for i in range(1,len(sizes))]
            # Independent exhaustive oracle; ties use the lower rank.
            best = min(candidates, key=lambda m: (abs(2*m-total), m))
            self.assertEqual(bins[0]["n"], best)
            for k in (1, 3, len(rows)+2):
                edges = choose_edges(rows, quantiles=k, quantile_rule="nearest")
                _, bins, _ = certificate(rows,edges)
                self.assertEqual(len(bins), min(k, len(rows)))
                self.assertTrue(all(b["n"] > 0 for b in bins))

    def test_quantile_diagnostics_cli(self):
        with TemporaryDirectory() as temp:
            for k, filename, possible, masses, delta in [
                (2,"rank-imbalance.csv", False, [49,51], 1),
                (4,"single-probability.csv", False, [100], 75),
                (2,"cancellation.csv", True, [100,100], 0),
            ]:
                dest = Path(temp)/filename
                subprocess.run([sys.executable, "-B", ROOT/"run.py", ROOT/"examples"/filename,
                                "--quantiles", str(k), "--quantile-rule", "nearest", "--out", dest],
                               check=True, capture_output=True)
                diag = json.loads((dest/"summary.json").read_text())["quantile_balance"]
                self.assertEqual(diag["equal_counts_possible"], possible)
                self.assertEqual(diag["occupied_bins"], len(masses))
                self.assertEqual(diag["missing_bins"], k-len(masses))
                self.assertEqual(F(diag["max_abs_count_gap"]), delta)
                with (dest/"bins.csv").open() as f:
                    bins = list(csv.DictReader(f))
                self.assertEqual([int(b["n"]) for b in bins], masses)
                self.assertEqual([F(b["count_minus_target"]) for b in bins],
                                 [n-F(sum(masses), k) for n in masses])

    def test_nested_and_per_bin_identity(self):
        rng = random.Random(157)
        for _ in range(80):
            rows = [Stratum(F(i,10),9,rng.randrange(10)) for i in range(11)]
            _, bins, fine_partition = certificate(rows,choose_edges(rows,width="1/10"))
            _, _, coarse_partition = certificate(rows,choose_edges(rows,width="1/2"))
            self.assertGreaterEqual(fine_partition["coarse"],coarse_partition["coarse"])
            self.assertEqual(fine_partition["brier"],coarse_partition["brier"])
            for b in bins:
                self.assertEqual(b["fine"]-b["coarse"],2*min(b["pos"],b["neg"])/fine_partition["n"])

    def test_nonnested_reversal(self):
        rows = load_table(ROOT/"examples/nonnested.csv")
        scores = [certificate(rows,choose_edges(rows,width=w))[2]["coarse"] for w in ("1/2","1/3")]
        self.assertEqual(scores,[F(1,20),0])

    def test_calibrated_reference_against_outcomes(self):
        for p in (F(0),F(1,5),F(1,2),F(1)):
            for n in range(1,6):
                expectation = 0
                for outcome in product((0,1), repeat=n):
                    k = sum(outcome)
                    expectation += abs(F(k,n)-p)*p**k*(1-p)**(n-k)
                self.assertEqual(reference([Stratum(p,n,0)]),expectation)

    def test_null_draw_reconstruction(self):
        rows = [Stratum(F(i,4),4,0) for i in range(5)]
        edges = choose_edges(rows,width="1/2")
        draws = list(simulate_null(rows, edges, 20, 73))
        self.assertEqual(draws,list(simulate_null(rows, edges, 20, 73)))
        for d in draws:
            counts = list(map(int,d["events_by_stratum"].split("|")))
            self.assertEqual((counts[0],counts[-1]),(0,4))
            realized = [Stratum(r.p,r.n,k) for r,k in zip(rows,counts)]
            scores = certificate(realized,edges)[2]
            for key in ("fine","coarse","cancelled"):
                self.assertEqual(d[key],scores[key])

    def test_plot_title_and_cancellation_counts(self):
        ns = {"svg": "http://www.w3.org/2000/svg"}
        cases = [("calibrated.csv", "0,1", 0, 1), ("cancellation.csv", "0,1", 1, 1),
                 ("multiple-cancellations.csv", "0,1/2,1", 2, 2)]
        with TemporaryDirectory() as temp:
            for name, edges, affected, occupied in cases:
                dest = Path(temp)/name
                subprocess.run([sys.executable, "-B", str(ROOT/"run.py"), str(ROOT/"examples"/name),
                                "--edges", edges, "--out", str(dest)], check=True, capture_output=True)
                doc = ET.parse(dest/"reliability.svg")
                labels = [element.text for element in doc.findall("svg:text", ns)]
                with (dest/"bins.csv").open() as f:
                    bins = list(csv.DictReader(f))
                self.assertEqual(labels[0], "Reliability by forecast probability")
                self.assertEqual(sum(F(b["cancelled"]) > 0 for b in bins), affected)
                self.assertEqual(sum(int(b["n"]) > 0 for b in bins), occupied)
                self.assertIn(f"Bins with cancellation   {affected} / {occupied} occupied", labels)
                self.assertIn("Distinct probability", labels)
                self.assertIn("Pooled bin", labels)

    def test_cli_export_and_failures(self):
        def cli(*args):
            return subprocess.run([sys.executable,"-B",str(ROOT/"run.py"),*map(str,args)],capture_output=True,text=True)
        with TemporaryDirectory() as temp:
            dest = Path(temp)/"report"
            source = ROOT/"examples/cancellation.csv"
            result = cli(source,"--quantiles","2","--reps",5,"--out",dest)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads((dest/"summary.json").read_text())["scores"]["fine"],"9/50")
            self.assertTrue(ET.parse(dest/"reliability.svg").getroot().tag.endswith("svg"))
            with (dest/"null-draws.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),5)
            self.assertEqual(cli(source,"--out",dest).returncode,2)
            bad = Path(temp)/"bad"
            for option in (["--edges","0,.5,.5,1"],["--width","0"],["--quantiles","-1"],["--reps","-1"],["--width","1","--quantile-rule","nearest"]):
                self.assertEqual(cli(source,*option,"--out",bad).returncode,2)
                self.assertFalse(bad.exists())
            for table in ("p,n,events\n.5,2,3\n","p,n,events\n1.5,2,0\n","p,n,events\n","p,n,n\n.5,2,1\n"):
                malformed = Path(temp)/"bad.csv"
                malformed.write_text(table)
                self.assertEqual(cli(malformed,"--out",bad).returncode,2)
                self.assertFalse(bad.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
