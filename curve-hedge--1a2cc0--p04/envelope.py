"""Worst first-order surplus for key-invisible, slope-bounded spot curve shifts."""
import argparse
import json
from math import fsum, isfinite
from pathlib import Path

import numpy as np

from curve_hedge import BP, Market, price, run


def interval_certificate(years, coefficients, slope):
    """Zero endpoints. Weighted median is a dual optimum of the slope-budget LP."""
    widths = np.diff(years)
    capacity = widths*slope
    # The increment on each segment contributes to every later interior payment.
    tails = np.cumsum(coefficients[1:][::-1])[::-1]
    order = np.argsort(tails)
    middle = np.searchsorted(np.cumsum(widths[order]), sum(widths)/2)
    median = tails[order[middle]]
    increments = np.sign(tails-median)*capacity
    ties = tails == median
    increments[ties] = -fsum(increments[~ties])*widths[ties]/sum(widths[ties])
    values = np.concatenate(([0.],np.cumsum(increments)))
    values[-1] = 0.
    upper = fsum(capacity*np.abs(tails-median))
    return dict(years=years.tolist(), shift_bp=values.tolist(), sensitivity=coefficients.tolist(),
                dual_median=float(median), linear_upper_pvbp=upper)


def envelope(doc, slope=25):
    if not isfinite(slope) or slope < 0:
        raise ValueError("slope must be a finite nonnegative number in bp/year")
    m = Market.read(doc)
    if slope*max(np.diff(m.keys))/2 > 1000:
        raise ValueError("the implied peak of the admissible shape family must be at most 1000 bp")
    result = run(doc)
    dates = np.unique(np.concatenate((m.assets,m.liabilities,m.keys)))
    liability_pv = result["liability_pv0"]
    answer = dict(input=doc,slope_bp_per_year=slope,positions={})
    for name, position in result["positions"].items():
        if position["status"] != "matched":
            answer["positions"][name] = dict(status=position["status"])
            continue
        face = np.array(position["face_amounts"])
        coefficients = np.zeros(len(dates))
        np.add.at(coefficients, np.searchsorted(dates,m.liabilities),
                  m.liabilities*m.amounts*np.exp(-m.liabilities*m.base(m.liabilities))/liability_pv)
        np.add.at(coefficients, np.searchsorted(dates,m.assets),
                  -m.assets*face*np.exp(-m.assets*m.base(m.assets))/liability_pv)
        shifts = np.zeros(len(dates))
        certificates = []
        for left, right in zip(m.keys[:-1],m.keys[1:]):
            group = (dates >= left) & (dates <= right)
            c = coefficients[group].copy()
            c[[0,-1]] = 0
            segment = interval_certificate(dates[group],c,slope)
            shifts[group] = segment["shift_bp"]
            certificates.append(segment)
        projections = {}
        for sign in [-1,1]:
            ashift = shifts[np.searchsorted(dates,m.assets)]*sign*BP
            lshift = shifts[np.searchsorted(dates,m.liabilities)]*sign*BP
            asset = price(m.assets,face,m.base(m.assets)+ashift)
            liability = price(m.liabilities,m.amounts,m.base(m.liabilities)+lshift)
            projections[str(sign)] = (asset-liability)/liability_pv/BP
        answer["positions"][name] = dict(status="matched",years=dates.tolist(),
                derivative_pvbp_per_rate_bp=coefficients.tolist(), witness_bp=shifts.tolist(),
                certified_abs_linear_pvbp=fsum(s["linear_upper_pvbp"] for s in certificates),
                attained_linear_pvbp=fsum(coefficients*shifts),
                full_surplus_pvbp=projections,interval_certificates=certificates)
    return answer


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case",type=Path)
    p.add_argument("--slope",type=float,default=25,help="magnitude of derivative bound in bp/year")
    args = p.parse_args()
    try:
        print(json.dumps(envelope(json.loads(args.case.read_text()),args.slope),
                         indent=2,allow_nan=False))
    except (OSError, ValueError, OverflowError, np.linalg.LinAlgError) as exc:
        p.exit(2, f"envelope: {exc}\n")
