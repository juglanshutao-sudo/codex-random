"""Check raw replication errors after a change in the unit of origin."""
import json
import tempfile
import sys
from pathlib import Path

import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from rank_measure import simulate, save


def main():
    import csv, gzip
    base = json.loads((ROOT / "examples/uniform.json").read_text())
    for separation, origin, seed in [(2, 10**16, 515151), (4, 2**54, 136902)]:
        previous = None
        for offset in (0, origin):
            cfg = dict(base, seed=seed, population={"kind":"discrete", "values":[offset, offset+separation]})
            report, estimates = simulate(cfg)
            with tempfile.TemporaryDirectory() as directory:
                save(Path(directory), report, estimates)
                with gzip.open(Path(directory)/"estimates.csv.gz", "rt") as stream:
                    rows = list(csv.DictReader(stream))
                errors = np.array([[float(row[key])-report["centered_truth_mean"] for key in
                                    ("rss_centered","srs_equal_centered","srs_budget_centered")] for row in rows])
            print(separation, offset, report["truth_variance"], report["methods"]["rss"]["mse"],
                  report["ratios"]["equal_budget"]["estimate"], "repeats", len(rows))
            if previous is not None:
                np.testing.assert_array_equal(errors, previous)
            previous = errors
            assert report["truth_variance"] == (separation / 2) ** 2


if __name__ == "__main__":
    main()
