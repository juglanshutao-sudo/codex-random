"""Print the recorded V1 demonstration without modifying the input cases."""
from pathlib import Path
import shlex
import subprocess
import sys

directory = Path(__file__).resolve().parents[1]
commands = [
    (["stages/v0_probe.py"], 0),
    (["ledger.py", "examples/demorgan.json", "--nodes"], 0),
    (["ledger.py", "examples/release-gate.json"], 0),
    (["ledger.py", "examples/word-equality.json"], 0),
    (["ledger.py", "examples/word-equality.json", "--max-nodes", "100"], 3),
    (["ledger.py", "examples/demorgan.json", "--order", "wind"], 2),
    (["oracle.py"], 0),
]
for args, expected in commands:
    print("$ python3 -B " + shlex.join(args), flush=True)
    res = subprocess.run([sys.executable, "-B", *args], cwd=directory, stderr=subprocess.STDOUT)
    print(f"[exit {res.returncode}]\n", flush=True)
    if res.returncode != expected:
        sys.exit(1)
