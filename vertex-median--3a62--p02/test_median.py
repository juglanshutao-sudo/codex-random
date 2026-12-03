import contextlib
import io
import math
import tempfile
from decimal import localcontext
from fractions import Fraction as Q
from audit import norm_upper
from conditioning import forward_error
import unittest
from pathlib import Path
from median import Cloud, main, snapshot, solve
from demo import cases


class MedianTests(unittest.TestCase):
    def test_triangle_escapes_and_converges(self):
        c = Cloud(next(c for c in cases() if c["id"]=="tri-1-1"))
        s, path = solve(c)
        self.assertGreater(path[1]["x"],0)
        self.assertAlmostEqual(s["final"]["x"],2-1/math.sqrt(3),places=11)
        self.assertTrue(all(b["objective"] <= a["objective"]+1e-15 for a,b in zip(path,path[1:])))

    def test_heavy_duplicate_location(self):
        c = Cloud(dict(points=[[0,0,1],[0,0,2],[2,-1,1],[2,1,1]]))
        s, path = solve(c)
        self.assertAlmostEqual(path[0]["site_mass"],.6)
        self.assertEqual(s["first_certificate"],0)
        self.assertEqual(s["final"]["residual"],0)

    def test_single_and_segment(self):
        for p, start, cost in [([[3,4,9]],[8,4],0), ([[0,0,1],[4,0,1]],[1,0],2)]:
            for method in ["modified","smooth"]:
                s, _ = solve(Cloud(dict(points=p,start=start)),method)
                self.assertAlmostEqual(s["final"]["objective"],cost)
                self.assertEqual(s["final"]["residual"],0)

    def test_epsilon_targets_different_objective(self):
        c = Cloud(dict(points=[[0,0,3],[2,-1,1],[2,1,1]]))
        s, _ = solve(c,"smooth",1e-2)
        self.assertEqual(s["first_certificate"],0)
        self.assertLess(s["final"]["native_residual"],1e-8)
        self.assertGreater(s["final"]["residual"],.2)
        self.assertLess(s["final"]["gap"],.01*c.unit/2)

    def test_certificate_contains_known_optimum_at_every_iteration(self):
        for case in cases():
            c = Cloud(case)
            x,y = case["optimum"]
            known = sum(w*math.hypot(px-x,py-y) for px,py,w in c.sites)
            for method in ("modified","smooth"):
                _, path = solve(c,method,budget=24)
                for row in path:
                    self.assertLessEqual(row["lower"],known+2e-14*c.unit)
                    self.assertLessEqual(known,row["objective"]+2e-14*c.unit)

    def test_near_site_is_not_a_vertex(self):
        c = Cloud(dict(points=[[0,0,3],[2,-1,1],[2,1,1]]))
        self.assertEqual(snapshot(c.sites,(1e-16,0))[2]["site_mass"],0)

    def test_scale_metamorphism(self):
        for method in ["modified","smooth"]:
            values = []
            for c in (v for v in cases() if v["family"]=="triangle" and v["parameter"]==1.75):
                s, rows = solve(Cloud(c),method,budget=40)
                values.append((s["final"]["x"]/c["scale_factor"],s["final"]["residual"]))
            for a,b in zip(values,values[1:]):
                self.assertAlmostEqual(a[0],b[0],places=12)
                self.assertAlmostEqual(a[1],b[1],places=12)

    def test_input_errors(self):
        for data in ({},dict(points=[]),dict(points=[[0,0,-1]]),dict(points=[[0,0,True]]),
                     dict(points=[[0,math.inf,1]]),dict(points=[[1,1,1]],start=[1])):
            with self.assertRaises(ValueError):
                Cloud(data)
        cloud=Cloud(dict(points=[[1,1,1]]))
        for kwargs in [dict(budget=-1),dict(epsilon=0),dict(tolerance=math.nan)]:
            with self.assertRaises(ValueError):
                solve(cloud,**kwargs)

    def test_translated_triangle_regressions(self):
        for tx,ty in [(1e12,0.0),(1e14,1e14),(1e15,0.0)]:
            c = Cloud(dict(points=[[tx,ty,1],[tx+2,ty-1,1],[tx+2,ty+1,1]]))
            for method,step in [("modified",23),("smooth",38)]:
                with self.subTest(tx=tx,method=method):
                    s, rows = solve(c,method,audit=True)
                    self.assertGreater(rows[1]["offset_x"],0)
                    self.assertTrue(all(0 <= r["offset_x"] <= 2 for r in rows))
                    self.assertTrue(all(b["native_objective"] <= a["native_objective"] + 1e-15
                                        for a,b in zip(rows,rows[1:])))
                    self.assertEqual(s["first_certificate"],step)
                    self.assertIsNone(s["first_world_certificate"])
                    f = s["final"]
                    self.assertAlmostEqual(f["offset_x"],2-1/math.sqrt(3),places=14)
                    self.assertEqual(s["world_precision"]["ulp_x"],math.ulp(f["x"]))
                    self.assertEqual(f["world_objective"],snapshot(c.sites,(f["x"],f["y"]))[2]["objective"])
                    self.assertTrue(s["audit"]["split"]["certified"])
                    self.assertEqual(s["audit"]["world"]["certified"],tx==1e12)
                    with localcontext() as ctx:
                        ctx.prec = 90
                        actual = forward_error(f["x"]-tx)
                    self.assertLessEqual(actual,s["audit"]["world"]["gap_over_scale"])
                    self.assertLessEqual(f["world_rounding_distance"],math.ulp(f["x"])/2)

    def test_world_stop_does_not_use_split_cut(self):
        c = Cloud(dict(points=[[1e15,0,1],[1e15+2,-1,1],[1e15+2,1,1]]))
        s,_ = solve(c,stop="world-certificate")
        self.assertNotEqual(s["termination"],"world-certificate")
        s,_ = solve(c,stop="certificate")
        self.assertEqual(s["termination"],"certificate")
        self.assertEqual(s["final"]["step"],s["first_certificate"])

    def test_local_frame_preserves_start_and_sites(self):
        c = Cloud(dict(points=[[1e16,3,1],[1,3,1],[2,4,1]],start=[1,3]))
        for (x,y,w),(a,b,_) in zip(c.sites,c.local_sites):
            self.assertEqual(Q(x),Q(c.origin[0])+Q(a))
            self.assertEqual(Q(y),Q(c.origin[1])+Q(b))
        row = solve(c,budget=0)[1][0]
        self.assertEqual((row["x"],row["y"]),c.start)
        self.assertGreater(row["site_mass"],0)

    def test_rational_audit_at_singular_points(self):
        for case, optimum in [(dict(points=[[0,0,2],[0,0,3],[3,4,1]]),Q(5,6)),
                              (dict(points=[[0,0,1],[4,0,1]],start=[1,0]),Q(2)),
                              (dict(points=[[3,4,9]]),Q(0))]:
            s,_ = solve(Cloud(case),audit=True)
            for a in s["audit"].values():
                self.assertLessEqual(Q(a["lower"]),optimum)
                self.assertGreaterEqual(Q(a["upper"]),optimum)
                self.assertEqual(a["gap_over_scale"],0)

    def test_rational_norm_upper_across_magnitudes(self):
        for n in (-600,-81,0,87,600):
            x, y = Q(2)**n / 7, Q(2)**n / 3
            up = norm_upper(x,y)
            self.assertGreaterEqual(up*up,x*x+y*y)
            self.assertLess(up*up,(x*x+y*y)*(1+Q(1,2**75)))

    def test_cli_and_trace(self):
        here = Path(__file__).parent/"examples"
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            trace = Path(folder)/"trace.csv"
            self.assertEqual(main([str(here/"escape.json"),"--trace",str(trace),"--stop","certificate"]),0)
            self.assertIn("method,step,x,y,objective,lower,gap",trace.read_text())
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(main([str(here/"invalid.json")]),2)
                self.assertEqual(main([str(here/"escape.json"),"--trace",str(here/"escape.json")]),2)
            self.assertIn("weight must be positive", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
