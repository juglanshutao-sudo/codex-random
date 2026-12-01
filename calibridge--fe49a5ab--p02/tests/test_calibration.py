import itertools
import math
import random
import unittest

import calibridge as cb


class CalibrationTests(unittest.TestCase):
    def test_pav_is_optimal_among_all_monotone_partitions(self):
        rng = random.Random(654)
        for _ in range(45):
            n = [rng.randrange(1, 9) for _ in range(5)]
            h = [rng.randint(0, total) for total in n]
            x = list(range(5))
            p = cb.pav(n, h)
            def loss(f):
                return sum(a*(v-1)**2+(b-a)*v*v for a,b,v in zip(h,n,f))
            self.assertEqual(p, sorted(p))
            for bits in itertools.product([False, True], repeat=4):
                cut = [0] + [i+1 for i,flag in enumerate(bits) if flag] + [5]
                fit = []
                for a,b in zip(cut,cut[1:]):
                    fit += [sum(h[a:b])/sum(n[a:b])]*(b-a)
                if fit == sorted(fit):
                    self.assertLessEqual(loss(p), loss(fit)+1e-10)

    def test_missing_scores_extend_nearest_observation_with_lower_tie(self):
        self.assertEqual(cb.pav([0,2,0,2,0],[0,0,0,2,0]),[0,0,0,1,1])

    def test_stable_identity_regret_and_condition_shift(self):
        m, q = cb.law("stable", True)
        counts = [100]*len(q)
        risk = cb.metrics(cb.SCORES, m, q, counts, [10]*len(q))
        self.assertAlmostEqual(risk["regret"], .013325401546698394)
        m2, q2 = cb.law("tail_shift", True)
        self.assertEqual(q,q2)
        self.assertNotEqual(m,m2)
        self.assertEqual(cb.law("concept_shift",True)[1], list(cb.SCORES))

    def test_all_groups_aggregated_exactly(self):
        metrics = cb.metrics([0,1],[.5,.5],[.3,.7],[3,2],[2,1])
        self.assertAlmostEqual(metrics["held_brier"], 3/5)
        self.assertAlmostEqual(metrics["held_log"], (-3*math.log(.01)-2*math.log(.99))/5)
        self.assertAlmostEqual(metrics["regret"],.09)

    def test_split_replay_prefix_and_shared_source(self):
        a=list(cb.observations("stable", 8, 1, "fit"))
        self.assertEqual(a, list(cb.observations("stable", 15, 1, "fit"))[:8])
        self.assertEqual(a,list(cb.observations("concept_shift",8,1,"fit")))
        self.assertNotEqual(a,list(cb.observations("stable",8,1,"test")))
