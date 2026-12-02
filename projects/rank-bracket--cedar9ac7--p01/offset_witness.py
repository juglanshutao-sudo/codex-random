"""Identify indistinguishable two-pool worlds on a finite comparison schedule."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import expit

from rank import components, fit, pair_credit, read_league


def audit(manifest, abilities):
    names, w = read_league(manifest)
    labels = components(w)
    if len(names) > 32 or len(set(labels)) != 2:
        raise ValueError("offset audit requires exactly two connected components and at most 32 players")
    if not isinstance(abilities,list) or len(abilities)!=len(names) or not all(
        type(v) is int and abs(v)<=10**6 for v in abilities
    ):
        raise ValueError("abilities must contain one integer in [-1e6,1e6] per player")
    truth = np.array(abilities,dtype=float)
    left, right = np.triu_indices(len(w),1)
    cross = labels[left] != labels[right]
    shift = labels == 1
    thresholds = sorted({int(a-b) for a in truth[~shift] for b in truth[shift]})
    scores, _ = fit(w)
    observed = (w+w.T)>0
    original = expit((truth[:,None]-truth)[observed])
    cases = []

    def record(lo, hi, probe, inclusive):
        world = truth + probe*shift
        changed = expit((world[:,None]-world)[observed])
        cases.append(dict(minimum_offset=lo,maximum_offset=hi,minimum_offset_inclusive=inclusive,
                          maximum_offset_inclusive=inclusive, representative=probe,
                          across_accuracy=float(pair_credit(world,scores)[cross].mean()),
                          max_observed_probability_change=float(np.max(np.abs(changed-original),initial=0))))

    lo = None
    for hi in thresholds:
        record(lo,hi,(lo+hi)/2 if lo is not None else hi-1,False)
        record(hi,hi,hi,True)
        lo = hi
    record(lo,None,lo+1,False)
    return dict(shifted=[name for i,name in enumerate(names) if shift[i]],cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("abilities",nargs="+",type=int)
    args = parser.parse_args()
    try:
        result = audit(json.loads(args.manifest.read_text(encoding="utf8")),args.abilities)
    except (ValueError,OSError,RuntimeError) as exc:
        parser.exit(2,f"audit: {exc}\n")
    print(json.dumps(result,indent=2,allow_nan=False))
