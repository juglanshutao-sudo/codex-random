"""V0: compare an interval model to a discrete circular-layer construction."""
import csv
import itertools
import math
import sys

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["case", "core_mm", "layers", "pitch_um", "pack_mm", "sum_m", "lo_m", "hi_m", "covered"])
for i, (core, count, pitch) in enumerate(itertools.product([50.8, 76.2], [0, 1, 35, 280], [119., 150.])):
    thickness = pitch / 1000
    diameter = core + 2 * count * thickness
    measured = sum(math.pi * (core + (2*j+1)*thickness) for j in range(count)) / 1000
    # Independent +/- 0.5 mm diameter and +/- 4 um effective thickness assumptions.
    lo = max(0, math.pi * ((diameter-.5)**2-(core+.5)**2) / (4*(pitch+4)))
    hi = math.pi * ((diameter+.5)**2-(core-.5)**2) / (4*(pitch-4))
    assert lo <= measured <= hi
    writer.writerow([i+1, core, count, pitch, round(diameter,5), round(measured,6), round(lo,6), round(hi,6), True])
