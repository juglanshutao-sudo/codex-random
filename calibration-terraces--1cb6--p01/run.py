"""Generate archived measurements, row-level scores, statistical summaries and figure."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

from calibration import experiment, summarize
import weight_study


def run(output, plot):
    rows, observations = experiment()
    summary = summarize(rows)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "scores.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (output / "observations.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(("training_curve", "seed", "knot_index", "replicate", "sigma", "reading"))
                writer.writerows(observations)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    weight_study.run(output, rows)
    if plot:
        from figure import render
        render(summary, output / "overview.svg")
    print(f"{len(observations)} readings, {len(rows)} scored fits. Outputs: {output}")
    for scenario, metrics in summary["scenarios"].items():
        gain = metrics["precision_vs_raw"]
        print(f"{scenario:5} gain {gain['gain']:.2%} [ {gain['lo']:.2%}, {gain['hi']:.2%} ]")
    print("Both stationary curves pass:", summary["accepted"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--no-plot", action="store_true", help="Run using only the Python standard library.")
    args = parser.parse_args()
    run(args.out, not args.no_plot)
