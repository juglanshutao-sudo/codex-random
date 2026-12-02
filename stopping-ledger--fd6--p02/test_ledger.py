import csv
import io
import subprocess
import sys
import unittest
from fractions import Fraction as F

from ledger import decisions, evaluate, interval, replay, schedule
from oracle import brute
from probe import count_misses


class LedgerTest(unittest.TestCase):
    def test_pathwise_oracle(self):
        for p in (F(0),F(1,10),F(1,2),F(9,10),F(1)):
            for looks in ([1,3,6],[2,4,6,8,10],list(range(1,11))):
                result, rows = evaluate(float(p),.05,looks)
                exact = brute(p,F(1,20),looks)
                for reference, row in zip(exact,rows):
                    for value,key in zip(reference,("cp_first","mixture_first","mixture_at_cp_stop_mass")):
                        self.assertAlmostEqual(float(value),row[key],places=13)
                self.assertAlmostEqual(result["mixture_miss_at_cp_stop"], float(sum(r[2] for r in exact)))

    def test_exact_registered_counts(self):
        r, _ = evaluate(.5,.05,list(range(10,101)))
        for name in ("cp","mixture"):
            self.assertAlmostEqual(r[name+"_ever"],float(count_misses(name,100,10)),places=14)

    def test_boundary_equality(self):
        # All-success CP lower bound at n=1 equals alpha/2.
        self.assertFalse(decisions(1,.025,.05)[0][1])
        self.assertTrue(decisions(1,.02499999999999,.05)[0][1])
        # Jeffreys predictive success probability is also 1/2 at n=1.
        self.assertFalse(decisions(1,.025,.05)[1][1])
        self.assertTrue(decisions(1,.02499999999999,.05)[1][1])

    def test_intervals_and_decisions(self):
        for n in (1,9,60,100):
            for p in (0.,1e-8,.01,.1,.49,.7,.98,1.):
                masks = decisions(n,p,.05)
                for s in range(n+1):
                    for key,mask in zip(("cp","mixture"),masks):
                        lo,hi = interval(key,n,s,.05)
                        self.assertLessEqual(lo,s/n)
                        self.assertLessEqual(s/n,hi)
                        if min(abs(p-lo),abs(p-hi))>2e-13:
                            self.assertEqual(mask[s], p < lo or p > hi)

    def test_empty_evidence_at_endpoints(self):
        for p in (0.,1.):
            r,_ = evaluate(p,1e-9,schedule(21,1,5))
            self.assertEqual(r["cp_ever"]+r["mixture_ever"],0.)
        for n in (3,100,500):
            lo,hi = interval("cp",n,0,.05)
            self.assertEqual(lo,0.)
            self.assertAlmostEqual(hi,1-(.05/2)**(1/n),places=14)

    def test_reentry_and_cadence(self):
        bits="1111111101001"
        rows=list(replay(bits,.5,.05,schedule(13,10,2)))
        self.assertEqual([r["n"] for r in rows],[10,12,13])
        self.assertEqual([r["cp_stage"] for r in rows],["first","after","after"])
        self.assertEqual([r["cp_excludes"] for r in rows],[1,0,0])

    def test_command(self):
        def run(*args):
            return subprocess.run([sys.executable,"stopping.py",*args],capture_output=True,text=True)
        self.assertEqual(run("risk","--p","nan").returncode,2)
        self.assertEqual(run("risk","--horizon","501").returncode,2)
        self.assertEqual(run("replay","--bits","101a").returncode,2)
        r = run("risk","--first","20","--horizon","20","--confidence",".9")
        self.assertEqual(r.returncode,0,r.stderr)
        row = next(csv.DictReader(io.StringIO(r.stdout)))
        self.assertEqual(row["alpha"],"0.1")
        self.assertEqual(row["cp_final_miss"],row["cp_ever"])


if __name__ == "__main__":
    unittest.main()
