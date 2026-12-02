"""V0: independent midpoint integration of a one-dimensional visibility window."""
import csv
import sys

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["kind", "diameter", "width", "observed_band", "exact_band", "pass"])
for kind, widths in [("slab", [1, 3, 8]), ("pair", [1, 2, 5, 14])]:
    for diameter in [2, 6, 12]:
        for width in widths:
            count = 0
            for i in range(40000):
                center = -20 + (i + 0.5) * 0.001
                low, high = center - diameter / 2, center + diameter / 2
                if kind == "slab":
                    visible = low <= width / 2 and high >= -width / 2
                else:
                    visible = low <= 0 <= high and not low <= width <= high
                count += visible
            expected = diameter + width if kind == "slab" else min(diameter, width)
            observed = count * 0.001
            writer.writerow([kind, diameter, width, observed, expected, observed == expected])
            assert abs(observed - expected) < 0.0011
