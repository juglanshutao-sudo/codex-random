"""Reproduce V3 verification, an edited assignment, a tamper test and budget replay."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(options, expected=0, data=None):
    print("$ python3 -B " + shlex.join(options), flush=True)
    cli = [sys.executable, "-B", *options]
    result = subprocess.run(cli, input=data, text=True, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout, end="")
    print(f"[exit {result.returncode}]\n")
    if result.returncode != expected:
        sys.exit(1)


report = "evidence/release-gate.report.json"
run(["ledger.py", "examples/release-gate.json", "--order", "waiver, signed, logged, complete"])
run(["stages/v2_replay.pyz", report])
run(["replay.py", report, "--run", "1", "--count", "difference"])
run(["replay.py", report, "--run", "1", "--assignment", "examples/release-assignment.json"])
print("Change the saved left witness value from false to 0 and pipe the edited record to stdin.")
edited = json.loads((ROOT / report).read_text())
edited["runs"][0]["counterexample"]["left"] = 0
run(["replay.py", "-"], expected=2, data=json.dumps(edited))
print("Generate an order-limited word-equality report, then pipe it to replay.")
export = subprocess.run([sys.executable, "-B", "ledger.py", "examples/word-equality.json",
                         "--max-nodes", "100", "--format", "json"], cwd=ROOT, capture_output=True, text=True)
assert export.returncode == 3
run(["replay.py", "-", "--run", "2"], data=export.stdout)
