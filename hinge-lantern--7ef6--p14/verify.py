"""Verify rigid geometry, file bounds, clear alternatives and both browser flows."""
from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parent
for test in ['probe.mjs','score.mjs','clear-exchanges.mjs']:
    subprocess.run(['node','tests/'+test],cwd=root,check=True)
# Optional --capture DIR writes screenshots from the same verified interactions.
subprocess.run([sys.executable,'tests/browser.py',*sys.argv[1:]],cwd=root,check=True)
