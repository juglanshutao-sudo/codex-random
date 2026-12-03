#!/usr/bin/env python3
"""Study calibration slopes under two-axis instrument noise (stdlib only)."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from model import deming, ols, scatter
from risk import risk_rows
from study import draw, export_sample, load_design, observations, study, trial_seed


def study_command(args):
    out = args.out.absolute()
    config = load_design(args.design)
    if out.exists():
        raise ValueError(f"output exists; choose a fresh directory: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".axis-noise-") as tmp:
        staging = Path(tmp)/"run"
        staging.mkdir()
        study(config,staging)
        # Reserve the destination at publication. Even concurrent runs cannot
        # overwrite another user's results (the reserved directory is empty).
        out.mkdir()
        try:
            os.replace(staging, out)
        except BaseException:
            out.rmdir()
            raise
    print(out/"report.md")


def risk_command(args):
    rows = risk_rows(args.run)
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)


def replay_command(args):
    if args.n < 3 or args.trial < 0:
        raise ValueError("n must be >=3 and trial must be >=0")
    if not all(math.isfinite(v) for v in (args.sx,args.sy,args.beta)) or min(args.sx,args.sy)<0:
        raise ValueError("use finite beta and finite nonnegative standard deviations")
    rows = observations(draw(trial_seed(args.seed,args.n,args.trial),args.n),
                        args.beta,args.sx,args.sy)
    export_sample(sys.stdout,rows)


def fit_command(args):
    if not math.isfinite(args.ratio) or args.ratio<=0:
        raise ValueError("--ratio must be finite and positive")
    xs, ys = [], []
    with args.csv.open(encoding="utf-8-sig",newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or any(reader.fieldnames.count(k)!=1 for k in ("x","y")):
            raise ValueError("CSV needs one x and one y column")
        for row in reader:
            try:
                xs.append(float(row["x"]))
                ys.append(float(row["y"]))
            except (TypeError, ValueError) as e:
                raise ValueError(f"invalid x/y on line {reader.line_num}") from e
    s = scatter(xs,ys)
    output = {"n":len(xs),"lambda_y_over_x":args.ratio}
    for name, fn in [("ols",lambda:ols(s)), ("deming",lambda:deming(s,args.ratio))]:
        try:
            b=fn()
            output[name]={"slope":b,"intercept":s.my-b*s.mx}
        except ValueError as e:
            output[name]={"status":str(e)}
    print(json.dumps(output, indent=2, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("study",help="run a paired sensitivity study")
    run.add_argument("--design",type=Path,default=Path(__file__).with_name("design.json"))
    run.add_argument("--out",type=Path,required=True,help="new output directory")
    run.set_defaults(action=study_command)
    risk = commands.add_parser("risk",help="export stratum-level paired loss and worst trial to CSV")
    risk.add_argument("run",type=Path,help="completed study directory")
    risk.set_defaults(action=risk_command)
    rep = commands.add_parser("replay",help="print one trial's latent,x,y CSV")
    for name in ("seed","n","trial","beta","sx","sy"):
        rep.add_argument("--"+name,required=True,type=int if name in ("seed","n","trial") else float)
    rep.set_defaults(action=replay_command)
    fit = commands.add_parser("fit",help="fit the x and y columns of a paired CSV")
    fit.add_argument("csv",type=Path)
    fit.add_argument("--ratio", type=float,required=True,help="Var(y error)/Var(x error)")
    fit.set_defaults(action=fit_command)
    args = parser.parse_args()
    try:
        args.action(args)
    except (ValueError, OSError, EOFError, OverflowError, csv.Error, ZeroDivisionError) as error:
        parser.exit(2,f"axis-noise: {error}\n")


if __name__ == "__main__":
    main()
