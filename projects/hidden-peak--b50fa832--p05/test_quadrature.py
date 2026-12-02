import math
import unittest
from random import Random

from analyze import paired, wilson
from experiment import solve, trace
from families import Case, SHAPES, cases, cdf, density
from pilot import audit
from quadrature import adaptive, uniform


class TruthTests(unittest.TestCase):
    def test_normalization_by_independent_midpoint_sum(self):
        for shape in SHAPES:
            # Odd clipping cuts; use midpoint only over the known intersecting support.
            for c in (0.0023, 0.4113, 0.9991):
                case = Case("t","test",shape,1/64,(c,),True)
                a, b = max(0,c-case.width/2), min(1,c+case.width/2)
                f = case.function()
                n = 12000
                area = math.fsum(f(a+(i+.5)*(b-a)/n)-(.25+.75*(a+(i+.5)*(b-a)/n))
                                 for i in range(n))*(b-a)/n + .625
                self.assertAlmostEqual(area, case.truth(), places=7)

    def test_clipping_and_overlap(self):
        case = Case("t","test","triangle",1/32,(0,0.5),True)
        self.assertEqual(case.truth(),.625+.75)
        case = Case("t","test","beta",1/32,(0.5,0.5),False)
        self.assertAlmostEqual(case.function()(.5),density("beta",.5)*32)
        self.assertEqual(case.truth(),1)
        self.assertNotEqual(cdf("beta",.5),.5)

    def test_box_edges_and_invalid_inputs(self):
        c=Case("t","test","box",.25,(.5,),False)
        self.assertEqual([c.function()(x) for x in (.375,.5,.625)], [0,4,0])
        for shape,width,center in [("triangle",0,.5),("other",.1,.5),("box",.1,float("nan"))]:
            with self.assertRaises(ValueError):
                Case("t","test",shape,width,(center,),False)

    def test_frozen_matrix(self):
        all_cases=list(cases())
        self.assertEqual(len(all_cases),3832)
        self.assertEqual(len({c.id for c in all_cases}),3832)
        self.assertEqual(all_cases[:2],list(cases())[:2])


class SolverTests(unittest.TestCase):
    def test_finite_extremes(self):
        for value in (1e308, -1e308, math.nextafter(math.inf, 0), 2.0**1022):
            for panels in (1, 8):
                result = adaptive(lambda _: value, 129, panels=panels)
                self.assertEqual((result.estimate, result.indicator, result.status),
                                 (value, 0.0, "tolerance"))
            self.assertEqual(uniform(lambda _: value, 129).estimate, value)
        # Two positive runs can overflow before later samples cancel their sum.
        maximum = math.nextafter(math.inf, 0)
        self.assertEqual(uniform(lambda x: maximum if x < .5 else -maximum, 100).estimate, 0)

    def test_cubic_and_no_double_counting(self):
        for p in (1,8):
            for force in (False,True):
                for f,truth in [(lambda x:2,2),(lambda x:x**3,.25)]:
                    r=adaptive(f,129,panels=p,force=force)
                    self.assertEqual(r.estimate,truth)
                    self.assertEqual(r.status,"budget" if force else "tolerance")
                    self.assertEqual(len(r.samples),129 if force else 4*p+1)

    def test_exact_blind_spot_and_largest_empty_gap(self):
        self.assertEqual(audit()["area"],"1")
        nodes=sorted(adaptive(lambda x:0,129,panels=8).samples)
        a,b=max(zip(nodes,nodes[1:]), key=lambda p:p[1]-p[0])
        c=Case("a","test","triangle",(b-a)/4,((a+b)/2,),False)
        for p in (1,8):
            result=adaptive(c.function(),129,panels=p)
            self.assertEqual((result.status,result.estimate,result.indicator),("tolerance",0,0))
            self.assertEqual(c.truth(),1)
        forced=adaptive(c.function(),129,panels=8,force=True)
        self.assertTrue(c.hit(forced.samples))

    def test_charged_once_and_arbitrary_ceiling(self):
        seen=set()
        def f(x):
            self.assertNotIn(x,seen)
            seen.add(x)
            return math.exp(x)
        r=adaptive(f,63,panels=1,force=True)
        self.assertEqual(len(seen),61)
        self.assertEqual(seen,set(r.samples))
        self.assertAlmostEqual(r.estimate,math.e-1,places=10)
        self.assertLessEqual(len(r.samples),63)

    def test_status_when_budget_and_threshold_coincide(self):
        self.assertEqual(adaptive(lambda x:1,5).status,"tolerance")
        r=adaptive(lambda x:math.exp(x),5,tol=0)
        self.assertEqual(r.status,"budget")
        self.assertGreater(r.indicator,0)

    def test_float_resolution_on_clipped_jump(self):
        c=Case("clip","test","box",1/128,(0.0018753377826125073,),True)
        result=adaptive(c.function(),257,force=True)
        self.assertEqual(len(result.samples),257)
        self.assertEqual(result.status,"budget")
        self.assertAlmostEqual(c.truth(),result.estimate,places=12)

    def test_rng_and_matched_actual_cost(self):
        c=next(cases())
        cost=len(solve(c,"plain",129).samples)
        s=solve(c,"stratified@plain",129)
        self.assertEqual(len(s.samples),cost)
        self.assertEqual(s.samples,solve(c,"stratified",cost).samples)
        self.assertEqual(len({int(x*cost) for x in s.samples}),cost)
        self.assertEqual(uniform(lambda x:x,33).estimate,.5)

    def test_invalid_inputs(self):
        for args in [(4,.1,1),(33,-.1,1),(33,float("nan"),1),(33,.1,3)]:
            with self.assertRaises(ValueError):
                adaptive(lambda x:0,args[0],args[1],args[2])
        for cap in (0,-1,1.1):
            with self.assertRaises(ValueError):
                uniform(lambda x:0,cap)
        with self.assertRaises(ValueError):
            adaptive(lambda x:float("nan"),5)
        with self.assertRaises(ValueError):
            trace("?", "plain", 129)

    def test_paired_interval_and_wilson(self):
        rows={k:{str(i):dict(plain=int(i<8),scout32=int(i<4)) for i in range(10)}
              for k in (64,128)}
        out=paired(rows)
        self.assertAlmostEqual(out["risk_ratio"], .5)
        self.assertAlmostEqual(out["difference"], -.4)
        self.assertEqual(out["plain_only"], 8)
        lo,hi=wilson(0,100)
        self.assertAlmostEqual(lo,0)
        self.assertLess(hi,.04)


if __name__=="__main__":
    unittest.main()
