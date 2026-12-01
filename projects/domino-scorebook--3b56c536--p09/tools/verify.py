"""Portable fast check against independent campaign enumeration, no browser needed."""
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[1]
for command in ([sys.executable, "tools/probe.py"], ["node", "tools/check.js"]):
    subprocess.run(command, cwd=root, check=True)
