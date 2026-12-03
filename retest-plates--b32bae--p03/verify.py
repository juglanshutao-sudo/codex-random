"""Independent finite state and closed-form oracles, boundary and CLI checks."""
import itertools
import json
from collections import Counter, defaultdict
from fractions import Fraction
from decimal import Decimal
from pathlib import Path
from math import comb
import subprocess
import sys
import tempfile
import unittest

from arrangements import permutation_mass, replay_distributions
from evidence.v0_probe import calculate
from plates import Setup, compare, encode, evaluate, loads, read_setup


def enumerated(n, k, p):
    outcomes = defaultdict(Fraction)
    for bits in itertools.product([0, 1], repeat=n):
        defective = sum(bits)
        weight = p**defective * (1-p)**(n-defective)
        retests = 0
        for i in range(0, n, k):
            pieces = bits[i:i+k]
            if len(pieces) > 1 and any(pieces):
                retests += len(pieces)
        if weight:
            outcomes[retests] += weight
    return dict(outcomes)


class Verify(unittest.TestCase):
    def test_all_small_batches(self):
        for n in range(1, 9):
            for k in range(1, n+1):
                for p in map(Fraction, ["0","0.03","0.5","1"]):
                    weights, denominator = loads(n, k, p)
                    actual = {i: Fraction(w, denominator) for i,w in weights.items()}
                    with self.subTest(n=n,k=k,p=p):
                        self.assertEqual(actual, enumerated(n,k,p))
                        self.assertEqual(sum(actual.values()), 1)

    def test_two_oracles_agree(self):
        for n,p in [(48,Fraction("0.03")), (96,Fraction("0.02"))]:
            for k in range(1,25):
                value = evaluate(n,12,p,k)
                self.assertEqual((value.tests,value.plates,value.overflow),calculate(n,k,p,12))
                self.assertEqual(sum(value.total_mass.values()),value.denominator)

    def test_round_boundaries(self):
        self.assertEqual(evaluate(13,12,Fraction(0),4).plates,1)
        bad = evaluate(13,12,Fraction(1),4)
        self.assertEqual((bad.tests,bad.plates,bad.overflow), (16,2,0))
        # Sequential single-hole use cannot reuse the original completed plate.
        self.assertEqual(evaluate(4,12,Fraction(1),4).plates,2)
        self.assertEqual(evaluate(7,3,Fraction(1),3).plates,3)
        self.assertEqual(evaluate(7,3,Fraction(1),1).tests,7)

    def test_exact_limits_ties_and_no_candidate(self):
        # N=2,k=2, C=1, P(overflow)=3/4; equality is feasible.
        def choose(p,limit,sizes=(2,)):
            return compare(Setup(2,1,Fraction(p),sizes,Fraction(limit)))[1]
        self.assertEqual(choose("0.5","0.75")["within_limit"]["candidates"],[2])
        self.assertEqual(choose("0.5","0.749999")["within_limit"]["min_tests"],[])
        tied = compare(Setup(4,12,Fraction(0),(2,3,4),None))[1]
        self.assertEqual(tied["min_plates"],[2,3,4])

    def test_input_and_exact_export(self):
        config = json.loads(Path("examples/reversal.json").read_text())
        for key,value in [("group_sizes",[]),("items",0),("items",513),("items",True),
                          ("group_sizes",[49]),("defect_probability","1.3"),
                          ("defect_probability","NaN"),("wells_per_plate",0),
                          ("overflow_limit","-0.1"),("typo",0)]:
            with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                read_setup(dict(config,**{key:value}))
        # Largest batch and six-decimal rate export navigates Python's conversion limit.
        encoded = encode(evaluate(512,12,Fraction("0.000001"),256))
        self.assertEqual(sum(int(pair[1]) for pair in encoded["retest_well_counts"]),
                         int(encoded["pmf_denominator"]))

    def test_rare_and_zero_reports(self):
        for name, positive in [("rare", True), ("rare-zero", False)]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                path = Path(folder)/"report.json"
                run = subprocess.run([sys.executable, "-B", "plates.py", f"examples/{name}.json",
                                      "--output", str(path)], capture_output=True, text=True, check=True)
                report = json.loads(path.read_text())
                plan = report["plans"][0]
                value = Fraction(int(plan["overflow_count"]), int(plan["pmf_denominator"]))
                q = 1 - (1 - Fraction("0.000001"))**2
                self.assertEqual(value, q**256 if positive else 0)
                self.assertEqual(Decimal(plan["overflow_probability"]) > 0, positive)
                self.assertEqual(report["choices"]["within_limit"]["candidates"], [] if positive else [2])
                row = run.stdout.splitlines()[1]
                self.assertIn("E-1457%" if positive else "0%", row)
                self.assertTrue(row.endswith("否" if positive else "是"))

    def test_permutations_against_every_binary_arrangement(self):
        for n in range(1, 10):
            masks = list(itertools.product((0, 1), repeat=n))
            for k in range(1, n + 1):
                expected = defaultdict(Counter)
                for state in masks:
                    positive = {i//k for i, bit in enumerate(state) if bit}
                    load = sum(size for group in positive if (size := min(n - group*k, k)) > 1)
                    expected[sum(state)][load] += 1
                for d in range(n + 1):
                    self.assertEqual(permutation_mass(n, k, d), expected[d], (n,k,d))

    def test_different_defect_counts_receive_equal_batch_weight(self):
        # N=5, k=2; a defect in the final singleton is already identified.
        bits = ["00000", "00001", "10000"]
        observed, shuffled = replay_distributions(5, 2, bits, Counter({0:1,1:2}))
        self.assertEqual(observed, ({0:2,2:1},3))
        mass, den = shuffled
        self.assertEqual({i:Fraction(v,den) for i,v in mass.items()},
                         {0:Fraction(7,15), 2:Fraction(8,15)})

    def test_spatial_and_offline_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)/"saved.json"
            copy = Path(folder)/"copy.json"
            subprocess.run([sys.executable, "-B", "plates.py", "examples/spatial.json",
                            "--batches", "examples/spatial.csv", "--output", str(out)],
                           check=True, capture_output=True)
            doc = json.loads(out.read_text())
            for name, weights, eligible in [("adjacent", [[6,"32"],[12,"16"]], [6]),
                                            ("spaced", [[18,"48"]], [])]:
                group = doc["series"][name]
                self.assertEqual(group["position_defect_counts"], [3]*48)
                result = group["observed"]
                self.assertEqual(result["plans"][0]["retest_well_counts"], weights)
                self.assertEqual(result["choices"]["within_limit"]["candidates"], eligible)
                permuted = group["permuted"]["plans"][0]
                # Three positives in three of eight groups, one of six positions in each.
                expected = Fraction(comb(8,3)*6**3,comb(48,3))
                self.assertEqual(Fraction(int(permuted["overflow_count"]), int(permuted["pmf_denominator"])), expected)
            subprocess.run([sys.executable, "-B", "plates.py", str(out), "--output", str(copy)],
                           check=True, capture_output=True)
            self.assertEqual(copy.read_bytes(), out.read_bytes())

    def test_csv_validation_and_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg, csvfile, out = [Path(folder)/p for p in ("cfg.json","batches.csv","out.json")]
            cfg.write_text('{"items":5,"wells_per_plate":2,"group_sizes":[2],"defect_probability":0.2}')
            out.write_text("previous")
            cmd = [sys.executable, "-B", "plates.py", str(cfg), "--batches", str(csvfile), "--output", str(out)]
            for text in ["defect_mask_hex\n20\n", "defect_bits\n1000x\n", "defect_bits\n",
                         "defect_mask_hex,defect_bits\n00,00000\n", "series,defect_bits\nx\n"]:
                csvfile.write_text(text)
                self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
                self.assertEqual(out.read_text(), "previous")
            csvfile.write_text("defect_bits\n00001\n00001\n10000\n")
            subprocess.run(cmd, check=True, capture_output=True)
            doc = json.loads(out.read_text())
            self.assertEqual(doc["batch_samples_hex"]["sample"], ["01","01","10"])
            self.assertEqual(doc["series"]["sample"]["observed"]["plans"][0]["retest_well_counts"],
                             [[0,"2"],[2,"1"]])

    def test_cli_recovery_and_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"input.json"
            output = Path(folder)/"report.json"
            command = [sys.executable,"-B","plates.py",str(path),"--output",str(output)]
            path.write_text("{broken")
            output.write_text("existing")
            run = subprocess.run(command,capture_output=True)
            self.assertEqual(run.returncode,2)
            self.assertEqual(output.read_text(),"existing")
            path.write_bytes(Path("examples/reversal.json").read_bytes())
            subprocess.run(command,check=True,capture_output=True)
            report = json.loads(output.read_text())
            self.assertEqual(report["choices"]["min_plates"],[4])
            self.assertEqual(report["choices"]["within_limit"]["min_tests"],[4])
            for plan in report["plans"]:
                den = int(plan["pmf_denominator"])
                self.assertEqual(sum(int(w) for _,w in plan["total_plate_counts"]),den)
            overwrite = command[:-1] + [str(path)]
            self.assertEqual(subprocess.run(overwrite,capture_output=True).returncode,2)
            self.assertEqual(json.loads(path.read_text()),report["scenario"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
