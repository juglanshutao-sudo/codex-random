"""Command-line entry point for the endpoint slope study."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys

# The reproducible workload uses small dense matrices.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
from slope import DesignError, design, local, replicate_uncertainty, secant


def read_pairs(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        if rows.fieldnames is None or not {"x","y"} <= set(rows.fieldnames):
            raise ValueError("CSV requires x,y header (extra columns are allowed)")
        x, y = [], []
        for i, row in enumerate(rows,start=2):
            try:
                xi, yi = float(row["x"]),float(row["y"])
                if not (math.isfinite(xi) and math.isfinite(yi)):
                    raise ValueError
            except (ValueError, TypeError):
                raise ValueError(f"row {i}: x and y must be finite numbers") from None
            x.append(xi)
            y.append(yi)
    return x,y


def report(args):
    x, y = read_pairs(args.csv)
    design(x,args.target)
    if args.sigma is not None and (not math.isfinite(args.sigma) or args.sigma<0):
        raise ValueError("sigma must be finite and nonnegative")
    if args.k is not None and not 2 <= args.k <= len(x):
        raise ValueError("k must be between 2 and the sample count")
    if args.radius is not None and (not math.isfinite(args.radius) or args.radius<=0):
        raise ValueError("radius must be finite and positive")
    rule = {"k":args.k} if args.k is not None else {"radius":args.radius}
    results = []
    for degree in (1,2,0):
        method = f"local-{degree}" if degree else "secant"
        try:
            fit = local(x,args.target,degree,**rule) if degree else secant(x,args.target)
            estimate = fit.estimate(y)
            sd = fit.gain*args.sigma if args.sigma is not None else None
            if sd is not None and not math.isfinite(sd):
                raise DesignError("nominal response uncertainty exceeds finite numerical range")
        except DesignError as error:
            results.append(dict(method=method,status="unavailable",reason=str(error)))
            continue
        results.append(dict(method=method,status="ok",slope=estimate,radius=fit.radius,
                            rank=fit.rank,weighted_design_condition=(fit.condition if degree else None),
                            gain=fit.gain,nominal_sd=sd,
                            weights=[dict(row=i+2,x=xi,kernel=float(ki),derivative_weight=float(wi))
                                     for i,(xi,ki,wi) in enumerate(zip(x,fit.kernel,fit.weights))]))
        if args.noise_from_replicates:
            results[-1]["replicate_uncertainty"] = replicate_uncertainty(fit,x,y)
    return dict(target=args.target,bandwidth=rule,sigma=args.sigma,sample_count=len(x),methods=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    fit = sub.add_parser("fit",help="estimate slopes from CSV columns x,y")
    fit.add_argument("csv",type=Path)
    fit.add_argument("--target",type=float,required=True)
    bandwidth = fit.add_mutually_exclusive_group(required=True)
    bandwidth.add_argument("--k",type=int,help="neighbor count, including zero kernel weight at radius")
    bandwidth.add_argument("--radius",type=float,help="physical tricube radius in x units")
    noise = fit.add_mutually_exclusive_group()
    noise.add_argument("--noise-from-replicates", action="store_true",
                       help="estimate slope sampling SD from within-position replicate scatter")
    noise.add_argument("--sigma",type=float,help="optional assumed iid response noise SD, in y units")
    fit.add_argument("--out",type=Path,help="save JSON (default: print)")
    study = sub.add_parser("study",help="reproduce all frozen experiments as CSV")
    study.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    try:
        if args.command == "study":
            from study import run
            print(json.dumps(run(args.out),indent=2))
        else:
            result = json.dumps(report(args),indent=2,allow_nan=False)+"\n"
            if args.out:
                if args.csv.resolve() == args.out.resolve():
                    raise ValueError("output must differ from input CSV")
                args.out.write_text(result)
            else:
                sys.stdout.write(result)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2,f"error: {error}\n")


if __name__ == "__main__":
    main()
