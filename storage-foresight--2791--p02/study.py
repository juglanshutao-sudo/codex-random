"""Run paired simulations and optional bias/reserve sweeps using only Python's standard library."""
import argparse
import csv
import tempfile
from pathlib import Path

from reservoir import Config, read_cases, replay, summarize

BASE = Path(__file__).resolve().parent


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as dest:
        writer = csv.DictWriter(dest, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=BASE/"data"/"seasons.csv")
    parser.add_argument("--output", type=Path, required=True, help="directory for ledger.csv and summary.csv")
    for name, default in (("capacity", 8), ("initial", 4), ("turbine", 3), ("target", 3),
                          ("reserve", None), ("horizon", 4), ("bias", 0)):
        parser.add_argument("--"+name, type=int, default=default)
    parser.add_argument("--sweep", action="store_true", help="add separate bias and reserve sensitivity runs")
    args = parser.parse_args()
    try:
        if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
            raise ValueError("output must be new or an empty directory")
        cases = read_cases(args.input)
        cfg = Config(args.capacity, args.initial, args.turbine, args.target)
        reserve = cfg.capacity // 2 if args.reserve is None else args.reserve
        ledger, summary, sweep = [], [], []
        config_fields = dict(capacity_units=cfg.capacity, initial_units=cfg.initial,
                             turbine_limit_units=cfg.turbine, terminal_target_units=cfg.target)
        for name, days in cases.items():
            for strategy in ("oracle", "rolling", "reserve"):
                rows = replay(days, cfg, strategy, reserve=reserve, horizon=args.horizon, bias=args.bias)
                tag = dict(scenario=name, strategy=strategy)
                ledger.extend({**tag, **r} for r in rows)
                summary.append({**tag, **config_fields, "horizon": args.horizon if strategy=="rolling" else None,
                                "bias_units": args.bias if strategy=="rolling" else None,
                                "reserve_units": reserve if strategy=="reserve" else None, **summarize(rows, cfg)})
            if args.sweep:
                for strategy, values in (("rolling", sorted({-2, 0, 2, args.bias})),
                                         ("reserve", sorted({0, reserve, cfg.capacity}))):
                    for value in values:
                        settings = {"reserve": value} if strategy == "reserve" else {"bias": value, "horizon": args.horizon}
                        rows = replay(days, cfg, strategy, **settings)
                        sweep.append(dict(scenario=name, strategy=strategy, setting_units=value, **summarize(rows, cfg)))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        outputs = {"ledger.csv": ledger, "summary.csv": summary}
        if sweep:
            outputs["sensitivity.csv"] = sweep
        with tempfile.TemporaryDirectory(prefix=".reservoir-", dir=args.output.parent) as staged:
            staging = Path(staged) / "run"
            staging.mkdir()
            for filename, rows in outputs.items():
                write_csv(staging/filename, rows)
            staging.replace(args.output)
        print(f"{len(cases)} scenarios, {len(summary)} paired strategy runs, {len(ledger)} daily records")
        print(", ".join(outputs))
    except (OSError, csv.Error, ValueError) as err:
        parser.exit(2, f"study: {err}\n")


if __name__ == "__main__":
    main()
