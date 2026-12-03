import csv
import io
import itertools
import json
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from model import contrast, indices, parse_cell, reflection, section

OFFSETS = {
    "P": ((0,0,0),), "I": ((0,0,0),(2,2,2)),
    "F": ((0,0,0),(0,2,2),(2,0,2),(2,2,0))
}


def direct(cell, hkl):
    # Expand the complete conventional cell first, then use real/imaginary phase bins.
    bins = [Fraction(0) for _ in range(4)]
    for shift in OFFSETS[cell.centering]:
        for atom in cell.atoms:
            site = tuple(a+b for a,b in zip(shift, atom.quarters))
            bins[sum(v*i for v,i in zip(site,hkl)) % 4] += atom.weight
    return [str(bins[0]-bins[2]),str(bins[1]-bins[3])]


class Reflections(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((BASE/"examples/diamond.json").read_text())
        self.cell = parse_cell(self.data)

    def test_diamond_contrast(self):
        for hkl, cause, intensity in [((2,0,0),"motif","0"),((2,2,0),"present","64"),
                                     ((1,1,1),"present","32"),((1,0,0),"centering","0"),
                                     ((1,1,0),"both","0")]:
            r = reflection(self.cell,hkl)
            self.assertEqual((r["cause"],r["intensity"]),(cause,intensity))
        self.data["atoms"][1]["weight"] = "1/2"
        r = reflection(parse_cell(self.data),(2,0,0))
        self.assertEqual((r["C"],r["B"],r["F"],r["intensity"]),(["4","0"],["1/2","0"],["2","0"],"4"))

    def test_three_lattices_signed_cube(self):
        self.data["atoms"][1]["weight"] = "-2/7"
        for centering in OFFSETS:
            self.data["centering"] = centering
            cell = parse_cell(self.data)
            for hkl in itertools.product(range(-3,4),repeat=3):
                h,k,l = hkl
                allowed = centering=="P" or (centering=="I" and (h+k+l)%2==0) or (centering=="F" and h%2==k%2==l%2)
                r = reflection(cell,hkl)
                self.assertEqual(r["C"] != ["0","0"], allowed)
                self.assertEqual(r["F"],direct(cell,hkl))

    def test_friedel_origin_and_permutation(self):
        self.data["atoms"][1]["weight"] = "-3/5"
        original = parse_cell(self.data)
        self.data["atoms"].reverse()
        permuted = parse_cell(self.data)
        for atom in self.data["atoms"]:
            atom["xyz"] = [str(Fraction(x)+d) for x,d in zip(atom["xyz"],[Fraction(1,4),Fraction(-1,2),1])]
        shifted = parse_cell(self.data)
        for hkl in itertools.product(range(-2,3),repeat=3):
            r = reflection(original,hkl)
            mate = reflection(original,[-i for i in hkl])
            self.assertEqual(mate["F"],[r["F"][0],str(-Fraction(r["F"][1]))])
            self.assertEqual(r["F"],reflection(permuted,hkl)["F"])
            self.assertEqual(r["intensity"],reflection(shifted,hkl)["intensity"])
        self.assertTrue(reflection(original,(0,0,0))["origin"])

    def test_zero_weight_sum_at_origin(self):
        self.data["atoms"][1]["weight"] = "-1"
        r = reflection(parse_cell(self.data),(0,0,0))
        self.assertEqual((r["origin"],r["cause"],r["intensity"]),(True,"motif","0"))

    def test_weight_perturbation_isolated(self):
        for hkl, causes, intensity, db, df in [
            ((1,1,0),("both","centering"),("0","0"),["1/2","0"],["0","0"]),
            ((2,0,0),("motif","present"),("0","4"),["1/2","0"],["2","0"]),
            ((1,0,0),("centering","centering"),("0","0"),["0","-1/2"],["0","0"])]:
            pair = contrast(self.cell,hkl,2,"1/2")
            self.assertEqual(tuple(pair[v]["cause"] for v in ("before","after")),causes)
            self.assertEqual(tuple(pair[v]["intensity"] for v in ("before","after")),intensity)
            self.assertEqual((pair["delta_B"],pair["delta_F"]),(db,df))
            self.assertEqual(pair["before"]["C"],pair["after"]["C"])
        self.assertEqual(self.cell.atoms[1].weight,1)
        for site,weight in [(0,1),(3,1),(True,1),(1,"8/0")]:
            with self.assertRaises(ValueError): contrast(self.cell,(1,1,1),site,weight)

    def test_input_bounds(self):
        for hkl in [[0,False,0], ["1.5",0,0],[0,-10001,2], [0,1]]:
            with self.assertRaises(ValueError): indices(hkl)
        for value in ["1/0","1/3","NaN","1e6"]:
            self.data["atoms"][0]["xyz"][0] = value
            with self.assertRaises(ValueError): parse_cell(self.data)
        for radius in [0,13,True]:
            with self.assertRaises(ValueError): section(self.cell,0,radius)

    def test_cli_export_and_error(self):
        cmd = [sys.executable,str(BASE/"crystal.py")]
        output = subprocess.check_output(cmd+["section","--layer","-1","--radius","2"], text=True)
        rows = list(csv.DictReader(io.StringIO(output)))
        self.assertEqual(len(rows),25)
        self.assertEqual(len({(r["h"],r["k"],r["l"]) for r in rows}),25)
        for r in rows:
            self.assertEqual(r["I"],reflection(self.cell,[r[v] for v in ("h","k","l")])["intensity"])
        fail = subprocess.run(cmd+["probe","10001","0","0"],capture_output=True,text=True)
        self.assertEqual(fail.returncode,2)
        self.assertIn("上限",fail.stderr)


if __name__ == "__main__":
    unittest.main()
