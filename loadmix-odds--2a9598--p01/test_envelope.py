"""Independent polygon-clipping oracle for the box-sum formula."""
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import unittest

from envelope import envelope
from loadmix import WITNESS, case_file


def negative_area(old, new, u, v):
    # Parameterize the rectangle by a unit square; this also admits fixed load shares.
    def delta(point):
        x,y = point
        a = u[0]*(1-x) + u[1]*x
        b = v[0]*(1-y) + v[1]*y
        return (1-b)*new[0] + b*new[1] - (1-a)*old[0] - a*old[1]

    square = [(F(0),F(0)),(F(1),F(0)),(F(1),F(1)),(F(0),F(1))]
    clipped = []
    if all(delta(p)==0 for p in square):
        return F(0)
    for p,q in zip(square,square[1:]+square[:1]):
        dp,dq = delta(p),delta(q)
        if dp <= 0:
            clipped.append(p)
        if dp*dq < 0:
            weight = dp/(dp-dq)
            clipped.append(tuple(a*(1-weight)+b*weight for a,b in zip(p,q)))
    return abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(clipped,clipped[1:]+clipped[:1])))/2


class MixEnvelope(unittest.TestCase):
    def test_independent_polygon_and_extrema(self):
        base = case_file(WITNESS)
        windows = [(F(0),F(1)), (F(1,3),F(2,3)), (F(3,4),F(3,4))]
        for risks,theta,u,v in product([(F(1,10),F(4,5)),(F(3,4),F(1,7)),(F(1,5),F(1,5))],
                                       [F(1,3),F(1),F(5)],windows,windows):
            c = replace(base,light=risks[0],heavy=risks[1],odds_ratio=theta)
            new = tuple(1/(1+(1/p-1)/theta) for p in risks)
            result = envelope(c,u,v)
            law = result["direction_share"]
            self.assertEqual(law["lower"],negative_area(risks,new,u,v))
            self.assertEqual(law["higher"],negative_area(new,risks,v,u))
            self.assertEqual(sum(law.values()),1)
            self.assertEqual(result["opposite_to_conditional_share"],
                             None if theta==1 else law["lower" if theta>1 else "higher"])
            def diff(old_mix,new_mix):
                return ((1-new_mix)*new[0]+new_mix*new[1]
                        -(1-old_mix)*risks[0]-old_mix*risks[1])
            corners = [diff(a,b) for a,b in product(u,v)]
            for label,bound in [("minimum",min(corners)),("maximum",max(corners))]:
                witness = result[label]
                self.assertEqual(witness["crude_difference"],bound)
                self.assertEqual(diff(witness["old_mix"],witness["new_mix"]),bound)

    def test_input(self):
        c = case_file(WITNESS)
        for u in [(-1,0),(1,0),(0,2)]:
            with self.assertRaises(ValueError):
                envelope(c,u,(0,1))


if __name__ == "__main__":
    unittest.main()
