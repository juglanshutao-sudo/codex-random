"""Verify the exploratory pivot, eligibility rules, and saved allocation experiments."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import nct

from agreement import PartMoments, Z
from sensitivity import exact_intervals


def verify(out):
    sample = np.array([-1., .7, 1.2, 2.4, 3.1])
    g = len(sample)
    p = PartMoments.from_pairs(np.arange(g), sample, np.zeros(g))
    point, low, high = exact_intervals(p)
    scale = sample.std(ddof=1)/np.sqrt(g)
    for i, q in enumerate((-Z,Z)):
        for boundary, probability in ((low[i],.975), (high[i],.025)):
            pivot = (sample.mean()-boundary)/scale
            np.testing.assert_allclose(nct.cdf(pivot, g-1, -q*np.sqrt(g)), probability, atol=1e-12)
    np.testing.assert_allclose(point, sample.mean()+np.array([-Z,Z])*sample.std(ddof=1))
    for invalid in [PartMoments.from_pairs([0,0,1], [2,3,5], [0,0,0]),
                    PartMoments.from_pairs([2,4], [1,1], [0,0])]:
        try:
            exact_intervals(invalid)
        except ValueError:
            continue
        raise AssertionError("range of use check failed")
    meta = json.loads((out/"allocation.json").read_text())
    with np.load(out/"allocation-trials.npz") as file:
        values, pairs = file["estimates"], file["pairs"]
    rows = list(csv.DictReader((out/"allocation.csv").open()))
    assert len(rows) == len(meta["design_order"])*len(meta["method_order"])*2
    for r in rows:
        d = meta["design_order"].index(r["design"])
        m = meta["method_order"].index(r["method"])
        e = meta["endpoint_order"].index(r["endpoint"])
        point, lo, hi = values[d,:,m,e].T
        true = meta["truth_um"][e]
        assert np.all(lo<=hi)
        hits = (lo<=true)&(true<=hi)
        assert hits.sum()==int(r["hits"])
        np.testing.assert_allclose([hits.mean(),(hi-lo).mean(),(point-true).mean(),pairs[d].mean()],
                                   [float(r[k]) for k in ("coverage","mean_width","bias","mean_pairs")])
    for design in ("8x12","8xsign"):
        d = meta["design_order"].index(design)
        for method in ("cluster_parts","normal_exact"):
            j = meta["method_order"].index(method)
            np.testing.assert_allclose(values[0,:,j], values[d,:,j], rtol=0, atol=1e-12)
    print(f"Verified noncentral-t inversion, two rejected ineligible inputs, all {len(rows)} summary rows and exact-copy invariance.")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    verify(p.parse_args().out)
