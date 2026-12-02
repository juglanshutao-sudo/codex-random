"""Exercise a failed proof, a remeasurement and independent reopening of both exports."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def run(output):
    for job, expected, expected_counts in [
        ("first", 1, {"PASS": 5, "FAIL": 1, "MISSING": 1, "EXTRA": 1}),
        ("retest", 0, {"PASS": 7, "FAIL": 0, "MISSING": 0, "EXTRA": 0}),
    ]:
        folder = output / job
        command = [sys.executable, "-B", str(ROOT / "swatch.py"),
                   str(ROOT / "examples/reference.csv"), str(ROOT / f"examples/press-{job}.csv"),
                   "--tolerance", "2", "--out", str(folder)]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != expected:
            raise RuntimeError(f"unexpected exit {result.returncode}: {result.stderr} {result.stdout}")
        report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        with (folder / "patches.csv").open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        if report["summary"]["counts"] != expected_counts or len(rows) != sum(expected_counts.values()):
            raise RuntimeError("summary or patch count does not match the job")
        for row, record in zip(rows, report["patches"]):
            csv_distance = float(row["delta_e_00"]) if row["delta_e_00"] else None
            if (row["patch_id"], row["status"], csv_distance) != (
                record["patch_id"], record["status"], record["delta_e_00"]
            ):
                raise RuntimeError("exported CSV and JSON disagree")
        exceptions = [f"{r['patch_id']}={r['status']}" for r in rows if r["status"] != "PASS"]
        s = report["summary"]
        print(f"{job}: exit {result.returncode}; {s['counts']}; "
              f"reopened {len(rows)} rows; worst #{s['worst_patch_id']} deltaE00={s['max_delta_e_00']:.4f}")
        if exceptions:
            print("operator action list:", ", ".join(exceptions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="persist reports in a fresh directory")
    options = parser.parse_args()
    if options.out:
        options.out.mkdir(parents=True)
        run(options.out)
    else:
        with tempfile.TemporaryDirectory() as temp:
            run(Path(temp))
