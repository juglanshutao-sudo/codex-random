"""Post-review stress cases for deadband width and the end of the energy window."""
from dataclasses import replace
from pathlib import Path
import argparse
from experiment import write_csv
from thermostat import Config, benchmark


def sensitivity():
    rows = []
    for width in (1.0, 2.0, 4.0):
        cfg = replace(Config(), low=20-width/2, high=20+width/2)
        for horizon in (84600, 86400, 88200):
            comparison, _ = benchmark(cfg, horizon, (3600, 7200))
            for r in comparison:
                rows.append(dict(width_c=width, horizon_s=horizon, **r))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/sensitivity.csv"))
    args = parser.parse_args()
    results = sensitivity()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.out, results, results[0].keys())
    print(f"Wrote {len(results)} sensitivity rows to {args.out}")
