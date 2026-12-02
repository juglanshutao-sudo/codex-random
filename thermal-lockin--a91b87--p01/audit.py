"""Check the preregistered trial-level criteria and cross-check all summary rows."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from pathlib import Path

import numpy as np


def audit(folder):
    def key(row):
        return tuple(row[k] for k in ("case", "q", "noise_K", "samples_per_cycle", "cycles",
                                      "deep_clock_s", "method"))

    counts = Counter()
    errors = defaultdict(list)
    states = defaultdict(list)
    with gzip.open(folder / "trials.csv.gz", "rt") as f:
        for row in csv.DictReader(f):
            group = key(row)
            counts[group] += 1
            states[group].append(row["status"])
            if row["status"] == "ok":
                errors[group].append(abs(float(row["estimate_m2_s"]) /
                                         float(row["kappa_true_m2_s"]) - 1))
            else:
                assert not row["estimate_m2_s"], group

    with (folder / "summary.csv").open() as f:
        summary = list(csv.DictReader(f))
    assert set(counts) == {key(r) for r in summary} and len(summary) == len(counts)
    checks = Counter()
    for row in summary:
        group = key(row)
        e = errors[group]
        hits = sum(i <= .15 for i in e)
        total = counts[group]
        assert (total, len(e), hits) == tuple(int(row[col]) for col in
                                               ("trials", "valid", "within_15pct")), group
        if e:
            np.testing.assert_allclose([float(row["median_relative_error"]),
                                        float(row["p95_relative_error"])],
                                       np.quantile(e, [.5, .95]), rtol=1e-12)
        case, method = row["case"], row["method"]
        if method == "sample_range":
            continue
        if case == "H1":
            assert total == 256 and hits >= .95 * total, group
        elif case == "H2":
            assert total == len(e) == 64
            assert (min(e) > 1. if method == "phase" else max(e) < 1e-6), group
        elif case == "H3":
            assert total == 64 and set(states[group]) == {"rank_deficient"}, group
        else:
            continue
        checks[case] += 1
    assert checks == {"H1": 3, "H2": 3, "H3": 3}
    print(f"{sum(counts.values())} trial-method records, {len(summary)} summaries reconciled.")
    print("H1, H2 and H3 passed all registered method-level criteria.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    audit(parser.parse_args().directory)
