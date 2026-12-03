import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from homology import analyze, compare, signature
from same_order import study
from shadow import ring_observation

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text())


class SameOrderTest(unittest.TestCase):
    def test_equal_orders_and_fields_different_ring(self):
        cases = [read("order16-2x8"), read("order16-4x4")]
        results = [analyze(data, [2,3,5,7]) for data in cases]
        self.assertEqual(compare(*results), (True,False))
        self.assertEqual(signature(results[0]), ((1,2,2),(1,0,0),(1,0,0),(1,0,0)))
        # Independent tiny presentations: list element orders in each finite group.
        spectrum = []
        for a,b in ((2,8),(4,4)):
            killed = [(x,y) for x in range(a) for y in range(b) if 4*x%a == 0 and 4*y%b == 0]
            spectrum.append(len(killed))
        self.assertEqual(spectrum, [8,16])
        for data, result, order in zip(cases,results,spectrum):
            rows = ring_observation(data, result, 4)
            self.assertEqual([r["homology_order"] for r in rows], [4, order, order])

    def test_basis_change_and_ring_boundary(self):
        original = read("order16-2x8")
        changed = read("order16-2x8")
        changed["boundaries"][1] = [[2,10],[0,8]]
        for m in (2,3,4,6,8):
            l = ring_observation(original,analyze(original,[2]),m)
            r = ring_observation(changed,analyze(changed,[2]),m)
            self.assertEqual(l,r)
        for m in (0,1,224,65522):
            with self.assertRaises(ValueError):
                ring_observation(original,analyze(original,[2]),m)

    def test_exhaustion_against_count_of_partitions(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = study(7, Path(tmp))
            with (Path(tmp)/"order-groups.csv").open() as f:
                groups = list(csv.DictReader(f))
        self.assertEqual([r[2] for r in rows],[1,2,3,5,7,11,15])
        self.assertEqual([r[-1] for r in rows],[0,0,0,1,2,7,13])
        pairs = [(a["invariant_factors"],b["invariant_factors"])
                 for i,a in enumerate(groups) for b in groups[i+1:]
                 if a["measured_order"] == b["measured_order"] == "16"
                 and all(a[f] == b[f] for f in ("F2","F3","F5","F7"))]
        self.assertEqual(pairs, [("2 8","4 4")])

    def test_cli_ring_comparison(self):
        base = [sys.executable, "-B", str(ROOT/"shadow.py"), str(ROOT/"examples/order16-2x8.json"),
                "--compare", str(ROOT/"examples/order16-4x4.json"), "--json"]
        cmd = subprocess.run([*base,"--modulus","4"],capture_output=True,text=True,check=True)
        report = json.loads(cmd.stdout)
        self.assertTrue(report["equal_field_signatures"])
        self.assertFalse(report["equal_ring_orders"])
        bad = subprocess.run([*base,"--modulus","224"],capture_output=True,text=True)
        self.assertEqual(bad.returncode,2)
        self.assertIn("50000 vectors",bad.stderr)


if __name__ == "__main__":
    unittest.main()
