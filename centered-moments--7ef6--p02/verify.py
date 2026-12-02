"""Rebuild raw artifacts in a temporary directory and exercise the public CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def run(*args, data=None, expect=0):
    p = subprocess.run([sys.executable, *args], cwd=ROOT, input=data,
                       text=True, capture_output=True)
    if p.returncode != expect:
        raise RuntimeError(f"{args}: exit {p.returncode}; {p.stderr}")
    return p


def same(actual, filename):
    if actual != (ROOT / "evidence" / filename).read_bytes():
        raise AssertionError(f"archived evidence differs: {filename}")


def main():
    tests = run("-m", "unittest", "-q")
    print(tests.stderr.strip())
    same(run("probe.py").stdout.encode(), "v0.json")
    with tempfile.TemporaryDirectory() as tmp:
        run("study.py", tmp)
        for f in ("edge_cases.json", "summary.json", "trials.csv"):
            same((Path(tmp) / f).read_bytes(), f)
    same(run("sensitivity.py").stdout.encode(), "ulp-sweep.csv")
    demo = run("variance.py", "--input", "examples/telemetry.txt", "--offset", "1e12",
               "--chunk", "2", "--trace", "--json")
    same(demo.stdout.encode(), "demo.json")
    for data in ("", "1", "nan 2", "1e500 3", "1 .bad", "inf 1"):
        p = run("variance.py", "--input", "-", data=data, expect=2)
        if "error:" not in p.stderr or "Traceback" in p.stderr:
            raise AssertionError(p.stderr)
    run("variance.py", "--chunk", "0", expect=2)
    run("variance.py", "--help")
    stdin = run("variance.py", "--input", "-", "--json", data="0 0\n4 4 # two groups")
    if json.loads(stdin.stdout)["reference_exact"] != "16/3":
        raise AssertionError("stdin decimal parsing failed")
    print("V0 probe, 96 registered trials, six edge cases, traced demo and CLI checks reproduced.")


if __name__ == "__main__":
    main()
