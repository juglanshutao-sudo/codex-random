"""Exact Routh fallback for ambiguous roots of the represented characteristic polynomial."""
from fractions import Fraction
from math import comb


def trim(p):
    """Ascending coefficients without trailing zeros."""
    while p and not p[-1]:
        p.pop()
    return p


def remainder(a, b):
    a = list(a)
    while len(a) >= len(b):
        k = len(a)-len(b)
        scale = a[-1]/b[-1]
        for i,v in enumerate(b):
            a[i+k] -= scale*v
        trim(a)
    return a


def variations(signs):
    nonzero = [x>0 for x in signs if x]
    return sum(a!=b for a,b in zip(nonzero,nonzero[1:]))


def has_axis_root(c):
    """Exact DC test; Sturm counts distinct positive common roots of E(q), O(q)."""
    if not c[-1]:
        return True
    ascending = list(reversed(c))
    even = trim([v*(-1)**i for i,v in enumerate(ascending[::2])])
    odd = trim([v*(-1)**i for i,v in enumerate(ascending[1::2])])
    a,b = even,odd
    while b:
        a,b = b,remainder(a,b)
    if len(a)<2:
        return False
    sequence = [a,[i*a[i] for i in range(1,len(a))]]
    while True:
        rest = remainder(sequence[-2],sequence[-1])
        if not rest:
            break
        sequence.append([-v for v in rest])
    # At zero use the right-hand sign, also when a Sturm term vanishes at zero.
    at_zero = [next(v for v in p if v) for p in sequence]
    at_infinity = [p[-1] for p in sequence]
    return variations(at_zero)>variations(at_infinity)


def routh(c):
    """Return RHP root count or None for a singular Routh pivot."""
    width = (len(c)+1)//2
    even = list(c[::2])
    odd = list(c[1::2]) + [Fraction(0)]*(width-len(c[1::2]))
    column = [even[0],odd[0]]
    for _ in range(len(c)-2):
        if not odd[0]:
            return None
        row = [even[j+1] - even[0]*odd[j+1]/odd[0] for j in range(width-1)] + [Fraction(0)]
        column.append(row[0])
        even,odd = odd,row
    return variations(column) if all(column) else None


def translate(c, offset):
    """Descending coefficients of p(s+offset)."""
    ascending = list(reversed(c))
    return [sum(ascending[k]*comb(k,j)*offset**(k-j) for k in range(j,len(c)))
            for j in reversed(range(len(c)))]


def exact_fallback(poly):
    """Return (count, state); exact operations concern the stored binary coefficients."""
    c = [Fraction(float(x)) for x in poly]
    count = routh(c)
    if count is not None:
        return count,"counted"
    if has_axis_root(c):
        return None,"axis_boundary"
    # On a singular table symmetric non-axis roots can still be far from the
    # boundary. Equal counts either side certify the count on the original axis.
    for power in (12,30,60):
        delta = Fraction(1,10**power)
        left = routh(translate(c,-delta))
        right = routh(translate(c,delta))
        if left is not None and left==right:
            return left,"counted"
    return None,"unknown"
