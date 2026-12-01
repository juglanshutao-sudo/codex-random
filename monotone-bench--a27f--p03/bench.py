"""Run the fixed experiment or replay one truth/grid pair."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from study import TRUTHS, registered_rows, summarize, trial


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        out = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def run(directory):
    from figures import plot
    directory.mkdir(parents=True, exist_ok=True)
    rows = list(registered_rows())
    summary, cells = summarize(rows)
    with TemporaryDirectory(dir=directory) as temp:
        stage = Path(temp)
        write_csv(stage / "trials.csv", rows)
        write_csv(stage / "cells.csv", cells)
        (stage / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        plot(stage / "study.png", summary, cells)
        for output in stage.iterdir():
            output.replace(directory / output.name)
    print(f'{len(rows)} method rows, {len(cells)} summary cells → {directory}')
    print(f'H1 supported = {summary["H1_supported_in_design"]}')
    print(f'H2 supported = {summary["H2_supported_in_design"]}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    run_parser = sub.add_parser("run", help="run all preregistered comparisons")
    run_parser.add_argument("--out", type=Path, default=Path("results"))
    one = sub.add_parser("case", help="recompute three methods on a single grid")
    one.add_argument("truth", choices=TRUTHS)
    one.add_argument("--knots", type=int, default=10)
    one.add_argument("--jitter", type=float, default=.45)
    one.add_argument("--seed", type=int, default=0)
    args = p.parse_args()
    if args.action == "case":
        if args.knots < 2 or not 0 <= args.jitter < .5 or args.seed < 0:
            p.error("case requires knots >= 2, 0 <= jitter < 0.5 and seed >= 0")
        print(json.dumps(list(trial(args.truth, args.knots, args.jitter, args.seed)), indent=2))
    else:
        run(args.out)


if __name__ == "__main__":
    main()
