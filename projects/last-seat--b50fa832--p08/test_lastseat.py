import csv
from fractions import Fraction
from itertools import product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from experiment import census_check, oracle_seats
from lastseat import Frontier, allocate, audit, inspect_csv, moved


class Arithmetic(unittest.TestCase):
    def test_every_route_against_independent_reapportionment(self):
        for p in product(range(1,5), repeat=3):
            for h in range(3,9):
                f = Frontier(p,h)
                for d,r,t,_ in f.routes():
                    expected = next((n for n in range(1,p[d])
                                     if oracle_seats(moved(p,d,r,n),h)!=f.seats), None)
                    self.assertEqual(t, expected, (p,h,d,r))

    def test_exact_tie_row_order(self):
        for pop,expected in [((4,2),(2,1)), ((2,4),(1,2))]:
            report,_ = audit(("A","B"),pop,3)
            self.assertEqual(tuple(report["seats"].values()),expected)
        self.assertEqual(audit(("A","B"),(4,2),3)[0]["radius"],2)
        self.assertEqual(audit(("B","A"),(2,4),3)[0]["radius"],1)

    def test_unequal_priorities_with_equal_float(self):
        large = 10**19
        self.assertEqual(float(large),float(large+1))
        self.assertEqual(allocate((large,large+1),3),(1,2))

    def test_third_party_displacement(self):
        f = Frontier((1,2,2),4)
        self.assertEqual(f.seats,(1,2,1))
        self.assertIn((2,0,1,None),list(f.routes()))
        self.assertEqual(allocate((2,2,1),4),(2,1,1))

    def test_no_transfer(self):
        for p,h in [((1,1,1),6),((10,),20),((2000,500),2)]:
            report,_ = audit(tuple(map(str,range(len(p)))),p,h)
            self.assertIsNone(report["radius"])
            self.assertIsNone(report["witness"])

    def test_finite_strict_overestimate(self):
        report,_ = audit(("A","B","C"),(3,10,8),8)
        self.assertEqual((report["radius"],report["boundary_shortcut"]["people"]), (1,2))
        q1,q2 = map(Fraction,report["witness"]["squared_priorities"]["1"])
        self.assertGreater(q2,q1)

    def test_same_state_boundary(self):
        report,_ = audit(("A","B","C"),(2,2,3),7)
        self.assertEqual(report["boundary_shortcut"],dict(donor="C",recipient="C",people=None))
        self.assertEqual(report["radius"],1)

    def test_official_quantities(self):
        names,p = inspect_csv(Path("data/census2020.csv"))
        rep,_ = audit(names,p,435)
        self.assertEqual(rep["radius"],20)
        self.assertEqual(rep["witness"]["seat_changes"],{"Minnesota":[8,7],"New York":[26,27]})
        self.assertEqual(rep["addition_only"],{"people":89,"state":"New York"})
        self.assertEqual(rep["certificate"]["ordered_routes_checked"],2450)
        validation = census_check()
        self.assertEqual(validation["reference_ranks"],395)
        self.assertLess(float(validation["max_abs_published_priority_error"]),0.000001)

    def test_addition_against_exhaustion(self):
        for p in product(range(1,4),repeat=3):
            h = 5
            candidates = []
            for r in range(len(p)):
                for t in range(1,30):
                    edited = list(p)
                    edited[r] += t
                    if oracle_seats(tuple(edited),h) != oracle_seats(p,h):
                        candidates.append((t,r))
                        break
            self.assertEqual(Frontier(p,h).addition(), min(candidates))

    def test_invalid_parameters(self):
        for p,h in [((1,0),3),((2,-1),3),((1,2),1),((),0),((1.1,2),4)]:
            with self.assertRaises(ValueError):
                allocate(p,h)


class Files(unittest.TestCase):
    def test_csv_errors(self):
        with TemporaryDirectory() as td:
            path = Path(td)/"case.csv"
            for s in ["state,wrong\na,1", "state,population\na,1\na,2",
                      "state,population\n,2","state,population\na,1.2",
                      "state,population\na,1,2","state,population\na",
                      "state,population,population\na,1,2"]:
                path.write_text(s)
                with self.assertRaises(ValueError):
                    inspect_csv(path)

    def test_export_and_input_collision(self):
        with TemporaryDirectory() as td:
            path = Path(td)/"test.csv"
            path.write_text("state,population\nA,2\nB,4\nC,4\n")
            cmd = [sys.executable,"lastseat.py",str(path),"--house","5"]
            for flag in ["--ledger","--pairs"]:
                res = subprocess.run(cmd+[flag,str(path)],capture_output=True)
                self.assertEqual(res.returncode,2)
                self.assertIn(b"distinct",res.stderr)
            ledger,pairs = Path(td)/"ledger.csv",Path(td)/"pairs.csv"
            subprocess.run(cmd+["--ledger",str(ledger),"--pairs",str(pairs)],
                           check=True,capture_output=True)
            with pairs.open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),6)
            with ledger.open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),2)


if __name__ == "__main__":
    unittest.main()
