"""Independent finite state and closed-form oracles, boundary and CLI checks."""
import itertools
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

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
