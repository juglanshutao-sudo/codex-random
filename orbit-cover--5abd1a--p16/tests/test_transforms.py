"""Regression against the order-four and order-five polyomino census."""
import unittest
from engine import orientations


def translated(shape):
    x0 = min(x for x,_ in shape)
    y0 = min(y for _,y in shape)
    return frozenset((x-x0,y-y0) for x,y in shape)


class ShapeCensus(unittest.TestCase):
    def test_free_and_one_sided_census(self):
        shapes = {frozenset({(0,0)})}
        for n in range(2,6):
            expanded = set()
            for shape in shapes:
                for x,y in shape:
                    for dx,dy in ((1,0),(0,1),(-1,0),(0,-1)):
                        p = (x+dx,y+dy)
                        if p not in shape:
                            expanded.add(translated(shape | {p}))
            shapes = expanded
            if n >= 4:
                one_sided = {orientations(s,False) for s in shapes}
                free = {orientations(s,True) for s in shapes}
                self.assertEqual((len(shapes),len(one_sided),len(free)),
                                 {4:(19,7,5),5:(63,18,12)}[n])
