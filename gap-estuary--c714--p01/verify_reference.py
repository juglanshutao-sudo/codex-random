"""Optional SciPy reference check on a nonsingular saved case."""
import json
from pathlib import Path

import numpy as np
import scipy
from scipy.signal import lombscargle

from diagnose import observations
from estuary import GRID, powers, projector


def main():
    t, y = observations(Path("examples/reflected/observations.csv"))
    expected = lombscargle(t, y-y.mean(), 2*np.pi*GRID, floating_mean=True, normalize=True)
    calculated = powers(projector(t), y)
    difference = float(np.max(np.abs(expected-calculated)))
    output = {"source":"examples/reflected/observations.csv","n_frequencies":len(GRID),
              "scipy":scipy.__version__,"numpy":np.__version__,"max_absolute_difference":difference,
              "acceptance_tolerance":1e-10,"passed":difference < 1e-10}
    print(json.dumps(output,indent=2))
    raise SystemExit(0 if output["passed"] else 1)


if __name__ == "__main__":
    main()
