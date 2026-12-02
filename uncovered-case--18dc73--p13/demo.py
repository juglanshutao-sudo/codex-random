"""Replay a missing input, apply the saved patch, then exercise failure paths."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def run(*args, expected=0):
    print("$ python3 -B uncover.py " + shlex.join(args))
    proc = subprocess.run([sys.executable, "-B", "uncover.py", *args], cwd=ROOT,
                          capture_output=True, text=True)
    print(proc.stdout or proc.stderr, end="")
    print(f"exit {proc.returncode}\n")
    if proc.returncode != expected:
        raise RuntimeError(f"expected {expected} for {args!r}")
    return proc.stdout


if __name__ == "__main__":
    run("check", "examples/dispatch.json")
    report = json.loads(run("check", "examples/dispatch.json", "--json", "--trace", "4"))
    witness = json.dumps(report["missing_witness"], separators=(",", ":"))
    assert json.loads(run("replay", "examples/dispatch.json", witness))["first_arm"] is None
    assert "EXHAUSTIVE" in run("check", "examples/dispatch-repaired.json")
    assert json.loads(run("replay", "examples/dispatch-repaired.json", witness))["first_arm"] == 4
    run("check", "examples/cycle.json", expected=2)
    run("check", "examples/dispatch.json", "--budget", "1", "--json", expected=3)
