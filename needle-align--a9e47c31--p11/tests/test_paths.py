"""Exhaust all legal path sequences on tiny documents to check both recurrences."""
import math
import random
import unittest
from cli import fixed_model
from needle import align


class Paths(unittest.TestCase):
    def test_brute_force_scores_and_edge_probabilities(self):
        rng = random.Random(3411)
        model = fixed_model()
        steps=[(1,1),(2,1),(1,2),(2,2),(1,0),(0,1)]
        for _ in range(30):
            s=["x"*rng.randrange(1,10) for _ in range(rng.randrange(4))]
            t=["y"*rng.randrange(1,10) for _ in range(rng.randrange(4))]
            paths = []
            def paths_from(i,j,score,path):
                if (i,j) == (len(s),len(t)):
                    paths.append((score,path))
                    return
                for a,b in steps:
                    if i+a<=len(s) and j+b<=len(t):
                        cost=-math.log(model["priors"][f"{a}:{b}"])
                        if a and b:
                            rate=sum(map(len,t[j:j+b]))/sum(map(len,s[i:i+a]))
                            cost+=(math.log(rate/model["ratio"])/model["sigma"])**2/2
                        paths_from(i+a,j+b,score+cost,path+[(i,i+a,j,j+b)])
            paths_from(0,0,0,[])
            paths.sort(key=lambda p:p[0])
            actual=align(s,t,model)
            self.assertAlmostEqual(actual["cost"],paths[0][0])
            if len(paths)>1:
                self.assertAlmostEqual(actual["alternative"]["cost"],paths[1][0])
            else:
                self.assertIsNone(actual["alternative"])
            partition=sum(math.exp(-p[0]) for p in paths)
            for edge in actual["links"]:
                mass=sum(math.exp(-v) for v,path in paths if tuple(edge["span"]) in path)
                self.assertAlmostEqual(edge["posterior"],mass/partition)
