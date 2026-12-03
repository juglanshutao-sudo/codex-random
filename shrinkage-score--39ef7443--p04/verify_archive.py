"""Check all V1 numeric and tabular results against a schema-2 rerun."""
import argparse
from pathlib import Path
import numpy as np

def verify(reference, rerun, out):
    with np.load(reference/"raw.npz") as a, np.load(rerun/"raw.npz") as b:
        for key in a.files:
            np.testing.assert_array_equal(a[key], b[key])
            print(key, a[key].shape, "exact")
        np.savez_compressed(out/"fold_ranks.npz",fold_rank=b["fold_rank"])
    for name in ("conditions.csv","method_risks.csv","pair_ranks.csv","comparison.png"):
        if (reference/name).read_bytes() != (rerun/name).read_bytes():
            raise ValueError(f"V1 reference changed for {name}")
        print(name,"byte-identical")
    (out/"fold_boundary.csv").write_bytes((rerun/"fold_boundary.csv").read_bytes())

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("reference","rerun","out"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    verify(args.reference,args.rerun,args.out)
