"""Re-run public entry points and read back every checked evidence file."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def run(*args):
    return subprocess.run([sys.executable, *args], cwd=ROOT, check=True,
                          capture_output=True, text=True)


def fixture(name):
    return (ROOT / "evidence" / name).read_text(encoding="utf-8")


def verify():
    suite = run("-m", "unittest", "discover", "-s", "tests", "-v")
    print(suite.stderr, end="")
    v0 = run("evidence/v0.py")
    assert v0.stdout == fixture("v0-pairs.csv")
    joined = run("forge.py", "join", "examples/alerts.csv", "examples/releases.csv")
    assert list(csv.reader(io.StringIO(joined.stdout))) == list(csv.reader(io.StringIO(fixture("v1-pairs.csv"))))
    assert json.loads(joined.stderr) == json.loads(fixture("v1-metrics.json"))
    # A false hypothesis is a publishable result; replay checks it without changing it.
    study = json.loads(run("forge.py", "study").stdout)
    assert study == json.loads(fixture("study.json"))
    print(f"Verified {len(study['runs'])} exhaustive trials and V0/V1 output readback.")


if __name__ == "__main__":
    verify()
