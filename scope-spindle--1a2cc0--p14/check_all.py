"""Replay core semantics, position queries, cross-expansion traces and independent controls."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
for script in ("verify.py", "verify_positions.py", "verify_routes.py", "reviews/replay-systems-v1.py"):
    subprocess.run([sys.executable, "-B", str(HERE / script)], cwd=HERE, check=True)
print("PASS: V1, V2, V3 and independent review controls")
