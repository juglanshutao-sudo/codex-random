"""Runnable checks on the estimator, count boundaries, and persisted observations."""
import csv
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from bench import read_counts
from intervals import evaluate, newcombe, prior
from exact_baselines import support
from study import limits, sample, scenarios

BASE = Path(__file__).parent
CHOICE = dict(cap=8,alpha=.05)


class Checks(unittest.TestCase):
    def test_known_newcombe(self):
        lo, hi = newcombe(np.array([0.]),10.,np.array([0.]),10.)
        self.assertAlmostEqual(hi.item(),.2775327998628892)
        self.assertAlmostEqual(lo.item(),-hi.item())

    def test_swap_groups_mirrors_intervals(self):
        _, (x0,n0,x1,n1) = read_counts(BASE/"examples/lines.csv")
        a, _ = evaluate(x0,n0,x1,n1,**CHOICE)
        b, _ = evaluate(x1,n1,x0,n0,**CHOICE)
        for method in a:
            np.testing.assert_allclose(a[method][0],-b[method][1],atol=2e-12)
            np.testing.assert_allclose(a[method][1],-b[method][0],atol=2e-12)

    def test_leave_one_out(self):
        x = np.array([2,2,7,6,0])
        n = np.array([10,12,9,11,10])
        a,b = prior(x,n,8)
        x[3] += 5
        aa,bb = prior(x,n,8)
        self.assertEqual((a[3],b[3]),(aa[3],bb[3]))

    def test_exact_strength_boundaries_do_not_use_target(self):
        fixtures = [([0,1,4,4,6],10,(120,280)), ([2,6],11,(140,260))]
        for peers,n,expected in fixtures:
            rows = np.array([peers+[k] for k in range(n+1)])
            for idx in range(len(peers)+1):
                x = np.roll(rows, idx+1, axis=1)
                a,b = prior(x, np.full(x.shape[1],n),16)
                np.testing.assert_array_equal(a[:,idx], np.full(n+1,expected[0]))
                np.testing.assert_array_equal(b[:,idx], np.full(n+1,expected[1]))

    def test_integer_and_unequal_sizes_against_fraction_reference(self):
        rng=np.random.default_rng(828)
        for n in (np.full(6,10),np.full(6,80),np.full(6,1_000_000),
                  np.array([11,12,17,18,23,24]),np.array([1,8,17,12,13,21])):
            rows=rng.binomial(n,rng.uniform(.002,.998,size=(7,6)))
            a,b=prior(rows,n,16)
            for i,row in enumerate(rows):
                for j in range(len(row)):
                    peer=[(Fraction(int(v),int(k)),int(k)) for t,(v,k) in enumerate(zip(row,n)) if t!=j]
                    m=len(peer)
                    avg=sum(p for p,k in peer)/m
                    want=(50,50)
                    if avg not in (0,1) and min(k for p,k in peer)>1:
                        v=sum((p-avg)**2 for p,k in peer)/(m-1)-sum(p*(1-p)/(k-1) for p,k in peer)/m
                        ess=avg*(1-avg)/max(v,Fraction(1,1_000_000))-1
                        strength=max(k for k in (2,4,8,16) if k<=max(2,ess))
                        center=min(99,max(1,5*int(20*avg+Fraction(1,2))))
                        want=(center*strength,(100-center)*strength)
                    self.assertEqual((a[i,j],b[i,j]),want)

    def test_extremes_one_line_and_single_peer_observation(self):
        for x,n in [(np.array([0]),np.array([1])),(np.array([10,10,10]),np.full(3,10)),
                    (np.array([0,0,0]),np.full(3,10)),(np.array([0,1,1]),np.ones(3,int))]:
            a,b = prior(x,n,16)
            self.assertTrue(np.all((a==50)&(b==50)))
            bounds,_=evaluate(x,n,n-x,n,**CHOICE)
            for lo,hi in bounds.values():
                self.assertTrue(np.all((-1-1e-12<=lo)&(lo<=hi)&(hi<=1+1e-12)))

    def test_bound_endpoints(self):
        lo,hi=limits(np.array([0,20000]),20000,168)
        self.assertEqual(lo[0],0)
        self.assertEqual(hi[1],1)
        self.assertAlmostEqual(hi[0],1-(.05/168)**(1/20000))

    def test_bad_csv(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"table.csv"
            for body in ["","A,-1,4,1,2","A,1,0,1,2","B,1,3,3,2","A,1.0,4,1,2",
                         "A,1,4,0,4\nA,1,4,1,4","A,1,4,1,2,extra",",0,5,0,5","A,1,4,1"]:
                path.write_text("line,x0,n0,x1,n1\n"+body)
                with self.assertRaises(ValueError):
                    read_counts(path)

    def test_raw_replay(self):
        cases=list(scenarios())
        with np.load(BASE/"results/counts.npz") as raw:
            self.assertEqual(len(raw.files),28)
            for i in (0,13,27):
                x0,_,x1,_=sample(cases[i],i,False)
                np.testing.assert_array_equal(raw[f"case{i:02}"],np.stack((x0,x1),axis=1))

    def test_separate_baselines_on_all_count_pairs(self):
        n0,n1=10,25
        x0,x1=np.indices((n0+1,n1+1))
        x0,x1=x0.ravel(),x1.ravel()
        methods,_=evaluate(x0,np.full_like(x0,n0),x1,np.full_like(x1,n1),**CHOICE)
        for name in ["newcombe","agresti_caffo","jeffreys"]:
            calculated=np.stack(methods[name],axis=-1).reshape(n0+1,n1+1,2)
            np.testing.assert_allclose(calculated,support(name,n0,n1),atol=2e-14,rtol=0)

    def test_ablation_pairing_and_refinement(self):
        with (BASE/"results/arm_ablation.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),240)
        ref={(r["scenario"],r["line"]):int(r["hits"]) for r in rows if r["arm_borrowing"]=="neither"}
        for r in rows:
            self.assertEqual(int(r["hits"])-ref[(r["scenario"],r["line"])],int(r["gained"])-int(r["lost"]))
        with (BASE/"results/grid_sensitivity.csv").open() as f:
            grid=list(csv.DictReader(f))
        self.assertEqual(len(grid),60)
        for r in grid:
            self.assertLessEqual(float(r["max_endpoint_change"]),2/512+1e-12)
            self.assertLessEqual(abs(int(r["fine_hits"])-int(r["coarse_hits"])),int(r["changed_membership"]))

    def test_export_shape_and_conservation(self):
        with (BASE/"results/cells.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),840)
        keys={(r["scenario"],r["line"],r["method"]) for r in rows}
        self.assertEqual(len(keys),840)
        for row in rows:
            self.assertEqual(int(row["hits"])+int(row["miss_above"])+int(row["miss_below"]),20000)
            self.assertLessEqual(float(row["lower"]),float(row["coverage"]))
            self.assertLessEqual(float(row["coverage"]),float(row["upper"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
