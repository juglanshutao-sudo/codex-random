"""Independent operation check at the dangerous half-open ray endpoints."""
from fractions import Fraction

diamond = [(0, 2), (2, 0), (4, 2), (2, 4)]
expected = ["..#..", ".#o#.", "#ooo#", ".#o#.", "..#.."]


def classify(x, y):
    cuts = []
    for (a, b), (c, d) in zip(diamond, diamond[1:] + diamond[:1]):
        if (x-a)*(d-b) == (y-b)*(c-a) and min(a,c)<=x<=max(a,c) and min(b,d)<=y<=max(b,d):
            return "#"
        if min(b, d) <= y < max(b, d):
            cuts.append(Fraction(a) + Fraction((y-b)*(c-a), d-b))
    return "o" if sum(t > x for t in cuts) % 2 else "."


rows = ["".join(classify(x,y) for x in range(5)) for y in range(4,-1,-1)]
print(*rows, sep="\n")
assert rows == expected
print("25/25 diamond point assignments agree with hand rows.")
