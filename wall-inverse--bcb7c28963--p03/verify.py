"""Audit outputs against raw readings using an independent real-valued forward model."""
import argparse
import csv
from pathlib import Path

import numpy as np


def load(folder, name):
    with (folder/(name+".csv")).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def validate(folder):
    obs, fits, pairs = (load(folder, name) for name in ("observations","fits","paired"))
    idx = lambda r: (r["sample"],int(r["replicate"]),r["design"])
    by_case = {}
    for r in obs:
        by_case.setdefault(idx(r),[]).append(r)
    if (len(obs),len(fits),len(by_case),len(pairs)) != (3072,384,384,96):
        raise ValueError("incomplete study")
    k = np.geomspace(.12,1.8,161)[:, None]
    c = np.geomspace(.35,2.8,161)[None, :]
    expected = {}
    for h in (3,6,18,24):
        b = .16*np.sqrt(np.pi*c*1e6/(3600*h*k))
        expected[h] = np.log((k/.16)*np.sqrt(2)*b/np.hypot(np.sinh(b),np.sin(b)))
    masks = {}
    results = {}
    for r in fits:
        key = idx(r)
        sample, rep, design = key
        seq = by_case[key]
        comp = {"single":[24]*8, "repeat":[24]*8, "near":[24]*4+[18]*4,
                "wide":[24]*4+[6]*4}[design]
        assert [int(t["period_h"]) for t in seq] == comp
        observed = np.log([float(t["flux_w_m2"]) for t in seq])
        surface = sum(((y-expected[h])/.06)**2 for y,h in zip(observed,comp))
        minimum = surface.min()
        mask = surface-minimum <= 5.991
        span = np.ptp(expected[3][mask])
        assert int(mask.sum()) == int(r["cells"])
        np.testing.assert_allclose([minimum, mask.mean(), span],
                    [float(r[x]) for x in ("min_chi2","area_fraction","heldout_span")],atol=1e-10)
        if design in ("single","repeat"):
            if (sample,rep) in masks:
                np.testing.assert_array_equal(masks.pop((sample,rep)),mask)
            else:
                masks[sample,rep]=mask
        assert key not in results
        results[key]=mask.mean(),span
    assert not masks
    by_sample = {}
    for r in pairs:
        key = r["sample"],int(r["replicate"])
        ratios = np.asarray(results[(*key,"wide")])/results[(*key,"single")]
        np.testing.assert_allclose(ratios,[float(r['area_ratio']),float(r['span_ratio'])])
        by_sample.setdefault(key[0],[]).append(ratios)
    for row in load(folder,"summary"):
        ratios = np.array(by_sample[row['sample']])
        med, hits = np.median(ratios[:,0]), np.count_nonzero(ratios[:,1]<=.5)
        np.testing.assert_allclose(med,float(row['median_area_ratio']))
        assert hits==int(row['span_hits'])
        assert str(bool(med<=.3 and hits>=24))==row['pass_h1']
    print("Verified 384 refits against a real-valued independent flux formula and 96 paired outcomes.")


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("results"))
    validate(p.parse_args().out)
