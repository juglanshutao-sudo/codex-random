"""Optional external cross-check; the study itself uses only the standard library."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from run import inspect, as_probability

import scipy
from scipy.stats import permutation_test


def statistic(a, b):
    return sum(a) - sum(b)


if __name__ == "__main__":
    case = json.loads((ROOT / "examples/observation.json").read_text())
    treated, control = [], []
    for pair, side in zip(case["pairs"], case["treated"]):
        index = int(side == "R")
        treated.append(pair[index])
        control.append(pair[1-index])
    ours = inspect(case, as_probability("1/20"))
    print("SciPy", scipy.__version__)
    for method, mode in (("paired", "samples"), ("balanced", "independent")):
        ref = permutation_test((treated, control), statistic, permutation_type=mode,
                               n_resamples=float("inf"), vectorized=False)
        target = ours["tests"][method]
        extreme = sum(abs(stat) >= abs(ref.statistic) for stat in ref.null_distribution)
        assert (extreme, len(ref.null_distribution)) == (
            target["extreme_assignments"], target["reference_assignments"])
        print(mode, int(extreme), len(ref.null_distribution), ref.pvalue)
