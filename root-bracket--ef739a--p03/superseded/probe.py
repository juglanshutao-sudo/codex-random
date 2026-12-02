"""V0 feasibility probe on two fixed functions, eight new evaluations each."""
import math

def trial(f, projected):
    lo, hi = 0., 1.
    for step in range(1, 9):
        mid = (lo + hi) / 2
        if projected:
            sec = lo + (hi-lo) * abs(f(lo)) / (abs(f(lo)) + abs(f(hi)))
            shift = min(abs(mid-sec), .2*(hi-lo)**2)
            trial_point = sec + math.copysign(shift, mid-sec)
            cap = 2.**(1-step)
            x = max(hi-cap, min(lo+cap, trial_point))
        else:
            x = mid
        if f(x) == 0:
            return 0., 0.
        if f(x) < 0:
            lo = x
        else:
            hi = x
    return hi-lo, min(abs(f(lo)), abs(f(hi)))

root = .37251
for name, f in [('smooth', lambda x: math.expm1(4*(x-root))),
                ('flat', lambda x: (x-root)**7)]:
    for projected in (False, True):
        print(name, 'projected' if projected else 'bisection', *trial(f, projected))
