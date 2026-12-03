"""Cross-check every registered menu against a separate optimization in rate levels."""
import json
from decimal import Decimal as D, localcontext

import numpy as np
from scipy.optimize import linprog

from curve_hedge import run
from envelope import envelope, interval_certificate
from sweep import cases
from verify import dec, interp


def independent(doc, face, slope):
    dates = sorted({*doc["assets_years"],*[t for t,c in doc["liabilities"]],*doc["keys_years"]})
    keys = doc["keys_years"]
    rates = {t:interp(dec(t),[dec(k) for k,r in doc["base_curve"]],[dec(r) for k,r in doc["base_curve"]])
             for t in dates}
    dfs = {t:(-dec(t)*rates[t]).exp() for t in dates}
    lpv = sum(dec(c)*dfs[t] for t,c in doc["liabilities"])
    net = {t:D(0) for t in dates}
    for t,c in doc["liabilities"]:
        net[t] -= dec(c)
    for t,c in zip(doc["assets_years"],face):
        net[t] += dec(c)
    loading = [float(-dec(t)*net[t]*dfs[t]/lpv) for t in dates]
    delta = np.diff(np.eye(len(dates)),axis=0)
    bounds = [(0,0) if t in keys or t < keys[0] or t > keys[-1] else (None,None) for t in dates]
    caps = slope*np.diff(dates)
    lp = linprog(-np.array(loading),A_ub=np.vstack([delta,-delta]),
                 b_ub=np.tile(caps,2),bounds=bounds,method="highs")
    assert lp.success, lp.message
    def reprice(shifts, sign):
        return float(sum(net[t]*dfs[t]*(-dec(t)*dec(h)*sign/D(10000)).exp()
                         for t,h in zip(dates,shifts))/lpv*10000)
    return -lp.fun, dates, np.array(loading), reprice


def checks():
    # One unit loading at t=2 inside [1,5]: its value is bounded by the nearer
    # anchored endpoint. Empty interiors and zero slope have identically zero payoff.
    for load, slope, expected in [(1.,25.,25.),(-2.,25.,50.),(10.,0.,0.)]:
        one = interval_certificate(np.array([1.,2.,5.]),np.array([0.,load,0.]),slope)
        assert abs(one["linear_upper_pvbp"]-expected)<1e-12
    assert interval_certificate(np.array([1.,5.]),np.zeros(2),25.)["linear_upper_pvbp"]==0
    rows = []
    with localcontext() as ctx:
        ctx.prec=50
        for curve, menu, doc in cases():
            std = run(doc)
            envelope_result = envelope(doc,25)
            for name, pos in envelope_result["positions"].items():
                if pos["status"] != "matched":
                    rows.append(dict(curve=curve,menu=menu,strategy=name,status=pos["status"]))
                    continue
                lp, dates, loading, reprice = independent(doc,std["positions"][name]["face_amounts"],25)
                x, years = pos["witness_bp"], pos["years"]
                assert years == dates and all(v==0 for t,v in zip(years,x) if t in doc["keys_years"])
                assert all(v==0 for t,v in zip(years,x) if not doc["keys_years"][0]<t<doc["keys_years"][-1])
                slopes = np.diff(x)/np.diff(years)
                assert max(np.abs(slopes))<=25+1e-10
                bound = pos["certified_abs_linear_pvbp"]
                assert abs(lp-bound)<1e-9 and abs(np.dot(loading,x)-bound)<1e-9
                price_errors = [abs(reprice(x,s)-pos["full_surplus_pvbp"][str(s)]) for s in (-1,1)]
                assert max(price_errors)<1e-8
                rows.append(dict(curve=curve,menu=menu,strategy=name,status="matched",
                                 lp_pvbp=lp,median_certificate_pvbp=bound,
                                 duality_gap_pvbp=abs(lp-bound),max_abs_slope_bp_year=max(abs(slopes)),
                                 reprice_discrepancy_pvbp=max(price_errors)))
    return rows


if __name__ == "__main__":
    print(json.dumps(checks(),indent=2,allow_nan=False))
