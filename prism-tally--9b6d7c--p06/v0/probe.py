"""Independent notebook-sized probes. Run from the project root."""
import csv
import math
from pathlib import Path

with Path("examples/alabama_counts.csv").open() as stream:
    counts = list(csv.DictReader(stream))
basal_sum = sum(int(r["tally"]) * int(r["baf_ft2_ac"]) for r in counts)
print("ACES 15.2 plot tallies:", ", ".join(r["tally"] for r in counts))
print(f"Published stand: {basal_sum} / {len(counts)} = {basal_sum / len(counts):g} ft²/ac")
print(f"Append one surveyed empty point: {basal_sum} / 9 = {basal_sum / 9:g} ft²/ac")
assert basal_sum == 720 and len(counts) == 8

# Independent area-of-inclusion derivation: area in acres = stem BA / BAF.
stem = math.pi * (10 / 24) ** 2
radius = math.sqrt(stem / 10 * 43560 / math.pi)
assert math.isclose(radius, 27.5)
print(f"Clemson Fig. 4 example: 10 in, BAF 10 -> {radius:g} ft; 28 ft outside")
horizontal = 34.375 * math.cos(math.atan(0.75))
assert math.isclose(horizontal, radius)
print(f"Slope test: 34.375 ft at 75% -> {horizontal:g} horizontal ft (touching)")
for diameter, expected in [(11.5, 2.773), (5.2, 13.562)]:
    tpa = (10 / (math.pi * (diameter / 24) ** 2)) / 5
    print(f"USFS example: {diameter:g} in / 5 points -> {tpa:.5f} trees/ac; printed {expected}")
    assert abs(tpa - expected) < 0.002
