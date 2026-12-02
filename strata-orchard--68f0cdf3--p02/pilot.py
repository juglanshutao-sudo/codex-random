"""Reproduce the V0 feasibility probe with its own master key."""
from statistics import mean, variance

from orchard import components, design, model, stream_seed, theoretical_ratio

print("V0 pilot. d=2 n=4, 128 repeats, master=7129 (separate from main experiment)")
for share in (0, 1):
    variances = {}
    for method in ("iid", "lhs"):
        estimates = []
        for rep in range(128):
            points = design(method, 2, 4, stream_seed(7129, 2, 4, rep, method))
            estimates.append(mean(model(components(x), share) for x in points))
        variances[method] = variance(estimates)
    print(share, variances, "ratio", variances["lhs"]/variances["iid"],
          "theory", theoretical_ratio(4, share))
