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
    for script, proof in [("probe/review-cases.js","evidence/v2-review-cases.json"),
                          ("probe/check-wave.py","evidence/v3-wave-decode.json")]:
        assert run("node" if script.endswith(".js") else sys.executable, script) == saved(proof)
    for sample, i, j, proof in [("coincidence", "1", "0", "pe-1-0"), ("negative-wave", "0", "0", "negative-zero")]:
        assert run("node","trace.js",f"examples/{sample}.json","--vcd",i,j) == saved(f"evidence/{proof}.vcd")
    assert run("node","trace.js","examples/iris.json","--vcd","2","2",ok=False)==2
    print("Five review conditions, four decoded VCD traces, two sample waveforms and bounds verified.")
    print(f"{result['runs']} runs, {result['framesChecked']} frames, {result['cellsChecked']} PE events, "
          f"{result['maskedRuns']} runs with masked faults. Saved traces reproduced.")

if __name__ == "__main__":
    main()
