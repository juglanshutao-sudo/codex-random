"""V0: compare mono zero crossing against a two-channel local line join."""
from math import cos, pi, sin, sqrt

s = [(sin(2*pi*t/37), 0.75*cos(2*pi*t/53)) for t in range(1000)]
pairs = [(a,b) for a in range(80,141) for b in range(610,751)]

def seam(a,b):
    terms = []
    for ch in (0,1):
        inc = s[b-1][ch]-s[b-2][ch]
        out = s[a+1][ch]-s[a][ch]
        jump = s[a][ch]-s[b-1][ch]
        terms += [(jump-(inc+out)/2)**2,(out-inc)**2]
    return sqrt(sum(terms)/4)

zero = min(pairs,key=lambda ab: abs(s[ab[0]][0])+abs(s[ab[1]-1][0]))
best = min(pairs,key=lambda ab: seam(*ab))
print('left-channel nearest-zero',zero,seam(*zero))
print('both-channel seam and slope',best,seam(*best))
assert seam(*best) < 0.2*seam(*zero)
