"""Independent short-path enumeration, frontier checks, paired break-even regression."""
import csv
import itertools
import tempfile
import unittest
from pathlib import Path

from model import Shelf
from reprice import DEFAULT_FEES, reprice
from service_cost import frontier, order_at, order_lines, prices
from study import DEFAULT, ROOT, read_design


class ServiceChecks(unittest.TestCase):
    def test_two_step_exact_paths(self):
        shelf = Shelf(2,2,(.4,.7),(2,4))
        # Five disjoint event types: (probability, preference list, original lost cost).
        events = [(.2,(),0),(.125,(0,1),2),(.375,(0,),2),(.18,(1,0),4),(.12,(1,),4)]
        lines = order_lines((.5,.3,.25,.6),shelf)
        for stock,(base,swaps) in lines.items():
            mean_base = mean_swaps = 0
            for e,f in itertools.product(events,repeat=2):
                inventory = list(stock)
                cost = count = 0
                for _,pref,lost in (e,f):
                    found = next((i for i in pref if inventory[i]>0),None)
                    if found is None:
                        cost += lost
                    else:
                        inventory[found] -= 1
                        count += int(found!=pref[0])
                p = e[0]*f[0]
                mean_base += p*(cost+.4*inventory[0]+.7*inventory[1])
                mean_swaps += p*count
            self.assertAlmostEqual(base,mean_base)
            self.assertAlmostEqual(swaps,mean_swaps)

    def test_frontier(self):
        design,shelf = read_design(DEFAULT)
        for reg in design["regimes"]:
            lines = order_lines(reg["prob"],shelf)
            pieces = frontier(lines,4)
            self.assertAlmostEqual(pieces[0][0],0)
            self.assertAlmostEqual(pieces[-1][1],4)
            for lo,hi,stock,base,slope in pieces:
                self.assertEqual(order_at(lines,(lo+hi)/2),stock)
            for current,nxt in zip(pieces,pieces[1:]):
                self.assertAlmostEqual(current[1],nxt[0])
                self.assertGreaterEqual(current[4],nxt[4])
                fee = current[1]
                self.assertAlmostEqual(current[3]+fee*current[4],nxt[3]+fee*nxt[4])

    def test_frozen_crossings(self):
        with (ROOT/"evidence/v3/frozen-crossings.csv").open() as f:
            rows = {r["regime"]:r for r in csv.DictReader(f)}
        self.assertAlmostEqual(float(rows["A_to_B"]["break_even_fee"]),.10685098)
        self.assertAlmostEqual(float(rows["B_to_A"]["break_even_fee"]),.16665378)
        self.assertFalse(rows["no_switch"]["break_even_fee"])
        with (ROOT/"evidence/replicates.csv").open() as f:
            old = {(r["regime"],r["rep"],r["method"]):r for r in csv.DictReader(f)}
        seen = set()
        with (ROOT/"evidence/v3/repriced-replicates.csv").open() as f:
            for r in csv.DictReader(f):
                key = r["regime"],r["rep"],r["method"]
                if float(r["fee"])==0 and key in old and r["policy"]=="reoptimized":
                    self.assertEqual([r[k] for k in ("stock_A","stock_B","cost")],
                                     [old[key][k] for k in ("stock_A","stock_B","cost")])
                    seen.add(key)
        self.assertEqual(seen,set(old))

    def test_reproduce(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            reprice(DEFAULT,root,prices(DEFAULT_FEES))
            for p in root.iterdir():
                self.assertEqual(p.read_bytes(),(ROOT/"evidence/v3"/p.name).read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
