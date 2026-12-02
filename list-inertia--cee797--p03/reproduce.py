"""Regenerate the three reference runs and verify all CLI exports, byte for byte."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    runs = ("principal", "reversed-short", "two-items")
    exports = ("summary.csv","config.json","steps.csv","replicates.csv","trace.csv","crossings.json")
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        for name in runs:
            demo = ROOT/"demo"/name
            destination = Path(directory)/name
            c = json.loads((demo/"config.json").read_text())
            command = [sys.executable, "-B", str(ROOT/"experiment.py"), "--out",str(destination),
                       "--weights",",".join(map(str,c["weights"])), "--rho",",".join(c["rho"]),
                       "--initial",",".join(map(str,c["initial"])), "--steps",str(c["steps"]),
                       "--seed",str(c["seed"]), "--bisect",str(c["bisect"]),
                       "--replicates",str(c["replicates"]), "--mode",c["mode"]]
            if c["limit"]:
                command.append("--limit")
            subprocess.run(command,check=True,stdout=subprocess.DEVNULL)
            for file in exports:
                if (demo/file).read_bytes() != (destination/file).read_bytes():
                    raise SystemExit(f"Difference in {name}/{file}")
            print(f"{name}: all {len(exports)} exports matched")
            with (destination/"summary.csv").open() as f:
                for row in csv.DictReader(f):
                    print(f'  rho={row["rho"]:>4}   MTF - transpose = {float(row["exact_gap"]):+.7f}')
            print((destination/"crossings.json").read_text().strip())


if __name__ == "__main__":
    main()
