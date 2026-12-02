"""Deterministic checks. Call from any directory."""
import itertools
import json
from pathlib import Path

import numpy as np

from wedge import Calendar, Frame, enumerate_designs, inspect
from study import external

ROOT = Path(__file__).resolve().parent


def main():
    cfg = json.loads((ROOT/"demo/counterexample.json").read_text())
    cal = Calendar(cfg)
    confounded = inspect(cal, "alias", "period")
    assert not confounded["estimable"] and confounded["se"] is None
    assert np.allclose(confounded["alias_time_coefficients"], [0,0,0,1,1])
    incomplete = inspect(cal,"absent period","period")
    assert (incomplete["time_rank"],incomplete["augmented_rank"]) == (4,5)
    # GLS normal equations as a second formulation, unequal sizes & calendar decay.
    cal = Calendar(dict(cfg, size=np.arange(5,25).reshape(4,5).tolist(),decay=.73))
    f = Frame(cal,cal.masks["absent period"])
    V = f.factor @ f.factor.T
    x = np.array([int(p+1>=cal.switch[c]) for c,p in f.cells])
    design = np.column_stack([f.z,x])
    inv = np.linalg.pinv(design.T @ np.linalg.solve(V,design))
    fit,w = f.fit(cal.switch)
    assert np.isclose(inv[-1,-1],fit["se"]**2)
    assert np.isclose(w@V@w,inv[-1,-1]) and np.isclose(w@x,1) and np.allclose(w@f.z,0)
    # Exhaustively evaluate all 512 masks of a small 3×3 design. An independent
    # brute-force search over its nonestimable supersets proves the minimum loss.
    cal = Calendar({"clusters":list("ABC"), "periods":3,"switch":[2,3,3],"size":1,"icc":0})
    universe = list(itertools.product(range(3),repeat=2))
    outcomes = []
    for mask in range(512):
        lost = {v for i,v in enumerate(universe) if mask & (1<<i)}
        f = Frame(cal,lost)
        r,_ = f.fit(cal.switch)
        witness = f.minimal_loss(cal.switch)
        extra = {(cal.names.index(c),p-1) for c,p in witness}
        assert not Frame(cal,lost|extra).fit(cal.switch)[0]["estimable"]
        assert r["estimable"] == bool(r["mixed_periods"])
        outcomes.append((mask,r["estimable"],len(witness)))
    failed = [mask for mask, ok,_ in outcomes if not ok]
    for mask,_,predicted in outcomes:
        assert predicted == min((m^mask).bit_count() for m in failed if (m&mask)==mask)
    # Independent V0 sum-of-within-period squares, unaffected by row permutation.
    cal = Calendar(dict(cfg, size=1, icc=0))
    for seq in itertools.permutations(cal.switch):
        assert np.isclose(Frame(cal,set()).fit(seq)[0]["information"],2.5)
    rows = external()
    assert len(rows)==20
    service = Calendar(json.loads((ROOT/"demo/service.json").read_text()))
    assert len(enumerate_designs(service))==36
    print("PASS: alias coefficients, absent period, independent GLS weights/variance, all 512 masks and minimal witnesses, 24 permutations, 36 exact schedules, 20 published-example steps.")


if __name__ == "__main__":
    main()
