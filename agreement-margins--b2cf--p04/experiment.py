"""Rebuild the preregistered sweep and its raw, exact observations in OUTPUT_DIR."""
import argparse
import csv
import json
from pathlib import Path

from agreement import analyse, tables


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    first = None
    groups = []
    with (out / "raw.csv").open("w", newline="") as raw:
        writer = csv.writer(raw, lineterminator="\n")
        writer.writerow(["n","agree","++","+-","-+","--","kappa","ac1"])
        for n in range(1, 13):
            for a in range(n+1):
                result = analyse(n, a)
                groups.append([n,a,result["feasible"],result["comparable_classes"],
                               result["reversal"] is not None])
                if first is None and result["reversal"]:
                    first = result
                for row in tables(n, a):
                    writer.writerow([n,a,*row.cells,row.kappa,row.ac1])
    scenarios = {"open": {}, "middle": {"r1": [8,12], "r2": [8,12]}, "equal": {"gap": 0}}
    results = {key: analyse(20,16,**filters) for key, filters in scenarios.items()}
    with (out / "high-agreement.csv").open("w", newline="") as raw:
        writer = csv.writer(raw, lineterminator="\n")
        writer.writerow(["condition","++","+-","-+","--","kappa","ac1"])
        for key, filters in scenarios.items():
            for row in tables(20,16,**filters):
                writer.writerow([key,*row.cells,row.kappa,row.ac1])
    for name, obj in [("first.json",first), ("scenarios.json",results)]:
        (out/name).write_text(json.dumps(obj, default=str, indent=2)+"\n")
    with (out/"groups.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["n","agree","tables","defined_classes","reversal"])
        writer.writerows(groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
