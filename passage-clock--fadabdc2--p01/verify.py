"""Verify closed-form controls, first-passage calibration, and byte-for-byte replay."""
import csv
from fractions import Fraction
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from model import profiles, rational_bvp, transitions
from passage import study

ROOT = Path(__file__).resolve().parent


def main():
    cfg = json.loads((ROOT/"study.json").read_text())
    with TemporaryDirectory() as tmp:
        replay = Path(tmp)
        result = study(cfg, replay)
        for name in ("states","batches","summary"):
            assert (replay/f"{name}.csv").read_bytes() == (ROOT/"evidence"/f"{name}.csv").read_bytes(), name
    for case in cfg["cases"]:
        width, start = case["width"], case["start"]
        left, right = transitions(case)
        u,t,conditional = profiles(left,right,rational_bvp)
        if case["name"] == "fair":
            for i in range(1,width):
                assert (u[i], t[i], conditional[i]) == (
                    Fraction(i,width), i*(width-i), Fraction(width**2-i**2,3))
        if case["name"].startswith("adverse-"):
            assert u[start] == Fraction(2**start-1,2**width-1)
        base = dict(case, hold="0")
        bu,bt,bc = profiles(*transitions(base), rational_bvp)
        move = 1-Fraction(case["hold"])
        assert u == bu and all(x*move == y for x,y in zip(t,bt))
        assert all(x*move == y for x,y in zip(conditional[1:],bc[1:]))
    assert all(r["max_relative_error"] < 1e-10 for r in result)
    assert all(r["stochastic_check"] for r in result)
    for r in result:
        u = Fraction(next(s["u_fraction"] for s in read_states()
                          if s["case"]==r["case"] and int(s["state"])==r["start"]))
        # The threshold is checked against both neighboring integers without
        # constructing million-digit numerators for the largest sample budget.
        import decimal
        with decimal.localcontext() as ctx:
            ctx.prec = 50
            p = decimal.Decimal(u.numerator)/decimal.Decimal(u.denominator)
            miss = 1-p
            assert miss**r["n95"] <= decimal.Decimal(".05") < miss**(r["n95"]-1)
    n = sum(r["paths"] for r in result)
    print(f"PASS: {len(result)} cases, {len(read_states())} interior states, {n} simulated paths")
    print("PASS: rational/float agreement, analytic controls, holding identities, detection budgets, batch calibration")
    print("PASS: three regenerated CSV files match the archived evidence byte for byte")


def read_states():
    with (ROOT/"evidence/states.csv").open() as stream:
        return list(csv.DictReader(stream))


if __name__ == "__main__":
    main()
