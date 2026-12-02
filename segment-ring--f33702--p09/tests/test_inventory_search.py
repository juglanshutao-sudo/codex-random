"""Small-board brute force, measured from exported polygons rather than the stock formula."""
import itertools
import math
import random
import unittest
from functools import lru_cache

from ringplan import Board, Ring, InventoryError, allocate


@lru_cache()
def reference_batch(ring, count, kerf):
    if not count:
        return 0
    a,b,c,d = ring.vertices()[0]
    long,short = math.dist(a,b),math.dist(c,d)
    h = math.dist(tuple((x+y)/2 for x,y in zip(a,b)),tuple((x+y)/2 for x,y in zip(c,d)))
    slant = math.dist(a,d)
    gap = kerf*slant/h
    top,bottom = gap,gap+(long-short)/2
    for i in range(count):
        top += (short if i%2 else long)+gap
        bottom += (long if i%2 else short)+gap
    return math.ceil((max(top,bottom)+kerf)*1000)


class Search(unittest.TestCase):
    def test_backtrack_and_small_brute_force(self):
        rings = [Ring(k,"ash",n,r,3,2,0,0) for k,n,r in [('r',6,16),('s',3,19),('u',8,20)]]
        boards = [Board(str(i),"ash",l,30,5,0) for i,l in enumerate([157,144,84])]
        solution,_ = allocate(rings,boards,2)
        for r in rings:
            self.assertEqual(sum(n for i,n in solution[r]),r.n)
        # Each tuple independently tries every possible count of each ring on board zero.
        # The leftover count must go on board one. No order heuristics, pruning, or cache of layouts.
        rng = random.Random(597)
        feasible = 0
        for case in range(40):
            rs = [Ring(str(i),"ash",rng.randint(3,7),rng.randint(12,26),4,3,0,0) for i in range(3)]
            bs = [Board(str(i),"ash",rng.randint(115,208),60,5,0) for i in range(2)]
            def accepts(counts):
                first = sum(reference_batch(r,n,1.7) for r,n in zip(rs,counts))
                other = sum(reference_batch(r,r.n-n,1.7) for r,n in zip(rs,counts))
                return first <= bs[0].length*1000 and other <= bs[1].length*1000
            exists = any(accepts(ns) for ns in itertools.product(*(range(r.n+1) for r in rs)))
            try:
                allocate(rs,bs,1.7)
                actual=True
            except InventoryError:
                actual=False
            self.assertEqual(actual,exists,case)
            feasible += exists
        self.assertGreater(feasible,0)
        self.assertLess(feasible,40)
