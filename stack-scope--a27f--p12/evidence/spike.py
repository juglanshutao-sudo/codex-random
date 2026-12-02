"""V0: signed endpoints vs Cartesian enumeration and a bounded sampling oracle."""
from fractions import Fraction as F
from itertools import product
from random import Random
from statistics import mean, variance

# Three dimensional terms in millimetres, one with a signed 2:1 ratio.
terms = [(F("1"), F("9.98"), F("10.06")),
         (F("-2"), F("4.97"), F("5.00")),
         (F("0.5"), F("0.08"), F("0.16"))]
def stack(xs):
    return sum(c * x for (c, _, _), x in zip(terms, xs))

corners = [stack(x) for x in product(*[(a,b) for _,a,b in terms])]
low = [a if c >= 0 else b for c,a,b in terms]
high = [b if c >= 0 else a for c,a,b in terms]
assert (stack(low), stack(high)) == (min(corners), max(corners)) == (F(".02"), F(".2"))
mu = sum(c*(a+b)/2 for c,a,b in terms)
var = sum((c*(b-a))**2/12 for c,a,b in terms)
rng = Random(941)
draws = [sum(float(c)*rng.uniform(float(a),float(b)) for c,a,b in terms) for _ in range(32000)]
print(f'corners={len(corners)} low={stack(low)} high={stack(high)} mean={mu} variance={var}')
print(f'n=32000 seed=941 sample_mean={mean(draws):.8f} sample_variance={variance(draws):.8f}')
assert abs(mean(draws)-float(mu)) < 5*(float(var)/len(draws))**.5
assert abs(variance(draws)/float(var)-1) < .04
