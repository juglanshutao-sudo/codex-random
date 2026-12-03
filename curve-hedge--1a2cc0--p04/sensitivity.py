"""Post-registration checks requested by three independent reviewers."""
import json
from pathlib import Path

import numpy as np

from curve_hedge import run
from sweep import HERE, cases


def extract(result, names, shape):
    return [r for r in result["observations"] if r["strategy"] in names and r["shape"] == shape]


def compare():
    rows = []
    counts = {1:0, 2:0}
    pairs = {1:0, 2:0}
    for curve, menu, doc in cases():
        reference = run(doc)
        for interval in (1,2):
            r = run(dict(doc,holdout_interval=interval))
            assert r["positions"] == reference["positions"]
            if r["positions"]["key_rates"]["status"] != "matched":
                continue
            grouped = {}
            for item in extract(r, ("duration","key_rates"), "between_keys"):
                grouped.setdefault(item["shock_bp"],{})[item["strategy"]] = item["surplus_pvbp"]
            for h, values in grouped.items():
                if h:
                    reversal = abs(values["key_rates"]) > abs(values["duration"])+1e-8
                    counts[interval] += reversal
                    pairs[interval] += 1
                    rows.append(dict(curve=curve,menu=menu,interval=r["holdout_years"],shock_bp=h,
                                     key_absolute_larger=reversal, **values))
    assert counts == {1:48, 2:16} and pairs == {1:64, 2:64}
    assert max(abs(row["key_rates"]) for row in rows if row["menu"]=="replica") < 1e-8
    template = json.loads((HERE/"examples/covered.json").read_text())
    dates = [t for t,c in template["liabilities"]]
    replicas = {}
    for label, assets in [("exact_dates",dates),("plus_3y", sorted(dates+[3]))]:
        doc = dict(template,assets_years=assets,shock_bp=[100])
        r = run(doc)
        assert r["cashflow_replica_available"]
        p = r["positions"]["key_rates"]
        assert p["selected_cashflow_replica"] == (label=="exact_dates")
        asset_face = [dict(template["liabilities"]).get(t,0) for t in assets]
        replicas[label] = dict(input=doc, available=r["cashflow_replica_available"],
                               explicit_replica_face=asset_face, selected=p,
                               observations=extract(r,["key_rates"],"between_keys"))
    scenario = dict(assets_years=[80,100],liabilities=[[1,1]],keys_years=[1,5,12],
                    base_curve=[[1,0]],shock_bp=[-1000,-100,-1,1,100,1000])
    r = run(scenario)
    p = r["positions"]["duration"]
    assert np.allclose(p["face_amounts"],[4.95,-3.95]) and abs(p["net_parallel_convexity"]+7821)<1e-8
    negative = dict(input=scenario, positions=r["positions"], observations=extract(r,["funding","duration"],"parallel"))
    return dict(label="post-registration",counts=counts,pairs=pairs,interval_observations=rows,
                available_vs_selected=replicas,negative_convexity=negative)


if __name__ == "__main__":
    print(json.dumps(compare(),indent=2,allow_nan=False))
