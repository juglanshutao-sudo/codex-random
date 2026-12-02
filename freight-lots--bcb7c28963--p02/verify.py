"""Run unit tests and reconstruct all primary evidence byte-for-byte."""
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
for command in (["-m", "unittest", "-v"], ["experiment.py", "--check"]):
    subprocess.run([sys.executable, "-B", *command], cwd=root, check=True,
                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
