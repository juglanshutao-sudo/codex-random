"""Independent scalar revaluation, exact cases, solver invariants and empirical orders."""
import json
from decimal import Decimal, localcontext
from math import log2
from pathlib import Path

import numpy as np

from curve_hedge import BP, SHAPES, STRATEGIES, Market, run, solve
from sweep import cases

HERE = Path(__file__).resolve().parent


def dec(x):
    return Decimal(str(x))


def interp(t, xs, ys):
    if t <= xs[0]:
        return ys[0]
    for i in range(1, len(xs)):
        if t <= xs[i]:
            return ys[i-1] + (ys[i]-ys[i-1])*(t-xs[i-1])/(xs[i]-xs[i-1])
    return ys[-1]


def independent_pv(flows, doc, key_index, delta):
    """Use Decimal arithmetic and explicit scalar curve interpolation per payment."""
    years = [dec(t) for t, _ in doc["base_curve"]]
    rates = [dec(r) for _, r in doc["base_curve"]]
    keys = list(map(dec, doc["keys_years"]))
    basis = [Decimal(i == key_index) for i in range(len(keys))]
    value = Decimal(0)
    for t, c in flows:
        t = dec(t)
        rate = interp(t, years, rates) + delta*interp(t, keys, basis)
        value += dec(c)*(-t*rate).exp()
    return value


def verify():
    max_error = max_replica = max_zero = 0.
    orders = {}
    flips = []
    nrows = unavailable = 0
    for curve, menu, doc in cases():
        result = run(doc)
        nrows += len(result["observations"])
        unavailable += sum(v["status"] != "matched" for v in result["positions"].values())
        for s, pos in result["positions"].items():
            if pos["status"] != "matched":
                assert menu == "rank_limited" and s == "key_rates"
                continue
            a = list(zip(doc["assets_years"], pos["face_amounts"]))
            for k in range(len(doc["keys_years"])):
                with localcontext() as ctx:
                    ctx.prec = 40
                    h = Decimal("0.00000001")
                    def full(delta):
                        return independent_pv(a, doc, k, delta)-independent_pv(doc["liabilities"], doc, k, delta)
                    dv01 = float((full(-h)-full(h))/(2*h)*Decimal("0.0001"))
                max_error = max(max_error,abs(dv01-pos["net_key_dv01"][k])/result["liability_pv0"])
        observations = result["observations"]
        for row in observations:
            if row["shock_bp"] == 0:
                max_zero = max(max_zero,abs(row["surplus_pvbp"])*BP)
            if menu == "replica" and row["strategy"] == "key_rates":
                max_replica = max(max_replica,abs(row["surplus_pvbp"])*BP)
        if menu != "rank_limited":
            for bp in doc["shock_bp"]:
                if bp == 0:
                    continue
                table = {r["strategy"]:r["surplus_pvbp"] for r in observations
                         if r["shock_bp"] == bp and r["shape"] == "between_keys"}
                if abs(table["key_rates"]) > abs(table["duration"])+1e-8:
                    flips.append([curve,menu,bp])
        if curve == "rising" and menu in ("covered", "outside_keys"):
            extra = run(dict(doc, shock_bp=[0,-20,-10,10,20]))
            for strategy in STRATEGIES:
                vals = {int(r["shock_bp"]):r["surplus_pvbp"] for r in extra["observations"]
                        if r["shape"] == "parallel" and r["strategy"] == strategy}
                exps = [log2(abs((vals[s*20]-vals[0])/(vals[s*10]-vals[0]))) for s in (-1,1)]
                target = {"funding":1,"duration":2,"key_rates":3 if menu == "covered" else 2}[strategy]
                assert all(abs(e-target)<0.035 for e in exps)
                orders[f"{menu}/{strategy}"] = exps
    assert nrows == 1008 and unavailable == 2
    assert max_error < 1e-11 and max_zero < 1e-9 and max_replica < 1e-9
    assert ["rising","covered",100] in flips
    equal, info = solve(np.array([[1.,1.],[2.,2.]]), np.array([1.,2.]))
    assert info["rank"] == 1 and info["status"] == "matched" and np.allclose(equal,[0.5,0.5])
    d = json.loads((HERE/"examples/covered.json").read_text())
    near = run(dict(d,assets_years=[1,1.00000001,5,12]))["positions"]["key_rates"]
    assert near["status"] == "ill_conditioned"
    hand = dict(d, assets_years=[1,9], base_curve=[[1,0]], liabilities=[[4,1]])
    manual = run(hand)["positions"]["duration"]
    assert np.allclose(manual["pv_weights"], [5/8,3/8], rtol=0, atol=1e-14)
    for invalid in [dict(d,keys_years=[1,1,12]),dict(d,liabilities=[[3,-2]]),
                    dict(d,shock_bp=[True]), dict(d,base_curve=[[2,0],[1,0.02]])]:
        try:
            Market.read(invalid)
        except ValueError:
            continue
        raise AssertionError("invalid example accepted")
    return dict(priced_rows=nrows,unavailable_configurations=unavailable,
                max_dv01_difference_per_liability_pv=max_error,
                max_zero_surplus_per_liability_pv=max_zero,
                max_replica_surplus_per_liability_pv=max_replica,
                parallel_order_minus_plus=orders, held_out_absolute_reversals=flips,
                ill_conditioned_case=near,two_date_weights=manual["pv_weights"])


if __name__ == "__main__":
    print(json.dumps(verify(),indent=2,allow_nan=False))
