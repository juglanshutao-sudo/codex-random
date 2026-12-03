import unittest

from choose import POLICIES, choose
from transport import Clouds, exact, make_clouds


class SelectionTests(unittest.TestCase):
    def test_unknown_w2_enclosed_at_equal_work(self):
        for cloud in (make_clouds('unequal',2,137,12), make_clouds('identity',1,77,9),
                      Clouds([[0,0],[2,0],[0,3]],[.4,.3,.3],[[1,0],[0,2]],[.55,.45])):
            for budget in (38,64,256):
                for m in ('log','continuation'):
                    work = set()
                    for policy in POLICIES:
                        r = choose(cloud,budget,policy,m)
                        truth = exact(cloud,cloud.costs()[0][0])
                        self.assertLessEqual(r['lower']-1e-12*r['scale'],truth)
                        self.assertLessEqual(truth,r['upper']+1e-12*r['scale'])
                        self.assertEqual(r['upper'],min(z['upper'] for z in r['candidates']))
                        self.assertEqual(r['lower'],max(z['lower'] for z in r['candidates']))
                        work.add(r['entry_visits'])
                    self.assertEqual(work,{(2*budget+14)*len(cloud.a)*len(cloud.b)})

    def test_small_budget_rejected(self):
        with self.assertRaises(ValueError):
            choose(make_clouds('identity',1,5),37)
