"""Compare the archived ship winds to a correct run and deliberate COG-as-heading baseline."""
import csv
import io
import math
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def replay(path):
    result = subprocess.run([sys.executable, str(ROOT / "wind.py"), "recover", str(path),
                             "--unit", "m/s"], capture_output=True, text=True, check=True)
    return list(csv.DictReader(io.StringIO(result.stdout)))


def report(name, trace):
    errors = [float(r["reported_vector_error_kn"]) for r in trace]
    direction_errors = [abs(float(r["reported_direction_delta_deg"])) for r in trace]
    closure = [float(r["closure_kn"]) for r in trace]
    rms = math.sqrt(sum(e*e for e in errors)/len(errors))
    print(f"{name:22s} {len(trace):5d} {rms:17.6f} {max(direction_errors):19.6f} {max(closure):17.3g}")


def main():
    source = ROOT / "examples" / "lasker.csv"
    print("variant                count     vector_RMS_kn     max_abs_dir_deg    max_closure_kn")
    report("true heading", replay(source))
    with source.open(newline="") as f:
        recorded = list(csv.DictReader(f))
    with tempfile.TemporaryDirectory() as tmp:
        baseline = Path(tmp) / "baseline.csv"
        with baseline.open("w",newline="") as f:
            wr = csv.DictWriter(f, recorded[0])
            wr.writeheader()
            wr.writerows({**r,"heading_deg":r["cog_deg"]} for r in recorded)
        report("COG used as heading", replay(baseline))


if __name__ == "__main__":
    main()
