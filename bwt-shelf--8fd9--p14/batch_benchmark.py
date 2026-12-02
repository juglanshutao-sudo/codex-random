"""Measure independent processes against one validated open on the bundled corpus."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
INDEX = HERE / "examples/cc0.bws"
PATTERNS = ["Commons", "public", "waiver", "Rights", "CC0", ""] * 3


def run(args, data=None):
    start = time.perf_counter()
    result = subprocess.run([sys.executable, str(HERE / "shelf.py"), *args],
                            input=data, text=True, capture_output=True, check=True)
    return time.perf_counter() - start, result.stdout


def measure(mode):
    rounds, answers = [], []
    for _ in range(3):
        if mode == "single":
            calls = [run(["count", INDEX, value]) for value in PATTERNS]
            elapsed = sum(t for t, _ in calls)
            answers = [json.loads(output)["count"] for _, output in calls]
        else:
            requests = "".join(json.dumps({"op": "count", "text": p}) + "\n" for p in PATTERNS)
            elapsed, output = run(["batch", INDEX], requests)
            answers = [json.loads(row)["count"] for row in output.splitlines()]
        rounds.append(elapsed)
    source = (HERE / "examples/cc0-1.0.txt").read_bytes()
    # Count bytewise overlapping occurrences, including both boundaries for the empty pattern.
    oracle = [sum(source.startswith(q.encode(), i) for i in range(len(source)+1)) for q in PATTERNS]
    if answers != oracle:
        raise ValueError("query results differ from the independent source scan")
    return dict(mode=mode, queries=len(PATTERNS), source_sha256=hashlib.sha256(source).hexdigest(),
                counts=answers, seconds=rounds, median_seconds=statistics.median(rounds),
                python=platform.python_version(), machine=platform.machine())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["single", "batch"])
    print(json.dumps(measure(parser.parse_args().mode), indent=2))
