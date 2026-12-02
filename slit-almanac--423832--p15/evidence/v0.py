"""Minimal experiment with a moving one-pixel slit and an irregular clock."""
import bisect
import math
times = [0, .125, 1]
levels = [0, .8, 1]
def sample(clock):
    left = min(len(times)-2, max(0, bisect.bisect_right(times,clock)-1))
    a = (clock-times[left])/(times[left+1]-times[left])
    return (1-a)*levels[left]+a*levels[left+1]
t = .25
got = sample(t)
expected = .8 + (.25-.125)/(.875)*.2
by_index = .4
print(f'Sample at {t} s: clock {got:.9f}, index {by_index:.9f}, analytic {expected:.9f}.')
assert math.isclose(got, expected) and abs(by_index - got) > .4
