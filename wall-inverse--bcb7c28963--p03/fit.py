"""Fit a CSV of period_h,flux_w_m2 values (unit 1 K driving amplitude)."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from thermal import Grid, fit, write_csv


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("observations", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--sigma", default=.06, type=float, help="log-amplitude standard deviation")
    p.add_argument("--heldout", default=3., type=float, help="prediction period in hours")
    p.add_argument("--size", default=161, type=int)
    args = p.parse_args()
    try:
        with args.observations.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        periods = np.array([float(r["period_h"]) for r in rows])
        flux = np.array([float(r["flux_w_m2"]) for r in rows])
        if not np.all(np.isfinite(flux) & (flux>0)):
            raise ValueError("flux_w_m2 must be finite and positive")
        grid = Grid(args.size)
        summary, delta = fit(grid, periods, np.log(flux), args.sigma, args.heldout)
        records = [dict(axis=axis, value=x, delta_chi2=v) for axis, values, profile in
                   (("k",grid.k,delta.min(1)),("c",grid.c,delta.min(0))) for x,v in zip(values,profile)]
        args.out.mkdir(parents=True, exist_ok=True)
        write_csv(args.out/"profiles.csv", records)
        np.savez_compressed(args.out/"surface.npz", k=grid.k, c=grid.c, delta=delta)
        data = dict(n_readings=len(flux), sigma=args.sigma, prediction_period_h=args.heldout,
                    prediction_period_seen=bool(np.any(periods==args.heldout)), **summary)
        serialized = json.dumps(data, indent=2, allow_nan=False)
        (args.out/"fit.json").write_text(serialized+"\n", encoding="utf-8")
        print(serialized)
    except (ValueError, KeyError, OSError) as ex:
        p.error(str(ex))


if __name__ == "__main__":
    main()
