"""First falsification probe, Python standard library only."""
import csv
import sys
from fractions import Fraction
from statistics import mean, median

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["scenario", "lab", "value", "mean_in", "mean_out", "median_in", "median_out", "external"])
for case, values in {"single": [0, 0, 0, 0, Fraction(12, 5)], "common": [3]*5}.items():
    for i, value in enumerate(values):
        other = values[:i] + values[i + 1:]
        z_in, z_out = value - mean(map(Fraction, values)), value - mean(map(Fraction, other))
        assert z_out == len(values) * z_in / (len(values) - 1)
        writer.writerow([case, i + 1, value, z_in, z_out, value - median(values), value - median(other), value])
