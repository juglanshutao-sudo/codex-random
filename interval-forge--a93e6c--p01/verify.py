"""Re-run public entry points and read back every checked evidence file."""
import csv
import io
import hashlib
from itertools import permutations, product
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


def verify_timing(report):
    from timing import SIZE, WIDTHS, SEEDS, summarize, verdicts
    from joins import PLANS

    protocol = (ROOT / "docs/v3-protocol.md").read_bytes()
    assert report["protocol_sha256"] == hashlib.sha256(protocol).hexdigest()
    assert report["size_per_side"] == SIZE
    runs = report["runs"]
    assert sorted((r["width"], r["seed"]) for r in runs) == sorted(product(WIDTHS, SEEDS))
    for row in runs:
        orders = [tuple(t["plan"] for t in block) for block in row["blocks"]]
        assert sorted(orders) == sorted(permutations(PLANS))
        for block in row["blocks"]:
            for t in block:
                assert t["build_ns"] > 0 and t["enumerate_ns"] > 0
                assert t["build_ns"] + t["enumerate_ns"] == t["total_ns"]
        assert row["summary"] == summarize(row["blocks"])
        assert row["plans"]["forward"]["candidate_pairs"] == row["matches"]
    assert report["hypotheses"] == verdicts(runs)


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
    recorded = json.loads(fixture("v3-timing.json"))
    repeated = json.loads(fixture("v3-repeat.json"))
    current = json.loads(run("forge.py", "benchmark").stdout)
    verify_timing(recorded)
    for sample in (repeated, current):
        verify_timing(sample)
        for old, new in zip(recorded["runs"], sample["runs"]):
            keys = ("width", "seed", "left_rows", "right_rows", "matches", "oracle_sha256", "plans")
            assert all(old[k] == new[k] for k in keys)
    print("Verified V0/V1 evidence, 12 original trials, and 162 V3 timings per capture.")
    print("Recorded verdicts", recorded["hypotheses"], "new capture", current["hypotheses"])


if __name__ == "__main__":
    verify()
