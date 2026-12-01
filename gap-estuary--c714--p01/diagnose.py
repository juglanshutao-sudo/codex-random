"""Compare two specified sinusoidal models on observed day,value pairs."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from estuary import (GRID, TIE_TOL, centered_variation, new_output, powers,
                     projector, window, write_csv, write_json)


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


def fit_residuals(t, centered, energy, f):
    angle = 2*np.pi*f*(t-t[0])
    x = np.column_stack((np.ones(len(t)),np.cos(angle),np.sin(angle)))
    coef, _, rank, _ = np.linalg.lstsq(x,centered,rcond=1e-12)
    residual = centered-x @ coef
    rss = float(residual @ residual)
    model = {"cycles_per_day": f, "rank_including_constant": int(rank),
             "rss": rss, "power": float(1-rss/energy)}
    return residual, model


def one_fit(t, y, f):
    centered, energy = centered_variation(y)
    residual, model = fit_residuals(t,centered,energy,f)
    return y-residual, model


def diagnose(path, pair, out):
    if any(not math.isfinite(f) or not GRID[0] <= f <= GRID[-1] for f in pair) or pair[0] == pair[1]:
        raise ValueError("specify two distinct finite frequencies in [0.10, 0.90] cycles/day")
    t, y = observations(path)
    # Keep roughly 12 samples per peak at the registered 32-day baseline. Long calendars
    # need an adaptive grid and its associated tests before this benchmark can accept them.
    if np.ptp(t) > 100.:
        raise ValueError("search grid requires a calendar span of at most 100 days")
    p = powers(projector(t),y)
    centered, energy = centered_variation(y)
    residual_a, model_a = fit_residuals(t,centered,energy,pair[0])
    residual_b, model_b = fit_residuals(t,centered,energy,pair[1])
    best = GRID[p.max()-p <= TIE_TOL]
    delta = model_a["power"]-model_b["power"]
    report = {"n_visits":len(t),"span_days":float(np.ptp(t)),"model_a":model_a,"model_b":model_b,
              "value_origin":float(y[0]),
              "power_a_minus_b":float(delta),
              "pair_result":"numerical_tie" if abs(delta)<=TIE_TOL else ("a_higher" if delta>0 else "b_higher"),
              "grid_best_candidates":best.tolist(),"grid_best_power":float(p.max()),
              "window_at_one_cycle_per_day":float(window(t,1))}
    new_output(out)
    write_json(out/"comparison.json",report)
    # Absolute predictions can round at a large baseline. Residuals come from
    # the centered solve; predictions relative to the origin retain its detail.
    write_csv(out/"fits.csv",({"day":day,"value":val,"fit_a":val-ra,"residual_a":ra,
                              "fit_b":val-rb,"residual_b":rb,
                              "fit_a_minus_origin":(val-y[0])-ra,
                              "fit_b_minus_origin":(val-y[0])-rb}
                             for day,val,ra,rb in zip(t,y,residual_a,residual_b)))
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
