"""Uniform input: solve equal absolute bias on each fixed-boundary-cell interval."""
from decimal import Decimal, ROUND_FLOOR, localcontext
from bisect import bisect_right

D = Decimal
HALF = D("0.5")


def floor(x):
    return int(x.to_integral_value(rounding=ROUND_FLOOR))


def make_piece(h, radius, left, right):
    # At an open-segment midpoint the first and last occupied bins are fixed.
    mid = (left+right)/2
    lo = floor(-radius/h-mid+HALF)
    hi = floor(radius/h-mid+HALF)
    p_full = h/(2*radius)
    # J denotes cell index relative to lo. Only the two extreme probabilities
    # vary with phase, with derivatives +p_full at J=0 and -p_full at J=K.
    k = hi-lo
    if k:
        p_last = (radius-(hi+mid-HALF)*h)/(2*radius)
        j1 = p_full*k*(k-1)/2 + k*p_last
        j2 = p_full*k*(k-1)*(2*k-1)/6 + k*k*p_last
    else:
        j1 = j2 = D(0)
    dj = -k*p_full
    a = -(h*dj)**2
    b = h*h*(k*dj-2*j1*dj)
    c = h*h*(j2-j1*j1)-1-h*h/24
    return (mid, a, b, c)


def roots_of_piece(piece, left, right):
    mid, a, b, c = piece
    if not a:  # Single occupied bin gives variance 0 throughout this piece.
        return []
    disc = b*b-4*a*c
    if disc < 0:
        return []
    sd = disc.sqrt()
    return [x for sign in (-1, 1) if left <= (x := mid+(-b+sign*sd)/(2*a)) <= right]


def solve_uniform(h):
    """Boundaries and winning phase regions; h uses the exact binary64 CLI input."""
    with localcontext() as ctx:
        ctx.prec = 70
        step = D.from_float(float(h))
        radius = D(3).sqrt()
        cuts = {D(0), D(1)}
        for edge in (-radius, radius):
            t = edge/step + HALF
            cuts.add(t-floor(t))
        cuts = sorted(cuts)
        pieces = [make_piece(step, radius, l, r) for l, r in zip(cuts, cuts[1:])]

        def score(phase):
            i = min(bisect_right(cuts, phase)-1, len(pieces)-1)
            mid, a, b, c = pieces[i]
            z = phase-mid
            return (a*z+b)*z+c

        roots = sorted({x % 1 for p, l, r in zip(pieces, cuts, cuts[1:])
                        for x in roots_of_piece(p,l,r)})
        # Two formulas agree at a shared branch endpoint to working precision.
        eps = D("1e-52")
        unique = []
        for root in roots:
            if min(root, 1-root) < eps:
                root = D(0)
            if not any(abs(root-q) < eps for q in unique):
                unique.append(root)
        unique.sort()
        edges = sorted({D(0), *unique, D(1)})
        regions = []
        for l,r in zip(edges, edges[1:]):
            value = score((l+r)/2)
            regions.append(dict(left=float(l), right=float(r),
                                winner="corrected" if value>0 else "raw",
                                phase_fraction=float(r-l)))
        boundaries = []
        for q in unique:
            index = edges.index(q)
            before = regions[(index-1) % len(regions)]["winner"]
            after = regions[index]["winner"]
            boundaries.append(dict(phase=float(q), before=before, after=after,
                                   type="crossing" if before!=after else "touch",
                                   score_at_exported_phase=float(score(D.from_float(float(q))))))
        return boundaries, regions
