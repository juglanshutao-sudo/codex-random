"""Cycle Cast: train and audit an hourly rental-count forecast."""
import argparse
import csv
import json
from pathlib import Path
import sys
from evaluation import backtest
from model import Model, fit, forecast
from series import read_series


def emit_csv(rows, dest):
    writer = csv.DictWriter(dest, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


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
    args = parser.parse_args(argv)
    try:
        if args.action == "forecast":
            emit_csv(forecast(Model.load(args.model), args.horizon), sys.stdout)
        elif args.action == "fit":
            s = read_series(args.data)
            model = fit(s.start, s.values)
            model.save(args.model)
            print(f"Fitted {model.fit_rows} observed hours through {model.last.isoformat(timespec='minutes')}.")
        else:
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
