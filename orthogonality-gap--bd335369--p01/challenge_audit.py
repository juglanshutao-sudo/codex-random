"""Exercise audit.py on independent damaged copies. Originals are read-only."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def mutate(directory, case):
    if case in ("all Gram entries zero", "worst tied entry", "duplicate coordinate"):
        path = directory / "gram.csv.gz"
        with gzip.open(path, "rt", newline="") as f:
            rows = list(csv.DictReader(f))
        if case == "all Gram entries zero":
            for r in rows:
                r["inner_product"] = "0"
        elif case == "worst tied entry":
            row = next(r for r in rows if (r["grid"],r["n"],r["k"],r["method"],r["i"],r["j"])
                       == ("binary","8","26","CGS","2","3"))
            row["inner_product"] = str(-float(row["inner_product"]))
        else:
            rows[1]["i"], rows[1]["j"] = rows[0]["i"], rows[0]["j"]
        with gzip.open(path, "wt", newline="") as f:
            w = csv.DictWriter(f, rows[0].keys())
            w.writeheader()
            w.writerows(rows)
    elif case == "witness detached from row":
        path = directory / "witness-n8.json"
        witness = json.loads(path.read_text())
        witness["factors"]["CGS"]["metrics"]["k"] += 1
        path.write_text(json.dumps(witness))
    else:
        path = directory / "measurements.csv"
        with path.open(newline="") as f:
            rows = list(csv.DictReader(f))
        rows[0]["projections"] = "999"
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, rows[0].keys())
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audit", type=Path, default=Path(__file__).with_name("audit.py"))
    p.add_argument("--observe", action="store_true", help="report old behavior without enforcing rejection")
    p.add_argument("original", nargs="?", type=Path, default=Path("results"))
    args = p.parse_args()
    escaped = []
    for case in ("all Gram entries zero", "worst tied entry", "duplicate coordinate",
                 "witness detached from row", "wrong projection count"):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/"damaged"
            shutil.copytree(args.original, target)
            mutate(target, case)
            proc = subprocess.run([sys.executable, "-B", str(args.audit), str(target)],
                                  capture_output=True, text=True)
            reason = (proc.stderr or proc.stdout).strip().splitlines()[-1]
            print(f"{case} | exit {proc.returncode} | {reason}", flush=True)
            if proc.returncode == 0:
                escaped.append(case)
    if escaped and not args.observe:
        raise SystemExit(f"audit accepted corrupted exports: {escaped}")
