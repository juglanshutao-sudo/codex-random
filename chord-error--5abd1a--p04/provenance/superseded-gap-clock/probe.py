"""V0 hand-check: five uneven times, one contaminated observation."""
from statistics import median

samples = [(0, 3), (1, 5), (5, 113), (9, 21), (20, 43)]
slopes = [(v-y)/(u-x) for i, (x, y) in enumerate(samples)
          for u, v in samples[i+1:]]
rate = median(slopes)
intercept = median(y-rate*x for x, y in samples)
assert (intercept, rate) == (3, 2)
print(f"{len(slopes)} pairs, {slopes.count(2)} clean slopes, "
      f"predicted offset at 30 s: {intercept + rate*30:g} us")
