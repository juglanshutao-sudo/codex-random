"""Recompute saved evidence with Python 3.9+ and Node 18+."""
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def run(*cmd, ok=True):
    p = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=ok)
    return p.stdout if ok else p.returncode

def saved(path):
    return (ROOT / path).read_text(encoding="utf-8")

def main():
    assert run(sys.executable, "probe/v0.py") == saved("evidence/v0.json")
    raw = list(csv.reader(saved("examples/iris-source.csv").splitlines()))
    iris = json.loads(saved("examples/iris.json"))
    assert iris["A"] == [[round(float(v)*10) for v in row[:4]] for row in raw]
    assert run("node", "trace.js", "examples/iris.json", "--json") == saved("evidence/iris-trace.json")
    assert run("node", "trace.js", "examples/coincidence.json", "--tick", "2") == saved("evidence/coincidence-t2.txt")
    assert run("node", "trace.js", "examples/iris.json", "--tick", "999", ok=False) == 2
    raw_result = run("node", "probe/check-grid.js")
    assert raw_result == saved("evidence/grid-oracle.json")
    result = json.loads(raw_result)
    print(f"{result['runs']} runs, {result['framesChecked']} frames, {result['cellsChecked']} PE events, "
          f"{result['maskedRuns']} runs with masked faults. Saved traces reproduced.")

if __name__ == "__main__":
    main()
