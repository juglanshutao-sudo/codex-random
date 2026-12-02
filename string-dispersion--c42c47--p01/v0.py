"""Print all-mode matrix vs. independent symbol discrepancies."""
import csv
import sys
import numpy as np
from string_modes import make_mesh, solve, symbol_ratio


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["elements", "consistent_weight", "max_relative_frequency_discrepancy", "max_scaled_residual"])
    for n in (8, 17, 32):
        for a in (0., .5, 1.):
            s = solve(make_mesh(n), 1., a)
            ref = s.exact * symbol_ratio(np.pi * s.mode / n, a)
            diff = np.max(np.abs(s.fe / ref - 1))
            out.writerow([n, a, diff, s.residual.max()])
            if diff >= 1e-11:
                raise SystemExit("all-mode symbol threshold failed")


if __name__ == "__main__":
    main()
