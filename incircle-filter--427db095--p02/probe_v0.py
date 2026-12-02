"""Small falsifiable V0 probe. Only standard library, Python 3.9+."""
import itertools
import json
import math
from fractions import Fraction


def baseline(points):
    a, b, c = [(x-points[3][0], y-points[3][1]) for x, y in points[:3]]
    terms = [(x*x+y*y) * (u*v2-v*u2)
             for (x, y), (u, v), (u2, v2) in ((a,b,c), (b,c,a), (c,a,b))]
    return terms[0]+terms[1]+terms[2]


def truth(points):
    rows = []
    for xy in points:
        x, y = map(Fraction, xy)
        rows.append([x, y, x*x+y*y, 1])
    det = Fraction()
    for p in itertools.permutations(range(4)):
        inversions = sum(i>j for i, j in itertools.combinations(p, 2))
        det += (-1)**inversions * math.prod(row[k] for row, k in zip(rows, p))
    return (det>0)-(det<0)


def main():
    ring = [(5.,0.),(3.,4.),(0.,5.),(-3.,4.),(-5.,0.),(-3.,-4.),(0.,-5.),(3.,-4.)]
    for locs in itertools.permutations(ring, 4):
        x, y = locs[3]
        if x == 0:
            continue
        for direction in [-math.inf, math.inf]:
            pts = [*locs[:3], (math.nextafter(x, direction), y)]
            raw = baseline(pts)
            correct = truth(pts)
            if raw == 0 and correct:
                print(json.dumps(dict(points_hex=[[v.hex() for v in row] for row in pts],
                                      rounded_determinant=raw, exact_sign=correct,
                                      unperturbed_query=locs[3]), indent=2))
                return
    raise SystemExit("No false zero found in search family")


if __name__ == "__main__":
    main()
