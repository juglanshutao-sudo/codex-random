"""Exact equilibrium for a small-deflection string over rigid nodal obstacles."""
import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import accumulate
import json
from pathlib import Path
import sys


@dataclass(frozen=True)
class Case:
    ends: tuple
    k: tuple
    p: tuple
    h: tuple

    @classmethod
    def parse(cls, data):
        fields = {"ends", "k", "p", "h"}
        if not isinstance(data, dict) or set(data) != fields:
            raise ValueError("expected exactly ends, k, p, h")
        def values(key):
            seq = data[key]
            if not isinstance(seq, list) or any(type(v) not in (int, str) for v in seq):
                raise ValueError(f"{key}: use a list of integers or rational strings")
            try:
                return tuple(Q(v) for v in seq)
            except (ValueError, ZeroDivisionError) as exc:
                raise ValueError(f"{key}: invalid rational value") from exc
        case = cls(*(values(key) for key in ("ends", "k", "p", "h")))
        if len(case.ends) != 2 or len(case.k) < 2:
            raise ValueError("provide two ends and at least two segments")
        if len(case.p) != len(case.k)-1 or len(case.h) != len(case.p):
            raise ValueError("p and h must have one entry per interior node")
        if min(case.k) <= 0 or min(case.p) < 0:
            raise ValueError("stiffness must be positive and downward loads nonnegative")
        return case


def free_profile(c):
    # Free equilibrium gives t[j] = t[0] + cumulative downward load.
    x = list(accumulate((1/k for k in c.k), initial=Q(0)))
    cumulative = list(accumulate(c.p, initial=Q(0)))
    t0 = (c.ends[1]-c.ends[0] - sum(q/k for q,k in zip(cumulative,c.k))) / x[-1]
    u = list(accumulate(((t0+q)/k for q,k in zip(cumulative,c.k)), initial=c.ends[0]))
    return x, u


def envelope(x, heights):
    """Linear-time upper hull with strictly descending segment slopes."""
    knots = []
    for j in range(len(x)):
        while len(knots) >= 2:
            a, b = knots[-2:]
            if (heights[b]-heights[a])*(x[j]-x[b]) > (heights[j]-heights[b])*(x[b]-x[a]):
                break
            knots.pop()
        knots.append(j)
    z = [heights[0]]
    for a, b in zip(knots, knots[1:]):
        slope = (heights[b]-heights[a])/(x[b]-x[a])
        z.extend(heights[a]+slope*(x[j]-x[a]) for j in range(a+1,b+1))
    return knots, z


def diagnostics(c, u):
    t = [k*(b-a) for k,a,b in zip(c.k,u,u[1:])]
    reaction = [a-b+p for a,b,p in zip(t,t[1:],c.p)]
    gap = [v-h for v,h in zip(u[1:-1],c.h)]
    penetration = max(Q(0), -min(gap))
    tension_violation = max(Q(0), -min(reaction))
    comp = max(abs(g*r) for g,r in zip(gap,reaction))
    energy = sum(k*(b-a)**2/2 for k,a,b in zip(c.k,u,u[1:])) + sum(v*p for v,p in zip(u[1:],c.p))
    states = []
    for g, r in zip(gap, reaction):
        if g < 0 or r < 0 or g*r != 0:
            states.append("invalid")
        elif g > 0:
            states.append("clear")
        elif r > 0:
            states.append("bearing")
        else:
            states.append("touch")
    return dict(u=u, segment_force=t, r=reaction, gap=gap, state=states, energy=energy,
                penetration=penetration, negative_reaction=tension_violation,
                max_gap_times_reaction=comp, kkt=(penetration==tension_violation==comp==0))


def solve(c):
    x, free = free_profile(c)
    obstacles = [Q(0), *(h-f for h,f in zip(c.h,free[1:])), Q(0)]
    knots, lift = envelope(x, obstacles)
    actual = [f+v for f,v in zip(free,lift)]
    clip = [c.ends[0], *(max(f,h) for f,h in zip(free[1:],c.h)), c.ends[1]]
    return dict(compliance_x=x, free=free, hull_nodes=knots, hull_lift=lift,
                envelope=diagnostics(c,actual), clip=diagnostics(c,clip))


def exact_linear(matrix, rhs):
    """Dense Gaussian elimination; principal submatrices are positive definite."""
    n = len(rhs)
    aug = [list(row)+[v] for row,v in zip(matrix,rhs)]
    for i in range(n):
        for j in range(i+1,n):
            factor = aug[j][i]/aug[i][i]
            for k in range(i,n+1):
                aug[j][k] -= factor*aug[i][k]
    result = [Q(0)]*n
    for i in reversed(range(n)):
        result[i] = (aug[i][-1]-sum(aug[i][j]*result[j] for j in range(i+1,n)))/aug[i][i]
    return result


def enumerate_sets(c):
    """Solve each proposed contact set in ORIGINAL coordinates, checking Au+b."""
    n = len(c.p)
    if n > 8:
        raise ValueError("exhaustive enumeration is limited to eight interior nodes")
    A = [[Q(0)]*n for _ in range(n)]
    b = list(c.p)
    b[0] -= c.k[0]*c.ends[0]
    b[-1] -= c.k[-1]*c.ends[1]
    for i in range(n):
        A[i][i] = c.k[i]+c.k[i+1]
        if i+1 < n:
            A[i][i+1] = A[i+1][i] = -c.k[i+1]
    answers = []
    for mask in range(1 << n):
        fixed = [i for i in range(n) if mask & (1 << i)]
        free = [i for i in range(n) if i not in fixed]
        u = list(c.h)
        rhs = [-b[i]-sum(A[i][j]*u[j] for j in fixed) for i in free]
        sub = [[A[i][j] for j in free] for i in free]
        for i, value in zip(free, exact_linear(sub,rhs)):
            u[i] = value
        r = [sum(a*v for a,v in zip(row,u))+load for row,load in zip(A,b)]
        if any(u[i] < c.h[i] for i in free) or any(r[i]<0 for i in fixed) or any(r[i]!=0 for i in free):
            continue
        answers.append((mask,u,r))
    if not answers or any(a[1:] != answers[0][1:] for a in answers):
        raise ArithmeticError("enumeration failed to certify a unique displacement")
    _, u, r = answers[0]
    return dict(u=[c.ends[0],*u,c.ends[1]],r=r,certifying_masks=[a[0] for a in answers])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="JSON with ends, k, p, h")
    parser.add_argument("--oracle",action="store_true",help="also enumerate all contact subsets (up to 8 inner nodes)")
    args = parser.parse_args()
    try:
        c = Case.parse(json.loads(args.input.read_text(encoding="utf-8")))
        result = solve(c)
        if args.oracle:
            result["oracle"] = enumerate_sets(c)
        print(json.dumps(result,default=str,indent=2))
    except (OSError, ValueError, ArithmeticError) as exc:
        parser.exit(2,f"input/solver error: {exc}\n")


if __name__ == "__main__":
    main()
