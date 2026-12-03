import math
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from slope import Learner, LIMIT, STARTS, goal, move, rollout, summary

class TestMountainCar(unittest.TestCase):
    def test_nominal(self):
        self.assertEqual(move((-1.2,-.07),0,"standard"),(-1.2,0.))
        x,v=move((-.5,0.),2,"standard")
        self.assertAlmostEqual(v,.001-.0025*math.cos(-1.5))
        self.assertAlmostEqual(x,-.5+v)
        self.assertTrue(goal(move((.499,.06),2,"standard")))
        self.assertFalse(goal((.5,-.00001)))
    def test_tiles_edges(self):
        for layers in (1,4,8,13,32):
            m=Learner(layers=layers)
            for x in (-1.2,.6):
                for v in (-.07,.07):
                    tiles=m.tiles((x,v))
                    self.assertEqual(len(set(tiles)),layers)
                    self.assertTrue(all(k*81<=i<(k+1)*81 for k,i in enumerate(tiles)))
    def test_analytic_td(self):
        for terminal,expected in [(True,-3),(False,1)]:
            m=Learner(layers=2)
            m.weights={0:[0.,1.,0.],81:[0.,1.,0.]}
            self.assertEqual(m.update((0,81),1,2,-1,4,terminal),expected)
            self.assertAlmostEqual(m.weights[0][1],1+.2*expected)
    def test_truncation_keeps_bootstrap(self):
        class Spy(Learner):
            def update(self,*args):
                self.calls.append(args[-1])
                return super().update(*args)
        m=Spy(reward=0)
        m.calls=[]
        m.train(1)
        self.assertEqual(m.calls,[False]*LIMIT)
    def test_resume(self):
        m=Learner(layers=3)
        m.train(4)
        expected=rollout(m,-.55)
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/"model"
            m.save(file)
            r=Learner.load(file)
            self.assertEqual(rollout(r,-.55),expected)
            r.train(2)
            m2=Learner(layers=3)
            m2.train(6)
            self.assertEqual((r.history,r.weights),(m2.history,m2.weights))
    def test_bad(self):
        with self.assertRaises(ValueError):
            Learner(layers=0)
        with self.assertRaises(ValueError):
            rollout(Learner(),float('nan'))
    def test_null(self):
        m=Learner(reward=0)
        m.train(12)
        rows=rollout(m,-.5)
        self.assertEqual(len(rows),LIMIT)
        self.assertEqual({r["action"] for r in rows},{1})
        self.assertEqual(rows[-1]["stop"],"limit")
        self.assertEqual(len(set(STARTS)),24)
        self.assertEqual(summary([dict(steps=200,goal=False)])["median_success"],"")

if __name__=="__main__":
    unittest.main()
