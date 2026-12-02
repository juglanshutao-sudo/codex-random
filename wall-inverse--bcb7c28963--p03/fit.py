"""Fit a CSV of period_h,flux_w_m2 values (unit 1 K driving amplitude)."""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from thermal import Grid, fit, write_csv


def read_measurements(path):
    fields = ("period_h", "flux_w_m2")
    values = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        for field in fields:
            if (reader.fieldnames or []).count(field) != 1:
                raise ValueError(f"line 1: expected exactly one {field} column")
        for row in reader:
            reading = []
            for field in fields:
                try:
                    value = float(row[field])
                except (TypeError, ValueError):
                    raise ValueError(f"line {reader.line_num}: expected a number in {field}") from None
                if not np.isfinite(value) or value <= 0:
                    raise ValueError(f"line {reader.line_num}: {field} must be finite and positive")
                reading.append(value)
            values.append(reading)
    if not values:
        raise ValueError("expected at least one measurement below the header")
    return np.asarray(values).T


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("observations", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--sigma", default=.06, type=float, help="log-amplitude standard deviation")
    p.add_argument("--heldout", default=3., type=float, help="prediction period in hours")
    p.add_argument("--size", default=161, type=int)
    args = p.parse_args()
    try:
        periods, flux = read_measurements(args.observations)
        grid = Grid(args.size)
        summary, delta = fit(grid, periods, np.log(flux), args.sigma, args.heldout)
        records = [dict(axis=axis, value=x, delta_chi2=v) for axis, values, profile in
                   (("k",grid.k,delta.min(1)),("c",grid.c,delta.min(0))) for x,v in zip(values,profile)]
        args.out.mkdir(parents=True, exist_ok=True)
        write_csv(args.out/"profiles.csv", records)
        np.savez_compressed(args.out/"surface.npz", k=grid.k, c=grid.c, delta=delta)
        data = dict(n_readings=len(flux), sigma=args.sigma, prediction_period_h=args.heldout,
                    prediction_period_seen=bool(np.any(periods==args.heldout)), **summary)
        data["span_resolution"] = "single_cell" if summary["cells"] == 1 else "multiple_cells"
        if summary["cells"] == 1:
            print("Only one compatible grid cell. The zero discrete span is unresolved; "
                  "refine --size before interpreting the prediction range.", file=sys.stderr)
        serialized = json.dumps(data, indent=2, allow_nan=False)
        (args.out/"fit.json").write_text(serialized+"\n", encoding="utf-8")
        print(serialized)
    except (ValueError, csv.Error, OSError) as ex:
        p.error(str(ex))


if __name__ == "__main__":
    main()
