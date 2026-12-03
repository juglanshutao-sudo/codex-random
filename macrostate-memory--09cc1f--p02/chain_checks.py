"""Independent detailed balance and noisy-XOR oracles, plus paired sampling for XOR."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
import json
import math
from pathlib import Path
import statistics

import numpy as np
from experiment import one_seed
from model import stationary, stationary_diagnostics, validate

HERE = Path(__file__).resolve().parent


def load(name):
    doc = json.loads((HERE / "examples" / name).read_text())
    return validate(doc["matrix"], doc["groups"])


def near_check():
    p, g = load("near-reducible.json")
    e = Fraction(1, 2**53)
    weights = [1, 2-4*e, 1, Fraction(7,2)-4*e]
    expected = [float(w/sum(weights)) for w in weights]
    # Check every rational detailed balance equation against the supplied input.
    for i in range(4):
        for j in range(4):
            assert weights[i]*Fraction(float(p[i,j])) == weights[j]*Fraction(float(p[j,i]))
    diag = stationary_diagnostics(p,g)
    assert diag["stationary"] == expected
    assert diag["positive_groups"] == [True,True]
    # Independent exact three-step joint followed by 90-digit direct CMI sum.
    triple = np.full((2,2,2), Fraction(0), dtype=object)
    for i,j,k in product(range(4),repeat=3):
        triple[g[i],g[j],g[k]] += weights[i]/sum(weights)*Fraction(float(p[i,j]))*Fraction(float(p[j,k]))
    with localcontext() as ctx:
        ctx.prec = 90
        def decimal(value):
            return Decimal(value.numerator)/Decimal(value.denominator)
        reference = Decimal(0)
        for a,b,c in product(range(2),repeat=3):
            x = triple[a,b,c]
            null = triple[a,b,:].sum()*triple[:,b,c].sum()/triple[:,b,:].sum()
            reference += decimal(x)*decimal(x/null).ln()
    assert math.isclose(diag["cmi"], float(reference), rel_tol=1e-12)
    return {"expected_from_detailed_balance":expected, "diagnostics":diag,
            "enumerated_reference_cmi":str(reference),
            "max_abs_error":max(abs(x-y) for x,y in zip(diag["stationary"],expected))}


def xor_check():
    p,g = load("noisy-xor.json")
    rho = stationary(p)
    diag = stationary_diagnostics(p,g)
    # With independent uniform A,B, C=A XOR B XOR E is independent of A
    # and of B separately. Conditional on the pair, only Bernoulli(.2) noise remains.
    noise = .2
    h = -noise*math.log(noise) - (1-noise)*math.log1p(-noise)
    expected = {"loss1":math.log(2), "loss2":h, "filter":h, "cmi":math.log(2)-h,
                "lag1":[[.5,.5],[.5,.5]],"lag2":[[.5,.5],[.5,.5]]}
    np.testing.assert_allclose(diag["stationary"], [.25]*4, rtol=0,atol=1e-14)
    for key in ["lag1","lag2","cmi"]:
        np.testing.assert_allclose(diag[key],expected[key],rtol=0,atol=1e-14)
    assert diag["ck_max"] < 1e-14
    # Three updates cancel the middle bit, C_(t+3) = C_t XOR E_(t+2) XOR E_(t+3).
    flip = 2*noise*(1-noise)
    expected["lag3"] = [[1-flip,flip],[flip,1-flip]]
    expected["ck3"] = .5-flip
    third = next(row for row in diag["lag_scan"] if row["lag"]==3)
    np.testing.assert_allclose(third["direct"],expected["lag3"],rtol=0,atol=1e-14)
    assert abs(third["ck_max"]-expected["ck3"]) < 1e-14
    raw = []
    for seed in range(20261202,20261218):
        rows,_ = one_seed(p,g,rho,[100,1000,10000],seed)
        raw.extend(rows)
    summary = []
    for n in [100,1000,10000]:
        subset = [r for r in raw if r["n"]==n]
        summary.append({"n":n, "order2_wins":sum(r["gain"]>0 for r in subset),
                        **{k:statistics.mean(r[k] for r in subset)
                           for k in ["loss1","loss2","filter","gain","population1","population2"]}})
    return {"expected_from_bit_identity":expected,"diagnostics":diag,
            "paired_scores":raw, "means":summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["near","xor"])
    args = parser.parse_args()
    result = near_check() if args.case=="near" else xor_check()
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
