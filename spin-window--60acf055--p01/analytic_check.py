"""Independently check saved finite-ring results; no transition-matrix code imports."""
import argparse
import csv
import gzip
import json
import math
import sys
from itertools import product, groupby
from pathlib import Path

KEYS = ("length", "beta_j", "initial", "kernel")
TOLERANCE = 1e-10


def fields(row):
    return int(row["length"]), float(row["beta_j"]), row["initial"], row["kernel"]


def spins_from_label(label, n):
    if label == "alternating":
        return [(-1)**i for i in range(n)]
    if label in ("plus", "minus"):
        return [1 if label == "plus" else -1]*n
    if len(label) != n or any(ch not in "01" for ch in label):
        raise ValueError(f"bad initial configuration {label!r} for L={n}")
    return [1 if ch == "1" else -1 for ch in label]


class HeatBathReference:
    """Spatially averaged two-point functions form a closed linear recurrence."""

    def __init__(self, n, b, initial):
        spin = spins_from_label(initial, n)
        self.n = n
        self.initial_m = sum(spin)/n
        self.log_decay = math.log1p(-2/(n*(1 + math.exp(4*b))))
        self.gamma = math.tanh(2*b)
        self.corr = [sum(spin[i]*spin[(i+d) % n] for i in range(n))/n
                     for d in range(n+1)]

    def values(self, t):
        return -self.corr[1], self.initial_m*math.exp(t*self.log_decay)

    def advance(self):
        c, n = self.corr, self.n
        self.corr = [1.0, *((1-2/n)*c[d] + self.gamma/n*(c[d-1]+c[d+1])
                            for d in range(1, n)), 1.0]


def difference(actual, ref):
    result = abs(float(actual) - ref)
    if not math.isfinite(result):
        raise ValueError("nonfinite number in experimental data")
    return result


def verify(study, output):
    settings = json.loads((study/"settings.json").read_text())
    keys = set(product(settings["lengths"], settings["beta_j"], settings["initials"],
                       ("heatbath", "metropolis")))
    eq_errors = {}
    with (study/"summary.csv").open() as csvfile:
        for row in csv.DictReader(csvfile):
            key = fields(row)
            if key in eq_errors:
                raise ValueError(f"duplicate summary {key}")
            n, beta = key[:2]
            u = math.tanh(beta)
            equilibrium = -(u + u**(n-1))/(1+u**n)
            eq_errors[key] = difference(row["eq_energy"], equilibrium)
    if keys != set(eq_errors):
        raise ValueError("summary condition grid differs from saved settings")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow((*KEYS, "checked_steps", "equilibrium_energy_error",
                     "heatbath_energy_max_error", "heatbath_magnetization_max_error"))
    worst = 0
    seen = set()
    with gzip.open(study/"curves.csv.gz","rt") as stream:
        for key, rows in groupby(csv.DictReader(stream), fields):
            if key in seen or key not in keys:
                raise ValueError(f"duplicate or unplanned trajectory {key}")
            seen.add(key)
            n, beta, initial, kernel = key
            ref = HeatBathReference(n, beta, initial) if kernel == "heatbath" else None
            energy_error = m_error = 0
            count = 0
            for row in rows:
                if int(row["step"]) != count:
                    raise ValueError(f"unexpected step in {key}")
                if ref is not None:
                    energy, m = ref.values(count)
                    energy_error = max(energy_error, difference(row["energy"], energy))
                    m_error = max(m_error, difference(row["magnetization"], m))
                    ref.advance()
                count += 1
            if count != settings["steps"]+1:
                raise ValueError(f"incomplete trajectory {key}")
            writer.writerow((*key, count, eq_errors[key],
                             energy_error if ref else "", m_error if ref else ""))
            worst = max(worst, eq_errors[key], energy_error, m_error)
    if seen != keys or worst > TOLERANCE:
        raise ValueError(f"incomplete grid or discrepancies above {TOLERANCE:g}; maximum {worst:g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path, help="output directory from spin_window.py")
    args = parser.parse_args()
    verify(args.study, sys.stdout)
