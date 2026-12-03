"""按解析直线与手算图框，核对实际 SVG 的标记、框、编号和排列。"""
from fractions import Fraction
from itertools import permutations
import json
import unittest
from test_svg import export


def two_lines(axis, stations, scale=1):
    scale = Fraction(scale)
    def pt(v):
        return [str(v*scale),0] if axis=="x" else [0,str(v*scale)]
    return dict(unit="u", segments=[[pt(i) for i in range(a,a+4)] for a in (0,3)],
                stations=[str(v*scale) for v in stations],tolerance=str(scale/100))


def inspect_order(axis,order,scale=1):
    return export(two_lines(axis,order,scale),budget=2)


def expect_line(axis,order):
    # With only two leaves, the witness for interior mileage is the segment start.
    start,join,end = ([[35,60],[345,60],[655,60]] if axis=="x" else
                      [[35,60],[35,265],[35,470]])
    points = {0:start,1:start,3:join,4:join,6:end}
    anchors = [points[v] for v in order if v in points]
    statuses = [("out_of_range" if v not in points else "coarse" if v in (1,4) else "certified") for v in order]
    size = [310,0] if axis=="x" else [0,205]
    boxes = [points[v]+size for v in order if v in (1,4)]
    numbered = [[points[v][0]+5,points[v][1]-6,i] for i,v in enumerate(order,1) if v in points]
    return dict(marks=anchors,boxes=boxes,numbered=numbered,status=statuses)


class Orders(unittest.TestCase):
    def test_permutations_on_one_axis(self):
        orders = [*permutations([3,4,6]),(4,3,6,0,4),(6,4,0,3,4),
                  (1,4,1,4,-1,6),(4,4,4),(7,4,7,0,7)]
        for axis in ["x","y"]:
            for order in orders:
                with self.subTest(axis=axis,order=order):
                    drawn = inspect_order(axis,order,Fraction(1,10**28) if axis=="y" else 1)
                    for name,values in expect_line(axis,order).items():
                        self.assertEqual(drawn[name],values,name)

    def test_rectangles_with_both_extents_and_uncertain_tail(self):
        # Diagonal displacement is (3,4), length 5, followed by a curved leaf
        # of chord 3 and polygon > 10. Budget 2 keeps its possible terminal range.
        segments = [[[0,0],[1,"4/3"],[2,"8/3"],[3,4]],
                    [[3,4],[4,8],[5,0],[6,4]]]
        first,end = [35,60],[188.75,265]
        box1 = [35,60,153.75,205]
        box2 = [188.75,60,153.75,410]
        lookup = {0:("certified",first,None),1:("coarse",first,box1),
                  5:("certified",end,None),6:("coarse",end,box2),
                  12:("existence_unresolved",end,box2),50:("out_of_range",None,None)}
        for order in [(12,5,50,1,0,12,6),(1,5,6,12,0,5,1),(50,12,12,0),(5,6,50,12)]:
            data = dict(unit="u",segments=segments,stations=list(order),tolerance="1/100")
            with self.subTest(order=order):
                drawn = export(data,budget=2)
                expected = [lookup[v] for v in order]
                self.assertEqual(drawn["status"],[s for s,_,_ in expected])
                self.assertEqual(drawn["marks"],[p for _,p,_ in expected if p])
                self.assertEqual(drawn["boxes"],[b for _,_,b in expected if b])
                self.assertEqual(drawn["numbered"],[[p[0]+5,p[1]-6,i] for i,(_,p,_) in enumerate(expected,1) if p])
                self.assertEqual(drawn["coords"][:2],first)
                self.assertEqual(drawn["coords"][-2:],[342.5,265])


if __name__=="__main__":
    observed = inspect_order("x",[4,3,6,0,4])
    print(json.dumps(observed,indent=2))
