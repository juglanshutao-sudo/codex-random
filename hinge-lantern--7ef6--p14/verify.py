"""Run rigid-tree invariants, saved score boundaries and the desktop/mobile flow."""
from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parent
for command in (['node','tests/probe.mjs'],['node','tests/score.mjs'],[sys.executable,'tests/browser.py']):
    subprocess.run(command,cwd=root,check=True)
