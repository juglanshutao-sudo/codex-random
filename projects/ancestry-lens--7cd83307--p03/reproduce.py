#!/usr/bin/env python3
"""Re-run the registered protocol into a fresh directory and verify its evidence."""
import csv
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def compare_files(actual, expected):
    if {p.name for p in actual.iterdir()} != {p.name for p in expected.iterdir()}:
        raise ValueError("export set changed")
    for recorded in sorted(expected.iterdir()):
        new = actual / recorded.name
        if new.read_bytes() != recorded.read_bytes():
            raise ValueError(f"{recorded.name} differs from recorded export")


def check_exports(actual, expected):
    compare_files(actual, expected)
    with (actual / "pairs.csv").open(newline="") as handle:
        pairs = list(csv.DictReader(handle))
    summary = json.loads((actual / "summary.json").read_text())
    for key, condition in summary["regimes"].items():
        rows = [r for r in pairs if r["regime"] == key]
        assert len({r["seed"] for r in rows}) == len(rows) == summary["design"]["seeds"]
        for metric in ("rmse", "founders", "resamples"):
            delta = sum(float(r["adaptive_" + metric]) - float(r["always_" + metric])
                        for r in rows) / len(rows)
            assert math.isclose(delta, condition[metric]["delta"], abs_tol=1e-12)
    return hashlib.sha256((actual / "pairs.csv").read_bytes()).hexdigest()


def main():
    subprocess.run([sys.executable, "-B", "-m", "unittest", "-q"], cwd=ROOT, check=True)
    pilot = subprocess.check_output([sys.executable, "-B", str(ROOT / "history/v0.py")])
    assert pilot == (ROOT / "evidence/v0.json").read_bytes()
    with tempfile.TemporaryDirectory(prefix="ancestry-") as temp:
        subprocess.run([sys.executable, "-B", str(ROOT / "lens.py"), "study", "--out", temp],
                       stdout=subprocess.DEVNULL, check=True)
        digest = check_exports(Path(temp), ROOT / "evidence/v1")
    with tempfile.TemporaryDirectory(prefix="ancestry-factorial-") as temp:
        subprocess.run([sys.executable, "-B", str(ROOT / "sensitivity.py"), "--out", temp],
                       stdout=subprocess.DEVNULL, check=True)
        compare_files(Path(temp), ROOT / "evidence/v3")
        with (Path(temp) / "factorial-pairs.csv").open(newline="") as raw:
            rows = list(csv.DictReader(raw))
        assert len({(r["seed"], r["background"], r["pulse"]) for r in rows}) == len(rows) == 320
        with (Path(temp) / "checkpoints.csv").open(newline="") as raw:
            assert sum(1 for row in csv.DictReader(raw)) == 2560
    print(f"Registered V0/V1 and exploratory V3 reproduced. Registered pairs SHA-256 {digest}")


if __name__ == "__main__":
    main()
