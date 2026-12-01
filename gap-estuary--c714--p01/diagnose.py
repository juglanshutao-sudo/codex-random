"""Compare two specified sinusoidal models on observed day,value pairs."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from estuary import GRID, TIE_TOL, new_output, powers, projector, window, write_csv, write_json


def observations(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"day", "value"} <= set(reader.fieldnames or []):
            raise ValueError("observation CSV requires day and value columns")
        rows = [(float(row["day"]), float(row["value"])) for row in reader]
    if len(rows) < 5:
        raise ValueError("at least five observations are required")
    t, y = np.asarray(rows).T
    if not np.all(np.isfinite(t)) or not np.all(np.isfinite(y)) or np.any(np.diff(t) <= 0):
        raise ValueError("values must be finite and days must be strictly increasing")
    return t, y


def one_fit(t, y, f):
    angle = 2*np.pi*f*(t-t[0])
    x = np.column_stack((np.ones(len(t)),np.cos(angle),np.sin(angle)))
    coef, _, rank, _ = np.linalg.lstsq(x,y-y.mean(),rcond=1e-12)
    fitted = y.mean()+x @ coef
    rss = float(np.sum((y-fitted)**2))
    power = 1-rss/np.sum((y-y.mean())**2)
    return fitted, {"cycles_per_day": f, "rank_including_constant": int(rank),
                    "rss": rss, "power": float(power)}


def diagnose(path, pair, out):
    if any(not math.isfinite(f) or not GRID[0] <= f <= GRID[-1] for f in pair) or pair[0] == pair[1]:
        raise ValueError("specify two distinct finite frequencies in [0.10, 0.90] cycles/day")
    t, y = observations(path)
    # Keep roughly 12 samples per peak at the registered 32-day baseline. Long calendars
    # need an adaptive grid and its associated tests before this benchmark can accept them.
    if np.ptp(t) > 100.:
        raise ValueError("search grid requires a calendar span of at most 100 days")
    p = powers(projector(t),y)
    a, model_a = one_fit(t,y,pair[0])
    b, model_b = one_fit(t,y,pair[1])
    best = GRID[p.max()-p <= TIE_TOL]
    delta = model_a["power"]-model_b["power"]
    report = {"n_visits":len(t),"span_days":float(np.ptp(t)),"model_a":model_a,"model_b":model_b,
              "power_a_minus_b":float(delta),
              "pair_result":"numerical_tie" if abs(delta)<=TIE_TOL else ("a_higher" if delta>0 else "b_higher"),
              "grid_best_candidates":best.tolist(),"grid_best_power":float(p.max()),
              "window_at_one_cycle_per_day":float(window(t,1))}
    new_output(out)
    write_json(out/"comparison.json",report)
    write_csv(out/"fits.csv",({"day":day,"value":val,"fit_a":pa,"residual_a":val-pa,
                              "fit_b":pb,"residual_b":val-pb}
                             for day,val,pa,pb in zip(t,y,a,b)))
    write_csv(out/"periodogram.csv",({"cycles_per_day":f,"power":v} for f,v in zip(GRID,p)))
    freqs = np.linspace(0,1.5,601)
    write_csv(out/"window.csv",({"offset_cycles_per_day":f,"window_power":v}
                                for f,v in zip(freqs,window(t,freqs))))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations",type=Path)
    parser.add_argument("--pair",nargs=2,type=float,metavar=("A","B"),default=(.27,.73))
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(diagnose(args.observations,args.pair,args.out),indent=2))
    except (ValueError,OSError) as exc:
        parser.exit(2,f"diagnose: {exc}\n")


if __name__ == "__main__":
    main()
