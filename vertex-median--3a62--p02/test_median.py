import contextlib
import io
import math
import tempfile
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
