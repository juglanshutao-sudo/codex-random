"""Risk probe: global t versus the quotient inside a residue class."""
from fractions import Fraction as F


def closed(t):
    # D=3; at 0<=y<=2t/3, x ranges from 3y/2 through 3t-3y.
    return sum(3*t - 3*y - (3*y + 1)//2 + 1 for y in range(2*t//3 + 1))


if __name__ == "__main__":
    for r in range(3):
        u, v, w = [closed(r+3*i) for i in range(3)]
        a = F(w-2*v+u,18)
        b = F(v-u,3)-a*(2*r+3)
        c = u-a*r*r-b*r
        held = [closed(r+3*i) for i in (3,4)]
        expected = [a*t*t+b*t+c for t in (r+9,r+12)]
        assert (a,b,c)==(1,2,1) and held==expected
        print(f"r={r}  fit={u,v,w}  global(t)={a},{b},{c}  holdout={held}")
