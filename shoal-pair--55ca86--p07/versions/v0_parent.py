"""V0. Whole-array parent-layer baseline, native HDF5 indexing."""
import argparse
import json
from pathlib import Path

import h5py
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("bag", nargs="+", type=Path)
args = parser.parse_args()
for path in args.bag:
    with h5py.File(path) as file:
        group = file["BAG_root"]
        e, u = group["elevation"], group["uncertainty"]
        values, errors = e[...], u[...]
        good = np.isfinite(values) & (values != e.fillvalue)
        paired = good & np.isfinite(errors) & (errors != u.fillvalue) & (errors >= 0)
        print(json.dumps(dict(file=path.name, shape=list(e.shape), good=int(good.sum()),
                              paired=int(paired.sum()), min=float(values[good].min()),
                              max=float(values[good].max()), min_uncertainty=float(errors[paired].min()),
                              max_uncertainty=float(errors[paired].max()))))
