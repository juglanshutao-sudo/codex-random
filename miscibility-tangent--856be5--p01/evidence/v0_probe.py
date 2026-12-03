"""Independent critical-region probe: enumerate symmetric pairs at bulk x=0.5."""
import csv
import sys
from math import log, log1p
from scipy.optimize import brentq

def energy(x, chi):
    if x == 0 or x == 1:
        return 0.0
    return x * log(x) + (1 - x) * log1p(-x) + chi * x * (1 - x)

w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(["chi", "nodes", "continuous_left", "best_grid_left", "gain_at_center"])
for chi in (2.0001, 2.01, 2.1):
    spin = (1 - (1 - 2 / chi)**0.5) / 2
    root = brentq(lambda x: log(x) - log1p(-x) + chi * (1 - 2 * x), 1e-12, spin)
    for nodes in (9, 51, 201, 801):
        best = min((i / (nodes - 1) for i in range((nodes + 1) // 2)),
                   key=lambda x: energy(x, chi))
        w.writerow([chi, nodes, root, best, energy(0.5, chi) - energy(best, chi)])
