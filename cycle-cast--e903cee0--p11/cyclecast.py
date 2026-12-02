"""Cycle Cast: train and audit an hourly rental-count forecast."""
import argparse
import csv
import json
from pathlib import Path
import sys
from evaluation import backtest
from intervals import audit_intervals
from model import Model, fit, forecast
from series import read_series


def emit_csv(rows, dest):
    writer = csv.DictWriter(dest, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def protect_input(data, outputs):
    for target in outputs:
        if target.exists() and data.samefile(target):
            raise ValueError(f"output {target} would overwrite input data")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    train = subs.add_parser("fit", help="fit calendar and lag coefficients and save model JSON")
    train.add_argument("data", type=Path)
    train.add_argument("--model", required=True, type=Path)
    predict = subs.add_parser("forecast", help="reload model JSON and write hourly CSV to stdout")
    predict.add_argument("model", type=Path)
    predict.add_argument("--horizon", type=int, default=24)
    audit = subs.add_parser("backtest", help="score expanding chronological origins")
    audit.add_argument("data", type=Path)
    audit.add_argument("--folds", type=int, default=16)
    audit.add_argument("--step", type=int, default=509, help="hours between consecutive origins")
    audit.add_argument("--horizon", type=int, default=24)
    audit.add_argument("--out", type=Path, required=True)
    bands = subs.add_parser("bands", help="calibrate lead-specific bands, audit later coverage and issue future bands")
    bands.add_argument("data", type=Path)
    bands.add_argument("--calibration-blocks", type=int, default=40)
    bands.add_argument("--test-blocks", type=int, default=30)
    bands.add_argument("--step", type=int, default=72, help="hours between block origins")
    bands.add_argument("--horizon", type=int, default=24)
    bands.add_argument("--coverage", type=float, default=.90)
    bands.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "forecast":
            emit_csv(forecast(Model.load(args.model), args.horizon), sys.stdout)
        elif args.action == "fit":
            protect_input(args.data, [args.model])
            s = read_series(args.data)
            model = fit(s.start, s.values)
            model.save(args.model)
            print(f"Fitted {model.fit_rows} observed hours through {model.last.isoformat(timespec='minutes')}.")
        elif args.action == "bands":
            protect_input(args.data, [args.out/name for name in ("blocks.csv","coverage.json","issued.csv")])
            s = read_series(args.data)
            rows, report, issued = audit_intervals(s,args.calibration_blocks,args.test_blocks,
                                                  args.step,args.horizon,args.coverage)
            args.out.mkdir(parents=True,exist_ok=True)
            for name, records in (("blocks.csv",rows),("issued.csv",issued)):
                with (args.out/name).open("w",newline="") as f:
                    emit_csv(records,f)
            (args.out/"coverage.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
            result = report["overall"]
            print(f"{args.test_blocks} test blocks · {result['covered']}/{result['n']} inside "
                  f"({result['coverage']:.1%}) · target {args.coverage:.1%} · mean width {result['mean_width']:.2f}")
        else:
            protect_input(args.data, [args.out/"predictions.csv", args.out/"summary.json"])
            s = read_series(args.data)
            rows, summary = backtest(s, args.folds, args.step, args.horizon)
            args.out.mkdir(parents=True, exist_ok=True)
            with (args.out/"predictions.csv").open("w", newline="") as f:
                emit_csv(rows, f)
            (args.out/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
            result = summary["overall"]
            print(f"{summary['folds']} origins · {result['n']} observed targets · {summary['missing_targets']} missing")
            for method in ("forecast", "weekly"):
                print(f"{method:>8}  MAE {result[method]['mae']:.2f}  RMSE {result[method]['rmse']:.2f}  bias {result[method]['bias']:+.2f}")
    except (ValueError, OSError, OverflowError, csv.Error) as e:
        parser.exit(2, f"cyclecast: {e}\n")


if __name__ == "__main__":
    main()
