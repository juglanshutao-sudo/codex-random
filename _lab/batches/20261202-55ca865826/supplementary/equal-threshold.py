"""Five-lab Gaussian control for the P02 preregistered fixed-scale simulation."""
from math import sqrt
from statistics import NormalDist

cdf = NormalDist().cdf
n, shift, threshold = 5, 2.5, 2
for name, multiplier, cutoff in [
    ("pooled mean", 1, threshold),
    ("leave one out", n / (n - 1), threshold),
    ("leave one out, same false-alarm level", n / (n - 1), threshold * n / (n - 1)),
]:
    sigma = multiplier * sqrt((n - 1) / n)
    mu = multiplier * shift * (n - 1) / n
    false_alarm = 2 * cdf(-cutoff / sigma)
    miss = cdf((cutoff - mu) / sigma) - cdf((-cutoff - mu) / sigma)
    print(f"{name:40} cutoff={cutoff:.1f}  false alarm={false_alarm:.6f}  miss={miss:.6f}")
