"""Reproduce the registered grid, or vary step sizes and the observation horizon."""
import argparse
import csv
import json
from pathlib import Path
from thermostat import Config, benchmark


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=float, nargs="+", default=[15, 60, 300, 900, 3600, 7200], metavar="SECONDS")
    parser.add_argument("--horizon", type=float, default=86400, metavar="SECONDS")
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args()
    cfg = Config()
    try:
        rows, detail = benchmark(cfg, args.horizon, args.steps)
    except ValueError as exc:
        parser.error(str(exc))
    args.out.mkdir(exist_ok=True, parents=True)
    write_csv(args.out/"summary.csv", rows, rows[0].keys())
    write_csv(args.out/"events.csv", detail,
              ("step_s", "method", "ordinal", "new_mode", "observed_s", "reference_s", "delay_s", "observed_c"))
    settings = {"model": vars(cfg), "horizon_s": args.horizon, "steps_s": args.steps, "root_bracket": "adjacent binary64 times",
                "terminal_tie_s": "max(1e-11, 8*ulp(horizon_s))"}
    (args.out/"settings.json").write_text(json.dumps(settings, indent=2)+"\n", encoding="utf-8")
    for row in rows:
        print(f"{row['step_s']:7g} s   {row['method']:8s}   "
              f"{row['events']:3d}/{row['reference_events']:<3d} switches   {row['energy_bias_kwh']:+.7f} kWh")


if __name__ == "__main__":
    main()
