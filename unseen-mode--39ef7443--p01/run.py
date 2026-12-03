"""CLI for reproducible experiments. No network access or notebooks required."""
import argparse
from dataclasses import asdict
import csv
import gzip
import io
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

import matplotlib
import numpy as np
import scipy

from report import plot, summarize, write_csv
from study import Cell, grid, trial, truths


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["study", "single"], default="single")
    ap.add_argument("--out", type=Path, required=True, help="new output directory")
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--d", type=float, help="separation in [0.001, 100] (single mode)")
    ap.add_argument("--p", type=float, help="target secondary mass (single mode)")
    ap.add_argument("--q", type=float, help="proposal secondary mass (single mode)")
    ap.add_argument("--n", type=int, help="sample budget (single mode)")
    ap.add_argument("--defense", type=float, default=.05)
    args = ap.parse_args()
    if not (1 <= args.reps <= 10000 and 0 <= args.seed < 2**32 and 0 <= args.defense <= 1):
        ap.error("require reps in [1,10000], uint32 seed, defensive fraction in [0,1]")
    if args.out.exists():
        ap.error(f"output already exists: {args.out}")
    controls = [args.d, args.p, args.q, args.n]
    if args.mode == "study" and any(v is not None for v in controls):
        ap.error("per-cell parameters require single mode")
    cells = grid()
    if args.mode == "single":
        settings = [v if v is not None else d for v,d in zip(controls, (9,.35,.0001,1024))]
        try:
            cell = Cell(1000,"custom",*settings)
        except ValueError as err:
            ap.error(str(err))
        cells = [next((c for c in cells if c.label == "factorial" and
                       (c.d,c.p,c.q,c.n) == tuple(settings)),cell)]
    records = [row for c in cells for rep in range(args.reps)
               for row in trial(c, rep, args.seed, args.defense)]
    summary, pairs = summarize(cells, records, args.defense, expected_reps=args.reps)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        output = Path(tmp)/"result"
        output.mkdir()
        write_csv(output/"cells.csv", [dict(**asdict(c),region_truth=truths(c)[0],smooth_truth=truths(c)[1]) for c in cells])
        with (output/"trials.csv.gz").open("wb") as raw, gzip.GzipFile(filename="",fileobj=raw,mode="wb",mtime=0) as z, io.TextIOWrapper(z,encoding="utf-8",newline="") as out:
            writer = csv.DictWriter(out,fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
        write_csv(output/"summary.csv",summary)
        write_csv(output/"paired.csv",pairs)
        config = dict(mode=args.mode,reps=args.reps,seed=args.seed,defense=args.defense,
                      versions=dict(python=platform.python_version(),numpy=np.__version__,
                                    scipy=scipy.__version__,matplotlib=matplotlib.__version__))
        (output/"run.json").write_text(json.dumps(config,indent=2)+"\n")
        plot(cells,summary,output/"risk.png")
        output.rename(args.out)
    row = next(r for r in summary if r["method"] == "raw" and r["arm"] == "base" and
               r["obs"] == "region" and r["cell"] == (46 if args.mode == "study" else cells[0].id))
    print(f"{len(cells)} cells × {args.reps} trials. Base joint silent failures in focal cell: "
          f"{row['silent_num']}/{row['silent_den']} (Wilson 95% {row['silent_lo']:.3f}–{row['silent_hi']:.3f}).")
    print(args.out.resolve())


if __name__ == "__main__":
    main()
